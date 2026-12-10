# BC5 exp 0451 (tag lm451): u54's host part, src/libs/bc5LleAgc.cpp (after mknm451h.py). See mklm451b.py.
# usage: python3 -I mklm451h.py <bc5LleAgc.cpp> <out>
# The anonymous-memory sync's revalidation unmaps every userptr mapping that no longer lies in a guest VMA
# (0x40000-0xfbffffffff). The label grains lm451 maps for the GPU lie outside that span by construction (u53: a label
# at 0x7f69_b7e5_6000), so the pass leaves a mapping the backend names through bc5_lm451_owned(), as it already
# leaves the submit gate (sg448). With BC5_0451_LABEL_MAP unset the backend names none, and nothing changes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("#include <sys/eventfd.h> // exp 0439 (tag pl439)\n",
    "#include <sys/eventfd.h> // exp 0439 (tag pl439)\n"
    "extern \"C\" __attribute__((weak)) bool bc5_lm451_owned(unsigned long va); // exp 0451 (tag lm451): the backend's label grains (file scope)\n")
sub("\t\tif (m.va == reinterpret_cast<uint64_t>(&g_sg448_gate[0])) continue; // exp 0448 (tag sg448): the submit gate stays mapped\n",
    "\t\tif (m.va == reinterpret_cast<uint64_t>(&g_sg448_gate[0])) continue; // exp 0448 (tag sg448): the submit gate stays mapped\n"
    "\t\tif (bc5_lm451_owned != nullptr && bc5_lm451_owned(m.va)) continue; // exp 0451 (tag lm451): a label grain mapped for the GPU\n")

open(out, "wb").write(t.encode("utf-8"))
print("lm451h: the revalidation leaves the backend's label grains mapped")
