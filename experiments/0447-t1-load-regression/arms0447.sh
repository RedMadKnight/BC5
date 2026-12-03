#!/usr/bin/env bash
# BC5 exp 0447 (box side, run under lock0447.sh): replay arms of one trace window against the image file, each after
# the image's page cache is dropped (dd iflag=nocache; no sudo). No mount, no emulator.
# usage: [ARMS="random 8|normal 8|..."] arms0447.sh <trace> <from ms> <to ms> <out file> [<image file>]
set -u
export LC_ALL=C
E=$HOME/bc5-work/exp0447
TR=$1; LO=$2; HI=$3; OUT=$4
IMG=${5:-$HOME/bc5-data/games/TITLE1 - T1_4xx.ffpfsc}
IFS="|" read -r -a ARMS <<< "${ARMS:-random 8|normal 8|random 8 ahead=128|random 8 ahead=512|random 8 ahead=2048|random 32|random 1|random 8}"
{
echo "$(date '+%F %T') window $LO-$HI ms of $TR against $IMG; /var/home $(df -BG --output=avail,pcent /var/home | tail -1); io pressure full $(awk '/^full/ {print $2}' /proc/pressure/io)"
python3 "$E/replay0447.py" stat "$TR" "$LO" "$HI"
for arm in "${ARMS[@]}"; do
  set -- $arm
  pgrep '^kyty_emulator' > /dev/null && { echo "an emulator started: arms stopped"; break; }
  dd if="$IMG" iflag=nocache count=0 2> /dev/null
  python3 "$E/replay0447.py" play "$TR" "$IMG" "$1" "$2" "$LO" "$HI" ${3:-}
done
} 2>&1 | tee "$OUT"
