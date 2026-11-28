#!/usr/bin/env python3
# BC5 exp 0448, the "no behaviour change" bake, cut 1: code that no path reaches, taken out of the LIVE tree's files
# (KytyPlus f266548 + series 0001-0003; the unit bc5LleAgc.cpp is b479b513). Three groups, each selectable so that a
# regression can be bisected by building with one group less:
#   a  the fence-timeout recovery and the label-reset family. A fence timeout always ends the game with the fault
#      record ([[noreturn]]; the off word BC5_FAULT_RECORD is taken out of the environment at start), so the reopen
#      behind it, the g_recovering flag and its two polls never run; m11_on() returns a constant false, so the
#      label-reset family (m11_*, rl412) and its test seams do nothing.
#   b  a function nothing references (forget_step; its word BC5_GUARD_FORGET has no reader).
#   c  the readers of the words in kIgnored. Apply() takes those words out of the environment before any reader runs,
#      so each reader always sees "unset": the reader becomes that constant and the table and its loop go. Needs a
#      (BC5_FAULT_RECORD's reader is group a's).
# What cut 1 leaves for later cuts, each on top of a build that compiled: the guardian except its ledger, the
# acb-inherit modes, the seven exp-0380 arms of the backend, the meshlet-sample and flush arms, the soft-CP catchers,
# the zero-scan hooks and port pack 1's old paths. They share helpers with live code, and this script was written
# without a compiler for the unit (see the README of this kit).
# Usage: python3 mk0448a.py [--groups abc] <dir>
#   <dir> holds the files by their base names: bc5LleAgc.cpp libAmpr.cpp audio.cpp atrac9_decoder.h libNpCppWebApi.cpp
#   switch_defaults.hpp direct.cpp. Edits in place; every anchor must be found exactly once or the script stops and
#   writes nothing (all files are written at the end).
import os
import sys

args = sys.argv[1:]
groups = 'abc'
if args and args[0] == '--groups':
    groups = args[1]
    args = args[2:]
assert len(args) == 1, 'usage: mk0448a.py [--groups abc] <dir>'
assert set(groups) <= set('abc') and groups, groups
assert 'a' in groups or 'c' not in groups, 'group c needs group a (the fault record word)'
D = args[0]
FILES = {}
CRLF = {}
STATS = []


def load(name):
    if name not in FILES:
        raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
        CRLF[name] = '\r\n' in raw
        s = raw.replace('\r\n', '\n')
        assert '(tag dc448' not in s, name + ': already patched'
        FILES[name] = s.split('\n')
    return FILES[name]


def find(name, sub, start=0, what='anchor'):
    L = load(name)
    hits = [i for i in range(start, len(L)) if sub in L[i]]
    assert len(hits) == 1, '%s: %s %r found %d times' % (name, what, sub[:70], len(hits))
    return hits[0]


def first_after(name, sub, start):
    L = load(name)
    for i in range(start, len(L)):
        if sub in L[i]:
            return i
    raise AssertionError('%s: no %r after line %d' % (name, sub[:70], start + 1))


def cut(name, a, b, new=(), most=None, tag=''):
    """Replace lines [a, b) by `new`."""
    L = load(name)
    assert 0 <= a < b <= len(L)
    if most is not None:
        assert b - a <= most, '%s: %s would cut %d lines, more than %d' % (name, tag, b - a, most)
    STATS.append((name, tag, b - a, len(new)))
    L[a:b] = list(new)


def cut_between(name, start_sub, stop_sub, new=(), most=None, tag=''):
    a = find(name, start_sub)
    b = find(name, stop_sub)
    assert a < b, (start_sub[:50], stop_sub[:50])
    cut(name, a, b, new, most, tag)


def cut_through(name, start_sub, end_sub, new=(), most=None, tag=''):
    a = find(name, start_sub)
    b = first_after(name, end_sub, a)
    cut(name, a, b + 1, new, most, tag)


def drop_lines(name, sub, count, tag=''):
    L = load(name)
    hits = [i for i in range(len(L)) if sub in L[i]]
    assert len(hits) == count, '%s: %r found %d times, not %d' % (name, sub[:70], len(hits), count)
    for i in reversed(hits):
        del L[i]
    STATS.append((name, tag, count, 0))


def sub1(name, old, new, tag=''):
    i = find(name, old)
    L = load(name)
    assert L[i].count(old) == 1
    L[i] = L[i].replace(old, new)
    STATS.append((name, tag, 1, 1))


def gone(name, *subs):
    L = load(name)
    for s in subs:
        hits = [i + 1 for i, l in enumerate(L) if s in l]
        assert not hits, '%s: %r still at lines %s' % (name, s, hits[:8])


