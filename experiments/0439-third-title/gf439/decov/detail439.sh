#!/usr/bin/env bash
# BC5 exp 0439 (tag decov439, 11-29): the detail pass over the dumps x439dc left (CPU only, no game, no GPU): rebuilds the tool
# (build-decov439.sh, its self-test) and runs it with DECOV439_DETAIL=1 over ~/bc5-data/priv/shaders-{first,third-p,third-r,pkg}.
# Output k439/raw/decov439d-<label>.txt (private dumps stay where they are); prints the totals, stages, write opcodes and
# unknown instructions of each title.
#   bash detail439.sh > ~/bc5-work/exp0439/k439/raw/decov439d.out 2>&1
set -u
H=$(cd "$(dirname "$0")" && pwd); K=$HOME/bc5-work/exp0439/k439; P=$HOME/bc5-data/priv
say() { echo "detail439: $(date '+%F %T') $*"; }
declare -F say > /dev/null || { echo "detail439.sh: its own function is not defined (LESSONS R84): refused"; exit 1; }
bash "$H/build-decov439.sh" || { say "the tool did not build"; exit 1; }
for lab in first third-p third-r pkg; do
    d=$P/shaders-$lab
    [ -d "$d" ] || { say "no $d"; continue; }
    DECOV439_DETAIL=1 nice "$H/decov439" "$lab" "$d"/*.bin > "$K/raw/decov439d-$lab.txt" 2>&1
    grep -a "^decov439 $lab" "$K/raw/decov439d-$lab.txt" | cut -c1-260
done
say "end"
