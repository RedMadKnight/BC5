# exp 0454 mount454: the NAS's raw read speed for a package, read-only.
# usage: python3 -I nasraw454.py <package> [seed]
# One sequential 1 GiB read in 1-MiB reads from a seeded offset, then 200 reads of 1 MiB at seeded random offsets.
# The client's page cache of each range is dropped first (POSIX_FADV_DONTNEED), so the reads go to the NAS; the
# NAS's own cache (ZFS ARC) is not under our control.
import os, random, sys, time

MIB = 1 << 20


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))]


def main():
    path = sys.argv[1]
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 454)
    fd = os.open(path, os.O_RDONLY)
    size = os.fstat(fd).st_size
    start = rng.randrange(0, size - 1024 * MIB) // MIB * MIB
    os.posix_fadvise(fd, start, 1024 * MIB, os.POSIX_FADV_DONTNEED)
    lat = []
    t0 = time.monotonic()
    for i in range(1024):
        t = time.monotonic()
        n = len(os.pread(fd, MIB, start + i * MIB))
        lat.append((time.monotonic() - t) * 1000)
        assert n == MIB
    dt = time.monotonic() - t0
    print("sequential 1 GiB at %d GiB: %.1f MiB/s, per 1-MiB read p50 %.2f ms p99 %.2f ms max %.1f ms"
          % (start // (1024 * MIB), 1024 / dt, pct(lat, 0.5), pct(lat, 0.99), max(lat)))
    offs = [rng.randrange(0, size - MIB) // 4096 * 4096 for _ in range(200)]
    for o in offs:
        os.posix_fadvise(fd, o, MIB, os.POSIX_FADV_DONTNEED)
    lat = []
    t0 = time.monotonic()
    for o in offs:
        t = time.monotonic()
        os.pread(fd, MIB, o)
        lat.append((time.monotonic() - t) * 1000)
    dt = time.monotonic() - t0
    print("random 200 x 1 MiB: %.1f MiB/s, p50 %.2f ms p99 %.2f ms max %.1f ms"
          % (200 / dt, pct(lat, 0.5), pct(lat, 0.99), max(lat)))
    os.close(fd)


main()
