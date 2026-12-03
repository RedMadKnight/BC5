#!/usr/bin/env bash
# BC5 exp 0438 s413: swap of the shared starter ~/bc5-work/exp0413/n/start0413g.sh to the fixed copy (its three
# kernel-log reads checked; mks413.py), with undo. ONLY on the top session's word; not while anything runs.
#   bash ~/bc5-work/exp0438/s413kit/swap413.sh        install: 2389300e -> 1d7f34c2, the old copy kept as start0413g.sh.before-s413
#   bash ~/bc5-work/exp0438/s413kit/swap413.sh undo   back:    1d7f34c2 -> 2389300e from that copy
# Refuses when: BOX-LOCK is not empty, an emulator or bc5-mount runs, the current file is not the expected md5, or the
# new file in the kit is not 1d7f34c2. The file is replaced by a rename (a new inode), so a bash that reads the old file
# keeps reading the old one.
set -u
N=$HOME/bc5-work/exp0413/n; F=$N/start0413g.sh; B=$F.before-s413; KIT=$(cd "$(dirname "$0")" && pwd)
OLD=2389300e; NEW=1d7f34c2
m() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
[ ! -s "$HOME/bc5-work/BOX-LOCK" ] || { echo "swap413: BOX-LOCK is held ($(cat "$HOME/bc5-work/BOX-LOCK")): not done"; exit 1; }
pgrep -x kyty_emulator > /dev/null || pgrep -f '[b]c5-mount' > /dev/null && { echo "swap413: an emulator or bc5-mount runs: not done"; exit 1; }
put() { # put SRC WANT
    local t=$F.s413-$$.new
    cp -p "$1" "$t" && [ "$(m "$t")" = "$2" ] && bash -n "$t" && mv -f "$t" "$F" || { rm -f "$t"; echo "swap413: the copy failed: not done"; exit 1; }
}
if [ "${1:-}" = undo ]; then
    [ "$(m "$F")" = "$NEW" ] || { echo "swap413 undo: the current file is $(m "$F"), not $NEW: not done"; exit 1; }
    [ "$(m "$B")" = "$OLD" ] || { echo "swap413 undo: no $B with $OLD: not done"; exit 1; }
    put "$B" "$OLD"; echo "swap413 undo: $F is $(m "$F") again"
else
    [ "$(m "$F")" = "$OLD" ] || { echo "swap413: the current file is $(m "$F"), not $OLD: not done"; exit 1; }
    [ "$(m "$KIT/start0413g.sh")" = "$NEW" ] || { echo "swap413: the kit's start0413g.sh is not $NEW: not done"; exit 1; }
    [ -e "$B" ] || cp -p "$F" "$B" || { echo "swap413: no backup: not done"; exit 1; }
    [ "$(m "$B")" = "$OLD" ] || { echo "swap413: the backup is not $OLD: not done"; exit 1; }
    put "$KIT/start0413g.sh" "$NEW"; echo "swap413: $F is $(m "$F") (undo: bash $KIT/swap413.sh undo)"
fi