U = 'bc5LleAgc.cpp'

if 'a' in groups:
    # the label-reset family's head: its comment, names, m11_on, the switch line, the guest test, the reopen count,
    # m11_head_check
    cut_between(U, '// Experiment 0401 series e11 (tag m11, mkm110401.py', '// Experiment 0412 (tag mr412): BC5_GUARD_LEARN_LOG.',
                most=60, tag='a: m11 head')
    # the guardian's defer takes the reopen count: always 0 (nothing reopens)
    sub1(U, 'g412::mono_ns(), g_m11_reopens.load());', 'g412::mono_ns(), 0); // exp 0448 (tag dc448a): no device reopen exists', tag='a: reopen count')
    # an acb head no longer carries the reopen count
    i = find(U, 'uint64_t                     reopens; // exp 0401 e11 (tag m11)')
    cut(U, i, i + 1, tag='a: AcbHead field')
    sub1(U, 'g_acb_heads.push_back({ib, num_dwords, 0, {}, g_m11_reopens.load()}); // exp 0401 e11: + the reopen count',
         'g_acb_heads.push_back({ib, num_dwords, 0, {}});', tag='a: AcbHead init')
    drop_lines(U, 'm11_head_check(e->marks, e->reopens, "head");', 1, tag='a: head check call')
    drop_lines(U, 'm11_head_check(g_acb_heads[k].marks, g_acb_heads[k].reopens, "rest");', 1, tag='a: head check call')
    # the lost label writes, rl412, m11_keep_lost, m11_read, m11_after_reopen and the CPU test's seams
    cut_between(U, '// Experiment 0401 series e11 (tag m11): the label writes the jobs in flight had pending at a timeout',
                '// Experiment 0133 (BC5_DIRECT_WAIT_TRACE=1): the last pending write of a label', most=160, tag='a: m11 tail, rl412, seams')
    drop_lines(U, 'if (r.timed_out) m11_keep_lost();', 1, tag='a: keep_lost call')
    # the fault record's off word
    cut_through(U, '// Experiment 0412 (tag fr412): BC5_FAULT_RECORD. A GPU fault is a bug to remove at its source', '} // namespace fr412',
                new=['// Experiment 0412 (tag fr412): a GPU fault is a bug to remove at its source: write what is needed to find it,',
                     '// then end the game. No reopen, no recovery, and no word that turns the record off (exp 0448, tag dc448a).'],
                most=12, tag='a: fr412::on')
    sub1(U, 'if (fr412::on()) fr412_record_and_exit(', 'fr412_record_and_exit(', tag='a: record unconditional')
    # the reopen behind the record (never reached: the record does not return)
    cut_through(U, '// exp 0412 (tag nl412): no learned_add; the line above (mr412_fault_record) is all that happens for a fault',
                'm11_after_reopen(static_cast<bool>(g_dev));', most=45, tag='a: reopen')
    # g_recovering
    drop_lines(U, 'static std::atomic<bool>     g_recovering {false};', 1, tag='a: g_recovering')
    drop_lines(U, 'while (g_recovering.load()) std::this_thread::sleep_for(std::chrono::milliseconds(1));', 1, tag='a: g_recovering')
    drop_lines(U, 'g_recovering = true;', 2, tag='a: g_recovering')
    drop_lines(U, 'g_recovering = false;', 2, tag='a: g_recovering')
    sub1(U, 'while (g_cq_fences.load() >= max_in_flight || g_recovering.load()) std::this_thread',
         'while (g_cq_fences.load() >= max_in_flight) std::this_thread', tag='a: g_recovering')
    gone(U, 'm11_', 'g_m11', 'kM11Names', 'rl412', 'g_recovering', 'fr412::on', 'bc5_m11_0401')

if 'b' in groups:
    i = find(U, '// BC5_GUARD_FORGET: the forced chunks under no view of `cov` for idle_ns leave `forced`')
    j = first_after(U, 'static size_t forget_step(', i)
    assert j == i + 2, 'forget_step is not right below its comment'
    k = first_after(U, '// BC5_GUARD_APPLY_MIN_MS: true when this heap_guards_apply call is put off.', j)
    cut(U, i, k, most=30, tag='b: forget_step')
    gone(U, 'forget_step')

