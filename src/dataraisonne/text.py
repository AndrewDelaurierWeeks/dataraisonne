"""Sections of the sealed text, cut at its own headings and printed word for word."""
import re
from . import SITE, STANDARD, sealed

LICENSE_LINE = "Parts 4 and 5 are licensed under CC BY 4.0: https://creativecommons.org/licenses/by/4.0/"

ATTRIBUTION = ("From The Data Licensing Standard for AI (TDLS-AI) v0.1 (Weeks, 2026), CC BY 4.0. "
               "The thresholds, and the judgment on any dataset, are the buyer's; the document contains no legal advice.")


def _lines():
    return sealed.text("TDLS-AI-v0.1.md").splitlines()


def _cut(start, stop):
    out, on = [], False
    for line in _lines():
        if on and stop(line):
            break
        if not on and start(line):
            on = True
        if on:
            out.append(line)
    return "\n".join(out).strip()


def requirement(n):
    n = int(n)
    if not 1 <= n <= 12:
        raise ValueError("TDLS-AI v0.1 has Requirements 1 to 12")
    body = _cut(lambda l: l.startswith(f"### R{n} "), lambda l: l.startswith("### ") or l.startswith("## "))
    return f"{body}\n\n{STANDARD} R{n}: {SITE}/v0.1/r{n}/"


def part(n):
    body = _cut(lambda l: l.startswith(f"## {n}. "), lambda l: l.startswith(f"## {n + 1}. "))
    return f"{body}\n\n{SITE}/v0.1/part-{n}/"


def questions():
    """Part 4's table: number, question, requirements, answer format."""
    rows = {}
    for line in part(4).splitlines():
        m = re.match(r"^\| (\d+) \| (.*) \| (.*) \| (.*) \|$", line)
        if m:
            rows[int(m.group(1))] = {"question": m.group(2), "requirements": m.group(3), "answer_format": m.group(4)}
    return rows


def sheet_rows():
    """Part 5's rows R1 to R12, named as the sheet names them."""
    rows = {}
    for line in part(5).splitlines():
        m = re.match(r"^\| (R(\d+) [^|]+?) \|", line)
        if m:
            rows[int(m.group(2))] = m.group(1)
    return rows


def pack():
    """Parts 4 and 5 word for word, as Part 7 allows a buyer to reproduce them, with the links and the address of
    their license, which CC BY 4.0 asks a copy to carry or link."""
    return (part(4) + "\n\n" + part(5) + "\n\n"
            + "Each requirement: " + ", ".join(f"R{n} {SITE}/v0.1/r{n}/" for n in range(1, 13)) + "\n"
            + LICENSE_LINE + "\n")
