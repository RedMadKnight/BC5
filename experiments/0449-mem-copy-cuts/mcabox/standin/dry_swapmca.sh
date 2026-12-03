#!/usr/bin/env bash
# BC5 kits mca1 + mca2: the stand-in dry run of swapmca.sh and undomca.sh, in the fake home dry_mcachain.sh left
# (its final-form candidate and its pins file). The tree becomes a real git repository (the stand-in's base commit is
# the tree as it is), the shared binaries are files with known content, play-any.sh is a stand-in that prints its
# dry-run line. Proves: check and newt write nothing; swap puts in exactly the candidate's sources (made again from
# the live files) and binaries and adds the new headers intent-to-add; a wrong pin or a foreign lock line stops it
# before anything is written; a failure after the copies undoes itself; undo gives back every byte.
# Usage: bash dry_swapmca.sh <the work dir of a finished dry_mcachain.sh> [<MCA_CUTS of the candidate to rebuild first>]
#   env: REAL_PY
set -euo pipefail
[ $# -ge 1 ] || { echo "usage: dry_swapmca.sh <dry_mcachain work dir>" >&2; exit 2; }
W=$1; H=$W/home; HERE=$(cd "$(dirname "$0")" && pwd); KIT=$(cd "$HERE/.." && pwd)
[ -f "$H/bc5-work/mca/raw-final/mca-pins.inc" ] || { echo "dry_swapmca: no final-form pins in $W (run dry_mcachain.sh first)" >&2; exit 2; }
BW=$H/bc5-work; K=$H/src/KytyPlus; X=$BW/mca
g() { git -c core.autocrlf=false -c core.safecrlf=false -c user.name=standin -c user.email=standin@example.invalid "$@"; }
snap() { (cd "$H" && { find src/KytyPlus -path src/KytyPlus/.git -prune -o -type f -print; find bc5-work/d19 bc5-work/kytyplus-build bc5-work/kytyplus-build-lean bc5-work/backend-ubuntu -type f; } | grep -v '\.before-mca$' | sort | xargs md5sum | md5sum | cut -c1-12); }
rm -rf "$K/.git" "$BW/bakemca"
(cd "$K" && g init -q . && g add -A && g commit -q -m base)
BASE=$(g -C "$K" rev-parse HEAD)
mkdir -p "$BW/kytyplus-build/src" "$BW/kytyplus-build-lean/src" "$BW/backend-ubuntu"
echo "shared normal" > "$BW/kytyplus-build/src/kyty_emulator"; echo "shared lean" > "$BW/kytyplus-build-lean/src/kyty_emulator"; echo "shared archive" > "$BW/backend-ubuntu/libbc5_backend.a"
chmod +x "$BW/kytyplus-build/src/kyty_emulator" "$BW/kytyplus-build-lean/src/kyty_emulator"
printf '%s\n' '#!/usr/bin/env bash' 'echo "[dry-run] would start the title script for $1 (BC5_LEAN=$BC5_LEAN)"' > "$BW/play-any.sh"; chmod +x "$BW/play-any.sh"
cp "$KIT/swapmca.sh" "$KIT/undomca.sh" "$X/"; cp "$X/raw-final/mca-pins.inc" "$X/mca-pins.inc"
m8() { md5sum < "$1" | cut -c1-8; }
CAND=$(sed -n 's/^CAND=//p' "$X/mca-pins.inc")
mkdir -p "$CAND/backend"; echo "candidate archive" > "$CAND/backend/libbc5_backend.a"
sed -i "s/^NEW_N=.*/NEW_N=$(m8 "$CAND/normal/kyty_emulator"); NEW_L=$(m8 "$CAND/lean/kyty_emulator"); NEW_A=$(m8 "$CAND/backend/libbc5_backend.a")/" "$X/mca-pins.inc"
OLD_T=$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)
printf 'OLD_T=%s\nOLD_N=%s; OLD_L=%s; OLD_A=%s\n' "$OLD_T" "$(m8 "$BW/kytyplus-build/src/kyty_emulator")" "$(m8 "$BW/kytyplus-build-lean/src/kyty_emulator")" "$(m8 "$BW/backend-ubuntu/libbc5_backend.a")" > "$X/shared-pins.inc"
E=(env HOME="$H" PATH="$W/bin:$PATH" BASE="$BASE" DRY_PATHS="$H/t3game")
before=$(snap)
"${E[@]}" bash "$X/swapmca.sh" check | cut -c1-200
PRED=$("${E[@]}" bash "$X/swapmca.sh" newt | tail -1)
[ "$(snap)" = "$before" ] && [ -z "$(g -C "$K" status --porcelain)" ] || { echo "dry_swapmca: FAIL: check or newt wrote something" >&2; exit 1; }
echo "dry_swapmca: check and newt wrote nothing; newt predicts the tree diff $PRED"
# refusals before anything is written
echo "exp0448 somebody" > "$BW/BOX-LOCK"
if "${E[@]}" bash "$X/swapmca.sh" swap > "$W/swap-lock.out" 2>&1; then echo "dry_swapmca: FAIL: swapped under a foreign lock" >&2; exit 1; fi
: > "$BW/BOX-LOCK"; rm -rf "$BW/bakemca"
cp "$X/mca-pins.inc" "$W/pins.keep"; sed -i 's/^OLD_U=\([0-9a-f]*\); NEW_U=.*/OLD_U=\1; NEW_U=00000000/' "$X/mca-pins.inc"
if "${E[@]}" bash "$X/swapmca.sh" swap > "$W/swap-pin.out" 2>&1; then echo "dry_swapmca: FAIL: swapped with a wrong unit pin" >&2; exit 1; fi
grep -q "not the candidate's 00000000" "$W/swap-pin.out" || { tail -3 "$W/swap-pin.out"; echo "dry_swapmca: FAIL: the wrong pin was not what stopped it" >&2; exit 1; }
cp "$W/pins.keep" "$X/mca-pins.inc"; rm -rf "$BW/bakemca"
[ "$(snap)" = "$before" ] || { echo "dry_swapmca: FAIL: a refused swap wrote something" >&2; exit 1; }
echo "dry_swapmca: a foreign lock line and a wrong pin stop the swap with nothing written"
# a failure after the copies: the shortcut check fails, the swap must undo itself
printf '%s\n' '#!/usr/bin/env bash' 'echo "play-any: broken"; exit 3' > "$BW/play-any.sh"
if "${E[@]}" bash "$X/swapmca.sh" swap > "$W/swap-back.out" 2>&1; then echo "dry_swapmca: FAIL: swapped with a failing shortcut check" >&2; exit 1; fi
grep -q "undone, see above" "$W/swap-back.out" || { tail -4 "$W/swap-back.out"; echo "dry_swapmca: FAIL: the failed swap did not undo itself" >&2; exit 1; }
[ "$(snap)" = "$before" ] && [ -z "$(g -C "$K" status --porcelain)" ] || { echo "dry_swapmca: FAIL: the self-undo did not give everything back" >&2; exit 1; }
echo "dry_swapmca: a swap whose shortcut check fails undoes itself completely"
printf '%s\n' '#!/usr/bin/env bash' 'echo "[dry-run] would start the title script for $1 (BC5_LEAN=$BC5_LEAN)"' > "$BW/play-any.sh"; rm -rf "$BW/bakemca"; rm -f "$BW"/kytyplus-build*/src/*.before-mca "$BW"/backend-ubuntu/*.before-mca
# the swap
"${E[@]}" bash "$X/swapmca.sh" swap > "$W/swap.out" 2>&1 || { tail -5 "$W/swap.out"; echo "dry_swapmca: FAIL: the swap" >&2; exit 1; }
grep "swapmca: swap:" "$W/swap.out" | cut -c10-330
. "$X/mca-pins.inc"
[ "$(m8 "$K/src/libs/bc5LleAgc.cpp")" = "$NEW_U" ] && [ "$(m8 "$BW/kytyplus-build/src/kyty_emulator")" = "$NEW_N" ] && [ "$(m8 "$BW/kytyplus-build-lean/src/kyty_emulator")" = "$NEW_L" ] || { echo "dry_swapmca: FAIL: the swapped set" >&2; exit 1; }
for p in $NEW_HDRS; do [ "$(m8 "$K/src/bc5/${p%%=*}")" = "${p#*=}" ] && g -C "$K" diff --no-color "$BASE" --stat | grep -q "${p%%=*}" || { echo "dry_swapmca: FAIL: the new header ${p%%=*} is not in the tree diff" >&2; exit 1; }; done
NOW=$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)
echo "dry_swapmca: swapped; the tree diff reads $NOW (newt predicted $PRED: $([ "$NOW" = "$PRED" ] && echo "the same" || echo "NOT the same"))"
[ "$NOW" = "$PRED" ] || { echo "dry_swapmca: FAIL: newt's prediction" >&2; exit 1; }
if "${E[@]}" bash "$X/swapmca.sh" swap > "$W/swap-twice.out" 2>&1; then echo "dry_swapmca: FAIL: swapped twice" >&2; exit 1; fi
# the undo
"${E[@]}" bash "$X/undomca.sh" --dry | tail -1 | cut -c1-160
"${E[@]}" bash "$X/undomca.sh" | tail -2 | cut -c1-200
[ "$(snap)" = "$before" ] && [ -z "$(g -C "$K" status --porcelain)" ] || { echo "dry_swapmca: FAIL: the undo did not give everything back" >&2; exit 1; }
echo "dry_swapmca: PASS (after the undo every file of the tree, the export and the shared binaries is byte for byte as before)"
