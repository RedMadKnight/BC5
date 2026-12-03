#!/usr/bin/env python3
# BC5 kit mca2, part p2, AFTER ACCEPTANCE: submit_now's light-buffer probe is the one operand walk; the filter probe
# (the pass into a scratch vector), the second walk, the word BC5_MCA_PROBE_WALK and the compare word are gone.
# Apply to the ORIGINAL unit, not on top of the test form (mkp2.py): a file that names "kit mca2 (p2)" is refused.
# Usage: python3 mkp2_final.py <dir>   <dir> holds bc5LleAgc.cpp (src/libs of the emulator tree); the header p2.hpp
#                                      beside this script, WITHOUT its "test form only" section, is written to
#                                      <dir>/../bc5/mca2_p2.hpp.
# LF or CRLF line ends are kept as found.
#
# What changes in bc5LleAgc.cpp (line numbers of the unit with md5 49237a33ba243ba855af4040a077eba8):
#   after line 46      + #include "bc5/mca2_p2.hpp"
#   14650-14653        - the scratch vector, the FilterStats, the filter call, `force_sync = st.unmapped_drops != 0;`
#                      + one line: force_sync = bc5::mca2p2::probe(...), the pages into lazy_pages in the same walk
#   14655-14666        - the second walk (12 lines)
# The same places in later units (the anchors decide, no md5 is pinned): 9102ff4e (bake 0448d) include after 46,
# filter 14594-14597, second walk 14599-14610; 3ac8bbf4 (bake 0448f (b)) include after 47, filter 19710-19713,
# second walk 19715-19726.
# The unit loses 16 lines and gains 2. The header it gains is 103 lines with its comments (56 of code), so the tree
# as a whole does NOT get shorter (+42 lines of code): what gets shorter is the work per light buffer (NOTES-p2.md (d)).
# What is no longer done, besides the filter pass itself: the probe's filter pass also fed two diagnostic outputs of
# the backend, and those now see a light buffer once (in Device::submit's own filter) instead of twice:
#   - the CONTEXT_REG_RMW count of policy.cpp:430 ("[bc5] ports pack 1: ... seen N"),
#   - with BC5_REG_CATCH set, the register catcher's report (and with "fatal" its exit 87) from inside the probe;
#   - since bake 0448f's policy.cpp (85aa4072, lines 723-731), with BC5_0439_REL_DST_MEM=1, the count in the line
#     "[bc5] exp 0439 (tag uc439): N RELEASE_MEM data writes given DST_SEL MEM" (the probe's throwaway copy was
#     counted too; what the GPU receives is rewritten by Device::submit's own filter as before).
import hashlib
import os
import sys

assert len(sys.argv) == 2, 'usage: mkp2_final.py <dir holding bc5LleAgc.cpp>'
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
hdr_src = os.path.join(HERE, 'p2.hpp')
hdr_dir = os.path.join(D, '..', 'bc5')
hdr_dst = os.path.join(hdr_dir, 'mca2_p2.hpp')
assert os.path.isfile(hdr_src), 'p2.hpp is not beside mkp2_final.py'
assert os.path.isdir(hdr_dir), '%s: the unit\'s header directory (../bc5) is not there' % hdr_dir
rawb = open(path, 'rb').read()
md5_in = hashlib.md5(rawb).hexdigest()
print('mkp2_final: %s md5 %s%s' % (name, md5_in, '' if md5_in == '49237a33ba243ba855af4040a077eba8' else ' (not the unit this part was written against, 49237a33...: the anchors decide)'))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'kit mca2 (p2)' not in raw and 'mca2_p2.hpp' not in raw, name + ': already applied, or the test form is in it (it names kit mca2 (p2)); the final form goes on the ORIGINAL unit'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
assert '\r' not in s, name + ': a lone CR'
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'))


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:80], s.count(a), count)
    return s.replace(a, b)


K = ' // kit mca2 (p2)'

# ---- the header without its test form -------------------------------------------------------------------------------
h = open(hdr_src, 'rb').read().decode('utf-8')
assert '\r' not in h, 'p2.hpp: CR'
B, E = '// ---- test form only: begin', '// ---- test form only: end ----\n'
assert h.count(B) == 1 and h.count(E) == 1 and h.index(B) < h.index(E), 'p2.hpp: the test-form marks'
core = h[:h.index(B)]
assert h[h.index(E) + len(E):] == '', 'p2.hpp: text behind the end mark'
assert core.endswith('} // namespace bc5::mca2p2\n\n'), 'p2.hpp: the core does not end with its namespace'
core = core[:-1]
for word in ('getenv', 'BC5_MCA_', 'reg_catch', 'fprintf', 'atomic'):
    assert word not in core.split('#pragma once')[1], 'p2.hpp: the core still names %s' % word
