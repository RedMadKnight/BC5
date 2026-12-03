#!/usr/bin/env bash
# BC5 kit mca2: applies every part's patcher to ONE emulator tree, in the order the kit was checked in.
# Usage: bash apply_mca2.sh test|final <dir holding bc5LleAgc.cpp (src/libs of the tree)> [<backend dir>]
#   test   the test forms: each cut behind its word (default OFF), with the compare word BC5_MCA_CHECK
#   final  the after-acceptance forms: no word, no compare word, old path removed; goes on the ORIGINAL unit
#   env: PY (default python3)
# The parts' headers land in <dir>/../bc5/: mca2_p2.hpp, mca2_p5.hpp, acb_once.hpp (p6), mca2_p8.hpp.
# Kit mca1's unit patcher (mkmca_unit.py) may be applied before or after: its two anchors are apart from these.
# Each patcher refuses a second run and prints the md5 before and after; a failed anchor stops everything (set -e)
# and leaves the parts applied so far in place: start again from a fresh copy.
set -euo pipefail
export LC_ALL=C LANGUAGE=C
[ $# -ge 2 ] && { [ "$1" = test ] || [ "$1" = final ]; } || { echo "usage: apply_mca2.sh test|final <unit dir> [<backend dir>]" >&2; exit 2; }
FORM=$1; U=$2; B=${3:-}
K=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-python3}
np() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else echo "$1"; fi; }
[ -f "$U/bc5LleAgc.cpp" ] || { echo "apply_mca2: $U/bc5LleAgc.cpp not found" >&2; exit 2; }
[ -d "$U/../bc5" ] || { echo "apply_mca2: $U/../bc5 (the unit's header directory) not found" >&2; exit 2; }
sfx=""; [ "$FORM" = final ] && sfx="_final"
"$PY" -I "$K/p2/mkp2$sfx.py" "$(np "$U")"
if [ "$FORM" = test ] && [ -n "$B" ]; then "$PY" -I "$K/p5/mkp5.py" "$(np "$U")" "$(np "$B")"; else "$PY" -I "$K/p5/mkp5$sfx.py" "$(np "$U")"; fi
"$PY" -I "$K/p6/mkp6$sfx.py" "$(np "$U")"
"$PY" -I "$K/p8/mkp8$sfx.py" "$(np "$U")"
# p8's patchers do not install their header; the final form gets it without its test block
if [ "$FORM" = final ]; then "$PY" -I "$K/p8/mkp8_final_hdr.py" "$(np "$K/p8/p8.hpp")" "$(np "$U/../bc5/mca2_p8.hpp")"; else cp "$K/p8/p8.hpp" "$U/../bc5/mca2_p8.hpp"; fi
echo "apply_mca2: $FORM form applied: p2, p5, p6, p8; unit md5 $(md5sum "$U/bc5LleAgc.cpp" | cut -c1-32)"
