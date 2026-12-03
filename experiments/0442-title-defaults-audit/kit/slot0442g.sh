#!/usr/bin/env bash
# BC5 exp 0442 D28 GC_FAST slot (the top session, 2026-11-23): one script for the box slot, run from ~/bc5-work/exp0442/gkit
# (made on the laptop by kit/mkgkit0442.sh) as one user unit, only on the top session's GO:
#   systemd-run --user --unit=q442g$(date +%H%M) --working-directory=$HOME/bc5-work/exp0442/gkit bash slot0442g.sh
# with the kernel log streamed from the laptop until the unit ends; output in ~/bc5-work/exp0442/privg/slot.out.
#   0. refuses while BOX-LOCK holds a line, a b439* unit is active or an emulator runs; pins the shared state (bake 1c+1d:
#      tree diff 8a9ed0cf (0001 d45618c6 + 0002 b54b7928), normal fd8e44e1, lean 1e47486a, archive ba25f31c (main b1b27018); the export's direct.cpp 9956715f,
#      indirect_check.cpp f07ba4bf, indirect_check.hpp 389f6add = branch 1dd5ad9b) and the kit's files
#   1. det test (distrobox GCC, -O2 -Werror): OLD = the export's apply (the shared builds'), SLOW and FAST = the kit's;
#      20000 synthetic cases, then the recorded IB dumps found under ~/bc5-data/captures (read only, nothing copied out)
#   2. the backend units whose ninja deps hold bc5/indirect_check.hpp (direct.hpp includes it through policy.hpp)
#   3. R74, one build method for both arms: NULL archive = those units compiled by build0438.py from an unchanged copy of
#      the export (each member must equal the shared archive's byte for byte); FAST archive = the same units from the copy
#      with the kit's three files (this is also the first compile of the new direct.cpp)
#   4. relinks by build0438.py emu (no host unit recompiled; the host units only see the header's new struct and the
#      defaulted parameters, nothing they call changed): null lean, fast lean, fast normal; words: null lean = shared
#      lean; fast lean and normal = shared + exactly BC5_DIRECT_0442_GC_FAST, nothing lost
#   5. the shared state pinned again (nothing shared written)
#   6. perf check (the first title, lean, ab442c.sh as runs 5-10: it takes the lock, checks the boot, stops at a kernel line):
#      a discarded warm-up (the first run after the build), then 3 rotating rounds of O (null lean), F (fast lean),
#      Z (fast lean with BC5_DIRECT_0442_GC_FAST=0); each emulator gets perf stat attached 40 s after it appears, 100 s,
#      per thread, user space (as run 10); perf0442g.py prints DrawThread's instructions per arm
# Expected: steps 0-5 about 25 min (nice 19, idle I/O), step 6 about 35 min (10 runs of 3 min 15 s): about 60 min.
set -u
export LC_ALL=C LANGUAGE=C
W=$HOME/bc5-work; X=$W/exp0442; E=$X/privg; R=$E/raw; HERE=$(cd "$(dirname "$0")" && pwd)
TREE=$HOME/src/KytyPlus; BTREE=$W/d19/export/backend; BBUILD=$W/backend-ubuntu; SA=$BBUILD/libbc5_backend.a
SN=$W/kytyplus-build/src/kyty_emulator; SL=$W/kytyplus-build-lean/src/kyty_emulator
P_PATCH=8a9ed0cf; P_NORMAL=fd8e44e1; P_LEAN=1e47486a; P_ARCH=ba25f31c
P_BE="src/direct.cpp=9956715f src/indirect_check.cpp=f07ba4bf include/bc5/indirect_check.hpp=389f6add"
K_PINS="be/src/direct.cpp=2d88e5c9 be/src/indirect_check.cpp=2042ab0e be/include/bc5/indirect_check.hpp=3dd1f6a5 det/gcfast0442.cpp=cdaa114a det/indirect_check_fast_gen.hpp=4158995c build0438.py=3fe0aaca perf0442g.py=b73c46ad"
WORD=BC5_DIRECT_0442_GC_FAST
NICE="nice -n 19 ionice -c 3"
mkdir -p "$R" || exit 1
exec > >(tee -a "$E/slot.out") 2>&1
say() { echo "$(date +%T) $*"; }
stop() { say "slot0442g STOP: $*"; exit 1; }
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
words() { grep -x '\(KYTY_\)\?BC5_[A-Z0-9_]*' "$1" | sort -u; }
dbx() { distrobox enter ubuntu -- "$@" < /dev/null; }
free_box() {
    [ -s "$W/BOX-LOCK" ] && stop "BOX-LOCK holds a line: $(cat "$W/BOX-LOCK")"
    systemctl --user list-units --state=active --no-legend 'b439*' 2> /dev/null | grep -q . && stop "an exp 0439 unit (b439*) is active"
    pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
    return 0
}
shared() {
    local be="" p
    for p in $P_BE; do be="$be ${p%%=*}=$(m8 "$BTREE/${p%%=*}")"; done
    echo "patch $(git -C "$TREE" diff --no-color f266548 | md5sum | cut -c1-8) normal $(m8 "$SN") lean $(m8 "$SL") archive $(m8 "$SA") be$be"
}
want="patch $P_PATCH normal $P_NORMAL lean $P_LEAN archive $P_ARCH be $P_BE"

