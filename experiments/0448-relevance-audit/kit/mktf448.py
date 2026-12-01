#!/usr/bin/env python3
# BC5 exp 0448 (tag tf448), 2026-12-01: no title-specific word in the build's import rule (kit/TITLE-FREE-INVENTORY.md).
# On the shared tree after bake 0448b (unit 787ab0d3, switch_defaults.hpp 5e725a22). Two files:
#   bc5LleAgc.cpp
#     - BC5_DIRECT_LAZY_NAMES and BC5_DIRECT_EAGER_NAMES are gone as words: their readers, the two built-in uses of a
#       heap name (exp 0419: one name never lazy; exp 0421: the same name always eager) and the journal's two lines
#       that printed the lists. With the lazy reader go the two diagnostic words that lived inside it
#       (BC5_DIAG_LAZY_FILESYSTEM, BC5_GUARD_LAZY_BY_DATA): with no lazy list they had nothing left to switch.
#     - No view is lazy or eager by its NAME. What is imported at its map is decided by the map call alone
#       (mw439_eager: BC5_DIRECT_EAGER_GPU_WRITE), everything else is imported by data, as an unlisted heap was.
#   switch_defaults.hpp
#     - the soft row BC5_DIRECT_EAGER_GPU_WRITE goes from "unnamed" to "1": every view the title maps GPU-writable
#       (protection bit 0x20) is imported whole at its map, for every title: the console's behaviour, where such a
#       view is the GPU's from the map call on. "unnamed" and "0" stay readable for a run (the environment wins).
#     - a new soft row BC5_DIRECT_FLIP_DEFER "1": flips deferred for every title, as the build's default. INTERIM
#       (the top session's decision of 2026-12-01 12:45): the word was set for every title by the settings file and
#       unset by one title's launcher, so it was a per-title switch; with it off the third title ends at 3 s (the
#       presenter refuses a compressed display surface), with it on all three titles ran that day. Neither flip path
#       yet orders the flip behind the buffers submitted before it without a drain or a time bound: that is the
#       change after this one. "=0" in the environment turns the row off for a run.
# What it costs and what it leaves open is in the note: the first title pins all it maps GPU-writable (12.4 GiB mapped;
# 12.68 GiB pinned in the run of 2026-12-01 11:36 with this value and no list); a heap the GPU reads or writes without
# bit 0x20 in its protection is imported by data only (the second title's heap that exp 0421 made eager is one: the
# load-time gaps of exp 0412 section 102 may return and are an acceptance line of the chain).
# Not touched: BC5_GUARD_BYDATA_NAMES and BC5_GUARD_CAP_NAMES (diagnostic words that take names when someone sets
# them; neither is set by a default) and the host's own range names.
# Usage: python3 mktf448.py <dir with bc5LleAgc.cpp and switch_defaults.hpp>
import os
import sys

assert len(sys.argv) == 2, 'usage: mktf448.py <dir>'
D = sys.argv[1]


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf):
    open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def once(s, a, what):
    assert s.count(a) == 1, '%s: found %d times, not once' % (what, s.count(a))
    return s.index(a)


# ---- the unit ----
s, crlf = load('bc5LleAgc.cpp')
assert 'tf448' not in s, 'bc5LleAgc.cpp: already applied'
assert 'static bool mw439_chunk(' in s, 'bc5LleAgc.cpp: not the unit after bake 0448b (mkun448.py is not applied)'
n0 = (s.count('\n#if'), s.count('\n#endif'))

a = once(s, '// BC5_DIRECT_LAZY_NAMES=name[,name...]: views of direct memory with these names', 'the lazy reader')
b = once(s, '// Experiment 0412 (tag bd412): bd0412.inc', 'the by-data block')
assert a < b and s.count('static bool direct_lazy_name(const char* name) {') == 1 and a < s.index('static bool direct_lazy_name(const char* name) {') < b
LAZY = '''// exp 0448 (tag tf448): no view is lazy by its NAME any more. BC5_DIRECT_LAZY_NAMES is gone as a word, with the
// built-in exception for one heap name (exp 0419) and the two diagnostic words that switched the list. A view is
// imported at its map when the map call says the GPU may write it (mw439_eager), and by data otherwise.
static bool direct_lazy_name(const char*) {
	return false;
}

'''
s = s[:a] + LAZY + s[b:]

