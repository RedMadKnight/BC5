#!/usr/bin/env python3
"""fixes-ledger-check.py: every ACTIVE row of docs/FIXES-LEDGER.md must still be in the code.

The ledger (docs/FIXES-LEDGER.md, exp 0450) maps each bug class to the fix that holds it shut. Each row carries one or
more markers: a switch word or a code identifier, in backticks, in the "Markers" column, separated by " + ". A marker is
"present" when the series of backend/kytyplus-patches (applied in `series` order) adds it more times than it removes it,
or when it appears in backend/src. That is a text check on the patches, not a build: it catches a bake or a cleanup
that drops a fix's code, which is what happened to exp 0430's F3 (F859) and exp 0428's give-up (F867).

Statuses:
  ACTIVE   every marker must be present; a missing one fails the check (exit 1).
  LOST     removed by accident and not yet restored; reported, does not fail. Becomes ACTIVE when restored.
  PENDING  the fix exists only in a kit or branch, not on main; reported, does not fail.
  RETIRED  removed on purpose; the "Retired by" column must name a commit or an F-row and the proving run. A RETIRED
           row whose markers are still present is reported (a half-removal).

Usage: python3 tools/scripts/fixes-ledger-check.py [--ledger docs/FIXES-LEDGER.md] [--tree <applied KytyPlus tree>]
With --tree, markers are searched in the applied tree's src/ as well (the exact source a build used).
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))


def parse_ledger(path):
    rows = []
    header = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.startswith("|"):
                header = None if not line.strip() else header
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if header is None:
                if "Markers" in cells and "Status" in cells:
                    header = cells
                continue
            if set("".join(cells)) <= set("-: "):
                continue
            row = dict(zip(header, cells))
            if not row.get("Id"):
                continue
            row["markers"] = re.findall(r"`([^`]+)`", row.get("Markers", ""))
            rows.append(row)
    return rows


def series_counts(markers):
    pdir = os.path.join(ROOT, "backend", "kytyplus-patches")
    with open(os.path.join(pdir, "series"), encoding="utf-8") as f:
        names = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    net = {m: 0 for m in markers}
    for name in names:
        with open(os.path.join(pdir, name), encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("+") and not line.startswith("+++"):
                    sign = 1
                elif line.startswith("-") and not line.startswith("---"):
                    sign = -1
                else:
                    continue
                for m in markers:
                    if m in line:
                        net[m] += sign
    return net


def dir_has(markers, top):
    found = {m: False for m in markers}
    for dp, _, fs in os.walk(top):
        for fn in fs:
            if not fn.endswith((".cpp", ".hpp", ".h", ".c", ".cc", ".in", ".sh")):
                continue
            try:
                with open(os.path.join(dp, fn), encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                continue
            for m in markers:
                if not found[m] and m in text:
                    found[m] = True
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", default=os.path.join(ROOT, "docs", "FIXES-LEDGER.md"))
    ap.add_argument("--tree", help="an applied KytyPlus tree (its src/ is searched too)")
    a = ap.parse_args()
    rows = parse_ledger(a.ledger)
    if not rows:
        print("fixes-ledger-check: no rows parsed from", a.ledger)
        return 1
    markers = sorted({m for r in rows for m in r["markers"]})
    net = series_counts(markers)
    src = dir_has(markers, os.path.join(ROOT, "backend", "src"))
    tree = dir_has(markers, os.path.join(a.tree, "src")) if a.tree else {m: False for m in markers}
    present = {m: net[m] > 0 or src[m] or tree[m] for m in markers}
    fails = 0
    for r in rows:
        st = r.get("Status", "").upper().split()[0] if r.get("Status") else ""
        miss = [m for m in r["markers"] if not present[m]]
        have = [m for m in r["markers"] if present[m]]
        tag = r["Id"]
        if not r["markers"]:
            print(f"FAIL {tag}: no marker in backticks")
            fails += 1
        elif st == "ACTIVE":
            if miss:
                print(f"FAIL {tag}: ACTIVE but missing {', '.join(miss)} (class {r.get('Class', '?')})")
                fails += 1
            else:
                print(f"ok   {tag}: {', '.join(have)}")
        elif st == "LOST":
            print(f"LOST {tag}: not restored ({', '.join(miss) or 'markers present: mark it ACTIVE'})")
        elif st == "PENDING":
            print(f"PEND {tag}: {', '.join(have) or 'kit only'}")
        elif st == "RETIRED":
            if not r.get("Retired by", "").strip() or r.get("Retired by", "").strip() in ("-", "—"):
                print(f"FAIL {tag}: RETIRED without a 'Retired by' entry")
                fails += 1
            elif have:
                print(f"note {tag}: RETIRED but still present: {', '.join(have)}")
            else:
                print(f"ret  {tag}")
        else:
            print(f"FAIL {tag}: unknown status '{r.get('Status')}'")
            fails += 1
    print(f"fixes-ledger-check: {len(rows)} rows, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
