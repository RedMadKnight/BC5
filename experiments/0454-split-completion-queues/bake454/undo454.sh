#!/usr/bin/env bash
# exp 0454 bake (2026-12-09): undo453.sh's scheme for swap454.sh: bake dir ~/bc5-work/bake454, *.before-0454.
# Puts back what swap454.sh kept: the unit from <bake dir>/orig (checked against orig.md5) and the normal and lean
# binaries from their *.before-0454 copies (checked against before-0454.md5). Then reads every old pin back
# (undo-pins.inc, written by the swap): tree diff 19ebcff4, unit 81e2e825, normal 32024220, lean b0c8428e, archive
# b2fc1766 (never touched by this bake). With DRY_PATHS given (one path per line) it then runs the shortcut check:
# play-any.sh in its dry mode with each path, lean and normal; without DRY_PATHS the check is skipped and said so.
# The kept copies stay where they are. Refuses while an emulator runs or BOX-LOCK holds a foreign line. The unit goes
# back with a fresh time stamp, so a later ninja in a shared build directory compiles it again.
#   undo454.sh [--dry]      --dry: every check, and what would be copied; writes nothing
# Knobs for a stand-in: BC5_WORK, KYTY_SRC, BASE.
set -uo pipefail
export LC_ALL=C
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; LOCK=$W/BOX-LOCK
B=$W/bake454; BASE=${BASE:-f266548}; DRY=0; [ "${1:-}" = --dry ] && DRY=1; UNIT=src/libs/bc5LleAgc.cpp
[ -z "${STANDIN_PINS:-}" ] || . "$STANDIN_PINS" # a laptop stand-in only: its own OLD_N / OLD_L / ARCH
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { echo "$(date +%T) undo454: $*"; }
die() { say "STOP: $*"; exit 1; }
[ -r "$B/undo-pins.inc" ] || die "no $B/undo-pins.inc (the swap kept nothing)"
. "$B/undo-pins.inc" # OLD_T OLD_U OLD_N OLD_L ARCH
pgrep -x kyty_emulator > /dev/null && die "an emulator runs"
if [ -s "$LOCK" ]; then
    # the swap calls this script under its own lock line and names it
    [ -n "${UNDO_LOCK_LINE:-}" ] && grep -qxF -- "$UNDO_LOCK_LINE" "$LOCK" && [ "$(grep -c . "$LOCK")" = 1 ] || die "BOX-LOCK holds a line: $(cat "$LOCK")"
fi
[ -s "$B/orig.md5" ] || die "no $B/orig.md5"
(cd "$B/orig" && md5sum -c --quiet ../orig.md5) || die "the kept unit does not match orig.md5"
[ "$(m8 "$B/orig/tree/$UNIT")" = "$OLD_U" ] || die "the kept unit is not $OLD_U"
BIN=0
if [ -s "$B/before-0454.md5" ]; then
    md5sum -c --quiet "$B/before-0454.md5" || die "a *.before-0454 copy does not match before-0454.md5"
    [ "$(m8 "$NB.before-0454")" = "$OLD_N" ] && [ "$(m8 "$LB.before-0454")" = "$OLD_L" ] || die "the kept binaries are not $OLD_N / $OLD_L"
    BIN=1
else
    say "no before-0454.md5: the swap stopped before it kept the binaries; only the unit goes back"
fi
if [ "$DRY" = 1 ]; then
    echo "would: cp $B/orig/tree/$UNIT $K/$UNIT"
    [ "$BIN" = 0 ] || for f in "$NB" "$LB"; do echo "would: cp -p $f.before-0454 $f"; done
    say "dry: every kept copy matches its list; nothing written"
    exit 0
fi
cp "$B/orig/tree/$UNIT" "$K/$UNIT" || die "restore the unit"
if [ "$BIN" = 1 ]; then
    for f in "$NB" "$LB"; do cp -p "$f.before-0454" "$f.undo-0454" && mv -fT "$f.undo-0454" "$f" || die "restore $f"; done
fi
TH=$(g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)
[ "$TH" = "$OLD_T" ] || die "the tree reads $TH, not $OLD_T"
[ "$(m8 "$K/$UNIT")" = "$OLD_U" ] || die "the unit is not $OLD_U"
[ "$(m8 "$SA")" = "$ARCH" ] || die "the archive is not $ARCH"
[ "$BIN" = 0 ] || { [ "$(m8 "$NB")" = "$OLD_N" ] && [ "$(m8 "$LB")" = "$OLD_L" ]; } || die "the shared set does not read back as $OLD_N / $OLD_L"
say "restored: tree diff $TH, unit $OLD_U, normal $(m8 "$NB"), lean $(m8 "$LB"), archive $(m8 "$SA")"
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