if 'c' in groups:
    # the unit
    i = find(U, 'static const uint64_t v = (BC5_DIAG_ENV("BC5_DIRECT_SOFT_WAIT_MS") != nullptr')
    assert 'return v;' in load(U)[i + 1]
    cut(U, i, i + 2, new=['\treturn 8ull * 1\'000\'000ull; // exp 0448 (tag dc448c): 8 ms; its word was taken out of the environment at start'],
        tag='c: SOFT_WAIT_MS')
    i = find(U, 'const char* e = BC5_DIAG_ENV("BC5_DIRECT_COMPUTE_RING");')
    assert 'return e != nullptr ? std::atoi(e) : bc5::direct::kGfxRing;' in load(U)[i + 1]
    cut(U, i, i + 2, new=['\t\treturn bc5::direct::kGfxRing; // exp 0448 (tag dc448c): its word was taken out of the environment at start'],
        tag='c: COMPUTE_RING')
    i = find(U, 'const char* e = BC5_DIAG_ENV("BC5_DIRECT_PREFIX_ALL");')
    L = load(U)
    assert 'return 2;' in L[i + 1] and 'return 0;' in L[i + 2] and 'return 3;' in L[i + 3] and L[i + 4].strip() == 'return 1;'
    cut(U, i, i + 5, new=['\t\treturn 2; // exp 0448 (tag dc448c): the prefix on draws; its word was taken out of the environment at start'],
        tag='c: PREFIX_ALL')
    # libAmpr
    A = 'libAmpr.cpp'
    i = find(A, 'static const bool sync = bc5::env_rule::on(BC5_DIAG_ENV("KYTY_BC5_APR_SYNC"));')
    assert load(A)[i + 1].strip() == 'return !sync;'
    cut(A, i, i + 2, new=['\treturn true; // exp 0448 (tag dc448c): its word was taken out of the environment at start'], tag='c: APR_SYNC')
    i = find(A, 'const char* e = BC5_DIAG_ENV("KYTY_BC5_APR_READAHEAD");')
    assert 'const long  v = e != nullptr ? std::strtol(e, nullptr, 10) : 4;' in load(A)[i + 1]
    cut(A, i, i + 2, new=['\t\tconst long v = 4; // exp 0448 (tag dc448c): its word was taken out of the environment at start'], tag='c: APR_READAHEAD')
    i = find(A, 'const char* e = BC5_DIAG_ENV("KYTY_BC5_AMM_SETBUFFER_GUARD");')
    assert 'const bool  v = e == nullptr || std::strcmp(e, "0") != 0;' in load(A)[i + 1]
    cut(A, i, i + 2, new=['\t\tconst bool v = true; // exp 0448 (tag dc448c): its word was taken out of the environment at start'],
        tag='c: SETBUFFER_GUARD')
    # audio
    S = 'audio.cpp'
    for w in ('KYTY_BC5_PAD_PW_PROPS', 'KYTY_BC5_PAD_RUMBLE_FALLBACK'):
        i = find(S, 'const char* e = BC5_DIAG_ENV("%s");' % w)
        assert 'return e == nullptr || std::strcmp(e, "0") != 0;' in load(S)[i + 1]
        cut(S, i, i + 2, new=['\t\treturn true; // exp 0448 (tag dc448c): its word was taken out of the environment at start'], tag='c: ' + w)
    # ATRAC9
    T = 'atrac9_decoder.h'
    i = find(T, 'const char* v = BC5_DIAG_ENV("KYTY_BC5_AT9_VIBRATION");')
    assert 'return v == nullptr || std::strcmp(v, "0") != 0;' in load(T)[i + 1]
    cut(T, i, i + 2, new=['\t\t\treturn true; // exp 0448 (tag dc448c): its word was taken out of the environment at start'], tag='c: AT9_VIBRATION')
    # NpCppWebApi
    N = 'libNpCppWebApi.cpp'
    i = find(N, 'const char* v2 = BC5_DIAG_ENV("KYTY_BC5_NP_SESSION_V2");')
    assert 'const bool  on = v2 == nullptr || std::strcmp(v2, "0") != 0;' in load(N)[i + 1]
    cut(N, i, i + 2, new=['\t\tconst bool on = true; // exp 0448 (tag dc448c): its word was taken out of the environment at start'],
        tag='c: NP_SESSION_V2')
    # the backend
    B = 'direct.cpp'
    i = find(B, 'if (const char *e = std::getenv("BC5_DIRECT_IB_MAX_DW"); e != nullptr && *e != 0) { // experiment 0349')
    L = load(B)
    assert 'std::strtoull(e, nullptr, 0)' in L[i + 1] and 'ib_max_dw = v;' in L[i + 2] and L[i + 3].strip() == '}'
    cut(B, i, i + 4, tag='c: IB_MAX_DW')
    # the table and its loop
    W = 'switch_defaults.hpp'
    a = find(W, '// exp 0419: words whose option is removed and whose code default (the value when unset) is the tested behaviour.')
    b = find(W, 'inline constexpr const char* kIgnored[] = {')
    e = first_after(W, 'nullptr};', b)
    L = load(W)
    rows = [l for l in L[b + 1:e] if '"' in l]
    assert len(rows) == 14, 'kIgnored has %d rows, not the 14 this cut removes' % len(rows)
    for w in ('BC5_FAULT_RECORD', 'BC5_DIRECT_COMPUTE_RING', 'BC5_DIRECT_IB_MAX_DW', 'BC5_DIRECT_PREFIX_ALL', 'BC5_DIRECT_SOFT_WAIT_MS',
              'KYTY_BC5_AMM_SETBUFFER_GUARD', 'KYTY_BC5_APR_READAHEAD', 'KYTY_BC5_APR_SYNC', 'KYTY_BC5_AT9_VIBRATION', 'KYTY_BC5_NP_SESSION_V2',
              'KYTY_BC5_PAD_PW_PROPS', 'KYTY_BC5_PAD_RUMBLE_FALLBACK', 'KYTY_BC5_SWITCH_DEFAULTS', 'BC5_GUARD_FORGET'):
        assert sum(1 for l in rows if '"%s"' % w in l) == 1, 'kIgnored row ' + w
    cut(W, a, e + 1, new=['// exp 0448 (tag dc448c): the table of ignored words is gone with their readers: each reader was always handed "unset",',
                          '// so its code now holds that answer as a constant (bc5LleAgc.cpp, libAmpr.cpp, audio.cpp, atrac9_decoder.h,',
                          '// libNpCppWebApi.cpp, the backend\'s direct.cpp). A launcher that still sets one of those words changes nothing.'],
        most=30, tag='c: kIgnored')
    i = find(W, 'for (const char* const* n = kIgnored; *n != nullptr; n++) {')
    L = load(W)
    assert L[i + 1].strip() == 'unsetenv(*n);' and L[i + 2].strip() == '}'
    cut(W, i, i + 3, tag='c: kIgnored loop')
    for name in (U, A, S, T, N, B):
        gone(name, 'BC5_FAULT_RECORD"', 'BC5_DIRECT_COMPUTE_RING"', 'BC5_DIRECT_IB_MAX_DW"', 'BC5_DIRECT_PREFIX_ALL"', 'BC5_DIRECT_SOFT_WAIT_MS"',
             'KYTY_BC5_AMM_SETBUFFER_GUARD"', 'KYTY_BC5_APR_READAHEAD"', 'KYTY_BC5_APR_SYNC"', 'KYTY_BC5_AT9_VIBRATION"', 'KYTY_BC5_NP_SESSION_V2"',
             'KYTY_BC5_PAD_PW_PROPS"', 'KYTY_BC5_PAD_RUMBLE_FALLBACK"')
    gone(W, 'kIgnored[', '= kIgnored;')

