#!/usr/bin/env bash
# exp 0454 bake (2026-12-09): swap453.sh's scheme for bake 0454 (one unit, two binaries, no backend change). Only on
# the top's word, after the acceptance runs of the candidate. Puts the candidate build454b.sh made in the shared places:
#   the shared KytyPlus tree    src/libs/bc5LleAgc.cpp MADE HERE from the live unit (81e2e825) by mkb454.py, held
#                               against the candidate's unit (cmp) and NEW_U; the tree diff must then read NEW_T
#   the shared binaries         normal and lean COPIED from the candidate's build directories (the files the acceptance
#                               ran), not rebuilt; the archive b2fc1766 is not touched (checked before and after)
# Everything it replaces is kept first: the unit under <bake dir>/orig (orig.md5), each binary beside itself as
# *.before-0454 (before-0454.md5), the old pins in undo-pins.inc. undo454.sh puts them back.
#   swap454.sh check    every pin, the unit made in a temporary directory; writes nothing shared, no lock
#   swap454.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh, one per line, as for swap453.sh.
# No emulator is started by this script. Not done here (the repository's side): series 0008 and TREE-DIFF are already
# in the commit that carries this kit; the HANDOFF row and CLAUDE.md's current-state bullet follow the swap.
# Knobs for a stand-in: BC5_WORK, KYTY_SRC, BASE.
set -uo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; LOCK=$W/BOX-LOCK; BASE=${BASE:-f266548}
B=$W/bake454; UNIT=src/libs/bc5LleAgc.cpp
OLD_T=19ebcff4; OLD_U=81e2e825; OLD_N=32024220; OLD_L=b0c8428e; ARCH=b2fc1766
[ -z "${STANDIN_PINS:-}" ] || . "$STANDIN_PINS" # a laptop stand-in only: its own OLD_N / OLD_L / ARCH
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
[ -r "$B/cand/pins.inc" ] || { echo "no $B/cand/pins.inc (build454b.sh writes it)"; exit 2; }
. "$B/cand/pins.inc" # NEW_T NEW_U NEW_N NEW_L CAND
for v in NEW_T NEW_U NEW_N NEW_L CAND; do eval "x=\${$v:-}"; [ -n "$x" ] || { echo "the pins: $v is not set"; exit 2; }; done
CN=$CAND/build-normal/src/kyty_emulator; CL=$CAND/build-lean/src/kyty_emulator
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { mkdir -p "$B"; echo "$(date +%T) swap454: $*" | tee -a "$B/swap454.log"; }
die() { say "STOP: $*"; exit 1; }
tree_hash() { g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8; }
emu_runs() { pgrep -x kyty_emulator > /dev/null; }
dry_paths() { # as swap453.sh's: play-any.sh in its dry mode with each path, lean and normal; never without a path
    local p lean rc
    : > "$1"
    while IFS= read -r p; do
        [ -n "$p" ] || continue
        for lean in 1 0; do
            echo "== BC5_LEAN=$lean $p" >> "$1"
            BC5_DRY=1 BC5_LEAN=$lean timeout 60 "$W/play-any.sh" "$p" >> "$1" 2>&1 < /dev/null; rc=$?
            echo "== exit $rc" >> "$1"
            [ "$rc" = 0 ] || return 1
            awk '/^== BC5_LEAN/ {seen = 0; menu = 0} /\[dry-run\]/ {seen = 1} /\[dry-run\] menu/ {menu = 1} END {exit !(seen && !menu)}' "$1" || return 1
        done
    done <<< "$DRY_PATHS"
    return 0
}
T=
check() {
    emu_runs && die "an emulator runs"
    [ -s "$LOCK" ] && die "BOX-LOCK holds a line: $(cat "$LOCK")"
    [ -f "$HERE/undo454.sh" ] && [ -f "$HERE/mkb454.py" ] || die "undo454.sh or mkb454.py is not beside this script"
    [ "$(tree_hash)" = "$OLD_T" ] || die "the tree is not $OLD_T"
    [ "$(m8 "$K/$UNIT")" = "$OLD_U" ] || die "the live unit is not $OLD_U"
    [ "$(m8 "$NB")" = "$OLD_N" ] && [ "$(m8 "$LB")" = "$OLD_L" ] && [ "$(m8 "$SA")" = "$ARCH" ] || die "the shared set is not $OLD_N / $OLD_L / $ARCH"
    [ "$(m8 "$CN")" = "$NEW_N" ] && [ "$(m8 "$CL")" = "$NEW_L" ] || die "the candidate is not $NEW_N / $NEW_L"
    [ ! -e "$B/before-0454.md5" ] || die "$B/before-0454.md5 exists: a swap ran already (undo first, or move it aside)"
    for f in "$NB" "$LB"; do [ ! -e "$f.before-0454" ] || die "$f.before-0454 exists"; done
    T=$(mktemp -d) || die mktemp
    cp "$K/$UNIT" "$T/unit.cpp" && python3 -I "$HERE/mkb454.py" "$T/unit.cpp" > "$T/mkb454.out" 2>&1 || die "mkb454.py failed on the live unit: $(cat "$T/mkb454.out")"
    [ "$(m8 "$T/unit.cpp")" = "$NEW_U" ] || die "the unit made here is $(m8 "$T/unit.cpp"), not $NEW_U"
    cmp -s "$T/unit.cpp" "$CAND/tree/$UNIT" || die "the unit made here differs from the candidate's tree"
}
need_paths() { [ -n "$(printf '%s' "${DRY_PATHS:-}" | tr -d '[:space:]')" ] || die "DRY_PATHS is empty: the swap needs the paths for the shortcut check"; }
LINE=
lock() {
    LINE="exp0454 | bake 0454 (rs454), token $(date +%s)$$ | $(date '+%F %T')"
    [ -e "$LOCK" ] || touch "$LOCK"
    local tl=$LOCK.b454-$$.new al=$LOCK.b454-$$.aside
    printf '%s\n' "$LINE" > "$tl" && mv -T "$LOCK" "$al" && ln "$tl" "$LOCK" || { [ -e "$LOCK" ] || mv -T "$al" "$LOCK"; rm -f "$tl"; die "the lock claim failed"; }
    if [ -s "$al" ]; then mv -fT "$al" "$LOCK"; rm -f "$tl"; die "a foreign lock line arrived"; fi
    rm -f "$al" "$tl"
}
unlock() { if [ -n "$LINE" ] && [ -f "$LOCK" ] && grep -qxF -- "$LINE" "$LOCK"; then grep -vxF -- "$LINE" "$LOCK" > "$LOCK.b454-$$.rel"; mv -fT "$LOCK.b454-$$.rel" "$LOCK"; fi; }
finish() { unlock; [ -z "$T" ] || rm -rf "$T"; }
trap finish EXIT
keep() {
    mkdir -p "$B/orig/tree/src/libs" || die mkdir
    cp -p "$K/$UNIT" "$B/orig/tree/$UNIT" || die "keep the unit"
    (cd "$B/orig" && find . -type f | sort | xargs md5sum) > "$B/orig.md5" || die orig.md5
    for f in "$NB" "$LB"; do cp -p "$f" "$f.before-0454" || die "keep $f"; done
    md5sum "$NB.before-0454" "$LB.before-0454" > "$B/before-0454.md5" || die before-0454.md5
    printf 'OLD_T=%s\nOLD_U=%s\nOLD_N=%s\nOLD_L=%s\nARCH=%s\n' "$OLD_T" "$OLD_U" "$OLD_N" "$OLD_L" "$ARCH" > "$B/undo-pins.inc"
    say "kept: the unit in $B/orig (orig.md5), binaries as *.before-0454 (before-0454.md5), the old pins in undo-pins.inc"
}
back() { say "undoing: $*"; BC5_WORK=$W KYTY_SRC=$K BASE=$BASE UNDO_LOCK_LINE=$LINE DRY_PATHS=${DRY_PATHS:-} bash "$HERE/undo454.sh" 2>&1 | tee -a "$B/swap454.log"; die "$* (undone, see above)"; }
swap() {
    need_paths; check; say "check: ok"; lock; keep
    cp "$T/unit.cpp" "$K/$UNIT" || back "copy the unit"
    [ "$(m8 "$K/$UNIT")" = "$NEW_U" ] || back "the unit does not read back as $NEW_U"
    NEWT=$(tree_hash); [ "$NEWT" = "$NEW_T" ] || back "the tree reads $NEWT, not $NEW_T"
    cp -p "$CN" "$NB.new-0454" && mv -fT "$NB.new-0454" "$NB" || back "copy the normal binary"
    cp -p "$CL" "$LB.new-0454" && mv -fT "$LB.new-0454" "$LB" || back "copy the lean binary"
    [ "$(m8 "$NB")" = "$NEW_N" ] && [ "$(m8 "$LB")" = "$NEW_L" ] && [ "$(m8 "$SA")" = "$ARCH" ] || back "the shared set does not read back as $NEW_N / $NEW_L / $ARCH"
    [ -x "$NB" ] && [ -x "$LB" ] || back "a binary is not executable"
    dry_paths "$B/dry-paths.out" || back "the shortcut check failed ($B/dry-paths.out)"
    grep -a '\[dry-run\]' "$B/dry-paths.out" | sort | uniq -c | tee -a "$B/swap454.log"
    say "swap: tree diff $OLD_T -> $NEWT, unit $OLD_U -> $(m8 "$K/$UNIT"), normal $OLD_N -> $(m8 "$NB"), lean $OLD_L -> $(m8 "$LB"), archive $(m8 "$SA") unchanged; the shortcut check passed for $(grep -c '^== BC5_LEAN' "$B/dry-paths.out") calls"
    say "undo: bash $HERE/undo454.sh"
}
case "${1:-}" in
    check) check && say "check: ok (the unit made here from the live unit reads as the candidate's $NEW_U; nothing written)" ;;
    swap) swap ;;
    *) echo "usage: swap454.sh check|swap"; exit 2 ;;
esac
