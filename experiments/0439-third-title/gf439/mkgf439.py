#!/usr/bin/env python3
# BC5 exp 0439 (tag gf439, 11-28; the maintainer's first priority, the top session's decisions of 11-28): direct memory
# imported by the GPU's first write, on the SHARED tree (live unit b479b513), EAGER off. The decisions are in
# include/bc5/gf439.hpp (unit-tested, gf439_test.cpp); the code is PM1's of 11-26 (priv84/priv113: dt439, pr439's named
# set, pm439), carried over without its census parts, with three changes: detection is armed at the process start, a wide
# descriptor span only arms its view (the second form, "arming": decision (a), a wide span promoting its view at once, was
# withdrawn after x439gf of 11-28, where the first title promoted nine views, +3.6 GiB GTT, with no GPU-first write), and the
# rule is a behaviour word read in BOTH builds (PM1 went through dt412's BC5_GUARD_DESC_TARGETS, a diagnostic word that the
# lean build compiles out).
#   BC5_0439_FIRST_WRITE (on unless "0"):
#     - dt412 imports the buffers a command buffer's user data names (as BC5_GUARD_DESC_TARGETS=1), plus dt439: the image
#       descriptors (T#) in a table a user-data pointer leads to, one table deeper behind a plain level-2 pointer, and the
#       strict test (a range must lie in one guest view; a T# with absurd sizes is data, not a descriptor);
#     - the colour/depth hint of the shared tree is unchanged and also names its direct-memory targets;
#     - a named range under 64 MiB is imported; one of 64 MiB or more imports nothing and arms its view (BC5_0439_GF_WIDE,
#       on unless "0"; with "0" it is only counted);
#     - detection: soft-dirty cleared at the process start (a static initializer, before the title runs); a thread scans
#       armed views every 0.1 s and the other direct views every 0.5 s; a chunk holding data with no soft-dirty page
#       promotes the run (only a detection promotes);
#     - promotion: every view named or armed so far imported whole, then every view at its first naming;
#     - K1r's read-only zero cover leaves every forced chunk out (exp 0439 k6439, BC5_0439_K1R_FORCED's code);
#     - no soft-dirty: the run is promoted at once, with one line on stderr in both builds.
#   Lines: every promotion (the GPU-first chunk; each view imported whole: the first 32, then every 256th) and the
#   fallback go to stderr in both builds (behaviour). The journal (normal)
#   gets the promotions, the wide spans, and every 10 s the detector's cost (scans, SEEK_DATA calls, pagemap pages, ms).
# Usage: python3 mkgf439.py <bc5LleAgc.cpp>      (edits in place; refuses an anchor that is not found exactly once)
import sys

U = sys.argv[1]
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag gf439)' not in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:90], s.count(a))
    s = s.replace(a, b)


rep('#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR',
    '#include "bc5/env_rule.hpp" // exp 0419 (build W): BC5_DIAG_ENV, BC5_FIXED_ENV, BC5_LEAN_OR\n'
    '#include "bc5/gf439.hpp" // exp 0439 (tag gf439): the first-write rule\'s decisions')

# ---- K1r: forced chunks never under the read-only cover (k6439's code, on with the rule) ----
rep('\t\tfor (const auto& p: pieces) {\n\t\t\twant.push_back({p.va, p.size, 0, id});\n\t\t\tn++;\n\t\t\tbytes += p.size;\n\t\t}',
    r'''		static const bool k6_forced = [] { // exp 0439 (tag gf439, k6439's code): forced chunks never under the cover
			const char* f = std::getenv("BC5_0439_FIRST_WRITE");
			const char* e = std::getenv("BC5_0439_K1R_FORCED");
			return !(f != nullptr && f[0] == '0' && f[1] == 0) || (e != nullptr && e[0] == '1' && e[1] == 0);
		}();
		for (const auto& p: pieces) {
			if (k6_forced && !S.forced.empty()) { // split the piece around forced chunks (pieces lie on chunk bounds of the view)
				uint64_t run_va = p.va, run_sz = 0;
				for (uint64_t va = p.va; va < p.va + p.size; va += kDChunk) {
					const uint64_t c   = (v.off + (va - v.va)) & ~(kDChunk - 1);
					const uint64_t len = std::min<uint64_t>(kDChunk, p.va + p.size - va);
					if (S.forced.count(c) != 0) {
						if (run_sz != 0) { want.push_back({run_va, run_sz, 0, id}); n++; bytes += run_sz; }
						run_va = va + len;
						run_sz = 0;
					} else {
						run_sz += len;
					}
				}
				if (run_sz != 0) { want.push_back({run_va, run_sz, 0, id}); n++; bytes += run_sz; }
				continue;
			}
			want.push_back({p.va, p.size, 0, id});
			n++;
			bytes += p.size;
		}''')

