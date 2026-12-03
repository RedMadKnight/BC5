#!/usr/bin/env bash
# BC5 exp 0442 bake 2: the SHARED swap of the candidate (for a deployment by decision only; not part of the private slot).
# swap0442.sh's shape, with 0003 applied by git apply in place of whole files:
#   host (the KytyPlus tree ~/src/KytyPlus, patch 8a9ed0cf): 0003 applied; its four new headers staged (git add), so the
#        patch's file list gains exactly those four; the tree diff must then be P_TREE_NEW
#   backend (the shared source ~/bc5-work/d19/export/backend, built in ~/bc5-work/backend-ubuntu): BE_FILES replaced,
#        BE_ADD added (no CMake change: the new files are headers)
#   1. checks: no emulator, no exp 0439 unit (b439*); the kit by MANIFEST; the shared state the pinned bakeS; the tree's and
#      the export's files the pinned old ones; both CMake caches point at the export and backend-ubuntu; build2.sh's
#      cand build present (its word lists are the swap's reference)
#   2. the lock (chain_claim, one line); copies under $X (*.before-b2: both binaries, the archive, every file touched)
#   3. the files in; the new patch = git diff f266548 must be P_TREE_NEW; exp 0372 lines 5, the pad_audio_route header in,
#      the file list = the old one + TREE_ADD; DRY=1 (on COPIES: INT_K=<copy of the tree>, INT_B=<copy of the export>,
#      X=<scratch>): stops here and undoes
#   4. the archive rebuilt (ninja bc5_backend), then normal and lean (ninja kyty_emulator), nice 19
#   5. the archive and both binaries changed; their words gained and lost exactly what build2.sh's cand build gained and
#      lost against the same shared binaries; the fps format checks of build2.sh
# Any failure after step 2 runs undo2.sh (everything back to 8a9ed0cf / fd8e44e1 / 1e47486a / ba25f31c, by md5).
# usage (on the box, in ~/bc5-work/exp0442/bake2kit, on the top session's word for a deployment): bash swap2.sh
#                                           DRY=1 INT_K=<copy> INT_B=<copy> X=<scratch> bash swap2.sh
set -u
ulimit -c 0
export LC_ALL=C LANGUAGE=C
W=${INT_W:-$HOME/bc5-work}; N=$W/exp0413/n; K=${INT_K:-$HOME/src/KytyPlus}; B=${INT_B:-$W/d19/export/backend}; BB=$W/backend-ubuntu
HERE=$(cd "$(dirname "$0")" && pwd); X=${X:-$W/exp0442/swap-b2}; PRIV=$W/exp0442/b2/cand
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; ARCH=$BB/libbc5_backend.a
DRY=${DRY:-0}
. "$HERE/pins2.inc" || { echo "swap2 STOP: no pins2.inc"; exit 1; }
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
tdiff() { git -C "$K" diff --no-color f266548 | md5sum | cut -c1-8; }
stop() { echo "swap2 STOP: $*"; exit 1; }
undo() { echo "swap2: FAILED: $*; undoing"; UNDO_IN_INT=1 X=$X UNDO_W=$W UNDO_K=$K UNDO_B=$B UNDO_DRY=$DRY bash "$HERE/undo2.sh"; exit 1; }
words() { grep -x '\(KYTY_\)\?BC5_[A-Z0-9_]*' "$1" | sort -u; }
line() { comm "$1" <(words "$2") <(words "$3") | tr '\n' ' ' | sed 's/ $//'; }
# 1
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
systemctl --user list-units --state=active --no-legend 'b439*' 2> /dev/null | grep -q . && stop "an exp 0439 unit (b439*) is active"
(cd "$HERE" && md5sum -c --quiet MANIFEST.md5) || stop "the kit does not match its MANIFEST.md5"
[ -s "$HERE/undo2.sh" ] || stop "kit: undo2.sh missing"
if [ "$DRY" = 1 ]; then
    [ "$K" = "$HOME/src/KytyPlus" ] && stop "DRY=1 runs on a copy of the tree only (INT_K)"
    [ "$B" = "$W/d19/export/backend" ] && stop "DRY=1 runs on a copy of the backend source only (INT_B)"
    [ "$X" = "$W/exp0442/swap-b2" ] && stop "DRY=1 keeps its copies apart (X)"
fi
[ -e "$B/.git" ] && stop "$B is a git checkout"
[ "$(tdiff)" = "$P_PATCH" ] || stop "the tree's diff is $(tdiff), not $P_PATCH"
for e in $TREE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$K/$p")" = "$o" ] || stop "the tree's $p is $(m8 "$K/$p"), not $o"; done
for e in $TREE_ADD; do [ -e "$K/${e%%:*}" ] && stop "the tree already has ${e%%:*}"; done
for e in $BE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$B/$p")" = "$o" ] || stop "the backend's $p is $(m8 "$B/$p"), not $o"; done
for e in $BE_ADD; do [ -e "$B/${e%%:*}" ] && stop "the backend already has ${e%%:*}"; done
cache() { sed -n "s/^$2:[A-Z]*=//p" "$1/CMakeCache.txt" | head -1; }
same() { [ -n "$1" ] && [ "$(realpath -m "$1")" = "$(realpath -m "$2")" ]; }
same "$(cache "$BB" CMAKE_HOME_DIRECTORY)" "$W/d19/export/backend" || stop "backend-ubuntu is not built from $W/d19/export/backend"
for d in kytyplus-build kytyplus-build-lean; do
    same "$(cache "$W/$d" KYTY_BC5_BACKEND_SRC)" "$W/d19/export/backend" && same "$(cache "$W/$d" KYTY_BC5_BACKEND_BUILD)" "$BB" || stop "$d does not read the backend from the export and $BB"
