#!/usr/bin/env python3
# BC5 exp 0439 (tag dt439, 11-26 night, the top session's order after exp 0446's decode of acb #71): dt412 one level deeper.
# ZT21 (priv67, EAGER off, dt412 on) passed 3.5 s and faulted at 6.3 s: the 833-dword start-up acb wrote at 0x504c939000,
# in a chunk never imported. exp 0446's decode: each dispatch's COMPUTE_USER_DATA_0/1 table (level 1) holds at dword 4 a
# pointer 0x8000000000 (level 2) whose chunk dt412 imported without reading inside it; all 7 K1 addresses on record lie
# in one 2 MiB chunk, 0x504c800000-0x504c9fffff.
#   BC5_0439_DT_DEPTH=3 (default off; needs BC5_GUARD_DESC_TARGETS=1): at a level-2 PLAIN pointer (a pair whose second
#     dword has bits 31:8 zero, 4-byte aligned, GPU-mapped) its table is read too, kTableDws = 64 dwords (16 V#
#     descriptors or 32 pointers), and every pair in it goes to take() as level 3. A pair is a pointer or a descriptor by
#     dt412's own rule (dt412::pair: address bits 39:32 in the second dword's low byte must be non-zero; bits 31:8 zero
#     is a plain pointer, else a V# whose stride * num_records is its span, cut at 256 MiB). take() imports only chunks
#     under a guest view and not yet imported (direct_force), so a data word read as a pointer costs an import, not a
#     fault. A level-3 table is read again only when its contents changed (dt412's hash), at most 1 s apart.
#   BC5_0439_DT_LOG=1: each level-2 table read (with DT_DEPTH or not) is journalled once per distinct contents, up to 32
#     tables: its first 64 dwords, and every aligned 64-bit value in it that falls in 0x5000000000-0x50d5400000 (the
#     "anon" view of the third title). Normal and lean alike (the lines go to the journal; lean has none).
# Usage: python3 mkdt439.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag dt439)' not in s and '(tag dt412)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


rep("#include <sys/syscall.h>  // experiment 0379: SYS_gettid\n",
    "#include <sys/syscall.h>  // experiment 0379: SYS_gettid\n#include <sys/uio.h>      // exp 0439 (tag dt439 gw): process_vm_readv\n#include <sys/mman.h>     // exp 0439 (tag dt439 gw): mincore\n")
