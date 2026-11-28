#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443 section 33.53, the laptop side: four ssh streams from the box, each written twice: into a LOCAL file
# (a box freeze keeps everything up to its last second) and, through kit/fsynctee443.py, into BOXOUT on the box
# (fdatasync every 0.2 s: a dead laptop or ssh keeps the box copy). The box side is kit/capstall443.sh, run as root.
#   bash capstall443-laptop.sh OUTDIR BOXOUT [BOXKIT]   BOXKIT default ~/bc5-work/exp0443/kit; BOXOUT a new box dir
# Streams: kmsg.txt (dmesg -w, carries the sysrq output), sample.txt (S and D lines), kprobe.txt (bc5/* events),
#   pre.txt (preflight, kprobes on/off). ^C: stops the streams and runs kprobes-off on the box.
# QUICK_CMD, EMU_COMM, TRIG_S, DSTATE_S are passed to the box side if set here. SSH_CMD replaces "ssh -o ... bc250"
# (a stand-in for a dry run on the laptop: SSH_CMD="bash -c", SUDO_CMD=, PY_CMD=python). If the laptop or ssh drops,
# the box side keeps writing BOXOUT; end it later with this script's ^C path or pkill -f capstall443.sh.
set -u
O=${1:?OUTDIR}
BO=${2:?BOXOUT}
K=${3:-'~/bc5-work/exp0443/kit'}
H=${BOX:-bc250}
mkdir -p "$O" || exit 1
if [ -n "${SSH_CMD:-}" ]; then
    read -r -a SSH <<< "$SSH_CMD"
else
    SSH=(ssh -o ServerAliveInterval=2 -o ServerAliveCountMax=5 -o BatchMode=yes "$H")
fi
SUDO=${SUDO_CMD-sudo -n}
ENV="QUICK_CMD=$(printf %q "${QUICK_CMD:-}") EMU_COMM=${EMU_COMM:-kyty_emulator} TRIG_S=${TRIG_S:-1} DSTATE_S=${DSTATE_S:-3}"
TEE="${PY_CMD:-python3} $K/fsynctee443.py"
stamp() { date '+%F %T'; }

"${SSH[@]}" "mkdir -p $BO && [ ! -e $BO/sample.txt ] || { echo BOXOUT $BO already used; exit 3; }" || exit 3
"${SSH[@]}" "$SUDO bash $K/capstall443.sh preflight 2>&1 | $TEE $BO/pre.txt" > "$O/pre.txt" 2>&1
echo "$(stamp) preflight rc $?: $(grep -c . "$O/pre.txt") lines in $O/pre.txt"
"${SSH[@]}" "$SUDO bash $K/capstall443.sh kprobes-on 2>&1 | $TEE $BO/pre.txt" >> "$O/pre.txt" 2>&1
echo "$(stamp) kprobes-on rc $?"

pids=()
"${SSH[@]}" "$SUDO dmesg -w 2>&1 | $TEE $BO/kmsg.txt" > "$O/kmsg.txt" 2>&1 & pids+=($!)
"${SSH[@]}" "$SUDO env $ENV bash $K/capstall443.sh sample 2>&1 | $TEE $BO/sample.txt" > "$O/sample.txt" 2>&1 & pids+=($!)
"${SSH[@]}" "$SUDO bash $K/capstall443.sh kprobe-pipe 2>&1 | $TEE $BO/kprobe.txt" > "$O/kprobe.txt" 2>&1 & pids+=($!)
echo "$(stamp) streaming into $O and box:$BO (pids ${pids[*]}); ^C to stop"

stop() {
    trap - INT TERM
    kill "${pids[@]}" 2> /dev/null
    # the box side does not see the ssh go: end its loops there (the box copies stay)
    "${SSH[@]}" "$SUDO pkill -f 'capstall443.sh (sample|kprobe-pipe)'; $SUDO pkill -x -f 'dmesg -w'" > /dev/null 2>&1
    "${SSH[@]}" "$SUDO bash $K/capstall443.sh kprobes-off 2>&1 | $TEE $BO/pre.txt" >> "$O/pre.txt" 2>&1
    echo "$(stamp) stopped; kprobes-off rc $?"
    exit 0
}
trap stop INT TERM
wait
echo "$(stamp) every stream ended (box gone or killed)"
