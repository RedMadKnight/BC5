#!/usr/bin/env python3
# BC5 kit mca2 (p6), the TEST form (the memory-copy audit's proposal 6): a pending compute buffer's ring reason, its
# wait list and its label writes are decided once and kept until it leaves its guest queue. Word BC5_MCA_ACB_ONCE
# (OFF unless exactly "1", plain getenv, lean and normal); compare word BC5_MCA_CHECK. With the word unset the patched
# code runs today's statements in today's order.
# Usage: python3 mkp6.py <dir>     (<dir>/bc5LleAgc.cpp; LF or CRLF, kept as found). The header p6.hpp beside this
#                                   script is installed as <dir>/../bc5/acb_once.hpp (the unit's own header directory).
# A second run is refused (the file already names the kit part).
#
# Insertions only: no line of the unit is changed, moved or re-indented. Every inserted line ends in "// kit mca2 (p6)".
#   include          after line 1
#   ring poll        2 lines (unit 1496, 1503): the queue's served count, then each asked packet's place
#   acb_ring         8 lines around unit 6618-6619: the two refusal lines become a function asked through the header
#   acb_ready        4 lines after 6802; 1 at the loop's top (6808); 1 at the wait test (6824); 3 around the tail
#                    walk (6849-6864); 1 before the final return (6897)
#   submit ("ring")  2 lines around unit 10795
import hashlib
import os
import shutil
import sys

assert len(sys.argv) == 2, 'usage: mkp6.py <dir>'
D = sys.argv[1]
K = os.path.dirname(os.path.abspath(__file__))
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
hdr_src = os.path.join(K, 'p6.hpp')
hdr_dir = os.path.join(D, '..', 'bc5')
assert os.path.isfile(hdr_src), 'p6.hpp is not beside the patcher'
assert os.path.isdir(hdr_dir), 'no ../bc5 beside the unit directory (the unit\'s own headers, env_rule.hpp)'
rawb = open(path, 'rb').read()
print('mkp6: %s md5 %s' % (name, hashlib.md5(rawb).hexdigest()))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'mca2 (p6)' not in raw and 'mca2 p6' not in raw, name + ': already applied (the file names mca2 p6)'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'), s.count('\n'))
T = ' // kit mca2 (p6)'


def ins_after(s, a, new):
    assert s.count(a) == 1, 'anchor %r found %d times, not once' % (a[:90], s.count(a))
    return s.replace(a, a + new)


def ins_before(s, a, new):
    assert s.count(a) == 1, 'anchor %r found %d times, not once' % (a[:90], s.count(a))
    return s.replace(a, new + a)


