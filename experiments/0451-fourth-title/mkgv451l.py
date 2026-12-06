# BC5 exp 0451 (tag gv451): the crash hook's pointer chain (normal only). See mkgv451.py.
# usage: python3 -I mkgv451l.py <src/loader/runtimeLinker.cpp after mkrw451l.py> <out>
# Needs libAmpr.cpp after mkgv451.py (bc5_gv451_crash). Does nothing unless BC5_0451_GV=1; runs on the faulting
# thread after rw451's report, with the crash's rdx, rsi, r8 and fault address.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault); // libAmpr.cpp, exp 0451 (tag rw451)
""", """extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault); // libAmpr.cpp, exp 0451 (tag rw451)
extern "C" void bc5_gv451_crash(unsigned long rdx, unsigned long rsi, unsigned long r8, unsigned long fault); // exp 0451 (tag gv451)
""")
sub("""		bc5_rw451_crash(static_cast<unsigned long>(info->r8), static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag rw451)
""", """		bc5_rw451_crash(static_cast<unsigned long>(info->r8), static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag rw451)
		bc5_gv451_crash(static_cast<unsigned long>(info->rdx), static_cast<unsigned long>(info->rsi), static_cast<unsigned long>(info->r8),
		                static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag gv451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("gv451l: the access-violation handler calls bc5_gv451_crash")
