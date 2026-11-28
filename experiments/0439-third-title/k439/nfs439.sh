#!/usr/bin/env bash
# BC5 exp 0439 (tag nfs439, 11-27): every 10 s the NAS mount's read counters (/proc/self/mountstats: the "bytes:" line's
# normal and server read bytes) and the CPU's iowait share (/proc/stat), with the running emulator's binary name.
#   nfs439.sh <out> [secs]
set -u
# 11-27 night: the ternary in printf parenthesised (unparenthesised, ">" was read as an output redirection: a syntax error per line)
O=${1:?out}; S=${2:-3600}; t0=$(date +%s)
rd() { awk '/nas-bc5/{f=1} f&&/bytes:/{print $2, $6; exit}' /proc/self/mountstats; }
cpu() { awk '/^cpu /{print $2+$3+$4+$5+$6+$7+$8, $6}' /proc/stat; }
read -r b0 s0 <<< "$(rd)"; read -r c0 w0 <<< "$(cpu)"
echo "# t_s nfs_read_MB_10s server_read_MB_10s iowait_pct emulator" > "$O"
while [ $(( $(date +%s) - t0 )) -lt "$S" ]; do
    sleep 10
    read -r b1 s1 <<< "$(rd)"; read -r c1 w1 <<< "$(cpu)"
    e=$(pgrep -a "^kyty_emulator" | awk '{n = $2; sub(".*/", "", n); print n; exit}') # 11-27: the name without xargs
    awk -v t=$(( $(date +%s) - t0 )) -v b=$((b1 - b0)) -v s=$((s1 - s0)) -v c=$((c1 - c0)) -v w=$((w1 - w0)) -v e="${e:--}" 'BEGIN{printf "%d %.1f %.1f %.1f %s\n", t, b/1e6, s/1e6, (c > 0 ? 100 * w / c : 0), e}' >> "$O"
    b0=$b1; s0=$s1; c0=$c1; w0=$w1
done
