# Data Raisonné

Data Raisonné checks a vendor declaration under The Data Licensing Standard for AI (TDLS-AI) v0.1 and fills the standard's scoring sheet with what the declaration's own fields state. Version 0.1.1, for schema 0.3.0.

It runs the v0.1 validator: the text of `schema/validate.py` published with TDLS-AI v0.1, at commit de671fb of the standard's venue, SHA-256 d284243608edd1ce4be6e2a3f8627a6185e17eef0bfe2e77547df990c33b39d6. The tool carries that file byte for byte and checks its SHA-256 on every run, so its verdict on a declaration is the verdict of that file. Later commits of the venue carry later versions of `validate.py`, from version 0.3.1 at commit 592e0d4 onward, and Data Raisonné 0.1.1 runs none of them. To that verdict it adds the requirement and the question behind each finding, and the rows of Part 5 that the declaration makes not applicable.

## Commands

| Command | What it prints |
|---|---|
| `dataraisonne check declaration.json` | The v0.1 validator's verdict, line for line, with the requirement and question each finding answers where the schema's descriptions or Part 4's table name them, in the citation form of Part 7 and with the page that states it. A field neither names, such as `declaration_id`, is cited by the schema's `$id` and version, as Part 7 cites the schema. Exit 0 valid, 1 invalid, 2 cannot run, as the validator exits. `--format plain` prints exactly what `validate.py` prints; `--format json` gives the same as data. |
| `dataraisonne score declaration.json` | The Part 5 sheet for a valid declaration. Each row the declaration makes not applicable is filled in with Part 5's own reason and the declared fields that meet it. Every other row is left for the buyer to score at the tier the evidence supports. `--format md` and `--format csv` give the sheet in Part 5's columns; `--format json` gives it as data. The validator, the hash on the sheet and the rows all use one copy of the declaration, read once. |
| `dataraisonne requirement 3` | One requirement, word for word, with its page. |
| `dataraisonne questionnaire` | Part 4, word for word. |
| `dataraisonne scoring` | Part 5, word for word. |
| `dataraisonne pack` | Parts 4 and 5 word for word with their attribution, as Part 7 lets a buyer reproduce them in its procurement documents, and a last line with the address of their license, CC BY 4.0. |
| `dataraisonne example` | The standard's example declaration. |
| `dataraisonne convert record.json` | The v0.1 validator's conversion of an OASIS Data Provenance Metadata record into a partial, unsigned declaration. |
| `dataraisonne badge declaration.json -o badge.svg` | An SVG for a declaration that passes `check`. It reads "TDLS-AI schema 0.3.0", then "form valid", the first eight characters of the declaration's SHA-256 and the date of the check. It states the form only. |
| `dataraisonne verify` | The SHA-256 of each bundled file, checked against the values the tool records for the venue's commit de671fb. Every other command makes the same check first and stops with exit 2 if any file differs. |
| `dataraisonne mcp` | A Model Context Protocol server on standard input and output, with five tools: requirement, questionnaire, scoring_rules, check and score. |

## Example

`dataraisonne example > declaration.json` writes the standard's example declaration, which `check` finds valid. The `check` output below is for `no-residual.json`, a copy of it with `de_identification.residual` removed; the `score` output is for the example itself.

```
$ dataraisonne check no-residual.json
invalid at de_identification: 'residual' is a required property
    TDLS-AI v0.1 R3, question 5 · https://datalicensingstandard.org/v0.1/r3/
```

```
$ dataraisonne score declaration.json
TDLS-AI v0.1 Part 5 scoring sheet, prepared from the declaration
...
R4 Independence of attestation: N/A
    Part 5: N/A for R4 when no attestation is offered.
    Declared: attestation.offered = false
...
R11 Financial and payment data: N/A, for the buyer to confirm
    Part 5: N/A for R11 when no component contains or derives from any of its three classes and the search that supports that answer is recorded.
    To confirm: Part 5 asks that the search that supports that answer is recorded. ...
...
Applicable: 7 of 12. Maximum: 21. Total: for the buyer, once each row is scored.
```

## What the sheet fills and what it leaves

Part 5 scores each requirement "at the tier the evidence supports". The evidence is the buyer's to read, so the tool scores no tier. It fills three things:

1. In version 0.1.1, a row is N/A only where the declaration's own fields meet Part 5's condition for it (Part 5 names R3, R4, R6, R7, R8, R11 and R12) and no other field in the same block says otherwise. A field that says "unknown", or a declared field that contradicts the flag, leaves the row with the buyer, with the fields listed. Two N/A rows are marked "for the buyer to confirm": R11, whose condition includes the recorded search, which the buyer reads, and R6 where physiological signals are classified as no health information, a classification R6 gives the buyer's counsel to judge. Every N/A rests on the vendor's declared answers, and the buyer may score any row the evidence shows applies.
2. The maximum: 3 for each applicable requirement.
3. The notes Part 5 asks for: where sensor records or human data made to order bring a second tier paragraph (R1, R2), a note that the requirement is scored at the lower of the two tiers and that Notes records both; and the answer to the last part of question 11, which changes no score.

The tool states nothing about whether a delivery meets the standard, judges no attester's independence, and reads no evidence file.

