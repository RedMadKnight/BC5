#!/usr/bin/env bash
# BC5 exp 0448, bake 0448a: a stand-in dry run of swap0448a.sh and undo0448a.sh, off the box.
#   dryswap0448a.sh <kyty> <backend> <scratch>
#     <kyty>     a KytyPlus tree that is the live shared tree (tree diff 5440a94c against BASE); a second work tree of
#                it is the stand-in's shared tree, so <kyty> itself is not changed.
#     <backend>  a backend directory whose src/direct.cpp is the export's (d2c84495).
#     <scratch>  an empty place for the stand-in home.
# The stand-in's binaries are small script files; the two scripts run unchanged, with a copy of pins0448.inc whose six
# binary pins are those files' md5s. Every other pin (the tree diff, the tree files, direct.cpp, the patches) is real.
# pgrep and play-any.sh are stubs. Cases: check; swap; undo --dry; undo; a swap whose shortcut dry run fails (must
# undo itself); a swap with a foreign lock line (must refuse); a swap after a swap (must refuse).
set -uo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
K0=${1:?the live tree}; BE=${2:?the backend directory}; S=${3:?scratch}; BASE=${BASE:-f266548}
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
m8() { md5sum < "$1" | cut -c1-8; }
rm -rf "$S"; mkdir -p "$S/h/bc5-work/kytyplus-build/src" "$S/h/bc5-work/kytyplus-build-lean/src" "$S/h/bc5-work/backend-ubuntu" \
    "$S/h/bc5-work/d19/export/backend/src" "$S/h/bc5-work/exp0448/d/priv448a/normal" "$S/h/bc5-work/exp0448/d/priv448a/lean" \
    "$S/h/bc5-work/exp0448/d/priv448a/be" "$S/bin" "$S/kit" "$S/tmp" || exit 1
W=$S/h/bc5-work; K=$S/tree
g -C "$K0" worktree prune
g -C "$K0" worktree add -q --detach "$K" "$BASE" || exit 1
trap 'g -C "$K0" worktree remove --force "$K" 2> /dev/null' EXIT
g -C "$K0" diff --no-color --binary "$BASE" > "$S/live.diff"
g -C "$K" apply --whitespace=nowarn --intent-to-add "$S/live.diff" || exit 1
cp "$BE/src/direct.cpp" "$W/d19/export/backend/src/direct.cpp"
for n in old-normal:kytyplus-build/src/kyty_emulator old-lean:kytyplus-build-lean/src/kyty_emulator old-archive:backend-ubuntu/libbc5_backend.a \
         new-normal:exp0448/d/priv448a/normal/kyty_emulator new-lean:exp0448/d/priv448a/lean/kyty_emulator new-archive:exp0448/d/priv448a/be/libbc5_backend.a; do
    printf '#!/bin/sh
# stand-in %s
' "${n%%:*}" > "$W/${n#*:}"; chmod +x "$W/${n#*:}" # a script line: executable on any file system
done
printf '#!/usr/bin/env bash\nexit 1\n' > "$S/bin/pgrep"
# the stub behaves as the real launcher does: without a path it would open the menu (here: a marker file and exit 99)
printf '#!/usr/bin/env bash\n[ "${BC5_DRY:-}" = 1 ] || exit 9\n[ -n "${1:-}" ] || { touch "$(dirname "$0")/MENU-CALLED"; echo "[dry-run] menu"; exit 99; }\n[ ! -e "$(dirname "$0")/FAIL-DRY" ] || exit 1\necho "[dry-run] would start the script for $1 (lean ${BC5_LEAN:-})"\n' > "$W/play-any.sh"
chmod +x "$S/bin/pgrep" "$W/play-any.sh"
cp "$HERE/main/backend/kytyplus-patches/0004-bc5-bake0448.patch" "$HERE/main/backend-direct.patch" "$S/kit/"
# the pins file with the stand-in binaries' md5s in place of the box's, and the stand-in candidate's directory
sed -e "s/^OLD_N=.*/OLD_N=$(m8 "$W/kytyplus-build/src/kyty_emulator"); OLD_L=$(m8 "$W/kytyplus-build-lean/src/kyty_emulator"); OLD_A=$(m8 "$W/backend-ubuntu/libbc5_backend.a")/" \
    -e "s/^NEW_N=.*/NEW_N=$(m8 "$W/exp0448/d/priv448a/normal/kyty_emulator"); NEW_L=$(m8 "$W/exp0448/d/priv448a/lean/kyty_emulator"); NEW_A=$(m8 "$W/exp0448/d/priv448a/be/libbc5_backend.a")/" \
    -e "s/^CAND_DIR=.*/CAND_DIR=priv448a/" "$HERE/pins0448.inc" > "$S/kit/pins0448.inc"
if [ -d "$HERE/main/backend/include" ]; then mkdir -p "$S/kit/be-new" && cp -r "$HERE/main/backend/include" "$S/kit/be-new/"; fi
cp "$HERE/swap0448a.sh" "$HERE/undo0448a.sh" "$S/kit/" # the scripts themselves run unchanged
run() { echo "--- $(basename "$1") ${2:-}"; DRY_PATHS=$'/stand-in/title-one\n/stand-in/title two\n/stand-in/package.pkg' HOME=$S/h KYTY_SRC=$K BASE=$BASE TMPDIR=$S/tmp PATH=$S/bin:$PATH bash "$@" 2>&1 | sed "s#$S#<S>#g"; echo "    rc=${PIPESTATUS[0]}"; }
state() { echo "    state: tree $(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8), direct.cpp $(m8 "$W/d19/export/backend/src/direct.cpp"), normal '$(tail -1 "$W/kytyplus-build/src/kyty_emulator")', lean '$(tail -1 "$W/kytyplus-build-lean/src/kyty_emulator")', archive '$(tail -1 "$W/backend-ubuntu/libbc5_backend.a")', lock $([ -e "$W/BOX-LOCK" ] && wc -c < "$W/BOX-LOCK" || echo none)"; }
state
run "$S/kit/swap0448a.sh" check; state
run "$S/kit/undo0448a.sh" --dry
run "$S/kit/swap0448a.sh" swap; state
run "$S/kit/swap0448a.sh" swap
run "$S/kit/undo0448a.sh" --dry; state
run "$S/kit/undo0448a.sh"; state
echo "=== case: the shortcut dry run fails after the copy"
mv "$W/bake0448a" "$W/bake0448a.first"; rm -f "$W"/kytyplus-build*/src/*.before-0448a "$W"/backend-ubuntu/*.before-0448a
touch "$W/FAIL-DRY"; run "$S/kit/swap0448a.sh" swap; rm -f "$W/FAIL-DRY"; state
echo "=== case: a foreign lock line"
mv "$W/bake0448a" "$W/bake0448a.second"; rm -f "$W"/kytyplus-build*/src/*.before-0448a "$W"/backend-ubuntu/*.before-0448a
echo "exp 9999 | someone else" > "$W/BOX-LOCK"; run "$S/kit/swap0448a.sh" swap; state
ls "$S/tmp" | wc -l | sed 's/^/    temporary directories left: /'
[ -e "$W/MENU-CALLED" ] && echo "    FAILED: play-any.sh was called without a path" || echo "    play-any.sh was never called without a path"
echo "=== case: swap without DRY_PATHS"
: > "$W/BOX-LOCK"; echo "--- swap0448a.sh swap"; HOME=$S/h KYTY_SRC=$K BASE=$BASE TMPDIR=$S/tmp PATH=$S/bin:$PATH bash "$S/kit/swap0448a.sh" swap 2>&1 | sed "s#$S#<S>#g"; state
