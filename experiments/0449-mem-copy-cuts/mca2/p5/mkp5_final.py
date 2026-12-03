#!/usr/bin/env python3
# BC5 kit mca2, part p5, the form AFTER ACCEPTANCE: applied to the ORIGINAL unit (not on top of mkp5.py's test form).
# heap_guards_apply takes ONE snapshot of the device's kept sorted mapping index (Device::sorted_mappings, exp 0438
# A2) where it copied the whole mapping list and sorted the copy; scratch_fill walks that snapshot together with the
# zero pieces the pass adds. The copy, the sort, have_insert, the word BC5_MCA_MAPS_INDEX and the compare word are
# gone. No word is read.
# Usage: python3 mkp5_final.py <dir holding bc5LleAgc.cpp>
#   <dir>/bc5LleAgc.cpp is patched in place (LF or CRLF kept); <dir>/../bc5/mca2_p5.hpp is installed: p5.hpp beside
#   this file without its test-form sections (the word, the counters, the compare).
# A second run is refused, and so is a unit that carries the test form.
# Size: the unit loses 12 lines (5 -> 3 at have_insert, 11 -> 1 at the walk, 2 -> 1 at the copy + sort, +1 include);
# the header is 65 lines, so the tree as a whole grows by 53 lines: the merged walk over (snapshot, added
# pieces) is more text than the loop over one vector that it replaces. What goes at run time is in NOTES-p5.md (d).
import hashlib
import os
import sys

assert len(sys.argv) == 2, 'usage: mkp5_final.py <dir>'
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
rawb = open(path, 'rb').read()
print('mkp5_final: %s md5 %s' % (name, hashlib.md5(rawb).hexdigest()))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'mca2 (p5)' not in raw and 'mca2_p5' not in raw and 'mca2 p5' not in raw, name + ': already applied, or it carries the test form (the file names mca2 p5): give the original unit'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'), s.count('\n'))
K = ' // kit mca2 (p5)'


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:90], s.count(a), count)
    return s.replace(a, b)


# ---- the facts, as in mkp5.py
assert s.count('scratch_fill(') == 2 and s.count('have_insert(') == 2, 'scratch_fill or have_insert has another caller'
assert s.count('heap_guards_apply()') == 2, 'heap_guards_apply has another caller'
call = s.index('\tif (!guard0412_defer_apply()) heap_guards_apply();')
lock = s.rindex('\tstd::unique_lock<std::mutex> lock(g_dev_mutex);\n', 0, call)
assert '\n}\n' not in s[lock:call], 'heap_guards_apply is no longer called in the function that holds g_dev_mutex'
assert s.count('g_dev->sorted_mappings()') >= 10, 'the unit does not read Device::sorted_mappings()'
i0 = s.index('static void heap_guards_apply() {\n')
body = s[i0:s.index('\n}\n', i0)]
assert body.count('have') == 5 and body.count('have.size()') == 1 and body.count('scratch_fill(end, end + guard, have);') == 1, 'heap_guards_apply reads its list in another place'
j0 = s.index('static void scratch_fill(uint64_t lo, uint64_t hi, std::vector<bc5::direct::Mapping>& have) {\n')
fbody = s[j0:s.index('\n}\n', j0)]
assert fbody.count('have') == 6, 'scratch_fill reads its list in another place'

# ---- the header: p5.hpp without its test-form sections
hdr_dir = os.path.join(D, '..', 'bc5')
assert os.path.isdir(hdr_dir), 'no directory %s for the header' % hdr_dir
h = open(os.path.join(HERE, 'p5.hpp'), 'rb').read().decode('utf-8')
assert '\r' not in h
BEG, END = '// ---- kit mca2 (p5) test form only: begin\n', '// ---- kit mca2 (p5) test form only: end\n'
assert h.count(BEG) == 2 and h.count(END) == 2
while BEG in h:
    i = h.index(BEG)
    j = h.index(END, i)
    h = h[:i] + h[j + len(END):]
