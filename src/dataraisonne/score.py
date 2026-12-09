"""score: Part 5's sheet for one declaration, with each row the declaration itself makes not applicable filled in.

The tool scores nothing the evidence decides. Part 5 scores each requirement "at the tier the evidence supports",
and the evidence is the buyer's to read, so every applicable row is left for the buyer. What the tool fills:
  - N/A, with Part 5's own reason and the declared fields that meet it, where the declaration establishes it;
  - the maximum (3 for each applicable requirement: A = 3, and met = 3 for R4 and R10);
  - Notes Part 5 asks for: both tiers where a second tier paragraph applies, and the answer to the last part of
    question 11, which changes no score.
Where a flag says "unknown", the row is left for the buyer: "unknown" does not establish that a paragraph does not apply.
"""
import csv
import hashlib
import io
import json

from . import SITE, STANDARD, __version__, check, sealed, text

NA_RULE = {
    3: "nothing is described as de-identified and none of its paragraphs on synthetic data, sensor records or RL environments applies",
    4: "no attestation is offered",
    6: "no component contains or is derived from health information",
    7: "the delivery is one-time and none of its sentences on RL environments or sensor records applies",
    8: "the delivery is not intended for evaluation and none of its paragraphs on synthetic data or RL environments applies",
    11: "no component contains or derives from any of its three classes and the search that supports that answer is recorded",
    12: "the delivery contains no RL environment, or the buyer's agent runs only on systems the buyer controls and no trace or output leaves them",
}
MET_SCALE = {4, 10}


