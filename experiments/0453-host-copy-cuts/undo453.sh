#!/usr/bin/env bash
# exp 0453 (2026-12-08): undomca.sh (exp 0449, ba94d26c) for swap453.sh: bake dir ~/bc5-work/bake453, *.before-0453.
# BC5 kits mca1 + mca2, the bake of the memory-copy cuts: undo. Puts back what swapmca.sh kept: the unit and the
# export's files from <bake dir>/orig (checked against orig.md5), removes the headers the swap added to the tree (and
# their intent-to-add entries), and puts the normal binary, the lean binary and the archive back from their
# *.before-0453 copies (checked against before-0453.md5). Then reads every old pin back (undo-pins.inc, written by the
# swap). With DRY_PATHS given (one path per line) it then runs the shortcut check: play-any.sh in its dry mode with
# each path, lean and normal; never without a path. Without DRY_PATHS the check is skipped and said so. The kept
# copies stay where they are.
# Refuses while an emulator runs or BOX-LOCK holds a foreign line. Sources go back with a fresh time stamp, so a later
# ninja in a shared build directory compiles them again.
#   undomca.sh [--dry]      --dry: every check, and what would be copied; writes nothing
set -uo pipefail
export LC_ALL=C
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; E=$W/d19/export/backend; LOCK=$W/BOX-LOCK
B=$W/bake453; BASE=${BASE:-f266548}; DRY=0; [ "${1:-}" = --dry ] && DRY=1; UNIT=src/libs/bc5LleAgc.cpp
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { echo "$(date +%T) undomca: $*"; }
die() { say "STOP: $*"; exit 1; }
[ -r "$B/undo-pins.inc" ] || die "no $B/undo-pins.inc (the swap kept nothing)"
. "$B/undo-pins.inc" # OLD_T, OLD_U, OLD_N, OLD_L, OLD_A, BE_PINS
pgrep -x kyty_emulator > /dev/null && die "an emulator runs"
if [ -s "$LOCK" ]; then
    # the swap calls this script under its own lock line and names it
    [ -n "${UNDO_LOCK_LINE:-}" ] && grep -qxF -- "$UNDO_LOCK_LINE" "$LOCK" && [ "$(grep -c . "$LOCK")" = 1 ] || die "BOX-LOCK holds a line: $(cat "$LOCK")"
fi
[ -s "$B/orig.md5" ] || die "no $B/orig.md5"
(cd "$B/orig" && md5sum -c --quiet ../orig.md5) || die "the kept sources do not match orig.md5"
[ -f "$B/orig/tree/$UNIT" ] || die "missing the kept unit"
while IFS= read -r f; do [ -z "$f" ] || [ -f "$B/orig/export/$f" ] || die "missing the kept $f"; done < "$B/export-files.txt"
BIN=0
if [ -s "$B/before-0453.md5" ]; then
    md5sum -c --quiet "$B/before-0453.md5" || die "a *.before-0453 copy does not match before-0453.md5"
    [ "$(m8 "$NB.before-0453")" = "$OLD_N" ] && [ "$(m8 "$LB.before-0453")" = "$OLD_L" ] && [ "$(m8 "$SA.before-0453")" = "$OLD_A" ] || die "the kept binaries are not $OLD_N / $OLD_L / $OLD_A"
    BIN=1
else
    say "no before-0453.md5: the swap stopped before it kept the binaries; only the sources go back"
fi
if [ "$DRY" = 1 ]; then
    echo "would: cp $B/orig/tree/$UNIT $K/$UNIT"
    sed "s#^\(.*\)\$#would: cp $B/orig/export/\1 $E/\1#" "$B/export-files.txt"
    [ ! -s "$B/new-tree-files.txt" ] || sed "s#^#would: remove (and take out of the index) $K/#" "$B/new-tree-files.txt"
    [ "$BIN" = 0 ] || for f in "$NB" "$LB" "$SA"; do echo "would: cp -p $f.before-0453 $f"; done
    say "dry: every kept copy matches its list; nothing written"
    exit 0
fi
cp "$B/orig/tree/$UNIT" "$K/$UNIT" || die "restore the unit"
while IFS= read -r f; do [ -z "$f" ] || cp "$B/orig/export/$f" "$E/$f" || die "restore $f"; done < "$B/export-files.txt"
if [ -s "$B/new-tree-files.txt" ]; then # the headers the swap added
    while IFS= read -r f; do
        [ -n "$f" ] || continue
        g -C "$K" rm -q --cached --ignore-unmatch -- "$f" > /dev/null 2>&1
        rm -f "$K/$f"
    done < "$B/new-tree-files.txt"
fi
if [ "$BIN" = 1 ]; then
    for f in "$NB" "$LB" "$SA"; do cp -p "$f.before-0453" "$f.undo-0453" && mv -fT "$f.undo-0453" "$f" || die "restore $f"; done
fi
TH=$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)
[ "$TH" = "$OLD_T" ] || die "the tree reads $TH, not $OLD_T"
[ "$(m8 "$K/$UNIT")" = "$OLD_U" ] || die "the unit is not $OLD_U"
for p in $BE_PINS; do f=${p%%=*}; old=${p#*=}; old=${old%%=*}; [ "$(m8 "$E/$f")" = "$old" ] || die "the export's $f is not $old"; done
[ "$BIN" = 0 ] || { [ "$(m8 "$NB")" = "$OLD_N" ] && [ "$(m8 "$LB")" = "$OLD_L" ] && [ "$(m8 "$SA")" = "$OLD_A" ]; } || die "the shared set does not read back as $OLD_N / $OLD_L / $OLD_A"
say "restored: tree diff $TH, unit $OLD_U, the export's files, normal $(m8 "$NB"), lean $(m8 "$LB"), archive $(m8 "$SA")"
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
