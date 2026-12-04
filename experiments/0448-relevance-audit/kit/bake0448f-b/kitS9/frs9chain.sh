#!/usr/bin/env bash
# BC5 exp 0450 (tags gp450, cw450, ex448h), kitS9: kitS8 with the unit 0f294bee -> fbed7a8f from the kit's
# new/ (mkr450i.py: pinned gate page, CS wchan catcher, exit drain after bc5-ring's passes). Names frs9. What
# follows is kitS8's header.
# BC5 exp 0450 (tag wf450c), kitS8: kitS7 with the unit 1541d432 -> 0f294bee from the kit's new/ (mkr450h.py: no
# hold that a job on the GPU waits on). Names frs9. What follows is kitS7's header.
# BC5 exp 0450 (tag wf450b), kitS7: kitS6 with the unit e254ab8a -> 1541d432 from the kit's new/ (mkr450g.py: the
# writer-first hold no longer opens the submit gate, F951). Names frs9. What follows is kitS6's header.
# BC5 exp 0450 (tag wf450), kitS6: kitS5 with the unit 0980509b -> e254ab8a from the kit's new/ (mkr450f.py: a dcb
# whose kept wait has no writer on a ring yet is held on the host until one is submitted; BC5_0450_WRITER_FIRST).
# Names frs9. What follows is kitS5's header.
# BC5 exp 0450 (tag pg450), kitS5: kitS4 with the unit a732714d -> 0980509b from the kit's new/ (mkr450e.py: an acb
# part starts at its first packet, no queue-state prefix of program 0; BC5_0450_PART_GUARD). Names frs9. What follows
# is kitS4's header.
# BC5 exp 0450 (tag mx450), kitS4: kitS3 with pthread.cpp 0dd0a5c2 -> 6327b09f from the kit's new/ (mkpt450.py: the
# guest mutex hands ownership to its oldest waiter, BC5_0450_MUTEX_FIFO) and the unit d6b70e5b -> a732714d (mkr450d.py:
# BC5_0450_RING_DEPS off unless set). Names frs9. What follows is kitS3's header.
# BC5 exp 0450 (tag rd450, the guard's second rule): the unit dace7578 -> d6b70e5b (mkr450c.py: no ring dependency on a compute
# job behind a submit gate not yet open). What follows is the earlier header.
# BC5 exp 0450 (tag fk450): kitS3 with the unit 8cad4968 -> dace7578 (mkr450b.py: ReleaseFlexibleMemory keeps the
# range mapped, BC5_0450_FLEX_KEEP) and memory.cpp f1f0a72e -> fa5f2a1a from the kit's new/ (mkmem450.py). What
# follows is the earlier header.
# BC5 exp 0448/0450 (tags rd450, gu450, ac450): kitS3 with the unit de40ed83 -> 8cad4968 (mkr450.py: the ring
# order BC5_0450_RING_DEPS, the bound counter BC5_0450_GIVEUP_COUNT, the grid copy BC5_0450_ARGS_COPY) and the export's
# direct.cpp e8fd65d8 -> 8b628407, direct.hpp 296772c3 -> cac54b95 (mkbe450.py). What follows is the earlier header.
# BC5 exp 0448 (tags sm448, fr448, ef448), kitS3: kitS2 with the unit b23fb4cc -> de40ed83 (fr448, the flexible
# release catcher), semaphore.cpp 2c116089 -> 032ead45 (sm448, BC5_0448_SEMA_HEAD) and eventFlag.cpp 422b0857 ->
# 3399e000 (ef448, BC5_0448_EVF_SETTIME); on the kitRy swap. What follows is kitS2's header.
# BC5 exp 0448 (tag xp448), kitS2: kitS0 with the unit 15924f6a -> b23fb4cc (F3 restored, keyed on the
# writer's own releases of 0, BC5_0448_XQ_PRESET); on the kitRy swap. What follows is kitS0's header.
# BC5 exp 0448 (tag ex448g), kitS0: kitRz plus the unit 15924f6a (the walk without the "above" skip,
# BC5_0448_WALK_RAW); on the kitRy swap (unit ef4ade1e). What follows is kitRz's header.
# BC5 exp 0448 (tags ta448, wt448), kitRz: on the kitRy swap (tree diff a9a71ee4, unit ef4ade1e, export direct.cpp
# e8fd65d8); four tree files from the kit's new/ (pthread, semaphore, eventQueue, runtimeLinker: the catchers).
# BC5 exp 0448 (tags sg448, st448), kitRy: kitRx plus the submit gate and the slot trace (unit ef4ade1e, direct.cpp
# e8fd65d8), on the kitRw swap.
# BC5 exp 0448 (tag ex448f), kitRx: on the kitRw swap (tree diff 5964c74b, unit ddff9b6c, export direct.cpp 5d128188,
# policy.cpp 4090d4b6); the unit ddff9b6c -> 789b13db from the kit's new/, libAmpr.cpp the tree's own, the export as it is.
# What follows is the earlier header.
# BC5 exp 0448 (tags fz448, mg448, pl448r1, sr448, th448, rs448), 2026-12-03: BUILD (r) = (l) + r1 (pl439's done marks from
# the kernel's fences) + r3 (a short APR read is an error unless at the end of the file) + the catcher (thread stacks in
# quick.txt, reservation ages in heads.txt). Base: the shared (k). Two tree files from the kit's new/: the unit ddff9b6c and
# libAmpr.cpp (made on the box from the tree's own by mkr448.py ampr). Private build in d/priv448fr (raw-fr, fr); kit
# ~/bc5-work/exp0448/bake0448fr-kit. Made by mkfr.py from (l)'s flchain.sh.
# BC5 exp 0448 (tags fz448, mg448), 2026-12-03: BUILD (l), an increment on the shared builds of the (k) swap (00:50:44;
# tree unit 0af37a7e, export policy.cpp 06922dd8, normal b6edb8c1, lean 0546b34d, archive 94c6b49c). The only change is
# the unit bc5LleAgc.cpp (0af37a7e -> 39fb0597, kitL/new/: no forced pass for mapped chunks, no BO merge while busy).
# The backend is the export's own. Private build in d/priv448fl (raw-fl, fl); kit ~/bc5-work/exp0448/bake0448fl-kit.
# Made by mkfl.py from (k)'s fkchain.sh, itself (j)'s f4chainF.sh with other inputs; everything below is that chain.
# BC5 exp 0448 (tag rm448), 2026-12-03: BUILD (k), an increment on the shared builds of the (j) swap (23:23:08; tree
# 6b8f5a1c, unit 0af37a7e, export direct.cpp 9feb714c, policy.cpp 85aa4072). The only change is the backend's policy.cpp
# (06922dd8, from kitK/be-changed/: BC5_0439_REL_DST_MEM on unless "0", the total at exit). No tree patch: the unit is
# the tree's own. The private build goes to d/priv448fk (raw-fk, fk), so (j)'s private build and its undo stay as they
# are. The kit directory F4448_KIT defaults to ~/bc5-work/exp0448/bake0448fk-kit (this kit's files). Made by mkfk.py
# from (j)'s f4chainF.sh; everything below is that chain with these inputs.
# BC5 exp 0448 (tag f4448), 2026-12-02: BUILD F of bake 0448f (b) (kit/bake0448f-b/README.md, kit/PLAN-0448F-FAITHFUL.md),
# patch 0007-bc5-bake0448f-b.patch, into d/priv448fb (the (a) reference d/priv448f is left as it is). The chain below is (a)'s:
# F4448_BUILD_ONLY=1 (box step B1): the build and the backend's unit tests only; no module check, no run.
# What follows is (a)'s header. The CANDIDATE CHAIN of bake 0448f (kit/BAKE-0448F.md): the shared tree after bake
# 0448d with patch 0007-bc5-bake0448f.patch (exp 0439's priv113 merged in, tag tr448f: the ten-ring layout chosen at start
# by the module) and the backend's changed and new files (be-changed/, be-new/), built into d/priv448f; then the three
# titles with NO word: t3-n t1-n t2-n, each a lean and a normal run, ON THE TEN-RING MODULE (compute_pin 1; refused
# otherwise). F4448_STOCK=1: on the stock module instead (refused when pinned), the third title only (t3-n): the fallback.
# During the third title's runs, screenshots at gl448's moments (20 40 60 75 90 105 120 140 160 180 200 220 s after each
# emulator is up) into ~/bc5-data/priv/f4448/<time>-run<n>/ (mode 700). No pad hold.
# Files: this script, tfgrep448.py, fixbox448c.py in ~/bc5-work/exp0448; the kit directory F4448_KIT (default
# ~/bc5-work/exp0448/bake0448fb-kit: 0007-bc5-bake0448f-b.patch, be-changed/, be-new/).
# Run: systemd-run --user --unit=x448f4 --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0448 \
#        --setenv=BASE_PINS="<the shared state now>" --setenv=F4448_ENV=$HOME/bc5-work/bc5-run.env \
#        bash $HOME/bc5-work/exp0448/f4chain448.sh
# TWO FLOORS, not to be confused (2026-12-01: a first run of the flip-mark chain was ended by the first):
#   F4448_FLOOR_KB  MEMORY: a run is ended (SIGTERM) when MemAvailable falls under it (default 61440, 60 MiB: the first title runs at the memory wall); a title at the
#                 memory wall needs it lower (for example 61440, 60 MiB), or the run is the chain's, not the title's
#   F4448_NOFLOOR=1 DISK: the start-up check of 80 GB free on the home volume is skipped (inside a NAS series)
# F4448_REUSE=1: no rebuild when the private directory holds this unit. F4448_NOFLOOR=1, F4448_SKIP_TESTS=1 as before.
set -u
ROW=frs9; UX=fbed7a8f; U0X=ef4ade1e; VX=64dbbe93; SDY=34d9977f; FLOOR=${F4448_FLOOR_KB:-61440}
X=$HOME/bc5-work/exp0448; D=$X/frs9; E=$X/d/priv448frs9; R=$X/raw-frs9; K4=${F4448_KIT:-$X/bake0448frs9-kit}; BONLY=${F4448_BUILD_ONLY:-0}; STOCK=${F4448_STOCK:-0}; X39=$HOME/bc5-work/exp0439; K=$X39/k439
L=$HOME/bc5-work/BOX-LOCK; TREE=$HOME/src/KytyPlus; BT=$HOME/bc5-work/d19/export/backend; FAULTS=$HOME/bc5-data/captures/faults
REUSE=${F4448_REUSE:-0}; M=$R/f4-mem.txt; ST=$R/f4-steps.txt
CE=${F4448_ENV:-$X/run-clean.env}; ZSR=${F4448_ZS:-$K/zs114n.sh}; ZAR=${F4448_ZA:-$K/za114.sh}; OENV=$HOME/bc5-work/bc5-run.env; OPKG=$HOME/bc5-work/play-pkg.sh
WU="BC5_DIRECT_EAGER_GPU_WRITE=unnamed"; WC="BC5_0439_PASS_CONTEXT_CONTROL=1"; W0="BC5_DIRECT_EAGER_GPU_WRITE=0 BC5_0439_PASS_CONTEXT_CONTROL=0"
mm() { awk -v r="$1" '$2==r{if(m==""||$3<m)m=$3; if($5>g)g=$5; if($4>s)s=$4} END{printf "%.0f | %.0f | %.0f", m/1024, g/1048576, s/1024}' "$M"; } # MiB: lowest MemAvailable | highest gtt_used | highest Shmem
say() { echo "f4chain448: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
oom() { journalctl -k -b --no-pager | grep -ciE "out of memory|oom-kill"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
memline() { echo "$(date '+%T') $1 $(awk '/^MemAvailable:/{a=$2} /^Shmem:/{s=$2} END{print a, s}' /proc/meminfo) $(cat /sys/class/drm/card*/device/mem_info_gtt_used 2> /dev/null | head -1) $(cat /sys/class/drm/card*/device/mem_info_vram_used 2> /dev/null | head -1) $(awk '/^full/{sub("total=", "", $5); print $5}' /proc/pressure/memory 2> /dev/null) $(awk '/^pgscan_direct /{print $2}' /proc/vmstat 2> /dev/null)"; } # exp 0448: fields 7 and 8, the memory pressure's "full" total in us and the pages scanned by direct reclaim
pr() { awk -v r="$1" '$2==r && $7!=""{if(a==""){a=$7; b=$8} c=$7; d=$8} END{if(a=="") printf "no pressure fields"; else printf "stalled on memory %.0f ms, pages scanned by direct reclaim %d", (c-a)/1000, d-b}' "$M"; } # over a run: the growth of the two
cl() { if [ -f "$2" ]; then grep -aci -- "$1" "$2"; else echo "no file"; fi; } # lines of a file that hold a text
declare -F say stop m8 gk oom nf memline mm pr cl > /dev/null || { echo "f4chain448.sh: its own functions are not defined: refused"; exit 1; }
mkdir -p "$R" "$D" || exit 1
cd "$X" || exit 1
exec 9> "$X/unit-frs9.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-frs9.lock"
SP=""
trap '[ -n "$SP" ] && kill "$SP" 2> /dev/null; [ -n "${SH:-}" ] && kill "$SH" 2> /dev/null; grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- refusals ----
for f in tfgrep448.py fixbox448c.py; do [ -f "$X/$f" ] || stop "$f is not in $X"; done
[ "$(m8 "$K4/new/bc5LleAgc.cpp" 2> /dev/null)" = fbed7a8f ] && grep -q 'tag sr448' "$K4/new/libAmpr.cpp" 2> /dev/null || stop "no kit in $K4 (new/bc5LleAgc.cpp fbed7a8f and new/libAmpr.cpp with sr448; F4448_KIT)"
PINNED=$([ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && echo 1 || echo 0)
if [ "$BONLY" = 1 ]; then F4448_STEPS=" "; elif [ "$STOCK" = 1 ]; then [ "$PINNED" = 0 ] || stop "F4448_STOCK=1 but the ten-ring module is loaded"; else [ "$PINNED" = 1 ] || stop "the ten-ring module is not loaded (compute_pin): this chain runs on it (F4448_STOCK=1 for the stock smoke)"; fi
[ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
OTHERS=$(systemctl --user list-units --no-legend --plain --state=active "x448*" "x439*" "bc5-za-*" "bc5-zs-*" 2> /dev/null | awk '{print $1}' | grep -v "^x448frs9\." | tr "\n" " ")
[ -z "${OTHERS// /}" ] || stop "other units are active: $OTHERS"
pgrep -x kyty_emulator > /dev/null && stop "an emulator runs"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${F4448_NOFLOOR:-0}" = 1 ] || [ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80 (F4448_NOFLOOR=1 inside a NAS series)"
STEPS=${F4448_STEPS:-$([ "$STOCK" = 1 ] && echo "t3-n" || echo "t3-n t1-n t2-n")}
[ -f "$CE" ] || stop "no environment file $CE (F4448_ENV)"
grep -v "^[[:space:]]*#" "$CE" | grep -qE "BC5_DIRECT_(LAZY|EAGER)_NAMES|SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER" && stop "$CE still has a name list, the library pack or the flip deferral"
case " $STEPS " in *" t1-"* | *" t3-"*) [ -f "$ZAR" ] || stop "no runner $ZAR (F4448_ZA)" ;; esac
case " $STEPS " in *" t2-"*) [ -f "$ZSR" ] || stop "no runner $ZSR for the second title (F4448_ZS)"
    grep -qE "^[[:space:]]*(export[[:space:]]+)?BC5_DIRECT_(LAZY|EAGER)_NAMES=" "$ZSR" && stop "$ZSR itself sets a name list" ;; esac
[ -f "$OENV" ] && [ -f "$OPKG" ] || stop "the files the heap names are read from are not there ($OENV, $OPKG)"
T3DIR=$(cat "$X39/t3-game-dir.txt" 2> /dev/null)
case " $STEPS " in *" t3-"*) [ -d "$T3DIR" ] || stop "no third-title directory ($X39/t3-game-dir.txt)" ;; esac
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), $([ "$BONLY" = 1 ] && echo "build only" || { [ "$STOCK" = 1 ] && echo "the stock module" || echo "the ten-ring module"; }), reuse $REUSE, $FREE GB free, steps: $STEPS"
# ---- 1. the inputs: the shared tree's files as they are, the unit with the one change ----
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the shared tree"
U0=$(m8 "$TREE/src/libs/bc5LleAgc.cpp")
[ "$U0" = "$U0X" ] || stop "the tree unit is $U0, not $U0X (the shared tree after the kitRy swap)"
[ -f "$BT/include/bc5/post_rule.hpp" ] || stop "the export has no include/bc5/post_rule.hpp: not the export after bake 0448a"
[ -f "$X39/d2/box439b3.sh" ] && [ -f "$X39/d2/build0438.py" ] || stop "box439b3.sh or build0438.py of exp 0439 is not in $X39/d2"
rm -rf "$D/new" "$D/be"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp \
         src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/kernel/semaphore.cpp src/kernel/eventQueue.cpp src/kernel/eventFlag.cpp \
         src/libs/audio.cpp src/libs/libNpCppWebApi.cpp src/graphics/presentation/settingsOverlay.cpp \
         src/libs/libVideoDec2.cpp src/libs/videoDec2Decoder.cpp src/libs/controller.cpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp include/bc5/indirect_check.hpp include/bc5/policy.hpp include/bc5/full_state.hpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp include/bc5/post_rule.hpp; do
    [ -f "$BT/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BT/$f" "$D/be/$f" || stop "copy $f"; }