# the bracket balance of every touched file's CODE must not move (a cut that takes half a block shows here); comments
# and string or character literals are left out of the count
def code_only(text):
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        two = text[i:i + 2]
        if two == '//':
            j = text.find(chr(10), i)
            i = n if j < 0 else j
        elif two == '/*':
            j = text.find('*/', i + 2)
            i = n if j < 0 else j + 2
        elif c == '"':
            i += 1
            while i < n and text[i] != '"':
                i += 2 if text[i] == chr(92) else 1
            i += 1
        elif c == "'" and not (i > 0 and (text[i - 1].isalnum() or text[i - 1] == '_')):
            i += 1
            while i < n and text[i] != "'":
                i += 2 if text[i] == chr(92) else 1
            i += 1
        else:
            out.append(c)
            i += 1
    return ''.join(out)


for name, L in FILES.items():
    raw = code_only(open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape').replace(chr(13) + chr(10), chr(10)))
    cur = code_only(chr(10).join(L))
    for o, c in ('{}', '()', '[]'):
        before = raw.count(o) - raw.count(c)
        now = cur.count(o) - cur.count(c)
        assert before == now, '%s: the %s%s balance of the code moved from %d to %d' % (name, o, c, before, now)
for name, L in FILES.items():
    out = '\n'.join(L)
    if CRLF[name]:
        out = out.replace('\n', '\r\n')
    open(os.path.join(D, name), 'wb').write(out.encode('utf-8', 'surrogateescape'))
cut_n = sum(s[2] for s in STATS)
new_n = sum(s[3] for s in STATS)
for name in sorted(FILES):
    print('mk0448a: %s: -%d +%d lines' % (name, sum(s[2] for s in STATS if s[0] == name), sum(s[3] for s in STATS if s[0] == name)))
print('mk0448a: groups %s: %d lines out, %d in, %d edits' % (groups, cut_n, new_n, len(STATS)))