## Install

```
python3 -m venv .venv
.venv/bin/pip install dataraisonne
.venv/bin/dataraisonne --version
```

Python 3.9 or later. Debian 12 and Ubuntu 24.04 refuse `pip install` into the system Python (PEP 668), so these commands install into a virtual environment. The last prints `dataraisonne 0.1.1 (TDLS-AI v0.1, schema 0.3.0)`. The other commands here assume `.venv/bin` is on the path, as `source .venv/bin/activate` sets it. It needs `jsonschema`, the JSON Schema library the validator runs on, and `rfc3339-validator`, which the validator requires for its date and time check.

## In a GitHub workflow

```yaml
- name: Check the vendor declaration with Data Raisonné 0.1.1
  shell: bash
  env:
    DECLARATION: vendor/declaration.json
  run: |
    python3 -m venv "$RUNNER_TEMP/dataraisonne"
    "$RUNNER_TEMP/dataraisonne/bin/python" -m pip install --quiet dataraisonne==0.1.1 jsonschema==4.26.0 rfc3339-validator==0.1.4
    "$RUNNER_TEMP/dataraisonne/bin/python" -m dataraisonne check -- "$DECLARATION"
    "$RUNNER_TEMP/dataraisonne/bin/python" -m dataraisonne score --format md -- "$DECLARATION" >> "$GITHUB_STEP_SUMMARY"
```

Paste this step into a job that runs on Linux or macOS with Python 3.10 or later as `python3`, the oldest Python that jsonschema 4.26.0 supports. It installs Data Raisonné 0.1.1 from the Python Package Index into a private environment, with jsonschema 4.26.0 and rfc3339-validator 0.1.4 pinned, since those two libraries decide the validator's format checks. The step fails when the declaration does not validate, and writes the Part 5 sheet to the job summary when it does.

## As a Model Context Protocol server

```json
{ "mcpServers": { "dataraisonne": { "command": "dataraisonne", "args": ["mcp"] } } }
```

The server reads the bundled files and the declaration it is handed, writes that declaration to a temporary file it deletes after each call, and sends nothing anywhere. It reads and writes UTF-8, answers each malformed request with a JSON-RPC error, passes over any message that carries no method, and keeps running, and it stops if a bundled file differs from its recorded SHA-256. It answers protocol versions 2025-06-18, 2025-03-26 and 2024-11-05, and offers 2025-06-18 to a client that asks for another. Where `dataraisonne` is not on the client's path, give `command` the full path that `which dataraisonne` prints in the environment where it was installed. A sheet made through the server carries the SHA-256 of the server's own serialization of the declaration, which can differ from the SHA-256 of the vendor's file, and says so.

## Tested

Version 0.1.1 passes 323 tests on Python 3.9, 3.11 and 3.13. On 284 test declarations, most of them the standard's example with one field removed, set to null or set to the number 12345, `check` gives the v0.1 validator's exit code and every one of its lines, and cites every finding. A forged bytecode file placed beside the bundled validator is never run. It also passes Data Touchstone 0.1.0, 47 of 47 cases, a test set by the same author for tools that check and score TDLS-AI v0.1 declarations.

## The bundled files

| File | SHA-256 |
|---|---|
| TDLS-AI-v0.1.md | e2a4c2f89cb919f0757333c8b96200dd389d23674a35e627c2e5e4cc4ae29ea1 |
| tdls-ai-vendor-declaration.schema.json | 7abafb0f17069c25e3576fc80aba148976a4f061f21af1f0a91d973cc81653ba |
| example-declaration.json | 5fb0cdc4fe3ce1873d83be3566b96d5bd892c70302e93e4fec18d6374c4f0071 |
| validate.py | d284243608edd1ce4be6e2a3f8627a6185e17eef0bfe2e77547df990c33b39d6 |
| crosswalk-0.3.0.json | edd3995f5f400eb55a570be690797c6d4de8fd1cead145b17b7e5abf603737cc |

They are the files of the venue at commit de671fb7d37a0aff6b5c247635004bf6b41facec of https://github.com/AndrewDelaurierWeeks/data-licensing-standard, byte for byte. The seal that Part 7 of the standard describes covers TDLS-AI-v0.1.md: its SHA-256 is the source hash time-stamped under RFC 3161 at publication, and https://datalicensingstandard.org/verify/ shows how to check it. The other four files are fixed by that commit. To compare them yourself, in a clone of the venue:

```
git clone https://github.com/AndrewDelaurierWeeks/data-licensing-standard
cd data-licensing-standard
git checkout de671fb
sha256sum TDLS-AI-v0.1.md schema/tdls-ai-vendor-declaration.schema.json schema/example-declaration.json schema/validate.py schema/crosswalk-0.3.0.json
```

The last command prints the five values in the table.

## License

The code is under the MIT License, which provides it as is, without warranty of any kind. The bundled text of the standard is under CC BY 4.0 with the exclusions its Part 7 states; `LICENSE-TEXT.md` lists each bundled file with its license. Nothing here is legal advice. The thresholds, and the judgment on any dataset, are the buyer's.

Andrew Delaurier Weeks, 2026.