done
for f in src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp include/bc5/indirect_check.hpp include/bc5/policy.hpp include/bc5/full_state.hpp include/bc5/post_rule.hpp; do [ -f "$D/be/$f" ] || stop "the export has no $f"; done
SD0=$(m8 "$D/new/switch_defaults.hpp")
[ "$SD0" = "$SDY" ] || stop "the tree switch_defaults.hpp is $SD0, not $SDY (the shared tree after the kitRy swap)"
V0=$(m8 "$D/new/videoOut.cpp")
[ "$V0" = "$VX" ] || stop "the tree videoOut.cpp is $V0, not $VX (the kitRy swap)"
# bake 0448f's changes: patch 0007 applied to copies of the tree's eight files in a scratch tree (git apply, as the
# series), the six new headers it creates, then the backend's changed and new files from the kit
TP="" # (k): no tree change; the unit and videoOut are the tree's own since the (j) swap
TN="src/bc5/f4p0439.hpp=a3c8251d src/bc5/sr0439b.hpp=f294f3fd src/bc5/sr0439c.hpp=bae0ebee src/bc5/tc0439.hpp=82404073 src/bc5/vf0439.hpp=6f589325"
BC="src/direct.cpp=e8fd65d8=8b628407 src/policy.cpp=4090d4b6=4090d4b6 src/state_stack.cpp=9a6010af=9a6010af include/bc5/direct.hpp=296772c3=cac54b95"
BN="include/bc5/cs0439.hpp=8c77f916 include/bc5/dk0439.hpp=565f3d80 include/bc5/sr0439c.hpp=bae0ebee"
rm -rf "$D/mk"; mkdir -p "$D/mk" || stop mkdir
for p in $TP; do f=${p%%=*}; o=${p#*=}; o=${o%%=*}
    [ "$(m8 "$TREE/$f")" = "$o" ] || stop "the tree's $f is $(m8 "$TREE/$f"), not $o (the shared tree after the kitRy swap)"
    mkdir -p "$D/mk/$(dirname "$f")" && cp "$TREE/$f" "$D/mk/$f" || stop "copy $f"
done
: > "$R/f4-prep.out" # no tree patch
cp "$K4/new/bc5LleAgc.cpp" "$D/new/bc5LleAgc.cpp" || stop "copy the kit's unit" # (l), (r): the unit from the kit
cp "$K4/new/libAmpr.cpp" "$D/new/libAmpr.cpp" || stop "copy the kit's libAmpr.cpp" # (r): sr448
for p in pthread.cpp=6327b09f memory.cpp=fa5f2a1a semaphore.cpp=032ead45 eventFlag.cpp=3399e000 eventQueue.cpp=47645937 runtimeLinker.cpp=764ffcd8; do f=${p%%=*}; [ "$(m8 "$K4/new/$f")" = "${p##*=}" ] && cp "$K4/new/$f" "$D/new/$f" || stop "the kit's new/$f is not ${p##*=}"; done # kitRz: ta448, wt448
for p in $TP; do f=${p%%=*}; [ "$(m8 "$D/mk/$f")" = "${p##*=}" ] || stop "$f after patch 0007 is $(m8 "$D/mk/$f"), not ${p##*=}"; cp "$D/mk/$f" "$D/new/" || stop "copy back $f"; done
for p in $TN; do f=${p%%=*}; [ "$(m8 "$TREE/$f")" = "${p##*=}" ] || stop "the tree's $f is not ${p##*=}"; cp "$TREE/$f" "$D/new/" || stop "copy $f"; done # in the tree since the 0448f swap
for p in $BC; do f=${p%%=*}; o=${p#*=}; o=${o%%=*}
    [ -f "$D/be/$f" ] || { mkdir -p "$D/be/$(dirname "$f")" && cp "$BT/$f" "$D/be/$f"; } || stop "copy the export's $f"
    [ "$(m8 "$D/be/$f")" = "$o" ] || stop "the export's $f is $(m8 "$D/be/$f"), not $o"
    [ "$(m8 "$K4/be-changed/$f")" = "${p##*=}" ] && cp "$K4/be-changed/$f" "$D/be/$f" || stop "be-changed/$f is not ${p##*=}"
done
for p in $BN; do f=${p%%=*}; [ "$(m8 "$K4/be-new/$f")" = "${p##*=}" ] && mkdir -p "$D/be/$(dirname "$f")" && cp "$K4/be-new/$f" "$D/be/$f" || stop "be-new/$f is not ${p##*=}"; done
U1=$(m8 "$D/new/bc5LleAgc.cpp")
[ "$U1" = "$UX" ] || stop "the changed unit is $U1, not $UX"
[ "$(m8 "$D/new/switch_defaults.hpp")" = "$SDY" ] || stop "switch_defaults.hpp changed: this build changes the unit only"
# nothing title-specific left: the heap names are read from the files that carry them today, never from this kit
python3 -I "$X/tfgrep448.py" --names-from "$OENV" "$OPKG" --code "$D"/new/*.cpp "$D"/new/*.hpp "$D"/new/*.h --plain "$CE" --allow AMM,anon > "$R/f4-grep.out" 2>&1
GR=$?
tail -1 "$R/f4-grep.out" | cut -c1-300
[ "$GR" = 0 ] || { grep -a "HIT" "$R/f4-grep.out" | cut -c1-220 | head -20; stop "something title-specific is left: $R/f4-grep.out"; }
[ "$(ls -1 "$D/new" | wc -l)" = 30 ] || stop "the kit's tree files are not 30 ($(ls -1 "$D/new" | wc -l))"
cp "$X39/d2/box439b3.sh" "$D/boxf4448.sh" && cp "$X39/d2/build0438.py" "$D/" || stop "copy the build script"
python3 -I "$X/fixbox448c.py" "$D/boxf4448.sh" >> "$R/f4-prep.out" 2>&1 || { tail -3 "$R/f4-prep.out"; stop "fixbox448c.py"; }
[ "$(diff "$X39/d2/box439b3.sh" "$D/boxf4448.sh" | grep -c "^>")" = 2 ] && bash -n "$D/boxf4448.sh" || stop "the copy of the build script does not differ from the original in exactly two lines"
say "prep: unit $U0 -> $U1 (expected $U0X -> $UX): bake (r): the unit and libAmpr.cpp from the kit (fz448, mg448, pl448r1, sr448, th448, rs448); every other file the tree's or the export's own"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
PN=$E/normal/kyty_emulator; PL=$E/lean/kyty_emulator
# ---- 2. the build, or an existing build of the same unit ----
if [ "$REUSE" = 1 ] && [ -x "$PN" ] && [ -x "$PL" ] && [ "$(m8 "$E/src/kyty/src/libs/bc5LleAgc.cpp")" = "$U1" ] && [ "$(m8 "$E/src/kyty/src/libs/libVideoDec2.cpp")" = a315ac6d ] && [ "$(m8 "$E/src/kyty/src/bc5/switch_defaults.hpp")" = "$(m8 "$D/new/switch_defaults.hpp")" ]; then
    say "build: reused (lean $(m8 "$PL"), normal $(m8 "$PN"))"
else
    : "${BASE_PINS:?the shared state now (the shared function of box439b3.sh prints it)}"
    ( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" B2_HOST=1 EXTRA_GAINED="BC5_0448_CS_WCHAN BC5_0448_GATE_PINNED BC5_0448_EXIT_QUEUED_DRAIN BC5_0450_WRITER_FIRST BC5_0450_PART_GUARD BC5_0450_MUTEX_FIFO BC5_0450_FLEX_KEEP BC5_0450_RING_DEPS BC5_0450_GIVEUP_COUNT BC5_0450_ARGS_COPY BC5_0448_EVF_SETTIME BC5_0448_SEMA_HEAD BC5_0448_FLEX_LOG BC5_0448_XQ_PRESET BC5_0448_WALK_RAW BC5_0448_TITLE_ASSERT BC5_0448_WAIT_TRACE BC5_0448_SUBMIT_GATE BC5_0448_SLOT_TRACE BC5_0448_EXIT_QUEUED BC5_0448_EXIT_REAP BC5_0448_VA_SAME BC5_0448_VA_CATCH BC5_0448_FC_CATCH BC5_0448_LC_CATCH BC5_0448_IB_INPLACE BC5_0448_PM4_PASS BC5_0448_REL_L2 BC5_0448_PF BC5_0448_ZW_RANGE BC5_0448_LOST_WRITES BC5_0448_FLIP_STALE BC5_0448_FLIP_CLAIM BC5_0448_FLIP_HEAD BC5_0448_NO_BOUNDS BC5_0448_FLIP_WAIT BC5_0448_EOP_ORDER BC5_0448_INFLIGHT_CAP BC5_0448_PL_REAP BC5_0448_SHORT_READ BC5_0448_FORCE_COVERED BC5_0448_MERGE_BUSY BC5_0448_CQ_ONE BC5_0448_EXIT_LADDER BC5_0448_FLIP_LABEL_BOUND BC5_0448_PRESENT_POLL BC5_0448_XQ_WRITER BC5_0448_PL_NOSHARE BC5_0448_PL_QUEUE BC5_0448_CYCLE_RELEASE BC5_0448_PRT_SWEEP BC5_0439_ACB_KEEP_Q BC5_0439_BLACK_CATCH BC5_0439_CC_CENSUS BC5_0439_CC_GUARDED BC5_0439_CHAIN_WRITERS BC5_0439_COND_POP_NOP BC5_0439_CS_COUNT BC5_0439_DCA_WAIT BC5_0439_DCB_KEEP BC5_0439_DCB_TAIL_SPLIT BC5_0439_DCC_RESOLVE BC5_0439_DCC_UNCOMPRESSED BC5_0439_DC_ASYNC BC5_0439_DI_DUMP BC5_0439_DT_DEPTH BC5_0439_DT_GW BC5_0439_DT_GW_AT BC5_0439_DT_GW_BUDGET BC5_0439_DT_GW_EPOCH BC5_0439_DT_GW_SYNC BC5_0439_DT_IMAGES BC5_0439_DT_LOG BC5_0439_DT_MAPS BC5_0439_DT_SET BC5_0439_DT_STRICT BC5_0439_DT_TGT BC5_0439_EOP_FLIP BC5_0439_EXIT_GPU_LADDER BC5_0439_F4_OFF BC5_0439_F4_PIECES BC5_0439_FLIP_WAIT_MS BC5_0439_FLIP_WAIT_PENDING BC5_0439_FL_CATCH BC5_0439_FN_RECORD BC5_0439_FO_CATCH BC5_0439_FO_RETRY BC5_0439_FRAME_DUMP BC5_0439_GV_CENSUS BC5_0439_K1R_FORCED BC5_0439_LABEL_POLL BC5_0439_LABEL_POLL_OUT BC5_0439_LABEL_UC BC5_0439_MG_CENSUS BC5_0439_MLOCK_IMPORTS BC5_0439_MTYPE BC5_0439_NO_MERGE BC5_0439_PASS_AT BC5_0439_PASS_CBLOG BC5_0439_PASS_CBLOG_PIECES BC5_0439_PASS_DCC_ONLY BC5_0439_PASS_DUMP BC5_0439_PASS_MB BC5_0439_PASS_MEC BC5_0439_PASS_NORAW BC5_0439_PASS_STRIDE BC5_0439_PASS_WINDOW BC5_0439_PIECE_HOLD BC5_0439_PIECE_STATE_STACK BC5_0439_PIECE_WAITS BC5_0439_PL_FORCE BC5_0439_PROMOTE BC5_0439_PR_RUN BC5_0439_PUSH_NO_CLEAR BC5_0439_RB_ARM BC5_0439_RB_FROM BC5_0439_RB_TRIGGER BC5_0439_REGTAB_AT BC5_0439_REGTAB_DUMP BC5_0439_REGTAB_MIN_DW BC5_0439_REL_DST_MEM BC5_0439_REL_MEM BC5_0439_REL_POL BC5_0439_REPLAY_HOST_ONLY BC5_0439_REPLAY_OBSERVE BC5_0439_RING_BIND BC5_0439_RING_FREE BC5_0439_RR_RECORD BC5_0439_RR_WATCH BC5_0439_SERIAL BC5_0439_SH BC5_0439_SH_DUMP_AT BC5_0439_SH_TEST BC5_0439_SOFT_HOLD BC5_0439_SOFT_LINES BC5_0439_SOFT_WAIT_MS BC5_0439_TL BC5_0439_TS_KEEP BC5_0439_UMR_MAX BC5_0439_VA_COALESCE BC5_0439_VA_DEFER BC5_0439_VA_LOG BC5_0439_VA_RESIDE BC5_0439_VD2_DUMP BC5_0439_VD2_DUMP_DIR BC5_0439_WL_TABLE BC5_0439_XH_CALLS BC5_0439_XH_FLIP BC5_0439_XQ_ACB BC5_0439_XQ_CENSUS BC5_0439_XQ_GFX BC5_0439_XQ_HOLD_Q BC5_0439_XQ_HOST BC5_0439_XQ_PROOF BC5_0439_XQ_RING BC5_0439_XQ_RING_SKIP BC5_0439_XQ_WD BC5_0439_XW_CONTINUE BC5_0443_PIN BC5_DIRECT_CROSS_RING_WAITS BC5_DIRECT_DMA_SYNC_LABEL BC5_DIRECT_DMA_SYNC_MEC BC5_DIRECT_GC_HS_OFFCHIP BC5_DIRECT_GC_TF_RING BC5_DIRECT_GPU_CHECK_PRODUCT BC5_DIRECT_HOST_INDIRECT BC5_DIRECT_IB_CHAIN BC5_DIRECT_IB_CHAIN_FLAT BC5_DIRECT_RING_DEPS BC5_DIRECT_SHADOW_LABELS BC5_DIRECT_SOFT_WAIT_MS KYTY_BC5_0439_PAD_TIME KYTY_BC5_0439_PAD_TOUCH KYTY_BC5_APR_RESULT_ORDER KYTY_BC5_AT9_DMC KYTY_BC5_SAVEDATA_DIR KYTY_BC5_VD2_FILL KYTY_BC5_VD2_SIZES" \
        EXTRA_KY="src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/kernel/semaphore.cpp src/kernel/eventQueue.cpp src/kernel/eventFlag.cpp src/libs/audio.cpp src/libs/libNpCppWebApi.cpp src/graphics/presentation/settingsOverlay.cpp src/libs/libVideoDec2.cpp src/libs/videoDec2Decoder.cpp src/libs/controller.cpp" \
        EXTRA_HDR="post_rule.hpp indirect_check.hpp policy.hpp full_state.hpp" \
        UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp" E_DIR="$E" bash "$D/boxf4448.sh" ) > "$R/f4-build.out" 2>&1 \
        || { grep -a 'STOP\|error:' "$R/f4-build.out" | head -12; stop "build: $R/f4-build.out"; }
    grep -a 'words \|^private\|shared after' "$R/f4-build.out" | cut -c1-400
    grep -aq 'shared after: .*unchanged' "$R/f4-build.out" || stop "the shared state changed during the build"
    for v in normal lean; do
        GOT=$(grep -a "^$v [0-9a-f]*: words " "$R/f4-build.out" | tail -1 | sed -n 's/.*+\[\(.*\)\] -\[\(.*\)\]$/\1|\2/p')
        [ -z "${GOT#*|}" ] || stop "the $v build lost a word: [${GOT#*|}]"
        say "build: $v gained [${GOT%%|*}]"
    done
    [ -x "$PN" ] && [ -x "$PL" ] || stop "no private binaries in $E"
fi
say "build: lean $(m8 "$PL"), normal $(m8 "$PN"), archive $(grep -a "^private normal" "$R/f4-build.out" 2> /dev/null | tail -1 | sed "s/.*archive //")"
for w in BC5_0443_PIN BC5_0439_XQ_GFX BC5_0439_REPLAY_HOST_ONLY KYTY_BC5_VD2_SIZES; do
    [ "$(strings -a "$PL" | grep -cx "$w")" -ge 1 ] && [ "$(strings -a "$PN" | grep -cx "$w")" -ge 1 ] || stop "a binary does not hold $w"
done
[ "$(strings -a "$PL" | grep -cE '^BC5_DIRECT_(LAZY|EAGER)_NAMES$')" = 0 ] && [ "$(strings -a "$PN" | grep -cE '^BC5_DIRECT_(LAZY|EAGER)_NAMES$')" = 0 ] || stop "a binary still holds a name-list word"
# ---- 3. the backend's unit tests (the export's own files: nothing of the backend is changed) ----
TC=$HOME/bc5-toolchain; T=$X/d/betest-f4; TESTS="not run"
if [ "${F4448_SKIP_TESTS:-0}" = 1 ]; then TESTS="left out (F4448_SKIP_TESTS=1)"
elif [ ! -r "$TC/env.sh" ]; then TESTS="NOT RUN: no $TC/env.sh (the host toolchain)"
elif ! rm -rf "$T" || ! cp -a "$BT" "$T" || ! cp -a "$D/be/." "$T/"; then TESTS="NOT RUN: the copy of the backend export (with bake 0448f's backend files over it) failed"
else
    rm -rf "$T/build"
    ( set +u; . "$TC/env.sh"
      command -v cmake > /dev/null || exit 4
      cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || exit 2
      nice -n 19 cmake --build "$T/build" --target bc5_backend_tests > "$T/build.out" 2>&1 || exit 3
      "$T/build/bc5_backend_tests" > "$T/tests.out" 2>&1 ) > "$R/f4-betest.out" 2>&1
    rc=$?
    case $rc in
        0) TESTS="PASSED: $(tail -1 "$T/tests.out" | cut -c1-120)" ;;
        2) TESTS="NOT RUN: configure failed ($(tail -1 "$T/configure.out" | cut -c1-120))" ;;
        3) TESTS="NOT RUN: the test build failed ($(grep -a 'error' "$T/build.out" | head -1 | cut -c1-160))" ;;
        4) TESTS="NOT RUN: no cmake after sourcing $TC/env.sh" ;;
        *) TESTS="FAILED (exit $rc): $(tail -2 "$T/tests.out" 2> /dev/null | tr '\n' ' ' | cut -c1-200)" ;;
    esac
fi
say "backend tests: $TESTS"
[ "$BONLY" = 1 ] && { say "B1 done (F4448_BUILD_ONLY=1): normal $(m8 "$PN"), lean $(m8 "$PL"), archive $(grep -a "^private normal" "$R/f4-build.out" 2> /dev/null | tail -1 | sed "s/.*archive //"); no run"; exit 0; }
# ---- 4. the smokes: each run with exactly its step's words ----
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); } # the runners name a run by the minute
STAMP=$D/run.stamp
: > "$ST"
step() { # <step> <words> <command ...>: one runner call (a lean run, then a normal one)
    local id=$1 w=$2 f0 g0 out why="" lf le plog lean
    shift 2
    out=$R/f4-run-$id.out
    own_minute; f0=$(nf); g0=$(gk); : > "$STAMP"; sleep 1
    say "step $id: words [$w]"
    memline "$id-before" >> "$M"
    rm -f "$D/floor.hit"
    ( while :; do sleep 5; if grep -aq '^== ' "$out" 2> /dev/null; then memline "$id-n" >> "$M"; else memline "$id-l" >> "$M"; fi
          av=$(awk '/^MemAvailable:/{print $2}' "${F4448_MEMINFO:-/proc/meminfo}" 2> /dev/null) # F4448_MEMINFO: a stand-in file, for the test of this floor
          if [ -n "$av" ] && [ "$av" -lt "$FLOOR" ] && pgrep '^kyty_emulator' > /dev/null; then # the memory floor: end the run before the kernel does
              echo "$(date '+%T') MemAvailable $av kB under $FLOOR" >> "$D/floor.hit"; pkill -TERM '^kyty_emulator'
          fi
      done ) & SP=$!
    "$@" > "$out" 2>&1
    kill "$SP" 2> /dev/null; wait "$SP" 2> /dev/null; SP=""
    grep -a '^== \|flips/s\|too few' "$out" | cut -c1-330
    [ "$(gk)" = "$g0" ] || why="$why a GPU kernel line;"
    [ -s "$D/floor.hit" ] && why="$why THE MEMORY FLOOR ended a run ($(tr '\n' ';' < "$D/floor.hit" | cut -c1-200));"
    # each run of the step must have been started with the one settings file: its record names it, and the header its
    # launcher wrote (the settings it read) holds none of the four words; a run without that proof is not clean
    local rd nrd=0 lg
    for rd in "$X39"/runs/za-*/ "$X39"/zs114/runs/zs-*/; do
        [ -d "$rd" ] && [ "$rd" -nt "$STAMP" ] || continue
        nrd=$((nrd + 1))
        if [ -f "$rd/meta.txt" ]; then grep -aqF "BC5_RUN_ENV=$CE" "$rd/meta.txt" || why="$why the record of $(basename "$rd") does not name BC5_RUN_ENV=$CE;"; fi
        for lg in "$rd"play.log "$rd"play-pkg.log "$rd"play-pkg-lean.log; do
            [ -f "$lg" ] || continue
            sed -n 1,40p "$lg" | grep -aqE "^(BC5_DIRECT_(LAZY|EAGER)_NAMES|SHADPS4_SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER)=" && why="$why the launcher of $(basename "$rd") read a settings file with a name list, the library pack or the flip deferral;"
        done
    done
    [ "$nrd" -ge 1 ] || why="$why no run directory of this step was found to prove its settings file;"
    say "step $id: settings file checked in $nrd run director$([ "$nrd" = 1 ] && echo y || echo ies) (the record names $CE; no title-specific word in the launcher's header)"
    [ "$(nf)" = "$f0" ] || why="$why a fault record $(ls -1t "$FAULTS" | head -1);"
    [ "$(grep -ac '^== ' "$out")" = 2 ] || why="$why not two run lines;"
    grep -a "^== " "$out" | grep -qv "exit 0" && why="$why a run that did not end with exit 0;"
    # the lean run: the frame log must have its line; the normal run: the fps counter against the run's end
    lean=$(grep -a 'flips/s' "$out" | grep -o 'flips/s [0-9.]*' | head -1)
    [ -n "$lean" ] || why="$why the lean run has no frame line (it stopped presenting, or too few frames);"
    grep -aq 'too few' "$out" && why="$why too few frames in a run;"
    plog=$(for c in $(ls -t "$X39"/zs114/runs/zs-NW*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/za-NW*/play.log 2> /dev/null | head -1); do [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -aq -m1 "fps counter: t " "$c" && { echo "$c"; break; }; done)
    lf=$(grep -a "fps counter: t " "$plog" 2> /dev/null | tail -1 | sed "s/.*fps counter: t \([0-9]*\).*/\1/")
    le=$(grep -a "audio trace: t " "$plog" 2> /dev/null | tail -1 | sed "s/.*audio trace: t \([0-9]*\).*/\1/")
    [ -n "$le" ] || le=$(grep -a "^== NW" "$out" | head -1 | sed -n "s/.*ended at \([0-9]*\) s.*/\1/p")
    if [ -z "$lf" ]; then # a title whose play log has no fps counter line (the third): the capture's frame lines say how far it presented
        cap=$(ls -dt "$HOME"/bc5-data/captures/play-*/ 2> /dev/null | while read -r c; do [ -f "$c/gc/direct.log" ] && [ "$c/gc/direct.log" -nt "$STAMP" ] && { echo "${c%/}"; break; }; done)
        lf=$(grep -a "^frame profile: t " "$cap/gc/direct.log" 2> /dev/null | tail -1 | sed "s/^frame profile: t \([0-9]*\).*/\1/")
        le=$(grep -a "^== NW" "$out" | head -1 | sed -n "s/.*ended at \([0-9]*\) s.*/\1/p")
        [ -n "$lf" ] && say "step $id: no fps counter line in the play log; the capture's frame lines are read instead ($cap)"
    fi
    if [ -z "$lf" ]; then why="$why the normal run has neither an fps counter line nor a capture with frame lines;"
    elif [ -n "$le" ] && [ $((le - lf)) -gt 30 ]; then why="$why the normal run FROZE at t=$lf s of $le s;"; fi
    # the second title: the normal run's frame rate in the 60 s after the keys (the load), second by second, so that
    # load-time gaps (exp 0412 section 102, exp 0421) show: the name that hid them is gone from the build
    if [ "${id%%-*}" = t2 ] && [ -n "$plog" ]; then
        say "step $id: normal, t 70 to 130 s (the 60 s after the keys): $(sed -n 's/.*fps counter: t \([0-9.]*\) s: \([0-9]*\) flips in \([0-9.]*\) s.*/\1 \2 \3/p' "$plog" | awk '$1>=70 && $1<130{n++; f+=$2; s+=$3; if(m==""||$2<m)m=$2; if($2==0)z++; if($3>g)g=$3} END{if(n==0) print "no fps counter line in that span"; else printf "%d counter lines, %.1f flips/s over them, the slowest line %d flips, lines with 0 flips %d, the longest counter interval %.2f s", n, f/s, m, z+0, g}')"
    fi
    # from the normal run: the presenter's lines for a compressed surface that is not plain by its latest state
    nlog=$(for rd in "$X39"/runs/za-NW*/ "$X39"/zs114/runs/zs-NW*/; do [ -d "$rd" ] && [ "$rd" -nt "$STAMP" ] && for lg in "$rd"play.log "$rd"play-pkg.log; do [ -f "$lg" ] && echo "$lg"; done; done | head -1)
    say "step $id: normal: tr448f and p443 lines $(cl 'tag tr448f\|tag p443' "$nlog"):"
    grep -a 'tag tr448f\|tag p443' "$nlog" 2> /dev/null | head -3 | cut -c1-420
    grep -a "TextureCache" "$nlog" 2> /dev/null | tail -1 | cut -c1-200
    say "step $id: lean $lean; normal presenting to t=${lf:-?} s of ${le:-?} s; faults $f0 -> $(nf); GPU lines $g0 -> $(gk); OOM lines $(oom)"
    say "step $id: memory pressure during the lean run: $(pr "$id-l"); during the normal run: $(pr "$id-n")"
    say "step $id: memory in MiB (lowest MemAvailable | highest gtt_used | highest Shmem): the lean run $(mm "$id-l"); the normal run $(mm "$id-n")"
    echo "$id-l | ${lean#flips/s } | $(mm "$id-l") | ${why:-clean}" >> "$ST"
    echo "$id-n | ${lf:-?}/${le:-?} | $(mm "$id-n") | ${why:-clean}" >> "$ST"
    [ -z "$why" ] || stop "step $id is NOT clean:$why ($out)"
}
SH=""
shooter() { # the third title's step: screenshots at fixed times after each emulator start (the lean run, then the normal one)
    local p n=0 t0 o s e f wl
    while :; do
        p=""; until p=$(pgrep -o '^kyty_emulator'); do [ -f "$D/shots.stop" ] && return 0; sleep 0.5; done
        n=$((n + 1)); t0=$(date +%s); o=$HOME/bc5-data/priv/f4448/$(date +%H%M%S)-run$n; mkdir -p "$o" && chmod 700 "$HOME/bc5-data/priv/f4448" "$o"
        for s in 20 40 60 75 90 105 120 140 160 180 200 220; do
            while [ $(( $(date +%s) - t0 )) -lt "$s" ]; do kill -0 "$p" 2> /dev/null || break 2; sleep 0.5; done
            e=$(( $(date +%s) - t0 )); f=$o/t$(printf %03d "$e").png
            wl=$(ls -1 "/run/user/$(id -u)/" 2> /dev/null | grep -m1 -E '^wayland-[0-9]+$')
            env XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY="${wl:-wayland-0}" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus" timeout 10 spectacle -b -n -f -o "$f" > /dev/null 2>&1 \
                && echo "$(date +%T) run$n t$e $f" >> "$D/shots.list" || echo "$(date +%T) run$n t$e TIMED OUT" >> "$D/shots.list"
        done
        while kill -0 "$p" 2> /dev/null; do sleep 1; done
    done
}
if [ "$PINNED" = 1 ]; then # the runners refuse the ten-ring module (their stock series): private copies without that one line
    for v in ZAR ZSR; do
        eval "src=\$$v"; [ -f "$src" ] || continue
        dst=$D/$(basename "$src" .sh)-pinned.sh
        grep -v '^\[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 \] && { echo "z[as]: the pinned module: this series is for stock"; exit 1; }$' "$src" > "$dst"
        r=$(diff "$src" "$dst" | grep -c '^<'); [ "$r" -le 1 ] && [ "$(diff "$src" "$dst" | grep -c '^>')" = 0 ] && bash -n "$dst" || stop "the copy of $src differs from it in more than the module refusal"
        say "runner $src: $r refusal line(s) taken out"
        eval "$v=\$dst"
    done
    say "the runners on the ten-ring module: $ZAR, $ZSR (each its original without the module refusal)"
fi
for id in $STEPS; do
    t=${id%%-*}; a=${id#*-}
    case $a in n) w="" ;; *) stop "unknown step $id (n: no word, the build's defaults decide)" ;; esac
    case $t in
        t1) step "$id" "$w" env ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="BC5_RUN_ENV=$CE${w:+ $w}" bash "$ZAR" f4448 "SW NW" ;;
        t2) step "$id" "$w" env ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="BC5_RUN_ENV=$CE${w:+ $w}" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
                bash "$ZSR" f4448 SW NW ;;
        t3) rm -f "$D/shots.stop"; : > "$D/shots.list"; shooter & SH=$!
            step "$id" "$w" env ZA_NOKEYS=1 ZA_SECS=180 ZA_PLAIN=1 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-p/$(basename "$T3DIR")" \
                ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="BC5_RUN_ENV=$CE${w:+ $w}" bash "$ZAR" f4448 "SW NW"
            touch "$D/shots.stop"; wait "$SH" 2> /dev/null; SH=""
            say "step $id: screenshots: $(grep -c png "$D/shots.list") taken, $(grep -c 'TIMED OUT' "$D/shots.list") timed out ($D/shots.list)" ;;
        *) stop "unknown step $id" ;;
    esac
done
# ---- 5. the acceptance table ----
say "runs: run (<step>-l the lean run, <step>-n the normal run) | lean: flips/s, normal: presenting to / of s | lowest MemAvailable MiB | highest gtt_used MiB | highest Shmem MiB | the step's verdict"
cat "$ST"
say "the candidate of bake (r) ($([ "$STOCK" = 1 ] && echo "the stock smoke" || echo "on the ten-ring module")): normal $(m8 "$PN"), lean $(m8 "$PL"), archive $(grep -a "^private normal" "$R/f4-build.out" 2> /dev/null | tail -1 | sed "s/.*archive //") in $E (pins0448frs9.inc: NEW_N, NEW_L, NEW_A); the third title's shots under ~/bc5-data/priv/f4448/"
say "end; GPU lines $(gk); faults $(nf); the runs' outputs $R/f4-run-<step>.out, the memory lines $M, the table $ST"
