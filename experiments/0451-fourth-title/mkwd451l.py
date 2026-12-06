# BC5 exp 0451 (tag wd451): u29b, src/loader/runtimeLinker.cpp after mkfa451l.py (and the others). Normal only.
# usage: python3 -I mkwd451l.py <src/loader/runtimeLinker.cpp> <out>
#   The guest exception path calls bc5_wd451_crash(rip, address) (mkwd451h.py) after the exp 0451 crash hooks and
#   before EXIT.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub('extern "C" void bc5_fa451_crash(); // below, exp 0451 (tag fa451)\n',
    'extern "C" void bc5_fa451_crash(); // below, exp 0451 (tag fa451)\n'
    'extern "C" void bc5_wd451_crash(unsigned long long rip, unsigned long long av); // exp 0451 (tag wd451): bc5LleAgc.cpp\n')
sub("\t\tbc5_fa451_crash(); // exp 0451 (tag fa451)\n",
    "\t\tbc5_fa451_crash(); // exp 0451 (tag fa451)\n"
    "\t\tbc5_wd451_crash(static_cast<unsigned long long>(info->exception_address), static_cast<unsigned long long>(info->access_violation_vaddr)); // exp 0451 (tag wd451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("wd451l: the exception path calls wd451's crash dump")
