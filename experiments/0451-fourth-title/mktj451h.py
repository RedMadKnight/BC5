# BC5 exp 0451 (u85, tag tj451): the unit's part, src/libs/bc5LleAgc.cpp (after mkbk451h.py).
# usage: python3 -I mktj451h.py <bc5LleAgc.cpp> <out>
# At sw451's stall and at the kernel's first line the unit asks the backend's tj451 for its file (mktj451b.py;
# BC5_0451_TAIL_JOB=1). Normal only: the calls are compiled out of lean.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once (%d): %s" % (t.count(old), old[:90])
    t = t.replace(old, new)


# the declaration at file scope, before the first namespace Libs (the call sites are in other namespaces than bk451's)
i = t.index("\nnamespace Libs {\n") + 1
t = t[:i] + "#ifndef BC5_LEAN\nextern \"C\" __attribute__((weak)) void bc5_tj451_dump(const char* why); // exp 0451 (u85, tag tj451): the backend's\n#endif\n" + t[i:]
assert t.count("bc5_tj451_dump(const char* why);") == 1

sub("\t\t\t\tLibs::Bc5Gc::SoftCp::bk451::dump(\"sw451's stall\"); // exp 0451 (u84, tag bk451): the namespace is SoftCp's\n",
    "\t\t\t\tLibs::Bc5Gc::SoftCp::bk451::dump(\"sw451's stall\"); // exp 0451 (u84, tag bk451): the namespace is SoftCp's\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\tif (bc5_tj451_dump != nullptr) bc5_tj451_dump(\"sw451's stall\"); // exp 0451 (u85, tag tj451)\n"
    "#endif\n")
sub("\tLibs::Bc5Gc::SoftCp::bk451::dump(\"the kernel's first line\"); // exp 0451 (u84, tag bk451): the namespace is SoftCp's\n",
    "\tLibs::Bc5Gc::SoftCp::bk451::dump(\"the kernel's first line\"); // exp 0451 (u84, tag bk451): the namespace is SoftCp's\n"
    "#ifndef BC5_LEAN\n"
    "\tif (bc5_tj451_dump != nullptr) bc5_tj451_dump(\"the kernel's first line\"); // exp 0451 (u85, tag tj451)\n"
    "#endif\n")

open(out, "wb").write(t.encode("utf-8"))
print("tj451h: the unit asks for tj451's file at sw451's stall and the kernel's first line (BC5_0451_TAIL_JOB)")
