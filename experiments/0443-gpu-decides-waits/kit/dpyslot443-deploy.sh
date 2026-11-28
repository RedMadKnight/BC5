#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443 section 33.54, the laptop side of the display slot: packs this worktree's files into the slot's own
# directory on the box (a new directory; refuses if it exists), then prints the one command to run there.
#   bash experiments/0443-gpu-decides-waits/kit/dpyslot443-deploy.sh [SLOTDIR]   (run from the worktree's root)
# SLOTDIR default ~/bc5-work/exp0443/slot-dpy-20261127. WRITES on the box: only SLOTDIR (new). Box access: the
# top's slot only. SSH_CMD replaces "ssh bc250" (a dry run on the laptop: SSH_CMD="bash -c").
set -u
SLOT=${1:-'~/bc5-work/exp0443/slot-dpy-20261127'}
K=experiments/0443-gpu-decides-waits/kit
[ -f "$K/dpyslot443.sh" ] && [ -f backend/src/display/wl_presenter.cpp ] || { echo "run from the worktree's root"; exit 2; }
if [ -n "${SSH_CMD:-}" ]; then read -r -a SSH <<< "$SSH_CMD"; else SSH=(ssh -o BatchMode=yes "${BOX:-bc250}"); fi
T=$(mktemp -d) || exit 2
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/kit/display/include/bc5" "$T/kit/display/src" "$T/kit/display/experiments"
cp "$K/dpyslot443.sh" "$K/x443d.sh" "$K/dpy443.c" "$K/x443q.sh" "$T/kit/" || exit 2
cp -r backend/include/bc5/display "$T/kit/display/include/bc5/" || exit 2
cp -r backend/src/display "$T/kit/display/src/" || exit 2
cp -r backend/experiments/display-min "$T/kit/display/experiments/" || exit 2
(cd "$T" && find kit -type f | sort | xargs md5sum) > "$T/kit.md5"
cat "$T/kit.md5"
tar -C "$T" -cf - kit kit.md5 | "${SSH[@]}" "[ ! -e $SLOT ] || { echo REFUSED: $SLOT exists; exit 3; }; mkdir -p $SLOT && tar -C $SLOT -xf - && (cd $SLOT && md5sum -c --quiet kit.md5) && echo deployed into $SLOT" || exit 3
echo "on the box: bash $SLOT/kit/dpyslot443.sh --dry   then   bash $SLOT/kit/dpyslot443.sh"
