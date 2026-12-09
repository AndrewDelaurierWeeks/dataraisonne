"""badge: an SVG for a declaration that passes check. Its visible text names the form check, the file and the date."""
import datetime
import hashlib
import sys
from html import escape

from . import check

LEFT = "TDLS-AI schema 0.3.0"


def svg(sha256, day):
    right = f"form valid · sha256 {sha256[:8]} · {day}"
    lw, rw = 7 * len(LEFT) + 14, 7 * len(right) + 14
    title = escape(f"The v0.1 validator found this declaration valid against TDLS-AI schema 0.3.0 on {day}. "
                   f"Declaration SHA-256 {sha256}. The form only: the buyer scores the answers under Part 5.")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{lw + rw}" height="20" role="img" aria-label="{escape(LEFT)}: {escape(right)}">'
            f"<title>{title}</title>"
            f'<rect width="{lw}" height="20" fill="#14171a"/><rect x="{lw}" width="{rw}" height="20" fill="#1f5a3a"/>'
            f'<g fill="#fbfaf6" font-family="Verdana,DejaVu Sans,sans-serif" font-size="11" text-anchor="middle">'
            f'<text x="{lw / 2:.0f}" y="14">{escape(LEFT)}</text><text x="{lw + rw / 2:.0f}" y="14">{escape(right)}</text></g></svg>\n')


def main(doc_path, out=None):
    code, lines, _, raw, _ = check.run(doc_path)
    if code != 0:
        for line in lines:
            print(line, file=sys.stderr)
        print("No badge: the declaration does not validate.", file=sys.stderr)
        return code
    data = svg(hashlib.sha256(raw).hexdigest(), datetime.datetime.now(datetime.timezone.utc).date().isoformat())
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(data)
        print(f"wrote {out}")
    else:
        sys.stdout.write(data)
    return 0
