# BC5 exp 0451 (tag vr451): u34's backend, direct.cpp after mkvu451b.py. Normal only (compiled out of lean).
# usage: python3 -I mkvr451b.py <direct.cpp after mkvu451b.py> <out>
# Why (u33): gfx job #2093 stood at its own release-then-equal-wait, and the compute jobs of rings 0-6 were submitted and
# never began, after 587 REPLACEs made with that gfx job in flight (264 hand a BO's range back to PRT pages). The
# ten-ring module runs bc5_vm_nohole=3: a covered REPLACE keeps the old PTEs' BO alive and writes the new PTEs over them
# (patch 0006), unless an old BO there is not a dma-buf import or pinned: then the stock path, a clearing job synced to
# every job of the VM, which later jobs wait for (patch 0008, counted in bc5_vm_nohole_native).
# BC5_0451_VM_PATH=1 (off unless "1"; it needs BC5_0451_VM_UPDATES=1 for the record):
#   - the module's counters (/sys/module/amdgpu/parameters/bc5_vm_nohole_*; no root) at the first VA op, every 5 s and
#     at the stall;
#   - for each VA op made while a job is in flight: the counters before and after its kernel call (which path it took),
#     and whether a job in flight references the range directly. gp451's scan of each job (it needs BC5_0451_LEDGER or
#     GPU_VIEW) now keeps the ranges the job's packets name: each piece of the guest's IB, IB targets, label waits and
#     writes, DMA_DATA source and destination, SET_BASE and INDEX_BASE, and every SET_SH_REG dword pair that reads as a
#     GPU address (user data: descriptor tables, buffer bases). Memory a shader reaches through a descriptor is not
#     covered: a "no direct reference" answer does not clear a range.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r (%d)" % (n, old[:100], t.count(old))
    t = t.replace(old, new)


# --- the Op gets the counters and the hit text
sub("    int line = 0, rc = 0, tid = 0, ring = 0;\n    bool bo = false, alloc_ok = false;\n};\n",
    "    int line = 0, rc = 0, tid = 0, ring = 0;\n    bool bo = false, alloc_ok = false;\n"
    "    long long kc0[8] = {-1, -1, -1, -1, -1, -1, -1, -1}, kc1[8] = {-1, -1, -1, -1, -1, -1, -1, -1}; // exp 0451 (tag vr451): the module's counters around the call\n"
    "    char hit[240] = {};                                                                     // exp 0451 (tag vr451): in-flight jobs naming the range\n"
    "};\n")
