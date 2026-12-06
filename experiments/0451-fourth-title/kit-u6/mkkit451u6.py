# BC5 exp 0451, kit u6: makes the bake kit ~/bc5-work/exp0451/bake0451u6-kit on the box, from kit u1's own kit.
# usage: python3 -I mkkit451u6.py <kit u1 dir (bake0451u1-kit)> <u6 src/kyty (d/priv451u6/src/kyty)> <this dir> <out>
# Kit u6 swaps the shared builds from kit u1 (swapped by the top, 2026-12-05) to build u6's sources: el451, ea451,
# fr451 v2 (no fs451) and fg451 with its catcher nm451 (normal only, off unless =1), ow451 with its catcher ar451 (the same), four tree files. Every script is kit u1's with its header replaced and only names
# changed in the body (0451u1 -> 0451u6, kitS9 -> kit u1, the base priv448frs9 -> priv451u1, t4t -> the tested u6).
# Each body must hold none of the old names after. new/ holds the four files, checked against pins0451u6.inc.
import hashlib
import os
import re
import shutil
import sys

k1, u6, here, out = sys.argv[1:5]


def m8(b):
    return hashlib.md5(b).hexdigest()[:8]


pins = open(os.path.join(here, "pins0451u6.inc"), "rb").read().decode()
tp = re.search(r'^TREE_PINS="([^"]*)"', pins, re.M).group(1).split()
os.makedirs(os.path.join(out, "new"), exist_ok=False)
for p in tp:
    f, old, new = p.split("=")
    b = open(os.path.join(u6, f), "rb").read()
    assert m8(b) == new, (f, m8(b), new)
    open(os.path.join(out, "new", os.path.basename(f)), "wb").write(b)
    print("new/%s %s" % (os.path.basename(f), new))

CHAIN_HEAD = """# BC5 exp 0451, kit u6 (tags el451, ea451, fr451 v2, fg451, nm451, ow451, ar451): B1 of the shared swap from kit u1 to build u6's sources.
# Kit u1's chain (u451chain.sh) with names changed: build only. The fourth title ran on u6 itself (exp 0451's RUNS.md,
# runs from u6a); the other three titles are the top's acceptance after the swap. Four tree files from the kit's
# new/, each checked old=new against TREE_PINS; no backend file (BE_CHANGED empty), the archive the shared one. The
# base is d/priv451u1 (kit u1's B1 build, whose binaries are the shared ones), compiled with the shared build
# directories' compile commands (exp 0448's build0438.py emu) into d/priv451u6k. Then the switch words against the
# shared binaries (nothing lost, gained exactly EXTRA_GAINED), the tree diff the swap will leave (NEW_T), the pins.
# Run: systemd-run --user --unit=x451u6 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0451 \\
#        --setenv=U451_BUILD_ONLY=1 bash $HOME/bc5-work/exp0451/bake0451u6-kit/u451u6chain.sh
# Nothing shared is written; no emulator is started.
"""
SWAP_HEAD = """# BC5 exp 0451, bake 0451u6: the swap of the shared builds from kit u1 to kit u6 (build u6's sources: el451, ea451,
# fr451 v2 without fs451, fg451, nm451, ow451, ar451). Only on the top session's word. Made by mkkit451u6.py from kit u1's swap0451u1.sh;
# only names changed in the body. Puts in the shared places: the four tree files of TREE_PINS from new/ (by their
# base name, the old ones kept), no backend file, and normal, lean and the archive COPIED from u451u6chain.sh's B1
# build d/priv451u6k (OLD_* -> NEW_*, pins0451u6.inc), not rebuilt. Its own keep directory ~/bc5-work/bake0451u6 and
# *.before-0451u6 copies, so kit u1's keep directory and undo0451u1.sh stay intact. undo0451u6.sh puts kit u1 back.
#   swap0451u6.sh check    every pin; writes nothing shared, no lock
#   swap0451u6.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh, one per line.
# No emulator is started by this script. The shared build directories are not rebuilt.
"""
UNDO_HEAD = """# BC5 exp 0451, bake 0451u6: undo, back to the kit u1 swap. Puts back what swap0451u6.sh kept in ~/bc5-work/bake0451u6:
# the tree's TREE_PINS files from orig/ (checked against orig.md5) and normal, lean and the archive from their
# *.before-0451u6 copies (checked against before-0451u6.md5). Then reads every kit u1 pin back. With DRY_PATHS (one
# path per line) it runs the shortcut check. Refuses while an emulator runs or BOX-LOCK holds a foreign line. Kit u1's
# keep directory and undo0451u1.sh are not touched: to go back past kit u1, run this first, then undo0451u1.sh.
# Made by mkkit451u6.py from kit u1's undo0451u1.sh.
#   undo0451u6.sh [--dry]      --dry: every check, and what would be copied; writes nothing
"""

COMMON = (("0451u1", "0451u6"), ("b451u1", "b451u6"), ("kitS9", "kit u1"))
CHAIN = (("F9=$W/exp0448/d/priv448frs9", "F9=$X/d/priv451u1"), ("u451u1", "u451u6"),
         ("$X/d/t4t/", "$X/d/priv451u6/"), ("T4T_", "U6T_"), ("the accepted t4t", "the tested u6"), ("t4t's", "u6's"),
         ("swap0451u1", "swap0451u6"),
         # the normal build also gains the catcher's word (EXTRA_NORMAL); lean gains exactly EXTRA_GAINED
         ('for w in $GA; do case " $EXTRA_GAINED " in', 'EG=$EXTRA_GAINED; [ $v = normal ] && EG="$EG $EXTRA_NORMAL"; for w in $GA; do case " $EG " in'),
         ('for w in $EXTRA_GAINED; do case " $GA "', 'for w in $EG; do case " $GA "'))


def convert(path, head, reps, bad):
    t = open(path, "rb").read().decode()
    lines = t.split("\n")
    assert lines[0] == "#!/usr/bin/env bash"
    i = next(k for k, s in enumerate(lines) if s.startswith("set -u"))
    body = "\n".join(lines[i:])
    for old, new in reps:
        body = body.replace(old, new)
    for b in bad:
        assert b not in body, (path, b)
    return "#!/usr/bin/env bash\n" + head + body


jobs = (("u451chain.sh", "u451u6chain.sh", CHAIN_HEAD, CHAIN + COMMON),
        ("swap0451u1.sh", "swap0451u6.sh", SWAP_HEAD, COMMON),
        ("undo0451u1.sh", "undo0451u6.sh", UNDO_HEAD, COMMON))
for src, dst, head, reps in jobs:
    b = convert(os.path.join(k1, src), head, reps, ("0451u1", "kitS9", "t4t", "priv448frs9", "u451u1", "T4T_")).encode()
    open(os.path.join(out, dst), "wb").write(b)
    os.chmod(os.path.join(out, dst), 0o755)
    print("%s %s (from %s)" % (dst, m8(b), src))
for f in ("pins0451u6.inc", "README.md"):
    shutil.copyfile(os.path.join(here, f), os.path.join(out, f))
    print("%s %s" % (f, m8(open(os.path.join(out, f), "rb").read())))
