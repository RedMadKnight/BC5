#!/usr/bin/env python3
# BC5 kit mca2, part p2 (the memory-copy audit of 2026-11-30, notes/mem-copy-audit/PLAN.md proposal 2), TEST FORM:
# submit_now's light-buffer probe answered by one operand walk (bc5/mca2_p2.hpp) behind the word BC5_MCA_PROBE_WALK
# (default OFF, ON only when exactly "1"), with the compare word BC5_MCA_CHECK=1.
# Usage: python3 mkp2.py <dir>      <dir> holds bc5LleAgc.cpp (src/libs of the emulator tree); the header p2.hpp
#                                   beside this script is copied to <dir>/../bc5/mca2_p2.hpp.
# LF or CRLF line ends are kept as found. A second run is refused (the file already names "kit mca2 (p2)").
#
# What changes in bc5LleAgc.cpp (line numbers of the unit with md5 49237a33ba243ba855af4040a077eba8):
#   after line 46            + #include "bc5/mca2_p2.hpp"
#   14649 (probe.mapped)     + three lines behind it: the walk's page list, how this probe is answered (0 the old
#                              probe, 1 the walk, 2 both), and the walk itself when the word is on
#   14650-14653              the filter probe, text unchanged, now inside `else { ... }`: not run when the walk
#                              answers alone; with the compare word it runs and its answer is compared and used
#   14655-14666              the second walk (remember-unmapped), text unchanged, now inside `else { ... }`: with
#                              the walk alone the page list is the walk's; with the compare word the old loop runs
#                              and the two lists are compared before the 2-second memory reads them
# Nothing else is touched: not the heavy/light scan (14632-14645), not the snapshot (14647), not the 2-second memory
# (14667-14678), not k1f412_pass, not the syncs. With the word unset every statement of today runs in today's order
# (the only additions are one empty vector and one call that returns 0).
# The same places in later units (the anchors decide, no md5 is pinned):
#   9102ff4e (bake 0448d): include after 46; probe.mapped 14593; filter 14594-14597; second walk 14599-14610
#   3ac8bbf4 (bake 0448f (b)): include after 47; probe.mapped 19709; filter 19710-19713; second walk 19715-19726
import hashlib
import os
import shutil
import sys

assert len(sys.argv) == 2, 'usage: mkp2.py <dir holding bc5LleAgc.cpp>'
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
hdr_src = os.path.join(HERE, 'p2.hpp')
hdr_dir = os.path.join(D, '..', 'bc5')
hdr_dst = os.path.join(hdr_dir, 'mca2_p2.hpp')
assert os.path.isfile(hdr_src), 'p2.hpp is not beside mkp2.py'
assert os.path.isdir(hdr_dir), '%s: the unit\'s header directory (../bc5) is not there' % hdr_dir
rawb = open(path, 'rb').read()
md5_in = hashlib.md5(rawb).hexdigest()
print('mkp2: %s md5 %s%s' % (name, md5_in, '' if md5_in == '49237a33ba243ba855af4040a077eba8' else ' (not the unit this part was written against, 49237a33...: the anchors decide)'))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'kit mca2 (p2)' not in raw and 'mca2_p2.hpp' not in raw, name + ': already applied (it names kit mca2 (p2))'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
assert '\r' not in s, name + ': a lone CR'
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'))


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:80], s.count(a), count)
    return s.replace(a, b)


K = ' // kit mca2 (p2)'

# ---- the facts the change rests on, checked in the file that is being patched ---------------------------------------
# 1. the probe's option set is the struct's defaults plus `mapped` (nothing else is assigned before the filter call),
#    and it is asked on the one snapshot taken just before: the anchor OLD below holds exactly that text.
# 2. lazy_pages is empty when the probe starts: it is declared right before the block and named nowhere else.
assert s.count('lazy_pages') == 7, 'lazy_pages is named %d times, not 7: read the new uses before applying' % s.count('lazy_pages')
assert s.count('\tstd::vector<uint64_t> lazy_pages;\n\t{\n\t\tbool heavy = false;\n') == 1, 'lazy_pages is no longer declared right before the heavy/light scan'
# 3. the probe sits in submit_now behind the device mutex and before the syncs, and between the probe and the syncs
#    stand only the three passes this part read (ww412_packets, k1f412_pass, dt412_pass).
i_fn = s.index('static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {\n')
i_mu = s.index('\tstd::unique_lock<std::mutex> lock(g_dev_mutex);\n', i_fn)
i_pr = s.index('\t\t\tconst auto                 have_p = g_dev->sorted_mappings(); // experiment 0037\n', i_mu)
# (Bake 0448f (b): exp 0439's code before the device mutex moved the probe ~160 lines from the head of submit_now, so
# the old "within 8,000 characters of the head" check is replaced by what it stood for: the probe is in submit_now's
# body (no function ends between the head and the probe), behind the mutex, and the code from the wedged check to the
# probe is, comments aside, the code this part read: force_sync starts true, urgent_sync false, the heavy/light scan
# decides, and the probe's options are a fresh FilterOptions.)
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
print('mkp2: submit_now form: %s' % ('bake 0448f (exp 0439 code before the device mutex)' if 'pl439_gate();' in s[i_fn:i_mu] else 'before bake 0448f'))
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
# 4. the remember-unmapped switch is the one this part read
assert s.count('\tstatic const bool remember_unmapped = bc5::env_on(std::getenv("BC5_DIRECT_REMEMBER_UNMAPPED"));') == 1, 'remember_unmapped is read another way'
# 5. the header's own words are plain getenv words, not diagnostic words (a null pointer in lean)
h = open(hdr_src, 'rb').read().decode('utf-8')
assert 'BC5_DIAG_ENV' not in h and 'std::getenv(name)' in h, 'p2.hpp must read its words with plain std::getenv'
assert h.count('// ---- test form only: begin') == 1 and h.count('// ---- test form only: end ----') == 1, 'p2.hpp: the test-form marks'

