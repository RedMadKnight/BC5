#!/usr/bin/env bash
# BC5 exp 0448, bake 0448c (the dead-code cut 1): the swap of the shared builds. Only on the maintainer's word.
# Puts the candidate that was built and smoked as priv448a (x448dc / x448dc2, 2026-11-28) in the shared places:
#   the shared KytyPlus tree    the bake's tree files, made here from the live ones by patch 0006 (tree diff OLD_T -> NEW_T)
#   the shared backend export   NOT changed by this bake: its src/direct.cpp is checked (OLD_D = NEW_D) and kept
#   the shared binaries         normal, lean and the archive COPIED from the private build (the files the smokes ran),
#                               not rebuilt: OLD_N / OLD_L / OLD_A -> NEW_N / NEW_L / NEW_A
# (the values are in pins0448c.inc)
# Everything it replaces is kept first: the sources under <bake dir>/orig/ (orig.md5), each binary beside itself as
# *.before-0448c (before-0448c.md5). undo0448c.sh puts them back.
#   swap0448c.sh newt     prints NEW_T, the tree diff the swapped tree will read (for pins0448c.inc); writes nothing shared
#   swap0448c.sh check    every pin and every new file made in a temporary directory; writes nothing shared, no lock
#   swap0448c.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh, one per line (see dry_paths below).
# What proves the binaries is that their md5s equal the tested private ones; the shortcut check only shows that the
# launcher still resolves each title to its script. No emulator is started by this script.
# The kit directory (this script's) holds: pins0448c.inc, 0006-bc5-bake0448c.patch, undo0448c.sh and,
# when the bake adds a backend header, be-new/<its path in the export>.
# The shared build directories are not rebuilt: a later ninja there compiles the changed units again.
set -uo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; K=${KYTY_SRC:-$HOME/src/KytyPlus}; E=$W/d19/export/backend; LOCK=$W/BOX-LOCK
# The pins are read from pins0448c.inc beside this script (made by mkbake0448.sh for the bake's parts; the binary pins and
# the candidate's directory are filled in from the box's build of exactly those parts).
[ -r "$HERE/pins0448c.inc" ] || { echo "no pins0448c.inc beside this script"; exit 2; }
. "$HERE/pins0448c.inc"
NEED="OLD_T NEW_T OLD_D NEW_D P4 TREE_PINS OLD_N OLD_L OLD_A NEW_N NEW_L NEW_A CAND_DIR"; [ "${1:-}" = newt ] && NEED="OLD_T OLD_D P4 TREE_PINS"
for v in $NEED; do
    eval "x=\${$v:-}"; [ -n "$x" ] && [ "$x" != TO-FILL ] || { echo "pins0448c.inc: $v is not set (the binary pins come from the box's build)"; exit 2; }
