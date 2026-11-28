#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443, section 33.17/33.19: stream the ftrace text pipe to disk so that a trace survives a crash of the box.
#   sudo python3 tstream443.py OUTDIR [--mb 256] [--keep 4] [--sync 0.5] [--tracefs /sys/kernel/tracing]
# OPENS: TRACEFS/trace_pipe (read only) and TRACEFS/options/overwrite (read once, printed). WRITES: only
#   OUTDIR/trace-NNN.txt (created new, mode 600) and deletes its own older trace-NNN.txt beyond --keep. Enables nothing:
#   the events are the caller's (top-trace.sh on). It consumes the buffer, so it replaces "top-trace.sh save".
# A new file every --mb MiB, the newest --keep kept (bounded: mb * keep). fdatasync at most every --sync s, so a crash
# loses at most that much. SIGINT/SIGTERM: sync and stop. If this reader stalls (a slow disk), the kernel side never
# blocks: with options/overwrite = 1 (the default) the ring buffer overwrites its oldest events, and trace_pipe then
# shows "LOST n EVENTS" lines, which this script counts and prints at the end.
import os
import signal
import sys
import time

args = sys.argv[1:]
if not args or args[0].startswith("-"):
    sys.exit("usage: tstream443.py OUTDIR [--mb 256] [--keep 4] [--sync 0.5] [--tracefs /sys/kernel/tracing]")
out = args[0]


def opt(name, default, conv):
    return conv(args[args.index(name) + 1]) if name in args else default


mb = opt("--mb", 256, int)
keep = opt("--keep", 4, int)
sync_s = opt("--sync", 0.5, float)
tracefs = opt("--tracefs", "/sys/kernel/tracing", str)
os.makedirs(out, exist_ok=True)
stop = False


def on_sig(*_):
    global stop
    stop = True


signal.signal(signal.SIGINT, on_sig)
signal.signal(signal.SIGTERM, on_sig)
try:
    print("tstream443: options/overwrite = %s" % open(os.path.join(tracefs, "options", "overwrite")).read().strip(), file=sys.stderr)
except OSError as e:
    print("tstream443: options/overwrite unread: %s" % e, file=sys.stderr)
pipe = os.open(os.path.join(tracefs, "trace_pipe"), os.O_RDONLY | os.O_NONBLOCK)
lost = 0
n, f, written, files, last_sync = 0, None, 0, [], time.monotonic()


def next_file():
    global n, f, written
    if f is not None:
        os.fdatasync(f)
        os.close(f)
    path = os.path.join(out, "trace-%03d.txt" % n)
    f = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    files.append(path)
    while len(files) > keep:
        os.unlink(files.pop(0))
    print("tstream443: %s %s" % (time.strftime("%T"), path), file=sys.stderr, flush=True)
    n, written = n + 1, 0


next_file()
while not stop:
    try:
        data = os.read(pipe, 1 << 20)
    except BlockingIOError:
        data = b""
    if data:
        lost += data.count(b"LOST")
        os.write(f, data)
        written += len(data)
        if written >= mb << 20:
            next_file()
    now = time.monotonic()
    if now - last_sync >= sync_s:
        os.fdatasync(f)
        last_sync = now
    if not data:
        time.sleep(0.05)
os.fdatasync(f)
os.close(f)
print("tstream443: stopped %s, %d files, %d LOST lines" % (time.strftime("%T"), len(files), lost), file=sys.stderr)
