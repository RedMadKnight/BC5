import sys, glob, os, re, collections
# exp 0442 run 10: perf stat -x, --per-thread files; the arm from the md5 and the env words in the first line.
# usage: python perf10.py <dir with perf-*.csv>
d = sys.argv[1]
EV = ["task-clock:u", "task-clock", "cycles:u", "instructions:u", "branch-misses:u", "L1-icache-load-misses:u", "iTLB-load-misses:u"]
def arm(md5, env):
    if md5 == "05fd749d":
        return "C"
    if md5 != "b0f856ed":
        return "?"
    if "BC5_DIRECT_GPU_CHECK=0" in env:
        return "G"
    if "BC5_DIRECT_INDIRECT_DRAWS=0" in env:
        return "D"
    return "N"
rows = []
for f in glob.glob(os.path.join(d, "perf-*.csv")):
    lines = open(f, encoding="utf-8", errors="replace").read().splitlines()
    m = re.search(r"md5 (\w+) start (\S+) env \[(.*)\]", lines[0])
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
for start, a, th in rows:
    t = th.get("DrawThread", collections.Counter())
    tot = sum(c["instructions:u"] for c in th.values())
    tc = t["task-clock:u"] or t["task-clock"]
    print(f"{start} {a} | {t['instructions:u']/1e9:.2f} | {t['cycles:u']/1e9:.2f} | {t['instructions:u']/(t['cycles:u'] or 1):.3f} | {tc/1000:.1f} | {tot/1e9:.2f}")