assert 'getenv' not in h and 'BC5_MCA' not in h and 'check' not in h and 'atomic' not in h, 'the final header still holds test-form text'
h = h.replace('\n\n\n', '\n\n')
hb = h.encode('utf-8')
open(os.path.join(hdr_dir, 'mca2_p5.hpp'), 'wb').write(hb)

# ---- the edits
a = '#include "bc5/anon_sync.hpp" // experiment 0415 (as415)\n'
s = rep(s, a, a + '#include "bc5/mca2_p5.hpp"' + K + ': the view of the kept mapping index for heap_guards_apply\n')

a = '''// Experiment 0156: the mapping list a learned pass works on stays sorted by address, so
// scratch_fill finds a window's holes in one pass instead of sorting the list per window.
static void have_insert(std::vector<bc5::direct::Mapping>& have, bc5::direct::Mapping m) {
\thave.insert(std::upper_bound(have.begin(), have.end(), m, [](const bc5::direct::Mapping& a, const bc5::direct::Mapping& b) { return a.va < b.va; }), m);
}
'''
b = ('// Experiment 0156: the mapping list a pass works on is sorted by address, so scratch_fill finds a window\'s holes in one\n'
     '// pass. Kit mca2 (p5): the list is one snapshot of the device\'s kept index plus the zero pieces the pass adds.\n'
     'using HaveView = bc5::mca2p5::View<bc5::direct::MappingIndex, bc5::direct::Mapping>;' + K + '\n')
s = rep(s, a, b)

a = 'static void scratch_fill(uint64_t lo, uint64_t hi, std::vector<bc5::direct::Mapping>& have) {\n'
s = rep(s, a, 'static void scratch_fill(uint64_t lo, uint64_t hi, HaveView& have) {' + K + '\n')

a = '''\t{
\t\tuint64_t cur = lo; // `have` is sorted by address (have_insert)
\t\tfor (const auto& m: have) {
\t\t\tif (m.va >= hi) break;
\t\t\tif (m.va + m.size <= lo) continue;
\t\t\tif (m.va > cur) pieces.emplace_back(cur, m.va);
\t\t\tif (m.va + m.size > cur) cur = m.va + m.size;
\t\t\tif (cur >= hi) break;
\t\t}
\t\tif (cur < hi) pieces.emplace_back(cur, hi);
\t}
'''
s = rep(s, a, '\tbc5::mca2p5::holes(lo, hi, have, pieces);' + K + ': the same walk, over the kept index and the pieces of this pass\n')

a = '\t\t\thave_insert(have, {pa, n});\n'
s = rep(s, a, '\t\t\thave.insert({pa, n});' + K + '\n')

a = ('\tstd::vector<bc5::direct::Mapping> have = g_dev->mappings();\n'
     '\tstd::sort(have.begin(), have.end(), [](const bc5::direct::Mapping& a, const bc5::direct::Mapping& b) { return a.va < b.va; });\n')
s = rep(s, a, '\tHaveView have {g_dev->sorted_mappings(), {}};' + K + ': ONE snapshot of the kept sorted index (exp 0438 A2), no copy and no sort; taken after the releases above\n')

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'), s.count('\n'))
assert n1[0] == n0[0] and n1[1] == n0[1], name + ': the #if / #endif counts changed'
assert n1[2] - n0[2] == n1[3] - n0[3], name + ': the brace balance changed (%d / %d)' % (n1[2] - n0[2], n1[3] - n0[3])
assert n1[4] - n0[4] == -12, name + ': the unit did not lose 12 lines (%d)' % (n1[4] - n0[4])
assert 'have_insert' not in s and 'g_dev->mappings();\n\tstd::sort' not in s
added = [l for l in s.split('\n') if 'kit mca2 (p5)' in l.lower()]
assert len(added) == 7, 'expected 7 lines of the kit, found %d' % len(added)
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(path, 'wb').write(outb)
print('mkp5_final: wrote %s md5 %s (%s line ends kept; %d lines fewer; %d lines name the kit); header mca2_p5.hpp %d lines md5 %s' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF', n0[4] - n1[4], len(added), hb.count(b'\n'), hashlib.md5(hb).hexdigest()))
