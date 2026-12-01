#!/usr/bin/env bash
# BC5 exp 0448, bake 0448a: makes the bake's files for main and the swap's pins from the LIVE sources.
#   [PARTS="a t w p"] mkbake0448.sh <kyty> <backend> <out>
#     <kyty>     a KytyPlus tree that IS the live shared tree: the base commit plus main's series 0001-0003, as
#                uncommitted changes (tree diff 5440a94c). Its files are only read; a second work tree is added and removed.
#     <backend>  the backend directory the shared archive was built from (src/direct.cpp d2c84495).
#     <out>      the bake's main/ directory; what this script makes in it is rewritten.
# PARTS: which cuts the bake holds, in the order they are applied: a the dead-code cut 1 (always), t cut T (no
# title-keyed code), w cut W (the bounds end the run), p cut P (the post race's fix). Default "a t w p".
# Writes: <out>/backend/kytyplus-patches/0004-bc5-bake0448.patch (the diff of the tree files against the live tree),
# series (main's plus the fourth line), TREE-DIFF (the new tree's diff hash, measured on a copy of the tree with the
# patch applied by git apply); <out>/backend-direct.patch (the backend unit's change, paths as in the BC5 repository);
# with p also <out>/backend/include/bc5/post_rule.hpp and <out>/backend/tests/post_rule_test.cpp (new files for main)
# and <out>/CMAKE-NOTE.txt (the one line the test adds to main's build file); and <out>/../pins0448.inc, the source
# pins the swap and the undo read. The binary pins in that file are placeholders until the box has built the bake.
# BASE (default f266548): the name of the base commit in <kyty>. A stand-in tree made from an archive names its own.
set -euo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
K=${1:?the live KytyPlus tree}; BE=${2:?the backend directory}; OUT=${3:?the output directory}
BASE=${BASE:-f266548}; PY=${PY:-python3}; KIT=$HERE/../kit; PARTS=${PARTS:-a t w p}
m8() { md5sum < "$1" | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
stop() { echo "mkbake0448 STOP: $*" >&2; exit 1; }
has() { case " $PARTS " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }
has a || stop "PARTS must hold a (cut 1)"
FILES="src/libs/bc5LleAgc.cpp src/libs/libAmpr.cpp src/libs/audio.cpp src/libs/ajm/atrac9_decoder.h src/libs/libNpCppWebApi.cpp src/bc5/switch_defaults.hpp"
if has t; then FILES="$FILES src/graphics/presentation/settingsOverlay.cpp"; fi
[ "$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)" = 5440a94c ] || stop "$K is not the live tree (tree diff 5440a94c)"
[ "$(m8 "$K/src/libs/bc5LleAgc.cpp")" = b479b513 ] || stop "the unit is not b479b513"
[ "$(m8 "$BE/src/direct.cpp")" = d2c84495 ] || stop "$BE/src/direct.cpp is not d2c84495"
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
# 1. the edited files, in a flat directory as the cut scripts take them
mkdir "$T/mk"
for f in $FILES; do cp "$K/$f" "$T/mk/"; done
cp "$BE/src/direct.cpp" "$T/mk/"
{ "$PY" -I "$KIT/mk0448a.py" --groups abc "$T/mk"
  if has t; then "$PY" -I "$KIT/mk0448t.py" "$T/mk"; fi
  if has w; then "$PY" -I "$KIT/mk0448w.py" "$T/mk"; fi
  if has p; then "$PY" -I "$KIT/mk0448p.py" "$T/mk"; fi
} > "$T/mk.out" || { cat "$T/mk.out"; stop "a cut script failed"; }
# 2. the patch: a small repository that holds the tree files as they are live, then as edited
mkdir "$T/r"; g -C "$T/r" init -q
for f in $FILES; do mkdir -p "$T/r/$(dirname "$f")"; cp "$K/$f" "$T/r/$f"; done
g -C "$T/r" add -A; g -C "$T/r" -c user.name=bake -c user.email=bake@localhost commit -q -m live
for f in $FILES; do cp "$T/mk/$(basename "$f")" "$T/r/$f"; done
P=$OUT/backend/kytyplus-patches
rm -rf "$OUT/backend" "$OUT/backend-direct.patch" "$OUT/CMAKE-NOTE.txt"; mkdir -p "$P"
PATCH=$P/0004-bc5-bake0448.patch
g -C "$T/r" diff --no-color > "$PATCH"
[ "$(grep -c '^diff --git' "$PATCH")" = "$(echo $FILES | wc -w)" ] || stop "the patch does not hold every tree file"
mkdir -p "$T/b/backend/src"; g -C "$T/b" init -q; cp "$BE/src/direct.cpp" "$T/b/backend/src/"
g -C "$T/b" add -A; g -C "$T/b" -c user.name=bake -c user.email=bake@localhost commit -q -m live
cp "$T/mk/direct.cpp" "$T/b/backend/src/direct.cpp"
g -C "$T/b" diff --no-color > "$OUT/backend-direct.patch"
[ "$(grep -c '^diff --git' "$OUT/backend-direct.patch")" = 1 ] || stop "the backend patch does not hold one file"
BE_NEW=""
if has p; then
    mkdir -p "$OUT/backend/include/bc5" "$OUT/backend/tests"
    cp "$KIT/post/post_rule.hpp" "$OUT/backend/include/bc5/post_rule.hpp"
    cp "$KIT/post/post_rule_test.cpp" "$OUT/backend/tests/post_rule_test.cpp"
    echo "backend/CMakeLists.txt, the test list: tests/post_rule_test.cpp is added beside tests/placeholder_test.cpp" > "$OUT/CMAKE-NOTE.txt"
    BE_NEW="include/bc5/post_rule.hpp=$(m8 "$OUT/backend/include/bc5/post_rule.hpp")"
fi
# 3. the new tree diff: the patch applied in a second work tree of <kyty> that holds the live changes
mkdir "$T/k"
g -C "$K" worktree add -q --detach "$T/k/w" "$BASE" || stop "git worktree add"
trap 'g -C "$K" worktree remove --force "$T/k/w" 2> /dev/null || true; rm -rf "$T"' EXIT
g -C "$K" diff --no-color --binary "$BASE" > "$T/live.diff"
g -C "$T/k/w" apply --whitespace=nowarn --intent-to-add "$T/live.diff" || stop "the live diff does not apply to the base"
[ "$(g -C "$T/k/w" diff --no-color "$BASE" | md5sum | cut -c1-8)" = 5440a94c ] || stop "the second work tree does not read back as 5440a94c"
g -C "$T/k/w" apply --whitespace=nowarn "$PATCH" || stop "patch 0004 does not apply to the live tree"
for f in $FILES; do cmp -s "$T/k/w/$f" "$T/mk/$(basename "$f")" || stop "$f after the patch is not the cut scripts' file"; done
NEWDIFF=$(g -C "$T/k/w" diff --no-color "$BASE" | md5sum | cut -c1-8)
# 4. series and TREE-DIFF for main
SER=$HERE/../../../backend/kytyplus-patches
{ cat "$SER/series"; echo "0004-bc5-bake0448.patch"; } > "$P/series"
[ "$(grep -vc '^#' "$P/series")" = 4 ] || stop "main's series does not hold three patches"
cat > "$P/TREE-DIFF" << EOF
# <KytyPlus base commit> <first 8 hex of md5 of \`git diff --no-color <base>\` in the patched tree>
# The shared builds' tree with bake 0448a (experiment 0448; parts: $PARTS): 0001 + 0002 + 0003 + 0004; before it
# 5440a94c (stage 1 of bake 2, F934, since 2026-11-26 17:11). The swap's date is in HANDOFF. A bake that changes a patch
# updates this line in the same commit; tools/scripts/kytyplus-tree.sh check fails on any other tree.
f266548 $NEWDIFF
EOF
# 5. the pins the swap and the undo read
PINS=$OUT/../pins0448.inc
{ echo "# bake 0448a, parts: $PARTS. Source pins made by mkbake0448.sh; the binary pins (NEW_N, NEW_L, NEW_A) and the candidate"
  echo "# directory come from the box's build of exactly these parts and are filled in before the swap."
  echo "PARTS=\"$PARTS\""
  echo "OLD_T=5440a94c; NEW_T=$NEWDIFF"
  echo "OLD_D=d2c84495; NEW_D=$(m8 "$T/mk/direct.cpp")"
  echo "P4=$(m8 "$PATCH"); PB=$(m8 "$OUT/backend-direct.patch")"
  printf 'TREE_PINS="'; for f in $FILES; do printf '%s=%s=%s ' "$f" "$(m8 "$K/$f")" "$(m8 "$T/mk/$(basename "$f")")"; done; echo '"'
  echo "BE_NEW=\"$BE_NEW\"  # new files of the backend export, beside the swap script under be-new/"
  echo "OLD_N=36e5233f; OLD_L=17cfa2a2; OLD_A=b5ae2c16"
  echo "NEW_N=${NEW_N:-TO-FILL}; NEW_L=${NEW_L:-TO-FILL}; NEW_A=${NEW_A:-TO-FILL}"
  echo "CAND_DIR=${CAND_DIR:-TO-FILL}  # the private build's directory name under ~/bc5-work/exp0448/d"
} > "$PINS"
cat "$T/mk.out"
echo "patch 0004: $(m8 "$PATCH"), lines in/out $(g apply --numstat "$PATCH" | awk '{a += $1; d += $2} END {print a "/" d}'), $(echo $FILES | wc -w) files"
echo "tree diff: 5440a94c -> $NEWDIFF"
echo "backend patch: $(m8 "$OUT/backend-direct.patch"); direct.cpp d2c84495 -> $(m8 "$T/mk/direct.cpp")"
echo "pins: $PINS"
