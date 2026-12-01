#!/usr/bin/env python3
# BC5 exp 0448 (tag fw448): the title's flip wait ends when the flip has been presented, for undeferred flips too.
# The difference (kit/STALL-CATCHER-PLAN.md): a title waits on its buffer's flip label before it renders into that
# buffer again; a console writes the label when the flip has happened. The host counts outstanding flips only for
# DEFERRED flips; with undeferred flips (the second title) the count is always zero, so the waiter clears the label
# itself at once, about once a flip, and the wait gates nothing.
# The fix, behind BC5_DIRECT_FLIP_WAIT_EVENT (off unless set and not "0"; "1" means a bound of 2000 ms, any other
# number is the bound in ms; read in lean and normal; no title key):
#   - every undeferred flip that was accepted is counted per buffer index when it is submitted and uncounted by the
#     thread that clears its label after the presentation (always, switch or not: two atomics);
#   - at a top-level flip-label wait, with the switch, the host waits while a deferred OR an undeferred flip of that
#     buffer is outstanding and the label is still set, up to the bound instead of 100 ms. The label is cleared by
#     the flip's own thread; the waiter clears it only when the bound ran out (as today) or no flip is outstanding.
# Not changed: the wait in chained pieces (it runs under the device mutex; its 100 ms bound stays), a flip call that
# failed (its label is cleared at once, nothing is counted), the deferred path.
# Counted, normal build only: once a second "[fw448] sum": waits entered with the switch, ended by the flip, ended
# by the bound, the longest wait.
# Usage: python3 mkfw448.py <dir with bc5LleAgc.cpp, the census patchers, mkcb448.py and mkui448.py applied>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkfw448.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
assert 'fw448' not in raw, name + ': already applied'
assert 'hl448_note' in raw, name + ': mkhl448.py is not applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))


def rep(a, b):
    global s
    assert s.count(a) == 1, 'anchor %r found %d times, not 1' % (a[:70], s.count(a))
    s = s.replace(a, b)


def after_line(anchor, add, lines_after=0):
    """Insert `add` (given without indent, one statement per line) after the line holding anchor, or lines_after
    lines further down, with that line's indent."""
    global s
    assert s.count(anchor) == 1, 'anchor %r found %d times, not 1' % (anchor[:70], s.count(anchor))
    i = s.index(anchor)
    ind = s[s.rfind('\n', 0, i) + 1:i]
    assert ind.strip() == '', 'the anchor %r does not start its line' % anchor[:50]
    j = s.index('\n', i) + 1
    for _ in range(lines_after):
        j = s.index('\n', j) + 1
    s = s[:j] + ''.join(ind + l + '\n' if not l.startswith('#') else l + '\n' for l in add) + s[j:]


# 1. the count of undeferred flips outstanding, and the switch
rep('static std::atomic<int>  g_flip_pending[64];\n',
    'static std::atomic<int>  g_flip_pending[64];\n'
    'static std::atomic<int>  g_flip_out[64]; // exp 0448 (tag fw448): undeferred flips accepted and not yet presented, per buffer\n'
    '// exp 0448 (tag fw448): BC5_DIRECT_FLIP_WAIT_EVENT: the bound in ms of a top-level flip-label wait that waits for the\n'
    '// flip itself, deferred or not ("1": 2000); 0: off, the wait as before (mkfw448.py).\n'
    'static uint64_t fw448_ms() {\n'
    '\tstatic const uint64_t v = [] {\n'
    '\t\tconst char* e = std::getenv("BC5_DIRECT_FLIP_WAIT_EVENT");\n'
    '\t\tif (e == nullptr || e[0] == 0 || (e[0] == \'0\' && e[1] == 0)) return uint64_t {0};\n'
    '\t\tconst unsigned long n = std::strtoul(e, nullptr, 10);\n'
    '\t\treturn static_cast<uint64_t>(n <= 1 ? 2000 : n);\n'
    '\t}();\n'
    '\treturn v;\n'
    '}\n')
