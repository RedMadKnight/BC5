#!/bin/bash
# exp 0453: BOX-LOCK claim/release, the same atomic hard-link claim as d19box.sh claim_inner.
# usage: lk454.sh claim "<what>" | lk454.sh release
set -u
LOCK=$HOME/bc5-work/BOX-LOCK
ME=$HOME/bc5-work/exp0454/lock.line
case "${1:-}" in
claim)
    pgrep '^kyty_emulator' > /dev/null && { echo "lk454: an emulator runs; refused"; exit 1; }
    line="exp0454 split-cq: ${2:-box work} | $(date '+%F %T')"
    t=$LOCK.e454-$$.new a=$LOCK.e454-$$.aside
    printf '%s\n' "$line" > "$t" || exit 1
    if [ -e "$LOCK" ] || [ -L "$LOCK" ]; then
        if [ -L "$LOCK" ] || [ ! -f "$LOCK" ]; then rm -f "$t"; echo "lk454: lock not a plain file"; exit 1; fi
        if [ -s "$LOCK" ]; then rm -f "$t"; echo "lk454: foreign lock: $(cat "$LOCK")"; exit 1; fi
        mv -T "$LOCK" "$a" 2> /dev/null || { rm -f "$t"; echo "lk454: lock moved"; exit 1; }
    fi
    if ! ln "$t" "$LOCK" 2> /dev/null; then
        rm -f "$t"; [ -s "$a" ] || rm -f "$a"; echo "lk454: lost the claim to: $(cat "$LOCK" 2> /dev/null)"; exit 1
    fi
    rm -f "$t"
    if [ -s "${a}" ] 2> /dev/null; then
        mv -fT "$a" "$LOCK"; echo "lk454: foreign lock arrived during claim"; exit 1
    fi
    rm -f "$a"
    [ "$(cat "$LOCK")" = "$line" ] || { echo "lk454: lock does not read back"; exit 1; }
    printf '%s\n' "$line" > "$ME"
    echo "lk454: claimed: $line"
    ;;
release)
    [ -f "$ME" ] || { echo "lk454: no claim of mine"; exit 0; }
    if [ "$(cat "$LOCK" 2> /dev/null)" = "$(cat "$ME")" ]; then : > "$LOCK"; echo "lk454: released"; else echo "lk454: lock is not mine: $(cat "$LOCK" 2> /dev/null)"; fi
    rm -f "$ME"
    ;;
*) echo "usage: lk454.sh claim <what> | release"; exit 2 ;;
esac
