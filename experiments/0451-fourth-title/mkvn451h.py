# BC5 exp 0451 (u94, tag vn451): the unit's call of vn451 at sw451's stall line, src/libs/bc5LleAgc.cpp (after
# mknw451h.py). Normal only (sw451's block is). The backend part and the why: mkvn451b.py.
# usage: python3 -I mkvn451h.py <bc5LleAgc.cpp> <out>
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in bc5LleAgc.cpp")
if "tag vn451" in t:
    sys.exit("vn451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


sub("extern \"C\" void bc5_pi451_stall(); // exp 0451 (tag pi451): the backend (mkpi451b.py)\n",
    "extern \"C\" void bc5_pi451_stall(); // exp 0451 (tag pi451): the backend (mkpi451b.py)\n"
    "extern \"C\" void bc5_vn451_stall(); // exp 0451 (u94, tag vn451): the backend (mkvn451b.py)\n")
sub("\t\t\t\tbc5_pi451_stall(); // exp 0451 (tag pi451)\n",
    "\t\t\t\tbc5_pi451_stall(); // exp 0451 (tag pi451)\n"
    "\t\t\t\tbc5_vn451_stall(); // exp 0451 (u94, tag vn451)\n")
open(out, "wb").write(t.encode())
print("vn451h: 2 replacements")
