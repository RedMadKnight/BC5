# BC5 exp 0451 (tag fs451, c17): the kernel's word on one job, backend direct.cpp (normal and lean; nothing calls it
# in lean). usage: python3 -I mkfs451b.py <direct.cpp> <out>
#
# bc5_fs451_fence(device, ring, seq): 1 when the job `seq` (the CS sequence number the kernel gave the submit, as
# SubmitResult::seq_no and pl439's kseq) on `ring` (kGfxRing or a compute ring) has signaled, 0 when it has not,
# -1 when it cannot be asked. It asks amdgpu_cs_query_fence_status with timeout 0 (no wait), the same query as
# Device::wait_idle. pl439 never reaps the GFX ring, so its record cannot tell a finished gfx job from a queued one
# (c16t4); the unit asks this instead (mkxc451i.py).
# Device::impl_ is private; the explicit instantiation below names it (access is not checked in an explicit
# instantiation's template arguments, C++20 [temp.spec.general]/6), so direct.hpp is not touched.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
assert t.count("} // namespace bc5::direct\n") >= 1
assert "bc5_fs451_fence" not in t

t += r'''
// exp 0451 (tag fs451, c17): the kernel's word on one job, see mkfs451b.py
namespace fs451 {
auto impl_member();
template <auto M> struct Rob {
    friend auto impl_member() { return M; }
};
template struct Rob<&bc5::direct::Device::impl_>;
} // namespace fs451
extern "C" int bc5_fs451_fence(const void *dev, int ring, std::uint64_t seq) {
    if (dev == nullptr || seq == 0) return -1;
    const auto &d = *static_cast<const bc5::direct::Device *>(dev);
    const auto &impl = d.*fs451::impl_member();
    if (!impl) return -1;
    amdgpu_cs_fence fence = impl->fence_of(ring, seq);
    std::uint32_t expired = 0;
    if (amdgpu_cs_query_fence_status(&fence, 0, 0, &expired) != 0) return -1;
    return expired != 0 ? 1 : 0;
}
'''
open(out, "wb").write(t.encode("utf-8"))
print("mkfs451b: ok")
