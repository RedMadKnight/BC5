#!/usr/bin/env bash
# BC5 exp 0439 (tag sep439, 11-28; the top session's item 1): the two universal words of 0439n separated, on the SHARED
# builds (no build), stock, with the black box:
#   first title:  SL SP SP SL   (P = BC5_0439_PASS_CONTEXT_CONTROL=1 alone), memory per run from the black box
#   second title: a warming SL, then SL SP SP SL, then SE SE SL (E = BC5_DIRECT_EAGER_GPU_WRITE=1 alone), slot 4, RT on as
#                 its save copy has it; which word costs its ~1.9 flips/s
# Each run in its own working directory with save copies (za114.sh, zs114.sh; their unused P slots point at the shared binaries);
# a GPU line stops (R55). The runners wait for an idle box.
# Run: systemd-run --user --unit=x439sep --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0439/k439 \
#        bash -c "bash $HOME/bc5-work/exp0439/k439/sep439.sh > $HOME/bc5-work/exp0439/k439/raw/sep439.out 2>&1"
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
K=$PWD
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
say() { echo "sep439: $(date '+%F %T') $*"; }
declare -F gk say > /dev/null || { echo "sep439: its own functions are not defined (LESSONS R84): refused"; exit 1; }
P=BC5_0439_PASS_CONTEXT_CONTROL=1; E=BC5_DIRECT_EAGER_GPU_WRITE=1; n=0
SLB=$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator; SNB=$HOME/bc5-work/kytyplus-build/src/kyty_emulator # the runners P slots, unused here
bb() { BB_PARENT=$$ setsid bash "$K/bb439.sh" "$1" > /dev/null 2>&1 & echo $!; }
mem() { awk 'NR>1 {if (min == "" || $2 < min) min = $2; if ($8 > g) g = $8; if ($2 < 512000) lo++} END {printf "MemAvailable min %d MiB, %d s under 500 MiB, GTT max %d MiB", min / 1024, lo, g}' "$1"; }
[ "$(gk)" = 0 ] || { say "GPU lines on this boot: refused (R55)"; exit 1; }
say "start; boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); shared lean $(md5sum < "$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator" | cut -c1-8)"
for a in SL SW SW SL; do # the first title, one run per black box
    mkdir -p "raw/sep-bb-first-$a$((++n))"; B=$(bb "raw/sep-bb-first-$a$n")
    ZA_ON_WORDS="$P" ZA_PL_SRC="$SLB" ZA_PN_SRC="$SNB" bash za114.sh sep "$a" > "raw/sep-first-$a$n.out" 2>&1
    kill "$B" 2> /dev/null; sleep 1
    echo "   first $a$n [${a/SW/PASS_CONTEXT_CONTROL}]: $(grep -a 'flips/s' "raw/sep-first-$a$n.out" | sed 's/.*flips/flips/' | cut -c1-60); $(mem "raw/sep-bb-first-$a$n/blackbox.txt")"
    [ "$(gk)" = 0 ] || { say "a GPU line: stop (R55)"; exit 1; }
done
ZS="ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260"
env $ZS ZS_ON_WORDS="$P" ZS_PL_SRC="$SLB" ZS_PN_SRC="$SNB" bash zs114.sh sep SL SL SW SW SL > raw/sep-second-p.out 2>&1
say "second title, PASS_CONTEXT_CONTROL alone (SW), the first SL warms:"; grep -a "^== \|flips/s" raw/sep-second-p.out | cut -c1-200
[ "$(gk)" = 0 ] || { say "a GPU line: stop (R55)"; exit 1; }
env $ZS ZS_ON_WORDS="$E" ZS_PL_SRC="$SLB" ZS_PN_SRC="$SNB" bash zs114.sh sep SW SW SL > raw/sep-second-e.out 2>&1
say "second title, EAGER_GPU_WRITE alone (SW):"; grep -a "^== \|flips/s" raw/sep-second-e.out | cut -c1-200
say "end; GPU lines $(gk)"
