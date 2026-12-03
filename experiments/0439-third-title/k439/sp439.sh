#!/usr/bin/env bash
# BC5 exp 0439 (tag sd439, 11-29): the per-thread sampler for the A/B of the per-frame cost (no root, reads /proc only).
# Waits for the next kyty_emulator to start (one newer than this script), then at each given time T (seconds after that
# process's start) takes a 5-s window: for every thread, its CPU share (utime + stime), its minor and major faults per
# second, and its kernel wait channel, sampled 20 times (every 0.25 s; the most frequent ones with their counts); plus the
# process's RSS and totals. Threads under 1 % CPU with no faults and only idle waits are left out.
#   bash sp439.sh <out file> <T> [<T> ...]      e.g. bash sp439.sh raw/sd-third-A-sp.txt 15 50 110
set -u
OUT=${1:?out}; shift
say() { echo "sp439: $(date '+%T') $*" >> "$OUT"; }
snap() { # <pid>: "tid utime stime minflt majflt comm" for every thread
    local t
    for t in /proc/"$1"/task/*; do
        awk -v tid="${t##*/}" '{ c = $0; sub(/^[0-9]+ \(/, "", c); comm = c; sub(/\) .*$/, "", comm); gsub(/ /, "_", comm); sub(/^.*\) /, "", c); n = split(c, f, " ")
            # after the comm: f[1] state, f[8] minflt, f[10] majflt, f[12] utime, f[13] stime
            printf "%s %s %s %s %s %s\n", tid, f[12], f[13], f[8], f[10], comm }' "$t/stat" 2> /dev/null
    done
}
declare -F say snap > /dev/null || { echo "sp439.sh: its own functions are not defined (LESSONS R84): refused"; exit 1; }
: > "$OUT"
HZ=$(getconf CLK_TCK); t0=$(date +%s)
pid=""
for _ in $(seq 1 1200); do
    for p in $(pgrep '^kyty_emulator'); do # 11-29: the runners exec a pinned copy, kyty_emulator.<md5> (its comm is cut to 15 characters), so not -x
        [ "$(stat -c %Y "/proc/$p")" -ge "$t0" ] && { pid=$p; break; }
    done
    [ -n "$pid" ] && break
    sleep 0.5
done
[ -n "$pid" ] || { say "no new kyty_emulator within 600 s"; exit 1; }
st=$(awk '{print $22}' "/proc/$pid/stat"); up0=$(awk '{print $1}' /proc/uptime)
age() { awk -v u="$(awk '{print $1}' /proc/uptime)" -v s="$st" -v hz="$HZ" 'BEGIN { printf "%.1f", u - s / hz }'; }
say "pid $pid; process age at the find $(age) s; windows at $* s after its start"
for T in "$@"; do
    while [ -d "/proc/$pid" ] && awk -v a="$(age)" -v t="$T" 'BEGIN { exit !(a < t) }'; do sleep 0.2; done
    [ -d "/proc/$pid" ] || { say "the process ended before $T s"; break; }
    A=$(snap "$pid"); W=$(mktemp)
    for _ in $(seq 1 20); do
        for t in /proc/"$pid"/task/*; do printf '%s %s\n' "${t##*/}" "$(cat "$t/wchan" 2> /dev/null || echo -)"; done >> "$W"
        sleep 0.25
    done
    B=$(snap "$pid")
    # 11-29 (SP_STACKS=N, default 0): N user-stack samples of every thread by eu-stack (ptrace; it stops the process for
    # each sample, so a window with stacks is a diagnosis, not a measurement). 11-29 (second form): stacks are kept PER
    # THREAD (the first form counted them over all threads, and 95 idle threads drowned the one busy thread); after the
    # thread table, the SP_TOP (default 4) busiest threads by CPU get their 6 most frequent stacks, 14 frames each
    S=""
    if [ "${SP_STACKS:-0}" -gt 0 ] && command -v eu-stack > /dev/null; then
        S=$(mktemp)
        for _ in $(seq 1 "$SP_STACKS"); do
            timeout 10 eu-stack -p "$pid" -n 14 2> /dev/null | awk '
                /^TID / { if (k != "") print tid "	" k; tid = $2; sub(/:$/, "", tid); k = ""; next }
                /^#[0-9]/ { f = $3; if (f == "" || f ~ /^0x/) f = $2; sub(/@.*/, "", f); sub(/\(.*/, "", f); k = (k == "" ? f : k " < " f) }
                END { if (k != "") print tid "	" k }' >> "$S"
            sleep 0.3
        done
    fi
    say "== window at $(age) s (asked $T s): RSS $(awk '/VmRSS/ {print $2, $3}' "/proc/$pid/status"); threads $(ls "/proc/$pid/task" | wc -l)"
    {
        echo "   tid comm cpu% minflt/s majflt/s | wait channels (of 20 samples)"
        join <(echo "$A" | sort -k1,1) <(echo "$B" | sort -k1,1) | awk -v hz="$HZ" '{
            cpu = (($7 + $8) - ($2 + $3)) / hz / 5 * 100; mi = ($9 - $4) / 5; ma = ($10 - $5) / 5
            printf "%s %s %.1f %.1f %.1f\n", $1, $6, cpu, mi, ma }' | sort -k3,3nr > "$W.d"
        tot=$(awk '{c += $3; m += $4; j += $5} END {printf "all threads: cpu %.1f %%, minflt %.1f/s, majflt %.1f/s", c, m, j}' "$W.d")
        echo "   $tot"
        while read -r tid comm cpu mi ma; do
            ch=$(awk -v t="$tid" '$1 == t {print $2}' "$W" | sort | uniq -c | sort -rn | head -3 | awk '{printf "%s %d, ", $2, $1}')
            idle=$(awk -v t="$tid" '$1 == t && $2 !~ /^(futex_wait_queue|futex_wait|futex_wait_queue_me|do_epoll_wait|ep_poll|do_sys_poll|hrtimer_nanosleep|do_nanosleep|do_select|pipe_read|0|-)$/' "$W" | wc -l) # samples in a non-idle wait
            awk -v c="$cpu" -v m="$mi" -v j="$ma" -v i="$idle" 'BEGIN { exit !(c >= 1 || m > 0 || j > 0 || i > 0) }' || continue
            echo "   $tid $comm $cpu $mi $ma | ${ch%, }"
        done < "$W.d"
    } >> "$OUT"
    if [ -n "$S" ]; then
        echo "   stacks of the ${SP_TOP:-4} busiest threads ($SP_STACKS samples each): count | innermost < ... < outer" >> "$OUT"
        head -"${SP_TOP:-4}" "$W.d" | while read -r tid comm cpu _; do
            echo "   -- $tid $comm ($cpu % CPU)"
            awk -F '	' -v t="$tid" '$1 == t {print $2}' "$S" | sort | uniq -c | sort -rn | head -6 | cut -c1-600 | sed 's/^/     /'
        done >> "$OUT"
        rm -f "$S"
    fi
    rm -f "$W" "$W.d"
done
say "end"
