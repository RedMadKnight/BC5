#!/usr/bin/env bash
# BC5 exp 0447 (box side): run one command under a BOX-LOCK line of our own (no emulator involved).
# The line is claimed by hard link, refused when an emulator runs or the lock is not empty, cleared on every exit.
# usage: lock0447.sh "<what, for the lock line>" <command> [args ...]
set -u
export LC_ALL=C
W=$HOME/bc5-work; E=$W/exp0447; LOCK=$W/BOX-LOCK
WHAT=$1; shift
stop() { echo "lock0447 STOP: $*"; exit 1; }
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
LINE="exp 0447 | $WHAT, no emulator | $(date '+%F %T')"
T=$E/.lock.$$
printf '%s\n' "$LINE" > "$T" || stop "cannot write $T"
if [ -e "$LOCK" ]; then
  [ -f "$LOCK" ] && [ ! -L "$LOCK" ] || { rm -f "$T"; stop "the lock is not a plain file"; }
  [ ! -s "$LOCK" ] || { rm -f "$T"; stop "foreign lock: $(cat "$LOCK")"; }
  mv -T "$LOCK" "$T.aside" 2> /dev/null || { rm -f "$T"; stop "the lock moved under us"; }
fi
if ! ln "$T" "$LOCK" 2> /dev/null; then rm -f "$T"; [ -s "$T.aside" ] || rm -f "$T.aside"; stop "lost the claim to: $(cat "$LOCK" 2> /dev/null)"; fi
if [ -s "$T.aside" ]; then mv -fT "$T.aside" "$LOCK"; rm -f "$T"; stop "a foreign lock arrived during the claim"; fi
rm -f "$T" "$T.aside"
[ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ] || stop "the lock does not read back as ours"
release() { [ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ] && : > "$LOCK"; }
trap release EXIT
"$@"
