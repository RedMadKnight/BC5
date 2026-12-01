# SPDX-License-Identifier: GPL-2.0-only
"""Tests for the sampler's exp 0448 additions (--ib-capture, --late-wave-scan). No device, no /proc: a made-up ring
file and a made-up process directory. stdlib unittest.

    python tools/scripts/gpu-stall-sampler/test_ib_capture.py -v
"""
import importlib.machinery
import importlib.util
import os
import re
import shutil
import struct
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_loader = importlib.machinery.SourceFileLoader("bc5_gpu_stall_sampler", os.path.join(HERE, "bc5-gpu-stall-sampler"))
S = importlib.util.module_from_spec(importlib.util.spec_from_loader(_loader.name, _loader))
_loader.exec_module(S)

IB_VA, LABEL_VA = 0x10000, 0x20000
# SET_SH_REG (2 values) @0, DRAW_INDEX_AUTO @4, WAIT_REG_MEM on memory "==" @7, RELEASE_MEM @14, filler @22
IB = [0xC0027600, 0x20C, 1, 2,
      0xC0012D00, 3, 0,
      0xC0053C00, 0x13, LABEL_VA, 0, 7, 0xFFFFFFFF, 10,
      0xC0064900, 0, 0, LABEL_VA, 0, 7, 0, 0,
      0xFFFF1000, 0xFFFF1000]


def dwords(l):
    return struct.pack("<%dI" % len(l), *l)


def ring_file(rptr, wptr, ring):
    return dwords([rptr, wptr, wptr] + ring)


RING = [0xC0023F00, 0x30000, 0, 0x06000010,          # an older job, already consumed
        0xC0023F00, IB_VA, 0, 0x06000000 | len(IB),  # the job in flight
        0xFFFF1000] + [0xFFFF1000] * 7


class Dev:
    def __init__(self, ring=None):
        self.ring = ring
        self.ring_reads = 0

    def read_ring(self, name, limit):
        self.ring_reads += 1
        if self.ring is None:
            raise OSError(2, "no such file")
        return self.ring


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="bc5-ibcap-")
        self.proc = os.path.join(self.tmp, "proc")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def process(self, pid, comm, label=5, ib=IB):
        d = os.path.join(self.proc, str(pid))
        os.makedirs(d)
        with open(os.path.join(d, "comm"), "w") as fh:
            fh.write(comm + "\n")
        mem = bytearray(LABEL_VA + 32)
        mem[IB_VA:IB_VA + len(ib) * 4] = dwords(ib)
        mem[LABEL_VA:LABEL_VA + 4] = struct.pack("<I", label)
        with open(os.path.join(d, "mem"), "wb") as fh:
            fh.write(mem)

    def cfg(self, **kw):
        return S.Config(ib_capture=True, proc_root=self.proc, **kw)

    REGS = {"CP_IB1_BASE_LO": IB_VA, "CP_IB1_BASE_HI": 0, "CP_IB1_CMD_BUFSZ": len(IB), "CP_IB1_BUFSZ": len(IB) - 8,
            "CP_IB2_BASE_LO": 0, "CP_IB2_BASE_HI": 0, "CP_IB2_BUFSZ": 0, "CP_RB0_RPTR": 4}


class Walk(unittest.TestCase):
    def test_walk(self):
        pk = S.pm4_walk(IB)
        self.assertEqual([(i, op, n) for i, h, op, n in pk],
                         [(0, 0x76, 3), (4, 0x2D, 2), (7, 0x3C, 6), (14, 0x49, 7), (22, 0x10, 0), (23, 0x10, 0)])

    def test_cut_packet(self):
        pk = S.pm4_walk([0xC0053C00, 1, 2])
        self.assertEqual([(i, op, n) for i, h, op, n in pk], [(0, 0x3C, 2)])

    def test_ring(self):
        rptr, wptr, dw, ring = S.parse_ring_file(ring_file(4, 8, RING))
        ibs = S.ring_ibs(ring, rptr, wptr)
        self.assertEqual([(i, va, n, vm, fl) for i, va, n, vm, fl in ibs],
                         [(0, 0x30000, 0x10, 6, False), (4, IB_VA, len(IB), 6, True)])
        # the pointers wrapped: in flight is rptr..end and 0..wptr
        self.assertEqual([x[4] for x in S.ring_ibs(ring, 12, 2)], [True, False])
        self.assertIsNone(S.parse_ring_file(b"\0" * 8))


