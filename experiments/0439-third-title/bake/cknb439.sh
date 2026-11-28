#!/usr/bin/env bash
# BC5 exp 0439, the next bake (0439n, NEXT-BAKE-SCOPE.md): its checks on stock. Each run in its own working directory with
# save copies; a GPU line stops (R55). Order: onoff (shared binaries, no build) -> prepnb439.sh + the build -> accept.
#   bash cknb439.sh onoff      BEFORE the build, on the SHARED binaries (they carry every word):
#     a) BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_PASS_CONTEXT_CONTROL=1 against without, the first and second titles (lean,
#        alternating off/on/on/off; one normal each with the words); memory from the black box (MemAvailable min, GTT max)
#     b) the three exp 0442 words the shared table still keys on the second title (AMM_PRT, GPU_CHECK_PRODUCT,
#        SHADOW_LABELS; the maintainer, 11-27 night: no switch keyed on a title): the first and third titles with each =1
#        (lean), then the second title with each =0, then all three =0 (lean), and all three =0 in a normal run (RT on, as
#        its save copy has it). GPU_CHECK_PRODUCT=0 and all-three-=0 come last: F403's runaway grids are a hang risk
#        (the box recovers itself; a GPU line ends the series by R55, the verdict then says which run).
#        The verdict per word, in raw/nb-verdict.txt: second title clean with it =0 -> off for every title (no row);
#        otherwise first and third clean with it =1 -> on for every title (a kSoft row, --soft); otherwise STOP (a
#        run-time condition read from what the game does is then to be proposed). Clean = every run exit 0 (or ended by
#        the bound), no new fault record, no new GPU line. Its last line "mknb439 args: ..." is read by prepnb439.sh.
#   bash cknb439.sh accept     AFTER the build into d2/priv439n: the plain shortcut's path, NO extra words (ZA_PLAIN):
#     the third title in Performance, Quality and Ray Tracing from the mode copies (2 lean + 1 normal each, 180 s), the
#     first title (2 lean, the route), the second title (2 lean, warm cache); then BC5_0439_PIECE_WAITS on/off (first and
#     second titles, lean off/on/on/off, one normal with it on; the second's normal RT on), the third once in Performance
#     with PIECE_WAITS=0, one screen shot per third-title run (private dir); the game's-fakelib log lines per title
#   bash cknb439.sh idgrep [tree] [backend]   no quoted title id in CODE (comments stripped) of the tree's BC5 additions
#                              (git diff against KytyPlus f266548 plus the files not in it) and the backend sources;
#                              prints each hit, exit 1 on any. Defaults: ~/src/KytyPlus, ~/bc5-work/d19/export/backend
set -u
K=$HOME/bc5-work/exp0439/k439; N=$HOME/bc5-work/exp0439/d2/priv439n; cd "$K" || exit 1
W="BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_PASS_CONTEXT_CONTROL=1"
G8="BC5_DIRECT_AMM_PRT BC5_DIRECT_SHADOW_LABELS BC5_DIRECT_GPU_CHECK_PRODUCT" # GPU_CHECK_PRODUCT last (the hang risk)
# the third title's words for b): the kit's stock words of the bake check (known clean on the shared builds, ck0439t
# third), so that only the word under test changes
T3W="BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1 BC5_0439_RR_RECORD=1 BC5_0439_LABEL_UC=0 BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_VA_DEFER=3 BC5_0439_REL_MEM=0 BC5_0439_PASS_CONTEXT_CONTROL=1 BC5_0439_PIECE_WAITS=1 BC5_DIRECT_DCC_PRESENT=2 BC5_DIRECT_AGC_EOP_IDENT=1 BC5_DIRECT_IB_CHAIN=1 BC5_DIRECT_IB_CHAIN_FLAT=1 BC5_DIRECT_FLAT_APERTURE=1 BC5_DIRECT_FLAT_APERTURE_PIECES=1"
SL=$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator; SN=$HOME/bc5-work/kytyplus-build/src/kyty_emulator
FAULTS=$HOME/bc5-data/captures/faults; V=raw/nb-verdict.txt
T3DIR=$(cat "$HOME/bc5-work/exp0439/t3-game-dir.txt" 2> /dev/null)
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
bb() { BB_PARENT=$$ setsid bash "$K/bb439.sh" "$1" > /dev/null 2>&1 & echo $!; } # the black box beside a series
# one invocation of a runner, judged: "clean" or "NOT clean (why)"; appends to the verdict log
judge() { # <label> <output file> <faults before> <gpu lines before>
    local why=""
    [ "$(gk)" = "$4" ] || why="$why GPU line;"
    [ "$(nf)" = "$3" ] || why="$why fault record $(ls -1t "$FAULTS" | head -1);"
    grep -a "^== " "$2" | grep -qv "exit 0" && why="$why exit $(grep -a "^== " "$2" | grep -v "exit 0" | grep -o "exit [0-9]*" | head -1);"
    grep -aq "^== " "$2" || why="$why no run line;"
    if [ -z "$why" ]; then echo "$1 clean" | tee -a "$V.log"; else echo "$1 NOT clean:$why" | tee -a "$V.log"; fi
}
t3za() { ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR=$T3DIR ZA_SAVE_SRC=$HOME/bc5-data/saves/fn439-mode-$1/$(basename "$T3DIR") bash za114.sh nb "$2"; }
onoff_g8() {
    : > "$V.log"
    local w f0 g0 o
    for w in $G8; do # the first and third titles with the word =1
        f0=$(nf); g0=$(gk); o=raw/nb-g8-first-$w.out
        ZA_ON_WORDS="$w=1" bash za114.sh nb SW > "$o" 2>&1; judge "first $w=1" "$o" "$f0" "$g0"
        [ "$(gk)" = 0 ] || return 1
        f0=$(nf); g0=$(gk); o=raw/nb-g8-third-$w.out
        ZA_ON_WORDS="$T3W $w=1" t3za p SW > "$o" 2>&1; judge "third $w=1" "$o" "$f0" "$g0"
        [ "$(gk)" = 0 ] || return 1
    done
    for w in $G8 all; do # the second title with the word =0, then all three =0 (lean), then all three =0 normal
        local x="$w=0" arms=SW
        [ "$w" = all ] && { x=$(for v in $G8; do printf '%s=0 ' "$v"; done); arms="SW NW"; }
        f0=$(nf); g0=$(gk); o=raw/nb-g8-second-$w.out
        # shellcheck disable=SC2086
        ZS_ON_WORDS="$x" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash zs114.sh nb $arms > "$o" 2>&1
        judge "second $w=0" "$o" "$f0" "$g0"
        [ "$(gk)" = 0 ] || return 1
    done
}
verdict() { # from raw/nb-verdict.txt.log: one outcome per word, and the mknb439 args
    local w args="" out
    { echo "# cknb439 onoff verdict $(date '+%F %T'), shared lean $(md5sum < "$SL" | cut -c1-8) normal $(md5sum < "$SN" | cut -c1-8), boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8)"
      for w in $G8; do
          if grep -q "^second $w=0 clean" "$V.log" && grep -q "^second all=0 clean" "$V.log"; then out="off for every title (no row)"
          elif grep -q "^first $w=1 clean" "$V.log" && grep -q "^third $w=1 clean" "$V.log"; then out="on for every title (kSoft)"; args="$args --soft $w"
          else out="STOP: neither (the second title needs it and another title breaks with it, or a run is missing)"; echo "STOP $w: $out"; fi
          echo "$w: $out"
      done
      echo "mknb439 args:$args"; } > "$V"
    cat "$V"
}
onoff() {
    mkdir -p raw/nb-bb1 raw/nb-bb2 raw/nb-bb3
    B1=$(bb raw/nb-bb1)
    ZA_ON_WORDS="$W" bash za114.sh nb "SL SW SW SL NW SN" > raw/nb-first.out 2>&1
    kill "$B1" 2> /dev/null
    echo "first title (SL = off, SW = on; NW / SN normal on / off):"; grep -a "^== \|flips/s" raw/nb-first.out | cut -c1-220
    [ "$(gk)" = 0 ] || { echo "cknb: a GPU line: stop (R55)"; return 1; }
    B2=$(bb raw/nb-bb2)
    ZS_ON_WORDS="$W" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash zs114.sh nb SL SL SW SW SL NW > raw/nb-second.out 2>&1
    kill "$B2" 2> /dev/null
    echo "second title (the first SL warms the cache):"; grep -a "^== \|flips/s" raw/nb-second.out | cut -c1-220
    [ "$(gk)" = 0 ] || { echo "cknb: a GPU line: stop (R55)"; return 1; }
    B3=$(bb raw/nb-bb3)
    onoff_g8; r=$?
    kill "$B3" 2> /dev/null
    for f in raw/nb-bb1/blackbox.txt raw/nb-bb2/blackbox.txt raw/nb-bb3/blackbox.txt; do awk 'NR>1 {if (min == "" || $2 < min) min = $2; if ($8 > g) g = $8} END {printf "   %s: MemAvailable min %d MiB, GTT max %d MiB\n", FILENAME, min / 1024, g}' "$f"; done
    echo "the three exp 0442 words:"; grep -a "^== \|flips/s" raw/nb-g8-*.out | cut -c1-220
    verdict
    return $r
}
idgrep() { # [tree] [backend] [overlay dir ...]: quoted title ids in code of the BC5 additions; exit 1 on any. An overlay
    # dir (d2nb/new, d2nb/be) holds the build's own copies: a tree file with the same name is read from there instead, whole.
    local T=${1:-$HOME/src/KytyPlus} BE=${2:-$HOME/bc5-work/d19/export/backend} hits ov="" o
    [ -n "${1:-}" ] && shift; [ -n "${1:-}" ] && shift
    for o in "$@"; do [ -d "$o" ] && ov="$ov $o"; done
    over() { local d; for d in $ov; do [ -f "$d/$(basename "$1")" ] && { echo "$d/$(basename "$1")"; return 0; }; done; return 1; }
    hits=$( { git -C "$T" diff -U0 f266548 -- src | awk '/^\+\+\+ /{f=$2; next} /^\+/{print f": "substr($0, 2)}' | while IFS= read -r l; do over "${l%%: *}" > /dev/null || printf '%s\n' "$l"; done
              git -C "$T" ls-files --others --exclude-standard -- src | while read -r f; do over "$f" > /dev/null || sed "s#^#$f: #" "$T/$f"; done
              for o in $ov; do find "$o" -type f \( -name '*.cpp' -o -name '*.hpp' -o -name '*.h' \) -exec grep -H '' {} +; done
              find "$BE" -type f \( -name '*.cpp' -o -name '*.hpp' -o -name '*.h' \) -exec grep -H '' {} +
            } | sed 's#//.*##' | grep -E '"[A-Z]{4}[0-9]{5}' )
    if [ -n "$hits" ]; then echo "idgrep: quoted title ids in code:"; echo "$hits" | cut -c1-200; return 1; fi
    echo "idgrep: none in $T's BC5 additions, $BE${ov:+ and the overlays$ov}"
}
shots() { # <count> <prefix>: one screen shot 120 s after each of the next <count> emulator starts (private dir), in the background
    ( local last="" n=0 p wl
      while [ "$n" -lt "$1" ]; do
          for _ in $(seq 1 1200); do p=$(pgrep -o "^kyty_emulator"); [ -n "$p" ] && [ "$p" != "$last" ] && break; sleep 0.5; done
          [ -n "$p" ] && [ "$p" != "$last" ] || exit 0
          last=$p; n=$((n + 1)); sleep 120; kill -0 "$p" 2> /dev/null || continue
          wl=$(ls -1 "/run/user/$(id -u)/" | grep -m1 -E '^wayland-[0-9]+$')
          XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=${wl:-wayland-0} spectacle -b -n -a -o "$2-$n.png" > /dev/null 2>&1
      done ) &
}
SHOTS=$HOME/bc5-data/priv/shots-439/nb-$(date +%m%d-%H%M)
case ${1:-} in
    onoff) onoff ;;
    idgrep) shift; idgrep "$@"; exit $? ;;
    accept)
        [ -x "$N/lean/kyty_emulator" ] || { echo "cknb: no build in $N"; exit 1; }
        D2=$HOME/bc5-work/exp0439/d2nb
        idgrep "$HOME/src/KytyPlus" "$D2/be" "$D2/new" "$D2/be" || { echo "cknb: title ids in code: stop"; exit 1; }
        mkdir -p "$SHOTS"; chmod 700 "$SHOTS"; STAMP=raw/nb-acc.stamp; : > "$STAMP"
        echo "cknb accept: 0439n lean $(md5sum < "$N/lean/kyty_emulator" | cut -c1-8) normal $(md5sum < "$N/normal/kyty_emulator" | cut -c1-8), boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock"
        A3() { ZA_PLAIN=1 ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR=$T3DIR ZA_SAVE_SRC=$HOME/bc5-data/saves/fn439-mode-$1/$(basename "$T3DIR") "${@:3}" bash za114.sh nb "$2"; }
        for m in p q r; do # the plain shortcut's path: no words
            shots 3 "$SHOTS/third-$m"
            A3 $m "PL PL PN" env ZA_PL_SRC=$N/lean/kyty_emulator ZA_PN_SRC=$N/normal/kyty_emulator > "raw/nb-acc-third-$m.out" 2>&1
            echo "third, mode $m (graphics save fn439-mode-$m):"; grep -a "^== \|flips/s\|TextureCache\|GPU FAULT" "raw/nb-acc-third-$m.out" | cut -c1-220
            [ "$(gk)" = 0 ] || { echo "cknb: a GPU line: stop (R55)"; exit 1; }
        done
        ZA_PL_SRC=$N/lean/kyty_emulator bash za114.sh nb "PL PL" > raw/nb-acc-first.out 2>&1; echo "first:"; grep -a "^== \|flips/s" raw/nb-acc-first.out | cut -c1-220
        [ "$(gk)" = 0 ] || { echo "cknb: a GPU line: stop (R55)"; exit 1; }
        ZS_PL_SRC=$N/lean/kyty_emulator ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 bash zs114.sh nb PL PL > raw/nb-acc-second.out 2>&1; echo "second:"; grep -a "^== \|flips/s" raw/nb-acc-second.out | cut -c1-220
        [ "$(gk)" = 0 ] || { echo "cknb: a GPU line: stop (R55)"; exit 1; }
        # PIECE_WAITS on/off on 0439n: the S slots point at 0439n; SW = BC5_0439_PIECE_WAITS=0 (off), SL = the default (on);
        # off/on/on/off in lean, then one normal with it on (SN)
        PW="BC5_0439_PIECE_WAITS=0"
        ZA_SL_SRC=$N/lean/kyty_emulator ZA_SN_SRC=$N/normal/kyty_emulator ZA_ON_WORDS=$PW bash za114.sh nb "SW SL SL SW SN" > raw/nb-pw-first.out 2>&1
        echo "first, PIECE_WAITS (SW off, SL on, SN normal on):"; grep -a "^== \|flips/s" raw/nb-pw-first.out | cut -c1-220
        [ "$(gk)" = 0 ] || { echo "cknb: a GPU line: stop (R55)"; exit 1; }
        ZS_SL_SRC=$N/lean/kyty_emulator ZS_SN_SRC=$N/normal/kyty_emulator ZS_ON_WORDS=$PW ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
            bash zs114.sh nb SW SL SL SW SN > raw/nb-pw-second.out 2>&1
        echo "second, PIECE_WAITS (SW off, SL on, SN normal on, RT on as the save copy has it):"; grep -a "^== \|flips/s" raw/nb-pw-second.out | cut -c1-220
        [ "$(gk)" = 0 ] || { echo "cknb: a GPU line: stop (R55)"; exit 1; }
        shots 1 "$SHOTS/third-p-pw0"
        A3 p SW env ZA_SL_SRC=$N/lean/kyty_emulator ZA_ON_WORDS=$PW > raw/nb-pw-third.out 2>&1
        echo "third, Performance, PIECE_WAITS=0:"; grep -a "^== \|flips/s\|GPU FAULT" raw/nb-pw-third.out | cut -c1-220
        echo "the game's fakelib (the emulator's own lookup), per run log:"
        find "$HOME/bc5-work/exp0439/runs" "$HOME/bc5-work/exp0439/zs114/runs" -newer "$STAMP" -name '*.log' -exec grep -aH "the game's fakelib\|fakelib" {} + 2> /dev/null | sed "s#$HOME#~#" | cut -c1-200 | sort | uniq -c | head -40
        echo "shots: $(ls "$SHOTS" | wc -l) in $SHOTS"
        ;;
    *) echo "cknb: onoff | accept | idgrep [tree] [backend] [overlay dir ...]"; exit 1 ;;
esac
echo "cknb: GPU lines $(gk)"
