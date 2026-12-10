#!/usr/bin/env python3
# exp 0454 d6: adds kinds e (the d6 normal, d6/normal.md5) and f (the d6 lean, d6/lean.md5) to the box's
# ~/bc5-work/exp0454/run454e.sh (as made on 2026-12-09 with kinds c, k and s). Exact anchors; nothing written on a miss.
# usage (box): python3 -I mkrun6.py ~/bc5-work/exp0454/run454e.sh
import sys

p = sys.argv[1]
s = open(p).read()
R = [("case $KIND in s) ARM=SW; WANT=${NEW_L:-none} ;;",
      "case $KIND in e) ARM=NW; PN=$H/d6/build-normal/src/kyty_emulator; WANT=$(cat \"$H/d6/normal.md5\" 2> /dev/null) ;; "
      "f) ARM=SW; PL=$H/d6/build-lean/src/kyty_emulator; WANT=$(cat \"$H/d6/lean.md5\" 2> /dev/null) ;; s) ARM=SW; WANT=${NEW_L:-none} ;;"),
     ("CHK=$PN; case $KIND in l|m|k|s) CHK=$PL ;; esac", "CHK=$PN; case $KIND in l|m|k|s|f) CHK=$PL ;; esac"),
     ("if [ \"$KIND\" = l ] || [ \"$KIND\" = m ] || [ \"$KIND\" = k ] || [ \"$KIND\" = s ]; then",
      "if [ \"$KIND\" = l ] || [ \"$KIND\" = m ] || [ \"$KIND\" = k ] || [ \"$KIND\" = s ] || [ \"$KIND\" = f ]; then")]
for a, b in R:
    if s.count(a) != 1:
        sys.exit("mkrun6: anchor not found once: " + a[:60])
for a, b in R:
    s = s.replace(a, b)
open(p, "w").write(s)
print("mkrun6: kinds e and f added")
