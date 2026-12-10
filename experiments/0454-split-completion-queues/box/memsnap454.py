#!/usr/bin/env python3
# exp 0454 (tag ms454): read the Render Thread's spin target through /proc/<pid>/mem, with no ptrace stop.
# E1 (2026-12-08): the Render Thread loops at 0x903f768d6 while a virtual method (slot +0x38) of the title object at
# r15 = 0x12000054d0 returns non-zero (vtable 0x90926a038). This script, given an object address (default E1's):
#   1. reads the object (0x100 bytes) and its vtable pointer;
#   2. reads the method at [vtable + 0x38] (0x200 bytes of code) and disassembles it with objdump (binary, x86-64, intel);
#   3. lists the method's loads relative to rdi (the object: the loop does `mov rdi, r15`), and one level deeper for a
#      register loaded from [rdi+X] and then dereferenced;
#   4. samples those words, and the whole object, N times over about 1 s.
# Prints "ms454: need-registers" when the object does not hold a readable vtable pointer (the caller then may take one
# short gdb attach for r15). Read-only; never writes to the process.
# usage: memsnap454.py <pid> [object hex] [samples]
#        memsnap454.py <pid> words <hex,hex,...> [samples]   (2026-12-08: sample given words only, e.g. a loop's operands)
import re
import subprocess
import sys
import tempfile
import time

pid = int(sys.argv[1])
mem = open("/proc/%d/mem" % pid, "rb", buffering=0)
if len(sys.argv) > 3 and sys.argv[2] == "words":
    ws = [int(x, 16) for x in sys.argv[3].split(",") if x]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    for k in range(n):
        vals = []
        for a in ws:
            try:
                mem.seek(a)
                b = mem.read(16)
                vals.append("0x%x=0x%x,0x%x" % (a, int.from_bytes(b[:8], "little"), int.from_bytes(b[8:], "little")))
            except OSError:
                vals.append("0x%x=?" % a)
        print("ms454: words sample %d t %.3f: %s" % (k, time.monotonic(), " ".join(vals)))
        time.sleep(0.1)
    sys.exit(0)
obj = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x12000054D0
n = int(sys.argv[3]) if len(sys.argv) > 3 else 10


def rd(a, k):
    try:
        mem.seek(a)
        return mem.read(k)
    except OSError:
        return None


def q(b, i=0):
    return int.from_bytes(b[i:i + 8], "little")


o = rd(obj, 0x100)
if o is None:
    print("ms454: need-registers (object 0x%x unreadable)" % obj)
    sys.exit(0)
vt = q(o)
slot = rd(vt + 0x38, 8) if vt else None
if slot is None:
    print("ms454: need-registers (object 0x%x: first word 0x%x is no readable vtable)" % (obj, vt))
    sys.exit(0)
fn = q(slot)
code = rd(fn, 0x200)
print("ms454: object 0x%x vtable 0x%x method[+0x38] 0x%x code %s" % (obj, vt, fn, "read" if code else "UNREADABLE"))
print("ms454: object words: " + " ".join("+%02x=0x%x" % (i, q(o, i)) for i in range(0, 0x100, 8) if q(o, i)))
loads = []  # (description, address)
if code:
    with tempfile.NamedTemporaryFile(suffix=".bin") as f:
        f.write(code)
        f.flush()
        dis = subprocess.run(["objdump", "-D", "-b", "binary", "-m", "i386:x86-64", "-M", "intel",
                              "--adjust-vma=0x%x" % fn, f.name], capture_output=True, text=True).stdout
    regs = {"rdi": obj}  # what a register holds when known: rdi = the object at entry
    for line in dis.splitlines():
        m = re.match(r"\s*([0-9a-f]+):\s+(?:[0-9a-f]{2} )+\s*(.*)$", line)
        if not m:
            continue
        a, ins = int(m.group(1), 16), m.group(2).strip()
        print("ms454:   0x%x: %s" % (a, ins))
        mm = re.search(r"\[(r[a-z0-9]+)(?:\+0x([0-9a-f]+))?\]", ins)
        if mm and mm.group(1) in regs:
            ea = regs[mm.group(1)] + (int(mm.group(2), 16) if mm.group(2) else 0)
            loads.append(("0x%x %s" % (a, ins), ea))
            dst = re.match(r"mov\s+(r[a-z0-9]+),QWORD PTR", ins)
            if dst:  # one level deeper: the loaded pointer's value now
                b = rd(ea, 8)
                if b is not None:
                    regs[dst.group(1)] = q(b)
        elif re.match(r"mov\s+(r[a-z0-9]+),", ins):
            regs.pop(re.match(r"mov\s+(r[a-z0-9]+),", ins).group(1), None)
        if ins.startswith("ret") or ins.startswith("jmp "):
            break
for d, ea in loads:
    print("ms454: load %s -> 0x%x" % (d, ea))
for k in range(n):  # the samples: every load's word and the object's words
    t = time.monotonic()
    vals = []
    for d, ea in loads:
        b = rd(ea, 8)
        vals.append("0x%x=%s" % (ea, "?" if b is None else "0x%x" % q(b)))
    ob = rd(obj, 0x100) or b""
    print("ms454: sample %d t %.3f: %s | object %s" % (k, t, " ".join(vals), " ".join("+%02x=0x%x" % (i, q(ob, i)) for i in range(0, len(ob), 8) if q(ob, i))))
    time.sleep(0.1)
