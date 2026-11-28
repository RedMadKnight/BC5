#!/usr/bin/env bash
# BC5 exp 0439 (tag bb439, 11-27 night): the black box of the maintainer's test play, outside the emulator (lean stays lean).
#   bb439.sh <run dir> <emulator pid file or empty>
# Two processes, both unprivileged, both ending when the launcher's process is gone (BB_PARENT) or on SIGTERM:
#   blackbox.txt     once a second, each write fsynced (sync FILE): time; MemAvailable, SwapFree, Dirty, Writeback (kB);
#                    the emulator's RSS (kB) and thread count; amdgpu mem_info_gtt_used and mem_info_vram_used (MiB);
#                    the GPU clock (amdgpu hwmon freq1, MHz) and edge temperature; k10temp Tctl; load average (1 min);
#                    PSI some/full avg10 of cpu, memory, io.
#   kernel-follow.txt  journalctl -k -f -o short-precise, a sync after every line.
# Left out: gpu_busy_percent (the driver answers "operation not supported" on this box, 11-27); dmesg itself (root).
set -u
D=${1:?run dir}; P=${BB_PARENT:-$PPID}
B=$D/blackbox.txt; KF=$D/kernel-follow.txt
dev=$(ls -d /sys/class/drm/card*/device 2> /dev/null | head -1)
hw() { for h in /sys/class/hwmon/hwmon*; do [ "$(cat "$h/name" 2> /dev/null)" = "$1" ] && { echo "$h"; return; }; done; }
AG=$(hw amdgpu); KT=$(hw k10temp)
: > "$B"; : > "$KF"; sync "$D" 2> /dev/null
echo "# t MemAvail SwapFree Dirty Writeback emu_rss_kB emu_threads gtt_MiB vram_MiB sclk_MHz gpu_edge_C tctl_C load1 cpu_some mem_some mem_full io_some io_full" >> "$B"
# the follower's own pid: a pipeline's subshell does not take journalctl with it (11-27 test: one was left over)
journalctl -k -f -o short-precise -n 0 2> /dev/null > >(while IFS= read -r l; do printf '%s\n' "$l" >> "$KF"; sync "$KF"; done) &
KJ=$!
trap 'kill "$KJ" 2> /dev/null; exit 0' TERM INT
m() { awk -v k="$1:" '$1 == k {print $2}' /proc/meminfo; }
psi() { awk -v w="$2" '$1 == w {sub("avg10=", "", $2); print $2}' "/proc/pressure/$1" 2> /dev/null; }
while kill -0 "$P" 2> /dev/null; do
    e=$(pgrep -o "^kyty_emulator"); rss=-; thr=-
    if [ -n "$e" ]; then rss=$(awk '/^VmRSS:/ {print $2}' "/proc/$e/status" 2> /dev/null); thr=$(awk '/^Threads:/ {print $2}' "/proc/$e/status" 2> /dev/null); fi
    gtt=$(( $(cat "$dev/mem_info_gtt_used" 2> /dev/null || echo 0) >> 20 )); vram=$(( $(cat "$dev/mem_info_vram_used" 2> /dev/null || echo 0) >> 20 ))
    sclk=$(( $(cat "$AG/freq1_input" 2> /dev/null || echo 0) / 1000000 )); ge=$(( $(cat "$AG/temp1_input" 2> /dev/null || echo 0) / 1000 )); tc=$(( $(cat "$KT/temp1_input" 2> /dev/null || echo 0) / 1000 ))
    printf '%s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s %s\n' "$(date +%T)" "$(m MemAvailable)" "$(m SwapFree)" "$(m Dirty)" "$(m Writeback)" "${rss:--}" "${thr:--}" "$gtt" "$vram" "$sclk" "$ge" "$tc" \
        "$(cut -d' ' -f1 /proc/loadavg)" "$(psi cpu some)" "$(psi memory some)" "$(psi memory full)" "$(psi io some)" "$(psi io full)" >> "$B"
    sync "$B"
    sleep 1
done
kill "$KJ" 2> /dev/null
