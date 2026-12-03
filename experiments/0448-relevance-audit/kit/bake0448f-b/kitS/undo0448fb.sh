#!/usr/bin/env bash
# BC5 exp 0448, bake 0448fb: undo. Puts back what swap0448fb.sh kept: the bake's tree files and the export's direct.cpp from
# <bake dir>/orig (checked against orig.md5), and the normal binary, the lean binary and the archive from their
# *.before-0448fb copies (checked against before-0448fb.md5), and removes the export and tree files the swap added. Then reads
# every old pin of pins0448fb.inc back (the tree diff, direct.cpp, the three binaries). With DRY_PATHS given (one path per line) it then runs the shortcut check:
# play-any.sh in its dry mode with each path, lean and normal; never without a path (that would start the emulator's
# menu). Without DRY_PATHS the check is skipped and said so. The kept copies stay where they are.
# Refuses while an emulator runs or BOX-LOCK holds a foreign line. Sources go back with a fresh time stamp, so a later
# ninja in a shared build directory compiles them again.
#   undo0448fb.sh [--dry]      --dry: every check, and what would be copied; writes nothing
set -uo pipefail
export LC_ALL=C
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; E=$W/d19/export/backend; LOCK=$W/BOX-LOCK
B=$W/bake0448fb; BASE=${BASE:-f266548}; DRY=0; [ "${1:-}" = --dry ] && DRY=1
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
HERE=$(cd "$(dirname "$0")" && pwd)
[ -r "$HERE/pins0448fb.inc" ] || { echo "no pins0448fb.inc beside this script"; exit 2; }
. "$HERE/pins0448fb.inc" # OLD_T, OLD_D, OLD_N, OLD_L, OLD_A and the tree files (TREE_PINS)
FILES=$(for p in $TREE_PINS; do printf '%s ' "${p%%=*}"; done)
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
say() { echo "$(date +%T) undo0448fb: $*"; }
die() { say "STOP: $*"; exit 1; }
emu_runs() { pgrep '^kyty_emulator' > /dev/null && return 0; systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 2> /dev/null | grep -q .; }
emu_runs && die "an emulator or a runner's unit runs"
if [ -s "$LOCK" ]; then
    # the swap calls this script under its own lock line and names it
    [ -n "${UNDO_LOCK_LINE:-}" ] && grep -qxF -- "$UNDO_LOCK_LINE" "$LOCK" && [ "$(grep -c . "$LOCK")" = 1 ] || die "BOX-LOCK holds a line: $(cat "$LOCK")"
fi
[ -s "$B/orig.md5" ] || die "no $B/orig.md5 (the swap kept nothing)"
(cd "$B/orig" && md5sum -c --quiet ../orig.md5) || die "the kept sources do not match orig.md5"
for f in $FILES; do [ -f "$B/orig/tree/$f" ] || die "missing $B/orig/tree/$f"; done
[ -f "$B/orig/export/src/direct.cpp" ] || die "missing the kept direct.cpp"
BIN=0
if [ -s "$B/before-0448fb.md5" ]; then
    md5sum -c --quiet "$B/before-0448fb.md5" || die "a *.before-0448fb copy does not match before-0448fb.md5"
    [ "$(m8 "$NB.before-0448fb")" = $OLD_N ] && [ "$(m8 "$LB.before-0448fb")" = $OLD_L ] && [ "$(m8 "$SA.before-0448fb")" = $OLD_A ] || die "the kept binaries are not $OLD_N / $OLD_L / $OLD_A"
    BIN=1
else
    say "no before-0448fb.md5: the swap stopped before it kept the binaries; only the sources go back"
