# BC5 exp 0451: sample one thread's registers without stopping the rest of the process.
# usage: python3 -I ripsample451.py <tid> <count> <out>
# PTRACE_SEIZE attaches to that thread alone; each sample is PTRACE_INTERRUPT, wait, PTRACE_GETREGS, PTRACE_CONT, then a
# 5 ms pause. Writes one line per sample: rip rsp rax rbx rcx rdx rsi rdi r8..r15, hex. Then the 64 code bytes at the
# most frequent rip (read from /proc/<tid>/mem). Diagnostic only; nothing is written to the process.
import collections
import ctypes
import os
import sys
import time

PTRACE_CONT, PTRACE_GETREGS, PTRACE_DETACH = 7, 12, 17
PTRACE_SEIZE, PTRACE_INTERRUPT = 0x4206, 0x4207
libc = ctypes.CDLL(None, use_errno=True)
libc.ptrace.argtypes = [ctypes.c_long, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p]
libc.ptrace.restype = ctypes.c_long
NAMES = ["r15", "r14", "r13", "r12", "rbp", "rbx", "r11", "r10", "r9", "r8", "rax", "rcx", "rdx", "rsi", "rdi",
         "orig_rax", "rip", "cs", "eflags", "rsp", "ss", "fs_base", "gs_base", "ds", "es", "fs", "gs"]


class Regs(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulong) for n in NAMES]


def pt(req, tid, addr=0, data=0):
    r = libc.ptrace(req, tid, ctypes.c_void_p(addr), ctypes.c_void_p(data))
    if r == -1:
        raise OSError(ctypes.get_errno(), "ptrace %d" % req)
    return r


tid, count, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
WALL = 0x40000000
pt(PTRACE_SEIZE, tid)
rips = collections.Counter()
with open(out, "w") as f:
    for _ in range(count):
        pt(PTRACE_INTERRUPT, tid)
        os.waitpid(tid, WALL)
        r = Regs()
        pt(PTRACE_GETREGS, tid, 0, ctypes.addressof(r))
        pt(PTRACE_CONT, tid)
        rips[r.rip] += 1
        f.write(" ".join("%s=%x" % (n, getattr(r, n)) for n in
                         ("rip", "rsp", "rax", "rbx", "rcx", "rdx", "rsi", "rdi", "r8", "r9", "r10", "r11", "r12",
                          "r13", "r14", "r15")) + "\n")
        time.sleep(0.005)
    pt(PTRACE_INTERRUPT, tid)
    os.waitpid(tid, WALL)
    pt(PTRACE_DETACH, tid)
    for rip, n in rips.most_common(8):
        f.write("# rip %x x%d\n" % (rip, n))
    top = rips.most_common(1)[0][0]
    with open("/proc/%d/mem" % tid, "rb") as m:
        m.seek(top - 32)
        f.write("# code at rip-32: " + m.read(64).hex() + "\n")