VR = r"""#ifndef BC5_LEAN // exp 0451 (tag vr451): see mkvr451b.py
extern "C" bool bc5_vr451_hit(std::uint64_t va, std::uint64_t size, char *out, std::size_t cap); // after gp451, in bc5::direct
namespace vr451 {
inline bool on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_VM_PATH");
        const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag vr451): BC5_0451_VM_PATH=1 (the module's nohole counters at the start, every 5 s, around each VA op made with a job in flight, at the stall; whether an in-flight job names the range)\n");
        return v;
    }();
    return b;
}
inline const char *const kName[8] = {"native", "holds", "flushes", "pending", "released", "remainder", "skipped", "cuts"}; // cuts: module patch 0010 (-1 without it)
inline int g_fd[8] = {-2, -2, -2, -2, -2, -2, -2, -2};
inline std::mutex g_fd_mu;
inline void read_all(long long *v) {
    std::lock_guard<std::mutex> lk(g_fd_mu);
    for (int i = 0; i < 8; ++i) {
        if (g_fd[i] == -2) {
            char p[96];
            std::snprintf(p, sizeof p, "/sys/module/amdgpu/parameters/bc5_vm_nohole_%s", kName[i]);
            g_fd[i] = open(p, O_RDONLY | O_CLOEXEC);
        }
        v[i] = -1;
        if (g_fd[i] < 0) continue;
        char b[32];
        const ssize_t n = pread(g_fd[i], b, sizeof b - 1, 0);
        if (n > 0) b[n] = 0, v[i] = std::strtoll(b, nullptr, 10);
    }
}
inline std::string text(const long long *v) {
    std::string s;
    char b[48];
    for (int i = 0; i < 8; ++i) std::snprintf(b, sizeof b, " %s %lld", kName[i], v[i]), s += b;
    return s;
}
inline void sampler() {
    std::thread([] {
        pthread_setname_np(pthread_self(), "bc5-vr451");
        for (;;) {
            long long v[8];
            read_all(v);
            char mode[16] = "?";
            if (FILE *f = std::fopen("/sys/module/amdgpu/parameters/bc5_vm_nohole", "r")) {
                if (std::fgets(mode, sizeof mode, f) == nullptr) mode[0] = 0;
                std::fclose(f);
                mode[std::strcspn(mode, "\n")] = 0;
            }
            std::fprintf(stderr, "[bc5] exp 0451 (tag vr451): module counters (bc5_vm_nohole=%s):%s\n", mode, text(v).c_str());
            std::this_thread::sleep_for(std::chrono::seconds(5));
        }
    }).detach();
}
inline std::string path_of(const long long *a, const long long *b) {
    if (a[0] < 0 || b[0] < 0) return std::string();
    std::string s = " | module:";
    char x[48];
    bool any = false;
    for (int i = 0; i < 8; ++i)
        if (b[i] != a[i]) std::snprintf(x, sizeof x, " %s %+lld", kName[i], b[i] - a[i]), s += x, any = true;
    if (!any) s += " no counter moved";
    // native (0) and remainder (5) both send the REPLACE to the stock path (u34: remainder was the one that rose).
    s += (b[0] > a[0] || b[5] > a[5]) ? " (STOCK path: a clearing job synced to the VM's jobs)" : "";
    s += b[7] > a[7] ? " (CUT: 0010 rewrote the cut remainder, no clear synced to the VM's jobs)" : "";
    s += b[1] > a[1] ? " (HOLD: the module keeps the old mapping and flushes it later from its work queue)" : "";
    return s;
}
} // namespace vr451
#endif
"""
sub("namespace vu451 { // exp 0451 (tag vu451): see mkvu451b.py\n", VR + "namespace vu451 { // exp 0451 (tag vu451): see mkvu451b.py\n")
# begin: the counters right before the kernel call, when a job is in flight
sub("    if (g_vu451_mask_fn != nullptr && g_va439_busy_ctx != nullptr) o.m0 = g_vu451_mask_fn(g_va439_busy_ctx, o.s0);\n    o.t0 = now();\n",
    "    if (g_vu451_mask_fn != nullptr && g_va439_busy_ctx != nullptr) o.m0 = g_vu451_mask_fn(g_va439_busy_ctx, o.s0);\n"
    "#ifndef BC5_LEAN\n"
    "    if (vr451::on()) { // exp 0451 (tag vr451)\n"
    "        static std::once_flag once;\n"
    "        std::call_once(once, [] { vr451::sampler(); });\n"
    "        if (o.m0 != 0) vr451::read_all(o.kc0);\n"
    "    }\n"
    "#endif\n"
    "    o.t0 = now();\n")
# end: the counters after it, and the range check
sub("    o.t1 = now();\n    o.rc = rc, o.line = line, o.tid = static_cast<int>(syscall(SYS_gettid));\n",
    "    o.t1 = now();\n"
    "#ifndef BC5_LEAN\n"
    "    if (vr451::on() && o.kc0[0] >= 0) { // exp 0451 (tag vr451)\n"
    "        vr451::read_all(o.kc1);\n"
    "        bc5_vr451_hit(o.va, o.size, o.hit, sizeof o.hit);\n"
    "    }\n"
    "#endif\n"
    "    o.rc = rc, o.line = line, o.tid = static_cast<int>(syscall(SYS_gettid));\n")
# line_of: the path and the hit at the line's end
sub("rc %d; in flight at the start:%s; at the end:%s\\n\",\n",
    "rc %d; in flight at the start:%s; at the end:%s%s%s\\n\",\n")
sub("static_cast<double>(o.t1 - o.t0) / 1e6, o.rc, rings(o.m0, o.s0).c_str(), rings(o.m1, o.s1).c_str());\n",
    "static_cast<double>(o.t1 - o.t0) / 1e6, o.rc, rings(o.m0, o.s0).c_str(), rings(o.m1, o.s1).c_str(),\n"
    "#ifndef BC5_LEAN\n"
    "                 vr451::path_of(o.kc0, o.kc1).c_str(), o.hit[0] != 0 ? o.hit : \"\"\n"
    "#else\n"
    "                 \"\", \"\"\n"
    "#endif\n"
    "                 );\n")
