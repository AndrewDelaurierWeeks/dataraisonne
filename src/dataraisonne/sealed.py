"""The bundled files, carried byte for byte from the published venue and checked by SHA-256 on every run.

Venue: https://github.com/AndrewDelaurierWeeks/data-licensing-standard, commit de671fb7d37a0aff6b5c247635004bf6b41facec.
The SHA-256 of TDLS-AI-v0.1.md is the source hash time-stamped under RFC 3161 at publication.
Each file is read once and only the bytes that were hashed are used: the validator is compiled from those bytes
(no import system, no bytecode cache), and the schema the validator reads is a private copy of those bytes.
"""
import hashlib
import json
import types
from pathlib import Path

VENUE_COMMIT = "de671fb7d37a0aff6b5c247635004bf6b41facec"
SHA256 = {
    "TDLS-AI-v0.1.md": "e2a4c2f89cb919f0757333c8b96200dd389d23674a35e627c2e5e4cc4ae29ea1",
    "tdls-ai-vendor-declaration.schema.json": "7abafb0f17069c25e3576fc80aba148976a4f061f21af1f0a91d973cc81653ba",
    "example-declaration.json": "5fb0cdc4fe3ce1873d83be3566b96d5bd892c70302e93e4fec18d6374c4f0071",
    "validate.py": "d284243608edd1ce4be6e2a3f8627a6185e17eef0bfe2e77547df990c33b39d6",
    "crosswalk-0.3.0.json": "edd3995f5f400eb55a570be690797c6d4de8fd1cead145b17b7e5abf603737cc",
}
DATA = Path(__file__).with_name("data")
_BYTES = {}


class SealBroken(Exception):
    """A bundled file is missing or differs from the published bytes."""


def data(name):
    """The file's bytes, read once and checked against the published SHA-256."""
    if name not in _BYTES:
        try:
            raw = (DATA / name).read_bytes()
        except OSError as e:
            raise SealBroken(f"bundled file {name} cannot be read: {e.strerror}; reinstall dataraisonne") from None
        got = hashlib.sha256(raw).hexdigest()
        if got != SHA256[name]:
            raise SealBroken(f"bundled file {name} differs from the published file (SHA-256 {got}); reinstall dataraisonne")
        _BYTES[name] = raw
    return _BYTES[name]


def verify_all():
    """Check every bundled file. Raises SealBroken on the first that fails."""
    for name in SHA256:
        data(name)
    return dict(SHA256)


def text(name):
    return data(name).decode("utf-8")


def schema():
    return json.loads(text("tdls-ai-vendor-declaration.schema.json"))


def write_schema(directory):
    """A private copy of the verified schema bytes, for the validator to read."""
    p = Path(directory) / "tdls-ai-vendor-declaration.schema.json"
    p.write_bytes(data("tdls-ai-vendor-declaration.schema.json"))
    return p


def validator_module():
    """The v0.1 validate.py, compiled from the verified bytes and run as a module of its own, unchanged."""
    mod = types.ModuleType("tdls_ai_validate")
    mod.__file__ = str(DATA / "validate.py")
    exec(compile(data("validate.py"), mod.__file__, "exec"), mod.__dict__)
    return mod
