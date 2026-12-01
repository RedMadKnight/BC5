#!/usr/bin/env bash
# VERSION 17 (2026-12-01): v16 with kit/mkun448.py on top (the unit only; lean and normal): a third value for
# BC5_DIRECT_EAGER_GPU_WRITE, "unnamed": only a GPU-writable view the title gave no name is imported at its map
# (kit/THIRD-TITLE-SHARED.md). Unset, 0 and 1 behave as before; no word is gained. A run of this chain gets the word
# only with DE448_EAGER=<1|unnamed>. For the third title the chain gives the test kit words (T3W) unless E448_T3W is
# set, also to nothing: E448_T3W= DE448_EAGER=unnamed runs it with that one fix word. The census words of the normal
# build are still set by the chain; a run with no other word at all is made on the built binaries by the queue.
# Everything else is v16.
# VERSION 16 (2026-11-30): v15 with census/mkfl448.py on top (the unit only, normal build only, counts only).
# - BC5_0448_FLIPLABEL=1, set in every run: the order of events on each flip label (the arm by the soft CP, the
#   flip accepted, the flip done, the waiter finding the label set). Lines "[fl448]" go to the play log; the last
#   sum and the first three cases are printed per run, all of them kept in raw-de/fl-<title>.lines.zst.
# - The "[hl448] ahead" lines also say how the replayed buffer was posted.
# Everything else is v15.
# VERSION 15 (2026-11-30): v14b with census/mkhq448.py on top (the unit only).
# - The COMPARE form of the held graphics queue (kit/HOLD-QUEUE-DESIGN.md): with DE448_HOLD_COMPARE=1 a run gets
#   BC5_DIRECT_HOLD_QUEUE=compare (normal build only). The path of today decides everything; per unmet cross-queue
#   wait of the game thread a line says when the three tests of the design would have held; after a give-up the
#   buffers and indirect draws the thread hands over until the label is met are counted. Lines "[hq448]".
# - BC5_DIRECT_DCB_WAIT_MS (lean and normal), the game thread wait bound as a run word again, 8 ms unless set: a
#   run gets it only with DE448_DCB_WAIT_MS=<ms>. It changes what the thread does at a wait; a test lever.
# - The "[hl448] ahead" lines name the buffer the soft CP replays and its GPU marks.
# Everything else is v14b.
# VERSION 14b (2026-11-30): v14 with three corrections of the chain itself.
# 1. The start-declarations census (BC5_0448_DECL, BC5_0448_REFS) is OFF in the runs unless DE448_DECL=1. Its
#    summary, 100 s after the first sync, walks every mapping inside a sync of the direct pool; on the second title
#    it never ended and the title stood still from about 100 s to the end of every census run since v7. The other
#    censuses do not need it.
# 2. The lines "gpu check" and "context control" read the capture of the run itself (the newest capture whose
#    direct log is newer than the run stamp), not the one named in last-play-capture, which only the first title
#    launcher writes. "gpu check" prints the last "dispatches checked by the CP" line.
# 3. "context control" prints the last line of a count in the backend (census/mkcc448.py, direct.cpp only; it runs
#    when BC5_0439_PASS_CONTEXT_CONTROL is in the run at all, 0 or 1): the old line counted journal lines that the
#    quiet journal does not write.
# VERSION 14 (2026-11-30): v13 with the indirect draw argument journal of experiment 0381 extended
# (census/mkda448.py, the backend direct.cpp only; CPU reads, no packet added or changed): with the journal word at
# 2 the MULTI forms are read too, every draw flagged after its job is printed with its time, and each summary gets a
# second line with the draws over the limits of the check. With the word at 1 the journal is as before. A run gets
# BC5_DIRECT_DRAW_ARGS_JOURNAL=2 only with DE448_DRAW_JOURNAL=1; its last two summary lines and the count of lines
# of draws flagged after their job are printed per run, the lines kept in raw-de/da-<title>.lines.zst.
# Everything else is v13.
# VERSION 13 (2026-11-30): v12 with the base-type census on top (census/mkbt448.py, the unit only, normal build
# only): a count of the shader type of SET_BASE index 1 against the type of the indirect draws and dispatches that
# use it. It reads only and changes no stream. Its word BC5_0448_BASETYPE is set in every run of this chain; the
# last "[bt448] sum" line is printed per run, whole. Everything else is v12.
# VERSION 12 (2026-11-30): v11b with the flip wait on top (kit/mkfw448.py, the unit only): a top-level flip-label
# wait waits for the flip itself, deferred or not. Its switch, BC5_DIRECT_FLIP_WAIT_EVENT, is read in lean and
# normal and OFF unless set: both builds gain that word; a run gets it only with DE448_FLIP_WAIT=<bound in ms, or 1
# for 2000>. With it on the normal build prints "[fw448] sum" lines; the last one is printed per run.
# Everything else is v11b.
# VERSION 11b (2026-11-30): v11 with DE448_WORDS: further emulator words for the runs, given as they are (for a
# switch the builds already read, such as the pass of the title's CONTEXT_CONTROL). Each run also prints how many
# submit lines of its journal count a rewritten CONTEXT_CONTROL. Nothing else changes; the build is v11's.
# VERSION 11 (2026-11-30): v10 with the indexed uconfig replay on top (kit/mkui448.py: the backend's full_state.cpp
# and header, its test, and the unit). The fix has its own switch, BC5_DIRECT_UCONFIG_INDEXED, read in lean and
# normal and OFF unless set: both builds gain that word; a run gets it only with DE448_UCONFIG_INDEXED=1. The
# normal build also gains the census word BC5_0448_UCFORM (set in every run of this chain): lines "[uc448] sum",
# the last one printed per run. Everything else is v10.
# VERSION 10 (2026-11-30): v9 with the carried-base fix on top (kit/mkcb448.py: the backend's indirect_check.cpp and
# its header, policy.hpp, direct.cpp, the backend test, and the unit). The fix has its own switch,
# BC5_DIRECT_CARRIED_BASE, read in lean and normal and OFF unless set: both builds gain that word. A run gets it
# only with DE448_CARRIED_BASE=1. Every backend unit that includes the changed policy.hpp is compiled from be/
# (fixbox448c.py: two lines of the build script's copy instead of one). After the build the backend's unit tests
# run with the changed files (a verdict line of their own, as in chain0448a.sh). Each run also prints the last
# "gpu check:" line of its journal. Everything else is v9.
# VERSION 9 (2026-11-30): v8 with the census of the labels the host writes on top (mkhl448.py, no new unit, a word
# of its own, BC5_0448_HOSTLABELS=1, set in every run of this chain). Each run also gets raw-de/hl-<title>.txt
# (hlsum448.py) and hl-<title>.lines.zst. Everything else is v8.
# VERSION 8 (2026-11-30): v7 with the census of the compute queues' registers on top (mkcq448.py, no new unit, a
# word of its own, BC5_0448_CQREGS=1, set in every run of this chain). Each run also gets raw-de/cq-<title>.txt
# (cqsum448.py) and cq-<title>.lines.zst; when the lines of the other title's run are there (raw-de of an earlier
# run of this chain, given as CQ448_OTHER=<file of "[cq448]" lines, plain or .zst>), the comparison is appended.
# The candidate rule of v7 is still in the build and stays off: DE448_LATCH is not read by this version.
# Everything else is v7.
# VERSION 7 (2026-11-30): v6 with the gate census and the candidate rule on top (mkgs448.py, no new unit). The census
# comes with the same word BC5_0448_WRITERS=1: the acb gate's holds, the end of each job that wrote a watched label,
# the "latch" cases, and the write watch's stores every 5 s (the arms). The candidate rule has its own word,
# BC5_0448_GATE_LATCH=1, and is OFF unless DE448_LATCH=1 is given to this chain: one build serves the runs with the
# rule off and on (E448_REUSE=1 for every run after the first). Each run also gets raw-de/gq-<title>.txt
# (gwseq448.py: the cycles of each waited label, with the arms). Everything else is v6.
# VERSION 6 (2026-11-30): 5c with the writers census on top (mkgw448.py, a fifth word BC5_0448_WRITERS=1, no new
# unit): every packet of a submitted buffer or piece that writes, or waits on, memory in a page holding a waited
# label, whether the filter let it run and whether the host registered it. Step 1 of kit/GATE-OPENER.md: the 5c run
# showed the title arming the gate labels from its CPU and no CPU store releasing them. Each run also gets
# raw-de/gw-<title>.txt (gwsum448.py). Everything else is 5c: the same base, the same units, the same route.
# VERSION 5c (2026-11-29): 5b stopped at the build on the box: the normal binary gained three words cut 1 had
# removed. The shared build DIRECTORIES were not rebuilt at the swap (only the binaries were replaced), so their
# objects of the units the bake changed are older than the tree; a private build links every unit it does not
# compile itself from there. The chain now compiles every unit the bake changed that exp 0439's script does not
# already compile: audio.cpp, libNpCppWebApi.cpp, settingsOverlay.cpp (BAKE_KY; unpatched, from the tree). And it
# checks that the normal build gained exactly the census words and lost none.
# VERSION 5b (2026-11-29): v5 on the shared tree after bake 0448a (parts a t p, swapped 2026-11-29 06:28): the tree
# unit must be 49237a33, nothing else. The patchers are the same files (they find their places in that unit too). The
# unit includes bc5/post_rule.hpp since the bake: the copy of the build script gets that header copied to both
# include places of the private tree (fixbox448b.py, still one changed line; EXTRA_HDR), as the bake build did.
# VERSION 5 (2026-11-29): v4 with the write watch of waited labels on top (mkwp448.py, a fourth word
# BC5_0448_WATCH=1, hostException.cpp as one more unit): which thread stores to a label a buffer waits on. Made for
# the second title's unserved wait (kit/CUT-W.md); the default is that title alone, 480 s on its usual route, the
# normal build, so the journal is written. Each run also gets raw-de/wp-<title>.txt (wpsum448.py).
# VERSION 4 (2026-11-29): the census writes its lines to its own file per run (BC5_0448_OUT=raw-de/de-<title>.census)
# and no longer to the play log: in v3 the second title's log held census lines only for the first 72 s of 480, and
# the 120-s summary was missing on two titles. The summary now comes every 100 s on the census's own clock; every
# map call keeps its line to the end of the run; a third word, BC5_0448_REFS=1, adds the buffers a stage names by
# stage (the compute-evidence count of DECL-RESULTS.md, section 6). The play logs are searched only as a fallback.
# VERSION 3 (2026-11-29): v2 stopped at the build: exp 0439's script had no directory for an extra unit outside its
# standard ones (src/loader). The chain now changes one line of its own COPY of that script (fixbox448.py: a mkdir -p
# before the copy) and checks, after the build, that each extra unit was compiled from the private tree.
# BC5 exp 0448 (tags de448, wt448): VERSION 2 of dechain448.sh: the same unit with the waits census (mkwt448.py,
# BC5_0448_WAITS=1) applied on top and switched on in the same runs; the second title runs 480 s on its usual route.
# Each run also gets raw-de/wt-<title>.txt (wtsum448.py) and wt-<title>.lines.zst. The rest is version 1:
# BC5 exp 0448 (tag de448): the start-declarations census as one box-side unit: a private normal build of the shared
# tree with mkde448.py, one normal run per title with BC5_0448_DECL=1, each run summed by desum448.py.
# Nothing shared is written; everything is under ~/bc5-work/exp0448 (de, d/privde448, raw-de) and the runners' own run
# directories. The census is in the normal build only (every line of it is under #ifndef BC5_LEAN) and is off unless
# the word is set; nothing in it is keyed to a title. Steps:
#   1. the inputs: the files exp 0439's build script builds, from the tree (the unit must be b479b513, the live tree,
#      or 6c191c41, the tree after bake 0448a's swap), plus memory.cpp and runtimeLinker.cpp; mkde448.py applied to the
#      four files it changes; exp 0439's box439b3.sh as an unchanged copy
#   2. the build into d/privde448 (the script builds normal and lean; lean is not run). The only word gained:
#      BC5_0448_DECL, in the normal build. E448_REUSE=1: no rebuild when the private directory holds this unit.
#   3. the runs, normal build only, on stock, one per title: the first title's route, the third title in Performance
#      and in Ray Tracing with the kit's stock words (180 s each), the second title's route from its NAS package
#      (480 s, RT on as its save copy has it). DE448_TITLES (default "first third-p third-r second") picks them.
#   4. per run: the "[de448]" lines of its play log kept as raw-de/de-<title>.lines.zst and summed into
#      raw-de/de-<title>.txt. What leaves the box in them: names of imported system functions, names the title gives
#      its memory ranges, sizes, counts and flag words; no code bytes, no disassembly.
# A GPU kernel line ends the unit (R55). No fps is read from this build. The 80 GB floor is checked once, at the
# start, for the build; the second title's run from the NAS is last and is not held to it (DE448_NOFLOOR=1 skips the
# check when the unit starts inside a NAS series).
# Run: systemd-run --user --unit=x448de --collect -p RuntimeMaxSec=6000 --working-directory=$HOME/bc5-work/exp0448 \
#        --setenv=BASE_PINS="<the shared state now, as the shared function of box439b3.sh prints it>" \
#        bash $HOME/bc5-work/exp0448/dechain448v17.sh
# Note for editing: no apostrophe inside a ${...} word.
set -u
export LC_ALL=C LANGUAGE=C
X=$HOME/bc5-work/exp0448; D=$X/de; E=$X/d/privde448; R=$X/raw-de; X39=$HOME/bc5-work/exp0439; K=$X39/k439; B39=$X39/bake
TREE=$HOME/src/KytyPlus; BT=$HOME/bc5-work/d19/export/backend; L=$HOME/bc5-work/BOX-LOCK; CAP=$HOME/bc5-data/captures; FAULTS=$CAP/faults
REUSE=${E448_REUSE:-0}
[ "$REUSE" = 1 ] || : "${BASE_PINS:?the shared state now (the shared function of box439b3.sh prints it)}"
say() { echo "dechain448v17: $(date '+%F %T') $*"; }
stop() { say "STOP: $*"; exit 1; }
m8() { md5sum < "$1" | cut -c1-8; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
nf() { ls -1 "$FAULTS" 2> /dev/null | wc -l; }
declare -F say stop m8 gk nf > /dev/null || { echo "dechain448v17.sh: its own functions are not defined: refused"; exit 1; }
mkdir -p "$R" "$D" || exit 1
cd "$X" || exit 1
exec 9> "$X/unit-de.lock" || exit 1
flock -n 9 || stop "another copy holds $X/unit-de.lock"
trap 'grep -qE "za114|zs114" "$L" 2> /dev/null && : > "$L"' EXIT
trap 'exit 1' TERM INT
# ---- refusals ----
for f in mkde448.py desum448.py mkwt448.py wtsum448.py mkwp448.py wpsum448.py mkgw448.py gwsum448.py mkgs448.py gwseq448.py mkcq448.py cqsum448.py mkhl448.py hlsum448.py mkcb448.py fixbox448c.py mkui448.py mkfw448.py mkbt448.py mkda448.py mkcc448.py mkhq448.py mkfl448.py mkun448.py; do [ -f "$X/$f" ] || stop "$f is not in $X"; done
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && stop "the pinned module is loaded: this unit is for stock"
[ "$(gk)" = 0 ] || stop "GPU kernel lines on this boot already (R55)"
[ -s "$L" ] && stop "the box lock is held: $(head -c 160 "$L")"
OTHERS=$(systemctl --user list-units --no-legend --plain --state=active "x448*" "x439*" "bc5-za-*" "bc5-zs-*" 2> /dev/null | awk '{print $1}' | grep -v "^x448de\." | tr "\n" " ")
[ -z "${OTHERS// /}" ] || stop "other units are active: $OTHERS"
pgrep -x kyty_emulator > /dev/null && stop "an emulator runs"
FREE=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9)
[ "${DE448_NOFLOOR:-0}" = 1 ] || [ "${FREE:-0}" -ge 80 ] || stop "$FREE GB free, under 80 (DE448_NOFLOOR=1 inside a NAS series)"
TITLES=${DE448_TITLES:-second}
T3DIR=$(cat "$X39/t3-game-dir.txt" 2> /dev/null)
case " $TITLES " in *" third-"*) [ -d "$T3DIR" ] || stop "no third-title directory" ;; esac
T3W=${E448_T3W-$(sed -n 's/^T3W="\(.*\)"$/\1/p' "$B39/cknb439.sh" 2> /dev/null)}
say "start: boot $(journalctl --list-boots --no-pager | tail -1 | awk '{print $2}' | cut -c1-8), stock, reuse $REUSE, $FREE GB free, titles: $TITLES"
# ---- 1. the inputs ----
[ -f "$TREE/src/bc5/replay_rule.hpp" ] && stop "the tree has replay_rule.hpp: not the shared tree"
U0=$(m8 "$TREE/src/libs/bc5LleAgc.cpp")
[ "$U0" = 49237a33 ] || stop "the tree unit is $U0, not 49237a33 (the shared tree after bake 0448a)"
[ -f "$BT/include/bc5/post_rule.hpp" ] || stop "the export has no include/bc5/post_rule.hpp: not the export after bake 0448a"
[ -f "$X39/d2/box439b3.sh" ] && [ -f "$X39/d2/build0438.py" ] || stop "box439b3.sh or build0438.py of exp 0439 is not in $X39/d2"
rm -rf "$D/new" "$D/be"; mkdir -p "$D/new" "$D/be/src" "$D/be/include/bc5" || stop mkdir
for f in src/libs/bc5LleAgc.cpp src/libs/ajm.cpp src/libs/ajm/atrac9_decoder.h src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp \
         src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp src/bc5/switch_defaults.hpp src/bc5/dc0439.hpp src/bc5/cw0439.hpp src/bc5/fp0439.hpp src/bc5/dm0439.hpp \
         src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp \
         src/libs/audio.cpp src/libs/libNpCppWebApi.cpp src/graphics/presentation/settingsOverlay.cpp; do
    cp "$TREE/$f" "$D/new/" || stop "copy $f"
