# exp 0454 mount454: replays the fourth title's package-read pattern against a mounted package, read-only.
# usage: python3 -I replay454.py <mountpoint> <seed> <seq|rand>
# seq: 16 buffers of 253 reads of 64 KiB in order (about 16 MiB each, as aw451 saw per APR buffer), each from a
#      seeded 64-KiB-aligned offset in one of the 64 largest files, run by 8 threads (APR_PARALLEL=8).
# rand: 2,000 reads of 64 KiB at seeded aligned offsets over the same files, by 8 threads.
# The same seed picks the same files and offsets on any mount of the same package.
import os, random, sys, threading, time

KIB64 = 64 << 10


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(len(v) * p))]


def main():
    mnt, seed, kind = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    files = []
    for d, _, names in os.walk(mnt):
        for n in names:
            p = os.path.join(d, n)
            try:
                s = os.stat(p).st_size
            except OSError:
                continue
            if s >= 64 << 20:
                files.append((s, p))
    files.sort(key=lambda x: (-x[0], x[1]))
    files = files[:64]
    rng = random.Random(seed)
    jobs = []
    if kind == "seq":
        for _ in range(16):
            s, p = files[rng.randrange(len(files))]
            o = rng.randrange(0, s - 253 * KIB64) // KIB64 * KIB64
            jobs.append([(p, o + i * KIB64) for i in range(253)])
    else:
        reads = []
        for _ in range(2000):
            s, p = files[rng.randrange(len(files))]
            reads.append((p, rng.randrange(0, s - KIB64) // KIB64 * KIB64))
        jobs = [reads[i::8] for i in range(8)]
    lat, served, lock = [], [0], threading.Lock()
    q = list(jobs)

    def work():
        fds = {}
        mine = []
        got = 0
        while True:
            with lock:
                if not q:
                    break
                job = q.pop(0)
            for p, o in job:
                fd = fds.get(p)
                if fd is None:
                    fd = fds[p] = os.open(p, os.O_RDONLY)
                t = time.monotonic()
                got += len(os.pread(fd, KIB64, o))
                mine.append((time.monotonic() - t) * 1000)
        for fd in fds.values():
            os.close(fd)
        with lock:
            lat.extend(mine)
            served[0] += got

    t0 = time.monotonic()
    ts = [threading.Thread(target=work) for _ in range(8)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    dt = time.monotonic() - t0
    mib = served[0] / (1 << 20)
    print("replay %s seed %d: %d reads, %.1f MiB in %.2f s = %.1f MiB/s; per read p50 %.2f ms p99 %.2f ms max %.1f ms"
          % (kind, seed, len(lat), mib, dt, mib / dt, pct(lat, 0.5), pct(lat, 0.99), max(lat)))


main()