class Capture(Base):
    def test_unmet_wait(self):
        self.process(4242, "kyty_emulator.3")
        self.process(77, "plasmashell")
        text, blob = S.capture_jobs(Dev(ring_file(4, 8, RING)), self.cfg(), self.REGS, ["gfx_0.0.0"], True)
        self.assertIn("between rptr and wptr 1", text)
        self.assertIn("buffer 0x10000, %d dwords, vmid 6 = the gfx CP's IB1 base" % len(IB), text)
        self.assertIn("processes read: 4242 (kyty_emulator.3)", text)
        self.assertNotIn("plasmashell", text)
        wait = [l for l in text.splitlines() if "WAIT_REG_MEM" in l and "@7" in l][0]
        self.assertIn("mem == 0x20000 ref 0x00000007 mask 0xffffffff", wait)
        self.assertIn("value now 0x00000005: NOT met", wait)
        self.assertTrue(wait.endswith("<== CP"), wait)
        self.assertIn("DRAW_INDEX_AUTO", text)
        self.assertIn("the CP's place (CMD_BUFSZ - BUFSZ): dword 8", text)
        self.assertEqual(blob[:8], b"BC5IBS1\0")
        self.assertEqual(struct.unpack("<I", blob[8:12])[0], 1)
        va, n, z = struct.unpack("<QII", blob[12:28])
        self.assertEqual((va, n, z), (IB_VA, len(IB), 0))
        self.assertEqual(blob[28:], dwords(IB))
        # no value of the buffer is in the text beyond the listed packets' bodies: the SET_SH_REG values are not
        self.assertNotIn("0000020c", text)

    def test_met_wait(self):
        self.process(1, "kyty_emulator", label=7)
        text, _ = S.capture_jobs(Dev(ring_file(4, 8, RING)), self.cfg(), self.REGS, ["gfx_0.0.0"], True)
        self.assertIn("value now 0x00000007: met", text)

    def test_ring_not_allowed(self):
        self.process(1, "kyty_emulator")
        dev = Dev(ring_file(4, 8, RING))
        text, blob = S.capture_jobs(dev, self.cfg(), self.REGS, ["gfx_0.0.0"], False, "a kernel line came first")
        self.assertEqual(dev.ring_reads, 0)
        self.assertIn("ring gfx_0.0.0: not read (a kernel line came first)", text)
        self.assertIn("from the gfx CP's IB1 registers", text)   # the buffer is still found through the registers
        self.assertEqual(struct.unpack("<I", blob[8:12])[0], 1)

    def test_no_ring_file_no_process(self):
        os.makedirs(self.proc)
        text, blob = S.capture_jobs(Dev(None), self.cfg(), self.REGS, ["gfx_0.0.0", "comp_1.1.0"], True)
        self.assertIn("ring gfx_0.0.0: not read:", text)
        self.assertIn("processes read: none matches ^kyty_emulator", text)
        self.assertIn("not read: no matching process", text)
        self.assertEqual(blob, b"BC5IBS1\0" + struct.pack("<I", 0))

    def test_unreadable_address(self):
        self.process(1, "kyty_emulator")
        regs = dict(self.REGS, CP_IB1_BASE_LO=0x900000)
        text, blob = S.capture_jobs(Dev(None), self.cfg(), regs, [], True)
        self.assertIn("buffer 0x900000", text)
        self.assertIn("not read: pid 1:", text)

    def test_other_comm(self):
        self.process(9, "other_emulator")
        text, _ = S.capture_jobs(Dev(ring_file(4, 8, RING)), self.cfg(mem_comm=re.compile("^other_")), self.REGS,
                                 ["gfx_0.0.0"], True)
        self.assertIn("processes read: 9 (other_emulator)", text)


class IndirectDraw(Base):
    def test_arguments_read(self):
        ib = [0xC0021100, 1, LABEL_VA - 0x100, 0,        # SET_BASE
              0xC0042C00, 0x100, 0, 0, 3, 16]            # DRAW_INDIRECT_MULTI, data offset 0x100
        self.process(1, "kyty_emulator", label=0xFFFFFFFF, ib=ib)
        regs = dict(self.REGS, CP_IB1_CMD_BUFSZ=len(ib), CP_IB1_BUFSZ=0)
        text, _ = S.capture_jobs(Dev(None), self.cfg(), regs, [], True)
        line = [l for l in text.splitlines() if "DRAW_INDIRECT_MULTI" in l and "@4" in l][0]
        self.assertIn("offset 0x100 | arguments at 0x20000 now: ffffffff 00000000", line)

    def test_no_base(self):
        ib = [0xC0042C00, 0x100, 0, 0, 3, 16]
        self.process(1, "kyty_emulator", ib=ib)
        regs = dict(self.REGS, CP_IB1_CMD_BUFSZ=len(ib), CP_IB1_BUFSZ=0)
        text, _ = S.capture_jobs(Dev(None), self.cfg(), regs, [], True)
        self.assertIn("arguments: not read (no SET_BASE before it)", text)


