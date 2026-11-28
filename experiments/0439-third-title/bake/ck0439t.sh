#!/usr/bin/env bash
# BC5 exp 0439, bake 0439t: the check runs BAKE-PLAN.md names, the candidate (CN normal, CL lean: built into
# ~/bc5-work/exp0439/d2/priv439t) against the live shared builds, on stock. Each title's runner pins its binaries by md5,
# runs in its own working directory with a save copy (never his live saves), names the mode, stops on a GPU line (R55).
#   bash ck0439t.sh first|second|third|all
# first : za114.sh: SL CL SN CN SL CL (200 s, the scripted route), the candidate through ZA_PL_SRC / ZA_PN_SRC.
# second: zs114.sh from the NAS: a warming pass (SL, 480 s), the mount's cache cap and its "dropped" lines read from the
#         mount log; then CL SL SL CL (480 s, slot 4) with nfs439.sh beside; refused for comparison if the warming
#         pass's successor still evicts (the read side is then not equal).
# third : zlb439.sh with (none of the pinned layout's words: the shared builds are stock-layout), modes p q r,
#         2 lean runs each for the shared lean (ZLB_LB) and the candidate, both with the kit's default words (11-27: ZLB_LW="" dropped EAGER_GPU_WRITE and the shared run faulted at 3 s).
set -u
K=$HOME/bc5-work/exp0439/k439; C=$HOME/bc5-work/exp0439/d2/priv439t; cd "$K" || exit 1
[ -x "$C/lean/kyty_emulator" ] && [ -x "$C/normal/kyty_emulator" ] || { echo "ck: no candidate build in $C"; exit 1; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
first() {
    ZA_PL_SRC=$C/lean/kyty_emulator ZA_PN_SRC=$C/normal/kyty_emulator bash za114.sh 439t "SL PL SN PN SL PL" > raw/ck-first.out 2>&1
    grep -a "^== \|flips/s\|za: GPU" raw/ck-first.out | cut -c1-220
    # two window-close exits (KWin's closeWindow at 90 s, the path of his click), the candidate lean
    for i in 1 2; do ( t=0; until p=$(pgrep -o "^kyty_emulator"); do sleep 0.5; t=$((t + 1)); [ $t -gt 240 ] && exit 0; done; sleep 90; bash wclose439.sh "$p" ) & 
        ZA_SECS=200 ZA_PL_SRC=$C/lean/kyty_emulator bash za114.sh 439t PL > "raw/ck-first-close$i.out" 2>&1; wait
        grep -a "^== " "raw/ck-first-close$i.out" | cut -c1-200; done
}
second() {
    local Z=$HOME/bc5-work/exp0439/zs114
    ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash zs114.sh 439t SL > raw/ck-second-warm.out 2>&1
    R=$(ls -td "$Z"/runs/zs-SL1-* | head -1)
    echo "ck second: warming pass $R: $(grep -a "total for all images" "$R/play-pkg-mount.log" | head -1 | grep -o "total for all images [0-9]* MiB[^;]*"); dropped lines $(grep -ac dropped "$R/play-pkg-mount.log")"
    bash nfs439.sh raw/ck-second-nfs.txt 3000 & NP=$!
    ZS_PL_SRC=$C/lean/kyty_emulator ZS_PN_SRC=$C/normal/kyty_emulator ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash zs114.sh 439t PL SL SL PL > raw/ck-second.out 2>&1
    kill "$NP" 2> /dev/null
    grep -a "^== \|flips/s" raw/ck-second.out | cut -c1-220
    for r in $(ls -td "$Z"/runs/zs-* | head -4); do echo "   $(basename "$r"): dropped $(grep -a dropped "$r/play-pkg-mount.log" | grep -o "dropped [0-9]*" | awk '{s+=$2} END{printf "%.1f GB", s/1e9}')"; done
}
third() {
    for m in p q r; do
        ZLB_MODE=$m ZLB_LB=$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator bash zlb439.sh stock 439t s$m 2 > "raw/ck-third-s$m.out" 2>&1
        ZLB_MODE=$m bash zlb439.sh stock 439t c$m 2 > "raw/ck-third-c$m.out" 2>&1
        echo "ck third, mode $m:"; grep -a "^raw/mh\|GPU" "raw/ck-third-s$m.out" "raw/ck-third-c$m.out" | cut -c1-220
        LS_MODE=$m LS_TL=0 LS_ADD="" SESS_ARMS=U:24 LS_PRIV=439t LS_STOCK=1 SESS_TAG=ck$m bash zsess439.sh > "raw/ck-third-n$m.out" 2>&1
        R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT439t | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}')
        echo "   candidate normal, mode $m: $(tail -2 "raw/ck-third-n$m.out" | tr '
' ' ' | cut -c1-160) soft-CP timeouts $(grep -ac 'TIMED OUT' "$C/gc/direct.log" 2> /dev/null); faults $(grep -ac 'GPU FAULT' "$R/play-last.log" 2> /dev/null)"
        [ "$(gk)" = 0 ] || { echo "ck: a GPU line: stop (R55)"; return 1; }
    done
    ZX_MODE=r ZX_NOFORCE=1 bash zx113.sh stock 439t "c c t t" > raw/ck-third-exits.out 2>&1; grep -a "^zx:" raw/ck-third-exits.out | cut -c1-220
}
case ${1:-all} in
    first) first ;; second) second ;; third) third ;;
    all) first && second && third ;;
    *) echo "ck: first|second|third|all"; exit 1 ;;
esac
echo "ck: GPU lines $(gk)"