rep("static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n",
    r'''// exp 0439 (tag dt439): BC5_0439_DT_DEPTH=3 follows level-2 plain pointers one table deeper; BC5_0439_DT_LOG=1 logs tables
static int dt439_depth() {
	static const int v = [] {
		const char* e = std::getenv("BC5_0439_DT_DEPTH");
		const int   d = (e != nullptr && e[0] == '3' && e[1] == 0) ? 3 : 2;
		if (d == 3) std::fprintf(stderr, "[bc5] exp 0439 (tag dt439): dt412 follows pointers to depth 3 (64 dwords a table)\n");
		return d;
	}();
	return v;
}
static bool dt439_log() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_DT_LOG");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
// exp 0439 (tag dt439 images, 11-26 after ZT25): BC5_0439_DT_IMAGES=1: 8-dword image descriptors (T#) in a table a
// user-data pointer leads to. ZT25: the 833-dword acb's tables carry 504c7d00 c1600000 0086c0ef 91b8x924 00000000 00700080
// 0 0 (base 0x504c7d0000, 960x540, format 22 = 32_FLOAT, mips 0-8), and every K1 lay 1.2-1.4 MiB above that base.
// Field layout: Mesa src/amd/registers/gfx10-rsrc.json (commit 0866ae70, 2026-09-30): WORD1 BASE_ADDRESS_HI 7:0, FORMAT 28:20,
// WIDTH_LO 31:30; WORD2 WIDTH_HI 11:0, HEIGHT 27:14; WORD3 BASE_LEVEL 15:12, LAST_LEVEL 19:16, TYPE 31:28; WORD4 DEPTH 12:0;
// WORD0 BASE_ADDRESS (address bits 39:8; ac_descriptors.c packs va >> 8 and BASE_ADDRESS_HI va >> 40). TYPE values 8-15
// are the image types (SQ_RSRC_IMG_1D .. 2D_MSAA_ARRAY, gfx6.json of the same commit). Bytes per texel: from the
// GFX10_FORMAT enum's names (the sum of the channel widths; compressed and unknown formats 16, an upper bound).
// The span: the sum over mip levels BASE..LAST of w x h x depth x bytes, x2 for tiling padding, rounded up to 64 KiB, cut at
// 256 MiB. A data word read as a T# costs an import (only chunks under a view, not yet imported), never a fault.
static const uint8_t kDt439Bpp[] = {16,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,8,8,8,8,8,8,8,8,8,8,12,12,12,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,1,2,4,16,4,2,2,2,2,1,1,1,4,4,4,4,4,5,5,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,1,1,2,2,4,4,16,16,4,4,4,4,8,8,4,4,6,6,10,10,16,16,16,16,16,16,16,16};
static bool dt439_images() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_DT_IMAGES");
		const bool  on = e != nullptr && e[0] == '1' && e[1] == 0;
		if (on) std::fprintf(stderr, "[bc5] exp 0439 (tag dt439): dt412 imports image descriptors (T#) in user-data tables\n");
		return on;
	}();
	return v;
}
// found(position, base, bytes, w, h, d, fmt, levels) for every plausible T# in the block
template <typename F> static void dt439_tsharps(const uint32_t* w, uint32_t n, F&& found) {
	for (uint32_t k = 0; k + 8 <= n; k++) {
		const uint32_t type = w[k + 3] >> 28u, fmt = (w[k + 1] >> 20u) & 0x1ffu;
		if (type < 8 || w[k] == 0 || fmt == 0 || fmt >= sizeof(kDt439Bpp)) continue;
		const uint64_t base = (static_cast<uint64_t>(w[k]) << 8u) | (static_cast<uint64_t>(w[k + 1] & 0xffu) << 40u);
		const uint32_t wd   = ((w[k + 1] >> 30u) | ((w[k + 2] & 0xfffu) << 2u)) + 1u;
		const uint32_t ht   = ((w[k + 2] >> 14u) & 0x3fffu) + 1u;
		const uint32_t dp   = (type == 10 || type == 12 || type == 13 || type == 15) ? (w[k + 4] & 0x1fffu) + 1u : 1u;
		const uint32_t bl   = (w[k + 3] >> 12u) & 0xfu, ll = (w[k + 3] >> 16u) & 0xfu;
		uint64_t       bytes = 0;
		for (uint32_t l = 0; l <= ll && l < 16; l++) {
			const uint64_t lw = wd >> l ? wd >> l : 1, lh = ht >> l ? ht >> l : 1;
			bytes += lw * lh * dp * kDt439Bpp[fmt];
		}
		(void)bl; // the span from level 0: a view of higher levels still lies in the same allocation
		bytes = ((bytes * 2u) + 0xffffu) & ~0xffffull;
		if (bytes > (256ull << 20u)) bytes = 256ull << 20u;
		found(k, base, bytes, wd, ht, dp, fmt, ll + 1u);
		k += 7;
	}
}
static void dt439_log_table(const char* kind, uint32_t n, int level, uint64_t a, const std::vector<uint32_t>& tab);
// 11-26 (the top session's conditions for the log-only run): the false-hit filter, bytes per reason, the scan's set, EAGER's
// mappings. Reasons: 1 level-1 (user data), 2 level-2 V#/pointer (dt412's pair rule), 3 level-3 (dt439 depth), 4 T# image.
static thread_local int        t_dt439_reason = 0;
static std::atomic<uint64_t>   g_dt439_bytes[5] = {}, g_dt439_named[5] = {}, g_dt439_rej {0};
static bool dt439_under_view(uint64_t a) {
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0) continue;
		const auto views_p = direct_views(S);
		for (const auto& v: views_p->v)
			if (a >= v.va && a < v.va + v.size) return true;
	}
	return false;
}
// exp 0439 (tag pr439, 11-26, the maintainer's rule: the emulator decides at run time; promotion-design.md): the named set
// of rule 1 as 2 MiB chunks with the time each was first named (no import here: log-only), and the views promoted so far
static std::mutex                         g_pr_mu;
static std::unordered_map<uint64_t, double> g_pr_named; // va >> 21 -> first named
static void pr439_name(uint64_t lo, uint64_t hi) {
	if (lo == 0 || hi <= lo || hi - lo > (256ull << 20u)) return;
	const double t = timing_now();
	std::lock_guard lk(g_pr_mu);
	if (g_pr_named.size() > 2000000) return;
	for (uint64_t c = lo >> 21; c <= (hi - 1) >> 21; c++) g_pr_named.emplace(c, t);
}
// exp 0439 (tag ac439, 11-26 after PM1, the top session's order): the two candidate rules for a capped wide span, accounted
// without importing: (b') the wide range is imported as its capped range: its chunks covered from the time it is named;
// (b) a wide span in a view promotes that view: the whole view covered from then on
static std::unordered_map<uint64_t, double> g_pr_wide;       // va >> 21 -> first named by a wide span
static std::unordered_map<uint64_t, double> g_pr_wide_views; // view va -> first named by a wide span in it
static std::unordered_map<uint64_t, uint64_t> g_pr_wide_vsz; // view va -> size
static std::unordered_map<uint64_t, double>   g_view_seen;   // view va -> first seen by the sampler (BC5 keeps no map time per view)
static void pr439_wide(uint64_t lo, uint64_t hi) {
	if (lo == 0 || hi <= lo) return;
	const double t = timing_now();
	uint64_t vva = 0, vsz = 0, voff = 0;
	int vfd = -1;
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0) continue;
		for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v)
			if (lo >= v.va && lo < v.va + v.size) { vva = v.va; vsz = v.size; voff = v.off; vfd = dstate_fd(S); break; }
		if (vsz != 0) break;
	}
	std::lock_guard lk(g_pr_mu);
	if (g_pr_wide.size() < 4000000)
		for (uint64_t c = lo >> 21; c <= (hi - 1) >> 21; c++) g_pr_wide.emplace(c, t);
	if (vsz != 0 && g_pr_wide_views.emplace(vva, t).second) {
		g_pr_wide_vsz[vva] = vsz;
		// the separating fact (the top session's question after AC2: the first title's b0 is 12 GB): how much of the view
		// already holds file data (given by the CPU or by-data imports) when the span is named; the span's own chunks too
		uint64_t vdata = 0, vchunks = 0, sdata = 0, schunks = 0;
		if (vfd >= 0)
			for (uint64_t c = voff & ~(kDChunk - 1); c < voff + vsz; c += kDChunk) {
				const off_t d = lseek(vfd, static_cast<off_t>(c), SEEK_DATA);
				const bool  has = d >= 0 && static_cast<uint64_t>(d) < c + kDChunk;
				vchunks++;
				vdata += has ? 1 : 0;
				const uint64_t cva = vva + (c > voff ? c - voff : 0);
				if (cva + kDChunk > lo && cva < hi) { schunks++; sdata += has ? 1 : 0; }
			}
		// pages of the span's range the CPU wrote in the current epoch (soft-dirty since the sampler's last clear)
		uint64_t dirty = 0, npg = 0;
		{
			static const int pmf = open("/proc/self/pagemap", O_RDONLY | O_CLOEXEC);
			const uint64_t a0 = std::max<uint64_t>(lo & ~0xfffull, vva), a1 = std::min<uint64_t>(hi, vva + vsz);
			std::vector<uint64_t> pe(512);
			for (uint64_t a = a0; pmf >= 0 && a < a1; a += 512u * 4096u) {
				const uint64_t np = std::min<uint64_t>(512, (a1 - a + 4095u) / 4096u);
				if (pread(pmf, pe.data(), np * 8, static_cast<off_t>((a / 4096u) * 8u)) != static_cast<ssize_t>(np * 8)) break;
				for (uint64_t k = 0; k < np; k++) dirty += (pe[k] >> 55u) & 1u;
				npg += np;
			}
		}
		double age = -1;
		if (auto it = g_view_seen.find(vva); it != g_view_seen.end()) age = t - it->second; // g_pr_mu is held here (pr439_wide)
		journal("ac439: t %.3f s: rule b/b0 would promote view 0x%" PRIx64 "+0x%" PRIx64 " (a wide span 0x%" PRIx64 "+0x%" PRIx64 " named in it): view data %.0f of %.0f MiB, span range data %.0f of %.0f MiB, view first seen %.3f s before (-1: not yet), span pages CPU-written this epoch %" PRIu64 " of %" PRIu64 "\n",
		        t, vva, vsz, lo, hi - lo, vdata * 2.0, vchunks * 2.0, sdata * 2.0, schunks * 2.0, age, dirty, npg);
	}
}
static void dt439_set_note(const char* kind, uint32_t n, int reason, uint64_t lo, uint64_t hi);
// BC5_0439_DT_SET=<file>: every range the scan names (named, whether imported already or not), once per (range, reason)
static void dt439_set_note(const char* kind, uint32_t n, int reason, uint64_t lo, uint64_t hi) {
	static const char* path = std::getenv("BC5_0439_DT_SET");
	if (path == nullptr || path[0] == 0) return;
	static std::mutex mu;
	static FILE* f = nullptr;
	static std::unordered_map<uint64_t, char> seen;
	std::lock_guard lk(mu);
	if (f == nullptr) {
		f = std::fopen(path, "w");
		if (f == nullptr) return;
		std::fprintf(f, "# t kind dwords reason lo hi (reasons: 1 user data, 2 level-2 V#/pointer, 3 level 3, 4 T# image)\n");
	}
	const uint64_t key = lo ^ (hi * 0x9e3779b97f4a7c15ull) ^ static_cast<uint64_t>(reason);
	if (seen.size() > 200000 || !seen.emplace(key, 0).second) return;
	std::fprintf(f, "%.3f %s %u %d 0x%" PRIx64 " 0x%" PRIx64 "\n", timing_now(), kind, n, reason, lo, hi);
	std::fflush(f);
}
// BC5_0439_DT_MAPS=<file>: at the first scan after 120 s, every GPU mapping (va, size, readonly, shared) and every view
static void dt439_maps_once() {
	static const char* path = std::getenv("BC5_0439_DT_MAPS");
	static std::atomic<bool> done {false};
	if (path == nullptr || path[0] == 0 || done.load() || timing_now() < 120.0 || !g_dev) return;
	if (done.exchange(true)) return;
	if (FILE* f = std::fopen(path, "w")) {
		std::fprintf(f, "# t %.3f s: views: name va size lazy eager\n", timing_now());
		for (auto& S: g_d) {
			if (dstate_fd(S) < 0) continue;
			for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v) std::fprintf(f, "view %s 0x%" PRIx64 " 0x%" PRIx64 " %d %d\n", v.name.c_str(), v.va, v.size, v.lazy ? 1 : 0, v.eager ? 1 : 0);
		}
		std::fprintf(f, "# GPU mappings: va size readonly shared\n");
		for (const auto& m: g_dev->mappings()) std::fprintf(f, "map 0x%" PRIx64 " 0x%" PRIx64 " %d %d\n", static_cast<uint64_t>(m.va), static_cast<uint64_t>(m.size), m.readonly ? 1 : 0, m.shared ? 1 : 0);
		std::fclose(f);
		journal("dt439 maps: t %.3f s: the GPU mappings and views written to %s\n", timing_now(), path);
	}
}
// 11-26 (after ZL1, the top session's go): BC5_0439_DT_STRICT=1, validity checks before a range counts (in the set, the
// reasons and an import alike): a range must lie inside ONE guest view (base and end), and a T# must be a plausible image:
// WIDTH and HEIGHT at most 16384, DEPTH at most 8192, LAST_LEVEL at most 14 (fields as cited above, gfx10-rsrc.json
// 0866ae70; the limits are this rule's, TODO(verify) against the hardware's own maximums). A plain pointer (no span) must
// lie under a view. Rejections are counted per reason.
static std::atomic<uint64_t> g_dt439_strict_rej[5] = {};
static bool dt439_strict() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_DT_STRICT");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static bool dt439_in_one_view(uint64_t lo, uint64_t hi) {
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0) continue;
		for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v)
			if (lo >= v.va && lo < v.va + v.size) return hi <= v.va + v.size;
	}
	return false;
}
// true: the range may count
static bool dt439_strict_ok(int reason, uint64_t a, uint64_t bytes) {
	if (!dt439_strict()) return true;
	const bool ok = bytes == 0 ? dt439_under_view(a) : dt439_in_one_view(a, a + bytes);
	if (!ok) g_dt439_strict_rej[reason >= 0 && reason < 5 ? reason : 0]++;
	return ok;
}
// 11-26 (the top session's method, v2 after ZL2): BC5_0439_DT_GW=<file>: the pages the GPU writes that the CPU did not,
// found without a fault. ZL2: under EAGER the host touches every chunk from the CPU at start-up, so "never written by the
// CPU" is never true by chunk. Now: at the baseline (BC5_0439_DT_GW_AT seconds, default 1.0, after the host's set-up) the
// process's soft-dirty bits are cleared (/proc/self/clear_refs "4"; Linux Documentation/admin-guide/mm/soft-dirty.rst)
// and every page of every view that holds file data (SEEK_DATA) is hashed; at 2, 5, 10, 30, 60 and 120 s each page that is
// NOT soft-dirty (pagemap bit 55) and whose hash changed was written by the GPU (a GPU write through the imported buffer
// does not touch the CPU's page tables). Runs of such pages are written once, with the first sample each appeared in.
// Limits (in the file's header): GPU writes before the baseline, a GPU write of the same bytes, and a GPU write to a page
// the CPU also wrote after the baseline are invisible. A thread of its own; diagnostics only.
static int dt439_gw_softdirty_ok = -1; // -1 not tested, 0 no, 1 yes
static std::atomic<bool> g_dt439_baseline_done {false}; // exp 0439 (tag ac439)
// 11-26 (zla2G1): the page is read with process_vm_readv on our own pid, so a page the CPU may not read (a GPU-only
// guest mapping) gives an error (hash 1) instead of a fault on this thread inside the emulator's exception handling
static uint64_t dt439_hash_page(const volatile uint64_t* w) {
	uint64_t     buf[512];
	struct iovec l {buf, sizeof buf}, r {const_cast<uint64_t*>(reinterpret_cast<const volatile uint64_t*>(w)), sizeof buf};
	if (process_vm_readv(getpid(), &l, 1, &r, 1, 0) != static_cast<ssize_t>(sizeof buf)) return 1;
	uint64_t h = 0xcbf29ce484222325ull;
	for (int k = 0; k < 512; k++) h = (h ^ buf[k]) * 0x100000001b3ull;
	return h;
}
static void dt439_gw_thread(std::string path) {
	pthread_setname_np(pthread_self(), "bc5-dt439-gw");
	double at = 1.0;
	if (const char* e = std::getenv("BC5_0439_DT_GW_AT"); e != nullptr && *e != 0) at = std::atof(e);
	// exp 0439 (tag ac439): BC5_0439_DT_GW_SYNC=1: the baseline is taken at once, while dt412's first pass (the first
	// submit) waits for it, so no GPU job has run yet: the judgement covers the start (the title's start is held ~2 s)
	const bool sync = [] { const char* e = std::getenv("BC5_0439_DT_GW_SYNC"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
	if (!sync)
		while (timing_now() < at) std::this_thread::sleep_for(std::chrono::milliseconds(20));
	FILE* f = std::fopen(path.c_str(), "w");
	if (f == nullptr) { g_dt439_baseline_done.store(true); return; }
	const int pm = open("/proc/self/pagemap", O_RDONLY | O_CLOEXEC);
	// the baseline: clear, then a CPU probe write must set its bit
	if (FILE* c = std::fopen("/proc/self/clear_refs", "w")) {
		std::fputs("4", c);
		std::fclose(c);
		static volatile uint64_t probe[1024];
		const uint64_t pva = (reinterpret_cast<uint64_t>(&probe[512])) & ~0xfffull;
		*reinterpret_cast<volatile uint64_t*>(pva) = 1;
		uint64_t ent = 0;
		if (pm < 0 || pread(pm, &ent, 8, static_cast<off_t>((pva / 4096u) * 8u)) != 8) ent = 0;
		dt439_gw_softdirty_ok = ((ent >> 55u) & 1u) != 0 ? 1 : 0;
	} else {
		dt439_gw_softdirty_ok = 0;
	}
	struct Pg { uint64_t va; uint64_t h; int fd; uint64_t off; }; // v7.1: the backing page (memfd, offset)
	std::vector<Pg> pages;
	std::vector<std::pair<std::string, std::pair<uint64_t, uint64_t>>> vlist;
	const double tb0 = timing_now();
	// 11-26 (zla1G1: the first title's baseline did not finish in 150 s): each file page once (views that alias a file range are
	// hashed through the first one), and a time budget (BC5_0439_DT_GW_BUDGET seconds, default 20) after which the
	// baseline stops and says so in the file's header
	double budget = 20.0;
	if (const char* e = std::getenv("BC5_0439_DT_GW_BUDGET"); e != nullptr && *e != 0) budget = std::atof(e);
	bool     truncated = false;
	uint64_t aliased   = 0, nonres = 0;
	for (auto& S: g_d) {
		const int fd = dstate_fd(S);
		if (fd < 0 || truncated) continue;
		std::unordered_map<uint64_t, char> done_off;
		const auto views_p = direct_views(S);
		for (const auto& v: views_p->v) {
			if (truncated) break;
			vlist.push_back({v.name, {v.va, v.size}});
			{ std::lock_guard lk(g_pr_mu); g_view_seen.emplace(v.va, tb0); }
			const uint64_t vend = v.off + v.size;
			for (uint64_t off = v.off; off < vend;) { // the file's data runs under the view (SEEK_DATA / SEEK_HOLE)
				const off_t d = lseek(fd, static_cast<off_t>(off), SEEK_DATA);
				if (d < 0 || static_cast<uint64_t>(d) >= vend) break;
				off_t h = lseek(fd, d, SEEK_HOLE);
				if (h < 0) h = static_cast<off_t>(vend);
				const uint64_t a = static_cast<uint64_t>(d) & ~0xfffull, b = std::min<uint64_t>(static_cast<uint64_t>(h), vend);
				// 11-26 (zla2G1: still no baseline in 150 s): only RESIDENT pages (mincore); a GPU-mapped import is pinned, so
				// a page that is not resident cannot be one the GPU writes, and reading it would swap it in
				std::vector<unsigned char> res;
				for (uint64_t o = a; o < b; o += 4096u) {
					const uint64_t va = v.va + (o - v.off);
					if (((o - a) & ((1u << 21) - 1)) == 0) { // the residency of the next 2 MiB
						const uint64_t len = std::min<uint64_t>(1u << 21, b - o);
						res.assign((len + 4095u) / 4096u, 0);
						if (mincore(reinterpret_cast<void*>(va), len, res.data()) != 0) res.assign(res.size(), 0);
						if (timing_now() - tb0 > budget) { truncated = true; break; }
					}
					if ((res[((o - a) >> 12) & 511u] & 1u) == 0) { nonres++; continue; }
					if (!done_off.emplace(o, 0).second) { aliased++; continue; }
					pages.push_back({va, dt439_hash_page(reinterpret_cast<const volatile uint64_t*>(va)), fd, o});
				}
				if (truncated) break;
				off = b > off ? b : off + 4096u;
				if (timing_now() - tb0 > budget) { truncated = true; break; }
			}
		}
	}
	std::fprintf(f, "# exp 0439 dt439 gw v2: baseline at %.3f s (%.2f s), %zu pages with file data hashed in %zu views (%" PRIu64 " aliased, %" PRIu64 " not resident: skipped)%s; soft-dirty probe %s\n", tb0, timing_now() - tb0,
	             pages.size(), vlist.size(), aliased, nonres, truncated ? "; BASELINE TRUNCATED by the time budget (later views not watched)" : "", dt439_gw_softdirty_ok == 1 ? "ok" : "FAILED (unusable)");
	std::fprintf(f, "# limits: GPU writes before the baseline, a GPU write of the same bytes (or of zeros into a virgin page), and a GPU write to a page the CPU also wrote after the baseline are invisible; v5: chunks that held no data at the previous pass and hold some now, by soft-dirty: gpu-first or cpu-first\n");
	std::fprintf(f, "# lines: t gpu va_first va_end (a run of pages the GPU wrote, first seen at sample t)\n");
	std::fflush(f);
	journal("dt439 gw: baseline at %.3f s: %zu pages hashed (%.2f s)\n", tb0, pages.size(), timing_now() - tb0);
	g_dt439_baseline_done.store(true); // exp 0439 (tag ac439): the first submit may go on
	// v6 (11-26, after ZL5): chunks (2 MiB of guest VA) whose data pages are all zero at the baseline: under EAGER the
	// import zero-fills, so these are the chunks an EAGER-off start would find with no data; a GPU write into one, by no
	// CPU write, is the EAGER-off fault class (lines "t zgpu chunk_va", once per chunk)
	uint64_t zero_h;
	{
		static const uint64_t zp[512] = {};
		zero_h = dt439_hash_page(zp);
	}
	std::unordered_map<uint64_t, char> zchunk; // va >> 21 -> 1 all zero so far, 0 not
	for (const Pg& g: pages) {
		auto it = zchunk.find(g.va >> 21);
		if (it == zchunk.end()) zchunk[g.va >> 21] = g.h == zero_h ? 1 : 0;
		else if (g.h != zero_h) it->second = 0;
	}
	uint64_t n_zc = 0;
	for (const auto& kv: zchunk) n_zc += kv.second;
	std::fprintf(f, "# v6: %" PRIu64 " chunks of %zu with data are all zero at the baseline\n", n_zc, zchunk.size());
	std::unordered_map<uint64_t, char> zreported;
	// exp 0439 (tag v7, 11-26 after AC1): BC5_0439_DT_GW_EPOCH=1: per-pass epochs (soft-dirty read, then cleared again) and
	// pages added when they first hold data (AC1's baseline at the first submit saw 24,390 pages and nothing later)
	const bool v7_epoch = [] { const char* e = std::getenv("BC5_0439_DT_GW_EPOCH"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
	std::unordered_map<uint64_t, char> known;
	std::unordered_map<uint64_t, char> eager_seen; // exp 0439 (tag ac439): eager-named views already journalled
	if (v7_epoch) {
		known.reserve(pages.size() * 2);
		for (const Pg& g: pages) known.emplace((static_cast<uint64_t>(g.fd) << 48u) ^ g.off, 0); // v7.1: by backing page
		std::fprintf(f, "# v7: per-pass epochs; limits: a CPU and a GPU write to one page within one epoch read as CPU; a GPU write of zeros is invisible; a page that first holds data already GPU-written is reported one pass late\n");
	}
	std::unordered_map<uint64_t, char> seen; // pages already written out (by va)
	std::vector<uint64_t> ent;
	std::unordered_map<uint64_t, char> chunk_state; // v5: per (fd, file chunk): 1 holds data, 0 none (as of the last pass)
	for (auto& S: g_d) { // the baseline's chunk states
		const int fd = dstate_fd(S);
		if (fd < 0) continue;
		for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v)
			for (uint64_t c = v.off & ~(kDChunk - 1); c < v.off + v.size; c += kDChunk) {
				const off_t d = lseek(fd, static_cast<off_t>(c), SEEK_DATA);
				chunk_state[(static_cast<uint64_t>(fd) << 48u) ^ c] = (d >= 0 && static_cast<uint64_t>(d) < c + kDChunk) ? 1 : 0;
			}
	}
	std::unordered_map<uint64_t, double> pr_views; // exp 0439 (tag pr439): view va -> would-be promotion time
	uint64_t n_outside = 0;
	uint64_t n_unc_r1 = 0, n_unc_bp = 0, n_unc_b = 0, n_unc_b0 = 0; // exp 0439 (tag ac439)
	for (const double ts: {2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0, 50.0, 60.0, 90.0, 120.0}) {
		while (timing_now() < ts) std::this_thread::sleep_for(std::chrono::milliseconds(100));
		const double t0 = timing_now();
		uint64_t n_cpu = 0, n_gpu = 0, n_new = 0, n_zg = 0, n_zgc = 0;
		// v7.1 (11-26, after the top session's alias question on v7d/v7e): direct memory mapped at more than one VA is written
		// by the CPU through one mapping and read through another; soft-dirty is per mapping, so a page counts as CPU-written
		// when the bit is set at ANY VA that maps its (memfd, offset). The index: every page offset two live views share.
		std::unordered_map<uint64_t, std::vector<uint64_t>> alias;
		bool alias_trunc = false;
		uint64_t n_alias_dirty = 0, n_add_trunc = 0;
		if (v7_epoch) {
			struct Iv { uint64_t lo, hi, va; };
			for (auto& S: g_d) {
				const int fd = dstate_fd(S);
				if (fd < 0) continue;
				const auto vp = direct_views(S);
				std::vector<Iv> iv;
				for (const auto& v: vp->v) if (v.size != 0) iv.push_back({v.off, v.off + v.size, v.va});
				std::sort(iv.begin(), iv.end(), [](const Iv& x, const Iv& y) { return x.lo < y.lo; });
				for (size_t i = 0; i < iv.size() && !alias_trunc; i++)
					for (size_t j = i + 1; j < iv.size() && iv[j].lo < iv[i].hi && !alias_trunc; j++) {
						const uint64_t hi = std::min(iv[i].hi, iv[j].hi);
						for (uint64_t o = iv[j].lo & ~0xfffull; o < hi; o += 4096u) {
							auto& w = alias[(static_cast<uint64_t>(fd) << 48u) ^ o];
							const uint64_t a1 = iv[i].va + (o - iv[i].lo), a2 = iv[j].va + (o - iv[j].lo);
							if (std::find(w.begin(), w.end(), a1) == w.end()) w.push_back(a1);
							if (std::find(w.begin(), w.end(), a2) == w.end()) w.push_back(a2);
						}
						if (alias.size() > 4000000) alias_trunc = true;
					}
			}
		}
		auto alias_dirty = [&](int afd, uint64_t aoff, uint64_t self_va) { // v7.1: soft-dirty at any other VA of the backing page
			if (alias.empty() || pm < 0) return false;
			const auto ai = alias.find((static_cast<uint64_t>(afd) << 48u) ^ aoff);
			if (ai == alias.end()) return false;
			for (const uint64_t a2: ai->second) {
				if (a2 == self_va) continue;
				uint64_t e2 = 0;
				if (pread(pm, &e2, 8, static_cast<off_t>((a2 / 4096u) * 8u)) == 8 && ((e2 >> 55u) & 1u) != 0) { n_alias_dirty++; return true; }
			}
			return false;
		};
		const double t_idx = timing_now();
		uint64_t run_a = 0, run_b = 0;
		auto flush_run = [&]() {
			if (run_b > run_a) std::fprintf(f, "%.3f gpu 0x%" PRIx64 " 0x%" PRIx64 "\n", t0, run_a, run_b);
			run_a = run_b = 0;
		};
		for (size_t k = 0; k < pages.size();) {
			// soft-dirty bits for a run of up to 512 consecutive pages
			size_t m = 1;
			while (k + m < pages.size() && m < 512 && pages[k + m].va == pages[k].va + m * 4096u) m++;
			ent.assign(m, 0);
			if (pm >= 0 && pread(pm, ent.data(), m * 8, static_cast<off_t>((pages[k].va / 4096u) * 8u)) != static_cast<ssize_t>(m * 8)) ent.assign(m, 0);
			for (size_t j = 0; j < m; j++) {
				Pg& g = pages[k + j];
				if (((ent[j] >> 55u) & 1u) != 0 || (v7_epoch && alias_dirty(g.fd, g.off, g.va))) {
					n_cpu++;
					if (v7_epoch) { // exp 0439 (tag v7): a CPU write this epoch: its current bytes are the page's new baseline
						g.h = dt439_hash_page(reinterpret_cast<const volatile uint64_t*>(g.va));
						if (g.h != zero_h) if (auto zc = zchunk.find(g.va >> 21); zc != zchunk.end()) zc->second = 0;
					}
					continue;
				}
				const uint64_t h_now = dt439_hash_page(reinterpret_cast<const volatile uint64_t*>(g.va));
				if (h_now == g.h) continue;
				if (h_now == 1) continue; // v7.1: unreadable now (its VA unmapped): not a GPU write (dt439_hash_page's failure value)
				if (v7_epoch) g.h = h_now;
				n_gpu++;
				if (auto zc = zchunk.find(g.va >> 21); zc != zchunk.end() && zc->second == 1) {
					n_zg++;
					if (zreported.emplace(g.va >> 21, 0).second) {
						n_zgc++;
						std::fprintf(f, "%.3f zgpu 0x%" PRIx64 "\n", t0, (g.va >> 21) << 21);
						// exp 0439 (tag pr439): named in time -> its view would be promoted (first time); not named and the view
						// not promoted yet -> "GPU-first write outside the named set before promotion" (the list that must be empty)
						double tn = -1;
						{
							std::lock_guard lk(g_pr_mu);
							if (auto it = g_pr_named.find(g.va >> 21); it != g_pr_named.end()) tn = it->second;
						}
						const DView* vw = nullptr;
						std::shared_ptr<const DViews> vw_hold; // keeps vw's snapshot alive (11-26: V1 crashed on a freed one)
						for (auto& S2: g_d) {
							if (dstate_fd(S2) < 0) continue;
							vw_hold = direct_views(S2);
							for (const auto& v: vw_hold->v)
								if (g.va >= v.va && g.va < v.va + v.size) { vw = &v; break; }
							if (vw != nullptr) break;
						}
						const uint64_t vkey = vw != nullptr ? vw->va : 0;
						// BC5_0439_PR_RUN=1 (11-26, the top session's yes): per run, not per view: after the first detection
						// in any view every view counts as promoted (per view failed: 45 chunks at the level load, 5 s before
						// that view's own first named GPU-first write, ZP1)
						static const bool pr_run = [] { const char* e = std::getenv("BC5_0439_PR_RUN"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
						const bool promoted = pr_views.count(vkey) != 0 || (pr_run && !pr_views.empty());
						if (tn >= 0 && tn <= t0) {
							if (!promoted) {
								pr_views[vkey] = t0;
								journal("pr439: t %.3f s: WOULD PROMOTE view \"%s\" 0x%" PRIx64 "+0x%" PRIx64 ": GPU-first chunk 0x%" PRIx64 " (named at %.3f s)\n", t0, vw != nullptr ? vw->name.c_str() : "?",
								        vkey, vw != nullptr ? vw->size : 0, (g.va >> 21) << 21, tn);
								std::fprintf(f, "%.3f promote 0x%" PRIx64 " 0x%" PRIx64 " %s\n", t0, vkey, vw != nullptr ? vw->size : 0, vw != nullptr ? vw->name.c_str() : "?");
							}
						} else if (!promoted) {
							n_outside++;
							journal("pr439: t %.3f s: GPU-first write OUTSIDE the named set before promotion: chunk 0x%" PRIx64 ", view \"%s\" 0x%" PRIx64 " (%s)\n", t0, (g.va >> 21) << 21,
							        vw != nullptr ? vw->name.c_str() : "?", vkey, tn >= 0 ? "named only later" : "never named so far");
							std::fprintf(f, "%.3f outside 0x%" PRIx64 " 0x%" PRIx64 "\n", t0, (g.va >> 21) << 21, vkey);
						}
						{ // exp 0439 (tag ac439): per rule, was this GPU-first chunk covered by the time it was first seen?
							//   R1: narrow names only; b': narrow or a wide span's chunks; b: narrow, or its view promoted by a wide span
							double tw = -1, tv = -1;
							{
								std::lock_guard lk(g_pr_mu);
								if (auto it = g_pr_wide.find(g.va >> 21); it != g_pr_wide.end()) tw = it->second;
								if (auto it = g_pr_wide_views.find(vkey); it != g_pr_wide_views.end()) tv = it->second;
							}
							const bool r1 = tn >= 0 && tn <= t0;
							const bool rbp = r1 || (tw >= 0 && tw <= t0);
							const bool rb = r1 || (tv >= 0 && tv <= t0);
							const bool rb0 = tv >= 0 && tv <= t0; // b0: wide-span view promotion only, narrow names left lazy
							if (!rb0) { n_unc_b0++; std::fprintf(f, "%.3f uncov-b0 0x%" PRIx64 "\n", t0, (g.va >> 21) << 21); journal("ac439: t %.3f s: GPU-first chunk 0x%" PRIx64 " NOT covered by rule b0 (wide-span view promotion only)\n", t0, (g.va >> 21) << 21); }
							if (!r1) { n_unc_r1++; std::fprintf(f, "%.3f uncov-R1 0x%" PRIx64 "\n", t0, (g.va >> 21) << 21); }
							if (!rbp) { n_unc_bp++; std::fprintf(f, "%.3f uncov-bp 0x%" PRIx64 "\n", t0, (g.va >> 21) << 21); journal("ac439: t %.3f s: GPU-first chunk 0x%" PRIx64 " NOT covered by rule b' (wide span imported as its range)\n", t0, (g.va >> 21) << 21); }
							if (!rb) { n_unc_b++; std::fprintf(f, "%.3f uncov-b 0x%" PRIx64 "\n", t0, (g.va >> 21) << 21); journal("ac439: t %.3f s: GPU-first chunk 0x%" PRIx64 " NOT covered by rule b (wide span promotes its view)\n", t0, (g.va >> 21) << 21); }
						}
					}
				}
				if (!seen.emplace(g.va, 0).second) continue;

				n_new++;
				if (run_b == g.va) run_b += 4096u;
				else { flush_run(); run_a = g.va; run_b = g.va + 4096u; }
			}
			k += m;
		}
		flush_run();
		if (v7_epoch) { // exp 0439 (tag v7): pages that hold data now and were not watched: CPU-dirty -> their bytes are the
			// baseline; clean and zero -> watched from zero; clean and non-zero -> written by the GPU in this epoch: watched from
			// zero, so the next pass reports it (its first-seen time is one pass late: stated in the file's header)
			uint64_t n_add = 0, n_add_gpu = 0;
			const double t_add0 = timing_now(); // v7.1: the add phase's 15-s budget
			std::vector<uint64_t> pe2(512);
			for (auto& S: g_d) {
				const int fd = dstate_fd(S);
				if (fd < 0) continue;
				for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v) {
					{ std::lock_guard lk(g_pr_mu); g_view_seen.emplace(v.va, t0); }
					if (v.eager && eager_seen.emplace(v.va, 0).second) // for exp 0446: the heap lists' views, against b0's
						journal("ac439: t %.1f s: eager-named view \"%s\" 0x%" PRIx64 "+0x%" PRIx64 "\n", t0, v.name.c_str(), v.va, v.size);
					const uint64_t vend = v.off + v.size;
					for (uint64_t off = v.off; off < vend;) {
						const off_t d = lseek(fd, static_cast<off_t>(off), SEEK_DATA);
						if (d < 0 || static_cast<uint64_t>(d) >= vend) break;
						off_t hh = lseek(fd, d, SEEK_HOLE);
						if (hh < 0) hh = static_cast<off_t>(vend);
						const uint64_t a = static_cast<uint64_t>(d) & ~0xfffull, b = std::min<uint64_t>(static_cast<uint64_t>(hh), vend);
						for (uint64_t o = a; o < b; o += 4096u) {
							const uint64_t va = v.va + (o - v.off);
							if (!known.emplace((static_cast<uint64_t>(fd) << 48u) ^ o, 0).second) continue; // v7.1: by backing page
							if (timing_now() - t_add0 > 15.0) { known.erase((static_cast<uint64_t>(fd) << 48u) ^ o); n_add_trunc++; continue; } // v7.1: a pass budget; the rest next pass
							uint64_t e = 0;
							if (pm < 0 || pread(pm, &e, 8, static_cast<off_t>((va / 4096u) * 8u)) != 8) e = 0;
							const uint64_t hn = dt439_hash_page(reinterpret_cast<const volatile uint64_t*>(va));
							const bool dirty = ((e >> 55u) & 1u) != 0 || alias_dirty(fd, o, va);
							pages.push_back({va, dirty ? hn : zero_h, fd, o});

							auto zc = zchunk.find(va >> 21);
							if (zc == zchunk.end()) zchunk[va >> 21] = (dirty && hn != zero_h) ? 0 : 1;
							else if (dirty && hn != zero_h) zc->second = 0;
							n_add++;
							if (!dirty && hn != zero_h) n_add_gpu++;
						}
						off = b > off ? b : off + 4096u;
					}
				}
			}
			std::sort(pages.begin(), pages.end(), [](const Pg& x, const Pg& y) { return x.va < y.va; });


			journal("v7.1: t %.1f s: %" PRIu64 " pages added (%" PRIu64 " written by the GPU before they were watched, %" PRIu64 " left for the next pass by the 15-s budget); alias index %zu page offsets%s, %" PRIu64 " pages CPU-written only through another VA; phases: index %.2f s, page loop + add %.2f s\n",
			        t0, n_add, n_add_gpu, n_add_trunc, alias.size(), alias_trunc ? " (TRUNCATED at 4M)" : "", n_alias_dirty, t_idx - t0, timing_now() - t_idx);
		}
		// v5 (11-26, after ZL4: v4 read page contents and tripped the memory guard): by 2 MiB file chunk, no page read. A
		// chunk that held no file data at the previous pass (at the baseline for the first) and holds some now is "gpu-first"
		// when none of its pages is soft-dirty, else "cpu-first"; by-data import would hold a cpu-first chunk, an EAGER-off
		// start faults on a gpu-first one. Lines "t gpu-first|cpu-first chunk_va"; per pass the counts and MiB.
		uint64_t n_gfirst = 0, n_cfirst = 0;
		std::vector<std::pair<uint64_t, uint64_t>> v5new; // v7.1: (key, first view's va) of chunks newly holding data
		std::unordered_map<uint64_t, char> v5dirty;
		{
			std::vector<uint64_t> pe(512);
			for (auto& S: g_d) {
				const int fd = dstate_fd(S);
				if (fd < 0) continue;
				for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v) {
					for (uint64_t c = v.off & ~(kDChunk - 1); c < v.off + v.size; c += kDChunk) {
						const uint64_t key = (static_cast<uint64_t>(fd) << 48u) ^ c;
						auto it = chunk_state.find(key);
						if (it == chunk_state.end() || it->second == 1) continue; // unknown at the baseline, or held data before
						if (it->second == 2) { // v7.1: another view of a chunk already found new in this pass: OR its dirty bits in
							const uint64_t lo2 = std::max<uint64_t>(c, v.off), hi2 = std::min<uint64_t>(c + kDChunk, v.off + v.size), va2 = v.va + (lo2 - v.off), np2 = (hi2 - lo2) / 4096u;
							bool d2 = false;
							if (pm >= 0 && np2 != 0 && np2 <= 512 && pread(pm, pe.data(), np2 * 8, static_cast<off_t>((va2 / 4096u) * 8u)) == static_cast<ssize_t>(np2 * 8))
								for (uint64_t k = 0; k < np2 && !d2; k++) d2 = ((pe[k] >> 55u) & 1u) != 0;
							if (d2) v5dirty[key] = 1;
							continue;
						}
						const off_t d = lseek(fd, static_cast<off_t>(c), SEEK_DATA);
						if (d < 0 || static_cast<uint64_t>(d) >= c + kDChunk) continue; // still no data
						it->second = 2; // v7.1: newly holding data in this pass; dirty OR-ed over every view of it below
						const uint64_t lo = std::max<uint64_t>(c, v.off), hi = std::min<uint64_t>(c + kDChunk, v.off + v.size);
						const uint64_t va = v.va + (lo - v.off), np = (hi - lo) / 4096u;
						bool dirty = false;
						if (pm >= 0 && np != 0 && np <= 512 && pread(pm, pe.data(), np * 8, static_cast<off_t>((va / 4096u) * 8u)) == static_cast<ssize_t>(np * 8))
							for (uint64_t k = 0; k < np && !dirty; k++) dirty = ((pe[k] >> 55u) & 1u) != 0;
						v5new.push_back({key, va});
						if (dirty) v5dirty[key] = 1;
					}
				}
			}
		}
		for (const auto& [key, va]: v5new) { // v7.1: judged after every view of the chunk was read
			chunk_state[key] = 1;
			const bool dirty = v5dirty.count(key) != 0;
			(dirty ? n_cfirst : n_gfirst)++;
			std::fprintf(f, "%.3f %s 0x%" PRIx64 "\n", t0, dirty ? "cpu-first" : "gpu-first", va);
		}
		if (v7_epoch) // v7.1: the epoch ends after the v5 check (v7 cleared before it, which voided v5's classes)
			if (FILE* c = std::fopen("/proc/self/clear_refs", "w")) { std::fputs("4", c); std::fclose(c); }
		std::fflush(f);
		{ // exp 0439 (tag ac439): per pass, the bytes each rule would commit by now, and its uncovered GPU-first chunks so far
			uint64_t nar = 0, bp = 0, bv = 0;
			{
				std::lock_guard lk(g_pr_mu);
				nar = g_pr_named.size();
				std::unordered_map<uint64_t, char> u;
				for (const auto& kv: g_pr_named) u.emplace(kv.first, 0);
				for (const auto& kv: g_pr_wide) u.emplace(kv.first, 0);
				bp = u.size();
				for (const auto& kv: g_pr_wide_vsz) bv += kv.second;
			}
			journal("ac439: t %.1f s: commit by now: R1 (narrow) %.0f MiB; b' (wide spans as ranges) %.0f MiB; b (narrow + views a wide span promoted) %.0f + %.0f MiB; uncovered GPU-first chunks so far: R1 %" PRIu64 ", b' %" PRIu64 ", b %" PRIu64 ", b0 %" PRIu64 " (b0 commits the promoted views alone: %.0f MiB)\n",
			        t0, nar * 2.0, bp * 2.0, nar * 2.0, bv / 1048576.0, n_unc_r1, n_unc_bp, n_unc_b, n_unc_b0, bv / 1048576.0);
		}
		journal("dt439 gw: t %.1f s (sample %.0f s, %.2f s): pages CPU-written since the baseline %" PRIu64 ", GPU-written %" PRIu64 " (%" PRIu64 " new); chunks newly holding data: gpu-first %" PRIu64 " (%" PRIu64 " MiB), cpu-first %" PRIu64 "; v6: GPU-written pages in all-zero chunks %" PRIu64 ", new such chunks %" PRIu64 "\n",
		        t0, ts, timing_now() - t0, n_cpu, n_gpu, n_new, n_gfirst, n_gfirst * 2u, n_cfirst, n_zg, n_zgc);
	}
	{ // exp 0439 (tag pr439): the bytes a promotion would commit: every view of direct memory (the GPU-writable bound: BC5
	  // does not record the map call's GPU protection per view; TODO(verify) which views are GPU-writable), and only the
	  // views in which a job named a target (rule 1) by now; per-run and per-view figures
		uint64_t all_b = 0, named_b = 0, pv_b = 0;
		std::vector<std::pair<uint64_t, uint64_t>> vv;
		for (auto& S2: g_d) {
			if (dstate_fd(S2) < 0 || S2.kind != 0) continue;
			for (const auto vsp_S2 = direct_views(S2); const auto& v: vsp_S2->v) vv.push_back({v.va, v.size});
		}
		std::lock_guard lk(g_pr_mu);
		for (const auto& [va, sz]: vv) {
			all_b += sz;
			if (pr_views.count(va) != 0) pv_b += sz;
			bool nm = false;
			for (uint64_t c = va >> 21; c <= (va + sz - 1) >> 21 && !nm; c++) nm = g_pr_named.count(c) != 0;
			if (nm) named_b += sz;
		}
		journal("pr439: commit figures at %.1f s: per-view promotion %.0f MiB; per-run promotion: every direct view %.0f MiB (%zu views), views with a named target %.0f MiB\n", timing_now(),
		        pv_b / 1048576.0, all_b / 1048576.0, vv.size(), named_b / 1048576.0);
	}
	journal("pr439: summary at %.1f s: %zu views would be promoted, %" PRIu64 " GPU-first chunks outside the named set before their view's promotion\n", timing_now(), pr_views.size(), n_outside);
	if (pm >= 0) close(pm);
	std::fclose(f);
}
static void dt439_gw_start() {
	static std::once_flag once;
	std::call_once(once, [] {
		const char* e = std::getenv("BC5_0439_DT_GW");
		if (e == nullptr || e[0] == 0) return;
		std::thread(dt439_gw_thread, std::string(e)).detach();
		const char* sy = std::getenv("BC5_0439_DT_GW_SYNC");
		if (sy != nullptr && sy[0] == '1' && sy[1] == 0) { // exp 0439 (tag ac439): the first submit waits for the baseline (60 s at most)
			const double t0 = timing_now();
			while (!g_dt439_baseline_done.load() && timing_now() - t0 < 60.0) std::this_thread::sleep_for(std::chrono::milliseconds(5));
			journal("dt439 gw: the first submit waited %.2f s for the baseline\n", timing_now() - t0);
		}
	});
}
// a table read through the guest views (the CPU's mapping of guest memory), for a chunk not yet GPU-mapped
static bool dt439_view_read(uint64_t a, uint32_t dws, std::vector<uint32_t>& out) {
	const uint64_t lo = a, hi = a + static_cast<uint64_t>(dws) * 4u;
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0) continue;
		const auto views_p = direct_views(S);
		for (const auto& v: views_p->v) {
			if (lo >= v.va && hi <= v.va + v.size) {
				const auto* t = reinterpret_cast<const volatile uint32_t*>(a);
				out.resize(dws);
				for (uint32_t k = 0; k < dws; k++) out[k] = t[k];
				return true;
			}
		}
	}
	return false;
}
static void dt439_log_table(const char* kind, uint32_t n, int level, uint64_t a, const std::vector<uint32_t>& tab) {
	static std::mutex mu;
	static std::vector<uint64_t> done; // (address ^ contents) already written
	uint64_t sum = 0xcbf29ce484222325ull;
	for (uint32_t w: tab) sum = (sum ^ w) * 0x100000001b3ull;
	std::lock_guard lk(mu);
	if (done.size() >= 96 || std::find(done.begin(), done.end(), a ^ sum) != done.end()) return;
	done.push_back(a ^ sum);
	std::string l, in;
	for (size_t k = 0; k < tab.size() && k < 64; k++) { char b[12]; std::snprintf(b, sizeof b, " %08x", tab[k]); l += b; }
	for (size_t k = 0; k + 1 < tab.size(); k += 2) {
		const uint64_t v = tab[k] | (static_cast<uint64_t>(tab[k + 1]) << 32u);
		if (v >= 0x5000000000ull && v < 0x50d5400000ull) { char b[40]; std::snprintf(b, sizeof b, " [%zu]0x%" PRIx64, k, v); in += b; }
	}
	journal("dt439 table: t %.3f s: %s %u dwords: the level-%d table at 0x%" PRIx64 ":%s\n", timing_now(), kind, n, level, a, l.c_str());
	journal("dt439 table: 0x%" PRIx64 ": 64-bit values in the anon view 0x5000000000-0x50d5400000:%s\n", a, in.empty() ? " none" : in.c_str());
}
static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {
''')
# 11-26 (exp 0446's request after x446n2I's GFX hang): BC5_0439_DI_DUMP=1: at each submit dt412_pass sees (the buffer as the
# title handed it, root only), every DISPATCH_INDIRECT's arguments (dim x, y, z at the SET_BASE base + the packet's
# offset) as they are at submit, with the program address (COMPUTE_PGM_LO/HI); first 64 lines, then every 4096th.
# Needs BC5_GUARD_DESC_TARGETS=1 (dt412_pass runs only then).
rep("\tconst int mode = dt412::mode();\n\tif (mode == 0 || ib == nullptr || n == 0 || !g_dev) return;\n",
    r"""	const int mode = dt412::mode();
	if (mode == 0 || ib == nullptr || n == 0 || !g_dev) return;
	{ // exp 0439 (tag di439): BC5_0439_DI_DUMP=1
		static const bool di = [] { const char* e = std::getenv("BC5_0439_DI_DUMP"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
		if (di) {
			static std::atomic<uint64_t> nl {0};
			uint64_t base = 0, pgm = 0;
			for (uint32_t i = 0; i < n;) {
				const uint32_t h = ib[i], typ = h >> 30u, cnt = (h >> 16u) & 0x3fffu;
				const uint32_t len = typ == 3 ? (cnt == 0x3fffu ? 1u : cnt + 2u) : (typ == 0 ? cnt + 2u : 1u);
				if (len > n - i) break;
				const uint32_t op = (h >> 8u) & 0xffu;
				if (typ == 3 && op == 0x11 && len >= 4 && (ib[i + 1] & 0xfu) == 1) base = (ib[i + 2] & ~7u) | (static_cast<uint64_t>(ib[i + 3] & 0xffffu) << 32u);
				if (typ == 3 && op == 0x76 && len >= 4 && (ib[i + 1] & 0xffffu) == 0x20c) pgm = (static_cast<uint64_t>(ib[i + 2]) << 8u) | (static_cast<uint64_t>(ib[i + 3] & 0xffu) << 40u);
				if (typ == 3 && op == 0x16 && len >= 3) {
					const uint64_t a  = base + ib[i + 1];
					const auto     pm = g_dev->sorted_mappings();
					uint32_t       d[3] = {0, 0, 0};
					const bool     ok = base != 0 && pm != nullptr && covered_sorted(*pm, a, 12);
					if (ok)
						for (int k = 0; k < 3; k++) d[k] = reinterpret_cast<const volatile uint32_t*>(a)[k];
					const uint64_t c = nl++;
					if (c < 64 || (c & 0xfffu) == 0)
						journal("di439: t %.3f s: %s %u dwords: DISPATCH_INDIRECT at %u: args 0x%" PRIx64 " %s %u x %u x %u, program 0x%" PRIx64 " (%" PRIu64 " so far)\n", timing_now(), kind, n, i, a,
						        ok ? "read" : "NOT readable", d[0], d[1], d[2], pgm, c + 1);
				}
				i += len;
			}
		}
	}
""")
rep("\t\t    dt412::block(tab.data(), dt412::kTableDws, [&](uint32_t k, uint64_t a2, uint64_t bytes2, bool) { take(a2, bytes2, 2, k); });\n",
    r'''		    const std::vector<uint32_t> t1 = tab; // exp 0439 (tag dt439): tab is reused below
		    if (dt439_log()) dt439_log_table(kind, n, 2, a, t1); // 11-26 (ZT24): the level-2 table (what a user-data pointer leads to) too
		    if (dt439_images()) // 11-26 (ZT25): the T# image descriptors in the table
			    dt439_tsharps(t1.data(), static_cast<uint32_t>(t1.size()), [&](uint32_t k, uint64_t b, uint64_t bytes, uint32_t wd, uint32_t ht, uint32_t dp, uint32_t fmt, uint32_t lv) {
				    static std::atomic<uint32_t> nt {0};
				    if (!dt439_under_view(b)) { // 11-26 (the top session's false-hit filter): a T# whose base is under no guest view is data
					    g_dt439_rej++;
					    return;
				    }
				    if (dt439_strict() && (wd > 16384 || ht > 16384 || dp > 8192 || lv > 15)) { g_dt439_strict_rej[4]++; return; } // 11-26 (DT_STRICT)
				    if (!dt439_strict_ok(4, b, bytes)) return;
				    if (nt++ < 64) journal("dt439 image: t %.3f s: %s %u dwords: T# at table 0x%" PRIx64 " dword %u: base 0x%" PRIx64 ", %ux%ux%u format %u, %u levels: span 0x%" PRIx64 " (decoded, Mesa gfx10-rsrc.json 0866ae70)\n", now, kind, n, a, k, b, wd, ht, dp, fmt, lv, bytes);
				    t_dt439_reason = 4;
				    take(b, bytes, 2, k);
				    t_dt439_reason = 0;
			    });
		    dt412::block(t1.data(), dt412::kTableDws, [&](uint32_t k, uint64_t a2, uint64_t bytes2, bool plain2) {
			    if (dt439_strict_ok(2, a2, bytes2)) take(a2, bytes2, 2, k); // 11-26 (DT_STRICT)
			    // 11-26 (ZT24): 0x8000000000 at dword 4 is printed "pointer" for bytes 0 but is not dt412's plain pair (a V# form
			    // with no record count): an entry with no known span is read as a table too; a V# with a span is not
			    if ((!plain2 && bytes2 != 0) || (a2 & 3u) != 0 || (dt439_depth() < 3 && !dt439_log())) return;
			    std::vector<uint32_t> t2;
			    // 11-26 (ZT23): the chunk take() just imported is GPU-mapped only at the next mapping sync, so the GPU-mapping
			    // test refused every level-3 read; a table inside a guest view is CPU-mapped and is read through the view
			    if (!read(a2, dt412::kTableDws, t2) && !dt439_view_read(a2, dt412::kTableDws, t2)) {
				    static std::atomic<uint32_t> nr {0};
				    if (nr++ < 16) journal("dt439 table: t %.3f s: %s %u dwords: the level-2 pointer 0x%" PRIx64 " (table dword %u): its table is neither GPU-mapped nor under a guest view: not read\n", now, kind, n, a2, k);
				    return;
			    }
			    if (dt439_log()) dt439_log_table(kind, n, 3, a2, t2);
			    if (dt439_depth() < 3) return;
			    uint64_t sum2 = 0xcbf29ce484222325ull;
			    for (uint32_t w: t2) sum2 = (sum2 ^ w) * 0x100000001b3ull;
			    if (tables.fresh(a2, sum2, now)) return;
			    tables_read++;
			    dt412::block(t2.data(), dt412::kTableDws, [&](uint32_t k3, uint64_t a3, uint64_t bytes3, bool) { if (dt439_strict_ok(3, a3, bytes3)) take(a3, bytes3, 3, k3); });
		    });
''')
# the reasons and the set in dt412's take(); level 3 by its own level, the T# by the thread-local flag
rep("\t\tif (recent.fresh(lo, hi - lo, now)) return;\n",
    "\t\tconst int dt439_r = t_dt439_reason != 0 ? t_dt439_reason : (level >= 1 && level <= 3 ? level : 0); // exp 0439 (tag dt439)\n"
    "\t\tg_dt439_named[dt439_r]++;\n"
    "\t\tdt439_set_note(kind, n, dt439_r, lo, hi);\n"
    "\t\tif (hi - lo < (64ull << 20u)) pr439_name(lo, hi); // exp 0439 (tag pr439): rule 1's descriptors (narrow)\n"
    "\t\telse pr439_wide(lo, hi); // exp 0439 (tag ac439): a capped wide span, for rules b and b'\n"
    "\t\tif (recent.fresh(lo, hi - lo, now)) return;\n")
