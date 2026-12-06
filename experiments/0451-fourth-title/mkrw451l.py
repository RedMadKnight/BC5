# BC5 exp 0451 (tag rw451): the crash hook in the access-violation handler (normal only). See mkrw451.py.
# usage: python3 -I mkrw451l.py <src/loader/runtimeLinker.cpp> <out>
# Needs libAmpr.cpp after mkrw451.py (bc5_rw451_crash) in the same build. The call does nothing unless
# BC5_0451_READ_WATCH=1; it runs on the faulting thread, before the EXIT, with the crash's r8 and fault address.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR
""", """#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR
#ifndef BC5_LEAN
extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault); // libAmpr.cpp, exp 0451 (tag rw451)
#endif
""")
sub("""		if (info->exception_address == 0x000000090064364e &&""", """#ifndef BC5_LEAN
		bc5_rw451_crash(static_cast<unsigned long>(info->r8), static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag rw451)
#endif
		if (info->exception_address == 0x000000090064364e &&""")
open(out, "wb").write(t.encode("utf-8"))
print("rw451l: the access-violation handler calls bc5_rw451_crash")
