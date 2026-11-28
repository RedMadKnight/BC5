#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0443, section 33.30: REPLACE/CLEAR cuts in an ftrace dump, and whether a cut mapping had been written as a
# PDE-as-PTE (a VALID amdgpu_vm_update_ptes of fragment >= 9 over it since its map).
#   python3 cut443.py TRACE[.zst]
# Model (amdgpu_vm.c, 0001-0008): amdgpu_vm_bo_map/replace insert a mapping (event amdgpu_vm_bo_map, bo set);
# __amdgpu_vm_bo_clear_mappings removes the overlapped mappings, clipped to the new range (amdgpu_vm_bo_unmap with
# bo=0); amdgpu_vm_bo_unmap / bo_del remove a whole mapping (bo set). A bo=0 unmap whose range is smaller than the
# mapping it removes from is a CUT; its head/tail stay as new mappings of the old bo_va (no event).
# The trace mixes processes (no vm_ctx on the map events); their VA ranges are disjoint in practice.
import bisect
import re
import subprocess
import sys
from collections import Counter

path = sys.argv[1]
import io
import shutil
if path.endswith(".zst") and shutil.which("zstd"):
    src = subprocess.Popen(["zstd", "-dc", path], stdout=subprocess.PIPE, text=True, errors="replace").stdout
elif path.endswith(".zst"):  # Python 3.14's compression.zstd (PEP 784)
    from compression import zstd as _z
    src = io.TextIOWrapper(_z.open(path, "rb"), errors="replace")
else:
    src = open(path, errors="replace")
LINE = re.compile(r"\s*(\S+)\s+\[\d+\]\s+\S+\s+([\d.]+): (amdgpu_vm_bo_map|amdgpu_vm_bo_unmap|amdgpu_vm_update_ptes): (.*)")
starts = []          # sorted starts of live mappings
maps = {}            # start -> [last, bo, flags, frag9_valid_seen, t]
cuts = Counter()
cut_frag9 = []
cut_all = []
nrep = 0


def find(p):
    i = bisect.bisect_right(starts, p) - 1
    if i >= 0:
        s = starts[i]
        if maps[s][0] >= p:
            return s
    return None


def remove(s):
    i = bisect.bisect_left(starts, s)
    starts.pop(i)
    return maps.pop(s)


def insert(s, last, bo, flags, t, f9=False):
    bisect.insort(starts, s)
    maps[s] = [last, bo, flags, f9, t]


pending_cut = None
for ln in src:
    m = LINE.match(ln)
    if not m:
        continue
    th, t, ev, rest = m.groups()
    if ev == "amdgpu_vm_update_ptes":
        a = re.search(r"start:0x([0-9a-f]+) end:0x([0-9a-f]+), flags:0x([0-9a-f]+)", rest)
        if not a:
            continue
        st, en, fl = int(a.group(1), 16), int(a.group(2), 16), int(a.group(3), 16)
        if fl & 1 and ((fl >> 7) & 0x1f) >= 9:
            s = find(st)
            if s is not None:
                maps[s][3] = True
        continue
    a = re.search(r"bo=([0-9a-f]+), start=([0-9a-f]+), last=([0-9a-f]+), offset=[0-9a-f]+, flags=([0-9a-f]+)", rest)
    if not a:
        continue
    bo, st, la, fl = a.group(1), int(a.group(2), 16), int(a.group(3), 16), int(a.group(4), 16)
    if ev == "amdgpu_vm_bo_map":
        # anything still overlapping (should be none: REPLACE pieces come as bo=0 unmaps first): clip silently
        i = bisect.bisect_right(starts, la) - 1
        while i >= 0 and maps[starts[i]][0] >= st:
            s0 = starts[i]
            old = remove(s0)
            if s0 < st:
                insert(s0, st - 1, old[1], old[2], old[4], old[3])
            if old[0] > la:
                insert(la + 1, old[0], old[1], old[2], old[4], old[3])
            cuts["map over a live mapping (clipped)"] += 1
            i = bisect.bisect_right(starts, la) - 1
            if i >= 0 and starts[i] < st and maps[starts[i]][0] < st:
                break
        insert(st, la, bo, fl, t)
        continue
    # unmap
    s = find(st)
    if s is None:
        cuts["unmap of an unknown range"] += 1
        continue
    old = maps[s]
    if bo == "0000000000000000":
        nrep += 1
        whole = s == st and old[0] == la
        kind = "whole" if whole else "CUT"
        cover = "cover(flags 2)" if old[2] == 2 else "flags %x" % old[2]
        cuts[(kind, cover)] += 1
        if not whole:
            cut_all.append((t, th, hex(s), hex(old[0]), old[1], hex(st), hex(la), cover, "frag9" if old[3] else "-", old[4]))
            if old[3]:
                cut_frag9.append((t, th, hex(s), hex(old[0]), hex(st), hex(la), cover))
            old_v = remove(s)
            if s < st:
                insert(s, st - 1, old_v[1], old_v[2], old_v[4], old_v[3])
            if old_v[0] > la:
                insert(la + 1, old_v[0], old_v[1], old_v[2], old_v[4], old_v[3])
        else:
            remove(s)
    else:
        remove(s)
print("cut443: %s: %d unmap events with bo=0 (REPLACE/CLEAR pieces)" % (path, nrep))
for k, v in sorted(cuts.items(), key=lambda x: -x[1]):
    print("  ", k, v)
print("cuts of a mapping that had a VALID fragment >= 9 write since its map: %d" % len(cut_frag9))
for c in cut_frag9[:20]:
    print("   t %s %s old [%s, %s] cut [%s, %s] %s" % c)
print("every cut: t, thread, old mapping [start, last] (pages), old bo, cut [start, last], kind, frag9, old map time")
for c in cut_all[:40]:
    print("   t %s %s old [%s, %s] bo %s cut [%s, %s] %s %s mapped at %s" % c)
