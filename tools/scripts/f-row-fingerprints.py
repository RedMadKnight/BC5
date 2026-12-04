#!/usr/bin/env python3
"""f-row-fingerprints.py: before a new F-row is named, list the rows and ledger entries that already hold its fingerprints.

Exp 0450 found four F-rows opened as new classes while the same labels, owner values or programs were already in
earlier rows (F946/F949 = F262..F339, F395 = F332, F948 = F918 (3)/F942). Give the new finding's fingerprints (label
and slot addresses, owner values, program addresses, fault addresses, GRBM/CP status words, switch words); the script
prints every F-row of docs/HANDOFF.md, every row of docs/FIXES-LEDGER.md and every experiment README that holds any of
them. Slot words step by 0x400: with --slots, a 0x12004bXXc8 / 0x12004bXX38 address also matches its sibling slots.

Usage: python3 tools/scripts/f-row-fingerprints.py [--slots] 0x12004b77c8 0x9076d6d8c 0x909936c00 ...
"""
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def expand(fps, slots):
    out = set()
    for f in fps:
        f = f.lower()
        out.add(f)
        m = re.fullmatch(r"0x12004b([0-9a-f])([0-9a-f]{3})", f)
        if slots and m:
            low = int(m.group(2), 16) & 0x3FF
            for page in range(0x3000, 0x8000, 0x400):
                out.add("0x12004b%04x" % (page + low))
    return sorted(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in sys.argv[1:] if a != "--slots"]
    if not args:
        print(__doc__)
        return 2
    fps = expand(args, "--slots" in sys.argv)
    hits = 0
    with open(os.path.join(ROOT, "docs", "HANDOFF.md"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\| (F\d+) \|", line)
            if not m:
                continue
            low = line.lower()
            got = [x for x in fps if x in low]
            if got:
                hits += 1
                print(f"{m.group(1):6} {' '.join(got):40} {line[len(m.group(0)):][:140].strip()}")
    led = os.path.join(ROOT, "docs", "FIXES-LEDGER.md")
    if os.path.exists(led):
        with open(led, encoding="utf-8") as f:
            for line in f:
                m = re.match(r"\| ([LR]\d+) \|", line)
                if m and any(x in line.lower() for x in fps):
                    print(f"ledger {m.group(1)}: {line[:160].strip()}")
    ex = os.path.join(ROOT, "experiments")
    for d in sorted(os.listdir(ex)):
        p = os.path.join(ex, d, "README.md")
        if os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as f:
                low = f.read().lower()
            got = [x for x in fps if x in low]
            if got:
                print(f"exp    {d}: {' '.join(got)}")
    print(f"{hits} F-rows hold these fingerprints; if any does, add to that class (and its ledger row) instead of a new one")
    return 0


if __name__ == "__main__":
    sys.exit(main())
