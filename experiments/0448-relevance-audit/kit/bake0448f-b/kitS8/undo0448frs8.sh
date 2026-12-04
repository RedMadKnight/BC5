#!/usr/bin/env bash
# BC5 exp 0448, bake 0448frs8: undo, back to the (k) swap. Puts back what swap0448frs8.sh kept in ~/bc5-work/bake0448frs8: the
# tree's TREE_PINS files and the export's BE_CHANGED files from orig/ (checked against orig.md5) and normal, lean and the archive from their
# *.before-0448frs8 copies (checked against before-0448frs8.md5). Then reads every (k) pin back (the tree diff, direct.cpp,
# policy.cpp, the three binaries). With DRY_PATHS (one path per line) it runs the shortcut check, as undo0448fc.sh does.
# Refuses while an emulator runs or BOX-LOCK holds a foreign line. (k)'s keep directory and undo0448fk.sh are not touched:
# to go back past (k), run this first, then undo0448fk.sh.
#   undo0448frs8.sh [--dry]      --dry: every check, and what would be copied; writes nothing
set -uo pipefail
export LC_ALL=C
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; E=$W/d19/export/backend; LOCK=$W/BOX-LOCK
B=$W/bake0448frs8; BASE=${BASE:-f266548}; DRY=0; [ "${1:-}" = --dry ] && DRY=1
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
HERE=$(cd "$(dirname "$0")" && pwd)
[ -r "$HERE/pins0448frs8.inc" ] || { echo "no pins0448frs8.inc beside this script"; exit 2; }
. "$HERE/pins0448frs8.inc" # OLD_T, OLD_D, TREE_PINS, BE_CHANGED, OLD_N, OLD_L, OLD_A
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
say() { echo "$(date +%T) undo0448frs8: $*"; }
die() { say "STOP: $*"; exit 1; }
emu_runs() { pgrep '^kyty_emulator' > /dev/null && return 0; systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 2> /dev/null | grep -q .; }
emu_runs && die "an emulator or a runner's unit runs"
if [ -s "$LOCK" ]; then
    [ -n "${UNDO_LOCK_LINE:-}" ] && grep -qxF -- "$UNDO_LOCK_LINE" "$LOCK" && [ "$(grep -c . "$LOCK")" = 1 ] || die "BOX-LOCK holds a line: $(cat "$LOCK")"
fi
[ -s "$B/orig.md5" ] || die "no $B/orig.md5 (the swap kept nothing)"
(cd "$B/orig" && md5sum -c --quiet ../orig.md5) || die "the kept sources do not match orig.md5"
for p in $BE_CHANGED; do [ -f "$B/orig/export/${p%%=*}" ] || die "missing $B/orig/export/${p%%=*}"; done
for p in $TREE_PINS; do [ -f "$B/orig/tree/${p%%=*}" ] || die "missing $B/orig/tree/${p%%=*}"; done
BIN=0
if [ -s "$B/before-0448frs8.md5" ]; then
    md5sum -c --quiet "$B/before-0448frs8.md5" || die "a *.before-0448frs8 copy does not match before-0448frs8.md5"
    [ "$(m8 "$NB.before-0448frs8")" = $OLD_N ] && [ "$(m8 "$LB.before-0448frs8")" = $OLD_L ] && [ "$(m8 "$SA.before-0448frs8")" = $OLD_A ] || die "the kept binaries are not $OLD_N / $OLD_L / $OLD_A"
    BIN=1
else
    say "no before-0448frs8.md5: the swap stopped before it kept the binaries; only the sources go back"
fi
if [ "$DRY" = 1 ]; then
    for p in $BE_CHANGED; do echo "would: cp $B/orig/export/${p%%=*} $E/${p%%=*}"; done
    for p in $TREE_PINS; do echo "would: cp $B/orig/tree/${p%%=*} $K/${p%%=*}"; done
    [ "$BIN" = 0 ] || for f in "$NB" "$LB" "$SA"; do echo "would: cp -p $f.before-0448frs8 $f"; done
    say "dry: every kept copy matches its list; nothing written"
    exit 0
fi
for p in $BE_CHANGED; do f=${p%%=*}; cp "$B/orig/export/$f" "$E/$f" || die "restore $f"; done
for p in $TREE_PINS; do f=${p%%=*}; cp "$B/orig/tree/$f" "$K/$f" || die "restore $f"; done
if [ "$BIN" = 1 ]; then
    for f in "$NB" "$LB" "$SA"; do cp -p "$f.before-0448frs8" "$f.undo-0448frs8" && mv -fT "$f.undo-0448frs8" "$f" || die "restore $f"; done
fi
TH=$(git -c core.autocrlf=false -c core.safecrlf=false -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8)
[ "$TH" = $OLD_T ] || die "the tree reads $TH, not $OLD_T"
[ "$(m8 "$E/src/direct.cpp")" = $OLD_D ] || die "the export's direct.cpp is not $OLD_D"
for p in $BE_CHANGED; do f=${p%%=*}; o=${p#*=}; o=${o%%=*}; [ "$(m8 "$E/$f")" = "$o" ] || die "the export's $f is not $o"; done
[ "$BIN" = 0 ] || { [ "$(m8 "$NB")" = $OLD_N ] && [ "$(m8 "$LB")" = $OLD_L ] && [ "$(m8 "$SA")" = $OLD_A ]; } || die "the shared set does not read back as $OLD_N / $OLD_L / $OLD_A"
say "restored the kitRy swap: tree diff $TH, unit $(m8 "$K/src/libs/bc5LleAgc.cpp"), direct.cpp $OLD_D, $(for p in $BE_CHANGED; do printf '%s %s, ' "${p%%=*}" "$(m8 "$E/${p%%=*}")"; done)normal $(m8 "$NB"), lean $(m8 "$LB"), archive $(m8 "$SA")"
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
