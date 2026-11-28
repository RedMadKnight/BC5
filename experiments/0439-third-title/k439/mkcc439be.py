#!/usr/bin/env python3
# BC5 exp 0439 (tag va439c2, 11-27, exp 0443's report on k8u): the coalescer never builds a mapping that covers a whole
# 2-MiB-aligned block. exp 0443 (cut443.py over trace-k8u): one coalesced mapping (three 128-KiB views of one BO, VA
# 0x9021880000) was later cut by REPLACEs of single views; under 0006/0007 a cut of a mapping the kernel wrote as a 2-MiB
# PDE-as-PTE leaves the remainder invalid under jobs in flight (this one was not one; 258-993 such entries exist per run).
# A run is flushed before it would cross a 2-MiB VA boundary or reach 2 MiB, so every coalesced op lies inside one
# aligned 2-MiB block and is smaller than it: the kernel cannot write it as one 2-MiB entry (TODO(verify): amdgpu_vm_pt.c,
# a huge entry needs the range to cover the whole block, as read in exp 0443's kit). A cut stays possible (the title
# releases views one by one); under 0008 at 3 it takes the stock path (exp 0443: a possible stall, no fault).
# Usage: python3 mkcc439be.py <backend/src/direct.cpp>   (after mkvd439be.py)
import sys

P = sys.argv[1]
s = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')
assert '(tag va439c2)' not in s and '(tag va439c)' in s
A = '''    if (mapop && p.on && p.dev == dev && p.bo == bo && p.ops == ops && p.flags == flags && p.addr + p.size == addr && p.off + p.size == offset) {'''
B = '''    if (mapop && p.on && p.dev == dev && p.bo == bo && p.ops == ops && p.flags == flags && p.addr + p.size == addr && p.off + p.size == offset &&
        (p.addr >> 21) == ((addr + size - 1) >> 21) && p.size + size < (2ull << 20)) { // tag va439c2: inside one 2-MiB block, below 2 MiB'''
assert s.count(A) == 1, s.count(A)
s = s.replace(A, B)
if crlf:
    s = s.replace('\n', '\r\n')
open(P, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkcc439be: patched', P)
