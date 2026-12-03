#!/usr/bin/env bash
# BC5 exp 0439 (tag fn439c, 11-28; LESSONS R84): a stand-in check that every function a script defines at top level is
# really defined when bash reads the script, without running any of its commands. The script is sourced in a child bash
# with `shopt -s extdebug` and a DEBUG trap that skips every simple command coming from that file (a non-zero return
# from the trap skips the command); function definitions are not simple commands, so they still happen. Then every name
# the text defines (`name() {` at the start of a line) is looked up with declare -F. A definition swallowed by an
# unbalanced quote (R84: an apostrophe in "${X:?...}") is reported as missing.
#   bash fncheck439.sh <script> [...]      exit 1 when any script misses a function
set -u
rc=0
for f in "$@"; do
    [ -f "$f" ] || { echo "fncheck: no $f"; rc=1; continue; }
    bash -n "$f" || { echo "fncheck: $f: bash -n fails"; rc=1; continue; }
    names=$(grep -oE '^[A-Za-z_][A-Za-z0-9_]*\(\) *\{' "$f" | sed 's/(.*//' | sort -u | tr '\n' ' ')
    out=$(env -i PATH="$PATH" HOME=/nonexistent-fncheck bash -c '
        F=$(readlink -f "$1"); shift
        shopt -s extdebug
        skip() { [ "$(readlink -f "${BASH_SOURCE[1]:-}" 2> /dev/null)" = "$F" ] && return 1; return 0; }
        trap skip DEBUG
        source "$F" > /dev/null 2>&1
        trap - DEBUG
        for n in "$@"; do declare -F "$n" > /dev/null || printf "%s " "$n"; done' _ "$f" $names 2>&1)
    if [ -n "$out" ]; then echo "fncheck: $f: NOT defined: $out(defined in the text: $names)"; rc=1; else echo "fncheck: $f: ok (${names:-no functions})"; fi
done
exit $rc
