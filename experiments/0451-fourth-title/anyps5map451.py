# BC5 exp 0451: for each NID BC5 leaves missing or as a placeholder, AnyPS5's function of that NID and its state.
# usage: python3 -I anyps5map451.py <classify451.py output> <AnyPS5 core/libs/prx dir> > map
# The NID of a name is AnyPS5's own Nid::ComputeNid (core/libs/nid/src/NidCompute.cpp): SHA-1 of the name and a fixed
# 16-byte suffix, the first 8 digest bytes reversed, written in the 64-character id alphabet. An AnyPS5 function is
# "stub" when its body calls NotImplemented* or only returns a constant, else "real". Output per gap:
#   <module> <library> <NID> <BC5 class> <AnyPS5 name|-> <AnyPS5 file|-> <real|stub|absent> <body lines>
import hashlib
import os
import re
import sys

SUFFIX = bytes([0x51, 0x8D, 0x64, 0xA6, 0x35, 0xDE, 0xD8, 0xC1, 0xE6, 0xB0, 0x39, 0xB1, 0xC3, 0xE5, 0x52, 0x30])
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-"


def nid(name):
    d = hashlib.sha1(name.encode() + SUFFIX).digest()[:8][::-1]
    v = int.from_bytes(d, "big")  # 64 bits -> 11 characters of 6 bits, the last one padded with 2 zero bits
    v <<= 2
    return "".join(ALPHA[(v >> (6 * (10 - i))) & 63] for i in range(11))


cls_file, prx = sys.argv[1], sys.argv[2]
defs = {}  # nid -> (name, file, body)
fn_re = re.compile(r"\bAPS5_VABI\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*\{")
for root, _, files in os.walk(prx):
    for f in files:
        if not f.endswith(".cpp"):
            continue
        p = os.path.join(root, f)
        t = open(p, errors="replace").read()
        for m in fn_re.finditer(t):
            i, depth = m.end(), 1
            while i < len(t) and depth:
                depth += {"{": 1, "}": -1}.get(t[i], 0)
                i += 1
            name = re.sub(r"_nid_postfix$", "", m.group(1))  # AnyPS5 suffix for names that clash with the host C library
            defs.setdefault(nid(name), (name, os.path.relpath(p, prx), t[m.end():i - 1]))


def state(body):
    if "NotImplemented" in body:
        return "stub"
    b = re.sub(r"//[^\n]*|/\*.*?\*/", "", body, flags=re.S)
    stmts = [s.strip() for s in b.split(";") if s.strip()]
    if all(re.fullmatch(r"return\s*[-A-Za-z0-9_x]*|\(void\)\s*\w+|LOG\w*\(.*", s, flags=re.S) for s in stmts):
        return "stub"
    return "real"


for l in open(cls_file):
    r = l.split()
    if len(r) < 6 or r[4] not in ("missing", "bc5-stub"):
        continue
    d = defs.get(r[2])
    if d is None:
        print(r[0], r[1], r[2], r[4], "-", "-", "absent", 0)
    else:
        print(r[0], r[1], r[2], r[4], d[0], d[1], state(d[2]), d[2].count("\n"))