rep("\t\tacted_bytes += asked;\n",
    "\t\tacted_bytes += asked;\n"
    "\t\tg_dt439_bytes[dt439_r] += asked; // exp 0439 (tag dt439)\n")
rep("\tif (now - last_line >= 60.0) {\n\t\tlast_line = now;\n",
    "\tdt439_maps_once(); // exp 0439 (tag dt439)\n"
    "\tdt439_gw_start(); // exp 0439 (tag dt439 gw)\n"
    "\t{ // exp 0439 (tag dt439): bytes per reason every 10 s\n"
    "\t\tstatic double dt439_last = 0;\n"
    "\t\tif (now - dt439_last >= 10.0) {\n"
    "\t\t\tdt439_last = now;\n"
    "\t\t\tjournal(\"dt439 reasons: t %.0f s: %s MiB (named ranges): user data %.1f (%\" PRIu64 \"), level-2 V#/pointer %.1f (%\" PRIu64 \"), level 3 %.1f (%\" PRIu64 \"), T# image %.1f (%\" PRIu64 \"); T# rejected (base under no view) %\" PRIu64 \"\\n\", now,\n"
    "\t\t\t        mode == 1 ? \"imported\" : \"would import\", g_dt439_bytes[1].load() / 1048576.0, g_dt439_named[1].load(), g_dt439_bytes[2].load() / 1048576.0, g_dt439_named[2].load(),\n"
    "\t\t\t        g_dt439_bytes[3].load() / 1048576.0, g_dt439_named[3].load(), g_dt439_bytes[4].load() / 1048576.0, g_dt439_named[4].load(), g_dt439_rej.load());\n"
    "\t\t\tif (dt439_strict()) journal(\"dt439 strict: t %.0f s: rejected level-2 %\" PRIu64 \", level-3 %\" PRIu64 \", T# %\" PRIu64 \"\\n\", now, g_dt439_strict_rej[2].load(), g_dt439_strict_rej[3].load(), g_dt439_strict_rej[4].load());\n"
    "\t\t}\n"
    "\t}\n"
    "\tif (now - last_line >= 60.0) {\n\t\tlast_line = now;\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkdt439: patched', U)
