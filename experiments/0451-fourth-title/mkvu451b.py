# BC5 exp 0451 (tag vu451): u32's backend, direct.cpp after mkfx452b.py. Normal and lean (the word decides).
# usage: python3 -I mkvu451b.py <direct.cpp after mkfx452b.py> <out>
# Why (u31): the frame's gfx job (#2727) and the next job of compute rings 1-5 were submitted (each has a CS seq) but
# never began; the gfx ring had signaled every fence it emitted; only compute job #2726 ran, waiting on the GPU for
# #2727's label. BC5 added no dependency of its own. The question is whether a page-table update stands between: an
# unmap or REPLACE that waits for the VM's running jobs (#2726), with every later submit waiting for that update.
# BC5_0451_VM_UPDATES=1 (off by default):
#   - every VA op that reaches the kernel (fn439_va_op, the one wrapper of amdgpu_bo_va_op_raw) is kept: the op
#     (MAP/UNMAP/REPLACE/CLEAR), range, page flags, the BO's alloc flags (EXPLICIT_SYNC, VM_ALWAYS_VALID; read once
#     per BO with amdgpu_bo_query_info), the caller's line, thread, rc, the kernel call's start and end, and which
#     rings had a job in flight at the start and at the end (BC5's last seq of each ring and its fence status);
#   - every CS submit's ring and seq, on the same clock;
#   - an op that took 50 ms or more gets a line at once; the last 8 s of both go out at the stall (bc5_vu451_dump,
#     called by the host next to pd451's dump).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


