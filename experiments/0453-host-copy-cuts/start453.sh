#!/bin/bash
# exp 0453: start exp 0449's chain (private copy mcachain453.sh) on today's shared tree (kit u1 of exp 0451).
# usage: ZA_IMAGE=<first title image> bash start453.sh test|final "<MCA_STEPS or empty>" [reuse 0|1]
# Runs from ~/bc5-work/exp0453; kit files from ~/bc5-work/mca (exp 0449), outputs under ~/bc5-work/exp0453.
set -u
FORM=${1:?test or final}; STEPS=${2:-}; REUSE=${3:-1}
W=$HOME/bc5-work; H=$W/exp0453; X=$W/mca
TREE=$HOME/src/KytyPlus; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
pgrep '^kyty_emulator' > /dev/null && { echo "start453: an emulator runs"; exit 1; }
[ -s "$W/BOX-LOCK" ] && { echo "start453: BOX-LOCK: $(cat "$W/BOX-LOCK")"; exit 1; }
[ -r "${ZA_IMAGE:-}" ] || { echo "start453: ZA_IMAGE not readable"; exit 2; }
# The disk rule is 80 GB (decimal) free for a build; the chain's own check is 80 GiB, so it is given MCA_NOFLOOR=1
# (its disk floor only; the 60 MiB memory floor stays) and the rule is checked here.
GB=$(( $(df -B1 --output=avail "$HOME" | tail -1) / 1000000000 ))
MIN=${E453_MIN_GB:-80} # 80 for a build; E453_MIN_GB=60 for run-only steps of the existing build (the rule while a title runs)
[ "$GB" -ge "$MIN" ] || { echo "start453: $GB GB free, under $MIN"; exit 1; }
BASE_PINS="patch $(git -C "$TREE" diff --no-color f266548 | md5sum | cut -c1-8) normal $(m8 "$W/kytyplus-build/src/kyty_emulator") lean $(m8 "$W/kytyplus-build-lean/src/kyty_emulator") archive $(m8 "$SA") swd $(m8 "$TREE/src/bc5/switch_defaults.hpp") unit $(m8 "$TREE/src/libs/bc5LleAgc.cpp") vout $(m8 "$TREE/src/graphics/presentation/videoOut.cpp") ajm $(m8 "$TREE/src/libs/ajm.cpp") a9 $(m8 "$TREE/src/libs/ajm/atrac9_decoder.h")"
case " $BASE_PINS " in *" unit 3996bf6c "*" normal aa32fc93 lean 94d0f4d0 "* | *" normal aa32fc93 lean 94d0f4d0 "*" unit 3996bf6c "*) ;; *) echo "start453: not kit u1: [$BASE_PINS]"; exit 1 ;; esac
# The one settings file: the shared one plus the top's condition (a) of 2026-12-07: the flat-aperture rewrite off in
# every arm (the module sets the console's apertures; mb451 is not baked yet)
E453=$H/run453.env
if [ "${E453_PLAIN:-0}" = 1 ]; then E453=$W/bc5-run.env # the bake checks (top, 2026-12-08): no extra word
else { cat "$W/bc5-run.env"; echo "# exp 0453: the module sets the flat apertures (top, 2026-12-07)"; echo "BC5_DIRECT_FLAT_APERTURE=0"; echo "BC5_DIRECT_FLAT_APERTURE_PIECES=0"; } > "$E453"; fi
echo "start453: BASE_PINS [$BASE_PINS]; settings $E453 $(m8 "$E453")"
exec systemd-run --user --unit="e453-$FORM" --collect -p RuntimeMaxSec=21600 --working-directory="$X" \
    --setenv=BASE_PINS="$BASE_PINS" --setenv=MCA_UNIT=3996bf6c --setenv=MCA_SWD=34d9977f \
    --setenv=MCA_FORM="$FORM" --setenv=MCA_CUTS="${E453_CUTS:-1 3 4 7 p2 p5 a6}" --setenv=MCA_REUSE="$REUSE" \
    ${STEPS:+--setenv=MCA_STEPS="$STEPS"} --setenv=MCA_ENV="$E453" --setenv=MCA_ANCHORS_ONLY=1 \
    --setenv=MCA_ZA="$W/exp0448/tf448c/za114t.sh" --setenv=MCA_ZS="$W/exp0448/tf448c/zs114t.sh" \
    --setenv=ZA_IMAGE="$ZA_IMAGE" --setenv=ZS_EXTRA=BC5_PLAY_ARGS=--fullscreen --setenv=MCA_FLOOR_KB=61440 --setenv=MCA_NOFLOOR=1 --setenv=E453_MB451="${E453_MB451:-0}" \
    bash "$H/mcachain453.sh"
