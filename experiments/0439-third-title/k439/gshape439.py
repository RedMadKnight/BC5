#!/usr/bin/env python3
# BC5 exp 0439 (tag gs439, 11-27): the shapes of game-main's hot guest code, without printing the code.
#   capture (root, beside a run, at about second 60):  gshape439.py grab <pid> <out.bin>
#     reads +-256 bytes at each address of ADDRS from /proc/<pid>/mem into <out.bin> (mode 600; records: u64 address,
#     u32 length, bytes); nothing else is read.
#   shapes:  gshape439.py shapes <out.bin>
#     disassembles each window with objdump (x86-64) from the window's start and from the first offsets that land on the
#     sampled address, and prints only: whether the address is an instruction start, the loop around it (backward jumps
#     to at or before it within 0x200 bytes), its mnemonic sequence without operands, and counts: memory reads, stores,
#     pause, lock/xchg, rep, calls; for a loop with one memory read and no store, whether that read's operand is the same
#     in every pass (a register base not written in the loop): the shape of a poll.
# Nothing of the code (bytes, operands, constants) is printed. Keep out.bin under ~/bc5-data (never in git).
import os
import re
import struct
import subprocess
import sys
import tempfile

ADDRS = [0x900d61f82, 0x900e245b2, 0x9011d26e2, 0x900ec6780]
W = 256


def grab(pid, out):
    fd = os.open('/proc/%d/mem' % pid, os.O_RDONLY)
    with open(out, 'wb') as f:
        os.fchmod(f.fileno(), 0o600)
        for a in ADDRS:
            b = os.pread(fd, 2 * W, a - W)
            f.write(struct.pack('<QI', a - W, len(b)) + b)
    os.close(fd)
    print('gs439: %d windows written to %s' % (len(ADDRS), out))


def dis(base, data):
    with tempfile.NamedTemporaryFile(delete=False) as t:
        t.write(data)
        n = t.name
    try:
        o = subprocess.run(['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64', '--adjust-vma=%d' % base, n],
                           capture_output=True, text=True).stdout
    finally:
        os.unlink(n)
    L = []
    for line in o.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\s+(?:[0-9a-f]{2} )+\s*(\S+)\s*(.*)', line)
        if m:
            L.append((int(m.group(1), 16), m.group(2), m.group(3)))
    return L


def shapes(path):
    d = open(path, 'rb').read()
    p = 0
    while p < len(d):
        start, n = struct.unpack_from('<QI', d, p)
        p += 12
        data = d[p:p + n]
        p += n
        a = start + W
        L = None
        for off in range(0, W):  # the first sweep that lands on the address
            cand = dis(start + off, data[off:])
            if any(x[0] == a for x in cand):
                L = cand
                break
        if L is None:
            print('== %#x: no sweep lands on it (not an instruction start in this memory)' % a)
            continue
        loops = []
        for x in L:
            m = re.match(r'(0x[0-9a-f]+)', x[2])
            if x[1].startswith('j') and m and x[0] >= a:
                t = int(m.group(1), 16)
                if a - 0x200 <= t <= a:
                    loops.append((t, x[0]))
        if not loops:
            near = [x[1] for x in L if a - 0x20 <= x[0] <= a + 0x20]
            print('== %#x: no loop back to it; nearby: %s' % (a, ' '.join(near)))
            continue
        lo = min(t for t, _ in loops)
        hi = min(j for t, j in loops if t == lo)
        body = [x for x in L if lo <= x[0] <= hi]
        reads = [x for x in body if '(' in x[2] and not x[1].startswith('lea') and not (x[1].startswith('mov') and '(' in x[2].split(',')[-1])]
        stores = [x for x in body if '(' in x[2].split(',')[-1] and not x[1].startswith(('lea', 'cmp', 'test'))]
        written = set()
        for x in body:
            ops = x[2].split(',')
            if len(ops) >= 2 and '(' not in ops[-1]:
                written.add(ops[-1].strip())
        same = None
        if len(reads) == 1 and not stores:
            m = re.search(r'\((%\w+)', reads[0][2])
            same = m is not None and m.group(1) not in written
        print('== %#x: loop of %d insns: %s' % (a, len(body), ' '.join(x[1] for x in body)))
        print('   reads %d, stores %d, pause %s, lock/xchg %s, rep %s, calls %d%s' % (
            len(reads), len(stores), any(x[1] == 'pause' for x in body), any(x[1].startswith(('lock', 'xchg', 'cmpxchg')) for x in body),
            any(x[1].startswith('rep') for x in body), sum(1 for x in body if x[1].startswith('call')),
            '' if same is None else ('; ONE read from an address the loop does not change: a poll' if same else '; one read, its base changes: a walk')))


if __name__ == '__main__':
    if sys.argv[1] == 'grab':
        grab(int(sys.argv[2]), sys.argv[3])
    else:
        shapes(sys.argv[2])
