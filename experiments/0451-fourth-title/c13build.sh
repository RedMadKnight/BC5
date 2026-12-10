#!/bin/bash
# exp 0451 c13: the presenter archive with ds451 (mkds451p.py on the cm451 copy), then c13 = c12 + that archive +
# mkds451w.py. Run only on the top's word. usage: bash c13build.sh
set -u
cd $HOME/bc5-work/exp0451 || exit 1
pgrep -x kyty_emulator > /dev/null && echo "note: an emulator runs (the build loads the CPU)"
df -h /var/home | tail -1
rm -rf wls451c13 wlo451c13 && cp -r wls451c11 wls451c13 || exit 1
python3 -I mkds451p.py wls451c13/backend/include/bc5/display/wl_presenter.hpp wls451c13/backend/src/display/wl_presenter.cpp /tmp/ds.hpp /tmp/ds.cpp || exit 1
mv /tmp/ds.hpp wls451c13/backend/include/bc5/display/wl_presenter.hpp && mv /tmp/ds.cpp wls451c13/backend/src/display/wl_presenter.cpp || exit 1
bash $HOME/bc5-work/exp0452/emu6/kit/build_wl452.sh $PWD/wls451c13 $PWD/wlo451c13 2>&1 | tail -4
[ -f wlo451c13/libbc5_display_wl.a ] && nm -C wlo451c13/libbc5_display_wl.a | grep -q set_destination || { echo "archive: no set_destination"; exit 1; }
env BE="$(cat c13.be)" WLA=$PWD/wlo451c13/libbc5_display_wl.a WLI=$PWD/wls451c13/backend/include bash build451z.sh priv451c13 $(cat c13.args) > build-c13.out 2>&1
grep -E "ds451|rc [0-9]+, errors|^normal [0-9a-f]|^lean [0-9a-f]|build451 done|STOP" build-c13.out | tail -8
