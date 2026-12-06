# BC5 exp 0451 (tag ex451): the hook at the AMM early-access exit (normal only). See mkex451.py.
# usage: python3 -I mkex451m.py <src/kernel/memory.cpp> <out>
# Needs libAmpr.cpp after mkex451.py (bc5_amm_exit0451) in the same build. The call does nothing unless
# BC5_0451_EXIT_CATCH=1; it runs on the faulting thread, before ff412's record and the EXIT.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""bool KernelHandleReservedRangeAccessViolation(uint64_t vaddr) {""", """#ifndef BC5_LEAN
extern "C" void bc5_amm_exit0451(uint64_t vaddr); // libAmpr.cpp, exp 0451 (tag ex451)
#endif
bool KernelHandleReservedRangeAccessViolation(uint64_t vaddr) {""")
sub("""	ff412_death(vaddr); // exp 0412 (tag ff412)
	EXIT("AMM virtual-memory unmap is unsupported""", """#ifndef BC5_LEAN
	bc5_amm_exit0451(vaddr); // exp 0451 (tag ex451): off unless BC5_0451_EXIT_CATCH=1
#endif
	ff412_death(vaddr); // exp 0412 (tag ff412)
	EXIT("AMM virtual-memory unmap is unsupported""")
open(out, "wb").write(t.encode("utf-8"))
print("ex451m: the AMM early-access exit calls bc5_amm_exit0451")