# ---- the rule's code, at namespace scope after direct_force and the views ----
BLOCK = r'''// ---- exp 0439 (tag gf439): direct memory imported by the GPU's first write (see mkgf439.py, bc5/gf439.hpp) ----
static bool gf439_word(const char* name) {
	const char* e = std::getenv(name);
	return !(e != nullptr && e[0] == '0' && e[1] == 0);
}
static bool gf439_on() { static const bool v = gf439_word("BC5_0439_FIRST_WRITE"); return v; }
static bool gf439_wide_on() { static const bool v = gf439_word("BC5_0439_GF_WIDE"); return v; }
// 11-29 (tag sd439, the A/B of the per-frame cost): BC5_0439_GF_NOCLEAR=1 (off unless "1") leaves soft-dirty uncleared: no
// detector, the run promoted only by the timer; BC5_0439_GF_PROMOTE_AT=<s> (0: off) asks the promotion at that journal time,
// with or without the detector (g_gf_force: the detector's own store cannot undo it)
static bool gf439_noclear() {
	static const bool v = [] { const char* e = std::getenv("BC5_0439_GF_NOCLEAR"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
	return v;
}
static double gf439_promote_at() {
	static const double v = [] { const char* e = std::getenv("BC5_0439_GF_PROMOTE_AT"); return e != nullptr ? std::atof(e) : 0.0; }();
	return v;
}
static std::atomic<bool> g_gf_force {false};
// soft-dirty, cleared at the process start (before the title runs): 1 usable, 0 not, -1 not tried
static int g_gf_sd = -1;
static volatile uint64_t g_gf_probe[1024];
static const bool g_gf_armed = [] {
	if (!gf439_on()) return false;
	if (gf439_noclear()) { // sd439: the clear skipped
		g_gf_sd = 2;
		return true;
	}
	bool ok = false;
	if (FILE* c = std::fopen("/proc/self/clear_refs", "w")) {
		std::fputs("4", c);
		std::fclose(c);
		const uint64_t pva = reinterpret_cast<uint64_t>(&g_gf_probe[512]) & ~0xfffull;
		*reinterpret_cast<volatile uint64_t*>(pva) = 1; // a CPU write after the clear: its page must read soft-dirty
		if (const int pm = open("/proc/self/pagemap", O_RDONLY | O_CLOEXEC); pm >= 0) {
			uint64_t ent = 0;
			ok = pread(pm, &ent, 8, static_cast<off_t>((pva / 4096u) * 8u)) == 8 && ((ent >> 55u) & 1u) != 0;
			close(pm);
		}
	}
	g_gf_sd = ok ? 1 : 0;
	return true;
}();
static std::atomic<int>                   g_gf_state {0}; // bc5::gf439::State: 0 armed, 1 asked, 2 promoted
static std::mutex                         g_gf_mu;
static std::unordered_map<uint64_t, char> g_gf_named;    // chunks (va >> 21) a job has named
static std::unordered_map<uint64_t, char> g_gf_promoted; // views (va) imported whole
static std::unordered_map<uint64_t, char> g_gf_armed_views; // views (va) a wide span armed: scanned every 0.1 s
static std::atomic<uint64_t>              g_gf_bytes {0}, g_gf_views {0}, g_gf_wide {0}, g_gf_wide_counted {0};
static bc5::gf439::State gf439_state() { return static_cast<bc5::gf439::State>(g_gf_state.load()); }
// 11-29 (tag sl439): the view holding va. With the list sorted (direct_views sets `sorted` when the views are in address
// order and do not overlap) a binary search finds the one view a linear walk would; otherwise the walk as before.
// BC5_0439_GF_SORTED (on unless "0") picks the search, for the A/B of the per-frame cost (the second title has about
// 26,000 views, and dt412/dt439 asked these walks for every named descriptor of every submission).
static bool gf439_sorted_on() { static const bool v = gf439_word("BC5_0439_GF_SORTED"); return v; }
static const DView* gf439_find(const DViews& d, uint64_t va) { // bc5::gf439::find_view, unit-tested against the walk
	const auto it = bc5::gf439::find_view(d.v.begin(), d.v.end(), va, d.sorted && gf439_sorted_on());
	return it != d.v.end() ? &*it : nullptr;
}
// the guest view of direct memory holding va: {va, size}, or {0, 0}
static std::pair<uint64_t, uint64_t> gf439_view_of(uint64_t va) {
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0 || S.kind != 0) continue;
		const auto vsp_S = direct_views(S);
		if (const DView* v = gf439_find(*vsp_S, va)) return {v->va, v->size};
	}
	return {0, 0};
}
// on the submit thread: a view imported whole, once
static uint64_t gf439_promote_view(uint64_t va, const char* why) {
	const auto [vva, vsz] = gf439_view_of(va);
	if (vsz == 0) return 0;
	{
		std::lock_guard lk(g_gf_mu);
		if (!g_gf_promoted.emplace(vva, 0).second) return 0;
	}
	const uint64_t got = direct_force(vva, vva + vsz);
	g_gf_bytes += got;
	const uint64_t nv = ++g_gf_views;
	if (nv <= 32 || (nv & 0xffu) == 0) // every promotion visible in both builds (the first 32 views each, then every 256th)
		std::fprintf(stderr, "[bc5] exp 0439 (tag gf439): t %.3f s: view 0x%" PRIx64 "+0x%" PRIx64 " imported whole (%s): +%.1f MiB; %" PRIu64 " views, %.1f MiB so far\n", timing_now(), vva, vsz,
		             why, static_cast<double>(got) / 1048576.0, nv, static_cast<double>(g_gf_bytes.load()) / 1048576.0);
	journal("gf439: t %.3f s: view 0x%" PRIx64 "+0x%" PRIx64 " imported whole (%s): +%.1f MiB; %" PRIu64 " views, %.1f MiB so far\n", timing_now(), vva, vsz, why,
	        static_cast<double>(got) / 1048576.0, g_gf_views.load(), static_cast<double>(g_gf_bytes.load()) / 1048576.0);
	return got;
}
static void gf439_note(uint64_t lo, uint64_t hi) {
	std::lock_guard lk(g_gf_mu);
	if (g_gf_named.size() > 2000000) return;
	for (uint64_t c = lo >> 21; c <= (hi - 1) >> 21; c++) g_gf_named.emplace(c, 0);
}
// on the submit thread: a range a job names [lo, hi): import it, promote its view, or count it (bc5::gf439::on_name)
static uint64_t gf439_name(uint64_t lo, uint64_t hi) {
	if (lo == 0 || hi <= lo) return 0;
	switch (bc5::gf439::on_name(hi - lo, gf439_state(), gf439_wide_on())) {
	case bc5::gf439::Name::import: gf439_note(lo, hi); return direct_force(lo, hi);
	case bc5::gf439::Name::arm: { // a wide span imports nothing: its view is scanned every 0.1 s (and promoted with the run)
		const uint64_t w   = g_gf_wide++;
		const uint64_t vva = gf439_view_of(lo).first;
		bool           fresh = false;
		if (vva != 0) {
			std::lock_guard lk(g_gf_mu);
			fresh = g_gf_armed_views.emplace(vva, 0).second;
		}
		if (fresh) journal("gf439: t %.3f s: a wide span 0x%" PRIx64 "+0x%" PRIx64 " arms its view 0x%" PRIx64 " (%" PRIu64 " wide spans)\n", timing_now(), lo, hi - lo, vva, w + 1);
		return 0;
	}
	case bc5::gf439::Name::promote_view:
		if (hi - lo < bc5::gf439::kWide) gf439_note(lo, hi);
		return gf439_promote_view(lo, hi - lo >= bc5::gf439::kWide ? "a wide span after the promotion" : "named after the promotion");
	case bc5::gf439::Name::count_only: g_gf_wide_counted++; return 0;
	}
	return 0;
}
// the detector thread: a chunk holding data with no soft-dirty page was written by the GPU first
static void gf439_detect() {
	pthread_setname_np(pthread_self(), "bc5-gf439");
	const int pm = open("/proc/self/pagemap", O_RDONLY | O_CLOEXEC);
	std::unordered_map<uint64_t, char> has; // (fd << 48) ^ file chunk -> 1: holds data (looked at no more)
	auto key = [](int fd, uint64_t c) { return (static_cast<uint64_t>(fd) << 48u) ^ c; };
	std::vector<uint64_t> pe(512);
	uint64_t scans = 0, seeks = 0, pages = 0, ns = 0, tick = 0;
	double   last = timing_now();
	std::unordered_map<uint64_t, char> armed; // a copy of the armed views, taken each tick
	while (gf439_state() == bc5::gf439::State::armed) {
		std::this_thread::sleep_for(std::chrono::milliseconds(bc5::gf439::kArmedMs));
		const uint64_t t0 = SoftCp::now_ns();
		{
			std::lock_guard lk(g_gf_mu);
			armed = g_gf_armed_views;
		}
		const bool full = bc5::gf439::scanned_at(tick, false);
		tick++;
		if (!full && armed.empty()) continue;
		bool found = false;
		for (auto& S: g_d) {
			const int fd = dstate_fd(S);
			if (fd < 0 || S.kind != 0 || found) continue;
			for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v) {
				if (!bc5::gf439::scanned_at(tick - 1, armed.count(v.va) != 0)) continue; // armed views every 0.1 s, the rest every 0.5 s
				for (uint64_t c = v.off & ~(kDChunk - 1); c < v.off + v.size && !found; c += kDChunk) {
					if (has.count(key(fd, c)) != 0) continue;
					seeks++;
					const off_t d = lseek(fd, static_cast<off_t>(c), SEEK_DATA);
					if (d < 0 || static_cast<uint64_t>(d) >= c + kDChunk) continue; // no data yet
					has.emplace(key(fd, c), 1);
					const uint64_t lo = std::max<uint64_t>(c, v.off), hi = std::min<uint64_t>(c + kDChunk, v.off + v.size);
					const uint64_t va = v.va + (lo - v.off), np = (hi - lo) / 4096u;
					bool           dirty = false, read_ok = false;
					if (pm >= 0 && np != 0 && np <= 512 && pread(pm, pe.data(), np * 8, static_cast<off_t>((va / 4096u) * 8u)) == static_cast<ssize_t>(np * 8)) {
						read_ok = true;
						pages += np;
						for (uint64_t k = 0; k < np && !dirty; k++) dirty = ((pe[k] >> 55u) & 1u) != 0;
					}
					if (read_ok && bc5::gf439::gpu_first(true, dirty)) {
						journal("gf439: t %.3f s: GPU-FIRST chunk 0x%" PRIx64 " (view 0x%" PRIx64 "+0x%" PRIx64 "): the run is promoted at the next submit\n", timing_now(), va, v.va, v.size);
						std::fprintf(stderr, "[bc5] exp 0439 (tag gf439): t %.3f s: GPU-first chunk 0x%" PRIx64 " (view 0x%" PRIx64 "+0x%" PRIx64 ", %s): the run is promoted\n", timing_now(), va, v.va, v.size,
						             armed.count(v.va) != 0 ? "armed by a wide span" : "named");
						found = true;
					}
				}
				if (found) break;
			}
		}
		ns += SoftCp::now_ns() - t0;
		scans++;
		g_gf_state.store(static_cast<int>(bc5::gf439::after_scan(gf439_state(), found || g_gf_force.load(), true))); // sd439: the timer's ask stands
		if (timing_now() - last >= 10.0 || found) {
			last = timing_now();
			journal("gf439 detector: t %.0f s: %" PRIu64 " scans, %" PRIu64 " SEEK_DATA calls, %" PRIu64 " pagemap pages, %.1f ms in all (%.2f ms a scan); %zu chunks hold data\n", last, scans,
			        seeks, pages, static_cast<double>(ns) / 1e6, scans != 0 ? static_cast<double>(ns) / 1e6 / static_cast<double>(scans) : 0.0, has.size());
		}
	}
	if (pm >= 0) close(pm);
}
// on the submit thread, at each dt412 pass: start the detector once; carry out an asked promotion
static void gf439_pass() {
	(void)g_gf_armed; // the static initializer above cleared soft-dirty at the process start
	static std::once_flag once;
	std::call_once(once, [] {
		if (gf439_promote_at() > 0) { // sd439: the promotion asked at a fixed time
			std::thread([] {
				pthread_setname_np(pthread_self(), "bc5-gf439t");
				while (timing_now() < gf439_promote_at()) std::this_thread::sleep_for(std::chrono::milliseconds(50));
				g_gf_force.store(true);
				int e = static_cast<int>(bc5::gf439::State::armed);
				g_gf_state.compare_exchange_strong(e, static_cast<int>(bc5::gf439::State::asked));
				std::fprintf(stderr, "[bc5] exp 0439 (tag gf439, sd439): t %.3f s: the promotion asked by BC5_0439_GF_PROMOTE_AT=%.1f (state was %d)\n", timing_now(), gf439_promote_at(), e);
				journal("gf439 (sd439): t %.3f s: the promotion asked by BC5_0439_GF_PROMOTE_AT=%.1f (state was %d)\n", timing_now(), gf439_promote_at(), e);
			}).detach();
		}
		if (g_gf_sd == 2) {
			std::fprintf(stderr, "[bc5] exp 0439 (tag gf439, sd439): soft-dirty NOT cleared (BC5_0439_GF_NOCLEAR=1): no detector; promoted only by BC5_0439_GF_PROMOTE_AT (%.1f s)\n", gf439_promote_at());
			journal("gf439 (sd439): soft-dirty not cleared (BC5_0439_GF_NOCLEAR=1): no detector; promotion at %.1f s\n", gf439_promote_at());
			return;
		}
		if (g_gf_sd != 1) {
			std::fprintf(stderr, "[bc5] exp 0439 (tag gf439): the soft-dirty bit is not usable here: every named view is imported whole (as EAGER)\n");
			journal("gf439: PROMOTION AT ONCE: soft-dirty not usable (probe %d)\n", g_gf_sd);
			g_gf_state.store(static_cast<int>(bc5::gf439::after_scan(bc5::gf439::State::armed, false, false)));
			return;
		}
		std::thread(gf439_detect).detach();
	});
	if (gf439_state() != bc5::gf439::State::asked) return;
	std::vector<uint64_t> named;
	{
		std::lock_guard lk(g_gf_mu);
		for (const auto& kv: g_gf_named) named.push_back(kv.first << 21);
		for (const auto& kv: g_gf_armed_views) named.push_back(kv.first); // the armed views go with the run
	}
	g_gf_state.store(static_cast<int>(bc5::gf439::State::promoted));
	const double t0 = timing_now();
	for (const uint64_t va: named) gf439_promote_view(va, "the run's promotion");
	std::fprintf(stderr, "[bc5] exp 0439 (tag gf439): t %.3f s: the GPU wrote first: %" PRIu64 " named views imported whole, %.1f MiB\n", t0, g_gf_views.load(),
	             static_cast<double>(g_gf_bytes.load()) / 1048576.0);
	journal("gf439: PROMOTED at %.3f s: %" PRIu64 " views imported whole, %.1f MiB (%.2f s); wide spans so far %" PRIu64 "\n", t0, g_gf_views.load(),
	        static_cast<double>(g_gf_bytes.load()) / 1048576.0, timing_now() - t0, g_gf_wide.load());
}
// the shared colour/depth hint's direct-memory target: named (its window is imported by the hint itself, unchanged)
static void gf439_hint(uint64_t lo, uint64_t hi) {
	if (!gf439_on() || lo == 0 || hi <= lo) return;
	gf439_note(lo, hi);
	if (gf439_state() == bc5::gf439::State::promoted) gf439_promote_view(lo, "a colour/depth target after the promotion");
}
// dt439's parts for dt412 (exp 0439, 11-26; see mkdt439.py): T# image descriptors, the strict test, a view read
// Field layout: Mesa src/amd/registers/gfx10-rsrc.json (commit 0866ae70): WORD1 BASE_ADDRESS_HI 7:0, FORMAT 28:20, WIDTH_LO
// 31:30; WORD2 WIDTH_HI 11:0, HEIGHT 27:14; WORD3 BASE_LEVEL 15:12, LAST_LEVEL 19:16, TYPE 31:28; WORD4 DEPTH 12:0; WORD0
// BASE_ADDRESS (address bits 39:8). TYPE 8-15 are the image types (gfx6.json of the same commit). Bytes per texel: from
// the GFX10_FORMAT enum's names (compressed and unknown formats 16, an upper bound). The span: the sum over the mip
// levels of w x h x depth x bytes, x2 for tiling padding, rounded up to 64 KiB, cut at 256 MiB.
static const uint8_t kGfBpp[] = {16,1,1,1,1,1,1,2,2,2,2,2,2,2,2,2,2,2,2,2,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,4,8,8,8,8,8,8,8,8,8,8,12,12,12,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,1,2,4,16,4,2,2,2,2,1,1,1,4,4,4,4,4,5,5,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,1,1,2,2,4,4,16,16,4,4,4,4,8,8,4,4,6,6,10,10,16,16,16,16,16,16,16,16};
template <typename F> static void gf439_tsharps(const uint32_t* w, uint32_t n, F&& found) {
	for (uint32_t k = 0; k + 8 <= n; k++) {
		const uint32_t type = w[k + 3] >> 28u, fmt = (w[k + 1] >> 20u) & 0x1ffu;
		if (type < 8 || w[k] == 0 || fmt == 0 || fmt >= sizeof(kGfBpp)) continue;
		const uint64_t base = (static_cast<uint64_t>(w[k]) << 8u) | (static_cast<uint64_t>(w[k + 1] & 0xffu) << 40u);
		const uint32_t wd   = ((w[k + 1] >> 30u) | ((w[k + 2] & 0xfffu) << 2u)) + 1u;
		const uint32_t ht   = ((w[k + 2] >> 14u) & 0x3fffu) + 1u;
		const uint32_t dp   = (type == 10 || type == 12 || type == 13 || type == 15) ? (w[k + 4] & 0x1fffu) + 1u : 1u;
		const uint32_t ll   = (w[k + 3] >> 16u) & 0xfu;
		if (wd > 16384 || ht > 16384 || dp > 8192) continue; // not a real image descriptor (dt439's strict test)
		uint64_t bytes = 0;
		for (uint32_t l = 0; l <= ll && l < 16; l++) {
			const uint64_t lw = wd >> l ? wd >> l : 1, lh = ht >> l ? ht >> l : 1;
			bytes += lw * lh * dp * kGfBpp[fmt];
		}
		bytes = ((bytes * 2u) + 0xffffu) & ~0xffffull;
		if (bytes > (256ull << 20u)) bytes = 256ull << 20u;
		found(k, base, bytes);
		k += 7;
	}
}
// dt439's strict test: a pointer lies under a guest view; a span lies in ONE guest view
static bool gf439_strict_ok(uint64_t a, uint64_t bytes) {
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0) continue;
		const auto vsp_S = direct_views(S);
		if (const DView* v = gf439_find(*vsp_S, a)) return bytes == 0 || a + bytes <= v->va + v->size; // sl439
	}
	return false;
}
// a table inside a guest view, read through the view (a chunk just imported is GPU-mapped only at the next sync)
static bool gf439_view_read(uint64_t a, uint32_t dws, std::vector<uint32_t>& out) {
	const uint64_t lo = a, hi = a + static_cast<uint64_t>(dws) * 4u;
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0) continue;
		const auto   vsp_S = direct_views(S);
		const DView* v     = nullptr;
		if (vsp_S->sorted && gf439_sorted_on()) { // sl439: the one view holding lo; the table must end inside it
			v = gf439_find(*vsp_S, lo);
			if (v != nullptr && hi > v->va + v->size) v = nullptr;
		} else { // unsorted (views may overlap): the first view holding the whole table, as before
			for (const auto& w: vsp_S->v)
				if (lo >= w.va && hi <= w.va + w.size) { v = &w; break; }
		}
		if (v != nullptr) {
			const auto* t = reinterpret_cast<const volatile uint32_t*>(a);
			out.resize(dws);
			for (uint32_t k = 0; k < dws; k++) out[k] = t[k];
			return true;
		}
	}
	return false;
}

'''
rep('// Render targets and depth buffers are written by the GPU and mostly never touched by the CPU',
    BLOCK + '// Render targets and depth buffers are written by the GPU and mostly never touched by the CPU')