# ---- the facts the cut rests on, checked in the file that is being patched ----
# 1. acb_ready has one caller, the ring poll; acb_ring has two, acb_ready and the "ring" branch of submit.
assert s.count('acb_ready(') - s.count('acb_ready()') == 3 and s.count('Direct::acb_ready(reinterpret_cast') == 1 and s.count('acb_ready(const uint32_t* ib, uint32_t num_dwords)') == 2, 'acb_ready has another caller than the ring poll'
assert s.count('acb_ring(') == 3, 'acb_ring has another caller than acb_ready and submit'
# 2. the "ring" kind is submitted by the ring thread only (three calls in the poll).
assert s.count('"ring");') == 3 and s.count('Direct::submit(ring') == 3, 'a "ring" submit outside the ring poll'
# 3. the refusal is asked with no `mapped` callback (so it reads nothing but the buffer), and the second line reads
#    the buffer and one word that is read once.
assert s.count('bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));') == 1
assert s.count('bc5::policy::compute_ring_refusal(') == 2, 'compute_ring_refusal has a new caller'  # acb_ring and w428_mec_refusal
assert 'static bool w428_mec_ok() {\n\tstatic const bool v = [] {\n\t\tconst char* e = std::getenv("BC5_DIRECT_ACB_MEC_INDIRECT");' in s
assert s.count('g_w428_mec_moved++') == 1, 'the moved counter is bumped somewhere else too'
# 4. the ring index is NOT kept: w428_queue_ring counts its calls. It must still be there, in front of the refusal.
assert '\t\te.n++;\n\t\tif (e.busy || e.n < 256) return e.ring;\n' in s, 'w428_queue_ring no longer counts its calls'
# 5. the queue's served count grows by what is taken, and the head table is the ring thread's own.
assert s.count('\t\t\t\ts.count += take;\n') == 1, 's.count is no longer the queue\'s served dword count'
assert 'static std::vector<AcbHead> g_acb_heads; // the queue consumer thread only\n' in s
# 6. acb_ready's wait test and its tail walk, as the header's parse() copies them.
assert s.count('\t\t\t\tif (i >= done && std::find(written.begin(), written.end(), label) == written.end() && acb_wait_unready(p, op == 0x93, label, ring, ib, num_dwords, i)) { // exp 0438 (q438ng)\n') == 1
assert s.count('\t\t\t\t\t\t\t\tif (ok == 0x37 && lk >= 4) after.push_back((q[2] & ~3u) | (static_cast<uint64_t>(q[3] & 0xffffu) << 32u));\n') == 1
WR = '''\t\t\tconst uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;
\t\t\tif (op == 0x37 && len >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
\t\t\telse if (op == 0x49 && len >= 6) written.push_back((p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u));
\t\t\telse if (op == 0x47 && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
\t\t\telse if (op == 0x1e && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
\t\t\telse if ((op == 0x3c || op == 0x93) && len >= 4 && ((p[1] >> 4u) & 1u) != 0) {
\t\t\t\tconst uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
\t\t\t\t// Experiment 0055: a wait the ring's pending writes will satisfy does not hold the buffer back.
'''
assert s.count(WR) == 1, 'acb_ready\'s write and wait tests are not the ones parse() copies'
# 7. (bake 0448f) acb_ring's head in one of its two known forms. Unit 9102ff4e: w428_queue_ring() alone in front of
#    the refusal. Unit 3ac8bbf4 (exp 0439 merged): pl439_ring_for() first, w428_queue_ring() only when it declines.
#    Either way the ring is chosen on EVERY acb_ring call, before the refusal lines, and this cut leaves that alone.
RH_D = '\tif (ring < 0) return bc5::direct::kGfxRing;\n\tif (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue\'s ring index\n'
RH_F = ('\tif (ring < 0) return bc5::direct::kGfxRing;\n'
        '\tif (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds\n'
        '\telse\n\tif (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue\'s ring index\n')
assert (s.count(RH_D) == 1 and s.count('pl439_ring_for(') == 0) or (s.count(RH_F) == 1 and s.count('pl439_ring_for(') == 2), 'acb_ring\'s ring choice is in neither known form'

# ---- the include ----
s = ins_after(s, '#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR\n',
              '#include "bc5/acb_once.hpp"' + T + ': a pending acb\'s ring reason and wait list, decided once (BC5_MCA_ACB_ONCE)\n')

# ---- the ring poll ----
s = ins_before(s, '\t\t\t\tfor (uint32_t k = 0; k < pending && ready;) {\n',
               '\t\t\t\tbc5::p6::poll(t_queue_idx, s.count);' + T + ': what this queue has served; answers kept for entries in front of it go\n')
s = ins_before(s, '\t\t\t\t\t\tif (ta != 0 && tn != 0 && !Direct::acb_ready(reinterpret_cast<const uint32_t*>(ta), tn)) ready = false;\n',
               '\t\t\t\t\t\tbc5::p6::at(ring + off, k);' + T + ': which queue entry the next question is about\n')

# ---- acb_ring ----
a = '''\tconst char* why = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
\twhy             = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
'''
pre = ('#ifndef BC5_LEAN' + T + '\n'
       '\tstd::atomic<uint64_t>* const p6_moved = &g_w428_mec_moved;' + T + ': what w428_mec_refusal counts per call\n'
       '#else' + T + '\n'
       '\tstd::atomic<uint64_t>* const p6_moved = nullptr;' + T + '\n'
       '#endif' + T + '\n'
       '\tconst auto p6_old = [&]() -> const char* {' + T + ': today\'s two lines, as a function\n')
post = ('\treturn why; };' + T + '\n'
        '\tconst char* why = bc5::p6::why(ib, num_dwords, p6_old, p6_moved);' + T + ': asked once per pending acb; word off: p6_old() every time\n')
