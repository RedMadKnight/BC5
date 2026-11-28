#!/usr/bin/env python3
# BC5 exp 0439 (tag gs439w, 11-27, the top session's order (a)): what game-main's three spin loops read, as DATA only.
#   (root, beside a NORMAL-build run)  python3 -I gwatch439.py <pid> [samples=6] [seconds=20]
# Reads the three loops' code from /proc/<pid>/mem (kept in memory, never printed), finds each loop's memory reads, attaches
# gdb with a hardware breakpoint on each loop address, and at each hit (up to <samples> per loop, any thread; the thread's
# name kept) computes every read's effective address from the registers and reads 8 bytes there; then detaches (also at
# the time bound, by interrupting itself). Prints only data: per loop and read k the threads seen, the address, its values
# over the samples, and what the address is (its /proc/<pid>/maps name; ON THE LABEL PAGE for 0x2000008000-0x200000ffff).
# Raw hits (data only) stay under ~/bc5-data/priv (mode 700). Nothing of the code (bytes, operands, constants) is printed.
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gshape439 import W, dis  # noqa: E402

WATCH = [0x900d61f82, 0x900e245b2, 0x9011d26e2]
REGS = ['rax', 'rbx', 'rcx', 'rdx', 'rsi', 'rdi', 'rbp', 'rsp', 'r8', 'r9', 'r10', 'r11', 'r12', 'r13', 'r14', 'r15']
OPND = re.compile(r'(-?0x[0-9a-f]+)?\((%\w+)?(?:,(%\w+)(?:,(\d))?)?\)')


def loop_reads(pid):
    fd = os.open('/proc/%d/mem' % pid, os.O_RDONLY)
    out = {}
    for a in WATCH:
        start = a - W
        data = os.pread(fd, 2 * W, start)
        L = None
        for off in range(0, W):
            cand = dis(start + off, data[off:])
            if any(x[0] == a for x in cand):
                L = cand
                break
        reads = []
        if L is not None:
            loops = []
            for x in L:
                m = re.match(r'(0x[0-9a-f]+)', x[2])
                if x[1].startswith('j') and m and x[0] >= a and a - 0x200 <= int(m.group(1), 16) <= a:
                    loops.append((int(m.group(1), 16), x[0]))
            if loops:
                lo = min(t for t, _ in loops)
                hi = min(j for t, j in loops if t == lo)
                for i, x in enumerate(L):
                    if not (lo <= x[0] <= hi) or x[1].startswith(('lea', 'nop')) or '(' not in x[2]:
                        continue
                    ops = x[2].split(',')
                    # AT&T: the destination is the last operand; a memory operand before it is a read; cmp/test read both
                    srcs = [o for o in ops[:-1] if '(' in o]
                    if x[1].startswith(('cmp', 'test')) and '(' in ops[-1]:
                        srcs.append(ops[-1])
                    for o in srcs:
                        m = OPND.search(o)
                        if not m:
                            continue
                        nxt = L[i + 1][0] if i + 1 < len(L) else 0
                        reads.append((int(m.group(1) or '0', 16), (m.group(2) or '').lstrip('%'), (m.group(3) or '').lstrip('%'), int(m.group(4) or '1'), nxt))
        out[a] = reads
    os.close(fd)
    return out


GDB = r'''
import gdb, json, os, signal, threading
SPEC = json.loads(%r)
N = %d
REGS = json.loads(%r)
hits = {}
def ea(r, regs):
    disp, base, index, scale, nxt = r
    if base == 'rip':
        return (nxt + disp) & 0xffffffffffffffff
    v = disp
    if base: v += regs.get(base, 0)
    if index: v += regs.get(index, 0) * scale
    return v & 0xffffffffffffffff
class BP(gdb.Breakpoint):
    def stop(self):
        a = self.location.lstrip('*')
        h = hits.setdefault(a, [])
        if len(h) < N:
            regs = {}
            for n in REGS:
                try: regs[n] = int(gdb.parse_and_eval('$' + n)) & 0xffffffffffffffff
                except Exception: pass
            vals = []
            for r in SPEC.get(a, []):
                e = ea(r, regs)
                try: v = int.from_bytes(bytes(gdb.selected_inferior().read_memory(e, 8)), 'little')
                except Exception: v = None
                vals.append([e, v])
            h.append({'thr': gdb.selected_thread().name, 'reads': vals})
        return all(len(hits.get(k, [])) >= N for k in SPEC)
gdb.execute('set pagination off')
gdb.execute('set confirm off')
bps = [BP('*' + a, type=gdb.BP_HARDWARE_BREAKPOINT, internal=True) for a in SPEC]
t = threading.Timer(%d, lambda: os.kill(os.getpid(), signal.SIGINT))
t.start()
try:
    gdb.execute('continue')
except Exception:
    pass
t.cancel()
for b in bps:
    b.delete()
json.dump(hits, open(%r, 'w'))
gdb.execute('detach')
'''


def main():
    pid = int(sys.argv[1])
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    seconds = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    reads = loop_reads(pid)
    spec = {hex(a): reads[a] for a in WATCH}
    base = os.path.expanduser('~/bc5-data/priv')
    os.makedirs(base, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='gs439w-', dir=base)
    os.chmod(tmp, 0o700)
    res = os.path.join(tmp, 'hits.json')
    gs = os.path.join(tmp, 'w.py')
    with open(gs, 'w') as f:
        f.write(GDB % (json.dumps(spec), samples, json.dumps(REGS), seconds, res))
    subprocess.run(['gdb', '-q', '-batch', '-p', str(pid), '-x', gs], capture_output=True, text=True, timeout=seconds + 60)
    os.unlink(gs)  # it holds the operands
    hits = json.load(open(res)) if os.path.exists(res) else {}
    maps = []
    for line in open('/proc/%d/maps' % pid):
        f = line.split()
        lo, hi = (int(x, 16) for x in f[0].split('-'))
        maps.append((lo, hi, f[5] if len(f) > 5 else '(anonymous)'))

    def what(e):
        for lo, hi, n in maps:
            if lo <= e < hi:
                return n + (' ON THE LABEL PAGE' if 0x2000008000 <= e < 0x2000010000 else '')
        return 'not mapped'
    for a in WATCH:
        h = hits.get(hex(a), [])
        print('== loop at %#x: %d hits, threads %s, %d memory reads per pass' % (a, len(h), sorted({x['thr'] for x in h}), len(reads[a])))
        for k in range(len(reads[a])):
            seen = [x['reads'][k] for x in h if k < len(x['reads'])]
            for e in sorted({s[0] for s in seen})[:3]:
                vals = [s[1] for s in seen if s[0] == e]
                print('   read %d: address %#x (%s), values %s' % (k, e, what(e), ' '.join('?' if v is None else '%#x' % v for v in vals)))
    print('gs439w: raw hits in %s (data only)' % res)


if __name__ == '__main__':
    main()
