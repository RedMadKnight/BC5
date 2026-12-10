#!/usr/bin/env bash
# exp 0454 c8 (2026-12-09): undo454.sh's scheme for swap8.sh. Puts back what swap8.sh kept: the normal and lean
# binaries and the settings file ~/bc5-work/bc5-run.env from their *.before-c8 copies (checked against c8/before-c8.md5),
# then reads every old pin back (c8/undo-pins.inc: normal c819ca08, lean 0aacc4f4, settings 64263beb, archive b2fc1766,
# never touched). With DRY_PATHS given (one path per line) it then runs the shortcut check (play-any.sh in its dry mode,
# lean and normal); without DRY_PATHS the check is skipped and said so. The kept copies stay where they are.
# Refuses while an emulator runs or BOX-LOCK holds a foreign line.
#   undo8.sh [--dry]      --dry: every check, and what would be copied; writes nothing
# Knobs for a stand-in: BC5_WORK.
set -uo pipefail
export LC_ALL=C
W=${BC5_WORK:-$HOME/bc5-work}; LOCK=$W/BOX-LOCK; C=$W/exp0454/c8; DRY=0; [ "${1:-}" = --dry ] && DRY=1
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
ENVF=$W/bc5-run.env
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
say() { echo "$(date +%T) undo8: $*"; }
die() { say "STOP: $*"; exit 1; }
[ -r "$C/undo-pins.inc" ] || die "no $C/undo-pins.inc (the swap kept nothing)"
. "$C/undo-pins.inc" # OLD_N OLD_L OLD_E ARCH
pgrep '^kyty_emulator' > /dev/null && die "an emulator runs"
if [ -s "$LOCK" ]; then
    # the swap calls this script under its own lock line and names it
    [ -n "${UNDO_LOCK_LINE:-}" ] && grep -qxF -- "$UNDO_LOCK_LINE" "$LOCK" && [ "$(grep -c . "$LOCK")" = 1 ] || die "BOX-LOCK holds a line: $(cat "$LOCK")"
fi
[ -s "$C/before-c8.md5" ] || die "no $C/before-c8.md5"
md5sum -c --quiet "$C/before-c8.md5" || die "a *.before-c8 copy does not match before-c8.md5"
[ "$(m8 "$NB.before-c8")" = "$OLD_N" ] && [ "$(m8 "$LB.before-c8")" = "$OLD_L" ] && [ "$(m8 "$ENVF.before-c8")" = "$OLD_E" ] || die "the kept copies are not $OLD_N / $OLD_L / $OLD_E"
if [ "$DRY" = 1 ]; then
    for f in "$NB" "$LB" "$ENVF"; do echo "would: cp -p $f.before-c8 $f"; done
    say "dry: every kept copy matches its list; nothing written"
    exit 0
fi
for f in "$NB" "$LB" "$ENVF"; do cp -p "$f.before-c8" "$f.undo-c8" && mv -fT "$f.undo-c8" "$f" || die "restore $f"; done
[ "$(m8 "$NB")" = "$OLD_N" ] && [ "$(m8 "$LB")" = "$OLD_L" ] && [ "$(m8 "$ENVF")" = "$OLD_E" ] || die "the shared set does not read back as $OLD_N / $OLD_L / $OLD_E"
[ "$(m8 "$SA")" = "$ARCH" ] || die "the archive is not $ARCH"
say "restored: normal $(m8 "$NB"), lean $(m8 "$LB"), settings $(m8 "$ENVF"), archive $(m8 "$SA")"
if [ -z "$(printf '%s' "${DRY_PATHS:-}" | tr -d '[:space:]')" ]; then say "no shortcut check (DRY_PATHS not given)"; exit 0; fi
O=$C/undo-dry-paths.out; : > "$O"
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
