#!/usr/bin/env bash
# BC5 exp 0439 (tag sd439, 11-29): the kernel side of the A/B, ROOT (the top session runs it; sub-sessions never): how
# often amdgpu's userptr notifier fires and how often the driver re-reads a userptr buffer's pages, every 5 s for the
# length of the chain. It proves the mechanism, not only the correlation: if the soft-dirty clear is the cause, arm A shows
# invalidations (and their wait time) after the promotion and arm B nearly none.
#   functions (amdgpu, counted only if /proc/kallsyms has them): amdgpu_hmm_invalidate_gfx (the notifier's callback for a
#     userptr BO: it waits for the BO's fences), amdgpu_ttm_tt_get_user_pages and amdgpu_hmm_range_get_pages (the re-read
#     at the next submit). TODO(verify): the names on this kernel, the script prints what it found.
#   way 1: ftrace's function profiler (hits and time per function, trace_stat/function<cpu>); way 2 if the profiler is not
#     built in: a kprobe per function with a hist trigger (hits only). Refuses if tracefs is in use (a tracer, a filter or a
#     kprobe of someone else). Everything it set is undone on every way out.
#   sudo bash kinv439.sh <out file> <seconds>          e.g. sudo bash kinv439.sh ~maintainer-user/bc5-work/exp0439/k439/raw/sd-kinv.txt 3600 (the user-side path, written as root)
set -u
OUT=${1:?out}; SECS=${2:?seconds}
T=/sys/kernel/tracing; [ -d "$T/events" ] || T=/sys/kernel/debug/tracing
say() { echo "kinv439: $(date '+%F %T') $*" >> "$OUT"; }
stop() { say "STOP: $*"; exit 1; }
declare -F say stop > /dev/null || { echo "kinv439.sh: its own functions are not defined (LESSONS R84): refused"; exit 1; }
[ "$(id -u)" = 0 ] || { echo "kinv439: needs root"; exit 1; }
: > "$OUT"
[ -d "$T" ] || stop "no tracefs"
[ "$(cat "$T/current_tracer")" = nop ] || stop "a tracer is set: $(cat "$T/current_tracer")"
[ -z "$(grep -v '^#' "$T/set_ftrace_filter" 2> /dev/null | grep -v 'all functions enabled')" ] || stop "set_ftrace_filter is in use"
[ -s "$T/kprobe_events" ] && stop "kprobe_events in use: $(head -3 "$T/kprobe_events")"
FN=""
for f in amdgpu_hmm_invalidate_gfx amdgpu_ttm_tt_get_user_pages amdgpu_hmm_range_get_pages; do
    grep -qE " $f( |\$|	)" /proc/kallsyms && FN="$FN $f" || say "not on this kernel: $f"
done
[ -n "$FN" ] || stop "none of the functions is on this kernel"
say "functions:$FN; kernel $(uname -r)"
WAY=""
cleanup() {
    if [ "$WAY" = prof ]; then echo 0 > "$T/function_profile_enabled"; echo > "$T/set_ftrace_filter"; fi
    if [ "$WAY" = kprobe ]; then
        for f in $FN; do
            e=$T/events/bc5sd/$f
            [ -d "$e" ] || continue
            echo '!hist:keys=common_pid' > "$e/trigger" 2> /dev/null; echo 0 > "$e/enable" 2> /dev/null
        done
        for f in $FN; do echo "-:bc5sd/$f" >> "$T/kprobe_events" 2> /dev/null; done
    fi
    say "undone ($WAY)"
}
trap cleanup EXIT
trap 'exit 1' TERM INT
if [ -f "$T/function_profile_enabled" ]; then
    WAY=prof
    for f in $FN; do echo "$f" >> "$T/set_ftrace_filter" || stop "filter $f"; done
    echo 1 > "$T/function_profile_enabled" || stop "the profiler did not start"
else
    WAY=kprobe
    for f in $FN; do
        echo "p:bc5sd/$f $f" >> "$T/kprobe_events" || stop "kprobe $f"
        echo 'hist:keys=common_pid' > "$T/events/bc5sd/$f/trigger" || stop "hist trigger $f"
        echo 1 > "$T/events/bc5sd/$f/enable" || stop "enable $f"
    done
fi
say "counting by $WAY for $SECS s; one line per function every 5 s: cumulative hits (and time in us with the profiler)"
end=$(( $(date +%s) + SECS ))
while [ "$(date +%s)" -lt "$end" ]; do
    sleep 5
    line=""
    for f in $FN; do
        if [ "$WAY" = prof ]; then
            v=$(cat "$T"/trace_stat/function* 2> /dev/null | awk -v f="$f" '$1 == f {h += $2; t += $3} END {printf "%d hits %.0f us", h, t}')
        else
            v=$(awk '/^Totals:/ {getline; if ($1 == "Hits:") print $2 " hits"}' "$T/events/bc5sd/$f/hist" 2> /dev/null)
            [ -n "$v" ] || v="$(grep -m1 -o 'Hits: [0-9]*' "$T/events/bc5sd/$f/hist" | awk '{print $2}') hits"
        fi
        line="$line $f $v;"
    done
    echo "$(date +%T) uptime $(cut -d' ' -f1 /proc/uptime)$line" >> "$OUT"
done