assert s.count(a) == 1, 'acb_ring\'s two refusal lines not found once'
s = s.replace(a, pre + a + post)
i = s.index(pre)
assert s[:i].endswith('\tif (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue\'s ring index\n'), 'w428_queue_ring is no longer called right in front of the refusal lines'
assert s[i + len(pre) + len(a) + len(post):].startswith('\tif (why == nullptr) return ring;\n')

# ---- acb_ready ----
s = ins_after(s, '\tconst int         ring       = acb_ring(ib, num_dwords); // ADR 0009\n',
              '\tconst bc5::p6::Entry* const p6_k = bc5::p6::kept(ib, num_dwords);' + T + ': this pending acb\'s wait list and writes, or null\n'
              '\tconst bc5::p6::Entry* const p6_e = bc5::p6::check() ? nullptr : p6_k;' + T + ': the list drives the walk\n'
              '\tconst bc5::p6::Entry* const p6_c = bc5::p6::check() ? p6_k : nullptr;' + T + ': BC5_MCA_CHECK: the old walk runs, the list is only compared\n'
              '\tsize_t                      p6_w = 0;' + T + ': the next listed wait\n')
# (bake 0448f) the loop head is pinned with acb_ready's `done` lookup in front: 3ac8bbf4's rr439_waits has the same two lines
s = ins_after(s, '\t\tif (e.ib == ib && e.num_dwords == num_dwords) done = e.done;\n\t}\n\tstd::vector<uint64_t> written;\n\tfor (uint32_t i = 0; i < num_dwords;) {\n',
              '\t\tif (p6_e != nullptr && !bc5::p6::next_wait(*p6_e, p6_w, i)) break;' + T + ': straight to the next wait no earlier packet writes; none: ready\n')
s = ins_after(s, '\t\t\t\t// Experiment 0055: a wait the ring\'s pending writes will satisfy does not hold the buffer back.\n',
              '\t\t\t\tif (p6_c != nullptr) bc5::p6::check_wait(*p6_c, p6_w, i, label, std::find(written.begin(), written.end(), label) != written.end());' + T + '\n')
s = ins_after(s, '\t\t\t\t\t\tstd::vector<uint64_t> after;\n',
              '\t\t\t\t\t\tif (p6_e == nullptr) {' + T + ': the tail walk, only without a kept list\n')
s = ins_after(s, '\t\t\t\t\t\t\tk += lk;\n\t\t\t\t\t\t}\n',
              '\t\t\t\t\t\t} else bc5::p6::after_writes(*p6_e, i, after);' + T + '\n'
              '\t\t\t\t\t\tif (p6_c != nullptr) bc5::p6::check_after(*p6_c, i, after);' + T + '\n')
s = ins_before(s, '\tg_unready_label = 0;\n\treturn true;\n}\n',
               '\tif (p6_c != nullptr) bc5::p6::check_end(*p6_c, p6_w);' + T + '\n')

# ---- submit, the "ring" kind ----
a = '\t\t\t\t\t\tt_ring = acb_ring(t, tn); // ADR 0009\n'
assert s.count(a) == 1
s = s.replace(a, '\t\t\t\t\t\tbc5::p6::at_submit(t_queue_idx, ib + q);' + T + ': the queue entry being submitted\n' + a +
              '\t\t\t\t\t\tbc5::p6::leave(t, tn);' + T + ': it leaves its queue: its kept answer goes\n')

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'), s.count('\n'))
assert n1[0] - n0[0] == 1 and n1[1] - n0[1] == 1, name + ': the #if / #endif balance is not +1 / +1'
assert n1[2] - n0[2] == n1[3] - n0[3] == 2, name + ': the brace balance is not +2 / +2'
assert n1[4] - n0[4] == 23 and s.count(T) == 23, name + ': not exactly 23 inserted lines'
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(path, 'wb').write(outb)
shutil.copyfile(hdr_src, os.path.join(hdr_dir, 'acb_once.hpp'))
print('mkp6: wrote %s md5 %s (%s line ends kept), 23 lines inserted; installed ../bc5/acb_once.hpp md5 %s' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF', hashlib.md5(open(hdr_src, 'rb').read()).hexdigest()))
