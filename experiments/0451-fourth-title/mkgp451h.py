# BC5 exp 0451 (tag gp451): sw451's stall also calls bc5_gp451_stall (the backend, mkgp451b.py), host bc5LleAgc.cpp.
# usage: python3 -I mkgp451h.py <src/libs/bc5LleAgc.cpp after mkls451.py> <out>
# Normal only (the call sits in sw451's thread, which lean compiles out). The backend's words decide what it does.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub('extern "C" void bc5_pi451_stall(); // exp 0451 (tag pi451): the backend (mkpi451b.py)\n',
    'extern "C" void bc5_pi451_stall(); // exp 0451 (tag pi451): the backend (mkpi451b.py)\n'
    'extern "C" void bc5_gp451_stall(); // exp 0451 (tag gp451): the backend (mkgp451b.py)\n')
sub("				bc5_pi451_stall(); // exp 0451 (tag pi451)\n",
    "				bc5_pi451_stall(); // exp 0451 (tag pi451)\n				bc5_gp451_stall(); // exp 0451 (tag gp451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("gp451h: sw451's stall calls bc5_gp451_stall")
