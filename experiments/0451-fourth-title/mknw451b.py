# BC5 exp 0451 (u93, tag nw451): BC5's 2-s completion bound no longer wedges the device by its own timer; backend
# direct.cpp (after mksd451e.py). The unit part is mknw451h.py. Switch BC5_0451_BOUND_NOWEDGE=1, off in code; normal
# and lean (a fix).
# usage: python3 -I mknw451b.py <direct.cpp after mksd451e.py> <out>
#
# Why (RUNS.md, "u92"): in u91's run 2 the bound ran out on a gfx job while bc5-ring itself had submitted nothing for
# 2.5 s (the host anon walk). Device::finish then set wedged_, and every later submit was refused with rc -1, so the
# job's writers were never sent. A job that waits on writers the host has not yet submitted is not a GPU hang.
#
# The change: with the word on, Device::finish never sets wedged_ in its first 12 s past the first timeout of the same
# job (seq and slot). The kernel's own timeout is 10 s, so by then the kernel has either completed the job or reset
# the ring: a kernel error then comes back as an error rc on the fence or the next submit (the unit's ex448b path).
# Only a job still not signalled 12 s past BC5's bound wedges as before. The bound's clock thus no longer counts any
# host stall: whatever stood on the host, the kernel's verdict decides.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in direct.cpp")
if "tag nw451" in t:
    sys.exit("nw451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


sub("SubmitResult Device::finish(std::uint64_t seq_no, std::uint32_t slot, std::uint64_t timeout_ns) {\n",
    "namespace nw451 { // exp 0451 (u93, tag nw451): BC5_0451_BOUND_NOWEDGE=1, see mknw451b.py\n"
    "inline bool on() {\n"
    "    static const bool v = [] { const char *e = std::getenv(\"BC5_0451_BOUND_NOWEDGE\"); return e != nullptr && e[0] == '1'; }();\n"
    "    return v;\n"
    "}\n"
    "constexpr double kCapMs = 12000.0; // past the first timeout of the job: the kernel's own timeout (10 s) and a margin\n"
    "inline std::mutex g_mu;\n"
    "inline std::uint64_t g_seq = ~0ull;\n"
    "inline std::uint32_t g_slot = ~0u;\n"
    "inline double g_t0 = 0.0;\n"
    "inline bool keep(std::uint64_t seq, std::uint32_t slot, double now) { // true: no wedge yet\n"
    "    if (!on()) return false;\n"
    "    std::lock_guard<std::mutex> l(g_mu);\n"
    "    if (g_seq != seq || g_slot != slot) g_seq = seq, g_slot = slot, g_t0 = now;\n"
    "    return now - g_t0 < kCapMs;\n"
    "}\n"
    "} // namespace nw451\n"
    "SubmitResult Device::finish(std::uint64_t seq_no, std::uint32_t slot, std::uint64_t timeout_ns) {\n")
sub("    if (r.rc == 0 && !expired) {\n"
    "        r.timed_out = true;\n"
    "        wedged_ = true;\n"
    "#ifdef AMDGPU_INFO_GPUVM_FAULT\n"
    "        drm_amdgpu_info_gpuvm_fault fault{};\n",
    "    if (r.rc == 0 && !expired) {\n"
    "        r.timed_out = true;\n"
    "        if (!nw451::keep(seq_no, slot, now_ms())) wedged_ = true; // exp 0451 (u93, tag nw451)\n"
    "#ifdef AMDGPU_INFO_GPUVM_FAULT\n"
    "        drm_amdgpu_info_gpuvm_fault fault{};\n")
open(out, "wb").write(t.encode())
print("nw451: 2 replacements")