fi
if [ "$DRY" = 1 ]; then
    for f in $FILES; do echo "would: cp $B/orig/tree/$f $K/$f"; done
    echo "would: cp $B/orig/export/src/direct.cpp $E/src/direct.cpp"
    for p in ${BE_CHANGED:-}; do echo "would: cp $B/orig/export/${p%%=*} $E/${p%%=*}"; done
    [ ! -s "$B/new-export-files.txt" ] || sed "s#^#would: rm $E/#" "$B/new-export-files.txt"
    [ ! -s "$B/new-tree-files.txt" ] || sed "s#^#would: rm $K/#" "$B/new-tree-files.txt"
    [ "$BIN" = 0 ] || for f in "$NB" "$LB" "$SA"; do echo "would: cp -p $f.before-0448fb $f"; done
    say "dry: every kept copy matches its list; nothing written"
    exit 0
fi
for f in $FILES; do cp "$B/orig/tree/$f" "$K/$f" || die "restore $f"; done
cp "$B/orig/export/src/direct.cpp" "$E/src/direct.cpp" || die "restore direct.cpp"
for p in ${BE_CHANGED:-}; do f=${p%%=*}; cp "$B/orig/export/$f" "$E/$f" || die "restore $f"; done
if [ -s "$B/new-export-files.txt" ]; then # files the swap added to the export
    while IFS= read -r f; do [ -n "$f" ] && rm -f "$E/$f"; done < "$B/new-export-files.txt"
fi
if [ -s "$B/new-tree-files.txt" ]; then # files the swap added to the tree (bake 0448fb: bc5/vf0439.hpp)
    while IFS= read -r f; do [ -n "$f" ] && { git -c core.autocrlf=false -C "$K" reset -q -- "$f" 2> /dev/null; rm -f "$K/$f"; }; done < "$B/new-tree-files.txt"
fi
if [ "$BIN" = 1 ]; then
    for f in "$NB" "$LB" "$SA"; do cp -p "$f.before-0448fb" "$f.undo-0448fb" && mv -fT "$f.undo-0448fb" "$f" || die "restore $f"; done
fi
TH=$(git -c core.autocrlf=false -c core.safecrlf=false -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)
[ "$TH" = $OLD_T ] || die "the tree reads $TH, not $OLD_T"
[ "$(m8 "$E/src/direct.cpp")" = $OLD_D ] || die "the export's direct.cpp is not $OLD_D"
for p in ${BE_CHANGED:-}; do f=${p%%=*}; o=${p#*=}; o=${o%%=*}; [ "$(m8 "$E/$f")" = "$o" ] || die "the export's $f is not $o"; done
[ "$(m8 "$NB")" = $OLD_N ] && [ "$(m8 "$LB")" = $OLD_L ] && [ "$(m8 "$SA")" = $OLD_A ] || die "the shared set does not read back as $OLD_N / $OLD_L / $OLD_A"
say "restored: tree diff $TH, direct.cpp $OLD_D, normal $OLD_N, lean $OLD_L, archive $OLD_A"
if [ -z "$(printf '%s' "${DRY_PATHS:-}" | tr -d '[:space:]')" ]; then say "no shortcut check (DRY_PATHS not given)"; exit 0; fi
O=$B/undo-dry-paths.out; : > "$O"
while IFS= read -r p; do
    [ -n "$p" ] || continue
    for lean in 1 0; do
        echo "== BC5_LEAN=$lean $p" >> "$O"
        BC5_DRY=1 BC5_LEAN=$lean timeout 60 "$W/play-any.sh" "$p" >> "$O" 2>&1 < /dev/null; rc=$?
        echo "== exit $rc" >> "$O"
        [ "$rc" = 0 ] && awk '/^== BC5_LEAN/ {seen = 0; menu = 0} /\[dry-run\]/ {seen = 1} /\[dry-run\] menu/ {menu = 1} END {exit !(seen && !menu)}' "$O" \
            || { say "the shortcut check FAILED for $p (BC5_LEAN=$lean): $O"; exit 1; }
    done
done <<< "$DRY_PATHS"
say "the shortcut check passed for $(grep -c '^== BC5_LEAN' "$O") calls"