done
[ "$(m8 "$NB")" = "$P_NORMAL" ] && [ "$(m8 "$LB")" = "$P_LEAN" ] && [ "$(m8 "$ARCH")" = "$P_ARCH" ] || stop "the shared binaries are not $P_NORMAL / $P_LEAN / $P_ARCH"
for v in normal lean; do [ -s "$PRIV/$v/strings.txt" ] && [ -s "$PRIV/$v/strings-shared.txt" ] || stop "build2.sh's cand build ($PRIV/$v) is missing"; done
# 2
if [ "$DRY" != 1 ]; then
    . "$N/chainlock0417.inc"
    chain_claim "exp 0442: shared swap, bake 2 candidate (0003 $P_0003), patch $P_PATCH -> $P_TREE_NEW; archive, normal and lean rebuilt (CPU only, no emulator)" 90 || stop "no lock"
    trap chain_release EXIT
fi
[ -e "$X/pins.before-b2" ] && stop "$X already holds a swap's copies: undo or move them first"
mkdir -p "$X/host" "$X/be" || stop "cannot make $X"
if [ "$DRY" != 1 ]; then
    cp -p "$NB" "$X/kyty_emulator.normal.before-b2" && cp -p "$LB" "$X/kyty_emulator.lean.before-b2" && cp -p "$ARCH" "$X/libbc5_backend.a.before-b2" || stop "cannot copy the binaries or the archive"
fi
: > "$X/host.md5"; : > "$X/be.md5"
for e in $TREE_FILES; do p=${e%%:*}; mkdir -p "$X/host/$(dirname "$p")" && cp -p "$K/$p" "$X/host/$p" && (cd "$K" && md5sum "$p") >> "$X/host.md5" || stop "cannot copy $p"; done
for e in $BE_FILES; do p=${e%%:*}; mkdir -p "$X/be/$(dirname "$p")" && cp -p "$B/$p" "$X/be/$p" && (cd "$B" && md5sum "$p") >> "$X/be.md5" || stop "cannot copy $p"; done
git -C "$K" diff --no-color f266548 > "$X/tree.before-b2.patch" || stop "cannot save the tree diff"
{ echo "PIN_OLD=$P_PATCH"; echo "TREE_ADD=\"$TREE_ADD\""; echo "BE_ADD=\"$BE_ADD\""
  if [ "$DRY" != 1 ]; then echo "NORMAL=$(m8 "$NB")"; echo "LEAN=$(m8 "$LB")"; echo "ARCH=$(m8 "$ARCH")"; fi; } > "$X/pins.before-b2"
[ "$(m8 "$X/tree.before-b2.patch")" = "$P_PATCH" ] && (cd "$X/host" && md5sum -c --quiet "$X/host.md5") && (cd "$X/be" && md5sum -c --quiet "$X/be.md5") || stop "the copies do not read back"
if [ "$DRY" != 1 ]; then
    [ "$(m8 "$X/kyty_emulator.normal.before-b2")" = "$P_NORMAL" ] && [ "$(m8 "$X/kyty_emulator.lean.before-b2")" = "$P_LEAN" ] \
        && [ "$(m8 "$X/libbc5_backend.a.before-b2")" = "$P_ARCH" ] || stop "the binary copies do not read back"
    for v in normal lean; do nice -n 19 strings "$X/kyty_emulator.$v.before-b2" > "$X/strings-$v.before"; done
