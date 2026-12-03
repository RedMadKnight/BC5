#!/usr/bin/env python3
# BC5 exp 0447: what a bc5-mount read trace (BC5_MOUNT_TRACE: "<ms> <offset> <length>" per image read) looks like,
# and how fast the image file answers the same reads without the emulator and without the mount's decoder.
#   replay0447.py stat <trace> [<from ms> <to ms>]
#       sizes, how many reads continue the read before them on the same stream, bytes, the span touched
#   replay0447.py play <trace> <image> <advice> <threads> [<from ms> <to ms>] [ahead=<KiB>]
#       the reads of the window issued in trace order by <threads> threads, as fast as the file answers;
#       advice: random (POSIX_FADV_RANDOM, what bc5-mount sets today), normal (the kernel's read-ahead),
#       ahead=<KiB>: with advice random, each read is followed by a POSIX_FADV_WILLNEED for the next <KiB> behind it
#       (a read-ahead of our own, only where the trace shows the next read continues).
#       The caller drops the image's page cache first (dd if=<image> iflag=nocache count=0).
# Prints one line. Read-only.
import os
import sys
import threading
import time


def load(path, lo, hi):
    out = []
    with open(path) as f:
        for line in f:
            p = line.split()
            if len(p) != 3:
                continue
            ms, off, ln = int(p[0]), int(p[1]), int(p[2])
            if lo <= ms < hi:
                out.append((ms, off, ln))
    return out


def window(args):
    if len(args) >= 2 and args[0].isdigit():
        return int(args[0]), int(args[1]), args[2:]
    return 0, 1 << 62, args


def pct(v, q):
    return v[min(len(v) - 1, int(len(v) * q))]


def stat(tr):
    n = len(tr)
    if not n:
        print('no reads in the window')
        return
    sizes = sorted(x[2] for x in tr)
    total = sum(sizes)
    ends = {}
    cont = near = 0
    for _, off, ln in tr:
        if off in ends:
            cont += 1
            del ends[off]
        elif any(0 < off - e <= (1 << 20) for e in list(ends)[-64:]):
            near += 1
        ends[off + ln] = 1
        if len(ends) > 4096:
            ends.pop(next(iter(ends)))
    lo = min(x[1] for x in tr)
    hi = max(x[1] + x[2] for x in tr)
    secs = (tr[-1][0] - tr[0][0]) / 1000 or 1
    print('%d reads in %.1f s (%.0f a second), %.0f MiB (%.1f MiB/s); size median %d KiB, p10 %d, p90 %d, max %d KiB; '
          '%d %% continue an earlier read exactly, %d %% more start within 1 MiB behind one; span %.1f GiB of the image' % (
              n, secs, n / secs, total / 2**20, total / 2**20 / secs, pct(sizes, .5) // 1024, pct(sizes, .1) // 1024,
              pct(sizes, .9) // 1024, sizes[-1] // 1024, 100 * cont // n, 100 * near // n, (hi - lo) / 2**30))


def play(tr, image, advice, threads, ahead):
    fd = os.open(image, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_RANDOM if advice == 'random' else os.POSIX_FADV_NORMAL)
    lock = threading.Lock()
    pos = [0]
    lat = []
    done = [0]

    def work():
        mine = []
        got = 0
        while True:
            with lock:
                i = pos[0]
                pos[0] += 1
            if i >= len(tr):
                break
            _, off, ln = tr[i]
            t = time.perf_counter()
            got += len(os.pread(fd, ln, off))
            mine.append(time.perf_counter() - t)
            if ahead:
                os.posix_fadvise(fd, off + ln, ahead * 1024, os.POSIX_FADV_WILLNEED)
        with lock:
            lat.extend(mine)
            done[0] += got

    def disk():
        for line in open('/proc/self/io'):
            if line.startswith('read_bytes'):
                return int(line.split()[1])
        return 0

    d0 = disk()
    t0 = time.perf_counter()
    ts = [threading.Thread(target=work) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    el = time.perf_counter() - t0
    os.close(fd)
    lat.sort()
    span = (tr[-1][0] - tr[0][0]) / 1000 or 1
    print('play %s%s, %d threads: %d reads, %.0f MiB in %.1f s = %.0f MiB/s (the title took %.1f s for them); '
          'per read median %.2f ms, p90 %.2f, p99 %.2f, max %.1f ms; from the drive %.0f MiB' % (
              advice, ' ahead %d KiB' % ahead if ahead else '', threads, len(tr), done[0] / 2**20, el, done[0] / 2**20 / el,
              span, pct(lat, .5) * 1e3, pct(lat, .9) * 1e3, pct(lat, .99) * 1e3, lat[-1] * 1e3, (disk() - d0) / 2**20))


def main():
    mode, trace = sys.argv[1], sys.argv[2]
    if mode == 'stat':
        lo, hi, _ = window(sys.argv[3:])
        stat(load(trace, lo, hi))
    else:
        image, advice, threads = sys.argv[3], sys.argv[4], int(sys.argv[5])
        lo, hi, rest = window(sys.argv[6:])
        ahead = 0
        for r in rest:
            if r.startswith('ahead='):
                ahead = int(r[6:])
        play(load(trace, lo, hi), image, advice, threads, ahead)


if __name__ == '__main__':
    main()
