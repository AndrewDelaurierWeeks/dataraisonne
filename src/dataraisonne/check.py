"""check: the v0.1 validator's verdict, word for word, with the requirement and question each finding answers."""
import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from . import STANDARD, sealed, where

FORM_ONLY = (f"This checks the declaration's form against schema 0.3.0. Whether its answers meet each requirement "
             f"is scored by the buyer under {STANDARD} Part 5.")


def _required_name(e):
    """For a missing property, the property's name, so the finding points at the field itself."""
    if e.validator == "required" and isinstance(e.validator_value, list):
        for name in e.validator_value:
            if e.message == f"{name!r} is a required property":
                return name
    return None


@contextlib.contextmanager
def private_copy(doc_path):
    """Read the declaration once. Yields (bytes or None, path to validate). The validator, the hash and the sheet
    all use one private copy of those bytes; when the file cannot be read, the validator is pointed at the
    original path so that it reports the failure in its own words."""
    try:
        with open(doc_path, "rb") as f:
            raw = f.read()
    except OSError:
        yield None, str(doc_path), None
        return
    with tempfile.TemporaryDirectory(prefix="dataraisonne-") as t:
        p = Path(t) / "declaration.json"
        p.write_bytes(raw)
        yield raw, str(p), t


def run(doc_path):
    """Run the v0.1 validator in this process on one private copy of the declaration.

    Returns (exit code, its stdout lines, findings, the bytes validated or None, the parsed declaration or None).
    The exit code and the lines are the v0.1 validate.py's own, with the private copy's path written back as
    the path given. A line the code cannot pair with an error of its own is left without a citation.
    """
    mod = sealed.validator_module()
    with private_copy(doc_path) as (raw, path, tmp):
        with tempfile.TemporaryDirectory(prefix="dataraisonne-schema-") as sd:
            schema_file = str(sealed.write_schema(sd))
            out, err = io.StringIO(), io.StringIO()
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = mod.main(schema_file, path)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 2
            finally:
                fix = (lambda s: s.replace(path, str(doc_path))) if raw is not None else (lambda s: s)
                sys.stderr.write(fix(err.getvalue()))
            lines = [fix(l) for l in out.getvalue().splitlines()]
            doc, findings = None, []
            if code in (0, 1):
                doc = mod.load(path)
            if code == 1:
                from jsonschema import Draft202012Validator, FormatChecker
                v = Draft202012Validator(sealed.schema(), format_checker=FormatChecker())
                errors = sorted(v.iter_errors(doc), key=lambda e: list(e.path))
                for i, line in enumerate(lines):
                    f = {"line": line, "path": None, "message": None, "cite": None, "requirements": [], "questions": []}
                    if i < len(errors):
                        e = errors[i]
                        at = "/".join(str(p) for p in e.path) or "(root)"
                        if line == f"invalid at {at}: {e.message}":
                            ipath = list(e.path)
                            name = _required_name(e)
                            if name is not None:
                                ipath.append(name)
                            reqs, qs = where.lookup(ipath)
                            f.update(path=at, message=e.message, cite=where.cite(ipath),
                                     requirements=[f"R{r}" for r in reqs], questions=list(qs))
                    findings.append(f)
    return code, lines, findings, raw, doc


def main(doc_path, fmt="text"):
    code, lines, findings, _, _ = run(doc_path)
    if fmt == "plain":
        for line in lines:
            print(line)
    elif fmt == "json":
        print(json.dumps({"exit": code, "valid": code == 0, "lines": lines,
                          "findings": [{k: f[k] for k in ("path", "message", "requirements", "questions", "cite")}
                                       for f in findings]}, indent=2, ensure_ascii=False))
    else:
        if code == 1:
            for f in findings:
                print(f["line"])
                if f["cite"]:
                    print("    " + f["cite"])
        else:
            for line in lines:
                print(line)
        if code == 0:
            print(FORM_ONLY)
    return code