# ---- the hint names its direct target ----
rep('\t\t\t\tconst uint64_t asked = direct_force(dlo, lo + window);\n',
    '\t\t\t\tconst uint64_t asked = direct_force(dlo, lo + window);\n\t\t\t\tgf439_hint(dlo, lo + window); // exp 0439 (tag gf439)\n')

# ---- dt412_pass: the rule's mode, take() through gf439_name, dt439's tables ----
rep('static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n\tconst int mode = dt412::mode();\n\tif (mode == 0 || ib == nullptr || n == 0 || !g_dev) return;\n',
    'static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n'
    '\tconst bool fw   = gf439_on(); // exp 0439 (tag gf439): the first-write rule imports by descriptor, in both builds\n'
    '\tconst int  mode = fw ? 1 : dt412::mode();\n'
    '\tif (mode == 0 || ib == nullptr || n == 0 || !g_dev) return;\n'
    '\tif (fw) gf439_pass(); // exp 0439 (tag gf439)\n')
rep('\t\tconst uint64_t asked = mode == 1 ? direct_force(lo, hi) : dt412_missing(lo, hi);\n',
    '\t\tconst uint64_t asked = fw ? gf439_name(lo, hi) : (mode == 1 ? direct_force(lo, hi) : dt412_missing(lo, hi)); // exp 0439 (tag gf439)\n')
