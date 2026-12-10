# BC5 exp 0451 (tag rk451, re-anchored for u63): backend/direct.cpp after mkrk451b.py, on bake 0453.
# usage: python3 -I mkrk451x.py <direct.cpp after mkrk451b.py> <out>
# Bake 0453's cut 1 (kit mca1) took the shared helper executed_offsets_of out of direct.cpp together with the job's
# executed offsets. rk451 (mkrk451b.py) still calls it for an rc451 continuation piece. This puts the same function,
# word for word as it stood in the export direct.cpp 8b628407 (kit u1), into namespace rc451, where rk451's call finds it.
# No behaviour change against u62.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
assert "void executed_offsets_of(" not in t, "the helper is still there: this script is not needed"
old = "namespace rc451 {\n"
assert t.count(old) == 1, "not exactly once: namespace rc451"
FN = r"""namespace rc451 {
// exp 0451 (tag rk451, u63): the helper bake 0453's cut 1 removed, as it was in the export 8b628407 (see mkrk451x.py)
// Which type-3 packets of `src` survived the filter into `dst` (the filter NOPs in place).
inline void executed_offsets_of(std::span<const std::uint32_t> src, const std::uint32_t *dst,
                                std::vector<std::uint32_t> &out) {
    for (std::size_t i = 0; i < src.size();) {
        const std::uint32_t h = src[i];
        const std::uint32_t type = h >> 30;
        std::size_t len = 1;
        if (type == 3) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            len = count == 0x3fff ? 1 : count + 2;
            const std::uint32_t op_in = (h >> 8) & 0xff;
            const std::uint32_t op_out = (dst[i] >> 8) & 0xff;
            if (op_in != 0x10 && (dst[i] >> 30) == 3 && op_out != 0x10)
                out.push_back(static_cast<std::uint32_t>(i));
        } else if (type == 0) {
            len = ((h >> 16) & 0x3fff) + 2;
        } else if (type == 2) {
            len = 1;
        } else {
            break;
        }
        i += len;
    }
}
"""
t = t.replace(old, FN)
open(out, "wb").write(t.encode("utf-8"))
print("rk451x: executed_offsets_of back for rk451's continuation pieces (bake 0453's cut 1 removed the shared one)")
