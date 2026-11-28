#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443, section 33.11: page-table stalls in an ftrace text dump (amdgpu_vm_bo_map/unmap, drm_sched_job_*).
#   python3 pt443.py TRACE.txt [--sdma CTX]      (TRACE may be .zst: it is read through zstd -dc)
# The SDMA page-table entity's fence context is found as the context with the most add_dep lines whose own job
# has no amdgpu_cs_ioctl (override with --sdma). For every page-table job with a dependency on a user job it
# prints the VA operation just before it on the same thread:
#   R = an unmap event with bo=0 (amdgpu_vm_bo_clear_mappings: a REPLACE or CLEAR cut),
#   P = an unmap event with a BO (amdgpu_vm_bo_unmap ioctl or a BO free),
# and the time until it ran. Then every user job held on a page-table fence for more than --ms (default 50).
# With 0006 at 1, R must never get a user dependency.
import re
import subprocess
import sys
from collections import Counter, defaultdict

args = sys.argv[1:]
if not args:
    sys.exit(__doc__ if __doc__ else "usage: pt443.py TRACE [--sdma CTX] [--ms N]")
path = args[0]
sdma = None
ms = 50.0
if "--sdma" in args:
    sdma = args[args.index("--sdma") + 1]
if "--ms" in args:
    ms = float(args[args.index("--ms") + 1])
src = subprocess.Popen(["zstd", "-dc", path], stdout=subprocess.PIPE, text=True, errors="replace").stdout \
    if path.endswith(".zst") else open(path, errors="replace")
LINE = re.compile(r"\s*(\S+)\s+\[\d+\]\s+\S+\s+([\d.]+): (\w+): (.*)")
lines = []
cs_ctx = set()
dep_ctx = Counter()
for ln in src:
    m = LINE.match(ln)
    if not m:
        continue
    th, t, ev, rest = m.groups()
    lines.append((th, float(t), ev, rest))
    if ev == "amdgpu_cs_ioctl":
        a = re.search(r"fence=(\d+):", rest)
        if a:
            cs_ctx.add(a.group(1))
    elif ev == "drm_sched_job_add_dep":
        a = re.search(r"fence=(\d+):\d+ depends", rest)
        if a:
            dep_ctx[a.group(1)] += 1
if sdma is None:
    cand = [c for c, _ in dep_ctx.most_common() if c not in cs_ctx]
    if not cand:
        sys.exit("pt443: no page-table context found; pass --sdma")
    sdma = cand[0]
print(f"pt443: {path}: {len(lines)} events, page-table context {sdma}")
last = {}
pt_q, pt_run, pt_kind, pt_user = {}, {}, {}, set()
held, ran = {}, {}
unmaps = Counter()
for th, t, ev, rest in lines:
    thn = re.sub(r"-\d+$", "", th)
    if ev == "amdgpu_vm_bo_unmap":
        k = "R" if "bo=0000000000000000" in rest else "P"
        s = re.search(r"start=(\w+), last=(\w+)", rest)
        last[th] = (k, thn, s.group(1) if s else "?", s.group(2) if s else "?")
        unmaps[(k, thn)] += 1
    elif ev == "amdgpu_vm_bo_map":
        last.pop(th, None)
    elif ev == "drm_sched_job_add_dep":
        a = re.search(r"fence=(\d+):(\d+) depends on fence=(\d+):", rest)
        if a and a.group(1) == sdma:
            n = int(a.group(2))
            pt_q.setdefault(n, t)
            pt_kind.setdefault(n, last.get(th, ("?", thn, "?", "?")))
            if a.group(3) != sdma:
                pt_user.add(n)
    elif ev == "drm_sched_job_run":
        a = re.search(r"fence=(\d+):(\d+)", rest)
        if a:
            f = a.group(1) + ":" + a.group(2)
            ran.setdefault(f, t)
            if a.group(1) == sdma:
                pt_run.setdefault(int(a.group(2)), t)
    elif ev == "drm_sched_job_unschedulable":
        a = re.search(r"fence=(\d+:\d+) depends on unsignalled fence=(\d+):", rest)
        if a and a.group(2) == sdma:
            held.setdefault(a.group(1), t)
print("unmap events by kind and thread:", dict(unmaps))
byk = Counter(pt_kind[n][0] for n in pt_user)
print(f"page-table jobs with a user dependency: {len(pt_user)}  by the op before them: {dict(byk)}")
groups = defaultdict(list)
for n in sorted(pt_user):
    k = pt_kind[n]
    groups[(round(pt_q[n], 1), k[0], k[1])].append(n)
for (t, k, thn), ns in sorted(groups.items()):
    n = ns[0]
    w = pt_run.get(n, float("inf")) - pt_q[n]
    print(f"  t {t:9.1f}  {k} {thn:16s} jobs {len(ns):5d}  first {sdma}:{n} start={pt_kind[n][2]} last={pt_kind[n][3]}  ran after {w * 1e3:9.1f} ms")
long = sorted(((ran.get(f, float("inf")) - t, t, f) for f, t in held.items()), reverse=True)
long = [x for x in long if x[0] * 1e3 > ms]
print(f"user jobs held on a page-table fence: {len(held)}; longer than {ms:.0f} ms: {len(long)}")
for d, t, f in long[:20]:
    print(f"  t {t:9.3f}  {f}  held {d * 1e3:9.1f} ms")
# fragment sizes of the PTE updates (FRAG = flags bits 7-11, amdgpu_vm.h:70); 9 = 2 MiB = a PDE-as-PTE candidate.
# Classes: VALID or not (bit 0); R/W/X set without VALID (bits 4-6: a mapping of a BO that is not resident, not a clear);
# address: BC5's own VAs (GPU page >= 0x100000000, i.e. 0x1000'0000'0000 up: scratch, snap ring, shadow) or guest.
frag = Counter()
big = Counter()
rw_novalid = 0
for th, t, ev, rest in lines:
    if ev != "amdgpu_vm_update_ptes":
        continue
    a = re.search(r"start:0x([0-9a-f]+) end:0x([0-9a-f]+), flags:0x([0-9a-f]+)", rest)
    if not a:
        continue
    st, en, fl = int(a.group(1), 16), int(a.group(2), 16), int(a.group(3), 16)
    fr = (fl >> 7) & 0x1f
    valid = fl & 1
    frag[(fr, "V" if valid else "-")] += 1
    if not valid and fl & 0x70:
        rw_novalid += 1
    if fr >= 9:
        big[("bc5" if st >= 0x100000000 else "guest", "V" if valid else "-", hex(st >> 9 << 9))] += 1
if frag:
    print("amdgpu_vm_update_ptes by (fragment, VALID):", dict(sorted(frag.items())))
    print("  without VALID but R/W/X set (a non-resident BO's mapping):", rw_novalid)
    nb = sum(big.values())
    print("  fragment >= 9:", nb, " by class:", dict(Counter((k[0], k[1]) for k in big.elements())))
    for k, v in big.most_common(12):
        print("    ", k, v)
if byk.get("R"):
    print("pt443: FINDING: a REPLACE/CLEAR cut got a user dependency (with 0006 at 1, a REPLACE must not)")