rep('\t\t    dt412::block(tab.data(), dt412::kTableDws, [&](uint32_t k, uint64_t a2, uint64_t bytes2, bool) { take(a2, bytes2, 2, k); });\n',
    r'''		    if (!fw) {
			    dt412::block(tab.data(), dt412::kTableDws, [&](uint32_t k, uint64_t a2, uint64_t bytes2, bool) { take(a2, bytes2, 2, k); });
			    return;
		    }
		    const std::vector<uint32_t> t1 = tab; // exp 0439 (tag gf439, dt439's tables): tab is reused below
		    gf439_tsharps(t1.data(), static_cast<uint32_t>(t1.size()), [&](uint32_t k, uint64_t b, uint64_t bytes) {
			    if (gf439_strict_ok(b, bytes)) take(b, bytes, 2, k);
		    });
		    dt412::block(t1.data(), dt412::kTableDws, [&](uint32_t k, uint64_t a2, uint64_t bytes2, bool plain2) {
			    if (!gf439_strict_ok(a2, bytes2)) return;
			    take(a2, bytes2, 2, k);
			    if ((!plain2 && bytes2 != 0) || (a2 & 3u) != 0) return; // one table deeper behind an entry with no known span
			    std::vector<uint32_t> t2;
			    if (!read(a2, dt412::kTableDws, t2) && !gf439_view_read(a2, dt412::kTableDws, t2)) return;
			    uint64_t sum2 = 0xcbf29ce484222325ull;
			    for (uint32_t w: t2) sum2 = (sum2 ^ w) * 0x100000001b3ull;
			    if (tables.fresh(a2, sum2, now)) return;
			    tables_read++;
			    dt412::block(t2.data(), dt412::kTableDws, [&](uint32_t k3, uint64_t a3, uint64_t bytes3, bool) { if (gf439_strict_ok(a3, bytes3)) take(a3, bytes3, 3, k3); });
		    });
''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkgf439: patched', U)
