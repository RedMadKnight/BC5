#!/usr/bin/env bash
# BC5 exp 0448, bake 0448frs7 (tags fz448, mg448, pl448r1, sr448, th448, rs448): the swap of the shared builds from (k) to
# (r). Only on the top session's word. (r) changes two tree files, the unit src/libs/bc5LleAgc.cpp (0af37a7e -> ddff9b6c)
# and src/libs/libAmpr.cpp (sr448), both from new/. The export's direct.cpp is checked, never written. Puts in the shared
# places:
#   the shared KytyPlus tree    the files of TREE_PINS replaced from new/ (by their base name), the old ones kept
#   the shared backend export   the files of BE_CHANGED replaced from be-changed/ (none in (l)), the old ones kept
#   the shared binaries         normal, lean and the archive COPIED from the private build of fkchain.sh (the files the
#                               smokes ran), not rebuilt: OLD_N / OLD_L / OLD_A -> NEW_N / NEW_L / NEW_A
# (the values are in pins0448frs7.inc). Its own keep directory ~/bc5-work/bake0448frs7 and *.before-0448frs7 copies, so the
# (k) swap's keep directory (~/bc5-work/bake0448fk) and undo0448fk.sh stay intact. undo0448frs7.sh puts (k) back.
#   swap0448frs7.sh check    every pin; writes nothing shared, no lock
#   swap0448frs7.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh, one per line, as for swap0448fc.sh.
# No emulator is started by this script. The shared build directories are not rebuilt.
set -uo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; E=$W/d19/export/backend; LOCK=$W/BOX-LOCK
[ -r "$HERE/pins0448frs7.inc" ] || { echo "no pins0448frs7.inc beside this script"; exit 2; }
. "$HERE/pins0448frs7.inc"
for v in OLD_T OLD_D TREE_PINS OLD_N OLD_L OLD_A NEW_N NEW_L NEW_A CAND_DIR; do
    eval "x=\${$v:-}"; [ -n "$x" ] && [ "$x" != TO-FILL ] || { echo "pins0448frs7.inc: $v is not set (the binary pins come from the box's build)"; exit 2; }
