#!/usr/bin/env python3
# BC5 exp 0448, cut W: the bounds that waited a fixed time and then went on. On top of cut 1 (mk0448a.py).
# The rule (the maintainer, through the top session): a bound that silently continues hides a bug. Where the condition
# it guarded against really happens, the run ends with the fault record, and the record names the condition.
# These are the bounds the stock census counted as never firing on three titles (experiments/0448-relevance-audit/
# E-RESULTS.md) - with one exception found afterwards: in the second title's hang of 2026-11-29 the give-up fired
# once, 4 s before the ring hung, and the run went on without a trace outside the journal (E-RESULTS.md, the
# correction). With this cut that run ends at the give-up, with the state of that moment.
#   e  -EFAULT from a submission: no resync and retry; the run ends, naming it.
#   q  a queue deferred for a cross-queue wait that is not met after 10 s: no "proceeding"; the run ends, naming the
#      queue, the label and its value.
#   g  a wait of the submit path that is neither served, nor kept for the GPU, nor met: no "GIVEN UP", no "CYCLE ...
#      not waited for"; the run ends, naming the wait, the label, its value and which of the two it was.
# What the cut does NOT remove, and why (CUT-W.md has the reading per bound): the times themselves. Each of these
# waits is for work of ANOTHER thread or queue that may not exist yet, so nothing on the GPU side guarantees that it
# ends, and the host has no proof of a deadlock at hand; a time is the only detector there is today. What changes is
# what happens at that time: a record instead of going on. The two 8 ms polls of the two-ring path are not touched:
# their expiry only chooses the next path (the head split), which is taken thousands of times a run; where that path
# then fails is tag g's place.
# Usage: python3 mk0448w.py [--tags eqg] <dir>      <dir> holds bc5LleAgc.cpp (cut 1's, or later cuts on top).
import os
import re
import sys

args = sys.argv[1:]
tags = 'eqg'
if args and args[0] == '--tags':
    tags = args[1]
    args = args[2:]
