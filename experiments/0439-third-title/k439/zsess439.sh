#!/usr/bin/env bash
# BC5 exp 0439 (tag ls439, 11-26 evening): the long session on the pinned boot: arms one after another without anyone,
# each through zls439.sh (which refuses on a stock module, a missing priv93, or after any GPU kernel line: R55 ends the
# session). Default order: A q16, B q24, C q40, D q0 (D last: its wave dump at the first stall may end its run).
# SESS_ARMS="A:16 B:24 ..." overrides. After each arm: one summary block per stall (the S1/S2 tag first: CP_IB1_BASE in
# BC5's scratch 0x10xx or elsewhere, the gfx fence pair at the dump's start, SPI wave counts, the LUT's PASIDs against
# the live clients) into raw/sess439-<n>.txt.
# Run: systemd-run --user --unit=x439sess --collect -p RuntimeMaxSec=5400 --working-directory=$HOME/bc5-work/exp0439/k439 bash zsess439.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
ulimit -c 0
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
n=0
for spec in ${SESS_ARMS:-A:16 B:24 C:40 D:0}; do
    a=${spec%%:*}; q=${spec#*:}; n=$((n + 1)); id="${SESS_TAG:-}$n" # SESS_TAG: own file names (11-26 evening)
    [ "$(gk)" = 0 ] || { echo "zsess: $(date +%T) GPU kernel lines on this boot: the session ends before arm $a (R55)"; break; }
    echo "zsess: $(date +%T) arm $a (keep q$q), run $n"
    bash zls439.sh "$a" "$id" "$q" > "raw/zls439-$id$a.txt" 2>&1
    tail -3 "raw/zls439-$id$a.txt" | cut -c1-160
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT${LS_PRIV:-93} | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')
    S=raw/sess439-$id$a.txt
    {
        echo "# arm $a run $id: $R $C; GPU lines after: $(gk)"; tail -1 "$R/play-last.log" | cut -c1-120
        grep -a "xq439 watchdog: a job\|CONTINUE\|drain complete\|drain NOT\|fault record\|run stops" "$C/gc/direct.log" | cut -c1-160
        for k in $(grep -ao "^sh439 quick [0-9]*: rc" "$C/gc/direct.log" | awk '{print $3}' | tr -d : | sort -un); do
            Q=$(grep -a "^sh439 quick $k: " "$C/gc/direct.log" | sed "s/^sh439 quick $k: //")
            ib1=$(echo "$Q" | grep -a "CP_IB1_BASE 0x" | head -1); f=$(echo "$Q" | grep -a -A3 "fence at start" | grep -a -A2 "gfx_0" | grep -a "Last" | awk '{print $NF}' | tr '\n' '/')
            case "$ib1" in *" 0x10"[0-9a-f][0-9a-f]????????" "*|*" 0x10"[0-9a-f]????????" "*) tag=S1 ;; *) tag=S2? ;; esac
            echo "## stall $k: $tag; $ib1; gfx signalled/emitted at start $f"
            echo "$Q" | grep -a "rc .* in \|CP_IB2_BASE 0x\|CSQ_WF_ACTIVE\|STALLED_STAT1 \|ME_HEADER\|PFP_HEADER\|GRBM_STATUS \|GL2C_STATUS\|GL1C_STATUS\|TA_STATUS\|TD_STATUS\|TCP_STATUS\|TCP_UTCL0\|GCVM_L2_STATUS\|PROTECTION_FAULT_STATUS" | cut -c1-140
            echo "$Q" | grep -a "_LUT =>" | grep -v "LUT_MM\|=> 0x00000000" | cut -c1-80
            echo "$Q" | grep -a "^client pid" | cut -c1-120
        done
    } > "$S" 2>&1
    echo "zsess: summary $S ($(grep -c '^## stall' "$S") stalls)"
    sleep 15
done
echo "zsess: $(date +%T) end; GPU lines $(gk)"
