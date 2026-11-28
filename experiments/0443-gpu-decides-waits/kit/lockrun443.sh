#!/usr/bin/env bash
# BC5 exp 0443, on the box: run one command under BOX-LOCK and release the lock on EVERY exit path.
# NO ROOT. Run as the user:
#   bash ~/bc5-work/exp0443/kit/lockrun443.sh TAG "what it does" CMD [ARGS ...]
# Refuses (exit 75) when BOX-LOCK is not empty or an emulator runs. Otherwise:
# - writes "exp 0443 | TAG <what>, pid N | <time>" to BOX-LOCK;
# - runs CMD;
# - on exit, error, Ctrl-C, TERM or a lost ssh session (HUP), an EXIT trap empties BOX-LOCK, but only
#   while it still holds this run's own line, and appends a release line with CMD's rc to BOX-QUEUE.
# A reboot or SIGKILL cannot be trapped. The next lockrun443.sh then finds a line whose pid is gone
# and says so (STALE) instead of taking the lock: clear such a line only by the top session's word.
# Why: R73, and the x443b line of 2026-11-26 02:20:46, which stayed after its build ended at 02:25
# because the release was a separate manual step.
set -u
export LC_ALL=C
[ $# -ge 3 ] || { echo "usage: lockrun443.sh TAG \"what\" CMD [ARGS ...]"; exit 64; }
TAG=$1 WHAT=$2
shift 2
W=$HOME/bc5-work
LOCK=$W/BOX-LOCK QUEUE=$W/BOX-QUEUE
if [ -s "$LOCK" ]; then
    held=$(cat "$LOCK")
    pid=$(sed -n 's/.*, pid \([0-9]*\) |.*/\1/p' "$LOCK")
    if [ -n "$pid" ] && ! kill -0 "$pid" 2> /dev/null; then
        echo "REFUSED: BOX-LOCK is STALE (pid $pid gone): [$held]"
    else
        echo "REFUSED: BOX-LOCK is held: [$held]"
    fi
    exit 75
fi
command -v pgrep > /dev/null || { echo "REFUSED: no pgrep, cannot check for an emulator"; exit 75; }
if pgrep -f '[k]yty_emulator' > /dev/null; then
    echo "REFUSED: an emulator runs"
    exit 75
fi
LINE="exp 0443 | $TAG $WHAT, pid $$ | $(date '+%F %T')"
printf '%s\n' "$LINE" > "$LOCK"
RC=99
release() {
    if [ "$(cat "$LOCK" 2> /dev/null)" = "$LINE" ]; then
        : > "$LOCK"
        echo "exp 0443 | $TAG released by its trap, rc $RC | $(date '+%F %T')" >> "$QUEUE"
    else
        echo "exp 0443 | $TAG ended rc $RC; BOX-LOCK no longer held its line, left as it is | $(date '+%F %T')" >> "$QUEUE"
    fi
}
CHILD=
# A signal stops CMD too (TERM to its process), then releases. The child runs in the background and
# is waited for, because bash defers a trap until a foreground child ends.
stop() {
    RC=$1
    [ -n "$CHILD" ] && kill -TERM "$CHILD" 2> /dev/null && wait "$CHILD" 2> /dev/null
    exit "$RC"
}
trap release EXIT
trap 'stop 130' INT
trap 'stop 143' TERM
trap 'stop 129' HUP
echo "lockrun443: $LINE"
"$@" &
CHILD=$!
wait "$CHILD"
RC=$?
CHILD=
exit "$RC"
