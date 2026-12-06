# BC5 exp 0451, kit u3: makes the bake kit ~/bc5-work/exp0451/bake0451u3-kit on the box, from kit u1's own kit.
# usage: python3 -I mkkit451u3.py <kit u1 dir (bake0451u1-kit)> <u3 src/kyty (d/priv451u3/src/kyty)> <this dir> <out>
# Kit u3 swaps the shared builds from kit u1 (swapped by the top, 2026-12-05) to build u3's sources: el451, ea451,
# fr451 v2 (no fs451) and fl451, three tree files. Every script is kit u1's with its header replaced and only names
# changed in the body (0451u1 -> 0451u3, kitS9 -> kit u1, the base priv448frs9 -> priv451u1, t4t -> the tested u3).
# Each body must hold none of the old names after. new/ holds the three files, checked against pins0451u3.inc.
import hashlib
import os
import re
import shutil
import sys

k1, u3, here, out = sys.argv[1:5]


def m8(b):
    return hashlib.md5(b).hexdigest()[:8]


pins = open(os.path.join(here, "pins0451u3.inc"), "rb").read().decode()
tp = re.search(r'^TREE_PINS="([^"]*)"', pins, re.M).group(1).split()
os.makedirs(os.path.join(out, "new"), exist_ok=False)
for p in tp:
    f, old, new = p.split("=")
    b = open(os.path.join(u3, f), "rb").read()
    assert m8(b) == new, (f, m8(b), new)
    open(os.path.join(out, "new", os.path.basename(f)), "wb").write(b)
    print("new/%s %s" % (os.path.basename(f), new))

CHAIN_HEAD = """# BC5 exp 0451, kit u3 (tags el451, ea451, fr451 v2, fl451): B1 of the shared swap from kit u1 to build u3's sources.
# Kit u1's chain (u451chain.sh) with names changed: build only. The fourth title ran on u3 itself (exp 0451's RUNS.md,
# runs s4 and t4); the other three titles are the top's acceptance after the swap. Three tree files from the kit's
# new/, each checked old=new against TREE_PINS; no backend file (BE_CHANGED empty), the archive the shared one. The
# base is d/priv451u1 (kit u1's B1 build, whose binaries are the shared ones), compiled with the shared build
# directories' compile commands (exp 0448's build0438.py emu) into d/priv451u3k. Then the switch words against the
# shared binaries (nothing lost, gained exactly EXTRA_GAINED), the tree diff the swap will leave (NEW_T), the pins.
# Run: systemd-run --user --unit=x451u3 --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0451 \\
#        --setenv=U451_BUILD_ONLY=1 bash $HOME/bc5-work/exp0451/bake0451u3-kit/u451u3chain.sh
# Nothing shared is written; no emulator is started.
"""
SWAP_HEAD = """# BC5 exp 0451, bake 0451u3: the swap of the shared builds from kit u1 to kit u3 (build u3's sources: el451, ea451,
# fr451 v2 without fs451, fl451). Only on the top session's word. Made by mkkit451u3.py from kit u1's swap0451u1.sh;
# only names changed in the body. Puts in the shared places: the three tree files of TREE_PINS from new/ (by their
# base name, the old ones kept), no backend file, and normal, lean and the archive COPIED from u451u3chain.sh's B1
# build d/priv451u3k (OLD_* -> NEW_*, pins0451u3.inc), not rebuilt. Its own keep directory ~/bc5-work/bake0451u3 and
# *.before-0451u3 copies, so kit u1's keep directory and undo0451u1.sh stay intact. undo0451u3.sh puts kit u1 back.
#   swap0451u3.sh check    every pin; writes nothing shared, no lock
#   swap0451u3.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh, one per line.
# No emulator is started by this script. The shared build directories are not rebuilt.
"""
UNDO_HEAD = """# BC5 exp 0451, bake 0451u3: undo, back to the kit u1 swap. Puts back what swap0451u3.sh kept in ~/bc5-work/bake0451u3:
# the tree's TREE_PINS files from orig/ (checked against orig.md5) and normal, lean and the archive from their
# *.before-0451u3 copies (checked against before-0451u3.md5). Then reads every kit u1 pin back. With DRY_PATHS (one
# path per line) it runs the shortcut check. Refuses while an emulator runs or BOX-LOCK holds a foreign line. Kit u1's
# keep directory and undo0451u1.sh are not touched: to go back past kit u1, run this first, then undo0451u1.sh.
# Made by mkkit451u3.py from kit u1's undo0451u1.sh.
#   undo0451u3.sh [--dry]      --dry: every check, and what would be copied; writes nothing
"""

COMMON = (("0451u1", "0451u3"), ("b451u1", "b451u3"), ("kitS9", "kit u1"))
CHAIN = (("F9=$W/exp0448/d/priv448frs9", "F9=$X/d/priv451u1"), ("u451u1", "u451u3"),
         ("$X/d/t4t/", "$X/d/priv451u3/"), ("T4T_", "U3T_"), ("the accepted t4t", "the tested u3"), ("t4t's", "u3's"),
         ("swap0451u1", "swap0451u3"))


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


jobs = (("u451chain.sh", "u451u3chain.sh", CHAIN_HEAD, CHAIN + COMMON),
        ("swap0451u1.sh", "swap0451u3.sh", SWAP_HEAD, COMMON),
        ("undo0451u1.sh", "undo0451u3.sh", UNDO_HEAD, COMMON))
for src, dst, head, reps in jobs:
    b = convert(os.path.join(k1, src), head, reps, ("0451u1", "kitS9", "t4t", "priv448frs9", "u451u1", "T4T_")).encode()
    open(os.path.join(out, dst), "wb").write(b)
    os.chmod(os.path.join(out, dst), 0o755)
    print("%s %s (from %s)" % (dst, m8(b), src))
for f in ("pins0451u3.inc", "README.md"):
    shutil.copyfile(os.path.join(here, f), os.path.join(out, f))
    print("%s %s" % (f, m8(open(os.path.join(out, f), "rb").read())))
