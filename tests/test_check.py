"""check gives the v0.1 validator's exit code and lines on every mutation of the example, and cites each finding."""
import copy
import json
import subprocess
import sys

import pytest

from dataraisonne import check, sealed

EXAMPLE = json.loads(sealed.text("example-declaration.json"))


def _paths(node, at=()):
    if isinstance(node, dict):
        for k, v in node.items():
            yield at + (k,)
            yield from _paths(v, at + (k,))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield at + (i,)
            yield from _paths(v, at + (i,))


def _set(doc, path, value=None, delete=False):
    d = copy.deepcopy(doc)
    node = d
    for p in path[:-1]:
        node = node[p]
    if delete:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return d


def mutations():
    yield "example", EXAMPLE
    for p in _paths(EXAMPLE):
        if isinstance(p[-1], str):
            yield f"delete {'/'.join(map(str, p))}", _set(EXAMPLE, p, delete=True)
        yield f"null {'/'.join(map(str, p))}", _set(EXAMPLE, p, None)
        yield f"number {'/'.join(map(str, p))}", _set(EXAMPLE, p, 12345)
    for k, v in {"synthetic_data": {"present": True}, "human_data": {"made_to_order": True},
                 "sensor_records": {"present": True}, "rl_environment": {"present": True, "delivery_form": "hosted"},
                 "attestation": {"offered": True}, "health_data": {"present": True},
                 "financial_data": {"classes": ["account-data", "consumer-report"]},
                 "term": {"kind": "feed"}, "evaluation_use": {"intended_for_evaluation": True}}.items():
        yield f"form {k}", _set(EXAMPLE, (k,), v)
    yield "tier attested", _set(EXAMPLE, ("de_identification", "tier"), "independently-attested")
    yield "residual none", _set(EXAMPLE, ("de_identification", "residual"), "None.")
    yield "token refused", _set(EXAMPLE, ("evidence_package", "timestamp_token"), False)
    yield "date form", _set(EXAMPLE, ("de_identification", "measured_on", "measured_at"), "20261020")
    yield "sha-512 short", _set(EXAMPLE, ("delivery", "hash_algorithm"), "sha-512")
    yield "root array", []


CASES = list(mutations())


def sealed_run(tmp_path, doc):
    p = tmp_path / "d.json"
    p.write_text(json.dumps(doc))
    sealed.verify_all()
    r = subprocess.run([sys.executable, "-I", str(sealed.DATA / "validate.py"), str(sealed.DATA / "tdls-ai-vendor-declaration.schema.json"), str(p)],
                       capture_output=True, text=True)
    return p, r.returncode, r.stdout.splitlines()


@pytest.mark.parametrize("name,doc", CASES, ids=[c[0] for c in CASES])
def test_same_verdict_and_lines(tmp_path, name, doc):
    p, code, lines = sealed_run(tmp_path, doc)
    got_code, got_lines, findings, raw, parsed = check.run(p)
    assert got_code == code
    assert got_lines == lines
    if code == 1:
        assert [f["line"] for f in findings] == lines
        assert all(f["cite"] for f in findings), [f["line"] for f in findings if not f["cite"]]


def test_mutation_count():
    assert len(CASES) > 150
