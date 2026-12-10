#!/usr/bin/env bash
# BC5 exp 0452 (tag wl452): packs the box kit from the worktree (laptop side), with an md5 list.
#   bash experiments/0452-direct-display/kit/mkkit_wl452.sh OUT.tgz      (from the worktree's root)
# Layout in the tarball, under kit/:
#   slotA_wl452.sh build_wl452.sh emu_wl452.sh build0452.py
#   src/apply_wl452.py src/bc5LleAgc-wl452.inc src/bc5/wl_present.hpp
#   src/backend/{include/bc5/display,src/display,experiments/display-min}   (the presenter, from backend/)
set -eu
OUT=${1:?OUT.tgz}
X=experiments/0452-direct-display
[ -f "$X/README.md" ] && [ -d backend/src/display ] || { echo "run from the worktree's root"; exit 2; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
K=$T/kit
mkdir -p "$K/src/bc5" "$K/src/backend/include/bc5" "$K/src/backend/src" "$K/src/backend/experiments"
cp "$X"/kit/slotA_wl452.sh "$X"/kit/build_wl452.sh "$X"/kit/emu_wl452.sh "$X"/kit/build0452.py "$K/"
cp "$X"/src/apply_wl452.py "$X"/src/bc5LleAgc-wl452.inc "$K/src/"
cp "$X"/src/bc5/wl_present.hpp "$K/src/bc5/"
cp -r backend/include/bc5/display "$K/src/backend/include/bc5/"
cp -r backend/src/display "$K/src/backend/src/"
cp -r backend/experiments/display-min "$K/src/backend/experiments/"
if grep -rlI $'\r' "$K"; then echo "REFUSED: CRLF in the kit (above)"; exit 2; fi
(cd "$K" && find . -type f | LC_ALL=C sort | xargs md5sum) > "$T/kit.md5"
cp "$T/kit.md5" "$K/"
tar -C "$T" -czf "$OUT" kit
echo "kit $(md5sum < "$OUT" | cut -c1-8): $(wc -l < "$T/kit.md5") files -> $OUT"
