#!/usr/bin/env bash
# BC5 exp 0448, bake 0448a, the main-side step on the box: the shared backend export made anew from main at the bake
# commit, and main's unit tests run on it.
# Why: the deployed export (~/bc5-work/d19/export/backend) is the source the shared archive is built from. On
# 2026-11-28 its build file and test list were older than main's (one removed test still listed, four newer tests and
# the re-created modules' tests missing), so "backend unit tests: PASSED" of a chain that copies the export meant the
# export's older cases. A bake's unit tests must be main's.
#   export0448a.sh check  <bc5 checkout> <commit>   compares; writes nothing
#   export0448a.sh export <bc5 checkout> <commit>   check, keep the old export beside it, copy main's backend in,
#                                                   build main's unit tests from the new export and run them
#   export0448a.sh undo                             the kept export back
# <bc5 checkout>: a checkout of the BC5 repository on the box whose HEAD is <commit>, the bake commit on main (the
# one that carries patch 0004 in the series and the backend unit's change), with no local change under backend/.
# Rules:
#   - backend/CMakeLists.txt of the checkout must be the pinned one (CMAKE_PIN, default a58f5804: main's on
#     2026-11-28; bake 0448a does not change it). A different file means main moved: read it, then pass the new pin.
#   - what the archive is compiled from must already be byte-identical between the export and the checkout: every
#     file under src/, every header under include/ that a src/ file includes (directly or through other headers),
#     and the policy table the build embeds (export-closure.py, beside this script, computes the list on both
#     sides). If one differs, the shared archive was not built from main: this script stops and lists them (that is
#     a finding, not something to copy over).
#   - what the export step brings: everything else: the build file, tests/, experiments/, headers and tables that
#     only tests or the emulator's tree use, and whatever else backend/ holds on main. Files the export holds and
#     main no longer has go (the old export is kept whole).
#   - the archive is not rebuilt: its sources do not change. As a check the archive is built from the new export in a
#     private directory and compared member by member with the shared archive (reported).
# Refuses while an emulator runs or the box lock holds a line. Run after swap0448a.sh and after main has the commit.
set -uo pipefail
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
W=${BC5_WORK:-$HOME/bc5-work}; E=$W/d19/export/backend; K=$E.before-0448a; B=$W/bake0448a; TC=${BC5_TOOLCHAIN:-$HOME/bc5-toolchain}
SA=$W/backend-ubuntu/libbc5_backend.a; LOCK=$W/BOX-LOCK; CMAKE_PIN=${CMAKE_PIN:-a58f5804}
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
mkdir -p "$B" || exit 1
say() { mkdir -p "$B"; echo "$(date +%T) export0448a: $*" | tee -a "$B/export0448a.log"; }
die() { say "STOP: $*"; exit 1; }
idle() { pgrep -x kyty_emulator > /dev/null && die "an emulator runs"; [ -s "$LOCK" ] && die "BOX-LOCK holds a line: $(cat "$LOCK")"; return 0; }
SRC=
check() { # <checkout> <commit>
    local co=$1 want=$2 head f n=0
    [ -d "$co/backend" ] || die "no backend/ in $co"
    head=$(git -C "$co" rev-parse HEAD 2> /dev/null) || die "$co is not a git checkout"
    case $head in "$want"*) ;; *) die "the checkout is at ${head:0:12}, not $want" ;; esac
    [ ${#want} -ge 8 ] || die "give at least 8 characters of the commit"
    [ -z "$(git -C "$co" status --porcelain -- backend)" ] || die "the checkout has local changes under backend/"
    SRC=$co/backend
    [ "$(m8 "$SRC/CMakeLists.txt")" = "$CMAKE_PIN" ] || die "the checkout has backend/CMakeLists.txt $(m8 "$SRC/CMakeLists.txt"), not the pinned $CMAKE_PIN"
    [ -d "$E/src" ] || die "no export at $E"
    # The identity rule: what the archive is compiled from must be the same in the export and on main. That is every
    # file under src/, every header of include/ that a src/ file includes (directly or through other headers), and
    # the policy table the build embeds (export-closure.py). A header or table nothing in src/ reaches is not part of
    # the archive: it is listed below as brought or removed by the step, not required to be equal.
    python3 -I "$HERE/export-closure.py" "$SRC" | tr -d '\r' > "$B/closure-main.txt" && python3 -I "$HERE/export-closure.py" "$E" | tr -d '\r' > "$B/closure-export.txt" || die "export-closure.py"
    [ -s "$B/closure-main.txt" ] && [ -s "$B/closure-export.txt" ] || die "an empty source closure"
    : > "$B/export-differs.txt"
    while IFS= read -r f; do
        if [ ! -f "$E/$f" ]; then echo "in the archive on main, missing in the export: $f" >> "$B/export-differs.txt"; n=$((n + 1))
        elif [ ! -f "$SRC/$f" ]; then echo "in the archive of the export, gone on main: $f" >> "$B/export-differs.txt"; n=$((n + 1))
        elif ! cmp -s "$SRC/$f" "$E/$f"; then echo "differs: $f (main $(m8 "$SRC/$f"), export $(m8 "$E/$f"))" >> "$B/export-differs.txt"; n=$((n + 1)); fi
    done < <(sort -u "$B/closure-main.txt" "$B/closure-export.txt")
    [ "$n" = 0 ] || { head -20 "$B/export-differs.txt"; die "$n files the archive is compiled from differ between the export and main ($B/export-differs.txt): the shared archive is not main's"; }
    # what the step brings: every other file of main's backend that is new or changed, and what the export holds that main no longer has
    { (cd "$SRC" && git ls-files . | sort) | while IFS= read -r f; do
          if [ ! -f "$E/$f" ]; then echo "new: $f"; elif ! cmp -s "$SRC/$f" "$E/$f"; then echo "changed: $f"; fi
      done
      (cd "$E" && find . -type f | sed 's#^\./##' | sort) | while IFS= read -r f; do [ -f "$SRC/$f" ] || [ "$f" = EXPORTED-FROM ] || echo "gone on main: $f"; done
    } > "$B/export-brings.txt"
    say "check: the archive's sources are equal ($(sort -u "$B/closure-main.txt" "$B/closure-export.txt" | wc -l) files: src/, the headers src/ includes, the embedded policy table); the step brings $(wc -l < "$B/export-brings.txt") files ($(grep -c '^new' "$B/export-brings.txt") new, $(grep -c '^changed' "$B/export-brings.txt") changed, $(grep -c '^gone' "$B/export-brings.txt") gone on main): $B/export-brings.txt"
}
tests() { # main's unit tests from the new export, and the archive compared with the shared one
    [ -r "$TC/env.sh" ] || die "no $TC/env.sh"
    local T=$B/export-tests A=$B/export-archive rc same=0 diffn=0 names="" o b t1 t2
    rm -rf "$T" "$A"
    ( set +u; . "$TC/env.sh"
      cmake -S "$E" -B "$T" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T.configure.out" 2>&1 || exit 2
      nice -n 10 cmake --build "$T" --target bc5_backend_tests > "$T.build.out" 2>&1 || exit 3
      "$T/bc5_backend_tests" > "$T.out" 2>&1 || exit 5
      "$T/bc5_backend_tests" --list-tests 2> /dev/null | tail -1 > "$T.count" || true
      cmake -S "$E" -B "$A" -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DBC5_WITH_AMDGPU=ON -DBC5_BUILD_TESTS=OFF > "$A.configure.out" 2>&1 || exit 6
      nice -n 10 cmake --build "$A" > "$A.build.out" 2>&1 || exit 7 )
    rc=$?
    case $rc in
        0) say "main's unit tests on the new export: PASSED: $(tail -1 "$T.out" | cut -c1-100); $(cat "$T.count" 2> /dev/null)" ;;
        2 | 3) die "main's unit tests did not build on the new export (exit $rc: $(grep -a 'error' "$T.build.out" "$T.configure.out" 2> /dev/null | head -1 | cut -c1-160)); undo with: export0448a.sh undo" ;;
        5) die "main's unit tests FAILED on the new export: $(tail -3 "$T.out" | tr '\n' ' ' | cut -c1-200); undo with: export0448a.sh undo" ;;
        *) say "the comparison archive did not build (exit $rc); the tests passed"; return 0 ;;
    esac
    t1=$(mktemp -d) && t2=$(mktemp -d) || return 0
    ( cd "$t1" && ar x "$SA" ) && ( cd "$t2" && ar x "$A/libbc5_backend.a" ) || { rm -rf "$t1" "$t2"; return 0; }
    for o in "$t2"/*.o; do b=$(basename "$o"); if [ -f "$t1/$b" ] && cmp -s "$o" "$t1/$b"; then same=$((same + 1)); else diffn=$((diffn + 1)); names="$names $b"; fi; done
    rm -rf "$t1" "$t2"
    say "an archive built from the new export against the shared archive $(m8 "$SA"): $same members equal, $diffn differ or new:${names:- none}"
}
case "${1:-}" in
    check) check "${2:?the checkout}" "${3:?the bake commit}" && cut -c1-120 "$B/export-brings.txt" ;;
    export)
        idle; check "${2:?the checkout}" "${3:?the bake commit}"
        [ ! -e "$K" ] || die "$K exists: an export step ran already (undo first, or move it aside)"
        cp -a "$E" "$K" || die "keep the export"
        (cd "$K" && find . -type f | sort | xargs md5sum) > "$B/export-before.md5" || die "the kept export's list"
        rm -rf "$E.new-0448a"; mkdir "$E.new-0448a" && (cd "$SRC" && git ls-files -z . | xargs -0 cp --parents -t "$E.new-0448a") || die "copy main's backend"
        [ "$(m8 "$E.new-0448a/CMakeLists.txt")" = "$CMAKE_PIN" ] || die "the copy's CMakeLists.txt is not $CMAKE_PIN"
        rm -rf "$E" && mv -T "$E.new-0448a" "$E" || die "put the new export in place (the old one is $K)"
        echo "$3 $CMAKE_PIN $(date '+%F %T')" > "$E/EXPORTED-FROM"
        say "export: $E is main's backend at $3 ($(cd "$E" && find . -type f | wc -l) files, CMakeLists $CMAKE_PIN); the old one is $K"
        if [ "${EXPORT_TESTS:-1}" = 1 ]; then tests; else say "the unit tests were NOT run (EXPORT_TESTS=0: for a stand-in run off the box only)"; fi ;;
    undo)
        idle
        [ -d "$K" ] && [ -s "$B/export-before.md5" ] || die "no kept export"
        (cd "$K" && md5sum -c --quiet "$B/export-before.md5") || die "the kept export does not match its list"
        rm -rf "$E.undone-0448a" && mv -T "$E" "$E.undone-0448a" && mv -T "$K" "$E" || die "put the kept export back"
        say "undo: the export is the kept one again (the replaced one is $E.undone-0448a)" ;;
    *) echo "usage: export0448a.sh check <bc5 checkout> <commit> | export <bc5 checkout> <commit> | undo"; exit 2 ;;
esac
