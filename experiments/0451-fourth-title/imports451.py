# BC5 exp 0451: the import and export tables of PS5 modules (decrypted SELF or plain ELF), as text.
# usage: python3 -I imports451.py <module> ...
# Output, one line per symbol: "<module file> <I|E> <library> <module> <NID> <Func|Object|...>" where I = imported
# (undefined in the module's SCE symbol table), E = exported (defined, global or weak). Library and module names come
# from DT_SCE_IMPORT_LIB/EXPORT_LIB and DT_SCE_NEEDED_MODULE/MODULE_INFO; the NID's "#lib#mod" suffix is decoded
# with the 64-character id alphabet. Nothing is executed or decrypted; a module that is still encrypted is reported
# and skipped.
import os
import struct
import sys

ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+-"
TYPES = {0: "NoType", 1: "Object", 2: "Func", 3: "Section", 6: "TLS"}


def decode_id(s):
    v = 0
    for c in s:
        v = v * 64 + ALPHA.index(c)
    return v


def elf_view(d):
    """(elf bytes base offset, function file_off(phdr index) -> offset of its data) for a SELF or an ELF."""
    if d[:4] == b"\x7fELF":
        return 0, None
    if d[:4] != bytes.fromhex("5414f5ee") and d[:4] != bytes.fromhex("4f153d1d"):
        raise ValueError("not a SELF or ELF")
    nseg = struct.unpack_from("<H", d, 0x18)[0]
    segs = [struct.unpack_from("<QQQQ", d, 0x20 + i * 32) for i in range(nseg)]
    e = 0x20 + nseg * 32
    if d[e:e + 4] != b"\x7fELF":
        raise ValueError("no ELF header after the SELF segments")
    by_idx = {}
    for fl, off, cs, us in segs:
        if fl & 0x800:
            by_idx[(fl >> 20) & 0xFFF] = (off, cs, us, fl)
    return e, by_idx


def parse(path):
    d = open(path, "rb").read()
    e, by_idx = elf_view(d)
    phoff = struct.unpack_from("<Q", d, e + 0x20)[0]
    phnum = struct.unpack_from("<H", d, e + 0x38)[0]
    phs = [struct.unpack_from("<IIQQQQQQ", d, e + phoff + i * 56) for i in range(phnum)]

    def elf_off_to_file(off):
        if by_idx is None:
            return off
        for i, (soff, cs, us, fl) in by_idx.items():
            p = phs[i]
            if p[2] <= off < p[2] + p[5]:
                if fl & 0x2:
                    raise ValueError("segment %d is encrypted" % i)
                return soff + off - p[2]
        raise ValueError("ELF offset 0x%x is in no SELF segment" % off)

    def va(v):  # a vaddr of a loaded segment -> file offset
        for p in phs:
            if p[0] == 1 and p[3] <= v < p[3] + p[5]:
                return elf_off_to_file(p[2] + v - p[3])
        raise ValueError("vaddr 0x%x is in no PT_LOAD" % v)

    dyn = [p for p in phs if p[0] == 2]
    if not dyn:
        raise ValueError("no PT_DYNAMIC")
    do = elf_off_to_file(dyn[0][2])
    tags = []
    for k in range(0, dyn[0][5], 16):
        t, v = struct.unpack_from("<qQ", d, do + k)
        if t == 0:
            break
        tags.append((t, v))
    one = {}
    mods, libs = {}, {}
    for t, v in tags:
        one.setdefault(t, v)
        if t in (0x61000045, 0x61000043):  # needed module / own module info (PS5)
            mods[(v >> 48) & 0xFFFF] = v & 0xFFFFFFFF
        elif t in (0x61000049, 0x61000047):  # import lib / export lib (PS5)
            libs[(v >> 48) & 0xFFFF] = v & 0xFFFFFFFF
    st, symo, syment = va(one[5]), va(one[6]), one.get(0xB, 24)

    def s(o):
        return d[st + o:d.index(b"\0", st + o)].decode("ascii", "replace")

    modn = {k: s(v) for k, v in mods.items()}
    libn = {k: s(v) for k, v in libs.items()}
    nsym = struct.unpack_from("<I", d, va(one[4]) + 4)[0] if 4 in one else (st - symo) // syment
    out = []
    for k in range(nsym):
        name, info, other, shndx, val, size = struct.unpack_from("<IBBHQQ", d, symo + k * syment)
        if name == 0:
            continue
        parts = s(name).split("#")
        if len(parts) != 3:
            continue
        nid, li, mi = parts
        bind, typ = info >> 4, info & 15
        lib = libn.get(decode_id(li), "lib?" + li)
        mod = modn.get(decode_id(mi), "mod?" + mi)
        if shndx == 0:
            out.append(("I", lib, mod, nid, TYPES.get(typ, str(typ))))
        elif bind in (1, 2):
            out.append(("E", lib, mod, nid, TYPES.get(typ, str(typ))))
    return out


for p in sys.argv[1:]:
    try:
        for r in parse(p):
            print(os.path.basename(p), *r)
    except Exception as ex:  # noqa: BLE001 - a report line, the next module goes on
        print(os.path.basename(p), "ERROR", ex, file=sys.stderr)