a = once(s, '// BC5_DIRECT_EAGER_NAMES=name[,name...]: views with these names are imported in full as soon as', 'the eager reader')
b = once(s, '// Experiment 0415 (ls415d)', 'the name class')
assert a < b and s.count('static bool direct_eager_name(const char* name) {') == 1 and a < s.index('static bool direct_eager_name(const char* name) {') < b
EAGER = '''// exp 0448 (tag tf448): no view is eager by its NAME any more. BC5_DIRECT_EAGER_NAMES is gone as a word, with the
// heap name exp 0421 built in. The views imported whole at their map are those of mw439_eager (the map call).
static bool direct_eager_name(const char*) {
	return false;
}

'''
s = s[:a] + EAGER + s[b:]

# the journal's line at the first direct sync: no lists to print
a = once(s, '1048576.0, std::getenv("BC5_DIRECT_LAZY_NAMES") != nullptr ? "; lazy names: " : "",', 'the journal lazy tail')
b = s.index(': "");', a) + len(': "");')
assert b - a < 260, 'the journal lazy tail is longer than expected'
s = s[:a] + '1048576.0);' + s[b:]
a = once(s, ' MiB in use%s%s\\n", S.label, fd,', 'the journal format')
s = s.replace(' MiB in use%s%s\\n", S.label, fd,', ' MiB in use\\n", S.label, fd,')
a = once(s, 'journal("direct memory: eager names: %s\\n", e);', 'the journal eager line')
la = s.rindex('\n', 0, a) + 1
lb = s.index('\n', a) + 1
assert 'std::getenv("BC5_DIRECT_EAGER_NAMES")' in s[la:lb] and lb - la < 220
s = s[:la] + s[lb:]

for w in ('getenv("BC5_DIRECT_LAZY_NAMES")', 'getenv("BC5_DIRECT_EAGER_NAMES")', '"BC5_DIAG_LAZY_FILESYSTEM"', '"BC5_GUARD_LAZY_BY_DATA"', 'std::string("FileSystem")'):
    assert w not in s, 'bc5LleAgc.cpp: %s is still read' % w
assert (s.count('\n#if'), s.count('\n#endif')) == (n0[0] - 1, n0[1] - 1), 'bc5LleAgc.cpp: the #if / #endif balance is not one pair less (%d, %d)' % (s.count('\n#if') - n0[0], s.count('\n#endif') - n0[1])
assert s.count('ls415_name_class(') >= 5 and 'static bool mw439_eager(int prot, const char* name, uint64_t off, uint64_t size) {' in s
save('bc5LleAgc.cpp', s, crlf)

# ---- the default row ----
s, crlf = load('switch_defaults.hpp')
a = once(s, '    {"BC5_DIRECT_EAGER_GPU_WRITE", "unnamed"},', 'the soft row')
la, lb = a, s.index('\n', a) + 1
s = s[:la] + '    {"BC5_DIRECT_EAGER_GPU_WRITE", "1"}, // exp 0448 (tf448): every view the title maps GPU-writable is imported at its map, for every title; no name list (=unnamed: bake 0448b\'s rule; =0 off)\n' + s[lb:]
a = s.index('    {"BC5_DIRECT_EAGER_GPU_WRITE", "1"},')
lb = s.index('\n', a) + 1
assert '"BC5_DIRECT_FLIP_DEFER"' not in s, 'switch_defaults.hpp: a flip deferral row is there already'
s = s[:lb] + '    {"BC5_DIRECT_FLIP_DEFER", "1"}, // exp 0448 (tf448), INTERIM: the flip is queued behind the jobs of the frame for every title (it was a line of the settings file, undone by one launcher); =0 for a run\n' + s[lb:]
assert s.count('"BC5_DIRECT_EAGER_GPU_WRITE"') == 1
save('switch_defaults.hpp', s, crlf)
print('mktf448: bc5LleAgc.cpp: the name lists and the built-in heap name are gone; switch_defaults.hpp: BC5_DIRECT_EAGER_GPU_WRITE=1, BC5_DIRECT_FLIP_DEFER=1')
