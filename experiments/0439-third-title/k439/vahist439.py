#!/usr/bin/env python3
# BC5 exp 0439 (tag va439l, 11-26 night): one page's history from a BC5_0439_VA_LOG file.
# Prints every logged GPU VA op whose range covers the address, in order, with the state it leaves (mapped to a BO,
# PRT pages, or unmapped), the op's return value, the caller's line in direct.cpp, whether a job was in flight, and the
# nearest marker before it (emulator time, watchdog records). Ends with the page's state at the end of the log; a page no
# op ever covered is reported as never mapped (by BC5's VA ops of this log).
# Usage: python3 vahist439.py <va-log> <address in hex> [--all-markers]
import re
import sys

OPLINE = re.compile(r'^(\d+\.\d+) (\d+) (\w+) va 0x([0-9a-f]+) size 0x([0-9a-f]+) flags 0x([0-9a-f]+) bo (\S+) off 0x([0-9a-f]+) '
                    r'rc (-?\d+) busy (\d)(?: line (\d+))?')
MARK = re.compile(r'^(\d+\.\d+) (\d+) MARK (.*) emu (-?[\d.]+)')


def main():
    if len(sys.argv) < 3:
        print(__doc__ if __doc__ else 'usage: vahist439.py <va-log> <address>')
        sys.exit(2)
    path, addr = sys.argv[1], int(sys.argv[2], 16)
    all_marks = '--all-markers' in sys.argv
    last_mark = None
    hits = []
    state = 'never mapped'
    with open(path, errors='replace') as f:
        for line in f:
            m = MARK.match(line)
            if m:
                last_mark = (m.group(1), m.group(3), m.group(4))
                if all_marks:
                    print('  marker %s: %s (emu %s s)' % (m.group(1), m.group(3), m.group(4)))
                continue
            m = OPLINE.match(line)
            if not m:
                continue
            t, rt, op, va, size, flags, bo, off, rc, busy, src = m.groups()
            va, size, flags = int(va, 16), int(size, 16), int(flags, 16)
            if not (va <= addr < va + size):
                continue
            nobo = bo in ('(nil)', '0', '0x0')
            if op in ('MAP', 'REPLACE') and not nobo:
                new = 'mapped to bo %s (+0x%x, flags 0x%x)' % (bo, int(off, 16) + (addr - va), flags)
            elif op == 'REPLACE' and nobo:
                # BC5 issues REPLACE with no BO only with AMDGPU_VM_PAGE_PRT (mode 4, PRT windows)
                new = 'PRT pages (flags 0x%x)' % flags
            elif op == 'MAP' and nobo:
                new = 'PRT window (flags 0x%x)' % flags
            else:
                new = 'unmapped'
            if int(rc) != 0:
                new = state + ' (op failed rc %s, state unchanged)' % rc
            hits.append((t, op, va, size, flags, bo, rc, busy, src, last_mark, new))
            if int(rc) == 0:
                state = new
    print('page 0x%x (4 KiB page 0x%x) in %s:' % (addr, addr & ~0xfff, path))
    if not hits:
        print('  never covered by any VA op in this log: never mapped by BC5 (from the log\'s first op on)')
        return
    for t, op, va, size, flags, bo, rc, busy, src, mk, new in hits:
        mks = ' [after marker %s: %s, emu %s s]' % (mk[0], mk[1], mk[2]) if mk else ''
        print('  %s %-7s 0x%x+0x%x flags 0x%x bo %s rc %s busy %s line %s -> %s%s' % (t, op, va, size, flags, bo, rc, busy, src or '?', new, mks))
    print('  at the end of the log: %s' % state)


if __name__ == '__main__':
    main()
