#!/usr/bin/env bash
# BC5 exp 0439 (tag pq439, 11-26): read-only summary of a pin-boot arm. Usage: bash pqread.sh pq3|pq4
set -u
A=$1; U=$(echo "$A" | tr a-z A-Z)
K=$HOME/bc5-work/exp0439/k439; D=$HOME/bc5-data/captures/dt439
echo "== $U $(date +%T); boot $(uptime -s); compute_pin $(cat /sys/module/amdgpu/parameters/compute_pin 2>/dev/null || echo -)"
grep -a "mw439: end\|STOP" "$K/raw/slot439-$U.txt" | cut -c1-200
case $A in pq1) ARM=QT88 ;; pq2) ARM=QT88 ;; pq3) ARM=QT89 ;; pq4) ARM=QT89b ;; *) ARM=$A ;; esac
R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-cs$ARM 2>/dev/null | head -1)
C=$(grep -a "^capture " "$R/meta.txt" 2>/dev/null | awk '{print $2}' | head -1)
echo "run $R; capture $C"
[ -n "$R" ] && tail -1 "$R/play-last.log" | cut -c1-120
J=$C/gc/direct.log
echo "-- GPU kernel lines this boot: $(journalctl -k -b --no-pager | grep -ciE 'amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)')"
echo "-- watchdog events"
grep -a "xq439 watchdog: a job\|CONTINUE\|watchdog: drain\|pq439: \|umr: waves" "$J" | cut -c1-200 | head -60
echo "-- heads at each record"
grep -a "^xw439 head:" "$J" | cut -c1-200 | head -40
echo "-- dumped files"; ls "$D/$A-dcb" 2>/dev/null | head -40
echo "-- helper output"
for f in "$C"/gc/umr-waves-*.txt; do [ -f "$f" ] && { echo "$f $(wc -l < "$f") lines"; head -40 "$f" | cut -c1-160; }; done
echo "-- lp439"; O=$D/$A-lp.txt; [ -f "$O" ] && { echo "lines $(grep -vc '^#' "$O")"; grep -v '^#' "$O" | awk '{print $2}' | sort | uniq -c; }
