# BC5 exp 0451 (tag hd451): the crash hook reports the holder (normal only). See mkhd451.py.
# usage: python3 -I mkhd451l.py <src/loader/runtimeLinker.cpp after mkpg451l.py> <out>
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""extern "C" void bc5_pg451_crash(unsigned long rsi); // libAmpr.cpp, exp 0451 (tag pg451)
""", """extern "C" void bc5_pg451_crash(unsigned long rsi); // libAmpr.cpp, exp 0451 (tag pg451)
extern "C" void bc5_hd451_crash(unsigned long rdx, unsigned long rsi); // libAmpr.cpp, exp 0451 (tag hd451)
""")
sub("""		bc5_pg451_crash(static_cast<unsigned long>(info->rsi)); // exp 0451 (tag pg451)
""", """		bc5_hd451_crash(static_cast<unsigned long>(info->rdx), static_cast<unsigned long>(info->rsi)); // exp 0451 (tag hd451)
		bc5_pg451_crash(static_cast<unsigned long>(info->rsi)); // exp 0451 (tag pg451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("hd451l: the access-violation handler calls bc5_hd451_crash")
