#!/usr/bin/env bash
# BC5 exp 0439 (tag decov439): the shader programs of the first and third titles, dumped by the SHARED normal build's own
# word BC5_DIRECT_SHADER_DUMP=<dir> (exp 0049: every program a command buffer points at, once, 64 KiB from its start), then
# decov439 over them and over the second title's 341 programs of 10-15 (~/bc5-data/priv/shaders-pkg). Stock, no build of
# the emulator; the runs use the usual runners (own working directory, save copies; a GPU line stops, R55).
#   first title:  one shared normal run of the route, 200 s
#   third title:  one shared normal run each in Performance and Ray Tracing, 180 s, with the kit's stock words (the shared
#                 builds fault at 3 s without EAGER_GPU_WRITE)
# The dumps stay private (~/bc5-data/priv/shaders-<label>, mode 700). Output: k439/raw/decov439-<label>.txt and the totals.
# Run: systemd-run --user --unit=x439dc --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0439/k439 \
#        bash -c "bash $HOME/bc5-work/exp0439/gf439/decov/dump439.sh > $HOME/bc5-work/exp0439/k439/raw/decov439.out 2>&1"
set -u
X=$HOME/bc5-work/exp0439; K=$X/k439; H=$X/gf439/decov; P=$HOME/bc5-data/priv
cd "$K" || exit 1
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
say() { echo "dump439: $(date '+%F %T') $*"; }
declare -F gk say > /dev/null || { echo "dump439.sh: its own functions are not defined (LESSONS R84): refused"; exit 1; }
[ "$(gk)" = 0 ] || { say "GPU lines on this boot: refused (R55)"; exit 1; }
[ -x "$H/decov439" ] || bash "$H/build-decov439.sh" || { say "the tool did not build"; exit 1; }
T3W="BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1 BC5_0439_RR_RECORD=1 BC5_0439_LABEL_UC=0 BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_VA_DEFER=3 BC5_0439_REL_MEM=0 BC5_0439_PASS_CONTEXT_CONTROL=1 BC5_0439_PIECE_WAITS=1 BC5_DIRECT_DCC_PRESENT=2 BC5_DIRECT_AGC_EOP_IDENT=1 BC5_DIRECT_IB_CHAIN=1 BC5_DIRECT_IB_CHAIN_FLAT=1 BC5_DIRECT_FLAT_APERTURE=1 BC5_DIRECT_FLAT_APERTURE_PIECES=1"
SL=$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator; SN=$HOME/bc5-work/kytyplus-build/src/kyty_emulator
mk() { mkdir -p "$P/shaders-$1" && chmod 700 "$P/shaders-$1"; echo "$P/shaders-$1"; }
D1=$(mk first)
ZA_PL_SRC=$SL ZA_PN_SRC=$SN ZA_ON_WORDS="BC5_DIRECT_SHADER_DUMP=$D1" bash za114.sh dump NW > raw/decov-first.out 2>&1
say "first title: $(grep -a '^== ' raw/decov-first.out | cut -c1-120); $(ls "$D1" | wc -l) programs"
[ "$(gk)" = 0 ] || { say "a GPU line: stop (R55)"; exit 1; }
GD=$(cat "$X/t3-game-dir.txt")
for m in p r; do
    D3=$(mk "third-$m")
    ZA_PL_SRC=$SL ZA_PN_SRC=$SN ZA_ON_WORDS="$T3W BC5_DIRECT_SHADER_DUMP=$D3" ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR="$GD" \
        ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-$m/$(basename "$GD")" bash za114.sh dump NW > "raw/decov-third-$m.out" 2>&1
    say "third title, mode $m: $(grep -a '^== ' "raw/decov-third-$m.out" | cut -c1-120); $(ls "$D3" | wc -l) programs"
    [ "$(gk)" = 0 ] || { say "a GPU line: stop (R55)"; exit 1; }
done
for lab in first third-p third-r pkg; do
    d=$P/shaders-$lab
    [ -d "$d" ] || continue
    "$H/decov439" "$lab" "$d"/*.bin > "raw/decov439-$lab.txt" 2>&1
    tail -1 "raw/decov439-$lab.txt"
done
say "end; GPU lines $(gk)"
