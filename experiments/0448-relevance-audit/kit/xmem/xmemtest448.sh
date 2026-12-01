#!/usr/bin/env bash
# BC5 exp 0448 (tag xm448): builds and runs the stand-alone object test xmemtest448.c (kit/XMEM-COMPARISON.md).
# The top session's to run, with the box idle; nothing of the emulator or of a title is touched.
#   xmemtest448.sh dry        compile only (warnings shown), then the program's --plan for both forms: nothing opened
#   xmemtest448.sh nosubmit   both forms, 2 GiB of 2 MiB objects, everything except submissions
#   xmemtest448.sh submit     both forms with 200 empty submissions each (repository rule 5: only by this word)
# Refuses while an emulator or a runner's unit runs, on a GPU kernel line of this boot (R55), and while the box lock
# is held. Output: the program's lines, also kept in ~/bc5-work/exp0448/raw-xm/xm-<form>.out.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$HOME/bc5-work/exp0448/raw-xm; L=$HOME/bc5-work/BOX-LOCK
say() { echo "xmemtest448: $(date '+%T') $*"; }
gk() { journalctl -k -b --no-pager | grep -ciE "amdgpu.*(ring .* timeout|GPU reset|page fault|PROTECTION_FAULT)"; }
mkdir -p "$R" || exit 1
cc -O2 -Wall -Wextra -o "$R/xmemtest448" "$HERE/xmemtest448.c" 2> "$R/xm-compile.out"; rc=$?
cat "$R/xm-compile.out"
[ "$rc" = 0 ] || { say "STOP: it does not compile (the uapi header decides the layouts: fix the source, not the header)"; exit 1; }
say "compiled: $(md5sum < "$R/xmemtest448" | cut -c1-8), warnings $(grep -c 'warning:' "$R/xm-compile.out")"
case "${1:-}" in
    dry) "$R/xmemtest448" --plan; "$R/xmemtest448" --plan --listed --submit; say "dry: nothing opened"; exit 0 ;;
    nosubmit | submit) ;;
    *) echo "usage: xmemtest448.sh dry | nosubmit | submit"; exit 2 ;;
esac
pgrep '^kyty_emulator' > /dev/null && { say "STOP: an emulator runs"; exit 1; }
systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 'bc5-any-*' 'x448*' 2> /dev/null | grep -v "^x448xm\." | grep -q . && { say "STOP: another unit of ours is active"; exit 1; }
[ "$(gk)" = 0 ] || { say "STOP: GPU kernel lines on this boot already (R55)"; exit 1; }
[ -s "$L" ] && { say "STOP: the box lock is held: $(head -c 160 "$L")"; exit 1; }
trap 'grep -q "xmemtest448" "$L" 2> /dev/null && : > "$L"' EXIT
echo "exp0448 $(date '+%F %T') exp0448 xmemtest448: the object test, about 3 minutes" > "$L"
S=""; [ "$1" = submit ] && S="--submit --rounds 200"
for form in "" "--listed"; do
    name=valid; [ -n "$form" ] && name=listed
    g0=$(gk)
    # shellcheck disable=SC2086
    "$R/xmemtest448" --objects 1024 --mib 2 $form $S 2>&1 | tee "$R/xm-$name.out"
    [ "$(gk)" = "$g0" ] || { say "STOP: a GPU kernel line during the $name form: nothing further (R55)"; exit 1; }
    sleep 3
done
say "end; GPU lines $(gk); the outputs $R/xm-valid.out, $R/xm-listed.out"
