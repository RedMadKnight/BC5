# BC5 exp 0451 (tag cp451): the packets of a devcoredump's IB #0. usage: python -I ib0.py <devcd.txt> 0
# Offline only; reads files on the laptop. Inputs are private (devcoredumps, the timeout probe's piece dumps): never commit them.
# Packet layouts: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7). TODO(verify): opcode names
# marked with "?" and the meaning of CP_IB1_BUFSZ (left to fetch) and CP_IB1_CMD_BUFSZ (IB size), read from these dumps only.
# list the packets of the devcoredump's IB #0 (opcode names: Mesa src/amd/common/sid.h, TODO(verify) commit)
import sys

NAMES = {0x10: "NOP", 0x12: "CLEAR_STATE", 0x15: "DISPATCH_DIRECT", 0x16: "DISPATCH_INDIRECT", 0x22: "COND_EXEC",
         0x28: "CONTEXT_CONTROL", 0x2d: "DRAW_INDEX_AUTO", 0x33: "IB_CONST", 0x37: "WRITE_DATA", 0x3c: "WAIT_REG_MEM",
         0x3f: "INDIRECT_BUFFER", 0x40: "COPY_DATA", 0x46: "EVENT_WRITE", 0x49: "RELEASE_MEM", 0x4a: "PREAMBLE_CNTL",
         0x58: "ACQUIRE_MEM", 0x59: "REWIND", 0x68: "SET_CONFIG_REG", 0x69: "SET_CONTEXT_REG", 0x76: "SET_SH_REG",
         0x79: "SET_UCONFIG_REG", 0x7a: "SET_UCONFIG_REG_INDEX", 0x90: "FRAME_CONTROL", 0x8b: "SWITCH_BUFFER", 0x80: "LOAD_CONST_RAM",
         0x81: "WRITE_CONST_RAM", 0x83: "DUMP_CONST_RAM", 0x84: "INCREMENT_CE_COUNTER", 0x86: "WAIT_ON_CE_COUNTER",
         0x2a: "DRAW_INDEX_2", 0x27: "DRAW_INDEX_OFFSET_2", 0x35: "DRAW_INDIRECT_MULTI?", 0x42: "0x42", 0x0e: "0x0e"}
f, start = sys.argv[1], sys.argv[2]
L = open(f, encoding="utf-8", errors="replace").read().split("\n")
k = next(i for i, l in enumerate(L) if l.startswith("IB #0"))
n = int(L[k].split()[3])
w = [int(L[k + 1 + i], 16) for i in range(n)]
base = int(L[k].split()[2], 16)
i = 0
while i < n:
    h = w[i]
    if h >> 30 != 3:
        print("  [%3d] raw 0x%08x" % (i, h)); i += 1; continue
    op, cnt = (h >> 8) & 0xff, ((h >> 16) & 0x3fff) + 1
    body = w[i + 1:i + 1 + cnt]
    s = " ".join("%08x" % x for x in body[:8])
    extra = ""
    if op == 0x3f and len(body) >= 3:
        va = body[0] | (body[1] & 0xffff) << 32
        extra = " -> 0x%x (slot off 0x%x) size %d chain %d valid %d" % (va, va - base, body[2] & 0xfffff, body[2] >> 20 & 1, body[2] >> 23 & 1)
    if op == 0x10 and cnt > 8:
        s = "(%d dw)" % cnt
    print("  [%3d] %-18s n%-3d %s%s" % (i, NAMES.get(op, "0x%02x" % op), cnt, s, extra))
    i += 1 + cnt
