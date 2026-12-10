#!/usr/bin/env python3
# exp 0454 eo454 v3 (2026-12-09): the box's run454e.sh gives the emulator 20 s between the runner's SIGTERM and its
# SIGKILL (was 10 s in za114t, 15 s in zs114t). eo454's exit drain is bounded at the lockup timeout less 1 s (9 s);
# at the bound it writes its heads file and then the fault record (its quick probe took about 1.2 s in N2), so the
# runner's SIGKILL must come after both (N2, 2026-12-09 10:39: SIGKILL cut the record in its probe). The private
# runner copies are remade by run454e.sh at every step; this adds one sed after the copy and checks it took.
# usage: mkgrace.py <run454e.sh>
import sys

p = sys.argv[1]
s = open(p, "rb").read().decode("utf-8")
anchor = '. "$W/bake454/cand/pins.inc" 2> /dev/null'
if s.count(anchor) != 1:
    sys.exit("mkgrace: anchor not found once")
if "eo454 v3 grace" in s:
    sys.exit("mkgrace: already applied")
add = r'''# exp 0454 (eo454 v3 grace): 20 s from SIGTERM to SIGKILL in both runner copies (the drain's 9-s bound, then its heads and record)
sed -i -e 's/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 20);/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 40);/' -e 's/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 30);/pkill -TERM "^kyty_emulator"; for _ in $(seq 1 40);/' "$H/za114t-pinned.sh" "$H/zs114t-pinned.sh"
for s in za114t zs114t; do [ "$(grep -cF 'pkill -TERM "^kyty_emulator"; for _ in $(seq 1 40);' "$H/$s-pinned.sh")" = 1 ] && bash -n "$H/$s-pinned.sh" || { say "REFUSED: the 20-s grace did not take in $s"; exit 2; }; done
'''
s = s.replace(anchor, add + anchor, 1)
open(p, "wb").write(s.encode("utf-8"))
print("mkgrace: applied")
