#!/usr/bin/env python3
# BC5 exp 0448, bake 0448a, the main-side step: main's series regenerated so that it gives the swapped tree, without
# a fourth patch.
#   python3 -I regen0448.py <kyty clone> <patches dir> <bake patch> <expected tree diff> <out dir>
#     <kyty clone>    a KytyPlus repository that holds the base commit (BASE, default f266548). It is not changed:
#                     work trees are added under <out dir> and removed again.
#     <patches dir>   main's backend/kytyplus-patches (series, TREE-DIFF, the patches). Read only.
#     <bake patch>    the bake's patch against the live tree (mkbake0448.sh's 0004-bc5-bake0448.patch).
#     <expected>      the tree diff the box's swapped tree reads (pins0448.inc NEW_T); the result must give it.
#     <out dir>       receives the regenerated patches, series (unchanged) and TREE-DIFF.
# Why not a fourth patch: a diff quotes what it removes, and the bake removes the title table; a new patch would put
# title ids into the repository. Folded into the series they leave it instead.
# How a file the bake changes is folded: its whole change goes into ONE patch of the series, and every later patch's
# section for that file is dropped. Which patch: the first one that touches the file when --first names it (the
# files whose removed lines an early patch introduced: after the fold no patch holds those lines at all), else the
# last one that touches it (the smallest change of the patch files). The section becomes the diff from the file's
# state before that patch to its final state.
# The proof, done here: the base plus the regenerated series, applied as tools/scripts/kytyplus-tree.sh applies it,
# reads the expected tree diff. It also checks that the live series reads its own recorded diff first.
# Options: --first <path> (may repeat). Default --first: src/bc5/switch_defaults.hpp
#          src/graphics/presentation/settingsOverlay.cpp
import hashlib
import os
import shutil
import subprocess
import sys

args = sys.argv[1:]
first = []
pos = []
i = 0
while i < len(args):
    if args[i] == '--first':
        first.append(args[i + 1])
        i += 2
    else:
        pos.append(args[i])
        i += 1
assert len(pos) == 5, 'usage: regen0448.py [--first <path> ...] <kyty clone> <patches dir> <bake patch> <expected tree diff> <out dir>'
KY, PD, BAKE, WANT, OUT = pos
if not first:
    first = ['src/bc5/switch_defaults.hpp', 'src/graphics/presentation/settingsOverlay.cpp']
BASE = os.environ.get('BASE', 'f266548')
G = ['git', '-c', 'core.autocrlf=false', '-c', 'core.safecrlf=false']


