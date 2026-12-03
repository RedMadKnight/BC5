#!/usr/bin/env python3
# BC5 kit mca1 (the memory-copy audit of 2026-11-30, notes/mem-copy-audit/PLAN.md proposal 1): diagnostic work that
# still runs in the lean build, compiled out of it. Not a switch: two compile-outs under BC5_LEAN, no word, no change
# to the normal build's text after preprocessing, nothing keyed to a title.
# Usage: python3 mkmca_unit.py <dir>      (<dir>/bc5LleAgc.cpp, the shared unit of main f6f7604a or a later one that
#                                          still has the two anchors; LF or CRLF, kept as found)
# A second run is refused (the file already names the kit).
#
# Item 1a, the memory line (lines of the unit at f6f7604a: 10757-10764, thread body 10739-10756).
#   Today: the word BC5_DIRECT_MEM_LINE is read through BC5_DIAG_ENV, which is a null pointer in lean, and "unset"
#   means ON. So lean starts a thread that every 10 s reads /proc/meminfo, /proc/pressure/memory and two GTT sysfs
#   files, parses and formats a line, and hands it to journal(), which returns at once in lean (g_dump_dir is empty,
#   line 1877). Guard it gets: #ifdef BC5_LEAN -> `on` is false, the thread is not started.
# Item 1c, the first LOAD_SH_REG_INDEX read in submit_now (15015-15035).
#   Today: every (offset, value) pair of every LOAD_SH_REG_INDEX table is read from guest memory to ask
#   loop_bound_copy, which returns 0 in lean (its two words are read through BC5_DIAG_ENV, 14304 and 14352), and to
#   track the program and user data; the block at 15050-15057 then reads the same table again and tracks the same
#   registers (and USER_DATA_4/5 besides) for tables of up to 4,096 pairs. Guard it gets: in lean the first read
#   runs only for a table of more than 4,096 pairs, the one case the second read leaves out; for every other table
#   the second read alone gives the same pgm and ud values (same table, same order, same registers).
# Listed, NOT changed by this kit (README section 3 says why): the clock reads that feed only journal lines.
import hashlib
import os
import sys

assert len(sys.argv) == 2, 'usage: mkmca_unit.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
rawb = open(path, 'rb').read()
print('mkmca_unit: %s md5 %s' % (name, hashlib.md5(rawb).hexdigest()))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'mca1' not in raw, name + ': already applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:80], s.count(a), count)
    return s.replace(a, b)


# the facts the two compile-outs rest on, checked in the file that is being patched
assert s.count('#define BC5_DIAG_ENV(name)') == 0 and '#include "bc5/env_rule.hpp"' in s, 'BC5_DIAG_ENV is not taken from bc5/env_rule.hpp'
assert '\tif (g_dump_dir.empty() || !::Log::Bc5LoggingOn()) { // BC5: the session\'s logging switch\n\t\treturn;\n' in s, 'journal() no longer returns at once without a dump directory'
assert 'const char* e = BC5_DIAG_ENV("BC5_DIRECT_LOOP_BOUND");' in s and 'const char* e = BC5_DIAG_ENV("BC5_DIRECT_BVH_MISS");' in s, 'loop_bound_copy\'s words are no longer diagnostic words'

# 1a. the memory line
a = '''\t\tconst char* e  = BC5_DIAG_ENV("BC5_DIRECT_MEM_LINE");
\t\tconst bool  on = e == nullptr || *e == 0 || std::strcmp(e, "0") != 0;
'''
b = '''#ifdef BC5_LEAN
\t\tconst bool on = false; // kit mca1: lean writes no journal, so the line's four kernel files are not read for nothing
#else
\t\tconst char* e  = BC5_DIAG_ENV("BC5_DIRECT_MEM_LINE");
\t\tconst bool  on = e == nullptr || *e == 0 || std::strcmp(e, "0") != 0;
#endif
'''
s = rep(s, a, b)

# 1c. the first LOAD_SH_REG_INDEX read
a = '''\t\t\tif (type == 3 && op == 0x63 && len >= 5 && (ib[q + 3] >> 31u) != 0) { // experiment 0050: LOAD_SH_REG_INDEX pairs
'''
b = '''#ifdef BC5_LEAN
\t\t\t// kit mca1: loop_bound_copy cannot be configured in lean, and the read below tracks the same registers for
\t\t\t// tables of up to 4,096 pairs; this read is kept for the longer ones only
\t\t\tif (type == 3 && op == 0x63 && len >= 5 && (ib[q + 3] >> 31u) != 0 && (ib[q + 4] & 0x3fffu) > 4096) {
#else
\t\t\tif (type == 3 && op == 0x63 && len >= 5 && (ib[q + 3] >> 31u) != 0) { // experiment 0050: LOAD_SH_REG_INDEX pairs
#endif
'''
s = rep(s, a, b)
# the second read must still be there, with its bound, right behind
i = s.index('(ib[q + 4] & 0x3fffu) > 4096) {')
tail = s[i:i + 4000]
assert 'if (ta != 0 && tn != 0 && tn <= 4096 && covered_sorted(*maps_p, ta, static_cast<uint64_t>(tn) * 8)) {' in tail, 'the second LOAD_SH_REG_INDEX read (tn <= 4096) is not behind the first'
assert 'for (uint32_t k = 0; k < tn; k++) sh_reg(t[2 * k] & 0xffffu, t[2 * k + 1]);' in tail, 'the second read no longer feeds sh_reg'

assert s.count('\n#if') - n0[0] == 2 and s.count('\n#endif') - n0[1] == 2, name + ': the #if / #endif balance is not +2 / +2'
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(path, 'wb').write(outb)
print('mkmca_unit: wrote %s md5 %s (%s line ends kept): the memory line and the first LOAD_SH_REG_INDEX read are compiled out of lean' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF'))
