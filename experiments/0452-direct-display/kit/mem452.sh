#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0452: memory sampler for the A/C runs (after the 2026-12-07 15:48 box-down of A1 on the first title).
# Every 2 s one line, synced, so a box-down leaves the curve:
#   time, MemAvailable, SwapFree, Shmem, Unevictable, Mlocked (pinned pages show as these), the GPU's GTT in use
#   (mem_info_gtt_used), PSI memory (some avg10, full avg10), emulator count, its udmabufs (dma-buf fds whose
#   exporter is udmabuf: way 1 makes one per display buffer), KWin's RSS, KWin's GTT and VRAM (drm fdinfo, summed per
#   drm client), KWin's udmabuf imports. KWin is not dumpable (its capabilities), so without root its fdinfo cannot be
#   read and those two print na; the device's GTT in use still holds KWin's share.
#   bash mem452.sh OUT_FILE
set -u
OUT=$1
DEV=$(ls -d /sys/class/drm/card*/device 2> /dev/null | while read -r d; do [ -r "$d/mem_info_gtt_used" ] && { echo "$d"; break; }; done)
kb() { awk -v k="$1:" '$1 == k {printf "%d", $2 / 1024}' /proc/meminfo; }
ud() { # udmabuf fds of a pid
    local n=0 f
    for f in /proc/"$1"/fdinfo/*; do grep -qs '^exp_name:[[:space:]]*udmabuf' "$f" && n=$((n + 1)); done
    echo $n
}
drm() { # GTT and VRAM MiB of a pid's drm clients (one count per drm-client-id)
    awk '/^drm-client-id:/ {c = $2} /^drm-memory-gtt:/ {g[c] = $2} /^drm-memory-vram:/ {v[c] = $2}
         END {for (k in g) G += g[k]; for (k in v) V += v[k]; printf "%d/%d", G / 1024, V / 1024}' \
        $(grep -ls '^drm-client-id:' /proc/"$1"/fdinfo/* 2> /dev/null) /dev/null
}
echo "# time avail swapfree shmem unevict mlock gtt_used psi(some/full avg10) emu emu_ud kwin_rss kwin_gtt/vram kwin_ud (MiB)" >> "$OUT"
while :; do
    E=$(pgrep '^kyty_emulator' | head -1); K=$(pgrep -x kwin_wayland | head -1)
    KD=na KU=na; [ -n "$K" ] && [ -r "/proc/$K/fdinfo" ] && ls "/proc/$K/fdinfo" > /dev/null 2>&1 && { KD=$(drm "$K"); KU=$(ud "$K"); }
    G=$(( $(cat "$DEV/mem_info_gtt_used" 2> /dev/null || echo 0) / 1048576 ))
    P=$(awk '{split($2, a, "="); printf "%s/", a[2]}' /proc/pressure/memory)
    printf '%s %s %s %s %s %s %s %s %s %s %s %s %s\n' "$(date +%T)" "$(kb MemAvailable)" "$(kb SwapFree)" "$(kb Shmem)" \
        "$(kb Unevictable)" "$(kb Mlocked)" "$G" "${P%/}" "$(pgrep -c '^kyty_emulator')" "${E:+$(ud "$E")}" \
        "${K:+$(awk '/^VmRSS/ {printf "%d", $2 / 1024}' /proc/"$K"/status)}" "$KD" "$KU" >> "$OUT"
    sync "$OUT"
    sleep 2
done
