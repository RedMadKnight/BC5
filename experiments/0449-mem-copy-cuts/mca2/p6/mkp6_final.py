#!/usr/bin/env python3
# BC5 kit mca2 (p6), the form AFTER ACCEPTANCE, for the ORIGINAL unit (not on top of mkp6.py's test form): a pending
# compute buffer's ring reason, wait list and label writes are decided once and kept until it leaves its guest queue.
# No word, no compare word, no old walk: acb_ready's write tests, its `written` list and its tail walk are removed.
# Usage: python3 mkp6_final.py <dir>   (<dir>/bc5LleAgc.cpp; LF or CRLF, kept as found). p6_final.hpp beside this
#                                       script is installed as <dir>/../bc5/acb_once.hpp.
# A second run, or a run on the test form, is refused (the file already names the kit part).
#
# Unit lines (original numbering): +1 include; +2 in the ring poll (1496, 1503); +8 in acb_ring (6618-6619, its two
# refusal lines stay as the function that is asked once); acb_ready: +2 after 6802, 6807-6808 (2 lines) -> 1,
# 6817-6822 (6 lines) -> 1, 6825 changed, 6850-6864 (15 lines) -> 1; +2 around 10795.
# The count of lines before and after is printed at the end.
import hashlib
import os
import re
import shutil
import sys

assert len(sys.argv) == 2, 'usage: mkp6_final.py <dir>'
D = sys.argv[1]
K = os.path.dirname(os.path.abspath(__file__))
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
hdr_src = os.path.join(K, 'p6_final.hpp')
hdr_dir = os.path.join(D, '..', 'bc5')
assert os.path.isfile(hdr_src), 'p6_final.hpp is not beside the patcher'
assert os.path.isdir(hdr_dir), 'no ../bc5 beside the unit directory (the unit\'s own headers, env_rule.hpp)'
rawb = open(path, 'rb').read()
print('mkp6_final: %s md5 %s' % (name, hashlib.md5(rawb).hexdigest()))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'mca2 (p6)' not in raw and 'mca2 p6' not in raw, name + ': already applied (the file names mca2 p6)'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'), s.count('\n'))
T = ' // kit mca2 (p6)'


def rep(s, a, b):
    assert s.count(a) == 1, 'anchor %r found %d times, not once' % (a[:90], s.count(a))
    return s.replace(a, b)


# ---- the facts the cut rests on (the same as the test form's) ----
assert s.count('acb_ready(') - s.count('acb_ready()') == 3 and s.count('Direct::acb_ready(reinterpret_cast') == 1 and s.count('acb_ready(const uint32_t* ib, uint32_t num_dwords)') == 2, 'acb_ready has another caller than the ring poll'
assert s.count('acb_ring(') == 3, 'acb_ring has another caller than acb_ready and submit'
assert s.count('"ring");') == 3 and s.count('Direct::submit(ring') == 3, 'a "ring" submit outside the ring poll'
assert s.count('bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));') == 1
assert s.count('bc5::policy::compute_ring_refusal(') == 2, 'compute_ring_refusal has a new caller'
assert 'static bool w428_mec_ok() {\n\tstatic const bool v = [] {\n\t\tconst char* e = std::getenv("BC5_DIRECT_ACB_MEC_INDIRECT");' in s
assert s.count('g_w428_mec_moved++') == 1, 'the moved counter is bumped somewhere else too'
assert '\t\te.n++;\n\t\tif (e.busy || e.n < 256) return e.ring;\n' in s, 'w428_queue_ring no longer counts its calls'
assert s.count('\t\t\t\ts.count += take;\n') == 1, 's.count is no longer the queue\'s served dword count'
assert 'static std::vector<AcbHead> g_acb_heads; // the queue consumer thread only\n' in s
# (bake 0448f) acb_ring's ring choice in one of its two known forms (see mkp6.py, fact 7)
RH_D = '\tif (ring < 0) return bc5::direct::kGfxRing;\n\tif (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue\'s ring index\n'
RH_F = ('\tif (ring < 0) return bc5::direct::kGfxRing;\n'
        '\tif (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds\n'
        '\telse\n\tif (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue\'s ring index\n')
assert (s.count(RH_D) == 1 and s.count('pl439_ring_for(') == 0) or (s.count(RH_F) == 1 and s.count('pl439_ring_for(') == 2), 'acb_ring\'s ring choice is in neither known form'

# ---- the include, the ring poll, acb_ring, the submit: as in the test form ----
a = '#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR\n'
s = rep(s, a, a + '#include "bc5/acb_once.hpp"' + T + ': a pending acb\'s ring reason and wait list, decided once\n')
a = '\t\t\t\tfor (uint32_t k = 0; k < pending && ready;) {\n'
s = rep(s, a, '\t\t\t\tbc5::p6::poll(t_queue_idx, s.count);' + T + ': what this queue has served; answers kept for entries in front of it go\n' + a)
a = '\t\t\t\t\t\tif (ta != 0 && tn != 0 && !Direct::acb_ready(reinterpret_cast<const uint32_t*>(ta), tn)) ready = false;\n'
s = rep(s, a, '\t\t\t\t\t\tbc5::p6::at(ring + off, k);' + T + ': which queue entry the next question is about\n' + a)
a = '''\tconst char* why = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
\twhy             = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
'''
pre = ('#ifndef BC5_LEAN' + T + '\n'
       '\tstd::atomic<uint64_t>* const p6_moved = &g_w428_mec_moved;' + T + ': what w428_mec_refusal counts per call\n'
       '#else' + T + '\n'
       '\tstd::atomic<uint64_t>* const p6_moved = nullptr;' + T + '\n'
       '#endif' + T + '\n'
       '\tconst auto p6_ask = [&]() -> const char* {' + T + ': the refusal, asked once per pending acb\n')
