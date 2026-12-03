#!/usr/bin/env bash
# BC5 exp 0439 (tag wk439, 11-28 weekend; the top session's order after exp 0448's kit audit): where the test shortcut's
# build loses a fifth on stock. No build: priv113 (lean 1fcd9d27, normal b750fc6e, the shortcut's build) on stock,
# Performance (fn439-mode-p), the like-for-like harness (zlb439.sh: MangoHud 40-170 s of 180 s). Control = the
# shortcut's stock words (its layout words + BC5_0439_REPLAY_HOST_ONLY=1, as the 00:00 pair ran); each arm appends one
# word after them (the last value wins):
#   (a) BC5_0439_EOP_FLIP=0   the EOP flip completed on the title's thread (ef439), off
#   (b) BC5_0439_TS_KEEP=0    the GPU's timestamps overwritten again (the title then sits at 1080p: not like for like)
#   (c) BC5_0439_VA_DEFER=0   = unset (va439_env_mode reads only "1".."4")
# Per word: control / arm / arm / control, lean. Then (d) one normal run each (control and the three arms), for the
# render size (sc113), the no-marks dcb replays (c109), the timestamps (ts110). A GPU line ends it (R55). Waits for
# x439nb (and for an idle box: zlb439.sh waits for BOX-LOCK itself).
# Run: systemd-run --user --unit=x439wk --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0439/k439 \
#        bash -c "bash $HOME/bc5-work/exp0439/k439/wk439.sh > $HOME/bc5-work/exp0439/k439/raw/wk439.out 2>&1"
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
L=$HOME/bc5-work/BOX-LOCK
trap 'grep -q "^exp0439 " "$L" 2> /dev/null && ! pgrep "^kyty_emulator" > /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
say() { echo "wk439: $(date '+%F %T') $*"; }
while systemctl --user is-active --quiet x439nb; do sleep 30; done
say "start; boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8); GPU lines $(gk); compute_pin $(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null || echo absent)"
[ "$(gk)" = 0 ] || { say "GPU lines on this boot: refused (R55)"; exit 1; }
LB=$HOME/bc5-work/exp0439/k439/lean/kyty_emulator.1fcd9d27
[ "$(md5sum < "$LB" | cut -c1-8)" = 1fcd9d27 ] || { say "the lean pin is not 1fcd9d27"; exit 1; }
# the shortcut's stock words, read from its own file (the same list w113.sh used)
DIR=$(cat "$HOME/bc5-work/exp0439/t3-game-dir.txt")
W=$(sed -n '/^LAYOUT_WORDS="/,/BC5_SYSMODULES_PACK_DIR=\$DIR\/fakelib"/p' "$HOME/bc5-work/exp0439/t3fix0439.sh" | tr '\n' ' ' | sed 's/^LAYOUT_WORDS="//; s/"[[:space:]]*$//')
W=$(eval "echo \"$W\"") # $DIR in its pack word
[ "$(echo "$W" | wc -w)" -ge 20 ] || { say "the shortcut's words were not read"; exit 1; }
CW="$W BC5_0439_REPLAY_HOST_ONLY=1"
lean() { # <tag> <extra word or empty>
    ZLB_MODE=p ZLB_LB=$LB ZLB_ADD="$CW ${2:-}" bash zlb439.sh stock 113 "$1" 1 > "raw/wk-$1.out" 2>&1
    echo "   $1 [${2:-control}]: $(grep -a 'flips/s' "raw/wk-$1.out" | sed 's/.*frames/frames/' | cut -c1-170) $(grep -a 'game-main 40' "raw/wk-$1.out" | sed 's/.*user/user/' | cut -c1-40)"
    [ "$(gk)" = 0 ] || { say "a GPU line after $1: stop (R55)"; exit 1; }
}
for a in "e BC5_0439_EOP_FLIP=0" "t BC5_0439_TS_KEEP=0" "v BC5_0439_VA_DEFER=0"; do
    k=${a%% *}; w=${a#* }
    say "word $w (control / arm / arm / control, lean 1fcd9d27, Performance):"
    lean "${k}C1" ""; lean "${k}A1" "$w"; lean "${k}A2" "$w"; lean "${k}C2" ""
done
normal() { # <tag> <extra word or empty>
    LS_MODE=p LS_TL=0 LS_ADD="BC5_0439_REPLAY_HOST_ONLY=1 ${2:-}" SESS_ARMS=U:24 LS_PRIV=113 LS_STOCK=1 SESS_TAG="wk$1" bash zsess439.sh > "raw/wk-n$1.out" 2>&1
    local R C f
    R=$(ls -td "$HOME"/bc5-work/exp0439/runs/*-csQT113 | head -1); C=$(grep -a "^capture " "$R/meta.txt" | awk '{print $2}'); f=$(ls "$C"/gc/direct.log* 2> /dev/null | head -1)
    echo "   normal $1 [${2:-control}] (b750fc6e): $(tail -2 "raw/wk-n$1.out" | tr '\n' ' ' | cut -c1-120)"
    [ -n "$f" ] && zstdcat -f "$f" | grep -a "^sc113\|^c109\|^ts110" | tail -3 | cut -c1-260 | sed 's/^/      /'
    [ "$(gk)" = 0 ] || { say "a GPU line after normal $1: stop (R55)"; exit 1; }
}
say "(d) one normal run each (priv113 normal b750fc6e, Performance): render size, no-marks replays, timestamps"
normal C ""; normal E BC5_0439_EOP_FLIP=0; normal T BC5_0439_TS_KEEP=0; normal V BC5_0439_VA_DEFER=0
say "end; GPU lines $(gk)"
