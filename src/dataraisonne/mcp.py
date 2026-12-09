"""mcp: a Model Context Protocol server over stdio (JSON-RPC 2.0, one message per line), with no dependency beyond the check.

Tools: requirement, questionnaire, scoring_rules, check, score. Nothing leaves the machine: the server reads
the bundled files and the declaration it is handed, and writes only to a temporary file it deletes.
"""
import io
import json
import os
import sys
import tempfile

from . import __version__, check, score, sealed, text

SUPPORTED = ["2025-06-18", "2025-03-26", "2024-11-05"]
DECL = {"type": "object", "properties": {"declaration": {"type": "object", "description": "The vendor declaration, as a JSON object."}},
        "required": ["declaration"]}
TOOLS = [
    {"name": "requirement", "description": "The text of one requirement of TDLS-AI v0.1, word for word, with its page.",
     "inputSchema": {"type": "object", "properties": {"number": {"type": "integer", "minimum": 1, "maximum": 12}}, "required": ["number"]}},
    {"name": "questionnaire", "description": "Part 4 of TDLS-AI v0.1, the vendor questionnaire, word for word.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "scoring_rules", "description": "Part 5 of TDLS-AI v0.1, the scoring sheet and its rules, word for word.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "check", "description": "Check a vendor declaration against schema 0.3.0 with the v0.1 validator; each finding names its requirement and question.",
     "inputSchema": DECL},
    {"name": "score", "description": "Part 5's sheet for a valid declaration: rows the declaration makes not applicable, with Part 5's reason; every other row left for the buyer.",
     "inputSchema": DECL},
]


def _with_file(declaration, fn):
    fd, p = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(declaration, f, ensure_ascii=False)
        return fn(p)
    finally:
        os.unlink(p)


PASSED = ("the declaration passed to the server as a JSON object; the SHA-256 is of the server's own serialization "
          "of it and can differ from the SHA-256 of the vendor's file")


def call(name, args):
    if name == "requirement":
        try:
            return text.requirement(int(args.get("number", 0))), False
        except (TypeError, ValueError) as e:
            return str(e) or "number must be 1 to 12", True
    if name == "questionnaire":
        return text.part(4), False
    if name == "scoring_rules":
        return text.part(5), False
    if name in ("check", "score"):
        decl = args.get("declaration")
        if not isinstance(decl, dict):
            return "declaration must be a JSON object", True
        if name == "check":
            def run(p):
                code, lines, findings, _, _ = check.run(p)
                out = []
                for f in findings or [{"line": l, "cite": None} for l in lines]:
                    out.append(f["line"] + (("\n    " + f["cite"]) if f.get("cite") else ""))
                if code == 0:
                    out.append(check.FORM_ONLY)
                return "\n".join(out).replace(p, "the declaration"), code == 2
            return _with_file(decl, run)

        def run(p):
            code, sheet = score.build(p)
            if code != 0:
                return "\n".join(sheet["check"]).replace(p, "the declaration") + "\nNo sheet: the declaration does not validate.", code == 2
            sheet["declaration"] = PASSED
            return score.render(sheet), False
        return _with_file(decl, run)
    raise KeyError(name)


def _error(mid, code, message):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def handle(msg):
    """One JSON-RPC message in, one reply or None out."""
    if not isinstance(msg, dict):
        return _error(None, -32600, "invalid request")
    if "method" not in msg:
        return None  # a response from the client, or something else that is not a request: never answered
    mid = msg.get("id")
    if msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str) or \
            ("id" in msg and (isinstance(mid, bool) or not isinstance(mid, (str, int)))):
        return _error(mid if isinstance(mid, (str, int)) and not isinstance(mid, bool) else None, -32600, "invalid request")
    if "id" not in msg:
        return None  # a notification
    method, params = msg["method"], msg.get("params", {})
    if params is None:
        params = {}
    if not isinstance(params, dict):
        return _error(mid, -32602, "params must be an object")
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": asked if asked in SUPPORTED else SUPPORTED[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "dataraisonne", "version": __version__}}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        args = params.get("arguments") or {}
        if not isinstance(args, dict):
            return _error(mid, -32602, "arguments must be an object")
        try:
            out, err = call(params.get("name"), args)
        except KeyError:
            return _error(mid, -32602, f"unknown tool: {params.get('name')}")
        except sealed.SealBroken:
            raise
        except Exception as e:  # report, do not crash the server
            out, err = f"{type(e).__name__}: {e}", True
        return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": out}], "isError": err}}
    return _error(mid, -32601, f"method not found: {method}")


def reply_to(line):
    try:
        msg = json.loads(line)
    except Exception:  # bad JSON, or JSON nested too deep to parse
        return _error(None, -32700, "parse error")
    try:
        if isinstance(msg, list):
            if not msg:
                return _error(None, -32600, "invalid request")
            replies = [r for r in (handle(m) for m in msg) if r is not None]
            return replies or None
        return handle(msg)
    except sealed.SealBroken:
        raise
    except Exception as e:
        return _error(msg.get("id") if isinstance(msg, dict) and isinstance(msg.get("id"), (str, int)) else None,
                      -32603, f"internal error: {type(e).__name__}")


def main():
    sealed.verify_all()  # a broken seal stops the server before it answers anything
    inp = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")
    out = sys.stdout.buffer
    for line in inp:
        line = line.strip()
        if not line:
            continue
        reply = reply_to(line)
        if reply is not None:
            out.write((json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8"))
            out.flush()
    return 0
