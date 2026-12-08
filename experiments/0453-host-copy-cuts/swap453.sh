#!/usr/bin/env bash
# exp 0453 (2026-12-08): swapmca.sh (exp 0449, a4ff390a) for the 0453 bake: the kits from ~/bc5-work/mca, plus cut a6
# (mk453.py --final) on the backend and exp 0451's mb451 (mkmb451s.py) on the unit last; binaries kept as *.before-0453.
# BC5 kits mca1 + mca2, the bake of the after-acceptance forms: the swap of the shared builds. Only on the
# maintainer's word. Puts the candidate that mcachain.sh built and smoked with MCA_FORM=final in the shared places:
#   the shared KytyPlus tree    the unit and the new headers of the baked cuts, MADE HERE from the live files by the
#                               kits' final patchers for exactly the cuts the candidate was built with (CUTS), and held
#                               against the candidate's pins; the new headers are added intent-to-add, so the tree diff
#                               shows them (tools/scripts/kytyplus-tree.sh's rule)
#   the shared backend export   src/direct.cpp, src/full_state.cpp, src/indirect_check.cpp and
#                               include/bc5/indirect_check.hpp as the cuts change them (the ones a left-out cut would
#                               change stay as they are), made the same way
#   the shared binaries         normal, lean and the archive COPIED from the private build (the files the smokes ran),
#                               not rebuilt
# A cut that failed its compare run is left out by building the candidate without it (MCA_CUTS of mcachain.sh): the
# pins file then names the cuts, and this script makes the sources for those cuts. Nothing is edited by hand.
# Pins: <kit>/mca-pins.inc is the file mcachain.sh wrote (raw-final/mca-pins.inc: CUTS, OLD_U/NEW_U, BE_PINS,
# NEW_HDRS, NEW_N/NEW_L/NEW_A, CAND); <kit>/shared-pins.inc holds the shared state the swap starts from (OLD_T, OLD_N,
# OLD_L, OLD_A, filled in on the box from the last bake's record).
# Everything it replaces is kept first: the sources under <bake dir>/orig/ (orig.md5), each binary beside itself as
# *.before-0453 (before-0453.md5). undomca.sh puts them back.
#   swapmca.sh newt     prints the tree diff the swapped tree will read (for TREE-DIFF); writes nothing shared
#   swapmca.sh check    every pin and every new file made in a temporary directory; writes nothing shared, no lock
#   swapmca.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh, one per line, as for swap0448b.sh.
# No emulator is started by this script. What proves the binaries is that their md5s are the tested private ones.
# The kit directory (this script's) holds: mca1/ and mca2/ (the kits, as mcachain.sh uses them), mca-pins.inc,
# shared-pins.inc, undomca.sh.
# Not done here (the repository's side, the top session's): patch 0001 and TREE-DIFF regenerated from the swapped tree,
# main's backend/ brought to the export's, HANDOFF and README rows.
set -uo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd); KIT=${MCA_KIT:-$HOME/bc5-work/mca}; H453=${E453_DIR:-$HOME/bc5-work/exp0453}
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; E=$W/d19/export/backend; LOCK=$W/BOX-LOCK
[ -r "$HERE/mca-pins.inc" ] || { echo "no mca-pins.inc beside this script (mcachain.sh's raw-final/mca-pins.inc)"; exit 2; }
[ -r "$HERE/shared-pins.inc" ] || { echo "no shared-pins.inc beside this script"; exit 2; }
. "$HERE/mca-pins.inc"; . "$HERE/shared-pins.inc"
NEED="CUTS OLD_U NEW_U OLD_T OLD_N OLD_L OLD_A NEW_N NEW_L NEW_A CAND"; [ "${1:-}" = newt ] && NEED="CUTS OLD_U NEW_U OLD_T"
for v in $NEED; do
    eval "x=\${$v:-}"; [ -n "$x" ] && [ "$x" != TO-FILL ] || { echo "the pins: $v is not set"; exit 2; }
