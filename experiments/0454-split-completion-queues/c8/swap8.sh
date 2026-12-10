#!/usr/bin/env bash
# exp 0454 c8 (2026-12-09, the maintainer's deadline: one shared build for all four titles): swap454.sh's scheme for
# candidate c8. Only on the top's word, after the acceptance runs. Puts the candidate in the shared places:
#   the shared binaries   normal and lean COPIED from the c8 pins (~/bc5-work/exp0454/c8/kyty_emulator-{normal,lean},
#                         pin8.sh's copies of exp 0451's priv451c12 build, the files the acceptance ran), not rebuilt
#   the settings file     ~/bc5-work/bc5-run.env, which both desktop shortcuts read (play-switch.sh -> the bc5play
#                         session -> play-any.sh -> play-title.sh; play-any.sh itself in the desktop fallback): the old
#                         file plus one block with c8.words' 54 words (c12). No shortcut file is touched.
# Everything it replaces is kept first: each binary beside itself as *.before-c8, the settings file as
# bc5-run.env.before-c8, their md5s in c8/before-c8.md5, the old pins in c8/undo-pins.inc. undo8.sh puts them back.
# NOT done (known debt, said in the report): the shared KytyPlus tree, TREE-DIFF and the shared archive stay bake
# 0454's (9038a1ee / b2fc1766): the c8 binaries are built from exp 0451's tree with its own backend archive and exp 0452's
# presenter archive, so the shared sources no longer match the shared binaries until a bake of the 0451 tree.
#   swap8.sh check    every pin; writes nothing shared, takes no lock
#   swap8.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh in its dry mode, one per line.
# Knobs for a stand-in: BC5_WORK.
set -uo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; LOCK=$W/BOX-LOCK; C=$W/exp0454/c8
OLD_N=c819ca08; OLD_L=0aacc4f4; OLD_E=64263beb; ARCH=b2fc1766
[ -z "${STANDIN_PINS:-}" ] || . "$STANDIN_PINS" # a laptop stand-in only: its own OLD_N / OLD_L / OLD_E / ARCH
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
ENVF=$W/bc5-run.env; WORDS=$C/c8.words; CN=$C/kyty_emulator-normal; CL=$C/kyty_emulator-lean
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
say() { mkdir -p "$C"; echo "$(date +%T) swap8: $*" | tee -a "$C/swap8.log"; }
die() { say "STOP: $*"; exit 1; }
emu_runs() { pgrep -x kyty_emulator > /dev/null || pgrep '^kyty_emulator' > /dev/null; }
NEW_N=$(cat "$C/normal.md5" 2> /dev/null); NEW_L=$(cat "$C/lean.md5" 2> /dev/null)
dry_paths() { # as swap454.sh's: play-any.sh in its dry mode with each path, lean and normal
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
block() { # the settings block: a marker line, then c8.words without its comments
    echo "# exp 0454 c8 (swap8.sh, $(date '+%F %T')): the fourth title's fixes for every title (exp 0451 kit c12); undo: bash $HERE/undo8.sh"
    grep -v '^#' "$WORDS" | grep -v '^$'
}
T=
check() {
    emu_runs && die "an emulator runs"
    [ -s "$LOCK" ] && die "BOX-LOCK holds a line: $(cat "$LOCK")"
    [ -f "$HERE/undo8.sh" ] || die "undo8.sh is not beside this script"
    [ -n "$NEW_N" ] && [ -n "$NEW_L" ] || die "no c8/normal.md5 or c8/lean.md5 (pin8.sh writes them)"
    [ "$(m8 "$NB")" = "$OLD_N" ] && [ "$(m8 "$LB")" = "$OLD_L" ] && [ "$(m8 "$SA")" = "$ARCH" ] || die "the shared set is not $OLD_N / $OLD_L / $ARCH"
    [ "$(m8 "$ENVF")" = "$OLD_E" ] || die "the settings file is $(m8 "$ENVF"), not $OLD_E"
    [ "$(m8 "$CN")" = "$NEW_N" ] && [ "$(m8 "$CL")" = "$NEW_L" ] || die "the c8 pins are not $NEW_N / $NEW_L"
    [ "$(grep -v '^#' "$WORDS" | grep -c '=')" = 54 ] || die "c8.words does not hold 54 words"
    grep -v '^#' "$WORDS" | grep -qE '^(BC5_DIRECT_(LAZY|EAGER)_NAMES|BC5_SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER|BC5_DIRECT_FLAT_APERTURE|KYTY_BC5_INPUT_CMD)=' && die "c8.words names a title, route or flat-aperture word"
    grep -qF '# exp 0454 c8 (swap8.sh' "$ENVF" && die "the settings file already holds a c8 block"
    [ ! -e "$C/before-c8.md5" ] || die "$C/before-c8.md5 exists: a swap ran already (undo first, or move it aside)"
    for f in "$NB" "$LB" "$ENVF"; do [ ! -e "$f.before-c8" ] || die "$f.before-c8 exists"; done
    T=$(mktemp -d) || die mktemp
    { cat "$ENVF"; block; } > "$T/bc5-run.env" || die "the new settings file"
    say "check: shared $OLD_N / $OLD_L / settings $OLD_E -> c8 $NEW_N / $NEW_L / settings $(m8 "$T/bc5-run.env") ($(block | grep -c '='), words added)"
}
need_paths() { [ -n "$(printf '%s' "${DRY_PATHS:-}" | tr -d '[:space:]')" ] || die "DRY_PATHS is empty: the swap needs the paths for the shortcut check"; }
LINE=
lock() {
    LINE="exp0454 | c8 swap, token $(date +%s)$$ | $(date '+%F %T')"
    [ -e "$LOCK" ] || touch "$LOCK"
    local tl=$LOCK.c8-$$.new al=$LOCK.c8-$$.aside
    printf '%s\n' "$LINE" > "$tl" && mv -T "$LOCK" "$al" && ln "$tl" "$LOCK" || { [ -e "$LOCK" ] || mv -T "$al" "$LOCK"; rm -f "$tl"; die "the lock claim failed"; }
    if [ -s "$al" ]; then mv -fT "$al" "$LOCK"; rm -f "$tl"; die "a foreign lock line arrived"; fi
    rm -f "$al" "$tl"
}
unlock() { if [ -n "$LINE" ] && [ -f "$LOCK" ] && grep -qxF -- "$LINE" "$LOCK"; then grep -vxF -- "$LINE" "$LOCK" > "$LOCK.c8-$$.rel"; mv -fT "$LOCK.c8-$$.rel" "$LOCK"; fi; }
finish() { unlock; [ -z "$T" ] || rm -rf "$T"; }
trap finish EXIT
keep() {
    for f in "$NB" "$LB" "$ENVF"; do cp -p "$f" "$f.before-c8" || die "keep $f"; done
    md5sum "$NB.before-c8" "$LB.before-c8" "$ENVF.before-c8" > "$C/before-c8.md5" || die before-c8.md5
    printf 'OLD_N=%s\nOLD_L=%s\nOLD_E=%s\nARCH=%s\n' "$OLD_N" "$OLD_L" "$OLD_E" "$ARCH" > "$C/undo-pins.inc"
    say "kept: binaries and settings file as *.before-c8 (c8/before-c8.md5), the old pins in c8/undo-pins.inc"
}
back() { say "undoing: $*"; BC5_WORK=$W UNDO_LOCK_LINE=$LINE DRY_PATHS=${DRY_PATHS:-} bash "$HERE/undo8.sh" 2>&1 | tee -a "$C/swap8.log"; die "$* (undone, see above)"; }
swap() {
    need_paths; check; say "check: ok"; lock; keep
    cp -p "$CN" "$NB.new-c8" && mv -fT "$NB.new-c8" "$NB" || back "copy the normal binary"
    cp -p "$CL" "$LB.new-c8" && mv -fT "$LB.new-c8" "$LB" || back "copy the lean binary"
    cp "$T/bc5-run.env" "$ENVF.new-c8" && mv -fT "$ENVF.new-c8" "$ENVF" || back "write the settings file"
    [ "$(m8 "$NB")" = "$NEW_N" ] && [ "$(m8 "$LB")" = "$NEW_L" ] && [ "$(m8 "$SA")" = "$ARCH" ] || back "the shared set does not read back as $NEW_N / $NEW_L / $ARCH"
    [ "$(m8 "$ENVF")" = "$(m8 "$T/bc5-run.env")" ] || back "the settings file does not read back"
    [ -x "$NB" ] && [ -x "$LB" ] || back "a binary is not executable"
    dry_paths "$C/dry-paths.out" || back "the shortcut check failed ($C/dry-paths.out)"
    grep -a '\[dry-run\]' "$C/dry-paths.out" | sort | uniq -c | tee -a "$C/swap8.log"
    say "swap: normal $OLD_N -> $(m8 "$NB"), lean $OLD_L -> $(m8 "$LB"), settings $OLD_E -> $(m8 "$ENVF"), archive $(m8 "$SA") unchanged; the shortcut check passed for $(grep -c '^== BC5_LEAN' "$C/dry-paths.out") calls"
    say "undo: bash $HERE/undo8.sh"
}
case "${1:-}" in
    check) check && say "check: ok (nothing written)" ;;
    swap) swap ;;
    *) echo "usage: swap8.sh check|swap"; exit 2 ;;
esac