VU = r"""std::uint32_t (*g_vu451_mask_fn)(void *, std::uint64_t *) = nullptr; // exp 0451 (tag vu451): set at Device::open
namespace vu451 { // exp 0451 (tag vu451): see mkvu451b.py
inline bool on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_VM_UPDATES");
        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag vu451): BC5_0451_VM_UPDATES=1 (each VA op with its BO's flags, its kernel call's time and the rings in flight; each submit; at the stall)\n");
        return v;
    }();
    return b;
}
inline std::uint64_t now() {
    timespec ts{};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return static_cast<std::uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<std::uint64_t>(ts.tv_nsec);
}
struct Op {
    char kind = 0; // 'V' a VA op, 'S' a submit
    std::uint64_t t0 = 0, t1 = 0, va = 0, size = 0, flags = 0, alloc = 0;
    std::uint64_t s0[12] = {}, s1[12] = {};
    std::uint32_t op = 0, m0 = 0, m1 = 0;
    int line = 0, rc = 0, tid = 0, ring = 0;
    bool bo = false, alloc_ok = false;
};
constexpr std::size_t kN = 4096;
inline std::mutex g_mu;
inline Op g_r[kN];
inline std::uint64_t g_n = 0;
inline const void *g_bo[512] = {};
inline std::uint64_t g_bo_alloc[512] = {};
inline std::size_t g_nbo = 0;
inline std::uint64_t alloc_of(amdgpu_bo_handle bo, bool *ok) {
    {
        std::lock_guard<std::mutex> lk(g_mu);
        for (std::size_t i = 0; i < g_nbo; ++i)
            if (g_bo[i] == bo) { *ok = true; return g_bo_alloc[i]; }
    }
    amdgpu_bo_info info{};
    if (amdgpu_bo_query_info(bo, &info) != 0) { *ok = false; return 0; }
    std::lock_guard<std::mutex> lk(g_mu);
    g_bo[g_nbo % 512] = bo, g_bo_alloc[g_nbo % 512] = info.alloc_flags, ++g_nbo;
    *ok = true;
    return info.alloc_flags;
}
inline void begin(Op &o, amdgpu_bo_handle bo, std::uint64_t size, std::uint64_t addr, std::uint64_t flags, std::uint32_t ops) {
    o.kind = 'V', o.va = addr, o.size = size, o.flags = flags, o.op = ops, o.bo = bo != nullptr;
    if (bo != nullptr) o.alloc = alloc_of(bo, &o.alloc_ok);
    if (g_vu451_mask_fn != nullptr && g_va439_busy_ctx != nullptr) o.m0 = g_vu451_mask_fn(g_va439_busy_ctx, o.s0);
    o.t0 = now();
}
inline const char *opname(std::uint32_t op) {
    return op == AMDGPU_VA_OP_MAP ? "MAP" : op == AMDGPU_VA_OP_UNMAP ? "UNMAP" : op == AMDGPU_VA_OP_REPLACE ? "REPLACE" : op == AMDGPU_VA_OP_CLEAR ? "CLEAR" : "?";
}
inline std::string rings(std::uint32_t m, const std::uint64_t *s) {
    std::string r;
    char b[40];
    if (m & (1u << 31)) { std::snprintf(b, sizeof b, " gfx#%llu", static_cast<unsigned long long>(s[0])); r += b; }
    for (int k = 0; k < 11; ++k)
        if (m & (1u << k)) { std::snprintf(b, sizeof b, " c%d#%llu", k, static_cast<unsigned long long>(s[k + 1])); r += b; }
    return r.empty() ? std::string(" none") : r;
}
inline void line_of(FILE *f, const Op &o, std::uint64_t ref, const char *pre) {
    std::fprintf(f,
                 "%s-%.3f ms V %s va 0x%llx size 0x%llx flags 0x%llx, BO %s alloc 0x%llx%s%s, direct.cpp line %d, tid %d: the kernel call took %.3f ms, rc %d; in flight at the start:%s; at the end:%s\n",
                 pre, ref >= o.t0 ? static_cast<double>(ref - o.t0) / 1e6 : -1.0, opname(o.op), static_cast<unsigned long long>(o.va), static_cast<unsigned long long>(o.size),
                 static_cast<unsigned long long>(o.flags), o.bo ? (o.alloc_ok ? "yes" : "yes (query failed)") : "none", static_cast<unsigned long long>(o.alloc),
                 (o.alloc & AMDGPU_GEM_CREATE_EXPLICIT_SYNC) != 0 ? " EXPLICIT_SYNC" : "", (o.alloc & AMDGPU_GEM_CREATE_VM_ALWAYS_VALID) != 0 ? " VM_ALWAYS_VALID" : "", o.line, o.tid,
                 static_cast<double>(o.t1 - o.t0) / 1e6, o.rc, rings(o.m0, o.s0).c_str(), rings(o.m1, o.s1).c_str());
}
inline void end(Op &o, int rc, int line) {
    o.t1 = now();
    o.rc = rc, o.line = line, o.tid = static_cast<int>(syscall(SYS_gettid));
    if (g_vu451_mask_fn != nullptr && g_va439_busy_ctx != nullptr) o.m1 = g_vu451_mask_fn(g_va439_busy_ctx, o.s1);
    {
        std::lock_guard<std::mutex> lk(g_mu);
        g_r[g_n++ % kN] = o;
    }
    if (o.t1 - o.t0 >= 50'000'000ull) {
#ifndef BC5_LEAN
        line_of(stderr, o, o.t1, "[bc5] exp 0451 (tag vu451): a VA op took 50 ms or more (time from its end): ");
        std::fflush(stderr);
#endif
    }
}
inline void sub(int ring, std::uint64_t seq) {
    Op o;
    o.kind = 'S', o.ring = ring, o.t0 = o.t1 = now(), o.s0[0] = seq, o.tid = static_cast<int>(syscall(SYS_gettid));
    std::lock_guard<std::mutex> lk(g_mu);
    g_r[g_n++ % kN] = o;
}
} // namespace vu451
"""
sub("#include <sys/uio.h>\n", "#include <sys/uio.h>\n#include <sys/syscall.h> // exp 0451 (tag vu451): SYS_gettid\n")
sub("void *g_va439_busy_ctx = nullptr;\n", "void *g_va439_busy_ctx = nullptr;\n" + VU)
sub("    const int rc = amdgpu_bo_va_op_raw(dev, bo, offset, size, addr, flags, ops);\n    if (nr448_lk.owns_lock() && rc == 0 && size != 0) {",
    "    vu451::Op vu451_op; // exp 0451 (tag vu451)\n"
    "    const bool vu451_on = vu451::on();\n"
    "    if (vu451_on) vu451::begin(vu451_op, bo, size, addr, flags, ops);\n"
    "    const int rc = amdgpu_bo_va_op_raw(dev, bo, offset, size, addr, flags, ops);\n"
    "    if (vu451_on) vu451::end(vu451_op, rc, g_va439_line);\n"
    "    if (nr448_lk.owns_lock() && rc == 0 && size != 0) {")
