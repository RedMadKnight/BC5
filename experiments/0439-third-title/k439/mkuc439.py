#!/usr/bin/env python3
# BC5 exp 0439 (tag uc439, 11-26, the top session's order after exp 0443's two points): label coherence.
# exp 0443 (README 18.4, inferred): a title's RELEASE_MEM with DST_SEL TC_L2 (Mesa src/amd/common/sid.h EOP_DST_SEL_TC_L2
# 1, EOP_DST_SEL_MEM 0, field at bit 16 of dword 2) leaves the label's new value in the GPU's L2; guest memory is mapped
# with no MTYPE flag (direct.cpp map_userptr / map_shared: READABLE|WRITEABLE|EXECUTABLE), i.e. the default type, while
# BC5's own scratch is AMDGPU_VM_MTYPE_UC (direct.cpp, exp 0016's note: a buffer the GPU read and the CPU rewrote is served
# from L2 on the next fetch). A reader that polls memory (another queue's WAIT_REG_MEM, the CPU's soft-CP poll) may then
# see N-1. Two arms, both default off, per run:
#   BC5_0439_LABEL_UC=1: every 2 MiB chunk a submitted job names as a label (RELEASE_MEM / EVENT_WRITE_EOP destination,
#     WRITE_DATA to memory, WAIT_REG_MEM in memory space), decided at submit from the packets themselves (root and pieces),
#     is GPU-mapped with AMDGPU_VM_MTYPE_UC from its next mapping on. A mapping that already exists is NOT remapped (that
#     would tear it under a job in flight): such marks are counted as late. =2: every guest mapping UC (the blunt arm).
#   BC5_0439_REL_DST_MEM=1: in the filter, a RELEASE_MEM that writes data (DATA_SEL != 0) with DST_SEL TC_L2 gets DST_SEL
#     MEM (bits 17:16 of dword 2 cleared), what the kernel's own fences use; counted.
# Which of these matches the console (the title's protection and type bits at its map call for the label page) is not
# settled by this switch: the record says so.
# Usage: python3 mkuc439.py <d2/new> <d2/be>   (after mkp443.py and mkxw439.py)
import os
import sys

NEW, BE = sys.argv[1], sys.argv[2]


def load(p):
    s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    return s.replace('\r\n', '\n'), '\r\n' in s


def save(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))


def rep(s, a, b):
    assert s.count(a) == 1, (a[:90], s.count(a))
    return s.replace(a, b)


# ---- backend header
hp = os.path.join(BE, 'include/bc5/direct.hpp')
hs, hc = load(hp)
assert '(tag uc439)' not in hs and '(tag xw439)' in hs
hs = rep(hs, "    bool fence_signaled(int ring, std::uint64_t seq_no);\n",
         "    bool fence_signaled(int ring, std::uint64_t seq_no);\n"
         "    // exp 0439 (tag uc439): BC5_0439_LABEL_UC: mark the 2 MiB chunk of a label (from its next mapping on it is mapped\n"
         "    // MTYPE_UC); returns true when the chunk is newly marked (the caller counts it late if a mapping already covered it). uc_counts: marks, late, UC maps.\n"
         "    static bool uc_mark(std::uint64_t va);\n"
         "    static void uc_counts(std::uint64_t *marks, std::uint64_t *late, std::uint64_t *uc_maps);\n")
save(hp, hs, hc)