# 2. the counters' line (normal only), before the host-label census block
rep('// exp 0448 (tag hl448): the census of labels the host writes (mkhl448.py).',
    '// exp 0448 (tag fw448): what the flip waits did, once a second (mkfw448.py).\n'
    'static void fw448_note(bool by_bound, double ms) {\n'
    '\tstatic std::atomic<uint64_t> n_in {0}, n_flip {0}, n_bound {0}, max_us {0};\n'
    '\tstatic std::atomic<int64_t>  last_sum {0};\n'
    '\tn_in++;\n'
    '\t(by_bound ? n_bound : n_flip)++;\n'
    '\tconst uint64_t us = static_cast<uint64_t>(ms * 1e3);\n'
    '\tuint64_t       m  = max_us.load();\n'
    '\twhile (us > m && !max_us.compare_exchange_weak(m, us)) {}\n'
    '\tconst double  now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();\n'
    '\tconst int64_t sec = static_cast<int64_t>(now);\n'
    '\tint64_t       l   = last_sum.load();\n'
    '\tif (sec > l && last_sum.compare_exchange_strong(l, sec))\n'
    '\t\tstd::fprintf(DE448_OUT, "[fw448] sum: t=%.3f flip waits entered %" PRIu64 ", ended by the flip %" PRIu64 ", ended by the bound of %" PRIu64 " ms %" PRIu64 "; the longest %.2f ms\\n", now,\n'
    '\t\t             n_in.load(), n_flip.load(), fw448_ms(), n_bound.load(), static_cast<double>(max_us.load()) / 1e3);\n'
    '}\n'
    '// exp 0448 (tag hl448): the census of labels the host writes (mkhl448.py).')
# 3. the wait: also while an undeferred flip of the buffer is outstanding, up to the switch's bound
rep('\t\t\t\t\t\t\tif (g_flip_pending[idx].load() > 0) {\n',
    '\t\t\t\t\t\t\tconst uint64_t fw448 = fw448_ms(); // exp 0448 (tag fw448)\n'
    '\t\t\t\t\t\t\tif (g_flip_pending[idx].load() > 0 || (fw448 != 0 && g_flip_out[idx].load() > 0)) {\n')
rep('while (g_flip_pending[idx].load() > 0 && !wait_satisfied(p, op == 0x93) && SoftCp::now_ns() - tw < 100\'000\'000ull) {\n',
    'while ((g_flip_pending[idx].load() > 0 || (fw448 != 0 && g_flip_out[idx].load() > 0)) && !wait_satisfied(p, op == 0x93) &&\n'
    '\t\t\t\t\t\t\t\t       SoftCp::now_ns() - tw < (fw448 != 0 ? fw448 * 1\'000\'000ull : 100\'000\'000ull)) { // exp 0448 (tag fw448)\n')
after_line('static std::atomic<uint64_t> n_waited {0};\n', [
    '#ifndef BC5_LEAN',
    'if (fw448 != 0) fw448_note(SoftCp::now_ns() - tw >= fw448 * 1\'000\'000ull, static_cast<double>(SoftCp::now_ns() - tw) / 1e6); // exp 0448 (tag fw448)',
    '#endif',
], lines_after=-1 + 1 - 1)
# 4. the undeferred flip: counted when queued for its label clear, uncounted after the clear
a = 'lq.emplace_back(handle, index);\n'
assert s.count(a) == 1, 'the undeferred queue line is found %d times' % s.count(a)
i = s.index(a)
ind = s[s.rfind('\n', 0, i) + 1:i]
s = s[:i] + 'Bc5Gc::g_flip_out[index]++; // exp 0448 (tag fw448): before the clearing thread can see the request\n' + ind + s[i:]
after_line('VideoOut::Bc5VideoOutWaitFlipDone(it.first, it.second);\n', ['Bc5Gc::g_flip_out[it.second]--; // exp 0448 (tag fw448): after the label was cleared'], lines_after=1)
assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1], name + ': the #if / #endif balance changed'
open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkfw448: bc5LleAgc.cpp: the count and the switch, the counters\' line, the wait, the undeferred flip')
