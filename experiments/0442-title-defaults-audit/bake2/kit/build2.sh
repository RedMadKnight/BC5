#!/usr/bin/env bash
# BC5 exp 0442 bake 2: the PRIVATE build of one arm, by the method of the earlier bakes' private builds (build0438.py: the
# shared builds' own compile commands for the changed units, the shared link with the private objects swapped in).
#   ARM=cand  the candidate: 0003 over the shared tree's files, the branch's backend files (be/)
#   ARM=null  the null arm of R74: the same units from the shared sources unchanged, built and linked the same way
# CPU only, nice 19 + ionice idle, NO lock line, no emulator, nothing shared written. It refuses to start while
# BOX-LOCK holds a line or an emulator runs, and stops between steps when one appears.
#   1. the kit by its MANIFEST; the shared state by its pins (pins2.inc): tree diff, both binaries, the archive, the
#      tree's and the backend export's files the bake touches
#   2. the unit lists (EMU_UNITS, BE_UNITS) checked against `ninja -t deps` of the shared builds (units2.py): every unit
#      that includes a header the bake edits must be in the list
#   3. the sources of the arm into $E/src (only the files the units need; cand: 0003 applied there with git apply)
#   4. the backend: for null and cand alike, the shared export's units compiled here must give the shared archive's
#      members byte for byte (the method check); then the arm's units into a private copy of the archive
#   5. normal and lean, linked with the arm's archive
#   6. strings: the arm's words against the shared binary's: null = no word gained or lost; cand = gained only words of
#      GAINED_OK, none lost; no learned text
#   7. the shared state pinned again
# usage (on the box, in ~/bc5-work/exp0442/bake2kit, on the top session's GO): ARM=null bash build2.sh; ARM=cand bash build2.sh
# Output: ~/bc5-work/exp0442/b2/<arm>/{normal,lean}/kyty_emulator, .../backend/libbc5_backend.a, .../raw/
set -u
export LC_ALL=C LANGUAGE=C
ARM=${ARM:?ARM=cand or ARM=null}
case "$ARM" in cand|null) ;; *) echo "build2: ARM must be cand or null"; exit 2 ;; esac
W=$HOME/bc5-work; HERE=$(cd "$(dirname "$0")" && pwd); E=$W/exp0442/b2/$ARM; R=$E/raw; S=$E/src
TREE=$HOME/src/KytyPlus; BTREE=$W/d19/export/backend; BBUILD=$W/backend-ubuntu; SA=$BBUILD/libbc5_backend.a
NB=$W/kytyplus-build; LB=$W/kytyplus-build-lean
. "$HERE/pins2.inc" || { echo "build2: no pins2.inc"; exit 2; }
NICE="nice -n 19 ionice -c 3"
stop() { echo "build2 $ARM STOP: $*"; exit 1; }
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
words() { grep -x '\(KYTY_\)\?BC5_[A-Z0-9_]*' "$1" | sort -u; }
free_box() {
    [ -s "$W/BOX-LOCK" ] && stop "BOX-LOCK holds a line: $(cat "$W/BOX-LOCK")"
    pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
    return 0
}
shared() {
    echo "patch $(git -C "$TREE" diff --no-color f266548 | md5sum | cut -c1-8) normal $(m8 "$NB/src/kyty_emulator") lean $(m8 "$LB/src/kyty_emulator") archive $(m8 "$SA")"
}
# 1
free_box
(cd "$HERE" && md5sum -c --quiet MANIFEST.md5) || stop "the kit does not match its MANIFEST.md5"
[ "$(m8 "$HERE/build0438.py")" = "$K_PY" ] && [ "$(m8 "$HERE/0003-bc5-bake2-candidate.patch")" = "$P_0003" ] || stop "build0438.py or 0003 is not pinned"
before=$(shared); echo "shared before: $before"
[ "$before" = "patch $P_PATCH normal $P_NORMAL lean $P_LEAN archive $P_ARCH" ] || stop "the shared state is not bakeS ($P_PATCH, $P_NORMAL, $P_LEAN, $P_ARCH)"
for e in $TREE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$TREE/$p")" = "$o" ] || stop "the tree's $p is $(m8 "$TREE/$p"), not $o"; done
for e in $EMU_UNCHANGED; do IFS=: read -r p o <<< "$e"; [ "$(m8 "$TREE/$p")" = "$o" ] || stop "the tree's $p is $(m8 "$TREE/$p"), not $o"; done
for e in $TREE_ADD; do [ -e "$TREE/${e%%:*}" ] && stop "the tree already has ${e%%:*}"; done
for e in $BE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$BTREE/$p")" = "$o" ] || stop "the backend export's $p is $(m8 "$BTREE/$p"), not main's $o"; done
for e in $BE_UNCHANGED; do IFS=: read -r p o <<< "$e"; [ "$(m8 "$BTREE/$p")" = "$o" ] || stop "the backend export's $p is $(m8 "$BTREE/$p"), not $o"; done
mkdir -p "$R" || stop "mkdir $R"
# 2
for b in "$NB" "$LB" "$BBUILD"; do
    t=$(basename "$b")
    distrobox enter ubuntu -- sh -c "cd '$b' && ninja -t compdb" > "$R/compdb-$t.json" 2> "$R/compdb-$t.err" < /dev/null || stop "compdb $t"
    distrobox enter ubuntu -- sh -c "cd '$b' && ninja -t deps" > "$R/deps-$t.txt" 2> "$R/deps-$t.err" < /dev/null || stop "ninja -t deps $t"