done
B=$W/bake0448frs7; C=${CAND:-$W/exp0448/d/$CAND_DIR}; BASE=${BASE:-f266548}
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
say() { mkdir -p "$B"; echo "$(date +%T) swap0448frs7: $*" | tee -a "$B/swap0448frs7.log"; }
die() { say "STOP: $*"; exit 1; }
tree_hash() { git -c core.autocrlf=false -c core.safecrlf=false -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8; }
emu_runs() { pgrep '^kyty_emulator' > /dev/null && return 0; systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 2> /dev/null | grep -q .; }
dry_paths() { # $1 = the output file; play-any.sh is never called without a path (that starts the menu)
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
CA=
check() {
    emu_runs && die "an emulator runs"
    [ -s "$LOCK" ] && die "BOX-LOCK holds a line: $(cat "$LOCK")"
    [ -f "$HERE/undo0448frs7.sh" ] || die "undo0448frs7.sh is not beside this script"
    [ "$(tree_hash)" = $OLD_T ] || die "the tree is not $OLD_T (the kitRy swap)"
    for p in $TREE_PINS; do
        f=${p%%=*}; o=${p#*=}; o=${o%%=*}
        [ "$(m8 "$K/$f")" = "$o" ] || die "the tree's $f is $(m8 "$K/$f"), not $o"
        [ "$(m8 "$HERE/new/$(basename "$f")")" = "${p##*=}" ] || die "new/$(basename "$f") is not ${p##*=}"
    done
    [ "$(m8 "$E/src/direct.cpp")" = $OLD_D ] || die "the export's direct.cpp is not $OLD_D"
    local p f o
    for p in $BE_CHANGED; do
        f=${p%%=*}; o=${p#*=}; o=${o%%=*}
        [ "$(m8 "$E/$f")" = "$o" ] || die "the export's $f is $(m8 "$E/$f"), not $o"
        [ "$(m8 "$HERE/be-changed/$f")" = "${p##*=}" ] || die "be-changed/$f is not ${p##*=}"
    done
    [ "$(m8 "$NB")" = $OLD_N ] && [ "$(m8 "$LB")" = $OLD_L ] && [ "$(m8 "$SA")" = $OLD_A ] || die "the shared set is not $OLD_N / $OLD_L / $OLD_A (the kitRy swap)"
    [ "$(m8 "$C/normal/kyty_emulator")" = $NEW_N ] && [ "$(m8 "$C/lean/kyty_emulator")" = $NEW_L ] || die "the candidate in $C is not $NEW_N / $NEW_L"
    CA=$(find "$C" -name libbc5_backend.a -type f 2> /dev/null | while read -r a; do [ "$(m8 "$a")" = $NEW_A ] && { echo "$a"; break; }; done)
    [ -n "$CA" ] || die "no libbc5_backend.a with md5 $NEW_A under $C"
    [ ! -e "$B/before-0448frs7.md5" ] || die "$B/before-0448frs7.md5 exists: a swap ran already (undo first, or move the directory aside)"
    for f in "$NB" "$LB" "$SA"; do [ ! -e "$f.before-0448frs7" ] || die "$f.before-0448frs7 exists"; done
}
LINE=
lock() {
    LINE="exp 0448 | bake 0448frs7 swap, token $(date +%s)$$ | $(date '+%F %T')"
    [ -e "$LOCK" ] || touch "$LOCK"
    local tl=$LOCK.b448s3-$$.new al=$LOCK.b448s3-$$.aside
    printf '%s\n' "$LINE" > "$tl" && mv -T "$LOCK" "$al" && ln "$tl" "$LOCK" || { [ -e "$LOCK" ] || mv -T "$al" "$LOCK"; rm -f "$tl"; die "the lock claim failed"; }
    if [ -s "$al" ]; then mv -fT "$al" "$LOCK"; rm -f "$tl"; die "a foreign lock line arrived"; fi
    rm -f "$al" "$tl"
}
unlock() { if [ -n "$LINE" ] && [ -f "$LOCK" ] && grep -qxF -- "$LINE" "$LOCK"; then grep -vxF -- "$LINE" "$LOCK" > "$LOCK.b448s3-$$.rel"; mv -fT "$LOCK.b448s3-$$.rel" "$LOCK"; fi; }
trap unlock EXIT
keep() {
    local p f
    mkdir -p "$B/orig/export" "$B/orig/tree" || die mkdir
    for p in $TREE_PINS; do f=${p%%=*}; mkdir -p "$B/orig/tree/$(dirname "$f")" && cp -p "$K/$f" "$B/orig/tree/$f" || die "keep $f"; done
    for p in $BE_CHANGED; do f=${p%%=*}; mkdir -p "$B/orig/export/$(dirname "$f")" && cp -p "$E/$f" "$B/orig/export/$f" || die "keep $f"; done
    (cd "$B/orig" && find . -type f | sort | xargs md5sum) > "$B/orig.md5" || die orig.md5
    for f in "$NB" "$LB" "$SA"; do cp -p "$f" "$f.before-0448frs7" || die "keep $f"; done
    md5sum "$NB.before-0448frs7" "$LB.before-0448frs7" "$SA.before-0448frs7" > "$B/before-0448frs7.md5" || die before-0448frs7.md5
    say "kept: sources in $B/orig (orig.md5), binaries as *.before-0448frs7 (before-0448frs7.md5)"
}
back() { say "undoing: $*"; BC5_WORK=$W KYTY_SRC=$K BASE=$BASE UNDO_LOCK_LINE=$LINE DRY_PATHS=${DRY_PATHS:-} bash "$HERE/undo0448frs7.sh" 2>&1 | tee -a "$B/swap0448frs7.log"; die "$* (undone, see above)"; }
swap() {
    [ -n "$(printf '%s' "${DRY_PATHS:-}" | tr -d '[:space:]')" ] || die "DRY_PATHS is empty: the swap needs the paths for the shortcut check"
    check; say "check: ok"; lock; keep
    local p f
    for p in $TREE_PINS; do f=${p%%=*}; cp "$HERE/new/$(basename "$f")" "$K/$f" && [ "$(m8 "$K/$f")" = "${p##*=}" ] || back "copy the tree's new $f"; done
    for p in $BE_CHANGED; do f=${p%%=*}; cp "$HERE/be-changed/$f" "$E/$f" && [ "$(m8 "$E/$f")" = "${p##*=}" ] || back "copy the export's new $f"; done
    [ "$NEW_T" = TO-FILL ] || [ "$(tree_hash)" = "$NEW_T" ] || back "the tree reads $(tree_hash), not $NEW_T"
    local nd=$OLD_D # direct.cpp as it must read now: BE_CHANGED's new md5 when the swap replaced it, else OLD_D
    for p in $BE_CHANGED; do [ "${p%%=*}" = src/direct.cpp ] && nd=${p##*=}; done
    [ "$(m8 "$E/src/direct.cpp")" = "$nd" ] || back "the export's direct.cpp is not $nd"
    cp -p "$C/normal/kyty_emulator" "$NB.new-0448frs7" && mv -fT "$NB.new-0448frs7" "$NB" || back "copy the normal binary"
    cp -p "$C/lean/kyty_emulator" "$LB.new-0448frs7" && mv -fT "$LB.new-0448frs7" "$LB" || back "copy the lean binary"
    cp -p "$CA" "$SA.new-0448frs7" && mv -fT "$SA.new-0448frs7" "$SA" || back "copy the archive"
    [ "$(m8 "$NB")" = $NEW_N ] && [ "$(m8 "$LB")" = $NEW_L ] && [ "$(m8 "$SA")" = $NEW_A ] || back "the shared set does not read back as $NEW_N / $NEW_L / $NEW_A"
    [ -x "$NB" ] && [ -x "$LB" ] || back "a binary is not executable"
    dry_paths "$B/dry-paths.out" || back "the shortcut check failed ($B/dry-paths.out)"
    grep -a '\[dry-run\]' "$B/dry-paths.out" | sort | uniq -c | tee -a "$B/swap0448frs7.log"
    say "swap: tree diff $(tree_hash) (NEW_T), unit $(m8 "$K/src/libs/bc5LleAgc.cpp"), export direct.cpp $(m8 "$E/src/direct.cpp"), policy.cpp $(m8 "$E/src/policy.cpp"), normal $(m8 "$NB"), lean $(m8 "$LB"), archive $(m8 "$SA"); the shortcut check passed for $(grep -c '^== BC5_LEAN' "$B/dry-paths.out") calls"
    say "undo: bash $HERE/undo0448frs7.sh (to the kitRy swap); kitRy's own undo only after it"
}
case "${1:-}" in
    check) check && say "check: ok (nothing written)" ;;
    swap) swap ;;
    *) echo "usage: swap0448frs7.sh check|swap"; exit 2 ;;
esac
