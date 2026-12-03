#!/usr/bin/env bash
# Stand-in for the runners za114t.sh and zs114t.sh of exp 0448's mkrun448.py (the name it is copied to decides), for dry_mcachain.sh only. It starts
# nothing. For each arm it prints the run line and, for a lean arm, the frame line the real runner's mhstat439.py
# prints; for a normal arm it writes the play log where the real runner puts it, and for za114 a capture with frame
# profile lines (the first and third titles' normal play logs have no fps counter line). With BC5_MCA_CHECK=1 among the
# words it writes the kits' summary lines in the formats of mca.hpp and the mca2 headers.
# Like the real runners it writes each run's record (meta.txt) with the word list it would start the launcher with,
# and like za114t.sh it wants ZA_IMAGE when no ZA_GAME_DIR is given.
# FAKE_BAD: diff | changed | line | freeze | noframe | noenv | names (what the chain must stop on).
set -u
me=$(basename "$0" .sh); me=${me%-pinned}; me=${me%t}; PV=${1:?}; shift
# the refusal line of the real runners, word for word (the chain takes it out of its private copies on the ten-ring module)
[ "$(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)" = 1 ] && { echo "za: the pinned module: this series is for stock"; exit 1; }
E=$HOME/bc5-work/exp0439
if [ "$me" = za114 ]; then ARMS=$1; SECS=${ZA_SECS:-200}; WORDS=${ZA_ON_WORDS:-}; BIN_N=${ZA_SN_SRC:?}; BIN_L=${ZA_SL_SRC:?}
else ARMS="$*"; SECS=${ZS_SECS:-420}; WORDS=${ZS_ON_WORDS:-}; BIN_N=${ZS_SN_SRC:?}; BIN_L=${ZS_SL_SRC:?}; fi
[ -x "$BIN_N" ] && [ -x "$BIN_L" ] || { echo "$me: the binaries are not there"; exit 1; }
if [ "$me" = za114 ] && [ -z "${ZA_GAME_DIR:-}" ] && [ ! -r "${ZA_IMAGE:-}" ]; then echo "za: no ZA_GAME_DIR and no readable ZA_IMAGE (the image file)"; exit 1; fi
[ "$me" != za114 ] || [ -z "${ZA_GAME_DIR:-}" ] || [ "${ZA_PLAIN:-0}" = 1 ] || { echo "za: the third title must start with ZA_PLAIN=1"; exit 1; }
echo "$me: stand-in, priv $PV, arms [$ARMS], words [$WORDS]"
n=$(date +%H%M); i=0; bad=${FAKE_BAD:-}
for a in $ARMS; do
    i=$((i + 1))
    if [ "$me" = za114 ]; then tag=za-$a$i-$n; D=$E/runs/$tag; LG=$D/play.log; else tag=zs-$a$i-$n; D=$E/zs114/runs/$tag; LG=$D/play-pkg.log; fi
    mkdir -p "$D"
    /usr/bin/sleep 1.5 # a run takes time: the chain's memory watcher must get its samples (and its floor a chance)
    MW=$WORDS; [ "$bad" != noenv ] || MW=$(echo " $WORDS " | sed "s/ BC5_RUN_ENV=[^ ]*//")
    echo "tag $tag arm $a binary x words BC5_LEAN=0 BC5_LOGS=1 $MW" > "$D/meta.txt"
    case $a in
        SW) echo "== $a$i ($tag): ended at $SECS s by SIGTERM; == play exit 0; GPU lines 0 -> 0"
            [ "$bad" = noframe ] || echo "$tag.csv: frames 7000 in 130.0 s, flips/s $(case "$WORDS" in "") echo 58.21 ;; *) echo 58.30 ;; esac), frame time median 17.00 p95 17.20 p99 33.40 max 51.0 ms, over 50 ms 1, 1% low 30.00 fps" ;;
        NW) last=$((SECS - 5)); [ "$bad" != freeze ] || last=$((SECS / 2))
            : > "$LG"
            [ "$bad" != names ] || echo "BC5_DIRECT_EAGER_NAMES=SomeHeap" >> "$LG" # the launcher's header: the settings it read
            if [ "$me" = zs114 ]; then echo "fps counter: t $last s: 34 flips" >> "$LG"; echo "audio trace: t $((SECS - 2)) s" >> "$LG"
            else C=$HOME/bc5-data/captures/play-$tag; mkdir -p "$C/gc"; echo "frame profile: t $last s: 60 flips" > "$C/gc/direct.log"; fi
            case " $WORDS " in *" BC5_MCA_CHECK=1 "* | *" BC5_MCA_CHECK=1")
                d5=0; ch=0; [ "$bad" != diff ] || d5=3; [ "$bad" != changed ] || ch=2
                { echo "bc5-direct: mca1 at open: words ONE_COPY 1 SURVEY 1 PREFIX_FAST 1 CHECK 1; 0 jobs; one copy 0 (fallback to the old copy 0); survey 0 (not uniform 0), walks skipped: checked 0, re-point 0, draw 0; fast prefixes 0; DIFFERENCES 0 (image 0, executed 0, checked 0, re-point 0, draw 0, prefix 0); stream hash cbf29ce484222325"
                  echo "bc5-direct: mca2 p2 first probe: words PROBE_WALK 1 CHECK 1; 1 light buffers probed: the walk took 0, compared with the old probe 1, DIFFERENCES 0"
                  echo "bc5-direct: mca2 p5 periodic: words MAPS_INDEX 1 CHECK 1; 64 passes of heap_guards_apply; the kept index was the list used 0 times; DIFFERENCES $d5 (snapshot 0, holes $d5, end 0); list moved 0"
                  [ "$bad" != line ] || echo "bc5-direct: mca2 p8 DIFFERENCE (f10_note): buffer 0x1000 64 dwords: the lists differ"
                  echo "bc5-direct: mca2 p6 periodic: words ACB_ONCE 1 CHECK 1; ring questions 4096: from the kept answer 0, asked and kept 100, no entry (old way) 3996; BUFFERS CHANGED $ch; DIFFERENCES 0"
                  echo "bc5-direct: mca2 p8 periodic: words PKT_INDEX 1 CHECK 1; 4096 submit_split calls, index built 3000, taken from piece_check 1096; DIFFERENCES 0"
                  echo "bc5-direct: mca1 at close: words ONE_COPY 1 SURVEY 1 PREFIX_FAST 1 CHECK 1; 9000 jobs; one copy 9000 (fallback to the old copy 0); survey 9000 (not uniform 0), walks skipped: checked 0, re-point 0, draw 0; fast prefixes 4000; DIFFERENCES 0 (image 0, executed 0, checked 0, re-point 0, draw 0, prefix 0); stream hash 0123456789abcdef"
                } >> "$LG" ;;
            esac
            echo "== $a$i ($tag): ended at $SECS s by SIGTERM; == play exit 0; GPU lines 0 -> 0" ;;
        *) echo "$me: arm $a?" ;;
    esac
done
echo "$me: GPU lines 0"
