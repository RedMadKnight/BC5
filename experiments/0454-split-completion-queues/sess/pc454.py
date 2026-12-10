# exp 0454: the pc451 summary of a play log: graphics-class posts per gfx job (median over the seconds with at least
# 10 gfx jobs pushed, the 3D part), and the posts per origin/kind over the run, the top ones first.
# usage: python3 -I pc454.py <play log> [...]
import re, statistics, sys

for path in sys.argv[1:]:
    per_job, per_sec, origins = [], [], {}
    for line in open(path, errors="replace"):
        m = re.search(r"tag pc451\): t ([\d.]+) s, the last second: posts pushed (\d+) \(graphics class (\d+), compute (\d+)\).*gfx jobs pushed (\d+).*graphics-class posts per gfx job pushed ([\d.]+)", line)
        if m:
            t, posts, g, c, jobs, pj = m.groups()
            if int(jobs) >= 10:
                per_job.append(float(pj))
                per_sec.append(int(posts))
            continue
        m = re.search(r"tag pc451\):\s+(\S+): (\d+) posts \((\d+) on the graphics class\)", line)
        if m:
            origins[m.group(1)] = origins.get(m.group(1), 0) + int(m.group(2))
    total = sum(origins.values())
    top = sorted(origins.items(), key=lambda x: -x[1])[:3]
    if per_job:
        print("%s: %d seconds with >= 10 gfx jobs; graphics-class posts per gfx job median %.1f (p10 %.1f, p90 %.1f, max %.1f); posts per second median %d; top origins %s"
              % (path.rsplit("/", 1)[-1], len(per_job), statistics.median(per_job),
                 sorted(per_job)[len(per_job) // 10], sorted(per_job)[len(per_job) * 9 // 10], max(per_job),
                 statistics.median(per_sec), ", ".join("%s %d (%.0f%%)" % (k, v, 100 * v / max(total, 1)) for k, v in top)))
    else:
        print("%s: no pc451 second with >= 10 gfx jobs" % path)
