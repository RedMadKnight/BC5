# BC5 exp 0451: every import of a title's modules, marked by what serves it in BC5.
# usage: python3 -I classify451.py <imports451.py output> <KytyPlus src dir> <run log> > table
# Order (the loader's, runtimeLinker.cpp Resolve, with the title's fakelib winning, exp 0418 / F-row on fakelib):
#   fakelib  - exported by one of the title's fakelib/ modules (the title's own system library);
#   bc5      - registered in BC5 (LIB_FUNC/LIB_OBJECT) and its body does work;
#   bc5-stub - registered in BC5, but its body only logs and returns a constant (PRINT_NAME, LOG*, (void) casts,
#              return <literal or OK>);
#   title    - exported by another of the title's own modules (sce_module/);
#   missing  - the loader patched it to its stub at relocation ("stubbed import" in the run log).
# A NID that none of these covers is "unknown" (it would be resolved some other way, or the log missed it).
import collections
import os
import re
import sys

imp_file, src_dir, log_file = sys.argv[1], sys.argv[2], sys.argv[3]

rows = [l.split() for l in open(imp_file)]
exports = collections.defaultdict(set)  # nid -> modules exporting it
for r in rows:
    if r[1] == "E":
        exports[r[4]].add(r[0])

stubbed = set()
for l in open(log_file, errors="replace"):
    m = re.search(r"stubbed import #0x[0-9a-f]+: ([A-Za-z0-9+-]{11})\[.*\(program .*/([^/]+)\)", l)
    if m:
        stubbed.add((m.group(2), m.group(1)))

reg = {}  # nid -> (lib, func, file)
bodies = {}  # (file, func) -> body text
lib_re = re.compile(r'LIB_(?:VERSION|NAME)\(\s*"([^"]+)"')
fn_re = re.compile(r'LIB_(?:FUNC|OBJECT)\(\s*"([A-Za-z0-9+-]{11})"\s*,\s*&?\s*([A-Za-z0-9_:]+)')
for root, _, files in os.walk(src_dir):
    for f in files:
        if not f.endswith((".cpp", ".inc", ".h")):
            continue
        p = os.path.join(root, f)
        t = open(p, errors="replace").read()
        marks = sorted([(m.start(), "L", m.group(1), "") for m in lib_re.finditer(t)] +
                       [(m.start(), "F", m.group(1), m.group(2)) for m in fn_re.finditer(t)])
        lib = "?"
        for _, k, a, b in marks:
            if k == "L":
                lib = a
            else:
                reg.setdefault(a, (lib, b, os.path.relpath(p, src_dir)))
        bodies[p] = t


def body_of(path, func):
    t = bodies.get(os.path.join(src_dir, path), "")
    name = func.split("::")[-1]
    m = re.search(r"\b" + re.escape(name) + r"\s*\([^;{]*\)\s*(?:->[^{]*)?\{", t)
    if not m:
        return None
    i, depth = m.end(), 1
    while i < len(t) and depth:
        depth += {"{": 1, "}": -1}.get(t[i], 0)
        i += 1
    return t[m.end():i - 1]


def is_stub(body):
    if body is None:
        return False
    b = re.sub(r"//[^\n]*|/\*.*?\*/", "", body, flags=re.S)
    b = re.sub(r"#\s*(?:if|ifdef|ifndef|else|endif)[^\n]*", "", b)
    stmts = [s.strip() for s in b.split(";") if s.strip()]
    for s in stmts:
        if re.fullmatch(r"PRINT_NAME\(\)|PRINT_NAME_ENABLED.*", s):
            continue
        if re.match(r"(LOG[A-Z_]*|printf|std::printf|EXIT_NOT_IMPLEMENTED\(false\))\s*\(", s):
            continue
        if re.fullmatch(r"\(void\)\s*[A-Za-z_][A-Za-z0-9_]*", s):
            continue
        if re.fullmatch(r"return\s*(?:-?(?:0x)?[0-9A-Fa-f]+[uUlL]*|OK|true|false|nullptr|[A-Z0-9_]+_OK|static_cast<[^>]+>\(-?[0-9x]+\))?", s):
            continue
        return False
    return True


counts = collections.Counter()
for r in rows:
    if r[1] != "I":
        continue
    mod, lib, needed, nid, typ = r[0], r[2], r[3], r[4], r[5]
    fake = sorted(m for m in exports.get(nid, ()) if m in ("libSceAgc.sprx", "libSceAgcDriver.sprx", "libScePsml.sprx"))
    own = sorted(m for m in exports.get(nid, ()) if m not in fake)
    if fake:
        kind, where = "fakelib", ",".join(fake)
    elif (mod, nid) in stubbed:
        kind, where = "missing", "-"
    elif nid in reg:
        rl, fn, fp = reg[nid]
        kind = "bc5-stub" if is_stub(body_of(fp, fn)) else "bc5"
        where = "%s:%s" % (fp, fn)
    elif own:
        kind, where = "title", ",".join(own)
    else:
        kind, where = "unknown", "-"
    counts[kind] += 1
    print(mod, lib, nid, typ, kind, where)
print("#", " ".join("%s=%d" % kv for kv in sorted(counts.items())), "total=%d" % sum(counts.values()), file=sys.stderr)