done
hdr_emu=""; for h in $EMU_HEADERS; do hdr_emu="$hdr_emu $TREE/$h"; done
hdr_be=""; for h in $BE_HEADERS; do hdr_be="$hdr_be $BTREE/$h"; done
for b in "$NB" "$LB"; do
    t=$(basename "$b")
    # shellcheck disable=SC2086
    python3 -I "$HERE/units2.py" "$b" "$R/compdb-$t.json" "$R/deps-$t.txt" "$TREE" $hdr_emu $hdr_be > "$R/units-$t.txt" || stop "units2.py $t"
    for u in $(cat "$R/units-$t.txt"); do case " $EMU_UNITS " in *" $u "*) ;; *) stop "$t: $u includes a header the bake edits and is not in EMU_UNITS" ;; esac; done
done
# shellcheck disable=SC2086
python3 -I "$HERE/units2.py" "$BBUILD" "$R/compdb-backend-ubuntu.json" "$R/deps-backend-ubuntu.txt" "$BTREE" $hdr_be > "$R/units-backend.txt" || stop "units2.py backend"
# Only the archive's own units count: the backend build also has test and self-test executables (not linked into the host).
ar t "$SA" > "$R/archive-members.txt" || stop "ar t $SA"
for u in $(cat "$R/units-backend.txt"); do grep -qxF "$(basename "$u").o" "$R/archive-members.txt" || { echo "backend: $u is not an archive member: not counted"; continue; }; case " $BE_UNITS " in *" $u "*) ;; *) stop "backend: $u includes $BE_HEADERS and is not in BE_UNITS" ;; esac; done
echo "units: normal $(wc -l < "$R/units-kytyplus-build.txt"), lean $(wc -l < "$R/units-kytyplus-build-lean.txt") of the $(echo $EMU_UNITS | wc -w) listed; backend $(wc -l < "$R/units-backend.txt") of $(echo $BE_UNITS | wc -w)"
# 3
rm -rf "$S"; mkdir -p "$S/kyty" "$S/backend" "$S/ref" "$E/backend" "$E/backend-ref" || stop "mkdir $S"
for e in $TREE_FILES $EMU_UNCHANGED; do p=${e%%:*}; mkdir -p "$S/kyty/$(dirname "$p")" && cp "$TREE/$p" "$S/kyty/$p" || stop "copy $p"; done
for e in $BE_FILES $BE_UNCHANGED; do p=${e%%:*}; for d in backend ref; do mkdir -p "$S/$d/$(dirname "$p")" && cp "$BTREE/$p" "$S/$d/$p" || stop "copy the backend's $p"; done; done
if [ "$ARM" = cand ]; then
    (cd "$S/kyty" && git -c core.autocrlf=false apply "$HERE/0003-bc5-bake2-candidate.patch") || stop "0003 does not apply to the tree's files"
    for e in $TREE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$S/kyty/$p")" = "$n" ] || stop "$p after 0003 is $(m8 "$S/kyty/$p"), not $n"; done
    for e in $TREE_ADD; do IFS=: read -r p n <<< "$e"; [ "$(m8 "$S/kyty/$p")" = "$n" ] || stop "$p after 0003 is not $n"; done
    cp "$HERE/be/include/bc5/ib_chain.hpp" "$S/kyty/src/bc5/" || stop "ib_chain.hpp for the unit"  # bc5LleAgc.cpp's include
    for e in $BE_FILES; do p=${e%%:*}; cp "$HERE/be/$p" "$S/backend/$p" || stop "be/$p"; done
    for e in $BE_ADD; do p=${e%%:*}; mkdir -p "$S/backend/$(dirname "$p")" && cp "$HERE/be/$p" "$S/backend/$p" || stop "be/$p"; done
fi
(cd "$S" && find . -type f | sort | xargs md5sum) > "$R/src-md5.txt"; cat "$R/src-md5.txt"
# 4
free_box
# shellcheck disable=SC2086
distrobox enter ubuntu -- $NICE env LC_ALL=C LANGUAGE=C python3 -I "$HERE/build0438.py" archive "$R/compdb-backend-ubuntu.json" "$S/ref" "$E/backend-ref" "$BBUILD" \
    "$SA" "$E/backend-ref/libbc5_backend.a" $BE_UNITS > "$R/build-backend-ref.out" 2>&1 < /dev/null || { tail -30 "$R/build-backend-ref.out"; stop "the reference compile failed"; }
