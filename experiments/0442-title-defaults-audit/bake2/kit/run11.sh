#!/usr/bin/env bash
# BC5 exp 0442 run 11 (bake 2 candidate, the top session's GO of 2026-11-24 10:50): the first title, RT on, no input, through
# ab442c.sh / ab442r.sh (start0413g.sh, one BOX-LOCK line per chain, kernel-line stop, MangoHud log, RssAnon/GTT sampler),
# 180 s per run. Private binaries from build2.sh only; nothing shared is changed.
#   chain 1, function (PLAN.md step 5), 1 round, no warm-up, all the candidate NORMAL (892db03e):
#     F  no words            X  every new word =0 (runs as the shared build)        T  KYTY_BC5_0442_TITLE_FPS=1
#   chain 2, the lean A/B (R74, PLAN.md step 6): a discarded warm-up (shared lean), then AB_ROUNDS (default 3) rotating
#     rounds of N (null lean 6d878372), B (candidate lean 88107e7b), Z (B with BC5_DIRECT_0442_SLOT_KEEP=0), C (shared
#     lean 1e47486a).
# usage (on the box): systemd-run --user --unit=bc5-q442b2 --collect sh -c 'bash ~/bc5-work/exp0442/bake2kit/run11.sh > ~/bc5-work/exp0442/b2/run11.log 2>&1'
set -u
W=$HOME/bc5-work; X=$W/exp0442; B2=$X/b2
CN=$B2/cand/normal/kyty_emulator; CL=$B2/cand/lean/kyty_emulator; NL=$B2/null/lean/kyty_emulator; SL=$W/kytyplus-build-lean/src/kyty_emulator
m8() { md5sum < "$1" | cut -c1-8; }
for e in "$CN:892db03e" "$CL:88107e7b" "$NL:6d878372" "$SL:1e47486a"; do
    [ "$(m8 "${e%%:*}")" = "${e##*:}" ] || { echo "run11: ${e%%:*} is $(m8 "${e%%:*}"), not ${e##*:}"; exit 1; }
done
OFF="BC5_DIRECT_0442_SLOT_KEEP=0 BC5_DIRECT_0442_GC_FAST=0 BC5_DIRECT_IB_CHAIN=0 BC5_DIRECT_IB_CHAIN_FLAT=0 BC5_DIRECT_AGC_EOP_IDENT=0"
OFF="$OFF BC5_DIRECT_FLAT_APERTURE=0 BC5_DIRECT_DMA_SYNC=0 BC5_DIRECT_DMA_SYNC_MEC=0 BC5_DIRECT_DMA_SYNC_LABEL=0 BC5_DIRECT_PREFIX_CHAINS=0"
OFF="$OFF BC5_DIRECT_CHAIN_WRITERS=0 KYTY_BC5_AT9_DMC=0 BC5_DIRECT_EAGER_GPU_WRITE=0 BC5_DIRECT_DCC_PRESENT=0"
T=$(date +%H%M)
if [ "${SKIP_F:-0}" != 1 ]; then
AB_CB=$CN AB_OB=$CN AB_NB=$CN AB_PIN_C=892db03e AB_PIN_O=892db03e AB_PIN_N=892db03e AB_WARMUP=0 AB_ROUNDS=1 AB_ARMS="F X T" \
  AB_ARM_F="$CN|892db03e|" AB_ARM_X="$CN|892db03e|$OFF" AB_ARM_T="$CN|892db03e|KYTY_BC5_0442_TITLE_FPS=1" \
  MEMF=b2/mem-f$T.txt bash "$X/ab442c.sh" "q442f$T" || { echo "run11: the function chain stopped (rc $?): no A/B"; exit 1; }
fi
AB_CB=$SL AB_OB=$CL AB_NB=$NL AB_PIN_C=1e47486a AB_PIN_O=88107e7b AB_PIN_N=6d878372 AB_WARMUP=1 AB_ROUNDS=${AB_ROUNDS:-3} AB_ARMS="N B Z C" \
  AB_ARM_N="$NL|6d878372|" AB_ARM_B="$CL|88107e7b|" AB_ARM_Z="$CL|88107e7b|BC5_DIRECT_0442_SLOT_KEEP=0" AB_ARM_C="$SL|1e47486a|" \
  MEMF=b2/mem-ab$T.txt bash "$X/ab442c.sh" "q442ab$T"
