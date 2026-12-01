#!/usr/bin/env python3
# BC5 exp 0448, cut P (tag paf448): the post race's fix, as clean code for the bake. On top of cut 1 (mk0448a.py).
# The defect (census/RESULTS.md): a chain slot's replay posted while a submit of its own chain is in flight on
# another thread runs without its buffer's marks, and possibly ahead of the job. The rule and its reasoning are in
# bc5/post_rule.hpp (a backend header, unit-tested: post_rule_test.cpp); this script puts it into the unit:
#   - the slot counts the submits of its chain that are in flight: from the moment a submit takes the segments out
#     (under the slot's lock) to the moment it adds the marks (under the same lock);
#   - the push of a replay, chain_end and the guard at the end of the owner's submit post only when
#     bc5::post_rule::posts_now says so; the chain submit's own tail then posts, with the marks;
#   - on unless BC5_0448_POST_AFTER_FLIGHT=0 (one round; then the word goes). Both builds: this is a fix, not a
#     diagnostic.
# Not here: the census (census/mkcs448.py, a private build) that counted the defect and tried this rule as an arm.
# Usage: python3 mk0448p.py <dir>      <dir> holds bc5LleAgc.cpp (cut 1's, or later cuts on top). The header and its
#   test are files beside this script (post/); the prep puts them where the build and the test step take them.
import os
import sys

assert len(sys.argv) == 2, 'usage: mk0448p.py <dir>'
P = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
assert '(tag paf448)' not in s and '(tag cs448)' not in s, 'already patched, or the census build'
assert '(tag dc448' in s and 'fr412::on' not in s, 'bc5LleAgc.cpp is not cut 1 (mk0448a.py)'
n0 = s.count('\n')
edits = 0


def rep(a, b):
    global s, edits
    assert s.count(a) == 1, 'anchor %r found %d times' % (a[:80], s.count(a))
    s = s.replace(a, b)
    edits += 1


rep('#include "bc5/direct.hpp"\n#include "bc5/ib_chain.hpp"',
    '#include "bc5/direct.hpp"\n#include "bc5/post_rule.hpp" // exp 0448 (tag paf448): when a chain slot\'s replays may be posted\n#include "bc5/ib_chain.hpp"')
rep('\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)\n',
    '\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)\n'
    '\tuint32_t                     paf448_flight = 0; // exp 0448 (tag paf448): chain submits of this slot between taking the segments and adding the marks (under mu)\n')
rep('static void chain_post_soft_locked(ChainSlot& s) {\n\tif (s.soft.empty()) return;\n',
    '// exp 0448 (tag paf448): the post rule (bc5/post_rule.hpp). On unless BC5_0448_POST_AFTER_FLIGHT=0 (one round).\n'
    'static bool paf448_on() {\n'
    '\tstatic const bool v = [] {\n'
    '\t\tconst char* e = std::getenv("BC5_0448_POST_AFTER_FLIGHT");\n'
    '\t\treturn !(e != nullptr && e[0] == \'0\' && e[1] == 0);\n'
    '\t}();\n'
    '\treturn v;\n'
    '}\n'
    '// caller holds s.mu\n'
    'static bool paf448_posts_now(const ChainSlot& s) {\n'
    '\treturn bc5::post_rule::posts_now(s.c.segs.empty(), s.in_submit, s.paf448_flight, paf448_on());\n'
    '}\n'
    'static void chain_post_soft_locked(ChainSlot& s) {\n\tif (s.soft.empty()) return;\n')
# the flight: from taking the segments to adding the marks
rep('\t\tmine.buf.swap(c.buf);\n\t\tmine.segs.swap(c.segs);\n',
    '\t\tmine.buf.swap(c.buf);\n\t\tmine.segs.swap(c.segs);\n\t\ts.paf448_flight++; // exp 0448 (tag paf448): in flight until the marks are added below\n')
rep('\tif (s.cross) { // section B.4: the marks this submission produced belong to the slot; replays wait for the chain to be empty\n'
    '\t\tstd::lock_guard lk(s.mu);\n'
    '\t\ts.marks.insert(s.marks.end(), SoftCp::t_gpu_done.begin(), SoftCp::t_gpu_done.end());\n'
    '\t\tSoftCp::t_gpu_done.clear();\n'
    '\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n'
    '\t}\n',
    '\tif (s.cross) { // section B.4: the marks this submission produced belong to the slot; replays wait for the chain to be empty\n'
    '\t\tstd::lock_guard lk(s.mu);\n'
    '\t\ts.paf448_flight--; // exp 0448 (tag paf448): the marks are added under this lock\n'
    '\t\ts.marks.insert(s.marks.end(), SoftCp::t_gpu_done.begin(), SoftCp::t_gpu_done.end());\n'
    '\t\tSoftCp::t_gpu_done.clear();\n'
    '\t\tif (paf448_posts_now(s)) chain_post_soft_locked(s); // the tail posts what the push, chain_end or the guard left to it\n'
    '\t} else { // exp 0448 (tag paf448): a slot that keeps no marks: the flight ends here\n'
    '\t\tstd::lock_guard lk(s.mu);\n'
    '\t\ts.paf448_flight--;\n'
    '\t}\n')
# the three posts from outside a submit
rep('\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s); // nothing of the buffer is held back (flushed at a wait, or never appended)\n',
    '\tif (paf448_posts_now(s)) chain_post_soft_locked(s); // nothing of the buffer is held back (flushed at a wait, or never appended), and no submit of the chain is in flight (exp 0448)\n')
rep('\t\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n\t\t}\n\t\tif (over) chain_flush(10);',
    '\t\t\tif (paf448_posts_now(s)) chain_post_soft_locked(s); // exp 0448 (tag paf448)\n\t\t}\n\t\tif (over) chain_flush(10);')
rep('\t\t\tif (!open) chain_post_soft_locked(*s);\n',
    '\t\t\tif (!open && paf448_posts_now(*s)) chain_post_soft_locked(*s); // exp 0448 (tag paf448): in_submit is false here; the flight decides\n')
# the host-made replay's push keeps its own condition: it is posted behind the chain by the same rule
rep('\ts.soft.push_back({owned->data(), n, kind, owned, eop_stat_on() ? g_eop_stat_pub.fetch_add(1, std::memory_order_relaxed) + 1 : 0}); // exp 0417: its running number\n'
    '\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n',
    '\ts.soft.push_back({owned->data(), n, kind, owned, eop_stat_on() ? g_eop_stat_pub.fetch_add(1, std::memory_order_relaxed) + 1 : 0}); // exp 0417: its running number\n'
    '\tif (paf448_posts_now(s)) chain_post_soft_locked(s); // exp 0448 (tag paf448)\n')
assert s.count('s.c.segs.empty() && !s.in_submit) chain_post_soft_locked') == 0 and s.count('s->c.segs.empty() && !s->in_submit) chain_post_soft_locked') == 0, 'a post site still has the old condition'
assert s.count('paf448_flight++') == 1 and s.count('paf448_flight--') == 2
if crlf:
    s = s.replace('\n', '\r\n')
open(P, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mk0448p: %d edits, %+d lines' % (edits, s.count('\n') - n0))
