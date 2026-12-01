#!/usr/bin/env python3
# BC5 exp 0448, bake 0448c (no title-specific word in the build): makes the swap kit on the laptop.
#   python3 -I mkbake0448c.py <bake 0448a's kit dir> <shared tree copy after bake 0448b (src/...)> <kit/ of exp 0448> <out dir>
# From bake 0448a's proven swap0448a.sh / undo0448a.sh it derives swap0448c.sh / undo0448c.sh by named text changes
# (each must match exactly once, or this stops), and writes beside them:
#   0006-bc5-bake0448c.patch   the two tree files' change: the unit (mktf448.py: the name lists out) and two rows of
#                              switch_defaults.hpp (BC5_DIRECT_EAGER_GPU_WRITE "unnamed" -> "1"; the new row
#                              BC5_DIRECT_FLIP_DEFER "1", flips deferred for every title, the interim)
#   pins0448c.inc              the source pins; NEW_T (the tree diff after the swap) and the binary pins are TO-FILL:
#                              "swap0448c.sh newt" prints NEW_T on the box (it writes nothing shared), the build line of
#                              tfchain448.sh gives the binaries and the archive.
# As bake 0448b's kit: no backend patch (the export's direct.cpp is only checked and kept), the candidate is the
# chain's private directory, the command "newt", and the check for a running emulator that also sees the runners'
# pinned copies and units.
import difflib
import hashlib
import os
import subprocess
import sys

a_dir, tree, kit, out = sys.argv[1:5]
os.makedirs(out, exist_ok=True)


def md5(b):
    return hashlib.md5(b).hexdigest()[:8]


FILES = ['src/bc5/switch_defaults.hpp', 'src/libs/bc5LleAgc.cpp']
old = {f: open(os.path.join(tree, f), 'rb').read() for f in FILES}
assert md5(old[FILES[1]]) == '787ab0d3' and md5(old[FILES[0]]) == '5e725a22', 'not the shared tree after bake 0448b'
work = os.path.join(out, '.work')
os.makedirs(work, exist_ok=True)
for f in FILES:
    open(os.path.join(work, os.path.basename(f)), 'wb').write(old[f])
subprocess.check_call([sys.executable, '-I', '-B', os.path.join(kit, 'mktf448.py'), work], stdout=subprocess.DEVNULL)
new = {f: open(os.path.join(work, os.path.basename(f)), 'rb').read() for f in FILES}
for f in FILES:
    os.remove(os.path.join(work, os.path.basename(f)))
os.rmdir(work)
assert md5(new[FILES[1]]) == '882f1d04' and md5(new[FILES[0]]) == '18d34b7d'
patch = ''
for f in FILES:
    assert b'\r' not in old[f] and b'\r' not in new[f], f + ': CR in the file'
    d = difflib.unified_diff(old[f].decode('utf-8', 'surrogateescape').splitlines(True), new[f].decode('utf-8', 'surrogateescape').splitlines(True), 'a/' + f, 'b/' + f, n=3)
    patch += 'diff --git a/%s b/%s\n' % (f, f) + ''.join(d)
pb = patch.encode('utf-8', 'surrogateescape')
open(os.path.join(out, '0006-bc5-bake0448c.patch'), 'wb').write(pb)

pins = '''# bake 0448c, no title-specific word in the build. Source pins made by mkbake0448c.py; NEW_T, the binary pins
# (NEW_N, NEW_L, NEW_A) and nothing else are filled in on the box before the swap: NEW_T from "swap0448c.sh newt", the
# binaries from the build line of tfchain448.sh.
PARTS="tf"
OLD_T=56a5a2d3; NEW_T=TO-FILL
OLD_D=c666fb63; NEW_D=c666fb63
P4=%s
TREE_PINS="%s"
BE_NEW=""
OLD_N=6a4ac841; OLD_L=1efa9e34; OLD_A=2a8ceebc
NEW_N=TO-FILL; NEW_L=TO-FILL; NEW_A=TO-FILL
CAND_DIR=privtf448  # the private build's directory name under ~/bc5-work/exp0448/d
''' % (md5(pb), ' '.join('%s=%s=%s' % (f, md5(old[f]), md5(new[f])) for f in FILES))
open(os.path.join(out, 'pins0448c.inc'), 'wb').write(pins.encode('utf-8'))


def derive(name_a, name_b, edits):
    s = open(os.path.join(a_dir, name_a), 'rb').read().decode('utf-8')
    assert '\r' not in s
    for a, b in edits:
        assert s.count(a) == 1, '%s: %r found %d times, not once' % (name_a, a[:70], s.count(a))
        s = s.replace(a, b)
    for a, b in (('0448a', '0448c'), ('pins0448.inc', 'pins0448c.inc'), ('0004-bc5-bake0448.patch', '0006-bc5-bake0448c.patch'), ('patch 0004', 'patch 0006')):
        s = s.replace(a, b)
    assert 'backend-direct.patch' not in s.split('\nset -uo pipefail')[1], name_b + ': the backend patch is still used'
    open(os.path.join(out, name_b), 'wb').write(s.encode('utf-8'))


