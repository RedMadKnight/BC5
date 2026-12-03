#!/usr/bin/env python3
"""BC5 exp 0442 bake 2 kit: which units of a ninja build depend on given headers.
    units2.py <build dir> <compdb.json> <deps.txt> <source root> <header path> ...
<deps.txt> is `ninja -t deps` of the build dir. A header is matched by its absolute path (realpath). Prints the
units (source paths relative to <source root>), one per line, sorted; a unit outside <source root> is printed with
its absolute path, so the caller sees it and stops."""
import json, os, sys

build, db_path, deps_path, root = sys.argv[1:5]
headers = {os.path.realpath(h) for h in sys.argv[5:]}
db = json.load(open(db_path))
by_obj = {}
for e in db:
    d = e.get("directory", build)
    out = e.get("output")
    if out is None:
        a = e.get("arguments") or e["command"].split()
        out = a[a.index("-o") + 1]
    by_obj[os.path.realpath(os.path.join(d, out))] = os.path.realpath(os.path.join(d, e["file"]))
hits, target = set(), None
for line in open(deps_path, errors="replace"):
    if not line.strip():
        continue
    if not line[0].isspace():
        target = line.split(":", 1)[0]
        continue
    if target is not None and os.path.realpath(os.path.join(build, line.strip())) in headers:
        hits.add(os.path.realpath(os.path.join(build, target)))
root = os.path.realpath(root)
out = set()
for obj in hits:
    src = by_obj.get(obj)
    if src is None:
        continue  # not a compiled unit of the compdb (a test program's object, a PCH)
    out.add(os.path.relpath(src, root) if src.startswith(root + os.sep) else src)
for u in sorted(out):
    print(u)
