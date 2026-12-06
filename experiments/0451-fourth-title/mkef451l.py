# BC5 exp 0451 (tag ef451): the crash hook dumps the event-flag catcher (normal only). See mkef451.py.
# usage: python3 -I mkef451l.py <src/loader/runtimeLinker.cpp after mksy451l.py> <out>
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""extern "C" void bc5_sy451_crash(unsigned long fault); // pthread.cpp, exp 0451 (tag sy451)
""", """extern "C" void bc5_sy451_crash(unsigned long fault); // pthread.cpp, exp 0451 (tag sy451)
extern "C" void bc5_ef451_crash(unsigned long fault); // eventFlag.cpp, exp 0451 (tag ef451)
""")
sub("""		bc5_sy451_crash(static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag sy451)
""", """		bc5_sy451_crash(static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag sy451)
		bc5_ef451_crash(static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag ef451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("ef451l: the access-violation handler calls bc5_ef451_crash")
