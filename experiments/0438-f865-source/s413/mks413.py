#!/usr/bin/env python3
# BC5 exp 0438 (s413, the top session's order of 2026-11-22): makes start0413g.sh (fixed) from the box's shared
# ~/bc5-work/exp0413/n/start0413g.sh (md5 2389300e, copied here as start0413g.box.sh). The three kernel-log reads were
# unchecked: a failed or empty `sudo -n dmesg` gave ND 0, no stopper hit and an empty dmesg-after file, so the run ended
# as "PASS ... kernel lines 0" (Codex 11-22, LESSONS R43/R60). The fix, every other byte unchanged (R54's backtrace
# filter stays):
#   1. the first read is checked (exit status, non-empty); on failure the run is refused before the launch:
#      "TAG (KIND) NOT STARTED: the kernel log could not be read ...; kernel lines UNREAD" (also written to TAG-end.txt);
#   2. the in-run stopper's read is checked; a failed read ends the run: ENDED="KERNEL LOG UNREAD at N s";
#   3. the final read is checked; a failed read gives "kernel lines UNREAD" and, when nothing else ended the run,
#      ENDED="KERNEL LOG UNREAD at the end": never "PASS", never 0.
# The PASS line is byte-identical in form: "TAG (KIND) PASS: ran N s; RssAnon at the end X kB; kernel lines N, crash lines M".
#   python mks413.py start0413g.box.sh start0413g.sh
import hashlib, sys
src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read()
assert hashlib.md5(b).hexdigest()[:8] == '2389300e', 'not the box copy 2389300e'
s = b.decode('utf-8')
def rep(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)
# 1. the first read
rep('ND=$(sudo -n dmesg 2> /dev/null | wc -l)\n',
    'DM=$(sudo -n dmesg 2> /dev/null) && [ -n "$DM" ] || { echo "$TAG ($KIND) NOT STARTED: the kernel log could not be read '
    '(sudo -n dmesg failed or printed nothing; LESSONS R43/R60); kernel lines UNREAD" | tee "$R/$TAG-end.txt"; exit 1; }  '
    '# exp 0438 s413: a failed read is not 0\n'
    "ND=$(printf '%s" + chr(92) + "n' \"$DM\" | wc -l)\n")
# 2. the in-run stopper
old2 = '  if sudo -n dmesg 2> /dev/null | tail -n +"$((ND + 1))" | grep -i amdgpu'
rep(old2, '  if ! DM=$(sudo -n dmesg 2> /dev/null) || [ -z "$DM" ]; then ENDED="KERNEL LOG UNREAD at $(($(date +%s) - T0)) s"; break; fi\n'
          "  if printf '%s" + chr(92) + "n' \"$DM\" | tail -n +\"$((ND + 1))\" | grep -i amdgpu")
# 3. the final read
i = s.index('sudo -n dmesg 2> /dev/null | tail -n +"$((ND + 1))" | grep -i "amdgpu')
j = s.index('\n', i)
final = s[i:j]
assert final.endswith('> "$R/$TAG-dmesg-after.txt"'), final
filt = final[len('sudo -n dmesg 2> /dev/null'):]          # ' | tail ... > "$R/$TAG-dmesg-after.txt"', unchanged
s = s[:i] + ('KL=UNREAD; if DM=$(sudo -n dmesg 2> /dev/null) && [ -n "$DM" ]; then printf \'%s' + chr(92) + 'n\' "$DM"' + filt +
             '; KL=$(grep -c . "$R/$TAG-dmesg-after.txt"); else : > "$R/$TAG-dmesg-after.txt"; '
             '[ -n "$ENDED" ] || ENDED="KERNEL LOG UNREAD at the end"; fi') + s[j:]
rep('kernel lines $(grep -c . "$R/$TAG-dmesg-after.txt"), crash lines', 'kernel lines $KL, crash lines')
# 4. (the top session, 11-22) the position of "new" lines: the start's line count ND with `tail -n +ND+1` skips new lines
# once the kernel's ring buffer wraps (256 KiB here, CONFIG_LOG_BUF_SHIFT=18: when the buffer is full the count stops
# growing). The position is now the start's last dmesg timestamp TS, and a line is new when its own timestamp is later
# (a line without a timestamp takes the one before it). No journalctl cursor: bc5-gpu-watch's lines are in dmesg only.
# A log without timestamps (printk.time=0) gives TS 0 and would show no line as new: the run is refused then.
rep("ND=$(printf '%s" + chr(92) + "n' \"$DM\" | wc -l)\n",
    "TS=$(printf '%s" + chr(92) + "n' \"$DM\" | awk 'match($0, " + r"/^\[ *[0-9]+\.[0-9]+\]/" + ") { s = substr($0, RSTART + 1, RLENGTH - 2) } "
    "END { printf \"%.6f\", s + 0 }')  # exp 0438 s413: the position survives a wrap of the ring buffer\n"
    "[ \"$TS\" != 0.000000 ] || { echo \"$TAG ($KIND) NOT STARTED: the kernel log has no timestamps, so new lines cannot be told apart; "
    "kernel lines UNREAD\" | tee \"$R/$TAG-end.txt\"; exit 1; }\n"
    "newk() { awk -v t=\"$TS\" '{ if (match($0, " + r"/^\[ *[0-9]+\.[0-9]+\]/" + ")) s = substr($0, RSTART + 1, RLENGTH - 2) + 0; if (s > t + 0) print }'; }\n")
assert s.count(' | tail -n +"$((ND + 1))" | ') == 2
s = s.replace(' | tail -n +"$((ND + 1))" | ', ' | newk | ')
import re
assert not re.search(r'\bND\b', s), 'an ND left'
open(dst, 'wb').write(s.encode('utf-8'))
print('wrote', dst, hashlib.md5(s.encode('utf-8')).hexdigest()[:8])