# ---- the include ----------------------------------------------------------------------------------------------------
a = '#include "bc5/direct.hpp"\n'
s = rep(s, a, a + '#include "bc5/mca2_p2.hpp"' + K + ': the light-buffer probe as one operand walk (BC5_MCA_PROBE_WALK)\n')

# ---- the probe and the second walk ----------------------------------------------------------------------------------
HEAD = '''\t\t\tprobe.mapped = [&have_p](uint64_t a, uint64_t bytes) { return covered_sorted(*have_p, a, bytes); };
'''
FILTER = '''\t\t\tstd::vector<uint32_t> scratch(num_dwords);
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
OLD = HEAD + FILTER + IF + LOOP + TAIL
NEW = (HEAD +
       '\t\t\tstd::vector<uint64_t> p2_pages;' + K + ': the walk\'s page list\n'
       '\t\t\tconst int             p2_mode = bc5::mca2p2::mode(probe);' + K + ': 0 the old probe (BC5_MCA_PROBE_WALK is not "1"), 1 the walk, 2 both and the old result (BC5_MCA_CHECK=1)\n'
       '\t\t\tconst bool            p2_any  = p2_mode != 0 && bc5::mca2p2::any_unmapped(bc5::policy::Policy::builtin(), std::span<const uint32_t>(ib, num_dwords), probe, remember_unmapped ? &p2_pages : nullptr);' + K + '\n'
       '\t\t\tif (p2_mode == 1) {' + K + ': the walk answers; no filter pass, no scratch vector\n'
       '\t\t\t\tforce_sync = bc5::mca2p2::took(p2_any);' + K + '\n'
       '\t\t\t} else {' + K + ': the old probe, text unchanged\n' +
       FILTER +
       '\t\t\tbc5::mca2p2::compare_answer(p2_mode, force_sync, p2_any, num_dwords);' + K + ': with the compare word; the filter\'s answer stays\n'
       '\t\t\t}' + K + '\n' +
       IF +
       '\t\t\t\tif (p2_mode == 1) {' + K + ': the pages come from the same walk\n'
       '\t\t\t\t\tlazy_pages = std::move(p2_pages);' + K + '\n'
       '\t\t\t\t} else {' + K + ': the old second walk, text unchanged\n' +
       LOOP +
       '\t\t\t\tbc5::mca2p2::compare_pages(p2_mode, lazy_pages, p2_pages);' + K + ': with the compare word; the old list stays\n'
       '\t\t\t\t}' + K + '\n' +
       TAIL)
s = rep(s, OLD, NEW)

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'))
assert n1 == n0, name + ': the #if / #endif or the brace balance changed (%r -> %r)' % (n0, n1)
before = set(raw.replace('\r\n', '\n').split('\n'))
added = [ln for ln in s.split('\n') if ln not in before]
assert len(added) == 14 and all('// kit mca2 (p2)' in ln for ln in added), 'an inserted line carries no kit comment (%d new lines)' % len(added)
assert s.replace(NEW, OLD).replace('#include "bc5/mca2_p2.hpp"' + K + ': the light-buffer probe as one operand walk (BC5_MCA_PROBE_WALK)\n', '') == raw.replace('\r\n', '\n'), 'the patch does not undo to the input'
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
shutil.copyfile(hdr_src, hdr_dst)
open(path, 'wb').write(outb)
print('mkp2: wrote %s md5 %s' % (os.path.join('..', 'bc5', 'mca2_p2.hpp'), hashlib.md5(open(hdr_dst, 'rb').read()).hexdigest()))
print('mkp2: wrote %s md5 %s (%s line ends kept): 14 lines added, none removed; the probe walk is behind BC5_MCA_PROBE_WALK=1, the compare word is BC5_MCA_CHECK=1' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF'))