def git(cwd, *a, data=None, ok=True):
    r = subprocess.run(G + ['-C', cwd] + list(a), input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if ok and r.returncode != 0:
        raise SystemExit('git %s failed in %s: %s' % (' '.join(a), cwd, r.stderr.decode('utf-8', 'replace')[:400]))
    return r.stdout


def tree_hash(wt):
    return hashlib.md5(git(wt, 'diff', '--no-color', BASE)).hexdigest()[:8]


def sections(data):
    """[(path or None, bytes)]: the text before the first section, then one entry per file section."""
    out = []
    cur = []
    path = None
    for line in data.split(b'\n'):
        if line.startswith(b'diff --git a/'):
            out.append((path, b'\n'.join(cur)))
            cur = [line]
            path = line.split(b' b/', 1)[1].decode('utf-8')
        else:
            cur.append(line)
    out.append((path, b'\n'.join(cur)))
    return out


def join(secs):
    return b'\n'.join(t for p, t in secs if not (p is None and t == b''))


series = [l.strip() for l in open(os.path.join(PD, 'series'), encoding='utf-8') if l.strip() and not l.startswith('#')]
assert len(series) >= 1
recorded = [l.split() for l in open(os.path.join(PD, 'TREE-DIFF'), encoding='utf-8') if l.strip() and not l.startswith('#')][0][1]
os.makedirs(OUT, exist_ok=True)
W = os.path.join(OUT, 'wt-replay')
V = os.path.join(OUT, 'wt-verify')
for d in (W, V):
    git(KY, 'worktree', 'remove', '--force', d, ok=False)
    shutil.rmtree(d, ignore_errors=True)
git(KY, 'worktree', 'prune')
bake_files = [p for p, _ in sections(open(BAKE, 'rb').read()) if p]
assert bake_files, 'the bake patch names no file'


def snap(wt):
    s = {}
    for f in bake_files:
        p = os.path.join(wt, f)
        s[f] = open(p, 'rb').read() if os.path.isfile(p) else None
    return s


def apply(wt, patch):
    created = subprocess.run(G + ['-C', wt, 'apply', '--summary', patch], stdout=subprocess.PIPE).stdout.decode('utf-8', 'replace')
    for l in created.split('\n'):
        if l.startswith(' create mode'):
            f = os.path.join(wt, l.split()[-1])
            if os.path.isfile(f):
                os.remove(f)
    git(wt, 'apply', '--whitespace=nowarn', '--intent-to-add', patch)


# 1. replay the live series and the bake, keeping the bake files' state after every step
git(KY, 'worktree', 'add', '-q', '--detach', W, BASE)
try:
    states = [snap(W)]
    touched = []
    for name in series:
        p = os.path.join(PD, name)
        touched.append([q for q, _ in sections(open(p, 'rb').read()) if q])
        apply(W, p)
        states.append(snap(W))
    live = tree_hash(W)
    assert live == recorded, 'the live series reads %s, not the recorded %s' % (live, recorded)
    git(W, 'apply', '--whitespace=nowarn', BAKE)
    final = snap(W)
    swapped = tree_hash(W)
    assert swapped == WANT, 'the live series plus the bake patch reads %s, not the expected %s' % (swapped, WANT)
finally:
    git(KY, 'worktree', 'remove', '--force', W, ok=False)

# 2. fold each bake file into one patch of the series
T = os.path.join(OUT, 'tmp-diff')
new = {name: sections(open(os.path.join(PD, name), 'rb').read()) for name in series}
report = []
for f in bake_files:
    owners = [k for k, t in enumerate(touched) if f in t]
    assert owners, '%s is in no patch of the series (a file the bake adds needs a rule of its own)' % f
    k = owners[0] if f in first else owners[-1]
    before, after = states[k][f], final[f]
    assert after is not None, 'the bake deletes %s: not handled' % f
    shutil.rmtree(T, ignore_errors=True)
    os.makedirs(os.path.join(T, os.path.dirname(f)))
    git(T, 'init', '-q')
    if before is not None:
        open(os.path.join(T, f), 'wb').write(before)
        git(T, 'add', '-A')
        git(T, '-c', 'user.name=bake', '-c', 'user.email=bake@localhost', 'commit', '-q', '-m', 'before')
    open(os.path.join(T, f), 'wb').write(after)
    if before is None:
        git(T, 'add', '-N', f)
    sec = git(T, 'diff', '--no-color', '--', f).rstrip(b'\n')
    for j in owners:
        if j < k:  # an earlier patch's section stands: the fold starts from the state it leaves
            continue
        name = series[j]
        out = []
        for p, t in new[name]:
            if p == f:
                if j == k:
                    out.append((p, sec if sec else None))
            else:
                out.append((p, t))
        new[name] = [(p, t) for p, t in out if t is not None]
    report.append('%s: folded into %s%s' % (f, series[k], ''.join('; its section dropped from ' + series[j] for j in owners if j > k)))
shutil.rmtree(T, ignore_errors=True)
for name in series:
    data = join(new[name])
    if not data.endswith(b'\n'):
        data += b'\n'
    open(os.path.join(OUT, name), 'wb').write(data)
shutil.copy(os.path.join(PD, 'series'), os.path.join(OUT, 'series'))

# 3. the proof: the base plus the regenerated series reads the expected tree diff
git(KY, 'worktree', 'add', '-q', '--detach', V, BASE)
try:
    for name in series:
        apply(V, os.path.join(OUT, name))
    got = tree_hash(V)
    for f in bake_files:
        assert open(os.path.join(V, f), 'rb').read() == final[f], '%s after the regenerated series is not the swapped tree\'s' % f
finally:
    git(KY, 'worktree', 'remove', '--force', V, ok=False)
assert got == WANT, 'the regenerated series reads %s, not the expected %s' % (got, WANT)
td = open(os.path.join(PD, 'TREE-DIFF'), encoding='utf-8').read().split('\n')
head = [l for l in td if l.startswith('#')][:1]
open(os.path.join(OUT, 'TREE-DIFF'), 'w', encoding='utf-8', newline='\n').write(
    '\n'.join(head + ['# The shared builds\' tree since bake 0448a (experiment 0448): the series below, regenerated with the bake folded in;',
                      '# before it %s. A bake that changes a patch updates this line in the same commit;' % recorded,
                      '# tools/scripts/kytyplus-tree.sh check fails on any other tree.', '%s %s' % (BASE if BASE == 'f266548' else 'f266548', got), '']))
for r in report:
    print(r)
for name in series:
    a = hashlib.md5(open(os.path.join(PD, name), 'rb').read()).hexdigest()[:8]
    b = hashlib.md5(open(os.path.join(OUT, name), 'rb').read()).hexdigest()[:8]
    print('%s: %s -> %s%s' % (name, a, b, '' if a != b else ' (unchanged)'))
print('regen0448: the live series reads %s; with the bake %s; the regenerated series reads %s: equal to the expected %s' % (live, swapped, got, WANT))
