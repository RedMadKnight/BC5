# BC5 exp 0451 (tag dcp451, u67): the CP's current packet from an amdgpu devcoredump (gfx_v10 text), and its page fault.
# usage: python -I dcp451.py <devcd.txt> [window]
# Offline only; reads files on the laptop or the box. Inputs are private (devcoredumps hold the title's command buffers):
# never commit them or this script's output of them; cite them by path.
#
# u66a left `TODO(verify)`: which packet the CP ran when the vmid-0 CPG fault at 0xfe0011000 came. This prints, from one
# dump:
#   1. the timed-out ring and the page fault block, the status register split into its fields;
#   2. CP_IB1/IB2 base, BUFSZ, CMD_BUFSZ (and CP_IB1/IB2_OFFSET when the dump has them), the fetch position in each IB;
#   3. for an IB the dump holds ("IB #k <va> <n> dw"): the packets around the fetch position, the one holding the last
#      fetched dword marked FETCH, and the packets whose header equals the ME's and the PFP's newest header dump entry
#      marked ME / PFP (the ME runs behind the PFP's prefetch);
#   4. an IB the dump does not hold (an IB2, i.e. a piece BC5 chained to): its address and size, to look up in BC5's
#      own record (wg451 / lp451 list pieces by guest address).
# Sources and what is not verified:
#   - packet opcodes: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7), as cp451/pk.py;
#     0x93 WAIT_REG_MEM64 as BC5's direct.cpp names it (TODO(verify) there too);
#   - CP_IBn_BUFSZ = dwords left to fetch, CP_IBn_CMD_BUFSZ = the IB's size: read from these dumps only (cp451/dcd.py),
#     TODO(verify) against AMD documentation;
#   - the header dumps' newest entry is the first one printed: TODO(verify) (the order is not documented; both ends are
#     printed);
#   - GCVM_L2_PROTECTION_FAULT_STATUS fields (MORE_FAULTS 0, WALKER_ERROR 3:1, PERMISSION_FAULTS 7:4, MAPPING_ERROR 8,
#     CID 17:9, RW 18, ATOMIC 19, VMID 23:20, VF 24, VFID 28:25): Linux drivers/gpu/drm/amd/include/asic_reg/gc/
#     gc_10_1_0_sh_mask.h, TODO(verify) against the box's kernel tree (v7.3.5-ogc3).
import re
import sys

f = sys.argv[1]
WIN = int(sys.argv[2]) if len(sys.argv) > 2 else 8
L = open(f, encoding="utf-8", errors="replace").read().split("\n")

N = {0x10: "NOP", 0x11: "0x11", 0x12: "CLEAR_STATE", 0x15: "DISPATCH_DIRECT", 0x16: "DISPATCH_INDIRECT", 0x22: "COND_EXEC",
     0x27: "DRAW_INDEX_OFFSET_2", 0x28: "CONTEXT_CONTROL", 0x2a: "DRAW_INDEX_2", 0x2d: "DRAW_INDEX_AUTO", 0x2f: "NUM_INSTANCES",
     0x33: "INDIRECT_BUFFER_CNST", 0x37: "WRITE_DATA", 0x3c: "WAIT_REG_MEM", 0x3f: "INDIRECT_BUFFER", 0x40: "COPY_DATA",
     0x46: "EVENT_WRITE", 0x49: "RELEASE_MEM", 0x50: "DMA_DATA", 0x58: "ACQUIRE_MEM", 0x59: "REWIND",
     0x68: "SET_CONFIG_REG", 0x69: "SET_CONTEXT_REG", 0x76: "SET_SH_REG", 0x79: "SET_UCONFIG_REG", 0x93: "WAIT_REG_MEM64",
     0x1e: "ATOMIC_MEM?"}


def name(h):
    if h >> 30 != 3:
        return "type %d" % (h >> 30)
    op = (h >> 8) & 0xff
    return N.get(op, "op 0x%02x" % op)


def plen(h):
    t = h >> 30
    if t in (0, 3):
        c = (h >> 16) & 0x3fff
        return 1 if c == 0x3fff else c + 2
    return 1


def detail(w, i):
    h = w[i]
    if h >> 30 != 3:
        return ""
    op, b = (h >> 8) & 0xff, w[i + 1:i + plen(h)]
    try:
        if op in (0x3c, 0x93) and len(b) >= 5:
            a = (b[1] & ~3) | (b[2] & 0xffff) << 32
            return "  [fn %d %s 0x%x ref 0x%x mask 0x%x]" % (b[0] & 7, "mem" if b[0] >> 4 & 1 else "reg", a, b[3], b[4] if op == 0x3c else b[5])
        if op == 0x49 and len(b) >= 5:
            return "  [event 0x%x data_sel %d addr 0x%x data 0x%x]" % (b[0] & 0x3f, b[1] >> 29, (b[2] & ~3) | (b[3] & 0xffff) << 32, b[4])
        if op == 0x37 and len(b) >= 3:
            return "  [dst_sel %d addr 0x%x]" % ((b[0] >> 8) & 0xf, (b[1] & ~3) | (b[2] & 0xffff) << 32)
        if op == 0x3f and len(b) >= 3:
            return "  [-> 0x%x size %d dw chain %d]" % ((b[0] & ~3) | (b[1] & 0xffff) << 32, b[2] & 0xfffff, b[2] >> 20 & 1)
    except IndexError:
        pass
    return ""


