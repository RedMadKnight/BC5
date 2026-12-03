#!/usr/bin/env bash
# mcabox: the first, read-only look at the box before batch 1 (no write anywhere). Guard first.
export LC_ALL=C LANGUAGE=C
pgrep '^kyty_emulator' > /dev/null && { echo "GUARD: an emulator runs: nothing done"; exit 3; }
L=$HOME/bc5-work/BOX-LOCK
[ -s "$L" ] && { echo "GUARD: BOX-LOCK holds: $(head -c 200 "$L")"; exit 3; }
W=$HOME/bc5-work; TREE=$HOME/src/KytyPlus; SA=$W/backend-ubuntu/libbc5_backend.a
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
echo "date $(date '+%F %T'); boot $(cat /proc/sys/kernel/random/boot_id | cut -c1-8); up $(cut -d. -f1 /proc/uptime) s"
echo "compute_pin $(cat /sys/module/amdgpu/parameters/compute_pin 2> /dev/null)"
echo "gpu lines $(journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)")"
echo "free $(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9) GB on $HOME"
echo "units: $(systemctl --user list-units --no-legend --plain --state=active 'x448*' 'x439*' 'bc5-z*' 'mca*' 2> /dev/null | awk '{print $1}' | tr '\n' ' ')"
echo "shared: patch $(git -C "$TREE" diff --no-color f266548 | md5sum | cut -c1-8) normal $(m8 "$W/kytyplus-build/src/kyty_emulator") lean $(m8 "$W/kytyplus-build-lean/src/kyty_emulator") archive $(m8 "$SA") swd $(m8 "$TREE/src/bc5/switch_defaults.hpp") unit $(m8 "$TREE/src/libs/bc5LleAgc.cpp") vout $(m8 "$TREE/src/graphics/presentation/videoOut.cpp") ajm $(m8 "$TREE/src/libs/ajm.cpp") a9 $(m8 "$TREE/src/libs/ajm/atrac9_decoder.h")"
echo "export: direct.cpp $(m8 $W/d19/export/backend/src/direct.cpp) policy.cpp $(m8 $W/d19/export/backend/src/policy.cpp) state_stack.cpp $(m8 $W/d19/export/backend/src/state_stack.cpp) direct.hpp $(m8 $W/d19/export/backend/include/bc5/direct.hpp) cs0439 $(m8 $W/d19/export/backend/include/bc5/cs0439.hpp) dk0439 $(m8 $W/d19/export/backend/include/bc5/dk0439.hpp) sr0439c $(m8 $W/d19/export/backend/include/bc5/sr0439c.hpp) post_rule $(m8 $W/d19/export/backend/include/bc5/post_rule.hpp)"
for f in libs/libVideoDec2.cpp libs/videoDec2Decoder.cpp libs/controller.cpp bc5/f4p0439.hpp bc5/sr0439b.hpp bc5/sr0439c.hpp bc5/tc0439.hpp bc5/vf0439.hpp; do printf '%s ' "$f=$(m8 "$TREE/src/$f")"; done; echo
for f in exp0448/tf448c/za114t.sh exp0448/tf448c/zs114t.sh exp0439/d2/box439b3.sh exp0439/d2/build0438.py exp0439/t3-game-dir.txt bc5-run.env play-title.sh bc5-toolchain-link; do printf '%s ' "$f=$([ -e "$W/$f" ] && m8 "$W/$f" || echo MISSING)"; done; echo
echo "toolchain env: $([ -r $HOME/bc5-toolchain/env.sh ] && echo yes || echo NO)"
T3=$(cat $W/exp0439/t3-game-dir.txt 2> /dev/null); echo "third title dir: $([ -d "$T3" ] && echo present || echo MISSING)"
echo "nas: $(mountpoint -q /var/mnt/nas-bc5 && echo mounted || echo NOT-MOUNTED); pkg $([ -r /var/mnt/nas-bc5/game.pkg ] && echo readable || echo NO)"
echo "settings file words: $(grep -v '^[[:space:]]*#' $W/bc5-run.env | grep -cE 'BC5_DIRECT_(LAZY|EAGER)_NAMES|SYSMODULES_PACK_DIR|BC5_DIRECT_FLIP_DEFER|BC5_MCA_')"
echo "floors in the runners: $(grep -n 'df \|FLOOR' $W/exp0448/tf448c/za114t.sh $W/exp0448/tf448c/zs114t.sh 2> /dev/null | cut -c1-160 | tr '\n' '|')"
echo "runner refusal lines: za $(grep -c 'the pinned module: this series is for stock' $W/exp0448/tf448c/za114t.sh) zs $(grep -c 'the pinned module: this series is for stock' $W/exp0448/tf448c/zs114t.sh)"
echo "mca dir: $(ls -1 $W/mca 2> /dev/null | tr '\n' ' ')"
echo "mca d: $(ls -1 $W/mca/d 2> /dev/null | tr '\n' ' ')"
echo "zs runner save snapshot check: $(grep -o 'SNAP=[^ ]*' $W/exp0448/tf448c/zs114t.sh | head -1)"