sub('extern "C" unsigned long long bc5_va439_coal_in() { return g_va439_coal_in.load(); }\n',
    r"""extern "C" void bc5_vu451_dump(FILE *f) { // exp 0451 (tag vu451): the last 8 s of VA ops and submits, once
    static std::atomic<bool> done{false};
    if (!vu451::on() || done.exchange(true)) return;
    const std::uint64_t now = vu451::now();
    std::vector<vu451::Op> v;
    {
        std::lock_guard<std::mutex> lk(vu451::g_mu);
        for (std::uint64_t i = vu451::g_n > vu451::kN ? vu451::g_n - vu451::kN : 0; i < vu451::g_n; ++i) v.push_back(vu451::g_r[i % vu451::kN]);
    }
    std::uint64_t s[12] = {};
    const std::uint32_t m = g_vu451_mask_fn != nullptr && g_va439_busy_ctx != nullptr ? g_vu451_mask_fn(g_va439_busy_ctx, s) : 0;
    std::fprintf(f, "[bc5] exp 0451 (tag vu451): stall: rings in flight now:%s; the last 8 s of VA ops (V) and submits (S), oldest first:\n", vu451::rings(m, s).c_str());
    std::size_t nv = 0, ns = 0;
    for (const vu451::Op &o : v) {
        if (o.t0 == 0 || o.t0 > now || now - o.t0 > 8'000'000'000ull) continue;
        if (o.kind == 'V') vu451::line_of(f, o, now, "[bc5] exp 0451 (tag vu451):   "), ++nv;
        else
            std::fprintf(f, "[bc5] exp 0451 (tag vu451):   -%.3f ms S %s%d seq %llu, tid %d\n", static_cast<double>(now - o.t0) / 1e6, o.ring < 0 ? "gfx" : "c", o.ring < 0 ? 0 : o.ring,
                         static_cast<unsigned long long>(o.s0[0]), o.tid), ++ns;
    }
    std::fprintf(f, "[bc5] exp 0451 (tag vu451): stall: %zu VA ops and %zu submits in the last 8 s\n", nv, ns);
    std::fflush(f);
}
extern "C" unsigned long long bc5_va439_coal_in() { return g_va439_coal_in.load(); }
""")
sub("            (comp ? impl_->last_seq_comp[ring] : impl_->last_seq) = req.seq_no;\n",
    "            (comp ? impl_->last_seq_comp[ring] : impl_->last_seq) = req.seq_no;\n"
    "            if (::vu451::on()) ::vu451::sub(comp ? static_cast<int>(ring) : -1, req.seq_no); // exp 0451 (tag vu451)\n")
sub("    g_va439_busy_fn = [](void *p) { return static_cast<Device::Impl *>(p)->vd439_any_busy(); };\n",
    "    g_va439_busy_fn = [](void *p) { return static_cast<Device::Impl *>(p)->vd439_any_busy(); };\n"
    "    g_vu451_mask_fn = [](void *p, std::uint64_t *s) -> std::uint32_t { // exp 0451 (tag vu451): bit 31 gfx, bit k compute ring k\n"
    "        const auto *i = static_cast<Device::Impl *>(p);\n"
    "        std::uint32_t m = 0;\n"
    "        s[0] = i->last_seq.load();\n"
    "        if (i->vd439_busy_one(kGfxRing, s[0])) m |= 1u << 31;\n"
    "        for (int k = 0; k < kComputeRings && k < 11; ++k) {\n"
    "            s[k + 1] = i->last_seq_comp[k].load();\n"
    "            if (i->vd439_busy_one(k, s[k + 1])) m |= 1u << k;\n"
    "        }\n"
    "        return m;\n"
    "    };\n")
open(out, "wb").write(t.encode("utf-8"))
print("vu451b: each VA op with its BO's flags, its kernel call's time and the rings in flight; each submit (BC5_0451_VM_UPDATES)")
