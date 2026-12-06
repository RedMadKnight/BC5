# BC5 exp 0451 (tag sy451): the crash hook dumps the sync-call rings (normal only). See mksy451.py.
# usage: python3 -I mksy451l.py <src/loader/runtimeLinker.cpp after mkgv451l.py> <out>
# Needs pthread.cpp after mksy451.py (bc5_sy451_crash). Does nothing unless BC5_0451_SYNC_WATCH=1.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""extern "C" void bc5_gv451_crash(unsigned long rdx, unsigned long rsi, unsigned long r8, unsigned long fault); // exp 0451 (tag gv451)
""", """extern "C" void bc5_gv451_crash(unsigned long rdx, unsigned long rsi, unsigned long r8, unsigned long fault); // exp 0451 (tag gv451)
#if !defined(BC5_LEAN) && defined(__linux__)
extern "C" void bc5_sy451_crash(unsigned long fault); // pthread.cpp, exp 0451 (tag sy451)
#endif
""")
sub("""		                static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag gv451)
""", """		                static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag gv451)
#if defined(__linux__)
		bc5_sy451_crash(static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag sy451)
#endif
""")
open(out, "wb").write(t.encode("utf-8"))
print("sy451l: the access-violation handler calls bc5_sy451_crash")
