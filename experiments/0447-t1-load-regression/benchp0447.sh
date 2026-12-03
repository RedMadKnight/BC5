#!/usr/bin/env bash
# BC5 exp 0447 (box side): bench0447.sh arms for the mount's BC5_MOUNT_AHEAD_PIECES switch, off and on, alternating:
# one reader cold and warm, two and eight readers cold. Each arm takes and clears its own lock line; a tag already
# used is skipped by bench0447.sh itself (it refuses), so the series can be started again.
# usage: [ARMS="<name> cold|warm <readers> <word>|..."] benchp0447.sh <tag prefix>
set -u
E=$HOME/bc5-work/exp0447; B=$E/bin/bc5-mount; P=$1
for i in $(seq 60); do pgrep '^kyty_emulator' > /dev/null || [ -s "$HOME/bc5-work/BOX-LOCK" ] || break; sleep 10; done
echo "$(date +%T) boot $(cut -c1-8 /proc/sys/kernel/random/boot_id) mount $(md5sum < "$B" | cut -c1-8)"
IFS="|" read -r -a ARMS <<< "${ARMS:-c1off cold 1 0|c1on cold 1 1|w1off warm 1 0|w1on warm 1 1|c2off cold 2 0|c2on cold 2 1|c8off cold 8 0|c8on cold 8 1|c1offb cold 1 0|c1onb cold 1 1}"
for a in "${ARMS[@]}"; do
  set -- $a
  BC5_MOUNT_AHEAD_PIECES=$4 bash "$E/bench0447.sh" "$P$1" "$B" "$2" "$3" 2>&1 | grep -a "RESULT\|STOP\|NOTE" | sed "s/; io pressure.*//" | cut -c1-200
done
grep -a "read worker" "$E"/"$P"*-mount.log | cut -c1-190 | sort -u -t: -k2
echo "$(date +%T) lock [$(cat "$HOME/bc5-work/BOX-LOCK")]"