post = ('\treturn why; };' + T + '\n'
        '\tconst char* why = bc5::p6::why(ib, num_dwords, p6_ask, p6_moved);' + T + '\n')
s = rep(s, a, pre + a + post)
i = s.index(pre)
assert s[:i].endswith('\tif (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue\'s ring index\n'), 'w428_queue_ring is no longer called right in front of the refusal lines'
a = '\t\t\t\t\t\tt_ring = acb_ring(t, tn); // ADR 0009\n'
s = rep(s, a, '\t\t\t\t\t\tbc5::p6::at_submit(t_queue_idx, ib + q);' + T + ': the queue entry being submitted\n' + a +
        '\t\t\t\t\t\tbc5::p6::leave(t, tn);' + T + ': it leaves its queue: its kept answer goes\n')

# ---- acb_ready: the loop runs over the kept wait list ----
a = '\tconst int         ring       = acb_ring(ib, num_dwords); // ADR 0009\n'
s = rep(s, a, a + '\tconst bc5::p6::Entry& p6_e = bc5::p6::pending(ib, num_dwords);' + T + ': this pending acb\'s waits and label writes, walked once\n'
        '\tsize_t                p6_w = 0;' + T + ': the next listed wait\n')
# (bake 0448f) pinned with acb_ready's `done` lookup in front: 3ac8bbf4's rr439_waits has the same two lines
s = rep(s, '\t\tif (e.ib == ib && e.num_dwords == num_dwords) done = e.done;\n\t}\n\tstd::vector<uint64_t> written;\n\tfor (uint32_t i = 0; i < num_dwords;) {\n',
        '\t\tif (e.ib == ib && e.num_dwords == num_dwords) done = e.done;\n\t}\n\tfor (uint32_t i = 0; bc5::p6::next_wait(p6_e, p6_w, i);) {' + T + ': the waits no earlier packet of the buffer writes, in order\n')
WR = '''\t\t\tconst uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;
\t\t\tif (op == 0x37 && len >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
\t\t\telse if (op == 0x49 && len >= 6) written.push_back((p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u));
\t\t\telse if (op == 0x47 && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
\t\t\telse if (op == 0x1e && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
\t\t\telse if ((op == 0x3c || op == 0x93) && len >= 4 && ((p[1] >> 4u) & 1u) != 0) {
\t\t\t\tconst uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
\t\t\t\t// Experiment 0055: a wait the ring's pending writes will satisfy does not hold the buffer back.
'''
s = rep(s, WR, '''\t\t\tif ((op == 0x3c || op == 0x93) && len >= 4 && ((p[1] >> 4u) & 1u) != 0) {''' + T + ''': the buffer's own writes are in the kept list
\t\t\t\tconst uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
\t\t\t\t// Experiment 0055: a wait the ring's pending writes will satisfy does not hold the buffer back.
''')
s = rep(s, '\t\t\t\tif (i >= done && std::find(written.begin(), written.end(), label) == written.end() && acb_wait_unready(p, op == 0x93, label, ring, ib, num_dwords, i)) { // exp 0438 (q438ng)\n',
        '\t\t\t\tif (i >= done && acb_wait_unready(p, op == 0x93, label, ring, ib, num_dwords, i)) { // exp 0438 (q438ng); kit mca2 (p6): only listed waits come here\n')
# the tail walk: cut by its first and last lines, its text pinned
a0 = '\t\t\t\t\t\tstd::vector<uint64_t> after;\n'
a1 = '\t\t\t\t\t\t\tk += lk;\n\t\t\t\t\t\t}\n'
assert s.count(a0) == 1 and s.count(a1) == 1
i0 = s.index(a0)
i1 = s.index(a1, i0) + len(a1)
old = s[i0:i1]
assert old.count('\n') == 16 and hashlib.md5(old.encode()).hexdigest() == 'c02b226cfbbe1dc3cfd3a74e04110831', 'the tail walk is not the text this patcher removes (md5 %s, %d lines)' % (hashlib.md5(old.encode()).hexdigest(), old.count('\n'))
assert s[i1:].startswith('\t\t\t\t\t\tstd::lock_guard lk2(g_unready_mutex);\n\t\t\t\t\t\tg_unready_writes = std::move(after);\n')
s = s[:i0] + '\t\t\t\t\t\tstd::vector<uint64_t> after = bc5::p6::after_writes(p6_e, i);' + T + ': the labels written behind this wait\n' + s[i1:]
# nothing of the old walk is left in acb_ready
j0 = s.index('static bool acb_ready(const uint32_t* ib, uint32_t num_dwords) {\n')
j1 = s.index('\tg_unready_label = 0;\n\treturn true;\n}\n', j0)
body = s[j0:j1]
bad = [w for w in ('written.', 'written;', 'dst_sel') if w in body] + re.findall(r'\b(?:lk|hk|tk)\b', body)
assert not bad, "acb_ready still names the old walk: %r" % bad[:5]

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'), s.count('\n'))
assert n1[0] - n0[0] == 1 and n1[1] - n0[1] == 1, name + ': the #if / #endif balance is not +1 / +1'
assert n1[2] == n0[2], name + ': the brace balance changed'
assert s.count('kit mca2 (p6)') == 19, name + ': not exactly 19 marked lines (%d)' % s.count('kit mca2 (p6)')
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(path, 'wb').write(outb)
shutil.copyfile(hdr_src, os.path.join(hdr_dir, 'acb_once.hpp'))
print('mkp6_final: wrote %s md5 %s (%s line ends kept), %d lines against %d before (%+d); installed ../bc5/acb_once.hpp md5 %s' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF', n1[3], n0[3], n1[3] - n0[3], hashlib.md5(open(hdr_src, 'rb').read()).hexdigest()))