assert core.count('{') == core.count('}'), 'p2.hpp: the core\'s braces'

# ---- the facts the change rests on, checked in the file that is being patched (the same as mkp2.py's) ---------------
assert s.count('lazy_pages') == 7, 'lazy_pages is named %d times, not 7: read the new uses before applying' % s.count('lazy_pages')
assert s.count('\tstd::vector<uint64_t> lazy_pages;\n\t{\n\t\tbool heavy = false;\n') == 1, 'lazy_pages is no longer declared right before the heavy/light scan'
i_fn = s.index('static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {\n')
i_mu = s.index('\tstd::unique_lock<std::mutex> lock(g_dev_mutex);\n', i_fn)
i_pr = s.index('\t\t\tconst auto                 have_p = g_dev->sorted_mappings(); // experiment 0037\n', i_mu)
# (Bake 0448f (b): the old "within 8,000 characters of the head" check is replaced as in mkp2.py; see there.)
assert '\n}\n' not in s[i_fn:i_pr], 'the probe is no longer inside submit_now'
i_wd = s.index('\tif (g_dev->wedged()) {\n', i_mu)
assert i_wd < i_pr, 'the wedged check no longer stands between the device mutex and the probe'
PRE = '''\tif (g_dev->wedged()) {
\t\treturn;
\t}
\tstatic const bool timing_env = BC5_DIAG_ENV("BC5_DIRECT_TIMING") != nullptr;
\tconst bool timing = timing_env && ::Log::Bc5LoggingOn();
\tconst double   t_start = timing_now();
\tconst uint64_t t0 = SoftCp::now_ns();
\tbool force_sync = true;
\tbool urgent_sync = false;
\tstatic const bool remember_unmapped = bc5::env_on(std::getenv("BC5_DIRECT_REMEMBER_UNMAPPED"));
\tstatic std::map<uint64_t, double> lazy_unmapped;
\tstd::vector<uint64_t> lazy_pages;
\t{
\t\tbool heavy = false;
\t\tfor (uint32_t i = 0; i < num_dwords && !heavy;) {
\t\t\tconst uint32_t h = ib[i];
\t\t\tconst uint32_t type = h >> 30u;
\t\t\tconst uint32_t c = (h >> 16u) & 0x3fffu;
\t\t\tuint32_t len = 1;
\t\t\tif (type == 3 || type == 0) len = c == 0x3fffu ? 1 : c + 2;
\t\t\tif (type == 3 && c != 0x3fffu) {
\t\t\t\tconst auto op = static_cast<uint8_t>((h >> 8u) & 0xffu);
\t\t\t\theavy = bc5::policy::is_draw_or_dispatch(op) || op == 0x3f || op == 0x33;
\t\t\t}
\t\t\ti += len;
\t\t}
\t\tif (!heavy) {
\t\t\tconst auto                 have_p = g_dev->sorted_mappings();
\t\t\tbc5::policy::FilterOptions probe;
'''
pre_code = ''.join(ln.split('//')[0].rstrip() + '\n' for ln in s[i_wd:s.index('\n', s.index('\t\t\tbc5::policy::FilterOptions probe;\n', i_pr)) + 1].split('\n')[:-1] if ln.split('//')[0].strip())
assert pre_code == PRE, 'the code from the wedged check to the probe is not what this part read'
print('mkp2_final: submit_now form: %s' % ('bake 0448f (exp 0439 code before the device mutex)' if 'pl439_gate();' in s[i_fn:i_mu] else 'before bake 0448f'))
BEHIND = '''\t\t\turgent_sync = force_sync;
\t\t}
\t}
\tfor (uint64_t& v: t_fs415_ds) v = 0; // experiment 0415 (fs415d)
\tww412_packets(ib, num_dwords); // exp 0412 (tag ww412)
\tk1f412_pass(ib, num_dwords, kind); // exp 0412 (tag k1f412)
\tdt412_pass(ib, num_dwords, kind); // exp 0412 (tag dt412): before the mappings are synced
\tconst uint64_t ta = SoftCp::now_ns();
\tsync_mappings(force_sync, urgent_sync);
\tconst uint64_t tb = SoftCp::now_ns();
\tdirect_sync(force_sync);
\tif (!lazy_pages.empty()) { // experiment 0103: the pages this forced sync left unmapped
'''
assert s.count(BEHIND) == 1 and s.index(BEHIND) > i_pr, 'what stands between the probe and the syncs is not what this part read'
assert s.count('\tstatic const bool remember_unmapped = bc5::env_on(std::getenv("BC5_DIRECT_REMEMBER_UNMAPPED"));') == 1, 'remember_unmapped is read another way'

