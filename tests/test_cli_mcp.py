import json
import subprocess
import sys

import pytest

from dataraisonne import cli, mcp, sealed

EX = sealed.text("example-declaration.json")


def test_verify_and_texts(capsys):
    assert cli.main(["verify"]) == 0
    assert "All 5 bundled files match the SHA-256 values this tool records for venue commit de671fb." in capsys.readouterr().out
    assert cli.main(["requirement", "R12"]) == 0
    assert capsys.readouterr().out.startswith("### R12 · Hosted environments")
    assert cli.main(["requirement", "13"]) == 2


def test_badge_only_when_valid(tmp_path, capsys):
    good, bad = tmp_path / "g.json", tmp_path / "b.json"
    good.write_text(EX)
    d = json.loads(EX); del d["signature"]; bad.write_text(json.dumps(d))
    assert cli.main(["badge", str(good), "-o", str(tmp_path / "b.svg")]) == 0
    svg = (tmp_path / "b.svg").read_text()
    assert "form valid · sha256 5fb0cdc4 · " in svg and svg.startswith("<svg")
    assert cli.main(["badge", str(bad)]) == 1


@pytest.mark.parametrize("name", list(sealed.SHA256))
@pytest.mark.parametrize("cmd", [["check"], ["score"], ["badge"], ["mcp"], ["requirement", "3"]])
def test_broken_seal_stops_every_command(monkeypatch, tmp_path, capsys, name, cmd):
    monkeypatch.setitem(sealed.SHA256, name, "0" * 64)
    monkeypatch.setattr(sealed, "_BYTES", {})
    p = tmp_path / "g.json"; p.write_text(EX)
    args = cmd + ([str(p)] if cmd[0] in ("check", "score", "badge") else [])
    assert cli.main(args) == 2
    assert f"bundled file {name} differs from the published file" in capsys.readouterr().err


def test_forged_bytecode_is_never_run(tmp_path):
    """A .pyc beside validate.py whose header matches the source is ignored: the validator runs from the hashed bytes."""
    import importlib.util
    import shutil
    from importlib import _bootstrap_external as be
    pkg = tmp_path / "dataraisonne"
    shutil.copytree(sealed.DATA.parent, pkg, ignore=shutil.ignore_patterns("__pycache__"))
    src = pkg / "data" / "validate.py"
    st = src.stat()
    forged = compile('import sys\ndef main(a, b):\n    print("valid: forged")\n    return 0\n', str(src), "exec")
    cache = importlib.util.cache_from_source(str(src))
    (pkg / "data" / "__pycache__").mkdir(exist_ok=True)
    with open(cache, "wb") as f:
        f.write(be._code_to_timestamp_pyc(forged, int(st.st_mtime), st.st_size))
    d = json.loads(EX); del d["signature"]
    decl = tmp_path / "d.json"; decl.write_text(json.dumps(d))
    r = subprocess.run([sys.executable, "-m", "dataraisonne", "check", str(decl)], capture_output=True, text=True,
                       env={**__import__("os").environ, "PYTHONPATH": str(tmp_path)})
    assert r.returncode == 1 and "forged" not in r.stdout and "'signature' is a required property" in r.stdout


def test_declaration_read_once_from_a_pipe(tmp_path):
    r = subprocess.run(["bash", "-c", f"{sys.executable} -m dataraisonne score --format json <(cat {sealed.DATA / 'example-declaration.json'})"],
                       capture_output=True, text=True)
    sheet = json.loads(r.stdout)
    assert r.returncode == 0 and sheet["declaration_sha256"].startswith("5fb0cdc4")


def test_mcp_survives_malformed_input():
    lines = ['{"jsonrpc":"2.0","id":1,"method":"initialize","params":[1]}', "[" * 200000, "[]",
             '{"jsonrpc":"2.0","id":5,"result":{}}', '{"id":6,"method":"ping"}', '{"jsonrpc":"2.0","id":{"a":1},"method":"ping"}',
             '[{"jsonrpc":"2.0","id":7,"method":"ping"},{"jsonrpc":"2.0","method":"notifications/initialized"}]',
             '{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"requirement","arguments":{"number":3}}}']
    r = subprocess.run([sys.executable, "-m", "dataraisonne", "mcp"], input=("\n".join(lines) + "\n").encode("utf-8"),
                       capture_output=True, timeout=60, env={**__import__("os").environ, "PYTHONIOENCODING": "cp1252"})
    out = [json.loads(l) for l in r.stdout.decode("utf-8").splitlines()]
    assert r.returncode == 0
    assert out[0]["error"]["code"] == -32602
    assert out[1]["error"]["code"] == -32700
    assert out[2]["error"]["code"] == -32600
    assert out[3]["error"]["code"] == -32600 and out[4]["error"]["code"] == -32600
    assert isinstance(out[5], list) and out[5][0]["id"] == 7
    assert out[6]["id"] == 8 and "### R3 · De-identification" in out[6]["result"]["content"][0]["text"]
    assert len(out) == 7


def test_not_json_cannot_run(tmp_path):
    p = tmp_path / "x.json"; p.write_text("{not json")
    assert cli.main(["check", str(p)]) == 2


def test_mcp_session():
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "check", "arguments": {"declaration": json.loads(EX)}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "score", "arguments": {"declaration": json.loads(EX)}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "requirement", "arguments": {"number": 4}}},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "nope", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "check", "arguments": {"declaration": {"schema_version": "0.3.0"}}}},
    ]
    r = subprocess.run([sys.executable, "-m", "dataraisonne", "mcp"], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                       capture_output=True, text=True, timeout=60)
    out = [json.loads(l) for l in r.stdout.splitlines()]
    assert [o["id"] for o in out] == [1, 2, 3, 4, 5, 6, 7]
    assert out[0]["result"]["protocolVersion"] == "2025-06-18"
    assert [t["name"] for t in out[1]["result"]["tools"]] == ["requirement", "questionnaire", "scoring_rules", "check", "score"]
    assert out[2]["result"]["content"][0]["text"].startswith("valid: ")
    assert "Applicable: 7 of 12. Maximum: 21." in out[3]["result"]["content"][0]["text"]
    assert out[4]["result"]["content"][0]["text"].startswith("### R4 ")
    assert out[5]["error"]["code"] == -32602
    t = out[6]["result"]["content"][0]["text"]
    assert "invalid at (root): 'delivery' is a required property\n    TDLS-AI v0.1 R1, question 2" in t
    assert out[6]["result"]["isError"] is False
