#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# BC5 exp 0443 section 33.58 (tag dpy443), the laptop side of the direct-display test build: packs this worktree's kit
# (mk0443d.py, prep0443d.sh, chain0443d.sh, dpyobj443.sh) and the presenter's sources (backend/include/bc5/display,
# backend/src/display, the display tests) into a NEW box directory, ~/bc5-work/exp0443/kit443d (refuses if it exists),
# and checks every file's md5 there. Run from the worktree's root:
#   bash experiments/0443-gpu-decides-waits/kit/dd443-deploy.sh [KITDIR]
# WRITES on the box: only KITDIR (new). SSH_CMD replaces "ssh bc250" (a dry run on the laptop: SSH_CMD="bash -c").
set -u
KD=${1:-"~/bc5-work/exp0443/kit443d"}
K=experiments/0443-gpu-decides-waits/kit
[ -f "$K/chain0443d.sh" ] && [ -f backend/src/display/dpy0443_sink.cpp ] || { echo "run from the worktree's root"; exit 2; }
if [ -n "${SSH_CMD:-}" ]; then read -r -a SSH <<< "$SSH_CMD"; else SSH=(ssh -o BatchMode=yes "${BOX:-bc250}"); fi
T=$(mktemp -d) || exit 2
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/k/display/include/bc5" "$T/k/display/src" "$T/k/display/tests"
cp "$K/mk0443d.py" "$K/prep0443d.sh" "$K/chain0443d.sh" "$K/dpyobj443.sh" "$T/k/" || exit 2
cp -r backend/include/bc5/display "$T/k/display/include/bc5/" || exit 2
cp -r backend/src/display "$T/k/display/src/" || exit 2
cp backend/tests/display_*_test.cpp "$T/k/display/tests/" || exit 2
(cd "$T/k" && find . -type f | sort | xargs md5sum) > "$T/kit.md5" && mv "$T/kit.md5" "$T/k/kit.md5" || exit 2 # not listing itself
cat "$T/k/kit.md5"
tar -C "$T/k" -cf - . | "${SSH[@]}" "[ ! -e $KD ] || { echo REFUSED: $KD exists; exit 3; }; mkdir -p $KD && tar -C $KD -xf - && (cd $KD && md5sum -c --quiet kit.md5) && echo deployed into $KD" || exit 3
echo "on the box: systemd-run --user --unit=x443dd --collect -p RuntimeMaxSec=14400 --working-directory=\$HOME/bc5-work/exp0443 --setenv=BASE_PINS=\"<shared() now>\" bash $KD/chain0443d.sh"
