# BC5 exp 0451 (tag fx451; named fa451 in build u29): u29's backend, applied to direct.cpp after mkcx451b.py.
# usage: python3 -I mkfx451b.py <direct.cpp after mkcx451b.py> <out>
# Why: u28a's 623 hung waves are all FATAL_HALT with TRAPSTS 0x40000100 (memory violation) at the BVH stack push of
# F249/F908 (the console's flat-aperture literal 0x70000000 and s_brev_b32 s, 1, not rewritten). The program is bound
# by a LOAD_SH_REG_INDEX pair table in piece 171 of the hung dcb, which lies in rc451's continuation record #6: rc451
# copies a continuation after the title sets VALID, later than the submit, and fp439's rewrite walks a buffer's pieces
# only at the submit. So no program dispatched from a late continuation was ever rewritten.
#   fx451: just before rc451 publishes a continuation's image (its copy into the pool, before the word the CP waits on),
#     the host's hook bc5_fx451_image(words, n) walks the image as fp439 walks a submit (BC5_0451_FA_CONT=1 in the host;
#     the hook is a weak symbol: absent, nothing happens). The image is the filtered copy in piece order.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("inline bool build(Rec &rec) {\n",
    "extern \"C\" __attribute__((weak)) void bc5_fx451_image(const std::uint32_t *w, std::size_t n); // exp 0451 (tag fx451): the host's\n"
    "inline bool build(Rec &rec) {\n")
sub("    std::memcpy(B.cpu + kD, img.data(), img.size() * 4);\n",
    "    if (bc5_fx451_image != nullptr) bc5_fx451_image(img.data(), img.size()); // exp 0451 (tag fx451): before the CP can run it\n"
    "    std::memcpy(B.cpu + kD, img.data(), img.size() * 4);\n")
open(out, "wb").write(t.encode("utf-8"))
print("fx451b: rc451 hands each continuation image to the host's flat-aperture walk before publishing it")
