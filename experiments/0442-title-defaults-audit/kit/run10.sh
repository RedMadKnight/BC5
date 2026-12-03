#!/usr/bin/env bash
# exp 0442 run 10 (D28, the top session's GO of 00:42): perf stat arms for the rows that run 9's perf record named, C
# first: C = the kept old lean (05fd749d), N = the new shared lean (b0f856ed, bake 1c+1d), G = N with
# BC5_DIRECT_GPU_CHECK=0, D = N with BC5_DIRECT_INDIRECT_DRAWS=0. A discarded warm-up (W0, the old lean), then C N G D
# (ab442r, 1 round). As run 8 otherwise: each emulator gets one perf stat attached 40 s after it appears, counting
# 100 s, per thread, user space only; each file's first line also names the two words from the emulator's environ.
set -u
W=$HOME/bc5-work; X=$W/exp0442; P=$X/perf10; mkdir -p "$P"
OL=$X/swap/kyty_emulator.lean.before-0442; NL=$W/kytyplus-build-lean/src/kyty_emulator
MO=$(md5sum < "$OL" | cut -c1-8); ML=$(md5sum < "$NL" | cut -c1-8)
[ "$MO" = 05fd749d ] && [ "$ML" = b0f856ed ] || { echo "run10: binaries $MO / $ML, not 05fd749d / b0f856ed"; exit 1; }
pf() {
  local seen=""
  while :; do
    for p in $(pgrep '^kyty_emulator'); do
      case " $seen " in *" $p "*) continue ;; esac
      seen="$seen $p"
      ( sleep 40; x=$(readlink /proc/$p/exe 2>/dev/null); m=$(md5sum < "/proc/$p/exe" 2>/dev/null | cut -c1-8)
        e=$(tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep -E '^BC5_DIRECT_(GPU_CHECK|INDIRECT_DRAWS)=' | tr '\n' ' ')
        echo "# pid $p exe $x md5 $m start $(date +%T) env [$e]" > "$P/perf-$p.csv"
        distrobox enter ubuntu -- perf stat -x, --per-thread -e task-clock,cycles:u,instructions:u,branch-misses:u,L1-icache-load-misses:u,iTLB-load-misses:u \
          -p "$p" -- sleep 100 >> "$P/perf-$p.csv" 2>&1 < /dev/null
        echo "# end $(date +%T)" >> "$P/perf-$p.csv" ) &
    done
    sleep 2
  done
}
pf & PF=$!
trap 'kill $PF 2>/dev/null' EXIT
AB_CB=$OL AB_OB=$NL AB_NB=$NL AB_PIN_C=$MO AB_PIN_O=$ML AB_PIN_N=$ML AB_WARMUP=1 AB_ROUNDS=1 AB_ARMS="C N G D" \
  AB_ARM_C="$OL|$MO|" AB_ARM_N="$NL|$ML|" AB_ARM_G="$NL|$ML|BC5_DIRECT_GPU_CHECK=0" AB_ARM_D="$NL|$ML|BC5_DIRECT_INDIRECT_DRAWS=0" \
  MEMF=ab-mem-r10.txt bash "$X/ab442c.sh" "q442p10$(date +%H%M)"
