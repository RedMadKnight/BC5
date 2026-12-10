# BC5 experiment 0433 (exp 0429's build0429.py, generalised): the shared build's own compile commands for the private
# exp 0452 (tag wl452): build0438.py of exp 0438 with two additions, EXTRA_CFLAG=<flag> (each given one inserted into every
# unit's compile command) and EXTRA_LINK=<input> (each appended to the link command), for the presenter archive and
# libwayland-client. Otherwise unchanged. The original header follows.
# patched copies of the pack's units into private objects, then the shared link command with those objects swapped in.
# A unit is found in the compdb by its source path (not by a guessed object name). If its object is not on the link line
# itself but inside a static library that is, a private copy of that library gets the private member (`ar r`), and the
# link uses the copy. Used for the normal and the lean build (each with its own compdb and build directory), and for the
# backend archive (mode "archive"). Nothing shared is written.
#   emulator: build0433.py emu <compdb> <src_root> <out_dir> <build_dir> <out_bin> [ARCHIVE=<backend .a>] <unit> ...
#   backend:  build0433.py archive <compdb> <src_root> <out_dir> <build_dir> <shared .a> <out .a> <unit> ...
import json, os, shlex, shutil, subprocess, sys

mode = sys.argv[1]


def clean_compile(cmd):
    argv, clean, skip = shlex.split(cmd), [], 0
    for a in argv:
        if skip:
            skip -= 1
            continue
        if a in ("-MT", "-MF"):
            skip = 1
            continue
        if a == "-MD":
            continue
        clean.append(a)
    return clean


def run(argv, cwd):
    print("+", " ".join(argv)[:240], "...", flush=True)
    return subprocess.run(["nice", "-n", "19"] + argv, cwd=cwd).returncode


def entry_out(e):
    return e.get("output") or clean_compile(e["command"])[clean_compile(e["command"]).index("-o") + 1]


def entry_for(db, build, rel, wanted):
    # a unit can be compiled for several targets (the test programs compile eventQueue.cpp too): keep the entries whose
    # object goes into the product being built (`wanted`), and require exactly one
    hits = [e for e in db if os.path.normpath(os.path.join(e.get("directory", build), e["file"])).endswith(os.sep + rel)]
    hits = [e for e in hits if wanted(entry_out(e))]
    assert len(hits) == 1, f"{rel}: {len(hits)} compdb entries for this product"
    return hits[0]


def compile_units(db, build, src_root, out_dir, units, include_root, wanted):
    objs = {}  # shared object path as written in the compdb output -> private object
    for rel in units:
        e = entry_for(db, build, rel, wanted)
        comp = e.get("arguments") or clean_compile(e["command"])
        comp = list(comp)
        out = e.get("output") or comp[comp.index("-o") + 1]
        obj = os.path.join(out_dir, "obj", rel.replace("/", "__") + ".o")
        os.makedirs(os.path.dirname(obj), exist_ok=True)
        comp[comp.index("-o") + 1] = obj
        comp[comp.index("-c") + 1] = os.path.join(src_root, rel)
        comp.insert(1, "-I" + os.path.join(src_root, include_root))
        # quoted includes of headers beside the shared source (kernel/event_cap0412.hpp): its directory after the copy's own
        comp.insert(2, "-iquote" + os.path.dirname(os.path.join(e.get("directory", build), e["file"])))
        for k, f in enumerate(globals().get("EXTRA_CFLAGS", [])):
            comp.insert(3 + k, f)
        if run(comp, e.get("directory", build)) != 0:
            print("== COMPILE FAILED:", rel, flush=True)
            sys.exit(2)
        objs[out] = obj
    return objs


def replace_members(lib_in, lib_out, members):
    """members: {member name in the archive: private object}. Copies the library and replaces each member once."""
    shutil.copyfile(lib_in, lib_out)
    names = subprocess.run(["ar", "t", lib_out], capture_output=True, text=True, check=True).stdout.split()
    for name, obj in members.items():
        assert names.count(name) == 1, f"{name} appears {names.count(name)} times in {lib_in}"
        tmp = os.path.join(os.path.dirname(lib_out), "member", name)
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        shutil.copyfile(obj, tmp)
        assert subprocess.run(["ar", "r", lib_out, tmp]).returncode == 0, f"ar r {name}"