done
B=$W/bake0448c; C=${CAND:-$W/exp0448/d/$CAND_DIR}; BASE=${BASE:-f266548}
NB=$W/kytyplus-build/src/kyty_emulator; LB=$W/kytyplus-build-lean/src/kyty_emulator; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
g() { git -c core.autocrlf=false -c core.safecrlf=false "$@"; }
say() { mkdir -p "$B"; echo "$(date +%T) swap0448c: $*" | tee -a "$B/swap0448c.log"; }
die() { say "STOP: $*"; exit 1; }
tree_hash() { g -C "$K" diff --no-color "$BASE" | md5sum | cut -c1-8; }
emu_runs() { pgrep '^kyty_emulator' > /dev/null && return 0; systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 2> /dev/null | grep -q .; }
# The shortcut check. play-any.sh is NEVER called without a path: with BC5_DRY=1 and no path it prints a line and then
# really starts the emulator's menu, which waits for a choice. With a path its dry mode prints the script it would
# start and returns. DRY_PATHS: one path per line (each installed title folder, and one package path); every path is
# tried lean and normal, under a time limit, and must end with exit 0, print a "[dry-run]" line and no menu line.
dry_paths() { # $1 = the output file; returns 1 on the first failure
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
make_new() { # the new sources, in $T/tree and $T/be, from the live files and the two patches; nothing shared is written
    T=$(mktemp -d) || die mktemp
    mkdir -p "$T/tree" "$T/be/backend/src" || die mkdir
    local p f old new
    for p in $TREE_PINS; do
        f=${p%%=*}; old=${p#*=}; old=${old%%=*}
        [ "$(m8 "$K/$f")" = "$old" ] || die "$K/$f is not $old (the live file)"
        mkdir -p "$T/tree/$(dirname "$f")" && cp "$K/$f" "$T/tree/$f" || die "copy $f"
    done
    (cd "$T/tree" && g apply --whitespace=nowarn "$HERE/0006-bc5-bake0448c.patch") || die "patch 0006 does not apply to the live files"
    for p in $TREE_PINS; do
        f=${p%%=*}; new=${p##*=}
        [ "$(m8 "$T/tree/$f")" = "$new" ] || die "$f after patch 0006 is $(m8 "$T/tree/$f"), not $new"
    done
    for p in ${BE_NEW:-}; do # new files of the export (a header the unit includes), beside this script under be-new/
        f=${p%%=*}
        [ "$(m8 "$HERE/be-new/$f")" = "${p##*=}" ] || die "be-new/$f is not ${p##*=}"
        [ ! -e "$E/$f" ] || die "$E/$f exists already: not a new file"
    done
}
newt() { # prints the tree diff the swapped tree will read (NEW_T); writes nothing shared
    emu_runs && die "an emulator runs"
    [ "$(m8 "$HERE/0006-bc5-bake0448c.patch")" = $P4 ] || die "the kit's patch is not $P4"
    [ "$(tree_hash)" = $OLD_T ] || die "the tree is not $OLD_T"
    make_new
    g -C "$K" diff --no-color "$BASE" > "$T/old.diff" || die "git diff of the tree"
    local p f n=0
    for p in $TREE_PINS; do
        f=${p%%=*}; n=$((n + 1))
        g --git-dir="$K/.git" --work-tree="$T/tree" diff --no-color "$BASE" -- "$f" > "$T/sec.$n" || die "git diff of the new $f"
        [ -s "$T/sec.$n" ] || die "the new $f does not differ from the base"
        echo "$f" >> "$T/sec.list"
    done
    python3 -I - "$T" << 'PYEOF' || die "the splice of the new sections failed"
import hashlib, sys
t = sys.argv[1]
old = open(t + '/old.diff', 'rb').read()
names = [l.strip() for l in open(t + '/sec.list')]
secs = {n: open('%s/sec.%d' % (t, i + 1), 'rb').read() for i, n in enumerate(names)}
parts = old.split(b'diff --git ')
out, used = [parts[0]], set()
for p in parts[1:]:
    head = p.split(b'\n', 1)[0].decode('utf-8', 'replace')
    hit = [n for n in names if head == 'a/%s b/%s' % (n, n)]
    if hit:
        used.add(hit[0])
        out.append(secs[hit[0]][len(b'diff --git '):])
    else:
        out.append(p)
assert used == set(names), 'a changed file has no section in the tree diff: %s' % sorted(set(names) - used)
print(hashlib.md5(b'diff --git '.join(out)).hexdigest()[:8])
PYEOF
}
CA=
check() {
    emu_runs && die "an emulator runs"
    [ -s "$LOCK" ] && die "BOX-LOCK holds a line: $(cat "$LOCK")"
    [ "$(m8 "$HERE/0006-bc5-bake0448c.patch")" = $P4 ] || die "the kit's patch is not $P4"
    [ -x "$HERE/undo0448c.sh" ] || [ -f "$HERE/undo0448c.sh" ] || die "undo0448c.sh is not beside this script"
    [ "$(tree_hash)" = $OLD_T ] || die "the tree is not $OLD_T"
    [ "$(m8 "$E/src/direct.cpp")" = $OLD_D ] || die "the export's direct.cpp is not $OLD_D"
    [ "$(m8 "$NB")" = $OLD_N ] && [ "$(m8 "$LB")" = $OLD_L ] && [ "$(m8 "$SA")" = $OLD_A ] || die "the shared set is not $OLD_N / $OLD_L / $OLD_A"
    [ "$(m8 "$C/normal/kyty_emulator")" = $NEW_N ] && [ "$(m8 "$C/lean/kyty_emulator")" = $NEW_L ] || die "the candidate in $C is not $NEW_N / $NEW_L"
    CA=$(find "$C" -name libbc5_backend.a -type f 2> /dev/null | while read -r a; do [ "$(m8 "$a")" = $NEW_A ] && { echo "$a"; break; }; done)
    [ -n "$CA" ] || die "no libbc5_backend.a with md5 $NEW_A under $C"
    [ ! -e "$B/before-0448c.md5" ] || die "$B/before-0448c.md5 exists: a swap ran already (undo first, or move the directory aside)"
    for f in "$NB" "$LB" "$SA"; do [ ! -e "$f.before-0448c" ] || die "$f.before-0448c exists"; done
    make_new
}
need_paths() { [ -n "$(printf '%s' "${DRY_PATHS:-}" | tr -d '[:space:]')" ] || die "DRY_PATHS is empty: the swap needs the paths for the shortcut check"; }
LINE=
lock() {
    LINE="exp 0448 | bake 0448c swap, token $(date +%s)$$ | $(date '+%F %T')"
    [ -e "$LOCK" ] || touch "$LOCK"
    local tl=$LOCK.b448-$$.new al=$LOCK.b448-$$.aside
    printf '%s\n' "$LINE" > "$tl" && mv -T "$LOCK" "$al" && ln "$tl" "$LOCK" || { [ -e "$LOCK" ] || mv -T "$al" "$LOCK"; rm -f "$tl"; die "the lock claim failed"; }
    if [ -s "$al" ]; then mv -fT "$al" "$LOCK"; rm -f "$tl"; die "a foreign lock line arrived"; fi
    rm -f "$al" "$tl"
}
unlock() { if [ -n "$LINE" ] && [ -f "$LOCK" ] && grep -qxF -- "$LINE" "$LOCK"; then grep -vxF -- "$LINE" "$LOCK" > "$LOCK.b448-$$.rel"; mv -fT "$LOCK.b448-$$.rel" "$LOCK"; fi; }
finish() { unlock; [ -z "$T" ] || rm -rf "$T"; }
trap finish EXIT
keep() {
    local p f
    mkdir -p "$B/orig/tree" "$B/orig/export/src" || die mkdir
    for p in $TREE_PINS; do f=${p%%=*}; mkdir -p "$B/orig/tree/$(dirname "$f")" && cp -p "$K/$f" "$B/orig/tree/$f" || die "keep $f"; done
    cp -p "$E/src/direct.cpp" "$B/orig/export/src/direct.cpp" || die "keep direct.cpp"
    : > "$B/new-export-files.txt"; for p in ${BE_NEW:-}; do echo "${p%%=*}" >> "$B/new-export-files.txt"; done
    (cd "$B/orig" && find . -type f | sort | xargs md5sum) > "$B/orig.md5" || die orig.md5
    for f in "$NB" "$LB" "$SA"; do cp -p "$f" "$f.before-0448c" || die "keep $f"; done
    md5sum "$NB.before-0448c" "$LB.before-0448c" "$SA.before-0448c" > "$B/before-0448c.md5" || die before-0448c.md5
    say "kept: sources in $B/orig (orig.md5), binaries as *.before-0448c (before-0448c.md5)"
}
back() { say "undoing: $*"; BC5_WORK=$W KYTY_SRC=$K BASE=$BASE UNDO_LOCK_LINE=$LINE DRY_PATHS=${DRY_PATHS:-} bash "$HERE/undo0448c.sh" 2>&1 | tee -a "$B/swap0448c.log"; die "$* (undone, see above)"; }
swap() {
    need_paths; check; say "check: ok"; lock; keep
    local p f
    for p in $TREE_PINS; do f=${p%%=*}; cp "$T/tree/$f" "$K/$f" || back "copy $f"; done
    for p in ${BE_NEW:-}; do f=${p%%=*}; mkdir -p "$(dirname "$E/$f")" && cp "$HERE/be-new/$f" "$E/$f" || back "copy the new export file $f"; done
    [ "$(tree_hash)" = $NEW_T ] || back "the tree reads $(tree_hash), not $NEW_T"
    [ "$(m8 "$E/src/direct.cpp")" = $NEW_D ] || back "the export's direct.cpp is not $NEW_D"
    cp -p "$C/normal/kyty_emulator" "$NB.new-0448c" && mv -fT "$NB.new-0448c" "$NB" || back "copy the normal binary"
    cp -p "$C/lean/kyty_emulator" "$LB.new-0448c" && mv -fT "$LB.new-0448c" "$LB" || back "copy the lean binary"
    cp -p "$CA" "$SA.new-0448c" && mv -fT "$SA.new-0448c" "$SA" || back "copy the archive"
    [ "$(m8 "$NB")" = $NEW_N ] && [ "$(m8 "$LB")" = $NEW_L ] && [ "$(m8 "$SA")" = $NEW_A ] || back "the shared set does not read back as $NEW_N / $NEW_L / $NEW_A"
    [ -x "$NB" ] && [ -x "$LB" ] || back "a binary is not executable"
    dry_paths "$B/dry-paths.out" || back "the shortcut check failed ($B/dry-paths.out)"
    grep -a '\[dry-run\]' "$B/dry-paths.out" | sort | uniq -c | tee -a "$B/swap0448c.log"
    say "swap: tree diff $(tree_hash), export direct.cpp $(m8 "$E/src/direct.cpp"), normal $(m8 "$NB"), lean $(m8 "$LB"), archive $(m8 "$SA"); the shortcut check passed for $(grep -c '^== BC5_LEAN' "$B/dry-paths.out") calls"
    say "undo: bash $HERE/undo0448c.sh"
}
case "${1:-}" in
    check) check && say "check: ok (the new sources made in a temporary directory read as their pins; nothing written)" ;;
    swap) swap ;;
    newt) newt ;;
    *) echo "usage: swap0448c.sh newt|check|swap"; exit 2 ;;
esac