def _get(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def _only(block, allowed):
    """True when the block carries no field beyond those named."""
    return isinstance(block, dict) and set(block) <= set(allowed)


def _q(v):
    return json.dumps(v, ensure_ascii=False)


def assess(doc):
    """For each requirement: (not applicable?, to confirm?, declared facts, notes). Reads only the declaration's fields.

    A row is N/A only where the declared fields meet Part 5's condition and no other declared field in the same
    block says otherwise. Where a field is "unknown", or another field contradicts the flag, the row stays with
    the buyer and the fields are listed. Where Part 5's condition rests on a judgment of declared text (the R11
    search) or the standard gives that judgment to the buyer's counsel (a physiological signal classified as no
    health information, R6), the row is N/A as declared and marked for the buyer to confirm.
    """
    de = doc.get("de_identification") or {}
    syn = doc.get("synthetic_data") or {}
    sen = doc.get("sensor_records") or {}
    rl = doc.get("rl_environment") or {}
    hd = doc.get("health_data") or {}
    syn_present, sen_present, rl_present = syn.get("present") is True, sen.get("present") is True, rl.get("present") is True
    out = {n: {"na": False, "confirm": None, "facts": [], "notes": []} for n in range(1, 13)}

    def facts(n, *items):
        out[n]["facts"].extend(items)

    # R3
    applies = []
    if de.get("claimed") is not False:
        applies.append(f"de_identification.claimed = {_q(de.get('claimed'))}")
    elif not (_only(de, ("claimed", "tier")) and de.get("tier") in ("not-applicable", "none")):
        applies.append("de_identification.claimed = false, but the block also states " +
                       ", ".join(f"{k} = {_q(de[k])}" if not isinstance(de[k], (dict, list)) else k for k in de if k != "claimed"))
    if hd.get("present") is not False:
        applies.append(f"health_data.present = {_q(hd.get('present'))} (both 164.514(b) methods are de-identification; R3's evidence line names them)")
    if syn_present and syn.get("seed_held_personal_data") != "no":
        applies.append(f"synthetic data whose seed may hold personal data: synthetic_data.seed_held_personal_data = {_q(syn.get('seed_held_personal_data'))}")
    if sen_present:
        if sen.get("de_identification") != "not-present":
            applies.append("sensor records in which people, places or location were recorded: sensor_records.de_identification = "
                           + (_q(sen.get("de_identification")) if isinstance(sen.get("de_identification"), str) else "completed"))
        if sen.get("private_space_permission") != "not-present":
            applies.append(f"sensor records captured in a private space: sensor_records.private_space_permission = {_q(sen.get('private_space_permission'))}")
        if sen.get("physiological_signals") != "not-present":
            applies.append("sensor records carrying a person's physiological signals: sensor_records.physiological_signals = "
                           + (_q(sen.get("physiological_signals")) if isinstance(sen.get("physiological_signals"), str) else "stated"))
    if rl_present and rl.get("contains_personal_data") != "no":
        applies.append(f"an RL environment that may contain personal data: rl_environment.contains_personal_data = {_q(rl.get('contains_personal_data'))}")
    if not applies:
        out[3]["na"] = True
        facts(3, f"de_identification = {_q(de)}", "health_data.present = false",
              "synthetic_data: " + ("none present" if not syn_present else 'seed_held_personal_data = "no"'),
              "sensor_records: " + ("none present" if not sen_present else "nobody, no private space and no physiological signal recorded"),
              "rl_environment: " + ("none present" if not rl_present else 'contains_personal_data = "no"'))
    else:
        facts(3, *applies)
        if de.get("tier") == "not-applicable":
            out[3]["notes"].append('The vendor declares tier "not-applicable" though a paragraph of R3 applies (above).')
    if de.get("tier") and de.get("tier") != "not-applicable" and not out[3]["na"]:
        out[3]["notes"].append(f'The vendor declares the R3 tier "{de.get("tier")}"; the buyer scores the tier the evidence supports.')

    # R4
    at = doc.get("attestation") or {}
    if at.get("offered") is False and _only(at, ("offered",)):
        out[4]["na"] = True
        facts(4, "attestation.offered = false")
    else:
        facts(4, f"attestation.offered = {_q(at.get('offered'))}" + ("" if at.get("offered") is not False else
              ", but the block also names " + ", ".join(k for k in at if k != "offered")))

    # R6
    comps = [c for c in (doc.get("components") or []) if isinstance(c, dict)]
    comp_hi = [c.get("component_id") for c in comps if c.get("contains_health_information") is True]
    phys = sen.get("physiological_signals") if sen_present else "not-present"
    hd_clear = hd.get("present") is False and _only(hd, ("present",))
    if hd_clear and not comp_hi and (phys == "not-present" or (isinstance(phys, dict) and phys.get("health_information") == "no")):
        out[6]["na"] = True
        facts(6, "health_data.present = false", "no component has contains_health_information = true",
              "sensor_records: " + ("none present" if not sen_present else
                                    "no physiological signal recorded" if phys == "not-present" else
                                    f'physiological signals {_q(phys.get("signals"))} classified health_information = "no"'))
        if isinstance(phys, dict):
            out[6]["confirm"] = ("R6, for sensor records: the vendor states its classification and the buyer's counsel judges it. "
                                 "The row is N/A as the vendor classifies the signals; counsel confirms.")
    else:
        if not hd_clear:
            facts(6, f"health_data = {_q(hd)}")
        if comp_hi:
            facts(6, "contains_health_information = true on " + ", ".join(map(str, comp_hi)))
        if phys != "not-present" and not (isinstance(phys, dict) and phys.get("health_information") == "no"):
            facts(6, f"sensor_records.physiological_signals = {_q(phys)}")

    # R7
    term = doc.get("term") or {}
    if term.get("kind") == "one-time" and _only(term, ("kind",)) and "expires_at" not in doc and not rl_present and not sen_present:
        out[7]["na"] = True
        facts(7, 'term.kind = "one-time"', "no re-measurement interval, change log or expiry stated", "rl_environment: none present", "sensor_records: none present")
    else:
        facts(7, f"term = {_q(term)}", *([f"expires_at = {_q(doc['expires_at'])}"] if "expires_at" in doc else []),
              *(["an RL environment is present (R7's sentences on its builds)"] if rl_present else []),
              *(["sensor records are present (R7's sentence on recalibration and hardware changes)"] if sen_present else []))

    # R8
    ev = doc.get("evaluation_use") or {}
    if ev.get("intended_for_evaluation") is False and _only(ev, ("intended_for_evaluation",)) and not syn_present and not rl_present:
        out[8]["na"] = True
        facts(8, "evaluation_use.intended_for_evaluation = false", "synthetic_data: none present", "rl_environment: none present")
    else:
        facts(8, f"evaluation_use = {_q(ev)}",
              *(["synthetic data is present (R8's paragraph on it applies whatever the intended use)"] if syn_present else []),
              *(["an RL environment is present"] if rl_present else []))

    # R11
    fd = doc.get("financial_data") or {}
    search = fd.get("search_performed")
    blocks = [k for k in ("account_data", "financial_institution_npi", "consumer_report") if k in fd]
    if fd.get("classes") == [] and not blocks and isinstance(search, str) and search.strip():
        out[11]["na"] = True
        facts(11, "financial_data.classes = []", f"financial_data.search_performed = {_q(search)}")
        out[11]["confirm"] = ("Part 5 asks that the search that supports that answer is recorded. The row is N/A as "
                              "declared; the buyer reads the recorded search, quoted on this row, and confirms it supports the answer.")
    else:
        facts(11, f"financial_data.classes = {_q(fd.get('classes'))}", *([f"blocks present: {', '.join(blocks)}"] if blocks else []),
              *([f"financial_data.search_performed = {_q(search)}"] if search else []))

    # R12
    if not rl_present:
        out[12]["na"] = True
        facts(12, "rl_environment.present = false")
    elif rl.get("traces_leave_buyer_systems") is False and rl.get("delivery_form") == "delivered" and "hosted_traces" not in rl:
        out[12]["na"] = True
        facts(12, "rl_environment.traces_leave_buyer_systems = false", 'rl_environment.delivery_form = "delivered"', "no hosted_traces block")
    else:
        facts(12, f"rl_environment.traces_leave_buyer_systems = {_q(rl.get('traces_leave_buyer_systems'))}",
              f"rl_environment.delivery_form = {_q(rl.get('delivery_form'))}", *(["a hosted_traces block is present"] if "hosted_traces" in rl else []))
        if rl.get("traces_leave_buyer_systems") is False:
            out[12]["notes"].append("The vendor answers that no trace leaves the buyer's systems, and the declaration also "
                                    "says otherwise (above): the buyer reads both answers.")

    # Notes Part 5 asks for
    if sen_present:
        out[1]["notes"].append("Sensor records are present: R1 is scored at the lower of the general tier and the sensor-record "
                               "block's tier, and Notes records both. The consent and de-identification records in that block's "
                               "A line count toward R1 only.")
    if (doc.get("human_data") or {}).get("made_to_order") is True:
        out[2]["notes"].append("Human data made to order is present: R2 is scored at the lower of the general tier and the "
                               "contributor agreements tier, and Notes records both.")
    bound = (doc.get("deletion_propagation") or {}).get("log_bound_to_manifest")
    out[9]["notes"].append("Question 11, last part (log bound to this delivery's manifest hash): "
                           + ({True: "yes", False: "no"}.get(bound, "not stated in the declaration")) + ". Changes no score.")
    return out


def build(doc_path):
    """The sheet as data. A declaration that does not validate gets no sheet: its check result comes back instead.
    The sheet, its hash and its rows all come from the one copy of the declaration the validator checked."""
    code, lines, findings, raw, doc = check.run(doc_path)
    head = {"tool": f"dataraisonne {__version__}", "standard": STANDARD, "schema": sealed.schema().get("$id"),
            "declaration": str(doc_path), "declaration_sha256": hashlib.sha256(raw).hexdigest() if raw is not None else None,
            "valid": code == 0}
    if code != 0:
        head.update(exit=code, check=lines)
        return code, head
    names = text.sheet_rows()
    res = assess(doc)
    rows, na, confirm = [], [], []
    for n in range(1, 13):
        r = res[n]
        row = {"requirement": f"R{n}", "row": names[n], "scale": "met (3) or not met (0)" if n in MET_SCALE else "none 0, D 1, M 2, A 3",
               "not_applicable": r["na"], "tier_reached": "N/A" if r["na"] else None,
               "reason": (f"Part 5: N/A for R{n} when {NA_RULE[n]}." if r["na"] else None),
               "confirm": r["confirm"], "declared": r["facts"], "notes": r["notes"], "link": f"{SITE}/v0.1/r{n}/"}
        if r["na"]:
            na.append(f"R{n}")
        if r["confirm"]:
            confirm.append(f"R{n}")
        rows.append(row)
    applicable = 12 - len(na)
    head.update(rows=rows, not_applicable=na, to_confirm=confirm, applicable=applicable, maximum=3 * applicable, total=None,
                thresholds_used=None, scored_by=None,
                rule=('Part 5: "Score each requirement at the tier the evidence supports." "An assertion recorded against any '
                      'requirement caps that requirement at 0 until the vendor withdraws it or replaces it with a declared answer." '
                      "Data Raisonné: every N/A rests on the vendor's declared answers, and the buyer may score any row the evidence shows applies."))
    return 0, head


def _md(cell):
    """A table cell: vendor text can carry no Markdown, HTML or table syntax into the sheet."""
    out = []
    for ch in str(cell).replace("\n", " "):
        out.append("&lt;" if ch == "<" else "&gt;" if ch == ">" else "&amp;" if ch == "&" else
                   "\\" + ch if ch in "\\`*_[]()#!|~" else ch)
    return "".join(out)


def render(sheet, fmt="text"):
    if fmt == "json":
        return json.dumps(sheet, indent=2, ensure_ascii=False)
    rows = sheet["rows"]
    if fmt in ("md", "csv"):
        table = [["Requirement", "Tier reached (D, M, A, none, met, not met, N/A)", "Evidence present (yes or no)",
                  "Assertion recorded (yes or no)", "Notes"]]
        for r in rows:
            notes = (([r["reason"]] if r["reason"] else []) + ([r["confirm"]] if r["confirm"] else [])
                     + (["Declared: " + "; ".join(r["declared"]) + "."] if r["declared"] else []) + r["notes"])
            table.append([r["row"], r["tier_reached"] or "", "", "", " ".join(notes)])
        table.append(["Total and maximum (applicable requirements only)", f"of {sheet['maximum']}", "", "",
                      f"Applicable: {sheet['applicable']}. Not applicable: {', '.join(sheet['not_applicable']) or 'none'}."])
        table.append(["Thresholds used", "", "", "", ""])
        table.append(["Scored by; date", "", "", "", ""])
        if fmt == "csv":
            buf = io.StringIO()
            w = csv.writer(buf, lineterminator="\n")
            w.writerows(table)
            w.writerow([text.ATTRIBUTION])
            return buf.getvalue()
        out = [f"Scoring sheet, {STANDARD} Part 5 · declaration {_md(sheet['declaration'])} (SHA-256 {sheet['declaration_sha256']}) · "
               f"prepared by {sheet['tool']}", ""]
        out.append("| " + " | ".join(table[0]) + " |")
        out.append("|" + "---|" * len(table[0]))
        for t in table[1:]:
            out.append("| " + " | ".join(_md(c) for c in t) + " |")
        out += ["", sheet["rule"], "", text.ATTRIBUTION]
        return "\n".join(out) + "\n"
    out = [f"{STANDARD} Part 5 scoring sheet, prepared from the declaration",
           f"Declaration: {sheet['declaration']}  SHA-256 {sheet['declaration_sha256']}",
           f"Schema: {sheet['schema']} (valid)", ""]
    for r in rows:
        out.append(f"{r['row']}: " + (("N/A, for the buyer to confirm" if r["confirm"] else "N/A") if r["not_applicable"]
                                      else f"for the buyer to score ({r['scale']})"))
        if r["reason"]:
            out.append(f"    {r['reason']}")
        if r["confirm"]:
            out.append(f"    To confirm: {r['confirm']}")
        for d in r["declared"]:
            out.append(f"    Declared: {d}")
        for n in r["notes"]:
            out.append(f"    Note: {n}")
    out += ["", f"Applicable: {sheet['applicable']} of 12. Maximum: {sheet['maximum']}. Total: for the buyer, once each row is scored.",
            sheet["rule"], "", text.ATTRIBUTION]
    return "\n".join(out) + "\n"


def main(doc_path, fmt="text"):
    try:
        code, sheet = build(doc_path)
    except sealed.SealBroken as e:
        import sys
        print(str(e), file=sys.stderr)
        return 2
    if code != 0:
        if fmt == "json":
            print(json.dumps(sheet, indent=2, ensure_ascii=False))
        else:
            for line in sheet["check"]:
                print(line)
            print("No sheet: the validator cannot run (see above)." if code == 2 else
                  "No sheet: the declaration does not validate. Run dataraisonne check for each finding with its requirement.")
        return code
    print(render(sheet, fmt), end="")
    return 0