done
for f in src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp include/bc5/indirect_check.hpp include/bc5/policy.hpp include/bc5/full_state.hpp include/bc5/ib_chain.hpp include/bc5/ds0439.hpp include/bc5/direct.hpp include/bc5/post_rule.hpp; do
    [ -f "$BT/$f" ] && { mkdir -p "$D/be/$(dirname "$f")"; cp "$BT/$f" "$D/be/$f" || stop "copy $f"; }
done
M0="$(m8 "$D/new/memory.cpp") $(m8 "$D/new/runtimeLinker.cpp") $(m8 "$D/new/videoOut.cpp")"
python3 -I "$X/mkde448.py" "$D/new" > "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkde448.py"; }
[ "$(grep -c '^mkde448: ' "$R/de-prep.out")" = 4 ] || { cat "$R/de-prep.out"; stop "mkde448.py did not report its four files"; }
UDE=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkwt448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkwt448.py"; }
[ "$(grep -c '^mkwt448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkwt448.py did not report"; }
UWT=$(m8 "$D/new/bc5LleAgc.cpp"); H0=$(m8 "$D/new/hostException.cpp")
python3 -I "$X/mkwp448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkwp448.py"; }
[ "$(grep -c '^mkwp448: ' "$R/de-prep.out")" = 2 ] || { cat "$R/de-prep.out"; stop "mkwp448.py did not report its two files"; }
UWP=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkgw448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkgw448.py"; }
[ "$(grep -c '^mkgw448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkgw448.py did not report"; }
UGW=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkgs448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkgs448.py"; }
[ "$(grep -c '^mkgs448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkgs448.py did not report"; }
UGS=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkcq448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkcq448.py"; }
[ "$(grep -c '^mkcq448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkcq448.py did not report"; }
UCQ=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkhl448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkhl448.py"; }
[ "$(grep -c '^mkhl448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkhl448.py did not report"; }
UHL=$(m8 "$D/new/bc5LleAgc.cpp")
for f in src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp include/bc5/indirect_check.hpp include/bc5/policy.hpp; do [ -f "$D/be/$f" ] || stop "the export has no $f"; done
rm -rf "$D/betest"; mkdir -p "$D/be/tests" "$D/betest" && cp "$BT/tests/indirect_check_test.cpp" "$D/be/tests/" || stop "copy the check's test from the export"
CB0="$(m8 "$D/be/src/indirect_check.cpp") $(m8 "$D/be/include/bc5/indirect_check.hpp") $(m8 "$D/be/include/bc5/policy.hpp") $(m8 "$D/be/src/direct.cpp") $(m8 "$D/be/tests/indirect_check_test.cpp")"
python3 -I "$X/mkcb448.py" "$D/be" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkcb448.py"; }
[ "$(grep -c '^mkcb448: indirect_check.hpp, indirect_check.cpp, policy.hpp, direct.cpp, indirect_check_test.cpp, bc5LleAgc.cpp$' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkcb448.py did not report its six files"; }
mv "$D/be/tests/indirect_check_test.cpp" "$D/betest/" && rmdir "$D/be/tests" || stop "move the test"
CB1="$(m8 "$D/be/src/indirect_check.cpp") $(m8 "$D/be/include/bc5/indirect_check.hpp") $(m8 "$D/be/include/bc5/policy.hpp") $(m8 "$D/be/src/direct.cpp") $(m8 "$D/betest/indirect_check_test.cpp")"
UCB=$(m8 "$D/new/bc5LleAgc.cpp")
[ -f "$D/be/include/bc5/full_state.hpp" ] || stop "the export has no include/bc5/full_state.hpp"
mkdir -p "$D/be/tests" && cp "$BT/tests/full_state_test.cpp" "$D/be/tests/" || stop "copy the tracker's test from the export"
UI0="$(m8 "$D/be/src/full_state.cpp") $(m8 "$D/be/include/bc5/full_state.hpp") $(m8 "$D/be/tests/full_state_test.cpp")"
python3 -I "$X/mkui448.py" "$D/be" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkui448.py"; }
[ "$(grep -c '^mkui448: full_state.hpp, full_state.cpp, full_state_test.cpp, bc5LleAgc.cpp$' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkui448.py did not report its four files"; }
mv "$D/be/tests/full_state_test.cpp" "$D/betest/" && rmdir "$D/be/tests" || stop "move the test"
UI1="$(m8 "$D/be/src/full_state.cpp") $(m8 "$D/be/include/bc5/full_state.hpp") $(m8 "$D/betest/full_state_test.cpp")"
DA0=$(m8 "$D/be/src/direct.cpp")
python3 -I "$X/mkda448.py" "$D/be" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkda448.py"; }
[ "$(grep -c '^mkda448: direct.cpp$' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkda448.py did not report"; }
say "prep: the backend direct.cpp with the extended draw argument journal: $DA0 -> $(m8 "$D/be/src/direct.cpp") (expected f88d1c2b -> 73e7008f)"
CC0=$(m8 "$D/be/src/direct.cpp")
python3 -I "$X/mkcc448.py" "$D/be" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkcc448.py"; }
[ "$(grep -c '^mkcc448: direct.cpp$' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkcc448.py did not report"; }
say "prep: the backend direct.cpp with the CONTEXT_CONTROL count: $CC0 -> $(m8 "$D/be/src/direct.cpp") (expected 73e7008f -> 9220b81c)"
UUI=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkfw448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkfw448.py"; }
[ "$(grep -c '^mkfw448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkfw448.py did not report"; }
UFW=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkbt448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkbt448.py"; }
[ "$(grep -c '^mkbt448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkbt448.py did not report"; }
UBT=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkhq448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkhq448.py"; }
[ "$(grep -c '^mkhq448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkhq448.py did not report"; }
UHQ=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkfl448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkfl448.py"; }
[ "$(grep -c '^mkfl448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkfl448.py did not report"; }
UFL=$(m8 "$D/new/bc5LleAgc.cpp")
python3 -I "$X/mkun448.py" "$D/new" >> "$R/de-prep.out" 2>&1 || { cat "$R/de-prep.out"; stop "mkun448.py"; }
[ "$(grep -c '^mkun448: ' "$R/de-prep.out")" = 1 ] || { cat "$R/de-prep.out"; stop "mkun448.py did not report"; }
cp "$X39/d2/box439b3.sh" "$D/boxde448.sh" && cp "$X39/d2/build0438.py" "$D/" || stop "copy the build script"
python3 -I "$X/fixbox448c.py" "$D/boxde448.sh" >> "$R/de-prep.out" 2>&1 || { tail -3 "$R/de-prep.out"; stop "fixbox448c.py"; }
[ "$(diff "$X39/d2/box439b3.sh" "$D/boxde448.sh" | grep -c "^>")" = 2 ] && bash -n "$D/boxde448.sh" || stop "the copy of the build script does not differ from the original in exactly two lines"
say "prep: unit $U0 -> $UDE (expected 6ac5e42f) -> $UWT with the waits census (expected 22207864) -> $UWP with the write watch (expected 5775802d) -> $UGW with the writers census (expected dede576e) -> $UGS with the gate census and the candidate rule (expected 85f65ad8) -> $UCQ with the queue register census (expected b2b1c1a5) -> $UHL with the host label census (expected 61a15739) -> $UCB with the carried-base fix (expected 6f8f9ec2) -> $UUI with the indexed uconfig replay (expected 458b89c1) -> $UFW with the flip wait (expected 61b87b3e) -> $UBT with the base-type census (expected f9b5d1fb) -> $UHQ with the hold-queue compare form (expected e10f3152) -> $UFL with the flip label events (expected 9527bb1c) -> $(m8 "$D/new/bc5LleAgc.cpp") with the unnamed-view value of the eager word (expected 66e0323a); the tracker, its header, its test: $UI0 -> $UI1; the backend's check, its header, policy.hpp, direct.cpp, the test: $CB0 -> $CB1; the fault handler $H0 -> $(m8 "$D/new/hostException.cpp") (expected e0f1c7da -> afaeb71e); memory, linker, video out $M0 -> $(m8 "$D/new/memory.cpp") $(m8 "$D/new/runtimeLinker.cpp") $(m8 "$D/new/videoOut.cpp") (expected d0bec1ed e7041a57 af34bd83 from the live tree)"
NEW_PINS=$(cd "$D/new" && for f in *; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
BE_PINS=$(cd "$D/be" && find . -type f | sed 's#^\./##' | sort | while read -r f; do printf '%s=%s ' "$f" "$(m8 "$f")"; done)
PN=$E/normal/kyty_emulator; PL=$E/lean/kyty_emulator
# ---- 2. the build, or an existing build of the same unit ----
if [ "$REUSE" = 1 ] && [ -x "$PN" ] && [ "$(m8 "$E/src/kyty/src/libs/bc5LleAgc.cpp")" = "$(m8 "$D/new/bc5LleAgc.cpp")" ] \
    && [ "$(m8 "$E/src/kyty/src/kernel/memory.cpp")" = "$(m8 "$D/new/memory.cpp")" ]; then
    say "build: reused (normal $(m8 "$PN"))"
else
    : "${BASE_PINS:?the shared state now (the shared function of box439b3.sh prints it)}"
    ( cd "$D" && BASE_PINS="$BASE_PINS" NEW_PINS="$NEW_PINS" BE_PINS="$BE_PINS" B2_HOST=1 EXTRA_GAINED="BC5_0448_DECL BC5_0448_WAITS BC5_0448_REFS BC5_0448_OUT BC5_0448_WATCH BC5_0448_WRITERS BC5_0448_GATE_LATCH BC5_0448_CQREGS BC5_0448_HOSTLABELS BC5_DIRECT_CARRIED_BASE BC5_DIRECT_UCONFIG_INDEXED BC5_0448_UCFORM BC5_DIRECT_FLIP_WAIT_EVENT BC5_0448_BASETYPE BC5_DIRECT_HOLD_QUEUE BC5_DIRECT_DCB_WAIT_MS BC5_0448_FLIPLABEL" \
        EXTRA_KY="src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/libs/audio.cpp src/libs/libNpCppWebApi.cpp src/graphics/presentation/settingsOverlay.cpp" \
        EXTRA_HDR="post_rule.hpp indirect_check.hpp policy.hpp full_state.hpp" \
        UNITS_BE="src/direct.cpp src/full_state.cpp src/policy.cpp src/state_stack.cpp src/indirect_check.cpp src/cu_tables.cpp src/shadow_labels.cpp" E_DIR="$E" bash "$D/boxde448.sh" ) > "$R/de-build.out" 2>&1 \
        || { grep -a 'STOP\|error:' "$R/de-build.out" | head -12; stop "build: $R/de-build.out"; }
    grep -a 'words \|^private\|shared after' "$R/de-build.out" | cut -c1-400
    grep -aq 'shared after: .*unchanged' "$R/de-build.out" || stop "the shared state changed during the build"
    GOT=$(grep -a '^normal [0-9a-f]*: words ' "$R/de-build.out" | tail -1 | sed -n 's/.*+\[\(.*\)\] -\[\(.*\)\]$/\1|\2/p')
    [ "$GOT" = "$(echo BC5_0448_DECL BC5_0448_WAITS BC5_0448_REFS BC5_0448_OUT BC5_0448_WATCH BC5_0448_WRITERS BC5_0448_GATE_LATCH BC5_0448_CQREGS BC5_0448_HOSTLABELS BC5_DIRECT_CARRIED_BASE BC5_DIRECT_UCONFIG_INDEXED BC5_0448_UCFORM BC5_DIRECT_FLIP_WAIT_EVENT BC5_0448_BASETYPE BC5_DIRECT_HOLD_QUEUE BC5_DIRECT_DCB_WAIT_MS BC5_0448_FLIPLABEL | tr " " "\n" | sort | tr "\n" " " | sed "s/ $//")|" ] || stop "the normal build gained or lost other words than the census words: [$GOT] (a stale object of the shared build directory?)"
    [ -x "$PN" ] || stop "no private normal binary in $E"
    for u in src/kernel/memory.cpp src/loader/runtimeLinker.cpp src/common/hostException.cpp src/libs/audio.cpp src/libs/libNpCppWebApi.cpp src/graphics/presentation/settingsOverlay.cpp; do # each extra unit: in the private tree as patched, and compiled from there
        [ "$(m8 "$E/src/kyty/$u")" = "$(m8 "$D/new/$(basename "$u")")" ] || stop "$u in the private tree is not the patched file"
        for v in normal lean; do [ -s "$E/$v/obj/$(echo "$u" | sed "s#/#__#g").o" ] || stop "$u: no private object in the $v build (build0438.py names it obj/<path with __>.o)"; done
    done
fi
say "build: normal $(m8 "$PN"), lean $(m8 "$PL" 2> /dev/null) (not run; it must hold no census word: $(strings -a "$PL" 2> /dev/null | grep -cF -e BC5_0448_DECL -e BC5_0448_WAITS -e '[de448]' -e '[wt448]' -e '[wp448]' -e BC5_0448_WATCH -e '[gw448]' -e BC5_0448_WRITERS -e BC5_0448_GATE_LATCH -e '[cq448]' -e BC5_0448_CQREGS -e '[hl448]' -e BC5_0448_HOSTLABELS -e '[uc448]' -e BC5_0448_UCFORM -e '[fw448]' -e '[bt448]' -e BC5_0448_BASETYPE -e '[hq448]' -e BC5_DIRECT_HOLD_QUEUE -e '[fl448]' -e BC5_0448_FLIPLABEL) found; the words and the line prefixes only: the private directory's name is in the debug paths)"
[ "$(strings -a "$PN" | grep -c 'BC5_0448_DECL')" -ge 1 ] && [ "$(strings -a "$PN" | grep -c 'BC5_0448_WAITS')" -ge 1 ] || stop "the normal binary does not hold both census words"
# ---- 3 and 4. the runs and their sums ----
LASTMIN=""
own_minute() { while [ "$(date +%H%M)" = "$LASTMIN" ]; do sleep 2; done; LASTMIN=$(date +%H%M); } # the runners name a run by the minute
STAMP=$D/run.stamp
FROZE="" # the titles whose run stopped presenting before its end (v14b)
run() { # <title> <command ...>
    local t=$1 f0 g0 out p c; shift
    out=$R/de-run-$t.out
    own_minute; f0=$(nf); g0=$(gk); : > "$STAMP"; rm -f "$R/de-$t.census"; sleep 1
    "$@" > "$out" 2>&1
    say "run $t: $(grep -a "^== " "$out" | head -1 | cut -c1-140); faults $f0 -> $(nf); GPU lines $g0 -> $(gk)"
    # v14b: a run that stopped presenting is not a clean run, whatever its exit code says
    plog=$(for c in "$HOME/bc5-work/play-last.log" $(ls -t "$X39"/zs114/runs/zs-*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/*/play.log 2> /dev/null | head -1) "$out"; do [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -aq -m1 "fps counter: t " "$c" && { echo "$c"; break; }; done)
    lf=$(grep -a "fps counter: t " "$plog" 2> /dev/null | tail -1 | sed "s/.*fps counter: t \([0-9]*\).*/\1/")
    le=$(grep -a "audio trace: t " "$plog" 2> /dev/null | tail -1 | sed "s/.*audio trace: t \([0-9]*\).*/\1/")
    [ -n "$le" ] || le=$(grep -a "^== " "$out" | head -1 | sed -n "s/.*ended at \([0-9]*\) s.*/\1/p")
    if [ -z "$lf" ]; then say "run $t: no fps counter line in a play log of this run: whether the title presented to the end is NOT KNOWN"
    elif [ -n "$le" ] && [ $((le - lf)) -gt 30 ]; then say "run $t: RUN FROZE at t=$lf s: the last fps counter line is $((le - lf)) s before the end of the run at $le s"; FROZE="$FROZE $t"
    else say "run $t: presenting to t=$lf s of ${le:-an unknown length} s"; fi
    p=""
    [ -s "$R/de-$t.census" ] && p=$R/de-$t.census # the census's own file; the logs below only if it is not there
    [ -n "$p" ] || say "run $t: NO CENSUS FILE $R/de-$t.census: looking in the play logs (v3's way)"
    [ -n "$p" ] || for c in "$HOME/bc5-work/play-last.log" $(ls -t "$X39"/zs114/runs/zs-*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/*/play.log 2> /dev/null | head -1) "$out"; do
        [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -aq -m1 '\[de448\]' "$c" && { p=$c; break; }
    done
    if [ -z "$p" ]; then echo "== de448 $t: NO LOG WITH CENSUS LINES newer than the run start" | tee "$R/de-$t.txt"
    else
        grep -a '\[wp448\]' "$p" | zstd -q -f -o "$R/wp-$t.lines.zst"
        zstdcat "$R/wp-$t.lines.zst" | python3 -I "$X/wpsum448.py" "$t (normal $(m8 "$PN"))" > "$R/wp-$t.txt" 2>&1
        say "watch $t: $(head -1 "$R/wp-$t.txt" | cut -c1-200)"
        grep -a '\[gw448\]' "$p" | zstd -q -f -o "$R/gw-$t.lines.zst"
        zstdcat "$R/gw-$t.lines.zst" | python3 -I "$X/gwsum448.py" "$t (normal $(m8 "$PN"))" > "$R/gw-$t.txt" 2>&1
        say "writers $t: $(head -1 "$R/gw-$t.txt" | cut -c1-200); $(grep -c 'NO WRITE BY ANY PACKET\|ON A WAITED ADDRESS\|NO write since' "$R/gw-$t.txt") lines naming a missing or unregistered write"
        zstdcat "$R/wp-$t.lines.zst" > "$R/wp-$t.lines.tmp"
        zstdcat "$R/gw-$t.lines.zst" | python3 -I "$X/gwseq448.py" "$t (normal $(m8 "$PN"))" "$R/wp-$t.lines.tmp" > "$R/gq-$t.txt" 2>&1; rm -f "$R/wp-$t.lines.tmp"
        say "gate $t: $(grep -a -m1 'candidate rule' "$R/gw-$t.txt" | cut -c1-160); $(grep -ac '^   t=.*: the job seq' "$R/gw-$t.txt") latch lines, $(grep -ac 'PASSED BY THE RULE' "$R/gw-$t.txt") passed; $(tail -1 "$R/gq-$t.txt" | cut -c1-80)"
        grep -a '\[cq448\]' "$p" | zstd -q -f -o "$R/cq-$t.lines.zst"
        if [ -n "${CQ448_OTHER:-}" ] && [ -f "$CQ448_OTHER" ]; then
            case "$CQ448_OTHER" in *.zst) zstdcat "$CQ448_OTHER" > "$R/cq-other.tmp" ;; *) cat "$CQ448_OTHER" > "$R/cq-other.tmp" ;; esac
            zstdcat "$R/cq-$t.lines.zst" | python3 -I "$X/cqsum448.py" "$t" "$R/cq-other.tmp" "the other run" > "$R/cq-$t.txt" 2>&1; rm -f "$R/cq-other.tmp"
        else
            zstdcat "$R/cq-$t.lines.zst" | python3 -I "$X/cqsum448.py" "$t" > "$R/cq-$t.txt" 2>&1
        fi
        say "queues $t: $(tail -1 "$R/cq-$t.txt" | cut -c1-160)"
        grep -a '\[hl448\]' "$p" | zstd -q -f -o "$R/hl-$t.lines.zst"
        zstdcat "$R/hl-$t.lines.zst" | python3 -I "$X/hlsum448.py" "$t" > "$R/hl-$t.txt" 2>&1
        say "host labels $t: $(tail -1 "$R/hl-$t.txt" | cut -c1-160)"
        cap=$(ls -dt "$HOME"/bc5-data/captures/play-*/ 2> /dev/null | while read -r c; do [ -f "$c/gc/direct.log" ] && [ "$c/gc/direct.log" -nt "$STAMP" ] && { echo "${c%/}"; break; }; done)
        say "capture $t: ${cap:-NONE newer than the run stamp}; frames: last fps line $(for c in "$HOME/bc5-work/play-last.log" $(ls -t "$X39"/zs114/runs/zs-*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/*/play.log 2> /dev/null | head -1) "$out"; do [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -a 'fps counter: t ' "$c" | tail -1; done | head -1 | sed 's/.*fps counter: //' | cut -c1-40)"
        say "gpu check $t: $(grep -a 'dispatches checked by the CP' "$cap/gc/direct.log" 2> /dev/null | tail -1 | cut -c1-330)"
        say "uconfig form $t: $(grep -a '\[uc448\] sum' "$p" | tail -1 | sed 's/.*\[uc448\] sum: //' | cut -c1-260)"
        say "flip waits $t: $(grep -a '\[fw448\] sum' "$p" | tail -1 | sed 's/.*\[fw448\] sum: //' | cut -c1-220)"
        say "base types $t: $(grep -a '\[bt448\] sum' "$p" | tail -1 | sed 's/.*\[bt448\] sum: //')"
        fll=""; for c in "$HOME/bc5-work/play-last.log" $(ls -t "$X39"/zs114/runs/zs-*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/*/play.log 2> /dev/null | head -1) "$out"; do [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -aq -m1 '\[fl448\]' "$c" && { fll=$c; break; }; done
        if [ -n "$fll" ]; then
            grep -a '\[fl448\]' "$fll" | zstd -q -f -o "$R/fl-$t.lines.zst"
            say "flip labels $t: $(zstdcat "$R/fl-$t.lines.zst" | grep -a '\[fl448\] sum' | tail -1 | sed 's/.*\[fl448\] sum: //' | cut -c1-400)"
            zstdcat "$R/fl-$t.lines.zst" | grep -a '\[fl448\] still set' | sed -n '5p;25p;45p' | cut -c1-420
        else say "flip labels $t: no [fl448] line in a play log of this run (the waiter cleared no flip label, or the word is off)"; fi
        grep -a '\[hq448\]' "$p" | zstd -q -f -o "$R/hq-$t.lines.zst"
        say "hold compare $t: $(zstdcat "$R/hq-$t.lines.zst" | grep -a '\[hq448\] sum' | tail -1 | sed 's/.*\[hq448\] sum: //')"
        zstdcat "$R/hq-$t.lines.zst" | grep -a 'GIVEN UP\|after a give-up\|unmet again after its release ended: YES' | head -12 | cut -c1-420
        jl=""; for c in "$HOME/bc5-work/play-last.log" $(ls -t "$X39"/zs114/runs/zs-*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/*/play.log 2> /dev/null | head -1) "$out"; do
            [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -aq -m1 'bc5-direct: exp 0381 ' "$c" && { jl=$c; break; }
        done
        if [ -n "$jl" ]; then
            grep -a 'bc5-direct: exp 0381 ' "$jl" | zstd -q -f -o "$R/da-$t.lines.zst"
            say "draw args $t: $(zstdcat "$R/da-$t.lines.zst" | grep -a 'draw-args [a-z]*: ' | tail -1 | sed 's/.*draw-args [a-z]*: //' | cut -c1-200)"
            say "draw args $t, the extension: $(zstdcat "$R/da-$t.lines.zst" | grep -a 'draw-args [a-z]*2: ' | tail -1 | sed 's/.*draw-args [a-z]*2: //' | cut -c1-300); such lines counted in the log: $(zstdcat "$R/da-$t.lines.zst" | grep -a ' | done v ' | grep -avc ' | done v [0-9a-f? ]* flags - ')"
        else say "draw args $t: no journal line in the play log (the journal word was not set for this run)"; fi
        ccl=$(for c in "$HOME/bc5-work/play-last.log" $(ls -t "$X39"/zs114/runs/zs-*/play-pkg.log 2> /dev/null | head -1) $(ls -t "$X39"/runs/*/play.log 2> /dev/null | head -1) "$out"; do [ -f "$c" ] && [ "$c" -nt "$STAMP" ] && grep -a 'exp 0448 context control: ' "$c" | tail -1; done | head -1 | sed 's/.*context control: //' | cut -c1-260)
        say "context control $t: ${ccl:-no line (the pass word is not in this run)}"
        grep -a '\[wt448\]' "$p" | zstd -q -f -o "$R/wt-$t.lines.zst"
        zstdcat "$R/wt-$t.lines.zst" | python3 -I "$X/wtsum448.py" "$t (normal $(m8 "$PN"))" > "$R/wt-$t.txt" 2>&1
        say "waits $t: $(head -1 "$R/wt-$t.txt" | cut -c1-120); $(grep -c 'GIVEN UP\|CYCLE\|NO writer' "$R/wt-$t.txt") lines naming a give-up, a cycle or a missing writer"
        grep -a '\[de448\]' "$p" | zstd -q -f -o "$R/de-$t.lines.zst"
        zstdcat "$R/de-$t.lines.zst" | python3 -I "$X/desum448.py" "$t (normal $(m8 "$PN"), $(basename "$(dirname "$p")")/$(basename "$p"))" > "$R/de-$t.txt" 2>&1
        say "sum $t: $(head -1 "$R/de-$t.txt" | cut -c1-160); $(grep -c . "$R/de-$t.txt") lines in $R/de-$t.txt"
        grep -a 'declared GPU-writable\|ABSENT\|the cap of' "$R/de-$t.txt" | cut -c1-300
    fi
    grep -a "^== " "$out" | grep -qv "exit 0" && echo "   NOTE: a run line without exit 0: $(grep -a "^== " "$out" | grep -v "exit 0" | head -1 | cut -c1-100)" | tee -a "$R/de-$t.txt"
    [ "$(gk)" = 0 ] || stop "a GPU kernel line after $t (R55)"
}
# ---- the backend's unit tests with the changed files (a verdict line of its own; a failure does not stop the runs) ----
TC=$HOME/bc5-toolchain; T=$X/d/betest-de; TESTS="not run"
if [ "${DE448_SKIP_TESTS:-0}" = 1 ]; then TESTS="left out (DE448_SKIP_TESTS=1)"
elif [ ! -r "$TC/env.sh" ]; then TESTS="NOT RUN: no $TC/env.sh (the host toolchain)"
elif ! rm -rf "$T" || ! cp -a "$BT" "$T" || ! cp "$D"/be/src/*.cpp "$T/src/" || ! cp "$D"/be/include/bc5/*.hpp "$T/include/bc5/" || ! cp "$D"/betest/*_test.cpp "$T/tests/"; then TESTS="NOT RUN: the copy of the backend export failed"
else
    rm -rf "$T/build"
    ( set +u; . "$TC/env.sh"
      command -v cmake > /dev/null || exit 4
      cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || exit 2
      nice -n 19 cmake --build "$T/build" --target bc5_backend_tests > "$T/build.out" 2>&1 || exit 3
      "$T/build/bc5_backend_tests" > "$T/tests.out" 2>&1 ) > "$R/de-betest.out" 2>&1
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
w="BC5_0448_WAITS=1 BC5_0448_WATCH=1 BC5_0448_WRITERS=1 BC5_0448_CQREGS=1 BC5_0448_HOSTLABELS=1 BC5_0448_UCFORM=1 BC5_0448_BASETYPE=1 BC5_0448_FLIPLABEL=1"
[ "${DE448_UCONFIG_INDEXED:-0}" = 1 ] && w="$w BC5_DIRECT_UCONFIG_INDEXED=1" # the fix: off unless asked for
[ -n "${DE448_FLIP_WAIT:-}" ] && [ "$DE448_FLIP_WAIT" != 0 ] && w="$w BC5_DIRECT_FLIP_WAIT_EVENT=$DE448_FLIP_WAIT" # the fix: off unless asked for
[ "${DE448_DECL:-0}" = 1 ] && w="$w BC5_0448_DECL=1 BC5_0448_REFS=1" # the start-declarations census: its summary stops the second title, off unless asked for
[ "${DE448_DRAW_JOURNAL:-0}" = 1 ] && w="$w BC5_DIRECT_DRAW_ARGS_JOURNAL=2" # the extended journal: off unless asked for
[ "${DE448_HOLD_COMPARE:-0}" = 1 ] && w="$w BC5_DIRECT_HOLD_QUEUE=compare" # the compare form: counts only, off unless asked for
[ -n "${DE448_EAGER:-}" ] && w="$w BC5_DIRECT_EAGER_GPU_WRITE=$DE448_EAGER" # 1: every GPU-writable view; unnamed: only those without a name
[ -n "${DE448_DCB_WAIT_MS:-}" ] && w="$w BC5_DIRECT_DCB_WAIT_MS=$DE448_DCB_WAIT_MS" # the game thread wait bound: a test lever, 8 ms unless given
[ -n "${DE448_WORDS:-}" ] && w="$w $DE448_WORDS" # further words for the runs, as given
[ "${DE448_CARRIED_BASE:-0}" = 1 ] && w="$w BC5_DIRECT_CARRIED_BASE=1" # the fix: off unless asked for
say "words: $w"
for t in $TITLES; do
    case $t in
        first) run "$t" env ZA_EXTRA="$w BC5_0448_OUT=$R/de-$t.census" ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="" bash "$K/za114.sh" de448 "NW" ;;
        second) run "$t" env ZS_EXTRA="$w BC5_0448_OUT=$R/de-$t.census" ZS_SL_SRC="$PL" ZS_SN_SRC="$PN" ZS_PL_SRC="$PL" ZS_PN_SRC="$PN" ZS_ON_WORDS="" ZS_SECS=480 ZS_KEY_AT=70 ZS_LIST_WAIT=50000 ZS_N=4 ZS_FROM=260 \
                    bash "$K/zs114.sh" de448 NW ;;
        third-p | third-q | third-r) m=${t#third-}
            run "$t" env ZA_EXTRA="$w BC5_0448_OUT=$R/de-$t.census" ZA_NOKEYS=1 ZA_SECS=180 ZA_GAME_DIR="$T3DIR" ZA_SAVE_SRC="$HOME/bc5-data/saves/fn439-mode-$m/$(basename "$T3DIR")" \
                    ZA_SL_SRC="$PL" ZA_SN_SRC="$PN" ZA_PL_SRC="$PL" ZA_PN_SRC="$PN" ZA_ON_WORDS="$T3W" bash "$K/za114.sh" de448 "NW" ;;
        *) stop "unknown title $t" ;;
    esac
done
say "end; GPU lines $(gk); the sums are $R/de-<title>.txt and $R/wt-<title>.txt, the raw census lines $R/de-<title>.lines.zst and wt-<title>.lines.zst; the writers census $R/gw-<title>.txt, the cycles $R/gq-<title>.txt, the queue registers $R/cq-<title>.txt, the host labels $R/hl-<title>.txt"
[ -z "$FROZE" ] || { say "RUN FROZE in:$FROZE: this step FAILS, its counts cover only the time before the freeze"; exit 3; }
