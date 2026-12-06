# BC5 exp 0451 (tag pg451): the crash hook dumps the object's page ring (normal only). See mkpg451.py.
# usage: python3 -I mkpg451l.py <src/loader/runtimeLinker.cpp after mkef451l.py> <out>
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""extern "C" void bc5_ef451_crash(unsigned long fault); // eventFlag.cpp, exp 0451 (tag ef451)
""", """extern "C" void bc5_ef451_crash(unsigned long fault); // eventFlag.cpp, exp 0451 (tag ef451)
extern "C" void bc5_pg451_crash(unsigned long rsi); // libAmpr.cpp, exp 0451 (tag pg451)
""")
# first among the dumps that follow gv451's: the ring's times are what matter
sub("""		bc5_sy451_crash(static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag sy451)
""", """		bc5_pg451_crash(static_cast<unsigned long>(info->rsi)); // exp 0451 (tag pg451)
		bc5_sy451_crash(static_cast<unsigned long>(info->access_violation_vaddr)); // exp 0451 (tag sy451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("pg451l: the access-violation handler calls bc5_pg451_crash")