if mode == "archive":
    db_path, src_root, out_dir, build, shared_a, out_a = sys.argv[2:8]
    units = sys.argv[8:]
    db = json.load(open(db_path))
    members = set(subprocess.run(["ar", "t", shared_a], capture_output=True, text=True, check=True).stdout.split())
    objs = compile_units(db, build, src_root, out_dir, units, "include", lambda o: os.path.basename(o) in members)
    replace_members(shared_a, out_a, {os.path.basename(k): v for k, v in objs.items()})
    sys.exit(0)

assert mode == "emu"
db_path, src_root, out_dir, build, out_bin = sys.argv[2:7]
ARCHIVE = None
units = []
EXTRA_CFLAGS, EXTRA_LINK = [], []
for a in sys.argv[7:]:
    if a.startswith("EXTRA_CFLAG="):
        EXTRA_CFLAGS.append(a[len("EXTRA_CFLAG="):])
    elif a.startswith("EXTRA_LINK="):
        EXTRA_LINK.append(a[len("EXTRA_LINK="):])
        assert os.path.isfile(EXTRA_LINK[-1]), f"no link input {EXTRA_LINK[-1]}"
    elif a.startswith("ARCHIVE="):
        ARCHIVE = a[len("ARCHIVE="):]
        assert os.path.isfile(ARCHIVE), f"no archive {ARCHIVE}"
    else:
        units.append(a)
db = json.load(open(db_path))
link = next(e["command"] for e in db if e.get("output") == "src/kyty_emulator")
argv = [a for a in shlex.split(link) if a not in (":", "&&")]
lib_members = {}  # static library on the link line (not the backend's) -> its member names
for a in argv:
    if a.endswith(".a") and os.path.isfile(os.path.join(build, a)) and os.path.basename(a) != "libbc5_backend.a":
        lib_members[a] = set(subprocess.run(["ar", "t", os.path.join(build, a)], capture_output=True, text=True).stdout.split())
on_line = set(argv)
objs = compile_units(db, build, src_root, out_dir, units, "src",
                     lambda o: o in on_line or any(os.path.basename(o) in m for m in lib_members.values()))
left = dict(objs)
for k, a in enumerate(argv):
    if a in left:
        argv[k] = left.pop(a)
# objects not on the link line: find the static library on the line that holds each of them
libs = {}
for out, obj in left.items():
    member = os.path.basename(out)
    owner = None
    for a, names in lib_members.items():
        if member in names:
            assert owner is None, f"{member} is in two libraries"
            owner = a
    assert owner is not None, f"{out} is neither on the link line nor in one of its libraries"
    libs.setdefault(owner, {})[member] = obj
for lib, members in libs.items():
    priv = os.path.join(out_dir, "lib", os.path.basename(lib))
    os.makedirs(os.path.dirname(priv), exist_ok=True)
    replace_members(os.path.join(build, lib), priv, members)
    argv = [priv if a == lib else a for a in argv]
    print(f"library {lib}: {len(members)} member(s) replaced in a private copy", flush=True)
for k, a in enumerate(argv):
    if a.startswith("-Wl,-Map="):
        argv[k] = "-Wl,-Map=" + out_bin + ".map"
    elif a.startswith("--dependency-file="):
        argv[k] = "--dependency-file=" + out_bin + ".d"
if ARCHIVE is not None:
    n = 0
    for k, a in enumerate(argv):
        if os.path.basename(a) == "libbc5_backend.a":
            argv[k] = ARCHIVE
            n += 1
    assert n >= 1, "no libbc5_backend.a in the link command"
argv[argv.index("-o") + 1] = out_bin
argv += EXTRA_LINK


def mem_available_kib():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])
    return 0


# exp 0438 (2026-11-21, the top session's condition beside exp 0439): wait before the link while MemAvailable is under
# BC5_LINK_MIN_KIB (default 4 GiB), checked every 30 s, for up to 2 h; units compile one at a time (one job)
import time
need = int(os.environ.get("BC5_LINK_MIN_KIB", "4194304"))
for i in range(241):
    have = mem_available_kib()
    if have >= need:
        break
    if i == 240:
        print(f"== LINK NOT STARTED: MemAvailable {have // 1024} MiB under {need // 1024} MiB for 2 h", flush=True)
        sys.exit(3)
    print(f"link waits: MemAvailable {have // 1024} MiB under {need // 1024} MiB", flush=True)
    time.sleep(30)
print(f"link: MemAvailable {mem_available_kib() // 1024} MiB", flush=True)
sys.exit(run(argv, build))