# the dump: the counters first
sub("    std::fprintf(f, \"[bc5] exp 0451 (tag vu451): stall: rings in flight now:%s; the last 8 s of VA ops (V) and submits (S), oldest first:\\n\", vu451::rings(m, s).c_str());\n",
    "#ifndef BC5_LEAN\n"
    "    if (vr451::on()) { // exp 0451 (tag vr451)\n"
    "        long long kv[8];\n"
    "        vr451::read_all(kv);\n"
    "        std::fprintf(f, \"[bc5] exp 0451 (tag vr451): stall: module counters:%s\\n\", vr451::text(kv).c_str());\n"
    "    }\n"
    "#endif\n"
    "    std::fprintf(f, \"[bc5] exp 0451 (tag vu451): stall: rings in flight now:%s; the last 8 s of VA ops (V) and submits (S), oldest first:\\n\", vu451::rings(m, s).c_str());\n")

# --- gp451: each job's named ranges
sub("struct Job { std::uint64_t id = 0, seq = 0, t_ns = 0; int ring = 0; bool live = false; std::vector<Wt> waits; };\n"
    "struct Pend { std::uint64_t id = 0; std::vector<Wt> waits; std::vector<std::pair<std::uint64_t, W>> writes; };\n",
    "struct Rf { std::uint64_t lo = 0, hi = 0; std::uint32_t piece = 0, dw = 0; char k = 0; }; // exp 0451 (tag vr451): a range a job's packets name\n"
    "struct Job { std::uint64_t id = 0, seq = 0, t_ns = 0; int ring = 0; bool live = false; std::vector<Wt> waits; std::vector<Rf> refs; std::uint64_t ref_max = 0; };\n"
    "struct Pend { std::uint64_t id = 0; std::vector<Wt> waits; std::vector<std::pair<std::uint64_t, W>> writes; std::vector<Rf> refs; };\n")
SC = r"""#ifndef BC5_LEAN
inline void vr451_ref(std::uint64_t lo, std::uint64_t n, char k, std::uint32_t piece, std::uint32_t dw) { // exp 0451 (tag vr451)
    if (lo == 0 || n == 0 || t_pend.refs.size() >= (1u << 16)) return;
    Rf r;
    r.lo = lo, r.hi = lo + n, r.k = k, r.piece = piece, r.dw = dw;
    t_pend.refs.push_back(r);
}
#endif
"""
sub("// wl451: one piece of BC5's copy (out), beside the guest's words it came from (src; nullptr when the length differs)\n",
    SC + "// wl451: one piece of BC5's copy (out), beside the guest's words it came from (src; nullptr when the length differs)\n")
sub("    const std::uint64_t t = now_ns();\n    for (std::size_t i = 0; i < n;) {\n        const std::uint32_t h = out[i];\n",
    "    const std::uint64_t t = now_ns();\n"
    "#ifndef BC5_LEAN\n"
    "    if (src != nullptr) vr451_ref(reinterpret_cast<std::uint64_t>(src), n * 4u, 'P', k, 0); // exp 0451 (tag vr451): the guest's piece\n"
    "#endif\n"
    "    for (std::size_t i = 0; i < n;) {\n        const std::uint32_t h = out[i];\n")
sub("            if (dst != 0) {\n                if (src != nullptr) {\n",
    "#ifndef BC5_LEAN\n"
    "            { // exp 0451 (tag vr451): the ranges this packet names\n"
    "                const std::uint32_t dw = static_cast<std::uint32_t>(i);\n"
    "                if (dst != 0) vr451_ref(dst, 8, 'L', k, dw);\n"
    "                if ((op == 0x3c && len >= 7) || (op == 0x93 && len >= 9)) vr451_ref(a64(p[2], p[3]), 8, 'L', k, dw);\n"
    "                if ((op == 0x3f || op == 0x33) && len >= 4) vr451_ref(a64(p[1] & ~3u, p[2] & 0xffffu), static_cast<std::uint64_t>(p[3] & 0xfffffu) * 4u, 'I', k, dw);\n"
    "                if (op == 0x50 && len >= 7) {\n"
    "                    const std::uint64_t nb = p[6] & 0x1fffffu;\n"
    "                    vr451_ref(a64(p[2], p[3]), nb, 'D', k, dw), vr451_ref(a64(p[4], p[5]), nb, 'D', k, dw);\n"
    "                }\n"
    "                if (op == 0x11 && len >= 4) vr451_ref(a64(p[2], p[3]), 1, 'B', k, dw);\n"
    "                if (op == 0x26 && len >= 3) vr451_ref(a64(p[1], p[2]), 1, 'X', k, dw);\n"
    "                if (op == 0x76 && len >= 4)\n"
    "                    for (std::size_t j = 2; j + 1 < len; ++j) {\n"
    "                        const std::uint64_t a = p[j] | static_cast<std::uint64_t>(p[j + 1] & 0xffffu) << 32;\n"
    "                        if (a >= 0x100000000ull && (p[j + 1] >> 16) == 0) vr451_ref(a, 1, 'U', k, static_cast<std::uint32_t>(i + j));\n"
    "                    }\n"
    "            }\n"
    "#endif\n"
    "            if (dst != 0) {\n                if (src != nullptr) {\n")