# 0. pins
free_box
say "boot $(uptime -s), kernel $(uname -r)"
before=$(shared); say "shared before: $before"
[ "$before" = "$want" ] || stop "the shared state is not the pinned one: want [$want]"
for p in $K_PINS; do [ "$(m8 "$HERE/${p%%=*}")" = "${p#*=}" ] || stop "kit ${p%%=*} is $(m8 "$HERE/${p%%=*}"), not ${p#*=}"; done
[ -x "$X/ab442c.sh" ] || stop "no $X/ab442c.sh"
say "kit pinned: $K_PINS"

# 1. det test
D=$E/det; rm -rf "$D"; mkdir -p "$D/old/bc5" "$D/inc/old" "$D/new/bc5" "$D/tests" || stop "mkdir $D"
cp "$BTREE/include/bc5/indirect_check.hpp" "$D/old/bc5/" && cp "$BTREE/src/indirect_check.cpp" "$D/old/" \
    && cp "$BTREE/include/bc5/indirect_check.hpp" "$D/inc/old/indirect_check_old.hpp" \
    && cp "$HERE/be/include/bc5/indirect_check.hpp" "$D/new/bc5/" && cp "$HERE/be/src/indirect_check.cpp" "$D/new/" \
    && cp "$HERE/det/indirect_check_fast_gen.hpp" "$D/tests/" && cp "$HERE/det/gcfast0442.cpp" "$D/" || stop "copy the det test"
F="-std=c++20 -O2 -Wall -Wextra -Werror"
dbx $NICE sh -c "cd '$D' && g++ $F -Dindirect_check=indirect_check_old -Iold -c old/indirect_check.cpp -o old.o \
    && g++ $F -Inew -c new/indirect_check.cpp -o new.o && g++ $F -Inew -Itests -Iinc -c gcfast0442.cpp -o main.o \
    && g++ main.o new.o old.o -o gcfast0442" > "$R/det-build.out" 2>&1 || { cat "$R/det-build.out"; stop "the det test does not build"; }
say "det test built ($(dbx g++ --version | head -1))"
dbx $NICE "$D/gcfast0442" synth 20000 0x0442 > "$R/det-synth.out" 2>&1; rc=$?
cat "$R/det-synth.out"; [ "$rc" = 0 ] || stop "det test synth rc $rc"
find "$HOME/bc5-data/captures" -name 'ib-timeout-*-dcb-*.bin' -size -64M 2> /dev/null | sort | head -60 > "$R/det-files.txt"
if [ -s "$R/det-files.txt" ]; then
    # shellcheck disable=SC2046
    dbx $NICE "$D/gcfast0442" files 8 $(cat "$R/det-files.txt") > "$R/det-files.out" 2>&1; rc=$?
    say "recorded IB dumps: $(wc -l < "$R/det-files.txt") files"; cat "$R/det-files.out"
    [ "$rc" = 0 ] || stop "det test files rc $rc"
else
    say "no recorded IB dump under ~/bc5-data/captures: the laptop's 280 recorded cases stand alone"
fi

# 2. the units
free_box
dbx sh -c "cd '$BBUILD' && ninja -t deps" > "$R/backend-deps.txt" 2> "$R/backend-deps.err" || stop "ninja -t deps failed"
dbx ar t "$SA" | sort > "$R/archive-members.txt"
UNITS=$(awk '/^[^ ].*\.o: #deps/ { obj = $1; sub(/:$/, "", obj); next } /bc5\/indirect_check\.hpp$/ { print obj }' "$R/backend-deps.txt" \
    | grep '\.dir/src/.*\.cpp\.o$' | sed 's|.*\.dir/||; s|\.o$||' | sort -u | while read -r u; do
        grep -qx "$(basename "$u").o" "$R/archive-members.txt" && echo "$u"; done | tr '\n' ' ')