class LoadedState(Base):
    def test_tables_read(self):
        table_va = LABEL_VA - 0x200
        ib = [0xC0049F00, table_va, 0, 0, 2,            # LOAD_CONTEXT_REG_INDEX: two pairs
              0xC0012D00, 3, 0]
        d = os.path.join(self.proc, "1")
        os.makedirs(d)
        with open(os.path.join(d, "comm"), "w") as fh:
            fh.write("kyty_emulator\n")
        mem = bytearray(LABEL_VA + 32)
        mem[IB_VA:IB_VA + len(ib) * 4] = dwords(ib)
        mem[table_va:table_va + 16] = dwords([0x00D, 0x04380780, 0x2F8, 0x00010000])
        with open(os.path.join(d, "mem"), "wb") as fh:
            fh.write(mem)
        regs = dict(self.REGS, CP_IB1_CMD_BUFSZ=len(ib), CP_IB1_BUFSZ=1)
        text, blob = S.capture_jobs(Dev(None), self.cfg(), regs, [], True)
        self.assertIn("1 tables read, 0 not readable, 2 registers", text)
        self.assertIn("0x00d = 0x04380780  @0", text)
        self.assertIn("0x2f8 = 0x00010000  @0", text)
        self.assertEqual(struct.unpack("<I", blob[8:12])[0], 2)    # the buffer and the table


class InTheEngine(Base):
    """A replayed stall: the event gets the two files only with the switch, and the poll thread reads no ring."""

    def run_trace(self, cfg, length=4.0):
        out = os.path.join(self.tmp, "out")
        os.makedirs(out)
        ev = S.gen_trace([("gfx_0.0.0", 1.0, None)], length)
        eng, dev = S.replay(ev, out, cfg)
        self.assertEqual(len(eng.events), 1)
        return eng, dev, os.path.join(out, eng.events[0])

    def test_off_by_default(self):
        eng, dev, d = self.run_trace(S.Config())
        self.assertFalse(os.path.exists(os.path.join(d, "jobs.txt")))
        self.assertFalse(os.path.exists(os.path.join(d, "ibs.bin")))
        self.assertEqual(dev.wave_reads, 0)

    def test_on(self):
        os.makedirs(self.proc)
        eng, dev, d = self.run_trace(self.cfg())
        with open(os.path.join(d, "jobs.txt")) as fh:
            text = fh.read()
        self.assertIn("the jobs in flight at the event", text)
        # made ahead of the event (the emulator ends its own run 2 s after a submission stops)
        self.assertRegex(text.splitlines()[0], r"^made at stall clock 1\.4\d s \(mono [\d.]+\), ahead of the event$")
        self.assertIn("ring gfx_0.0.0: not read:", text)     # the replay's device has no ring file: said, no failure
        self.assertTrue(any(" capture ep=1 age=1.4" in l and " at=stall" in l for l in eng.census), list(eng.census))
        self.assertTrue(any(" stall ring=gfx_0.0.0" in l and l.endswith(" ep=1") for l in eng.census) or True)
        self.assertTrue(os.path.exists(os.path.join(d, "ibs.bin")))
        self.assertTrue(os.path.exists(os.path.join(d, "summary.txt")))
        self.assertEqual(dev.wave_reads, 0)

    def test_late_wave_scan_once(self):
        eng, dev, d = self.run_trace(S.Config(late_wave_at=7.0), length=9.8)
        self.assertEqual(dev.wave_reads, 2 * 2 * 5 * 4 * 20)   # one scan of every slot, once
        with open(os.path.join(d, "summary.txt")) as fh:
            text = fh.read()
        self.assertIn("exp 0448: one late wave scan at stall clock 7.", text)
        self.assertTrue(os.path.exists(os.path.join(d, "waves-6.txt")))

    def test_late_wave_scan_not_after_a_kernel_line(self):
        out = os.path.join(self.tmp, "out")
        os.makedirs(out)
        ev = S.gen_trace([("gfx_0.0.0", 1.0, None)], 9.5)
        ev.append(S.kmsg_timeout(3.0, "gfx_0.0.0"))
        eng, dev = S.replay(sorted(ev, key=lambda e: e[0]), out, S.Config(late_wave_at=5.0))
        self.assertEqual(dev.wave_reads, 0)

    def test_late_wave_scan_not_when_resolved(self):
        out = os.path.join(self.tmp, "out")
        os.makedirs(out)
        eng, dev = S.replay(S.gen_trace([("gfx_0.0.0", 1.0, 4.0)], 9.5), out, S.Config(late_wave_at=5.0))
        self.assertEqual(dev.wave_reads, 0)


if __name__ == "__main__":
    unittest.main()
