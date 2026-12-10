#!/bin/bash
# exp 0454: run454.sh steps one at a time with an idle gap (at least 60 s, the top's rule of 2026-12-08).
# A title's first unclean step ends that title's later steps; a refusal (a GPU line on the boot, a lock, disk) ends all.
# usage (box): systemd-run --user --unit=e454-seq --collect bash seq454.sh <gap s> <normal bin> <lean bin> "<step:kind:words>"...
#   step ids t1-.. t2-.. t3-..; kind n or l; words space-separated (the step's own words beside the settings file)
set -u
GAP=${1:?gap}; PN=${2:?normal}; PL=${3:?lean}; shift 3
H=$HOME/bc5-work/exp0454; dead=""
for s in "$@"; do
    id=${s%%:*}; r=${s#*:}; kind=${r%%:*}; words=${r#*:}; t=${id%%-*}
    case " $dead " in *" $t "*) echo "seq454: $(date '+%F %T') $id skipped (the title failed earlier)"; continue ;; esac
    echo "seq454: $(date '+%F %T') step $id"
    bash "$H/run454.sh" "$id" "$kind" "$words" "$PN" "$PL"; rc=$?
    case $rc in 0) ;; 1) dead="$dead $t" ;; *) echo "seq454: $(date '+%F %T') refused at $id: sequence ended"; exit 1 ;; esac
    echo "seq454: $(date '+%F %T') idle $GAP s"; sleep "$GAP"
done
echo "seq454: $(date '+%F %T') done; failed titles:${dead:- none}"