# ---- the include ----------------------------------------------------------------------------------------------------
a = '#include "bc5/direct.hpp"\n'
INC = '#include "bc5/mca2_p2.hpp"' + K + ': the light-buffer probe as one operand walk\n'
s = rep(s, a, a + INC)

# ---- the probe and the second walk ----------------------------------------------------------------------------------
HEAD = '''\t\t\tprobe.mapped = [&have_p](uint64_t a, uint64_t bytes) { return covered_sorted(*have_p, a, bytes); };
'''
GONE = '''\t\t\tstd::vector<uint32_t> scratch(num_dwords);
\t\t\tbc5::policy::FilterStats st;
\t\t\tbc5::policy::filter(bc5::policy::Policy::builtin(), std::span<const uint32_t>(ib, num_dwords), scratch, probe, st);
\t\t\tforce_sync = st.unmapped_drops != 0;
'''
IF = '''\t\t\tif (force_sync && remember_unmapped) {
'''
LOOP = '''\t\t\t\tfor (uint32_t q = 0; q < num_dwords;) {
\t\t\t\t\tconst uint32_t h   = ib[q];
\t\t\t\t\tuint32_t       len = 1;
\t\t\t\t\tif ((h >> 30u) == 3 || (h >> 30u) == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
\t\t\t\t\tif (q + len > num_dwords) break;
\t\t\t\t\tif ((h >> 30u) == 3) {
\t\t\t\t\t\tfor (const auto& [a, bytes]: bc5::policy::memory_operands(ib + q, len)) {
\t\t\t\t\t\t\tif (!covered_sorted(*have_p, a, bytes == 0 ? 4 : bytes)) lazy_pages.push_back(a & ~0xfffull);
\t\t\t\t\t\t}
\t\t\t\t\t}
\t\t\t\t\tq += len;
\t\t\t\t}
'''
TAIL = '''\t\t\t\tconst double now   = timing_now();
\t\t\t\tbool         known = !lazy_pages.empty();
'''
OLD = HEAD + GONE + IF + LOOP + TAIL
LINE = ('\t\t\tforce_sync = bc5::mca2p2::probe(bc5::policy::Policy::builtin(), std::span<const uint32_t>(ib, num_dwords), probe, remember_unmapped ? &lazy_pages : nullptr);' + K +
        ': would the filter drop a packet for an unmapped operand? One operand walk; with remember-unmapped the pages of the refused operands in the same walk\n')
NEW = HEAD + LINE + IF + TAIL
s = rep(s, OLD, NEW)

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'))
assert n1 == n0, name + ': the #if / #endif or the brace balance changed (%r -> %r)' % (n0, n1)
assert 'scratch(num_dwords)' not in s and 'st.unmapped_drops' not in s, 'the filter probe is still there'
assert s.count('lazy_pages') == 7, 'lazy_pages: 7 uses expected after the change too (one push gone, one address taken)'
assert s.replace(NEW, OLD).replace(INC, '') == raw.replace('\r\n', '\n'), 'the patch does not undo to the input'
lines_in, lines_out = raw.replace('\r\n', '\n').count('\n'), s.count('\n')
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(hdr_dst, 'wb').write(core.encode('utf-8'))
open(path, 'wb').write(outb)
print('mkp2_final: wrote %s md5 %s (%d lines: the header without its test form)' % (os.path.join('..', 'bc5', 'mca2_p2.hpp'), hashlib.md5(core.encode('utf-8')).hexdigest(), core.count('\n')))
print('mkp2_final: wrote %s md5 %s (%s line ends kept): %d lines -> %d; the filter probe, the second walk and both words are gone' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF', lines_in, lines_out))