assert len(args) == 1 and tags and set(tags) <= set('eqg'), 'usage: mk0448w.py [--tags eqg] <dir>'
P = os.path.join(args[0], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
assert '(tag w448)' not in s, 'already patched'
assert '(tag dc448' in s and 'fr412::on' not in s, 'bc5LleAgc.cpp is not cut 1 (mk0448a.py)'
n0 = s.count('\n')


def rep(a, b, which=None):
    """Replaces the one occurrence of a (or, with which, that occurrence of several)."""
    global s
    c = s.count(a)
    if which is None:
        assert c == 1, 'anchor %r found %d times' % (a[:70], c)
        s = s.replace(a, b)
    else:
        assert c > which, 'anchor %r found %d times' % (a[:70], c)
        i = -1
        for _ in range(which + 1):
            i = s.index(a, i + 1)
        s = s[:i] + b + s[i + len(a):]


# ---- the common part: the declaration ahead, the function after the record's, the record's own line ----
J = 'static void journal(const char* fmt, ...) __attribute__((format(printf, 1, 2)));\n'
assert s.count(J) == 2, 'the journal declaration found %d times, not 2' % s.count(J)
rep(J, J + '[[noreturn]] static void w448_end(const char* what); // exp 0448 (tag w448): a bound that used to go on ends the run with the record\n', which=0)
A = '[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {\n'
assert s.count(A) == 1
rep(A, '// exp 0448 (tag w448): what a bound that used to go on found; printed in the record. Set once, by w448_end.\n'
       'static char g_w448_what[320] = {0};\n' + A)
R = '\t\tstd::fprintf(f, "what the host saw: a submission %s (rc %d); the kernel\'s last fault address 0x%" PRIx64 ", status 0x%08x (%s)\\n", timed_out ? "timed out after 2 s" : "failed", rc, fault, status,\n'
assert s.count(R) == 1, 'the record\'s "what the host saw" line found %d times' % s.count(R)
rep(R, '\t\tif (g_w448_what[0] != 0) { // exp 0448 (tag w448): no submission failed; a wait the host could not serve ended the run\n'
       '\t\t\tstd::fprintf(f, "what the host saw (exp 0448, a bound that used to go on): %s\\n", g_w448_what);\n'
       '\t\t}\n' + R)
i = s.index(A)
j = s.index('\n}\n', i) + len('\n}\n')
s = s[:j] + ('// exp 0448 (tag w448): the end of a run at a bound that used to wait a fixed time and then go on. The condition is\n'
             '// written to the journal, to stderr and into the record.\n'
             '[[noreturn]] static void w448_end(const char* what) {\n'
             '\tstd::snprintf(g_w448_what, sizeof(g_w448_what), "%s", what);\n'
             '\tjournal("exp 0448 (tag w448): %s: the game ends here with a record\\n", what);\n'
             '\tstd::fprintf(stderr, "[bc5] exp 0448 (tag w448): %s: the game ends here with a record\\n", what);\n'
             '\tfr412_record_and_exit(0, 0, false, 0);\n'
             '}\n') + s[j:]
edits = 4

if 'e' in tags:
    a = ('\tbool retried = false;\n'
         '\tif (!r.ok && !r.timed_out && r.rc == -EFAULT) {\n'
         '\t\tjournal("EFAULT, resync ... ");\n'
         '\t\tsync_mappings(true, true, true);\n'
         '\t\tmaps_p  = g_dev->sorted_mappings();\n'
         '\t\tretried = true;\n')
    i = s.find(a)
    assert s.count(a) == 1, 'the EFAULT resync found %d times' % s.count(a)
    j = s.index('\n\t}\n', i) + len('\n\t}\n')
    assert s[i:j].count('\n') == 10 and 'g_dev->submit(' in s[i:j], 'the EFAULT resync block is not the one this edit was written for'
    s = s[:i] + ('\t// exp 0448 (tag w448): -EFAULT (a buffer of the job\'s list lost its pages) is a host bug, not a state to resync and\n'
                 '\t// retry from: the run ends with the record. The census counted 0 of them on three titles.\n'
                 '\tif (!r.ok && !r.timed_out && r.rc == -EFAULT) {\n'
                 '\t\tchar w[200];\n'
                 '\t\tstd::snprintf(w, sizeof(w), "submit #%" PRIu64 " %s %u dwords on ring %d was refused with EFAULT (a buffer of its list lost its pages)", n, kind, num_dwords, qring);\n'
                 '\t\tw448_end(w);\n'
                 '\t}\n') + s[j:]
    rep('qring, r.rc, retried ? ", after the -EFAULT retry" : "");', 'qring, r.rc, "");')
    # The flag went with the retry: its three later uses in the same function go too (2026-11-29: the first form left
    # them and the unit did not compile: use of undeclared identifier 'retried'; its check looked only 3,000 characters
    # ahead). The job's own field stays, never set.
    rep('\t\tit.job.retried    = retried;\n', '')
    flag = r'(?<![.\w])retried \? " \(retried\)" : ""'
    assert len(re.findall(flag, s)) == 2, 'the retry flag is printed in %d places, not 2' % len(re.findall(flag, s))
    s = re.sub(flag, '""', s)
    nostr = lambda x: re.sub(r'"(\\.|[^"\\])*"', '""', x).split('//')[0]  # the code of a line: no string texts, no comment
    left = [x for x in s.split('\n') if re.search(r'(?<![.\w])retried\b', nostr(x)) and 'short_list = false, retried = false;' not in x]
    assert not left, 'the retry flag is still used: %r' % left[:3]
    edits += 3
    edits += 2

if 'q' in tags:
    a = ('\t\t\t\t\tif (now - s.deferred_since < 10\'000\'000\'000ull) continue; // served later\n'
         '#ifndef BC5_LEAN\n'
         '\t\t\t\t\tDirect::ng438_fallback(Direct::t_unready.label); // exp 0438 (ng438): a hold of BC5_0438_INFLIGHT_NG let go here gets a BUG line\n'
         '#endif\n')
    i = s.find(a)
    assert s.count(a) == 1, 'the 10-s proceed found %d times' % s.count(a)
    j = s.index('\t\t\t\t\ts.deferred_since = 0;\n', i) + len('\t\t\t\t\ts.deferred_since = 0;\n')
    assert 'cross-queue wait unsatisfied for 10 s, proceeding' in s[i:j] and s[i:j].count('\n') == 6, 'the 10-s proceed block is not the one this edit was written for'
    s = s[:i] + ('\t\t\t\t\tif (now - s.deferred_since < 10\'000\'000\'000ull) continue; // served later\n'
                 '\t\t\t\t\t{ // exp 0448 (tag w448): not "proceeding": a queue whose cross-queue wait is not met after 10 s is stuck; the run ends\n'
                 '\t\t\t\t\t\tconst auto& u = Direct::t_unready;\n'
                 '\t\t\t\t\t\tchar        w[240];\n'
                 '\t\t\t\t\t\tstd::snprintf(w, sizeof(w), "queue %u/%u/%u/0x%x was deferred 10 s: its buffer (%u dwords) waits at %u on 0x%" PRIx64 " (function %u, value 0x%" PRIx64 "), and nothing met it",\n'
                 '\t\t\t\t\t\t              q.a, q.b, q.c, q.d, u.num_dwords, u.pos, u.label, u.function, u.value);\n'
                 '\t\t\t\t\t\tDirect::w448_end(w);\n'
                 '\t\t\t\t\t}\n') + s[j:]
    edits += 1

if 'g' in tags:
    a = '\t\t\t\t\tif (!ok) t_wait_given_up = true;\n'
    assert s.count(a) == 1, 'the given-up flag line found %d times' % s.count(a)
    k = s.index(a)
    before = s[s.rindex('if (!ok) journal("cpu-wait ', 0, k):k]
    assert before.count('\n') == 4 and 'wd438_record(' in before, 'the lines between the cpu-wait journal line and the flag are not the ones this edit was written for'
    s = s[:k] + ('\t\t\t\t\tif (!ok && !(g_dev && g_dev->wedged())) { // exp 0448 (tag w448): not "given up" and not "cycle, not waited for": the run ends\n'
                 '\t\t\t\t\t\tchar w[260];\n'
                 '\t\t\t\t\t\tstd::snprintf(w, sizeof(w), "%s %u dwords: the wait at %u on 0x%" PRIx64 " (value 0x%" PRIx64 ") was not served, kept for the GPU or met after %.1f ms: %s", kind, num_dwords, i, label,\n'
                 '\t\t\t\t\t\t              static_cast<uint64_t>(*reinterpret_cast<const volatile uint32_t*>(label & ~3ull)), static_cast<double>(SoftCp::now_ns() - t0) / 1e6,\n'
                 '\t\t\t\t\t\t              broken ? "a cycle (the queue that would write it waits on a label this buffer writes)" : "no writer came");\n'
                 '\t\t\t\t\t\tw448_end(w);\n'
                 '\t\t\t\t\t}\n') + s[k:]
    edits += 1

if crlf:
    s = s.replace('\n', '\r\n')
open(P, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mk0448w: tags %s: %d edits, %+d lines' % (tags, edits, s.count('\n') - n0))
