# BC5 exp 0451 (tag wh451): u29g's videoOut part, videoOut.cpp after mkvo451b.py. Normal only.
# usage: python3 -I mkwh451v.py <src/graphics/presentation/videoOut.cpp after mkvo451b.py> <out>
# The title's VideoOutSubmitFlip calls are noted (V) in the backend's call ring (mkwh451b.py), with the calling thread.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("KYTY_SYSV_ABI int VideoOutSubmitFlip(int handle, int index, int flip_mode, int64_t flip_arg) {\n\tPRINT_NAME();\n",
    "#ifndef BC5_LEAN\n"
    "extern \"C\" __attribute__((weak)) void bc5_wg451_note(char k, uint64_t a, uint32_t n); // exp 0451 (tag wh451): the backend's\n"
    "#endif\n"
    "KYTY_SYSV_ABI int VideoOutSubmitFlip(int handle, int index, int flip_mode, int64_t flip_arg) {\n\tPRINT_NAME();\n"
    "#ifndef BC5_LEAN\n"
    "\tif (bc5_wg451_note != nullptr) bc5_wg451_note('V', static_cast<uint64_t>(index), static_cast<uint32_t>(flip_mode)); // exp 0451 (tag wh451)\n"
    "#endif\n")
open(out, "wb").write(t.encode("utf-8"))
print("wh451v: VideoOutSubmitFlip noted")
