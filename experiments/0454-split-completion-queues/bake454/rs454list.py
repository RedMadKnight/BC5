#!/usr/bin/env python3
# exp 0454 bake acceptance: the rs454 lines of one normal run's log (the play log, the emulator's stderr).
#   changed packets the CPU acts on: count by opcode (job header bits 15:8) and kind; the WRITE_DATA (0x37) ones listed
#   with whether only the payload changed (job header == guest header now) or the header too
#   changed packets not acted on by the CPU: counted
#   the last cost line: copies, bytes, ns, and bytes/s and ns/s over its t
# usage: rs454list.py <play log>
import collections
import re
import sys

ln = re.compile(r"tag rs454\): (\d+) of (\d+) replayed packets differ .*dword (\d+) of a (\d+)-dword entry, kind (\S+), "
                r"job header 0x([0-9a-f]{8}), guest header now 0x([0-9a-f]{8}), mark (\d), (the CPU acts on it|not acted on by the CPU); "
                r"changed packets the CPU acts on: (\d+)\)")
cost = re.compile(r"tag rs454\): cost: (\d+) job copies, (\d+) bytes, (\d+) ns \(([0-9.]+) ns per KiB\) by t ([0-9.]+) s")
acts = collections.Counter()
other = collections.Counter()
wd = []
last_k = last_read = last_cpu = 0
last_cost = None
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    m = ln.search(line)
    if m:
        k, rd, dw, n, kind, jh, gh, mark, act, cpu = m.groups()
        op = (int(jh, 16) >> 8) & 0xff
        last_k, last_read, last_cpu = int(k), int(rd), int(cpu)
        if act.startswith("the CPU"):
            acts[(op, kind)] += 1
            if op == 0x37:
                wd.append("dword %s of %s, kind %s, job header 0x%s, guest 0x%s: %s" % (dw, n, kind, jh, gh, "payload only" if jh == gh else "header too"))
        else:
            other[(op, mark)] += 1
        continue
    m = cost.search(line)
    if m:
        last_cost = m.groups()
print("changed packets (last line): %d of %d replayed; the CPU acts on %d" % (last_k, last_read, last_cpu))
print("listed lines the CPU acts on, by opcode/kind: " + (", ".join("0x%02x %s: %d" % (o, k, c) for (o, k), c in sorted(acts.items())) or "none"))
print("sampled lines not acted on by the CPU, by opcode/mark: " + (", ".join("0x%02x m%s: %d" % (o, mk, c) for (o, mk), c in sorted(other.items())) or "none"))
print("WRITE_DATA the CPU acts on: %d (payload only %d)" % (len(wd), sum(1 for w in wd if w.endswith("payload only"))))
for w in wd[:40]:
    print("  " + w)
if last_cost:
    c, b, ns, kib, t = last_cost
    t = float(t)
    print("cost: %s copies, %s bytes, %s ns, %s ns/KiB by t %.1f s: %.2f MB/s, %.2f ms/s" % (c, b, ns, kib, t, int(b) / t / 1e6 if t else 0, int(ns) / t / 1e6 if t else 0))
else:
    print("cost: no line")
