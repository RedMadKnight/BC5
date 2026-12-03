#!/usr/bin/env bash
# BC5 kits mca1 + mca2, the start of one batch of mcachain.sh in the test form (each cut behind its word, off by
# default; the compare word BC5_MCA_CHECK on the compare runs). For the top session.
#   BASE_PINS="<the shared state now>" ZA_IMAGE=<the first title's image file> bash top-mca.sh 1|2|3
# The base is bake 0448f (b) (unit 3ac8bbf4): BASE_PINS is the shared state after its swap, as the shared function of
# box439b3.sh prints it ("patch <tree diff> normal <n> lean <l> archive <a> swd 34d9977f unit 3ac8bbf4 vout <v>
# ajm 44e01c8b a9 3a76afd1" with the swap's own values); the build script stops if it does not match the box.
# Batch 1: cuts 1 3 4 7 (builds the private build; about 2 h 15 min to 2 h 45 min).
# Batch 2: + p6 p8 (re-anchored on bake 0448f, 12-02; a new build: the unit differs from batch 1).
# Batch 3: + p2 p5 (p2 re-anchored on bake 0448f, 12-02; p5 applied as it was). Only if the unified-memory steps slip.
# Per batch and title: <t>-cmp (one normal run, every word of the batch + BC5_MCA_CHECK=1; the pass is DIFFERENCES 0
# in every summary line), then lean <t>-off1 <t>-on1 <t>-off2 <t>-on2. Memory floor 60 MiB. Either module.
# The image path is given by the caller (it names the title; this kit names none).
set -u
B=${1:-}; case "$B" in 1 | 2 | 3) ;; *) echo "usage: BASE_PINS=... ZA_IMAGE=<image> bash top-mca.sh 1|2|3"; exit 2 ;; esac
W=$HOME/bc5-work; X=$W/mca
[ -n "${BASE_PINS:-}" ] || { echo "BASE_PINS (the shared state after the swap of bake 0448f) is not given"; exit 2; }
case " $BASE_PINS " in *" unit 3ac8bbf4 "*) ;; *) echo "BASE_PINS does not name unit 3ac8bbf4 (bake 0448f (b)): [$BASE_PINS]"; exit 2 ;; esac
[ -r "${ZA_IMAGE:-}" ] || { echo "ZA_IMAGE (the first title's image file) is not readable"; exit 2; }
pgrep '^kyty_emulator' > /dev/null && { echo "an emulator runs"; exit 1; }
( cd "$X" && md5sum -c --quiet FILES.md5 ) || { echo "the kit's files do not match FILES.md5"; exit 1; }
REUSE=1 # the chain rebuilds by itself when the unit or the backend differ from the private build it finds
exec systemd-run --user --unit="mca-b$B" --collect -p RuntimeMaxSec=14400 --working-directory="$X" \
    --setenv=BASE_PINS="$BASE_PINS" \
    --setenv=MCA_BATCH="$B" --setenv=MCA_REUSE="$REUSE" --setenv=MCA_ENV="$W/bc5-run.env" \
    --setenv=MCA_ZA="$W/exp0448/tf448c/za114t.sh" --setenv=MCA_ZS="$W/exp0448/tf448c/zs114t.sh" \
    --setenv=ZA_IMAGE="$ZA_IMAGE" --setenv=ZS_EXTRA=BC5_PLAY_ARGS=--fullscreen --setenv=MCA_FLOOR_KB=61440 \
    bash "$X/mcachain.sh"