# ---- backend direct.cpp
dp = os.path.join(BE, 'src/direct.cpp')
ds, dc = load(dp)
assert '(tag uc439)' not in ds
UC = r'''// exp 0439 (tag uc439): label chunks mapped MTYPE_UC (see mkuc439.py)
namespace {
int uc439_mode() {
    static const int v = [] {
        const char *e = std::getenv("BC5_0439_LABEL_UC");
        const int m = (e != nullptr && e[0] == '2' && e[1] == 0) ? 2 : ((e != nullptr && e[0] == '1' && e[1] == 0) ? 1 : 0);
        if (m != 0) std::fprintf(stderr, "[bc5] exp 0439 (tag uc439): BC5_0439_LABEL_UC=%d: %s mapped MTYPE_UC\n", m, m == 2 ? "every guest mapping" : "chunks named as labels");
        return m;
    }();
    return v;
}
std::mutex g_uc_mu;
std::set<std::uint64_t> g_uc_chunks; // va >> 21
std::atomic<std::uint64_t> g_uc_marks{0}, g_uc_late{0}, g_uc_maps{0};
// the extra VM flags for a new guest mapping [va, va + size)
std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size) {
    const int m = uc439_mode();
    if (m == 0) return 0;
    bool uc = m == 2;
    if (!uc) {
        std::lock_guard lk(g_uc_mu);
        auto it = g_uc_chunks.lower_bound(va >> 21);
        uc = it != g_uc_chunks.end() && *it <= ((va + size - 1) >> 21);
    }
    if (!uc) return 0;
    g_uc_maps++;
    return AMDGPU_VM_MTYPE_UC;
}
} // namespace
'''
ds = rep(ds, "bool Device::fence_signaled(int ring, std::uint64_t seq_no) { // exp 0439 (tag xw439)\n",
         UC + "bool Device::uc_mark(std::uint64_t va) { // exp 0439 (tag uc439)\n"
         "    if (uc439_mode() != 1) return false;\n"
         "    {\n        std::lock_guard lk(g_uc_mu);\n        if (!g_uc_chunks.insert(va >> 21).second) return false;\n    }\n"
         "    g_uc_marks++;\n    return true;\n}\n"
         "void Device::uc_counts(std::uint64_t *marks, std::uint64_t *late, std::uint64_t *uc_maps) {\n"
         "    *marks = g_uc_marks.load();\n    *late = g_uc_late.load();\n    *uc_maps = g_uc_maps.load();\n}\n"
         "bool Device::fence_signaled(int ring, std::uint64_t seq_no) { // exp 0439 (tag xw439)\n")
# the two guest map paths
ds = rep(ds, "        rc = impl_->va_map(u.bo, 0, size, cpu_va,\n                           AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE);\n",
         "        rc = impl_->va_map(u.bo, 0, size, cpu_va,\n                           AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | uc439_flags(cpu_va, size)); // exp 0439 (tag uc439)\n")
ds = rep(ds, "                                          : AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE);\n",
         "                                          : AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | uc439_flags(gpu_va, size)); // exp 0439 (tag uc439)\n")
ds = rep(ds, "bool Device::map_userptr(std::uint64_t cpu_va, std::uint64_t size, bool readonly) {\n",
         "namespace { std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size); } // exp 0439 (tag uc439): defined below\n"
         "bool Device::map_userptr(std::uint64_t cpu_va, std::uint64_t size, bool readonly) {\n")
if '#include <set>' not in ds:
    ds = '#include <set> // exp 0439 (tag uc439)\n' + ds
save(dp, ds, dc)

# ---- backend policy.cpp: the DST_SEL arm
pp = os.path.join(BE, 'src/policy.cpp')
ps, pc = load(pp)
assert '(tag uc439)' not in ps
ps = rep(ps, "            if ((opcode == kOpReleaseMem || opcode == kOpEventWriteEop) && opt.clear_int_sel &&\n",
         "            if (opcode == kOpReleaseMem && len >= 3) { // exp 0439 (tag uc439): BC5_0439_REL_DST_MEM=1\n"
         "                static const bool dst_mem = [] { const char *e = std::getenv(\"BC5_0439_REL_DST_MEM\"); const bool b = e != nullptr && e[0] == '1' && e[1] == 0; if (b) std::fprintf(stderr, \"[bc5] exp 0439 (tag uc439): RELEASE_MEM data writes DST_SEL MEM instead of TC_L2\\n\"); return b; }();\n"
         "                static std::atomic<std::uint64_t> n_dst{0};\n"
         "                if (dst_mem && ((out[i + 2] >> 29) & 7) != 0 && ((out[i + 2] >> 16) & 3) == 1) {\n"
         "                    out[i + 2] &= ~(3u << 16);\n"
         "                    const std::uint64_t k = n_dst++;\n"
         "                    if ((k & (k - 1)) == 0) std::fprintf(stderr, \"[bc5] exp 0439 (tag uc439): %llu RELEASE_MEM data writes given DST_SEL MEM\\n\", static_cast<unsigned long long>(k + 1));\n"
         "                }\n"
         "            }\n"
         "            if ((opcode == kOpReleaseMem || opcode == kOpEventWriteEop) && opt.clear_int_sel &&\n")
