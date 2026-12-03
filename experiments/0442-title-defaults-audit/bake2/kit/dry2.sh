#!/usr/bin/env bash
# BC5 exp 0442 bake 2: swap2.sh's dry run on copies of the tree and of the backend export (CPU only, no lock line, no
# build, nothing shared written). Checks that 0003 and the backend files go in, that the tree diff becomes P_TREE_NEW,
# and that undo2.sh puts the copies back to 8a9ed0cf.
# usage (on the box, in ~/bc5-work/exp0442/bake2kit, after ARM=cand bash build2.sh): bash dry2.sh
set -u
export LC_ALL=C
D=$HOME/bc5-work/exp0442/dry-b2; HERE=$(cd "$(dirname "$0")" && pwd)
[ -s "$HOME/bc5-work/BOX-LOCK" ] && { echo "dry2: BOX-LOCK holds a line: not run"; exit 1; }
rm -rf "$D"; mkdir -p "$D" || exit 1
nice -n 19 cp -a "$HOME/src/KytyPlus" "$D/kyty" && nice -n 19 cp -a "$HOME/bc5-work/d19/export/backend" "$D/backend" || { echo "dry2: copy failed"; exit 1; }
DRY=1 INT_K=$D/kyty INT_B=$D/backend X=$D/x bash "$HERE/swap2.sh"
r=$?
rm -rf "$D/kyty" "$D/backend"
exit $r