NEWT = '''newt() { # prints the tree diff the swapped tree will read (NEW_T); writes nothing shared
    emu_runs && die "an emulator runs"
    [ "$(m8 "$HERE/0004-bc5-bake0448.patch")" = $P4 ] || die "the kit's patch is not $P4"
    [ "$(tree_hash)" = $OLD_T ] || die "the tree is not $OLD_T"
    make_new
    g -C "$K" diff --no-color "$BASE" > "$T/old.diff" || die "git diff of the tree"
    local p f n=0
    for p in $TREE_PINS; do
        f=${p%%=*}; n=$((n + 1))
        g --git-dir="$K/.git" --work-tree="$T/tree" diff --no-color "$BASE" -- "$f" > "$T/sec.$n" || die "git diff of the new $f"
        [ -s "$T/sec.$n" ] || die "the new $f does not differ from the base"
        echo "$f" >> "$T/sec.list"
    done
    python3 -I - "$T" << 'PYEOF' || die "the splice of the new sections failed"
import hashlib, sys
t = sys.argv[1]
old = open(t + '/old.diff', 'rb').read()
names = [l.strip() for l in open(t + '/sec.list')]
secs = {n: open('%s/sec.%d' % (t, i + 1), 'rb').read() for i, n in enumerate(names)}
parts = old.split(b'diff --git ')
out, used = [parts[0]], set()
for p in parts[1:]:
    head = p.split(b'\\n', 1)[0].decode('utf-8', 'replace')
    hit = [n for n in names if head == 'a/%s b/%s' % (n, n)]
    if hit:
        used.add(hit[0])
        out.append(secs[hit[0]][len(b'diff --git '):])
    else:
        out.append(p)
assert used == set(names), 'a changed file has no section in the tree diff: %s' % sorted(set(names) - used)
print(hashlib.md5(b'diff --git '.join(out)).hexdigest()[:8])
PYEOF
}
'''
# An emulator runs: a process whose name starts with kyty_emulator (the runners start pinned copies named
# kyty_emulator.<md5>; the kernel's process name keeps the first 15 characters, so "pgrep -x kyty_emulator" misses
# them), or an active unit of a runner (bc5-za-*, bc5-zs-*), which may be between two starts of its emulator.
EMU_RUNS = ("emu_runs() { pgrep '^kyty_emulator' > /dev/null && return 0; "
            "systemctl --user list-units --no-legend --plain --state=active 'bc5-za-*' 'bc5-zs-*' 2> /dev/null | grep -q .; }")
derive('swap0448a.sh', 'swap0448c.sh', [
    ('emu_runs() { pgrep -x kyty_emulator > /dev/null; }', EMU_RUNS),
    ('for v in OLD_T NEW_T OLD_D NEW_D P4 PB TREE_PINS OLD_N OLD_L OLD_A NEW_N NEW_L NEW_A CAND_DIR; do',
     'NEED="OLD_T NEW_T OLD_D NEW_D P4 TREE_PINS OLD_N OLD_L OLD_A NEW_N NEW_L NEW_A CAND_DIR"; [ "${1:-}" = newt ] && NEED="OLD_T OLD_D P4 TREE_PINS"\nfor v in $NEED; do'),
    ('    cp "$E/src/direct.cpp" "$T/be/backend/src/direct.cpp" || die "copy direct.cpp"\n'
     '    (cd "$T/be" && g apply --whitespace=nowarn "$HERE/backend-direct.patch") || die "the backend patch does not apply to the export"\n'
     '    [ "$(m8 "$T/be/backend/src/direct.cpp")" = $NEW_D ] || die "direct.cpp after the backend patch is not $NEW_D"\n', ''),
    ('    [ "$(m8 "$HERE/0004-bc5-bake0448.patch")" = $P4 ] && [ "$(m8 "$HERE/backend-direct.patch")" = $PB ] || die "the kit\'s patches are not $P4 / $PB"\n',
     '    [ "$(m8 "$HERE/0004-bc5-bake0448.patch")" = $P4 ] || die "the kit\'s patch is not $P4"\n'),
    ('    cp "$T/be/backend/src/direct.cpp" "$E/src/direct.cpp" || back "copy direct.cpp"\n', ''),
    ('CA=\ncheck() {\n', NEWT + 'CA=\ncheck() {\n'),
    ('    swap) swap ;;\n    *) echo "usage: swap0448a.sh check|swap"; exit 2 ;;\n',
     '    swap) swap ;;\n    newt) newt ;;\n    *) echo "usage: swap0448a.sh newt|check|swap"; exit 2 ;;\n'),
    ('# The kit directory (this script\'s) holds: pins0448.inc, 0004-bc5-bake0448.patch, backend-direct.patch, undo0448a.sh and,\n',
     '# The kit directory (this script\'s) holds: pins0448.inc, 0004-bc5-bake0448.patch, undo0448a.sh and,\n'),
    ('#   the shared backend export   src/direct.cpp, made here from the live one by backend-direct.patch (OLD_D -> NEW_D), and\n'
     '#                               the bake\'s new export files, if any\n',
     '#   the shared backend export   NOT changed by this bake: its src/direct.cpp is checked (OLD_D = NEW_D) and kept\n'),
    ('#   swap0448a.sh check    every pin and every new file made in a temporary directory; writes nothing shared, no lock\n',
     '#   swap0448a.sh newt     prints NEW_T, the tree diff the swapped tree will read (for pins0448.inc); writes nothing shared\n'
     '#   swap0448a.sh check    every pin and every new file made in a temporary directory; writes nothing shared, no lock\n'),
])
derive('undo0448a.sh', 'undo0448c.sh', [
    ('pgrep -x kyty_emulator > /dev/null && die "an emulator runs"', EMU_RUNS + '\nemu_runs && die "an emulator or a runner\'s unit runs"'),
])
print('mkbake0448c: %s: patch %s, files %s' % (out, md5(pb), ' '.join(sorted(os.listdir(out)))))