sub("            j.id = p.id, j.seq = seq, j.ring = ring, j.live = true, j.t_ns = now_ns(), j.waits = std::move(p.waits);\n",
    "            j.id = p.id, j.seq = seq, j.ring = ring, j.live = true, j.t_ns = now_ns(), j.waits = std::move(p.waits);\n"
    "            j.refs = std::move(p.refs), j.ref_max = 0; // exp 0451 (tag vr451): sorted by start, with the longest length\n"
    "            std::sort(j.refs.begin(), j.refs.end(), [](const Rf &a, const Rf &b) { return a.lo < b.lo; });\n"
    "            for (const Rf &r : j.refs) j.ref_max = std::max(j.ref_max, r.hi - r.lo);\n")
sub("    if (slot < g_slots.size() && g_slots[slot].live && g_slots[slot].seq == seq) g_slots[slot].live = false, g_slots[slot].waits.clear();\n",
    "    if (slot < g_slots.size() && g_slots[slot].live && g_slots[slot].seq == seq) g_slots[slot].live = false, g_slots[slot].waits.clear(), g_slots[slot].refs.clear();\n")
HIT = r"""#ifndef BC5_LEAN
// exp 0451 (tag vr451): the live jobs (gp451's record) whose packets name a byte of [va, va + size)
extern "C" bool bc5_vr451_hit(std::uint64_t va, std::uint64_t size, char *out, std::size_t cap) {
    out[0] = 0;
    if (size == 0) return false;
    std::size_t o = 0;
    int jobs = 0, live = 0;
    std::lock_guard<std::mutex> lk(gp451::g_mu);
    for (const gp451::Job &j : gp451::g_slots) {
        if (!j.live) continue;
        ++live;
        const std::uint64_t from = va > j.ref_max ? va - j.ref_max : 0;
        auto it = std::lower_bound(j.refs.begin(), j.refs.end(), from, [](const gp451::Rf &r, std::uint64_t a) { return r.lo < a; });
        int n = 0;
        const gp451::Rf *first = nullptr;
        for (; it != j.refs.end() && it->lo < va + size; ++it)
            if (it->hi > va) {
                if (first == nullptr) first = &*it;
                ++n;
            }
        if (n == 0) continue;
        ++jobs;
        if (o + 80 < cap) {
            const int w = std::snprintf(out + o, cap - o, "%s job #%llu (%s%d seq %llu) %d refs, first %c at 0x%llx (piece %u +%u)", jobs == 1 ? " | IN-FLIGHT JOB NAMES THE RANGE:" : ";",
                                        static_cast<unsigned long long>(j.id), j.ring < 0 ? "gfx" : "c", j.ring < 0 ? 0 : j.ring, static_cast<unsigned long long>(j.seq), n, first->k,
                                        static_cast<unsigned long long>(first->lo), first->piece, first->dw);
            if (w > 0) o = std::min(cap - 1, o + static_cast<std::size_t>(w));
        }
    }
    if (jobs == 0 && o + 60 < cap) std::snprintf(out + o, cap - o, " | no direct reference by the %d live jobs", live);
    return jobs != 0;
}
#endif
"""
sub("} // namespace gp451\n", "} // namespace gp451\n" + HIT)
for inc in ("#include <fcntl.h>\n", "#include <algorithm>\n"):
    if inc not in t:
        sub("#include <sys/uio.h>\n", "#include <sys/uio.h>\n" + inc)
open(out, "wb").write(t.encode("utf-8"))
print("vr451b: the module's nohole counters around each VA op made with a job in flight; whether an in-flight job names the range (BC5_0451_VM_PATH)")
