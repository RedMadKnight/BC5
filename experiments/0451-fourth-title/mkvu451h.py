# BC5 exp 0451 (tag vu451): u32's host part, src/libs/bc5LleAgc.cpp after mkfl451h.py. Normal only (both dump sites are).
# usage: python3 -I mkvu451h.py <src/libs/bc5LleAgc.cpp after mkfl451h.py> <out>
# The backend's VA-op and submit record (mkvu451b.py, BC5_0451_VM_UPDATES=1) goes out right after pd451's dump, at
# both of its sites (sw451's stall in u26_stall, and BC5's record at its submission timeout), once.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")

a = "extern \"C\" __attribute__((weak)) size_t bc5_pd451_who("
assert t.count(a) == 1
t = t.replace(a, "extern \"C\" __attribute__((weak)) void bc5_vu451_dump(FILE* f); // exp 0451 (tag vu451): the backend's\n" + a)
d = "\t::Libs::Bc5Gc::SoftCp::pd451::dump(stderr); // exp 0451 (tag pd451): first, once\n"
assert t.count(d) == 2, t.count(d)
t = t.replace(d, d + "\tif (::Libs::Bc5Gc::SoftCp::bc5_vu451_dump != nullptr) ::Libs::Bc5Gc::SoftCp::bc5_vu451_dump(stderr); // exp 0451 (tag vu451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("vu451h: the backend's VA ops and submits at the stall, after pd451")
