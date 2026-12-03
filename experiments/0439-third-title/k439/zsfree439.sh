#!/usr/bin/env bash
# BC5 exp 0439 (tag zs114, 11-29, the maintainer's rule through the top): the ONE explicit step that frees the second
# title's cache copy when the day's NAS work is over. Never called by a chain: the copy stays across runs, chains and
# nights while second-title work is queued (zs114.sh removes it on its own only when unused for two days, or when the
# shared cache changed since the copy was made). Prints df before and after. The shared ~/bc5-data/cache/bc5-mount is
# not touched.
#   bash ~/bc5-work/exp0439/k439/zsfree439.sh
set -u
Z=$HOME/bc5-work/exp0439/zs114; L=$HOME/bc5-work/BOX-LOCK
say() { echo "zsfree439: $(date '+%F %T') $*"; }
declare -F say > /dev/null || { echo "zsfree439.sh: its own function is not defined (LESSONS R84): refused"; exit 1; }
grep -q "zs114" "$L" 2> /dev/null && { say "a zs114 run holds the box lock ($(cut -c1-120 "$L")): refused"; exit 1; }
for p in $(pgrep -x bc5-mount); do # its arguments, its environment or an open file in the copy
    { tr '\0' '\n' < "/proc/$p/cmdline"; tr '\0' '\n' < "/proc/$p/environ"; ls -l "/proc/$p/fd"; } 2> /dev/null | grep -q -- "$Z/cache" &&
        { say "bc5-mount $p uses the copy: refused"; exit 1; }
done
pgrep -af "zs114\.sh" > /dev/null && { say "a zs114.sh series is running: refused"; exit 1; }
say "before: $(df -h --output=avail,used,size "$HOME" | tail -1)"
if [ -d "$Z/cache" ]; then
    s=$(du -sm "$Z/cache" | cut -f1)
    rm -rf -- "$Z/cache" "$Z/cache.used" "$Z/cache.base"
    say "the copy $Z/cache removed: $s MiB"
else
    say "no copy at $Z/cache"
fi
say "after: $(df -h --output=avail,used,size "$HOME" | tail -1)"
