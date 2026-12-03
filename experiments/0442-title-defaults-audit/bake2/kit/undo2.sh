#!/usr/bin/env bash
# BC5 exp 0442 bake 2: puts everything swap2.sh changed back as it was (tree diff 8a9ed0cf, normal fd8e44e1, lean 1e47486a,
# archive ba25f31c): the six tree files, the four added headers removed from the tree and the index, the backend's five
# changed files and three added ones, the archive and both binaries, each checked by md5 against the copies and the pins.
# No emulator may run. Run alone it takes its own BOX-LOCK slot; from swap2.sh (UNDO_IN_INT=1) it runs in the swap's.
# UNDO_DRY=1 (swap2.sh's dry run on copies): the source copies only. The restored sources are touched, so the next ninja
# recompiles them. Without a rebuild each row of the bake can also be turned off per run (NAME=0).
# usage (on the box): bash undo2.sh
set -u
export LC_ALL=C
W=${UNDO_W:-$HOME/bc5-work}; K=${UNDO_K:-$HOME/src/KytyPlus}; B=${UNDO_B:-$W/d19/export/backend}; X=${X:-$W/exp0442/swap-b2}; DRY=${UNDO_DRY:-0}
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; ARCH_PATH=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" | cut -c1-8; }
pgrep '^kyty_emulator' > /dev/null && { echo "undo2: an emulator runs: NOT DONE"; exit 1; }
[ -s "$X/pins.before-b2" ] && [ -s "$X/host.md5" ] && [ -s "$X/be.md5" ] || { echo "undo2: no copies in $X"; exit 1; }
if [ "${UNDO_IN_INT:-0}" != 1 ]; then
  . "$W/exp0413/n/chainlock0417.inc"
  chain_claim "exp 0442: undo of bake 2 (back to tree diff 8a9ed0cf, archive ba25f31c; copies only, no emulator)" 5 || { echo "undo2: no lock: NOT DONE"; exit 1; }
  trap chain_release EXIT
fi
PIN_OLD=; TREE_ADD=; BE_ADD=; NORMAL=; LEAN=; ARCH=
. "$X/pins.before-b2"
[ -n "$PIN_OLD" ] && [ -n "$TREE_ADD" ] && [ -n "$BE_ADD" ] || { echo "undo2: the pins file is incomplete: NOT DONE"; exit 1; }
[ "$DRY" = 1 ] || { [ -n "$NORMAL" ] && [ -n "$LEAN" ] && [ -n "$ARCH" ]; } || { echo "undo2: the pins file is incomplete: NOT DONE"; exit 1; }
(cd "$X/host" && md5sum -c --quiet "$X/host.md5") && (cd "$X/be" && md5sum -c --quiet "$X/be.md5") || { echo "undo2: the copies do not match their md5 lists: NOT DONE"; exit 1; }
if [ "$DRY" != 1 ]; then
    [ "$(m8 "$X/kyty_emulator.normal.before-b2")" = "$NORMAL" ] && [ "$(m8 "$X/kyty_emulator.lean.before-b2")" = "$LEAN" ] \
        && [ "$(m8 "$X/libbc5_backend.a.before-b2")" = "$ARCH" ] || { echo "undo2: the binary copies do not match the pins: NOT DONE"; exit 1; }
fi
ok=1
while read -r _ u; do u=${u#\*}; cp "$X/host/$u" "$K/$u" && touch "$K/$u" || { echo "undo2: cannot restore $u"; ok=0; }; done < "$X/host.md5"
for e in $TREE_ADD; do p=${e%%:*}
    if git -C "$K" ls-files --error-unmatch -- "$p" > /dev/null 2>&1; then git -C "$K" rm -q --cached -- "$p" || { echo "undo2: cannot unstage $p"; ok=0; }; fi
    rm -f "$K/$p" || { echo "undo2: cannot remove $p"; ok=0; }
done
while read -r _ u; do u=${u#\*}; cp "$X/be/$u" "$B/$u" && touch "$B/$u" || { echo "undo2: cannot restore the backend's $u"; ok=0; }; done < "$X/be.md5"
for e in $BE_ADD; do rm -f "$B/${e%%:*}" || { echo "undo2: cannot remove the backend's ${e%%:*}"; ok=0; }; done
if [ "$DRY" != 1 ]; then
    cp -p "$X/libbc5_backend.a.before-b2" "$ARCH_PATH" && cp -p "$X/kyty_emulator.normal.before-b2" "$NB" && cp -p "$X/kyty_emulator.lean.before-b2" "$LB" \
        || { echo "undo2: a copy failed"; ok=0; }
fi
d=$(git -C "$K" diff --no-color f266548 | md5sum | cut -c1-8)
[ "$d" = "$PIN_OLD" ] || { echo "undo2: the tree's diff is $d, not $PIN_OLD"; ok=0; }
(cd "$K" && md5sum -c --quiet "$X/host.md5") || { echo "undo2: the tree files do not read back"; ok=0; }
(cd "$B" && md5sum -c --quiet "$X/be.md5") || { echo "undo2: the backend files do not read back"; ok=0; }
for e in $TREE_ADD; do [ -e "$K/${e%%:*}" ] && { echo "undo2: ${e%%:*} is still there"; ok=0; }; done
for e in $BE_ADD; do [ -e "$B/${e%%:*}" ] && { echo "undo2: the backend's ${e%%:*} is still there"; ok=0; }; done
if [ "$DRY" != 1 ]; then
    [ "$(m8 "$ARCH_PATH")" = "$ARCH" ] || { echo "undo2: the archive is $(m8 "$ARCH_PATH"), not $ARCH"; ok=0; }
    [ "$(m8 "$NB")" = "$NORMAL" ] || { echo "undo2: normal is $(m8 "$NB"), not $NORMAL"; ok=0; }
    [ "$(m8 "$LB")" = "$LEAN" ] || { echo "undo2: lean is $(m8 "$LB"), not $LEAN"; ok=0; }
fi
[ $ok = 1 ] && echo "undo2: back: tree diff $PIN_OLD$([ "$DRY" = 1 ] && echo " (dry run: the copies only)" || echo ", archive $ARCH, normal $NORMAL, lean $LEAN (the sources are touched, so the next ninja recompiles them)")"
[ $ok = 1 ]
