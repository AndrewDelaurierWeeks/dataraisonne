"""dataraisonne: the command line."""
import argparse
import sys

from . import STANDARD, __version__, badge, check, mcp, score, sealed, text


def main(argv=None):
    ap = argparse.ArgumentParser(prog="dataraisonne", description=f"Data Raisonné {__version__}: checks a {STANDARD} vendor "
                                 "declaration and fills Part 5's sheet from what it declares. The buyer scores the evidence.")
    ap.add_argument("--version", action="version", version=f"dataraisonne {__version__} ({STANDARD}, schema 0.3.0)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check a declaration with the v0.1 validator; each finding names its requirement and question")
    c.add_argument("declaration")
    c.add_argument("--format", choices=["text", "plain", "json"], default="text",
                   help="plain prints exactly what the v0.1 validate.py prints")
    s = sub.add_parser("score", help="Part 5's sheet for a valid declaration, with its not applicable rows filled in")
    s.add_argument("declaration")
    s.add_argument("--format", choices=["text", "md", "csv", "json"], default="text")
    r = sub.add_parser("requirement", help="one requirement, word for word")
    r.add_argument("number", help="1 to 12, or R1 to R12")
    sub.add_parser("questionnaire", help="Part 4, word for word")
    sub.add_parser("scoring", help="Part 5, word for word")
    sub.add_parser("pack", help="Parts 4 and 5 word for word, with attribution, for a buyer's procurement documents")
    sub.add_parser("example", help="the example declaration from the standard")
    v = sub.add_parser("convert", help="the v0.1 validator's conversion of an OASIS Data Provenance record into a partial declaration")
    v.add_argument("record")
    b = sub.add_parser("badge", help="an SVG for a declaration that passes check (form only)")
    b.add_argument("declaration")
    b.add_argument("-o", "--output")
    sub.add_parser("verify", help="check the bundled files against the SHA-256 values the tool records for the venue")
    sub.add_parser("mcp", help="run the Model Context Protocol server on standard input and output")
    a = ap.parse_args(argv)
    try:
        sealed.verify_all()
        if a.cmd == "check":
            return check.main(a.declaration, a.format)
        if a.cmd == "score":
            return score.main(a.declaration, a.format)
        if a.cmd == "requirement":
            print(text.requirement(a.number.upper().lstrip("R")))
        elif a.cmd == "questionnaire":
            print(text.part(4))
        elif a.cmd == "scoring":
            print(text.part(5))
        elif a.cmd == "pack":
            print(text.pack(), end="")
        elif a.cmd == "example":
            sys.stdout.write(sealed.text("example-declaration.json"))
        elif a.cmd == "convert":
            try:
                return sealed.validator_module().from_oasis(a.record)
            except SystemExit as e:
                return e.code if isinstance(e.code, int) else 2
        elif a.cmd == "badge":
            return badge.main(a.declaration, a.output)
        elif a.cmd == "verify":
            for name, p in sealed.verify_all().items():
                print(f"{sealed.SHA256[name]}  {name}")
            print(f"All {len(sealed.SHA256)} bundled files match the SHA-256 values this tool records for venue commit "
                  f"{sealed.VENUE_COMMIT[:7]}. Nothing was fetched.")
        elif a.cmd == "mcp":
            return mcp.main()
    except sealed.SealBroken as e:
        print(str(e), file=sys.stderr)
        return 2
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
