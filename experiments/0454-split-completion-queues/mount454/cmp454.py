# exp 0454 mount454: the package-read side of title-4 session runs, side by side at the same clock times.
# usage: python3 -I cmp454.py <sess dir> <tag> [<tag> ...]
# From <tag>-mount.log (BC5_MOUNT_STATS=10): served / decoded / from-disk MiB, and the stats2 line if there is one;
# from <tag>-play.log: aw451's 10-s summaries (buffer waits of 100 ms or more, ms in all; package reads, avg ms) and
# exp 0401's memory lines (MemAvailable). Times are the mount's own clock and the emulator's; they start within a
# few seconds of each other.
import re, sys

EDGES = [60, 150, 250, 300, 350, 400]


def mount(path):
    rows, s2 = [], []
    for line in open(path, errors="replace"):
        m = re.search(r"stats ([\d.]+) s: served (\d+) MiB .* decoded \d+ blocks (\d+) MiB .* from disk \d+ blocks (\d+) MiB", line)
        if m:
            rows.append(tuple(float(x) for x in m.groups()))
        m = re.search(r"stats2 ([\d.]+) s .*memory hit/wait/miss (\d+)/(\d+)/(\d+), in order/not (\d+)/(\d+), .*request KiB \S+ ([\d/]+), latency ms \S+ ([\d/]+)", line)
        if m:
            g = m.groups()
            s2.append((float(g[0]), [int(x) for x in g[1:6]], [int(x) for x in g[6].split("/")], [int(x) for x in g[7].split("/")]))
    return rows, s2


def play(path):
    waits, mem = [], []
    for line in open(path, errors="replace"):
        m = re.search(r"tag aw451\): ([\d.]+) s, the last 10.0 s: buffer waits of 100 ms or more ended (\d+) .*?([\d.]+) ms in all", line)
        if m:
            p = re.search(r"package reads (\d+), ([\d.]+) MiB, avg ([\d.]+) ms", line)
            waits.append((float(m.group(1)), int(m.group(2)), float(m.group(3)),
                          (int(p.group(1)), float(p.group(2)), float(p.group(3))) if p else None))
        m = re.search(r"MemAvailable[ :=]+(\d+) ?(kB|MiB|MB)", line)
        if m:
            v = int(m.group(1)) / (1024 if m.group(2) == "kB" else 1)
            mem.append(v)
    return waits, mem


def at(rows, t):
    best = None
    for r in rows:
        if r[0] <= t + 5:
            best = r
    return best


def main():
    d = sys.argv[1]
    for tag in sys.argv[2:]:
        rows, s2 = mount(f"{d}/{tag}-mount.log")
        waits, mem = play(f"{d}/{tag}-play.log")
        end = rows[-1][0] if rows else 0
        print(f"== {tag}: mount stats to {end:.0f} s; MemAvailable min {min(mem):.0f} MiB over {len(mem)} lines" if mem
              else f"== {tag}: mount stats to {end:.0f} s; no MemAvailable lines")
        prev = (0.0, 0.0, 0.0, 0.0)
        for t in EDGES:
            r = at(rows, t)
            if r is None or r[0] <= prev[0]:
                continue
            ds, dd, dk = r[1] - prev[1], r[2] - prev[2], r[3] - prev[3]
            w = [x for x in waits if prev[0] < x[0] <= r[0]]
            wms = sum(x[2] for x in w)
            pr = [x[3] for x in w if x[3]]
            nreads = sum(x[0] for x in pr)
            avg = sum(x[0] * x[2] for x in pr) / nreads if nreads else 0
            kib = sum(x[1] for x in pr) * 1024 / nreads if nreads else 0
            line = (f"  {prev[0]:.0f}-{r[0]:.0f} s: served {ds:.0f} MiB, disk {dk:.0f} MiB = {dk / max(ds, 1):.2f}/served, "
                    f"decoded {dd:.0f} MiB = {dd / (r[0] - prev[0]):.1f} MiB/s; AMM/APR waits >=100 ms {wms / 1000:.1f} s in all; "
                    f"package reads {nreads} avg {avg:.1f} ms, {kib:.0f} KiB each")
            seg = [x for x in s2 if prev[0] < x[0] <= r[0]]
            if seg:
                tot = [sum(x[1][i] for x in seg) for i in range(5)]
                sz = [sum(x[2][i] for x in seg) for i in range(6)]
                lat = [sum(x[3][i] for x in seg) for i in range(7)]
                line += (f"; memory hit/wait/miss {tot[0]}/{tot[1]}/{tot[2]}, in order {tot[3] / max(tot[3] + tot[4], 1):.0%}, "
                         f"KiB <=4/16/64/128/256/more {'/'.join(map(str, sz))}, ms <1/4/16/64/256/1024/more {'/'.join(map(str, lat))}")
            print(line)
            prev = r


main()
