#!/usr/bin/env bash
# exp 0442 run 9 (D28, the top session's GO of 00:42): perf record on the first title's render thread (DrawThread) with the
# new shared lean (N, b0f856ed, bake 1c+1d): a discarded warm-up (W0, the same lean), then one N run (ab442r, 1 round).
# 40 s after the N emulator appears, perf record attaches to the thread named DrawThread only, for 60 s: user space,
# instructions:u at 200 Hz with a DWARF call graph (8 KiB of stack per sample; the build has no frame pointers).
# r9b (00:50): --user-callchains (without it perf asks for kernel callchains, refused at paranoid 2; run 9 recorded
# nothing) and no warm-up. perf from the ubuntu distrobox (7.0.14); perf_event_paranoid 2, nothing changed. A diagnosis run: its flips/s carry
# perf's overhead and are not a measurement. Plus ab442c's memory sampler.
set -u
W=$HOME/bc5-work; X=$W/exp0442; P=$X/perf9; mkdir -p "$P"
NL=$W/kytyplus-build-lean/src/kyty_emulator
ML=$(md5sum < "$NL" | cut -c1-8)
[ "$ML" = b0f856ed ] || { echo "run9: lean is $ML, not b0f856ed"; exit 1; }
pr() {
  local seen="" n=0
  while :; do
    for p in $(pgrep '^kyty_emulator'); do
      case " $seen " in *" $p "*) continue ;; esac
      seen="$seen $p"; n=$((n + 1))
      [ "$n" = 1 ] || continue   # r9b: no warm-up, the first emulator is recorded
      ( sleep 40
        t=$(grep -lx DrawThread /proc/"$p"/task/*/comm 2> /dev/null | head -1 | cut -d/ -f5)
        m=$(md5sum < "/proc/$p/exe" 2> /dev/null | cut -c1-8)
        echo "pid $p md5 $m DrawThread tid ${t:-none} start $(date +%T)" > "$P/rec.txt"
        [ -n "$t" ] || exit 0
        distrobox enter ubuntu -- perf record -e instructions:u -F 200 --call-graph dwarf,8192 --user-callchains -t "$t" -o "$P/perf-$p.data" \
          -- sleep 60 >> "$P/rec.txt" 2>&1 < /dev/null
        echo "end $(date +%T)" >> "$P/rec.txt" ) &
    done
    sleep 2
  done
}
pr & PR=$!
trap 'kill $PR 2>/dev/null' EXIT
AB_CB=$NL AB_OB=$NL AB_NB=$NL AB_PIN_C=$ML AB_PIN_O=$ML AB_PIN_N=$ML AB_WARMUP=0 AB_ROUNDS=1 AB_ARMS="N" AB_ARM_N="$NL|$ML|" \
  MEMF=ab-mem-r9.txt bash "$X/ab442c.sh" "q442p9$(date +%H%M)"