fi
echo "before: $(tr '\n' ' ' < "$X/pins.before-b2")"
# 3
git -C "$K" -c core.autocrlf=false apply "$HERE/0003-bc5-bake2-candidate.patch" || undo "0003 does not apply"
for e in $TREE_ADD; do git -C "$K" add -- "${e%%:*}" || undo "cannot stage ${e%%:*}"; done
for e in $BE_FILES; do p=${e%%:*}; cp "$HERE/be/$p" "$B/$p" || undo "cannot install the backend's $p"; done
for e in $BE_ADD; do p=${e%%:*}; mkdir -p "$B/$(dirname "$p")" && cp "$HERE/be/$p" "$B/$p" || undo "cannot add the backend's $p"; done
for e in $TREE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$K/$p")" = "$n" ] || undo "$p is $(m8 "$K/$p") after 0003, not $n"; done
for e in $TREE_ADD; do IFS=: read -r p n <<< "$e"; [ "$(m8 "$K/$p")" = "$n" ] || undo "$p is not $n"; done
for e in $BE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$B/$p")" = "$n" ] || undo "the backend's $p is $(m8 "$B/$p"), not $n"; done
for e in $BE_ADD; do IFS=: read -r p n <<< "$e"; [ "$(m8 "$B/$p")" = "$n" ] || undo "the backend's $p is not $n"; done
P=$X/tree-new-b2.patch; O=$X/tree.before-b2.patch
git -C "$K" diff --no-color f266548 > "$P" || undo "cannot write the new tree diff"
[ "$(m8 "$P")" = "$P_TREE_NEW" ] || undo "the new tree diff is $(m8 "$P"), not $P_TREE_NEW"
[ "$(grep -c 'exp 0372' "$P")" = 5 ] || undo "exp 0372 lines: $(grep -c 'exp 0372' "$P"), not 5"
grep -q '^diff --git a/src/bc5/pad_audio_route.hpp ' "$P" || undo "the pad_audio_route header is not in the patch"
files() { grep '^diff --git ' "$1" | sort; }
[ "$( (files "$O"; for e in $TREE_ADD; do echo "diff --git a/${e%%:*} b/${e%%:*}"; done) | sort)" = "$(files "$P")" ] || undo "the patch's file list is not the old one + TREE_ADD"
for w in BC5_GUARD_MAP_RULE BC5_GUARD_PRT_BG JOB_ARENA; do
    [ "$(grep -c "$w" "$O")" = "$(grep -c "$w" "$P")" ] || undo "lines with $w: $(grep -c "$w" "$O") -> $(grep -c "$w" "$P")"
done
echo "the tree diff: $(m8 "$O") -> $(m8 "$P"), files $(files "$O" | wc -l) -> $(files "$P" | wc -l)"
if [ "$DRY" = 1 ]; then
    echo "swap2 DRY: the tree diff $(m8 "$P") = P_TREE_NEW; undoing the copies"
    UNDO_IN_INT=1 X=$X UNDO_W=$W UNDO_K=$K UNDO_B=$B UNDO_DRY=1 bash "$HERE/undo2.sh"; exit $?
fi
# 4
echo "== $(date +%T) build the archive"
distrobox enter ubuntu -- sh -c "cd '$BB' && nice -n 19 ninja bc5_backend" < /dev/null > "$X/build-backend.log" 2>&1 \
    || { grep -m12 -E "error:" "$X/build-backend.log" | cut -c1-260; undo "the archive build failed"; }
echo "archive: $(m8 "$ARCH"), warnings $(grep -c 'warning:' "$X/build-backend.log")"
for v in normal lean; do
    d=$W/kytyplus-build$([ $v = lean ] && echo -lean)
    echo "== $(date +%T) build $v"
    distrobox enter ubuntu -- sh -c "cd '$d' && nice -n 19 ninja kyty_emulator" < /dev/null > "$X/build-$v.log" 2>&1 \
        || { grep -m12 -E "error:" "$X/build-$v.log" | cut -c1-260; undo "build $v failed"; }
    echo "$v: $(m8 "$d/src/kyty_emulator"), warnings $(grep -c 'warning:' "$X/build-$v.log")"
done
# 5
[ "$(m8 "$ARCH")" != "$P_ARCH" ] || undo "the archive did not change"
for v in normal lean; do
    b=$NB; [ $v = lean ] && b=$LB
    [ "$(m8 "$b")" != "$(m8 "$X/kyty_emulator.$v.before-b2")" ] || undo "$v did not change"
    nice -n 19 strings "$b" > "$X/strings-$v.after"
    cmp -s <(words "$X/strings-$v.before") <(words "$PRIV/$v/strings-shared.txt") || undo "$v: the private build's reference words are not those of today's shared $v"
    g=$(line -13 "$X/strings-$v.before" "$X/strings-$v.after"); l=$(line -23 "$X/strings-$v.before" "$X/strings-$v.after")
    pg=$(line -13 "$PRIV/$v/strings-shared.txt" "$PRIV/$v/strings.txt"); pl=$(line -23 "$PRIV/$v/strings-shared.txt" "$PRIV/$v/strings.txt")
    echo "$v words: $(words "$X/strings-$v.before" | wc -l) -> $(words "$X/strings-$v.after" | wc -l), +[$g] -[$l]"
    [ "$g" = "$pg" ] && [ "$l" = "$pl" ] || undo "$v: words differ from the private build's: want +[$pg] -[$pl]"
done
grep -q 'fps: {' "$X/strings-normal.after" || undo "normal lacks the fps format kept behind KYTY_BC5_0442_TITLE_FPS"
grep -q 'fps: {' "$X/strings-lean.after" && undo "lean still holds the title's fps format"
echo "swap2 done $(date +%T): tree diff $(m8 "$P"), archive $(m8 "$ARCH"), normal $(m8 "$NB"), lean $(m8 "$LB"); undo: bash $HERE/undo2.sh (to $P_PATCH)"