for u in $BE_UNITS; do
    o=$(basename "$u").o
    distrobox enter ubuntu -- sh -c "cd '$E/backend-ref' && ar p '$SA' $o > shared-$o && ar p libbc5_backend.a $o > ref-$o" < /dev/null || stop "ar p $o"
    cmp -s "$E/backend-ref/shared-$o" "$E/backend-ref/ref-$o" || stop "the reference $o is not the shared archive's member: the method does not reproduce the shared archive"
    echo "reference: $o compiled here == the shared archive's member ($(m8 "$E/backend-ref/ref-$o"))"
done
rm -rf "$E/backend/obj" "$E/backend/member" "$E/backend/libbc5_backend.a"
# shellcheck disable=SC2086
distrobox enter ubuntu -- $NICE env LC_ALL=C LANGUAGE=C python3 -I "$HERE/build0438.py" archive "$R/compdb-backend-ubuntu.json" "$S/backend" "$E/backend" "$BBUILD" \
    "$SA" "$E/backend/libbc5_backend.a" $BE_UNITS > "$R/build-backend.out" 2>&1 < /dev/null || { tail -40 "$R/build-backend.out"; stop "the arm's archive failed"; }
echo "$ARM archive $(m8 "$E/backend/libbc5_backend.a"): errors $(grep -c 'error:' "$R/build-backend.out"), warnings $(grep -c 'warning:' "$R/build-backend.out")"
m8 "$E/backend/libbc5_backend.a" > "$E/backend/archive.md5"
# 5
for v in normal lean; do
    free_box
    b=$NB; [ $v = lean ] && b=$LB
    bin=$E/$v/kyty_emulator
    mkdir -p "$E/$v"; rm -rf "$E/$v/obj" "$E/$v/lib"
    [ -f "$bin" ] && mv "$bin" "$bin.$(m8 "$bin")"
    distrobox enter ubuntu -- sh -c "cd '$b' && ninja -t compdb -x" > "$E/$v/compdb.json" 2> "$R/compdb-$v-x.err" < /dev/null || stop "compdb -x $v"
    # shellcheck disable=SC2086
    distrobox enter ubuntu -- $NICE env LC_ALL=C LANGUAGE=C python3 -I "$HERE/build0438.py" emu "$E/$v/compdb.json" "$S/kyty" "$E/$v" "$b" "$bin" \
        "ARCHIVE=$E/backend/libbc5_backend.a" $EMU_UNITS > "$R/build-$v.out" 2>&1 < /dev/null
    rc=$?; echo "$v: build rc $rc; errors $(grep -c 'error:' "$R/build-$v.out"); warnings $(grep -c 'warning:' "$R/build-$v.out")"
    grep -n "error:\|undefined\|COMPILE FAILED\|AssertionError\|LINK NOT STARTED" "$R/build-$v.out" | head -20
    [ "$rc" = 0 ] && [ -x "$bin" ] || stop "build $v failed: $R/build-$v.out"
    m8 "$bin" > "$E/$v/binary.md5"
    nice -n 19 strings "$bin" > "$E/$v/strings.txt"
    nice -n 19 strings "$b/src/kyty_emulator" > "$E/$v/strings-shared.txt"
done
# 6
for v in normal lean; do
    gained=$(comm -13 <(words "$E/$v/strings-shared.txt") <(words "$E/$v/strings.txt") | tr '\n' ' ' | sed 's/ $//')
    lost=$(comm -23 <(words "$E/$v/strings-shared.txt") <(words "$E/$v/strings.txt") | tr '\n' ' ' | sed 's/ $//')
    echo "$v $(cut -c1-8 "$E/$v/binary.md5"): words $(words "$E/$v/strings-shared.txt" | wc -l) -> $(words "$E/$v/strings.txt" | wc -l), +[$gained] -[$lost]"
    [ -z "$lost" ] || stop "$v lost words: $lost"
    if [ "$ARM" = null ]; then
        [ -z "$gained" ] || stop "the null $v gained words: $gained"
    else
        for w in $gained; do case " $GAINED_OK " in *" $w "*) ;; *) stop "$v gained $w, which is not in GAINED_OK" ;; esac; done
    fi
    grep -q 'direct-aliases-pkg.txt\|direct-learned\|learn:' "$E/$v/strings.txt" && stop "$v holds a learned file name or a learn: value"
done
if [ "$ARM" = cand ]; then
    grep -q 'fps: {' "$E/normal/strings.txt" || stop "normal lacks the fps format kept behind KYTY_BC5_0442_TITLE_FPS"
    grep -q 'fps: {' "$E/lean/strings.txt" && stop "lean still holds the title's fps format"
    grep -q 'KYTY_BC5_0442_TITLE_FPS' "$E/lean/strings.txt" && stop "lean reads KYTY_BC5_0442_TITLE_FPS"
fi
echo "$ARM normal $(cut -c1-8 "$E/normal/binary.md5"), lean $(cut -c1-8 "$E/lean/binary.md5"), archive $(cut -c1-8 "$E/backend/archive.md5")"
# 7
[ "$(shared)" = "$before" ] || stop "the shared state changed: $(shared)"
echo "shared after: $(shared): unchanged"
