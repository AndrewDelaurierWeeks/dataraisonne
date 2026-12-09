import json

from dataraisonne import sealed, score, text, where


def test_requirements_cut_at_headings():
    for n in range(1, 13):
        body = text.requirement(n)
        assert body.startswith(f"### R{n} ")
        assert body.count("\n### ") == 0
    assert "**Tiers.**" in text.requirement(3)


def test_part_4_has_25_questions_and_part_5_has_12_rows():
    assert sorted(text.questions()) == list(range(1, 26))
    assert sorted(text.sheet_rows()) == list(range(1, 13))
    assert text.sheet_rows()[12] == "R12 Hosted environments"


def test_pack_is_word_for_word():
    md = sealed.text("TDLS-AI-v0.1.md")
    p4 = md[md.index("## 4. "):md.index("## 5. ")].strip()
    p5 = md[md.index("## 5. "):md.index("## 6. ")].strip()
    assert p4 in text.pack() and p5 in text.pack()
    assert text.pack().endswith("\n" + text.LICENSE_LINE + "\n")


def test_citations_follow_part_4_table():
    q = text.questions()
    for pattern, reqs, qs in where.MAP:
        for n in qs:
            listed = q[n]["requirements"]
            if listed != "all":
                assert any(f"R{r}" in listed.replace(" ", "").split(",") for r in reqs), (pattern, reqs, n, listed)


def test_example_sheet(tmp_path):
    p = tmp_path / "e.json"
    p.write_text(sealed.text("example-declaration.json"))
    code, sheet = score.build(p)
    assert code == 0
    assert sheet["not_applicable"] == ["R4", "R6", "R8", "R11", "R12"]
    assert sheet["maximum"] == 21 and sheet["total"] is None
    md = score.render(sheet, "md")
    assert "| R4 Independence of attestation | N/A |" in md


def test_invalid_declaration_gets_no_sheet(tmp_path):
    d = json.loads(sealed.text("example-declaration.json"))
    del d["signature"]
    p = tmp_path / "x.json"
    p.write_text(json.dumps(d))
    code, sheet = score.build(p)
    assert code == 1 and "rows" not in sheet