for inc in ('#include <atomic>', '#include <cstdio>', '#include <cstdlib>'):
    if inc not in ps:
        ps = inc + ' // exp 0439 (tag uc439)\n' + ps
save(pp, ps, pc)

# ---- host: mark label chunks at submit (root and pieces), before the mappings are synced
p = os.path.join(NEW, 'bc5LleAgc.cpp')
s, c = load(p)
assert '(tag uc439)' not in s
HOST = r'''// exp 0439 (tag uc439): the label chunks a submit names (see mkuc439.py); every 10 s the counts
static void uc439_pass(const uint32_t* ib, uint32_t n) {
	static const bool on = [] { const char* e = std::getenv("BC5_0439_LABEL_UC"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
	if (!on || ib == nullptr || n == 0 || !g_dev) return;
	const auto pm = g_dev->sorted_mappings();
	std::vector<std::pair<const uint32_t*, uint32_t>> bufs{{ib, n}};
	if (pm != nullptr) {
		const auto cr = bc5::ib_chain::collect(ib, n, [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
		for (const auto& q: cr.pieces)
			if (q.src != ib) bufs.push_back({q.src, q.n});
	}
	static std::atomic<uint64_t> late {0};
	for (const auto& [b, bn]: bufs) {
		for (uint32_t i = 0; i < bn;) {
			const uint32_t h = b[i], typ = h >> 30u, cnt = (h >> 16u) & 0x3fffu;
			const uint32_t len = typ == 3 ? (cnt == 0x3fffu ? 1u : cnt + 2u) : (typ == 0 ? cnt + 2u : 1u);
			if (len > bn - i) break;
			const uint32_t op = (h >> 8u) & 0xffu;
			uint64_t a = 0;
			if (typ == 3 && op == 0x49 && len >= 5) a = (b[i + 3] & ~3u) | (static_cast<uint64_t>(b[i + 4] & 0xffffu) << 32u);
			else if (typ == 3 && op == 0x47 && len >= 4) a = (b[i + 2] & ~3u) | (static_cast<uint64_t>(b[i + 3] & 0xffffu) << 32u);
			else if (typ == 3 && op == 0x37 && len >= 4 && (((b[i + 1] >> 8u) & 0xfu) == 1 || ((b[i + 1] >> 8u) & 0xfu) == 2 || ((b[i + 1] >> 8u) & 0xfu) == 5)) a = (b[i + 2] & ~3u) | (static_cast<uint64_t>(b[i + 3] & 0xffffu) << 32u);
			else if (typ == 3 && (op == 0x3c || op == 0x93) && len >= 6 && ((b[i + 1] >> 4u) & 1u) != 0) a = (b[i + 2] & ~3u) | (static_cast<uint64_t>(b[i + 3] & 0xffffu) << 32u);
			if (a != 0) {
				const bool was_mapped = pm != nullptr && covered_sorted(*pm, a & ~3ull, 4);
				if (bc5::direct::Device::uc_mark(a) && was_mapped) late++; // a newly marked chunk whose mapping predates the mark stays cached (not remapped)
			}
			i += len;
		}
	}
	static std::atomic<uint64_t> last_ns {0};
	const uint64_t now = SoftCp::now_ns();
	uint64_t l = last_ns.load();
	if (now - l > 10'000'000'000ull && last_ns.compare_exchange_strong(l, now)) {
		uint64_t m = 0, lt = 0, um = 0;
		bc5::direct::Device::uc_counts(&m, &lt, &um);
		journal("uc439: t %.0f s: %" PRIu64 " label chunks marked, %" PRIu64 " UC mappings made, %" PRIu64 " newly marked chunks that were already mapped (late: not remapped, stay cached)\n", timing_now(), m, um, late.load());
	}
}
'''
s = rep(s, "static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n", HOST + "static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n")
s = rep(s, "\tdt412_pass(ib, num_dwords, kind); // exp 0412 (tag dt412): before the mappings are synced\n",
        "\tuc439_pass(ib, num_dwords); // exp 0439 (tag uc439): before the mappings are synced\n\tdt412_pass(ib, num_dwords, kind); // exp 0412 (tag dt412): before the mappings are synced\n")
save(p, s, c)
print('mkuc439: patched', hp, dp, pp, p)