say "units that include bc5/indirect_check.hpp: $UNITS"
case " $UNITS " in *" src/direct.cpp "*) ;; *) stop "src/direct.cpp is not among them (deps read wrong?)" ;; esac
case " $UNITS " in *" src/indirect_check.cpp "*) ;; *) stop "src/indirect_check.cpp is not among them" ;; esac

# 3. the two archives
rm -rf "$E/src" "$E/null" "$E/fast"; mkdir -p "$E/src/null" "$E/src/fast" "$E/null/backend" "$E/fast/backend" || stop "mkdir"
cp -r "$BTREE/src" "$BTREE/include" "$E/src/null/" && cp -r "$BTREE/src" "$BTREE/include" "$E/src/fast/" \
    && cp "$HERE/be/src/direct.cpp" "$HERE/be/src/indirect_check.cpp" "$E/src/fast/src/" \
    && cp "$HERE/be/include/bc5/indirect_check.hpp" "$E/src/fast/include/bc5/" || stop "copy the sources"
for u in $UNITS include/bc5/indirect_check.hpp; do echo "$u null $(m8 "$E/src/null/$u") fast $(m8 "$E/src/fast/$u")"; done | tee "$R/src-md5.txt"
dbx sh -c "cd '$BBUILD' && ninja -t compdb" > "$E/compdb-backend.json" 2> "$R/compdb-backend.err" || stop "backend compdb failed"
for a in null fast; do
    free_box
    # shellcheck disable=SC2086
    dbx $NICE env LC_ALL=C LANGUAGE=C python3 -I "$HERE/build0438.py" archive "$E/compdb-backend.json" "$E/src/$a" "$E/$a/backend" "$BBUILD" \
        "$SA" "$E/$a/backend/libbc5_backend.a" $UNITS > "$R/build-backend-$a.out" 2>&1 || { tail -40 "$R/build-backend-$a.out"; stop "the $a archive failed"; }
    say "$a archive $(m8 "$E/$a/backend/libbc5_backend.a"): errors $(grep -c 'error:' "$R/build-backend-$a.out"), warnings $(grep -c 'warning:' "$R/build-backend-$a.out")"
done
for u in $UNITS; do
    o=$(basename "$u").o
    dbx sh -c "cd '$E' && ar p '$SA' $o > shared-$o && ar p null/backend/libbc5_backend.a $o > null-$o && ar p fast/backend/libbc5_backend.a $o > fast-$o" || stop "ar p $o"
    cmp -s "$E/shared-$o" "$E/null-$o" || stop "the null $o is not the shared archive's member (the private compile is not the shared one)"
    say "$o: null == shared ($(m8 "$E/null-$o")); fast $(m8 "$E/fast-$o")$(cmp -s "$E/null-$o" "$E/fast-$o" && echo ' (same as null)')"
done

# 4. the relinks
link() { # <arm> <variant> <archive>
    local a=$1 v=$2 b bin
    b=$W/kytyplus-build$([ "$v" = lean ] && echo -lean); bin=$E/$a/$v/kyty_emulator
    free_box
    mkdir -p "$E/$a/$v"
    dbx sh -c "cd '$b' && ninja -t compdb -x" > "$E/$a/$v/compdb.json" 2> "$R/compdb-$a-$v.err" || stop "compdb $a $v failed"
    dbx $NICE env LC_ALL=C LANGUAGE=C python3 -I "$HERE/build0438.py" emu "$E/$a/$v/compdb.json" "$E/src/$a" "$E/$a/$v" "$b" "$bin" \
        "ARCHIVE=$3" > "$R/link-$a-$v.out" 2>&1
    local rc=$?
    say "$a $v: link rc $rc, binary $(m8 "$bin")"
    [ "$rc" = 0 ] && [ -x "$bin" ] || { tail -20 "$R/link-$a-$v.out"; stop "link $a $v failed"; }
    m8 "$bin" > "$E/$a/$v/binary.md5"
    nice -n 19 strings "$bin" > "$E/$a/$v/strings.txt"
    nice -n 19 strings "$b/src/kyty_emulator" > "$E/$a/$v/strings-shared.txt"
    G=$(comm -13 <(words "$E/$a/$v/strings-shared.txt") <(words "$E/$a/$v/strings.txt") | tr '\n' ' ')
    L=$(comm -23 <(words "$E/$a/$v/strings-shared.txt") <(words "$E/$a/$v/strings.txt") | tr '\n' ' ')
    say "$a $v words: $(words "$E/$a/$v/strings-shared.txt" | wc -l) -> $(words "$E/$a/$v/strings.txt" | wc -l), +[$G] -[$L]"
}
link null lean "$E/null/backend/libbc5_backend.a"
[ -z "${G// /}" ] && [ -z "${L// /}" ] || stop "the null lean's words differ from the shared lean's"
cmp -s "$E/null/lean/kyty_emulator" "$SL" && say "null lean: byte-identical to the shared lean" || say "null lean: differs from the shared lean (same sources, private method)"
for v in lean normal; do
    link fast $v "$E/fast/backend/libbc5_backend.a"
    [ "${G// /}" = "$WORD" ] && [ -z "${L// /}" ] || stop "fast $v: the words gained must be exactly $WORD, none lost"
