#!/usr/bin/env bash
# BC5 exp 0439, bake 0439n (the next bake, on the live tree without patch 0004): undo. Puts back the shared patch, the normal and lean binaries and the backend archive kept
# by the swap as *.before-0439n, each md5-checked against the list the swap wrote (before-0439n.md5), then runs the
# shortcut smoke's dry run. Refuses while an emulator runs or BOX-LOCK is held by someone else.
#   bash undo0439n.sh [--dry]
set -u
W=$HOME/bc5-work; B=$W/exp0439/bake; L=$W/BOX-LOCK; DRY=0; [ "${1:-}" = --dry ] && DRY=1
# SHARED_PATCH: the shared builds' patch file, named by the swap in before-0439n.md5 (TODO(verify) its path at swap time)
SP=${SHARED_PATCH:-$(awk '/0001-bc5-lle-agc.patch.before-0439n$/ {sub(/\.before-0439n$/, "", $2); print $2; exit}' "$B/before-0439n.md5" 2> /dev/null)}
F=("$SP" "$W/kytyplus-build/src/kyty_emulator" "$W/kytyplus-build-lean/src/kyty_emulator" "$W/backend-ubuntu/libbc5_backend.a")
M=$B/before-0439n.md5
[ -n "$SP" ] || { echo "undo0439n: the shared patch path is unknown"; exit 1; }
[ -s "$M" ] || { echo "undo0439n: no $M (the swap never ran)"; exit 1; }
pgrep "^kyty_emulator" > /dev/null && { echo "undo0439n: an emulator runs: refused"; exit 1; }
[ -s "$L" ] && ! grep -q "0439n" "$L" && { echo "undo0439n: BOX-LOCK held: $(cat "$L")"; exit 1; }
for f in "${F[@]}"; do
    k=$f.before-0439n
    [ -f "$k" ] || { echo "undo0439n: missing $k"; exit 1; }
    want=$(awk -v p="$k" '$2 == p {print $1}' "$M"); got=$(md5sum < "$k" | cut -d' ' -f1)
    [ "$want" = "$got" ] || { echo "undo0439n: $k is not the kept copy ($got, list $want)"; exit 1; }
done
for f in "${F[@]}"; do
    if [ "$DRY" = 1 ]; then echo "would: cp -p $f.before-0439n $f"; else cp -p "$f.before-0439n" "$f" && echo "restored $f ($(md5sum < "$f" | cut -c1-8))"; fi
done
[ "$DRY" = 1 ] || BC5_DRY=1 BC5_LEAN=1 "$W/play-any.sh" > /dev/null 2>&1 && echo "undo0439n: done; the shortcut's dry run passed"