done
BE_PINS=${BE_PINS:-}; NEW_HDRS=${NEW_HDRS:-}
B=$W/bake453; C=$CAND; BASE=${BASE:-f266548}; UNIT=src/libs/bc5LleAgc.cpp
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { mkdir -p "$B"; echo "$(date +%T) swapmca: $*" | tee -a "$B/swapmca.log"; }
die() { say "STOP: $*"; exit 1; }
has() { case " $CUTS " in *" $1 "*) return 0 ;; esac; return 1; }
tree_hash() { g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8; }
emu_runs() { pgrep -x kyty_emulator > /dev/null; }
dry_paths() { # as swap0448b.sh's: play-any.sh in its dry mode with each path, lean and normal; never without a path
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
make_new() { # the new sources, in $T/tree and $T/be, from the live files and the kits' final patchers; nothing shared is written
    T=$(mktemp -d) || die mktemp
    mkdir -p "$T/tree/src/libs" "$T/tree/src/bc5" "$T/be/src" "$T/be/include/bc5" || die mkdir
    local p f old new c
    [ "$(m8 "$K/$UNIT")" = "$OLD_U" ] || die "$K/$UNIT is not $OLD_U (the live unit)"
    cp "$K/$UNIT" "$T/tree/src/libs/" && cp "$K"/src/bc5/*.hpp "$T/tree/src/bc5/" || die "copy the unit"
    ls -1 "$T/tree/src/bc5" > "$T/hdr-before.txt"
    for p in $BE_PINS; do
        f=${p%%=*}; old=${p#*=}; old=${old%%=*}
        [ "$(m8 "$E/$f")" = "$old" ] || die "$E/$f is not $old (the live export)"
        cp "$E/$f" "$T/be/$f" || die "copy $f"
    done
    { if has 1; then python3 -I "$KIT/mca1/mkmca_unit.py" "$T/tree/src/libs" || exit 1; fi
      for p in p2 p5 p6 p8; do
          has $p || continue
          python3 -I "$KIT/mca2/$p/mk${p}_final.py" "$T/tree/src/libs" || exit 1
          [ $p != p8 ] || python3 -I "$KIT/mca2/p8/mkp8_final_hdr.py" "$KIT/mca2/p8/p8.hpp" "$T/tree/src/bc5/mca2_p8.hpp" || exit 1
      done
      c=""; has 3 && c="$c,3"; has 4 && c="$c,4"; has 7 && c="$c,7"
      if [ -n "$c" ]; then python3 -I "$KIT/mca1/mkmca_final_backend.py" "$T/be" --anchors-only "--cuts=${c#,}" || exit 1; fi
      if has a6; then python3 -I "$H453/mk453.py" "$T/be" --final || exit 1; fi
      python3 -I "$H453/mkmb451s.py" "$T/tree/$UNIT" "$T/tree/$UNIT" || exit 1
    } > "$T/patchers.out" 2>&1 || { tail -5 "$T/patchers.out"; die "a final patcher failed on the live files"; }
    [ "$(m8 "$T/tree/$UNIT")" = "$NEW_U" ] || die "the unit made here is $(m8 "$T/tree/$UNIT"), not the candidate's $NEW_U"
    for p in $BE_PINS; do
        f=${p%%=*}; new=${p##*=}
        [ "$(m8 "$T/be/$f")" = "$new" ] || die "$f made here is $(m8 "$T/be/$f"), not the candidate's $new"
    done
    ls -1 "$T/tree/src/bc5" | grep -vxFf "$T/hdr-before.txt" | sort > "$T/hdr-new.txt"
    [ "$(tr '\n' ' ' < "$T/hdr-new.txt" | sed 's/ $//')" = "$(for p in $NEW_HDRS; do echo "${p%%=*}"; done | sort | tr '\n' ' ' | sed 's/ $//')" ] || die "the new headers made here ($(tr '\n' ' ' < "$T/hdr-new.txt")) are not the candidate's ($NEW_HDRS)"
    for p in $NEW_HDRS; do
        f=${p%%=*}
        [ "$(m8 "$T/tree/src/bc5/$f")" = "${p#*=}" ] || die "src/bc5/$f made here is not ${p#*=}"
        [ ! -e "$K/src/bc5/$f" ] || die "$K/src/bc5/$f exists already: not a new file"
    done
    if grep -l '"BC5_MCA_\|"BC5_0453_' "$T/tree/$UNIT" "$T"/tree/src/bc5/mca2_*.hpp "$T/tree/src/bc5/acb_once.hpp" "$T"/be/src/*.cpp 2> /dev/null; then die "a kit word is left in the final sources"; fi
}
newt() { # the tree diff the swapped tree will read; writes nothing shared (a scratch copy of the git index is used)
    emu_runs && die "an emulator runs"
    [ "$(tree_hash)" = "$OLD_T" ] || die "the tree is not $OLD_T"
    make_new
    local p f
    cp "$K/.git/index" "$T/index" || die "copy the index"
    # the diff is taken twice, of the live tree (old) and of the changed files alone against a scratch index (new), and
    # the sections are spliced in path order; a prediction: the swap prints what the tree really reads afterwards
    g -C "$K" diff --no-color "$BASE" > "$T/old.diff" || die "git diff of the tree"
    mkdir -p "$T/n/src/libs" "$T/n/src/bc5"
    cp "$T/tree/$UNIT" "$T/n/$UNIT"
    : > "$T/sec.list"
    GIT_INDEX_FILE="$T/index" g --git-dir="$K/.git" --work-tree="$T/n" diff --no-color "$BASE" -- "$UNIT" > "$T/sec.unit" || die "git diff of the new unit"
    echo "$UNIT" >> "$T/sec.list"
    for p in $NEW_HDRS; do
        f=src/bc5/${p%%=*}; cp "$T/tree/$f" "$T/n/$f"
        GIT_INDEX_FILE="$T/index" g --git-dir="$K/.git" --work-tree="$T/n" add -N -- "$f" || die "intent-to-add $f (scratch index)"
        GIT_INDEX_FILE="$T/index" g --git-dir="$K/.git" --work-tree="$T/n" diff --no-color "$BASE" -- "$f" > "$T/sec.$(basename "$f")" || die "git diff of $f"
        echo "$f" >> "$T/sec.list"
    done
    python3 -I - "$T" "$UNIT" << 'PYEOF' || die "the splice of the new sections failed"
import hashlib, sys
t, unit = sys.argv[1], sys.argv[2]
old = open(t + '/old.diff', 'rb').read()
names = [l.strip() for l in open(t + '/sec.list') if l.strip()]
def sec(n):
    return open(t + '/sec.' + ('unit' if n == unit else n.split('/')[-1]), 'rb').read()
parts = old.split(b'diff --git ')
body = {}
for p in parts[1:]:
    head = p.split(b'\n', 1)[0].decode('utf-8', 'replace')
    name = head.split(' b/', 1)[1]
    body[name] = p
for n in names:  # the unit's section replaces the live one; the new headers' sections are added
    s = sec(n)
    assert s.startswith(b'diff --git '), 'no diff section for %s' % n
    body[n] = s[len(b'diff --git '):]
out = parts[0] + b''.join(b'diff --git ' + body[n] for n in sorted(body))
print(hashlib.md5(out).hexdigest()[:8])
PYEOF
}
CA=
check() {
    emu_runs && die "an emulator runs"
    [ -s "$LOCK" ] && die "BOX-LOCK holds a line: $(cat "$LOCK")"
    [ -f "$HERE/undo453.sh" ] || die "undo453.sh is not beside this script"
    [ "$(tree_hash)" = "$OLD_T" ] || die "the tree is not $OLD_T"
    [ "$(m8 "$NB")" = "$OLD_N" ] && [ "$(m8 "$LB")" = "$OLD_L" ] && [ "$(m8 "$SA")" = "$OLD_A" ] || die "the shared set is not $OLD_N / $OLD_L / $OLD_A"
    [ "$(m8 "$C/normal/kyty_emulator")" = "$NEW_N" ] && [ "$(m8 "$C/lean/kyty_emulator")" = "$NEW_L" ] || die "the candidate in $C is not $NEW_N / $NEW_L"
    CA=$(find "$C" -name libbc5_backend.a -type f 2> /dev/null | while read -r a; do [ "$(m8 "$a")" = "$NEW_A" ] && { echo "$a"; break; }; done)
    [ -n "$CA" ] || die "no libbc5_backend.a with md5 $NEW_A under $C"
    [ ! -e "$B/before-0453.md5" ] || die "$B/before-0453.md5 exists: a swap ran already (undo first, or move the directory aside)"
    for f in "$NB" "$LB" "$SA"; do [ ! -e "$f.before-0453" ] || die "$f.before-0453 exists"; done
    make_new
}
need_paths() { [ -n "$(printf '%s' "${DRY_PATHS:-}" | tr -d '[:space:]')" ] || die "DRY_PATHS is empty: the swap needs the paths for the shortcut check"; }
LINE=
lock() {
    LINE="exp0453 | bake of the host copy cuts + mb451 [$CUTS], token $(date +%s)$$ | $(date '+%F %T')"
    [ -e "$LOCK" ] || touch "$LOCK"
    local tl=$LOCK.mca-$$.new al=$LOCK.mca-$$.aside
    printf '%s\n' "$LINE" > "$tl" && mv -T "$LOCK" "$al" && ln "$tl" "$LOCK" || { [ -e "$LOCK" ] || mv -T "$al" "$LOCK"; rm -f "$tl"; die "the lock claim failed"; }
    if [ -s "$al" ]; then mv -fT "$al" "$LOCK"; rm -f "$tl"; die "a foreign lock line arrived"; fi
    rm -f "$al" "$tl"
}
unlock() { if [ -n "$LINE" ] && [ -f "$LOCK" ] && grep -qxF -- "$LINE" "$LOCK"; then grep -vxF -- "$LINE" "$LOCK" > "$LOCK.mca-$$.rel"; mv -fT "$LOCK.mca-$$.rel" "$LOCK"; fi; }
finish() { unlock; [ -z "$T" ] || rm -rf "$T"; }
trap finish EXIT
keep() {
    local p f
    mkdir -p "$B/orig/tree/src/libs" "$B/orig/export" || die mkdir
    cp -p "$K/$UNIT" "$B/orig/tree/$UNIT" || die "keep the unit"
    : > "$B/export-files.txt"
    for p in $BE_PINS; do f=${p%%=*}; mkdir -p "$B/orig/export/$(dirname "$f")" && cp -p "$E/$f" "$B/orig/export/$f" || die "keep $f"; echo "$f" >> "$B/export-files.txt"; done
    : > "$B/new-tree-files.txt"; for p in $NEW_HDRS; do echo "src/bc5/${p%%=*}" >> "$B/new-tree-files.txt"; done
    (cd "$B/orig" && find . -type f | sort | xargs md5sum) > "$B/orig.md5" || die orig.md5
    for f in "$NB" "$LB" "$SA"; do cp -p "$f" "$f.before-0453" || die "keep $f"; done
    md5sum "$NB.before-0453" "$LB.before-0453" "$SA.before-0453" > "$B/before-0453.md5" || die before-0453.md5
    printf 'OLD_T=%s\nOLD_U=%s\nOLD_N=%s\nOLD_L=%s\nOLD_A=%s\nBE_PINS="%s"\n' "$OLD_T" "$OLD_U" "$OLD_N" "$OLD_L" "$OLD_A" "$BE_PINS" > "$B/undo-pins.inc"
    say "kept: sources in $B/orig (orig.md5), binaries as *.before-0453 (before-0453.md5), the old pins in undo-pins.inc"
}
back() { say "undoing: $*"; BC5_WORK=$W KYTY_SRC=$K BASE=$BASE UNDO_LOCK_LINE=$LINE DRY_PATHS=${DRY_PATHS:-} bash "$HERE/undo453.sh" 2>&1 | tee -a "$B/swapmca.log"; die "$* (undone, see above)"; }
swap() {
    need_paths; check; say "check: ok (cuts [$CUTS])"; lock; keep
    local p f
    cp "$T/tree/$UNIT" "$K/$UNIT" || back "copy the unit"
    for p in $NEW_HDRS; do f=src/bc5/${p%%=*}; cp "$T/tree/$f" "$K/$f" && g -C "$K" add -N -- "$f" || back "copy the new header $f"; done
    for p in $BE_PINS; do f=${p%%=*}; cp "$T/be/$f" "$E/$f" || back "copy the export's $f"; done
    [ "$(m8 "$K/$UNIT")" = "$NEW_U" ] || back "the unit does not read back as $NEW_U"
    for p in $BE_PINS; do f=${p%%=*}; [ "$(m8 "$E/$f")" = "${p##*=}" ] || back "the export's $f does not read back"; done
    NEWT=$(tree_hash); [ -z "${NEW_T:-}" ] || [ "$NEWT" = "$NEW_T" ] || back "the tree reads $NEWT, not $NEW_T"
    cp -p "$C/normal/kyty_emulator" "$NB.new-0453" && mv -fT "$NB.new-0453" "$NB" || back "copy the normal binary"
    cp -p "$C/lean/kyty_emulator" "$LB.new-0453" && mv -fT "$LB.new-0453" "$LB" || back "copy the lean binary"
    cp -p "$CA" "$SA.new-0453" && mv -fT "$SA.new-0453" "$SA" || back "copy the archive"
    [ "$(m8 "$NB")" = "$NEW_N" ] && [ "$(m8 "$LB")" = "$NEW_L" ] && [ "$(m8 "$SA")" = "$NEW_A" ] || back "the shared set does not read back as $NEW_N / $NEW_L / $NEW_A"
    [ -x "$NB" ] && [ -x "$LB" ] || back "a binary is not executable"
    dry_paths "$B/dry-paths.out" || back "the shortcut check failed ($B/dry-paths.out)"
    grep -a '\[dry-run\]' "$B/dry-paths.out" | sort | uniq -c | tee -a "$B/swapmca.log"
    say "swap: cuts [$CUTS]; tree diff $OLD_T -> $NEWT, unit $(m8 "$K/$UNIT"), export $(for p in $BE_PINS; do f=${p%%=*}; printf '%s %s ' "$(basename "$f")" "$(m8 "$E/$f")"; done), normal $(m8 "$NB"), lean $(m8 "$LB"), archive $(m8 "$SA"); the shortcut check passed for $(grep -c '^== BC5_LEAN' "$B/dry-paths.out") calls"
    say "undo: bash $HERE/undo453.sh"
}
case "${1:-}" in
    check) check && say "check: ok for cuts [$CUTS] (the new sources made in a temporary directory read as the candidate's pins; nothing written)" ;;
    swap) swap ;;
    newt) newt ;;
    *) echo "usage: swapmca.sh newt|check|swap"; exit 2 ;;
esac
