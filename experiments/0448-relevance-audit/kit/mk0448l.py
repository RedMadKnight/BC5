#!/usr/bin/env python3
# BC5 exp 0448, the lean bake, cut 1: diagnostics that the LEAN build still carries in its binary, compiled out. The
# normal build is not changed: every edit is an `#ifdef BC5_LEAN` branch beside the code as it is.
# What an off-box reading of the live unit (b479b513) shows first: most diagnostic gates already fold in lean. A gate of
# the form `static const bool v = [] { const char* e = BC5_DIAG_ENV("..."); return ...; }();` is a constant there (the
# macro is a null pointer in lean), and the code behind it is the optimiser's to drop: 24 of the unit's 28 such gates.
# What does NOT fold is what the gates do not guard, or what a gate's own initialiser does:
#   j  the journal. `journal()` is an ordinary variadic function that returns at once in lean (its directory is never
#      set there), so each of its call sites still evaluates its arguments, passes them and keeps its format string in
#      the binary: about 300 sites in the unit. In lean it becomes an empty inline function: the arguments are still
#      evaluated exactly as before (no behaviour change, also where an argument has a side effect), and the call and its
#      string go.
#   g  the gates whose initialiser has a side effect (a journal or stderr line), which keeps them from folding. Cut 1
#      folds one: fl_crumbs_on(), the gate of the fast-launch crumbs block (the largest diagnostic block of the unit).
# Left for later cuts, each needing its body read: three more gates with a side effect in their initialiser
# (BC5_GUARD_LAZY_BY_DATA, BC5_GUARD_BYDATA_NAMES, the meshlet switches), the per-submit clock reads that feed only the
# stat and profile lines, the start-up stderr lines, the test seams, and the backend (one archive for both builds).
# Whether a block really is in the lean binary is measured, not assumed: chain0448a.sh counts the BC5 texts in the
# shared and the private lean binaries.
# Usage: python3 mk0448l.py [--tags jg] <dir>     <dir> holds bc5LleAgc.cpp (it may already carry mk0448a.py's edits).
# Every anchor must be found exactly once; the file is written only when every edit applied.
import os
import sys

args = sys.argv[1:]
tags = 'jg'
if args and args[0] == '--tags':
    tags = args[1]
    args = args[2:]
assert len(args) == 1 and tags and set(tags) <= set('jg'), 'usage: mk0448l.py [--tags jg] <dir>'
P = os.path.join(args[0], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in raw
L = raw.replace('\r\n', '\n').split('\n')
assert not any('(tag ln448' in l for l in L), 'already patched'


def find(sub, exact=False):
    hits = [i for i, l in enumerate(L) if (l == sub if exact else sub in l)]
    assert len(hits) == 1, 'anchor %r found %d times' % (sub[:70], len(hits))
    return hits[0]


def end_of(i):
    """The first line that is exactly '}' after line i: the end of a function that starts in column 0."""
    for j in range(i + 1, len(L)):
        if L[j] == '}':
            return j
    raise AssertionError('no end of the function at line %d' % (i + 1))


n_if = sum(1 for l in L if l.lstrip().startswith('#if'))
n_end = sum(1 for l in L if l.lstrip().startswith('#endif'))
assert n_if == n_end, 'the unit\'s #if / #endif do not balance before the edit'
edits = 0

if 'j' in tags:
    i = find('static void journal(const char* fmt, ...) {', exact=True)
    j = end_of(i)
    assert 30 <= j - i <= 80, 'journal() spans %d lines, not what this edit expects' % (j - i)
    assert not any(l.lstrip().startswith('#') for l in L[i:j + 1]), 'journal() holds a preprocessor line'
    L[j + 1:j + 1] = ['#endif']
    L[i:i] = ['#ifdef BC5_LEAN',
              '// exp 0448 (tag ln448j): the lean build has no journal. The function already returned at once there (its',
              '// directory is never set in lean); as an empty inline function its call sites still evaluate their arguments',
              '// as before, and the call and its format string are the optimiser\'s to drop.',
              'static inline void journal(const char*, ...) {}',
              '#else']
    edits += 1

if 'g' in tags:
    i = find('static bool fl_crumbs_on() {', exact=True)
    j = end_of(i)
    assert j - i == 7, 'fl_crumbs_on() spans %d lines, not 7' % (j - i)
    assert 'bc5::env_on(BC5_DIAG_ENV("BC5_DIRECT_FL_CRUMBS"))' in L[i + 2] and L[i + 6].strip() == 'return on;'
    L[j:j] = ['#endif']
    L[i + 1:i + 1] = ['#ifdef BC5_LEAN',
                      '\treturn false; // exp 0448 (tag ln448g): a diagnostic; its word is a null pointer in lean, and without the',
                      '\t              // initialiser\'s journal line the gate is a constant, so the block behind it folds',
                      '#else']
    edits += 1

n_if2 = sum(1 for l in L if l.lstrip().startswith('#if'))
n_end2 = sum(1 for l in L if l.lstrip().startswith('#endif'))
assert n_if2 - n_if == edits and n_end2 - n_end == edits and n_if2 == n_end2, 'the #if / #endif balance is wrong after the edit'
out = '\n'.join(L)
if crlf:
    out = out.replace('\n', '\r\n')
open(P, 'wb').write(out.encode('utf-8', 'surrogateescape'))
print('mk0448l: tags %s: %d edits, +%d lines' % (tags, edits, len(L) - len(raw.replace('\r\n', '\n').split('\n'))))