# 1. ring and fault
for k, l in enumerate(L[:600]):
    if l.startswith(("kernel:", "process_name:", "pasid:", "vmid:", "time:")):
        print(l.strip())
    if l.startswith("Ring timed out details"):
        print("timed out:", L[k + 1].strip())
    if "Page fault observed" in l:
        print(l.strip())
        for q in L[k + 1:k + 4]:
            print("  " + q.strip())
            m = re.search(r"Protection fault status register: (0x[0-9a-fA-F]+)", q)
            if m:
                s = int(m.group(1), 16)
                print("  fields: MORE_FAULTS %d WALKER_ERROR %d PERMISSION_FAULTS 0x%x MAPPING_ERROR %d CID 0x%x RW %d ATOMIC %d VMID %d VF %d VFID %d" % (
                    s & 1, (s >> 1) & 7, (s >> 4) & 0xf, (s >> 8) & 1, (s >> 9) & 0x1ff, (s >> 18) & 1, (s >> 19) & 1, (s >> 20) & 0xf, (s >> 24) & 1, (s >> 25) & 0xf))

# 2. registers (first instance of each) and the header dumps (first 8 of each)
reg, hd = {}, {}
for l in L:
    m = re.match(r"(mm\w+)\s+(0x[0-9a-fA-F]+)", l)
    if not m:
        continue
    n, v = m.group(1), int(m.group(2), 16)
    if n.endswith("HEADER_DUMP"):
        if len(hd.setdefault(n, [])) < 8:
            hd[n].append(v)
    else:
        reg.setdefault(n, v)
ibs = []
for x in (1, 2):
    g = lambda s: reg.get("mmCP_IB%d_%s" % (x, s))
    lo, hi, left, size, off = g("BASE_LO"), g("BASE_HI"), g("BUFSZ"), g("CMD_BUFSZ"), g("OFFSET")
    if lo is None or hi is None:
        print("IB%d: not in the dump" % x)
        continue
    va = (hi & 0xffff) << 32 | (lo & ~3)
    fetched = None if left is None or size is None else size - left
    print("IB%d: va 0x%x, CMD_BUFSZ %s, BUFSZ %s -> fetched %s dw%s" % (x, va, size, left, fetched, "" if off is None else ", CP_IB%d_OFFSET 0x%x" % (x, off)))
    ibs.append((x, va, fetched, size))
for n in ("mmCP_ME_HEADER_DUMP", "mmCP_PFP_HEADER_DUMP", "mmCP_CE_HEADER_DUMP"):
    if n in hd:
        print("%-22s %s" % (n, " ".join("%08x(%s)" % (v, name(v)) for v in hd[n])))

# 3. the dumped IBs
dumped = {}
k = 0
while k < len(L):
    m = re.match(r"IB #(\d+) (0x[0-9a-fA-F]+) (\d+) dw", L[k])
    if m:
        va, n = int(m.group(2), 16), int(m.group(3))
        w = []
        for q in L[k + 1:k + 1 + n]:
            try:
                w.append(int(q.strip(), 16))
            except ValueError:
                break
        dumped[va] = w
        k += 1 + len(w)
        continue
    k += 1
print("dumped IBs: %s" % (", ".join("0x%x (%d dw)" % (a, len(w)) for a, w in dumped.items()) or "none"))
me = hd.get("mmCP_ME_HEADER_DUMP", [])
pfp = hd.get("mmCP_PFP_HEADER_DUMP", [])
for x, va, fetched, size in ibs:
    w = dumped.get(va)
    if w is None:
        if size:
            print("IB%d 0x%x (%s dw, fetched %s): not in the dump; look it up by address in BC5's record (wg451, lp451)" % (x, va, size, fetched))
        continue
    if fetched is None:
        continue
    pk, i = [], 0
    while i < len(w):
        pk.append(i)
        i += plen(w[i])
    at = max([p for p in pk if p <= max(fetched - 1, 0)] or [0])
    j = pk.index(at)
    print("IB%d 0x%x: the packet with the last fetched dword (%d) starts at +%d; packets %d before to %d after:" % (x, va, fetched - 1, at, WIN, 2))
    for p in pk[max(0, j - WIN):j + 3]:
        h = w[p]
        marks = []
        if p == at:
            marks.append("FETCH")
        if me and h == me[0]:
            marks.append("ME[first]")
        if me and h == me[-1]:
            marks.append("ME[last]")
        if pfp and h == pfp[0]:
            marks.append("PFP[first]")
        if pfp and h == pfp[-1]:
            marks.append("PFP[last]")
        body = " ".join("%08x" % v for v in w[p:p + min(plen(h), 10)])
        print("  +%-6d %-20s n%-4d %s%s %s" % (p, name(h), plen(h), body, detail(w, p), " <" + ",".join(marks) if marks else ""))
