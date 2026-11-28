#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443 section 33.53: stdin -> stdout (flushed per line, the ssh stream to the laptop) and -> FILE on the box
# (appended, fdatasync at most every --sync s and at the end), so a capture survives both a box freeze (the laptop
# copy) and a dead laptop or ssh (the box copy, at most --sync s lost).
#   ... | python3 fsynctee443.py FILE [--sync 0.2]
# WRITES: only FILE (created mode 600 if new, appended otherwise). If stdout goes away (ssh dropped), it keeps
# writing FILE until stdin ends.
import os
import sys
import time

args = sys.argv[1:]
if not args or args[0].startswith("-"):
    sys.exit("usage: fsynctee443.py FILE [--sync 0.2]")
path = args[0]
sync_s = float(args[args.index("--sync") + 1]) if "--sync" in args else 0.2
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0), 0o600)
sync = getattr(os, "fdatasync", os.fsync)  # Linux: fdatasync; a Windows stand-in: fsync
out_ok = True
last = time.monotonic()
inp = sys.stdin.buffer
while True:
    line = inp.readline()
    if not line:
        break
    os.write(fd, line)
    if out_ok:
        try:
            sys.stdout.buffer.write(line)
            sys.stdout.buffer.flush()
        except (BrokenPipeError, OSError):
            out_ok = False
    now = time.monotonic()
    if now - last >= sync_s:
        sync(fd)
        last = now
sync(fd)
os.close(fd)
