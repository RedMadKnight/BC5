# BC5 exp 0451, kit u1: makes the bake kit ~/bc5-work/exp0451/bake0451u1-kit on the box.
# usage: python3 -I mkkit451.py <kitS9 dir> <t4t src/kyty> <this dir (kit-u1)> <out kit dir>
# new/: t4t's twelve changed tree files by base name (checked against pins0451u1.inc's TREE_PINS new md5s).
# swap0451u1.sh / undo0451u1.sh: kitS9's swap0448frs9.sh / undo0448frs9.sh with their headers replaced and only names
# changed in the body (0448frs9 -> 0451u1, the candidate under exp0451/d, the lock's tag, kitRy -> kitS9); the body
# must hold none of the old names after. u451chain.sh, pins0451u1.inc and README.md are copied from this directory.
import hashlib
import os
import re
import shutil
import sys

k9, t4t, here, out = sys.argv[1:5]


def m8(b):
    return hashlib.md5(b).hexdigest()[:8]


pins = open(os.path.join(here, "pins0451u1.inc"), "rb").read().decode()
tp = re.search(r'^TREE_PINS="([^"]*)"', pins, re.M).group(1).split()
os.makedirs(os.path.join(out, "new"), exist_ok=False)
for p in tp:
    f, old, new = p.split("=")
    b = open(os.path.join(t4t, f), "rb").read()
    assert m8(b) == new, (f, m8(b), new)
    open(os.path.join(out, "new", os.path.basename(f)), "wb").write(b)
    print("new/%s %s" % (os.path.basename(f), new))

SWAP_HEAD = """# BC5 exp 0451, bake 0451u1: the swap of the shared builds from kitS9 to kit u1 (t4t's sources: ai451, tr451, ap451,
# ec451, ce451, mkr451p.py's seven ports, mkr451s.py's six). Only on the top session's word. Made by mkkit451.py from
# kitS9's swap0448frs9.sh; only names changed in the body (0448frs9 -> 0451u1, the candidate under exp0451/d, kitRy ->
# kitS9). Puts in the shared places: the twelve tree files of TREE_PINS from new/ (by their base name, the old ones
# kept), no backend file (BE_CHANGED is empty; the export's direct.cpp is checked, never written), and normal, lean and
# the archive COPIED from u451chain.sh's B1 build d/priv451u1 (OLD_* -> NEW_*, pins0451u1.inc), not rebuilt. Its own
# keep directory ~/bc5-work/bake0451u1 and *.before-0451u1 copies, so kitS9's keep directory and undo0448frs9.sh stay
# intact. undo0451u1.sh puts kitS9 back.
#   swap0451u1.sh check    every pin; writes nothing shared, no lock
#   swap0451u1.sh swap     check, lock, keep, copy in, read every pin back, the shortcut check; undoes itself on a failure
# DRY_PATHS (needed for swap): the paths the shortcut check passes to play-any.sh, one per line.
# No emulator is started by this script. The shared build directories are not rebuilt.
"""
UNDO_HEAD = """# BC5 exp 0451, bake 0451u1: undo, back to the kitS9 swap. Puts back what swap0451u1.sh kept in ~/bc5-work/bake0451u1:
# the tree's TREE_PINS files from orig/ (checked against orig.md5) and normal, lean and the archive from their
# *.before-0451u1 copies (checked against before-0451u1.md5). Then reads every kitS9 pin back (the tree diff,
# direct.cpp, the three binaries). With DRY_PATHS (one path per line) it runs the shortcut check. Refuses while an
# emulator runs or BOX-LOCK holds a foreign line. kitS9's keep directory and undo0448frs9.sh are not touched: to go
# back past kitS9, run this first, then kitS9's undo0448frs9.sh. Made by mkkit451.py from kitS9's undo0448frs9.sh.
#   undo0451u1.sh [--dry]      --dry: every check, and what would be copied; writes nothing
"""


def convert(name, head):
    t = open(os.path.join(k9, name), "rb").read().decode()
    lines = t.split("\n")
    i = lines.index("set -uo pipefail")
    assert lines[0] == "#!/usr/bin/env bash"
    body = "\n".join(lines[i:])
    for old, new, need in (("$W/exp0448/d/$CAND_DIR", "$W/exp0451/d/$CAND_DIR", name.startswith("swap")),
                           ("exp 0448 | bake", "exp 0451 | bake", name.startswith("swap")),
                           ("b448s3", "b451u1", name.startswith("swap")),
                           ("0448frs9", "0451u1", True), ("kitRy", "kitS9", True)):
        n = body.count(old)
        assert n > 0 or not need, (name, old)
        body = body.replace(old, new)
    for bad in ("0448frs9", "kitRy", "exp0448/d", "b448s3", "exp 0448"):
        assert bad not in body, (name, bad)
    return "#!/usr/bin/env bash\n" + head + body


for src, dst, head in (("swap0448frs9.sh", "swap0451u1.sh", SWAP_HEAD), ("undo0448frs9.sh", "undo0451u1.sh", UNDO_HEAD)):
    b = convert(src, head).encode()
    open(os.path.join(out, dst), "wb").write(b)
    os.chmod(os.path.join(out, dst), 0o755)
    print("%s %s (from %s)" % (dst, m8(b), src))
for f in ("u451chain.sh", "pins0451u1.inc", "README.md"):
    shutil.copyfile(os.path.join(here, f), os.path.join(out, f))
    print("%s %s" % (f, m8(open(os.path.join(out, f), "rb").read())))
os.chmod(os.path.join(out, "u451chain.sh"), 0o755)
