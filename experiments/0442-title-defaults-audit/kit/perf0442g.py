# BC5 exp 0442 D28 GC_FAST slot (slot0442g.sh step 6): perf stat -x, --per-thread files; the arm from the binary's md5
# and BC5_DIRECT_0442_GC_FAST in the emulator's environ (the file's first line): O null lean, F fast lean, Z fast lean
# with the word at 0. Prints each run, then per arm the mean of DrawThread's user instructions and cycles over the runs
# after the first (the first run after the build is the warm-up, R74), and F and Z against O.
# usage: python3 perf0442g.py <dir with perf-*.csv> <md5 of the null lean> <md5 of the fast lean>
import collections, glob, os, re, sys

d, MO, MF = sys.argv[1:4]
EV = ["task-clock:u", "task-clock", "cycles:u", "instructions:u", "branch-misses:u", "L1-icache-load-misses:u", "iTLB-load-misses:u"]


def arm(md5, env):
    if md5 == MO:
        return "O"
    if md5 == MF:
        return "Z" if "BC5_DIRECT_0442_GC_FAST=0" in env else "F"
    return "?"


rows = []
for f in glob.glob(os.path.join(d, "perf-*.csv")):
    lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
    m = re.search(r"md5 (\w+) start (\S+) env \[(.*)\]", lines[0]) if lines else None
    if not m:
        continue
    md5, start, env = m.groups()
    th = collections.defaultdict(collections.Counter)
    for ln in lines[1:]:
        p = ln.split(",")
        if ln.startswith("#") or len(p) < 4 or p[3] not in EV:
            continue
        try:
            v = float(p[1])
        except ValueError:
            continue
        th[re.sub(r"-\d+$", "", p[0])][p[3]] += v
    rows.append((start, arm(md5, env), th))
rows.sort()
print("start arm | DrawThread Ginstr | Gcyc | IPC | task-clock s | all threads Ginstr")
per = collections.defaultdict(list)
for k, (start, a, th) in enumerate(rows):
    t = th.get("DrawThread", collections.Counter())
    tot = sum(c["instructions:u"] for c in th.values())
    tc = t["task-clock:u"] or t["task-clock"]
    warm = " (warm-up)" if k == 0 else ""
    print(f"{start} {a} | {t['instructions:u']/1e9:.2f} | {t['cycles:u']/1e9:.2f} | {t['instructions:u']/(t['cycles:u'] or 1):.3f} | {tc/1000:.1f} | {tot/1e9:.2f}{warm}")
    if k > 0:
        per[a].append((t["instructions:u"], t["cycles:u"]))
mean = {a: (sum(i for i, _ in v) / len(v), sum(c for _, c in v) / len(v)) for a, v in per.items() if v}
for a in sorted(mean):
    i, c = mean[a]
    rel = ""
    if a != "O" and "O" in mean:
        rel = f"; against O: instr {100 * (i / mean['O'][0] - 1):+.2f} %, cycles {100 * (c / mean['O'][1] - 1):+.2f} %"
    print(f"arm {a}: {len(per[a])} runs, DrawThread {i/1e9:.2f} Ginstr, {c/1e9:.2f} Gcyc per 100 s{rel}")
print("(per 100 s of counting; the flips/s of each run are in ab442c's lines: compare instructions per frame there if they differ)")