done

# 5.
[ "$(shared)" = "$before" ] || stop "the shared state changed: $(shared)"
say "shared after: unchanged. Built: null lean $(cat "$E/null/lean/binary.md5"), fast lean $(cat "$E/fast/lean/binary.md5"), fast normal $(cat "$E/fast/normal/binary.md5"), fast archive $(m8 "$E/fast/backend/libbc5_backend.a")"

# 6. perf check, only if it can end by 17:55 (the box is the maintainer's at 18:00): no start after 17:20; rounds
#    (3 runs of 3 min 15 s each) after the warm-up run, as many as fit, at most 3
free_box
now=$(( $(date +%s) )); t1720=$(date -d 17:20 +%s); t1755=$(date -d 17:55 +%s)
[ "$now" -le "$t1720" ] || stop "build and det test done; perf not started (after 17:20): the perf arms need another slot"
ROUNDS=$(( (t1755 - now - 110 - 195) / 585 )); [ "$ROUNDS" -gt 3 ] && ROUNDS=3
[ "$ROUNDS" -ge 1 ] || stop "build and det test done; no full perf round fits before 17:55"
say "perf: warm-up + $ROUNDS rounds"
PO=$E/null/lean/kyty_emulator; PF=$E/fast/lean/kyty_emulator; MO=$(m8 "$PO"); MF=$(m8 "$PF"); P=$E/perf; mkdir -p "$P"
pf() {
  local seen=""
  while :; do
    for p in $(pgrep '^kyty_emulator'); do
      case " $seen " in *" $p "*) continue ;; esac
      seen="$seen $p"
      ( sleep 40; x=$(readlink /proc/$p/exe 2>/dev/null); m=$(md5sum < "/proc/$p/exe" 2>/dev/null | cut -c1-8)
        e=$(tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep -E "^$WORD=" | tr '\n' ' ')
        echo "# pid $p exe $x md5 $m start $(date +%T) env [$e]" > "$P/perf-$p.csv"
        distrobox enter ubuntu -- perf stat -x, --per-thread -e task-clock,cycles:u,instructions:u,branch-misses:u,L1-icache-load-misses:u,iTLB-load-misses:u \
          -p "$p" -- sleep 100 >> "$P/perf-$p.csv" 2>&1 < /dev/null
        echo "# end $(date +%T)" >> "$P/perf-$p.csv" ) &
    done
    sleep 2
  done
}
pf & PFJ=$!
trap 'kill $PFJ 2>/dev/null' EXIT
AB_CB=$PO AB_OB=$PF AB_NB=$PF AB_PIN_C=$MO AB_PIN_O=$MF AB_PIN_N=$MF AB_WARMUP=1 AB_ROUNDS=$ROUNDS AB_ARMS="O F Z" \
  AB_ARM_O="$PO|$MO|" AB_ARM_F="$PF|$MF|" AB_ARM_Z="$PF|$MF|$WORD=0" \
  MEMF=ab-mem-g.txt bash "$X/ab442c.sh" "q442g$(date +%H%M)"
rc=$?
kill $PFJ 2> /dev/null; sleep 110 # a perf stat still counting finishes its 100 s
say "ab442c rc $rc"
python3 -I "$HERE/perf0442g.py" "$P" "$MO" "$MF" | tee "$R/perf-summary.txt"
exit "$rc"
