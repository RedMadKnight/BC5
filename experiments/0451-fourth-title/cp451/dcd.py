# BC5 exp 0451 (tag cp451): CP registers, compute HQDs and ring heads from an amdgpu devcoredump (gfx_v10 text). usage: python -I dcd.py <devcd.txt>
# Offline only; reads files on the laptop. Inputs are private (devcoredumps, the timeout probe's piece dumps): never commit them.
# Packet layouts: Mesa src/amd/common/sid.h (the box's sparse checkout ~/src/mesa at 0866ae7). TODO(verify): opcode names
# marked with "?" and the meaning of CP_IB1_BUFSZ (left to fetch) and CP_IB1_CMD_BUFSZ (IB size), read from these dumps only.
# decode an amdgpu devcoredump (gfx_v10 text format): CP registers, rings around rptr, the IB dump
import sys, re

f = sys.argv[1]
L = open(f, encoding="utf-8", errors="replace").read().split("\n")
out = []
P = lambda *a: out.append(" ".join(str(x) for x in a))

i = next(k for k, l in enumerate(L) if l.startswith("Ring timed out details"))
P("timed out:", L[i + 1].strip())
# first instance of global regs
want = ["mmGRBM_STATUS", "mmGRBM_STATUS2", "mmCP_STALLED_STAT1", "mmCP_STALLED_STAT2", "mmCP_CPC_STALLED_STAT1",
        "mmCP_CPF_STALLED_STAT1", "mmCP_BUSY_STAT", "mmCP_CPC_BUSY_STAT", "mmCP_CPF_BUSY_STAT", "mmCP_CPC_BUSY_STAT2",
        "mmCP_CPF_BUSY_STAT2", "mmCP_CPF_STATUS", "mmCP_CPC_STATUS", "mmCP_GFX_HPD_STATUS0", "mmCP_RB0_RPTR", "mmCP_RB0_WPTR",
        "mmCP_IB1_BASE_HI", "mmCP_IB1_BASE_LO", "mmCP_IB1_BUFSZ", "mmCP_IB1_CMD_BUFSZ", "mmCP_IB2_BASE_HI", "mmCP_IB2_BASE_LO",
        "mmCP_IB2_BUFSZ", "mmCP_IB2_CMD_BUFSZ", "mmCP_ME_INSTR_PNTR", "mmCP_PFP_INSTR_PNTR", "mmCP_CE_INSTR_PNTR",
        "mmCP_MEC1_INSTR_PNTR", "mmCP_MEC2_INSTR_PNTR", "mmGCVM_L2_PROTECTION_FAULT_STATUS"]
reg = {}
lists = {}
j = i
while not L[j].startswith("IP: sdma"):
    m = re.match(r"(mm\w+)\s+(0x[0-9a-f]+)", L[j])
    if m:
        reg.setdefault(m.group(1), int(m.group(2), 16))
    j += 1
for w in want:
    if w in reg:
        P("  %-34s 0x%08x" % (w, reg[w]))
P("  IB1 = 0x%04x%08x  IB2 = 0x%04x%08x" % (reg["mmCP_IB1_BASE_HI"], reg["mmCP_IB1_BASE_LO"], reg["mmCP_IB2_BASE_HI"], reg["mmCP_IB2_BASE_LO"]))
# header dumps: first block of each kind
for kind in ["mmCP_CE_HEADER_DUMP", "mmCP_PFP_HEADER_DUMP", "mmCP_ME_HEADER_DUMP", "mmCP_MEC_ME1_HEADER_DUMP", "mmCP_MEC_ME2_HEADER_DUMP"]:
    v = []
    for k in range(i, j):
        if L[k].startswith(kind):
            v.append(L[k].split()[-1])
            if len(v) == 8:
                break
    P("  %-26s %s" % (kind, " ".join(v)))
# compute queues: mec/pipe/queue blocks with work
k = i
while k < j:
    m = re.match(r"mec (\d+), pipe (\d+), queue (\d+)", L[k])
    if m:
        blk = {}
        k2 = k + 1
        while k2 < j and not L[k2].startswith("mec ") and not L[k2].startswith("num_me"):
            mm = re.match(r"(mm\w+)\s+(0x[0-9a-f]+)", L[k2])
            if mm and mm.group(1) not in blk:
                blk[mm.group(1)] = int(mm.group(2), 16)
            k2 += 1
        g = lambda n: blk.get("mmCP_HQD_" + n, 0)
        if g("PQ_BASE") and (g("PQ_RPTR") != g("PQ_WPTR_LO") or g("IB_BASE_ADDR") or g("IB_BASE_ADDR_HI")):
            P("  mec %s pipe %s q %s: vmid %d pq_base 0x%x rptr 0x%x wptr 0x%x  IB 0x%04x%08x ib_rptr 0x%x ib_ctl 0x%08x err 0x%x dq 0x%x" % (
                m.group(1), m.group(2), m.group(3), g("VMID"), g("PQ_BASE"), g("PQ_RPTR"), g("PQ_WPTR_LO"), g("IB_BASE_ADDR_HI"),
                g("IB_BASE_ADDR"), g("IB_RPTR"), g("IB_CONTROL"), g("ERROR"), g("DEQUEUE_STATUS")))
        k = k2
        continue
    k += 1
# rings
for k in range(j, len(L)):
    if L[k].startswith("ring name:"):
        name = L[k].split(":", 1)[1].strip()
        m = re.match(r"Rptr: (0x[0-9a-f]+) Wptr: (0x[0-9a-f]+) RB mask: ([0-9a-f]+)", L[k + 1])
        rp, wp, mask = int(m.group(1), 16), int(m.group(2), 16), int(m.group(3), 16)
        words = {}
        q = k + 5
        while q < len(L) and re.match(r"0x[0-9a-f]+ \t", L[q]):
            a, v = L[q].split()
            words[int(a, 16) // 4] = int(v, 16)
            q += 1
        r, w = rp & mask, wp & mask
        P("ring %s: rptr 0x%x (dw 0x%x) wptr 0x%x (dw 0x%x) pending %d dw" % (name, rp, r, wp, w, (w - r) & mask))
        # the last INDIRECT_BUFFER before rptr, and packets from rptr-24 to rptr+40
        for d in range(r - 40, r + 48):
            dd = d & mask
            v = words.get(dd)
            if v is None:
                continue
            mark = "<rptr" if dd == r else ("<wptr" if dd == w else "")
            if (v >> 30) == 3 and ((v >> 8) & 0xff) in (0x3f, 0x33):
                lo, hi, sz = words.get((dd + 1) & mask, 0), words.get((dd + 2) & mask, 0), words.get((dd + 3) & mask, 0)
                P("   dw 0x%03x IB  va 0x%04x%08x size %d dw vmid %d %s" % (dd, hi & 0xffff, lo, sz & 0xfffff, (sz >> 24) & 0xf, mark))
            elif mark:
                P("   dw 0x%03x 0x%08x %s" % (dd, v, mark))
    if L[k].startswith("IB #"):
        P(L[k])
print("\n".join(out))
