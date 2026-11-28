#!/usr/bin/env python3
# BC5 exp 0439 (tag pm439, 11-26, the top session's conditional word after ZP2): the run-time promotion, LIVE
# (promotion-design.md). BC5_0439_PROMOTE=1 (default off), with BC5_GUARD_DESC_TARGETS=1 (dt412 imports), BC5_0439_DT_IMAGES=1,
# BC5_0439_DT_STRICT=1, BC5_0439_K1R_FORCED=1, EAGER_GPU_WRITE=0:
#   1. named targets imported: dt412's descriptors with a span under 64 MiB (a wider one is only logged: ZL1/ZL3, the capped
#      data words), tg439's colour/depth targets and metadata and every packet operand (direct_force at the submit);
#   2. detection: a thread clears the process's soft-dirty bits at 1.0 s, notes which 2 MiB chunks of every direct view hold
#      file data, and every 0.5 s finds chunks that hold data now and did not before: one with no soft-dirty page was
#      written first by the GPU (only an imported chunk can be: rule 1's). The first one makes the run a "GPU writes first"
#      run (per run, not per view: per view failed in ZP1, 45 chunks at the level load);
#   3. promotion, on the submit thread at its next dt412 pass (the same place dt412 imports, before the mappings sync):
#      every view of direct memory in which a job has named a target is imported whole (direct_force over the view); from
#      then on a view is imported whole when a job first names a target in it.
#   If the soft-dirty probe fails, the run is promoted at once (every named view whole), loudly: "PROMOTION IMPOSSIBLE".
# Normal and lean alike (journal lines are no-ops without a journal). Needs mkdt439.py (pr439's named set) and mktg439.py.
# Usage: python3 mkpm439.py <d2/new>   (after mktg439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pm439)' not in s and '(tag tg439)' in s and '(tag pr439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:90], s.count(a))
    s = s.replace(a, b)


CODE = r'''// exp 0439 (tag pm439): the run-time promotion, live (see mkpm439.py)
static bool pm439_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_PROMOTE");
		const bool  on = e != nullptr && e[0] == '1' && e[1] == 0;
		if (on) std::fprintf(stderr, "[bc5] exp 0439 (tag pm439): run-time promotion ON: named targets imported; the first GPU-first chunk promotes every named view\n");
		return on;
	}();
	return v;
}
static std::atomic<int>      g_pm_state {0}; // 0 not yet, 1 promotion asked (by the detector), 2 promoted
static std::atomic<uint64_t> g_pm_bytes {0}, g_pm_views {0}, g_pm_named_force {0};
static std::mutex            g_pm_mu;
static std::unordered_map<uint64_t, char> g_pm_promoted_views; // view va
// the view of direct memory holding va: {va, size}, or {0, 0}
static std::pair<uint64_t, uint64_t> pm439_view_of(uint64_t va) {
	for (auto& S: g_d) {
		if (dstate_fd(S) < 0 || S.kind != 0) continue;
		for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v)
			if (va >= v.va && va < v.va + v.size) return {v.va, v.size};
	}
	return {0, 0};
}
// on the submit thread: import a whole view once
static void pm439_promote_view(uint64_t va) {
	const auto [vva, vsz] = pm439_view_of(va);
	if (vsz == 0) return;
	{
		std::lock_guard lk(g_pm_mu);
		if (!g_pm_promoted_views.emplace(vva, 0).second) return;
	}
	const uint64_t got = direct_force(vva, vva + vsz);
	g_pm_bytes += got;
	g_pm_views++;
	journal("pm439: t %.3f s: view 0x%" PRIx64 "+0x%" PRIx64 " imported whole (+%.1f MiB; %" PRIu64 " views, %.1f MiB so far)\n", timing_now(), vva, vsz, got / 1048576.0, g_pm_views.load(),
	        g_pm_bytes.load() / 1048576.0);
}
// on the submit thread: a named target: imported (rule 1); after the promotion its whole view
static void pm439_force(uint64_t lo, uint64_t hi) {
	if (!pm439_on() || lo == 0 || hi <= lo) return;
	if (g_pm_state.load() == 2) { pm439_promote_view(lo); return; }
	if (direct_force(lo & ~0xfffull, hi) != 0) g_pm_named_force++;
}
// the detector thread
static void pm439_detect() {
	pthread_setname_np(pthread_self(), "bc5-pm439");
	while (timing_now() < 1.0) std::this_thread::sleep_for(std::chrono::milliseconds(20));
	bool sd_ok = false;
	const int pm = open("/proc/self/pagemap", O_RDONLY | O_CLOEXEC);
	if (FILE* c = std::fopen("/proc/self/clear_refs", "w")) {
		std::fputs("4", c);
		std::fclose(c);
		static volatile uint64_t probe[1024];
		const uint64_t pva = (reinterpret_cast<uint64_t>(&probe[512])) & ~0xfffull;
		*reinterpret_cast<volatile uint64_t*>(pva) = 1;
		uint64_t ent = 0;
		if (pm >= 0 && pread(pm, &ent, 8, static_cast<off_t>((pva / 4096u) * 8u)) == 8) sd_ok = ((ent >> 55u) & 1u) != 0;
	}
	if (!sd_ok) {
		std::fprintf(stderr, "[bc5] exp 0439 (tag pm439): PROMOTION IMPOSSIBLE: the soft-dirty probe failed: every view a job names is imported whole (as EAGER)\n");
		journal("pm439: PROMOTION IMPOSSIBLE at %.3f s: soft-dirty probe failed: promoted at once\n", timing_now());
		g_pm_state.store(1);
		if (pm >= 0) close(pm);
		return;
	}
	std::unordered_map<uint64_t, char> st; // (fd << 48) ^ file chunk -> 1 holds data
	auto key = [](int fd, uint64_t c) { return (static_cast<uint64_t>(fd) << 48u) ^ c; };
	for (auto& S: g_d) {
		const int fd = dstate_fd(S);
		if (fd < 0 || S.kind != 0) continue;
		for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v)
			for (uint64_t c = v.off & ~(kDChunk - 1); c < v.off + v.size; c += kDChunk) {
				const off_t d = lseek(fd, static_cast<off_t>(c), SEEK_DATA);
				st[key(fd, c)] = (d >= 0 && static_cast<uint64_t>(d) < c + kDChunk) ? 1 : 0;
			}
	}
	journal("pm439: detector armed at %.3f s: %zu chunks noted\n", timing_now(), st.size());
	std::vector<uint64_t> pe(512);
	while (g_pm_state.load() == 0) {
		std::this_thread::sleep_for(std::chrono::milliseconds(500));
		for (auto& S: g_d) {
			const int fd = dstate_fd(S);
			if (fd < 0 || S.kind != 0) continue;
			for (const auto vsp_S = direct_views(S); const auto& v: vsp_S->v) {
				for (uint64_t c = v.off & ~(kDChunk - 1); c < v.off + v.size; c += kDChunk) {
					auto it = st.find(key(fd, c));
					if (it != st.end() && it->second != 0) continue;
					const off_t d = lseek(fd, static_cast<off_t>(c), SEEK_DATA);
					if (d < 0 || static_cast<uint64_t>(d) >= c + kDChunk) { if (it == st.end()) st[key(fd, c)] = 0; continue; }
					st[key(fd, c)] = 1;
					if (it == st.end()) continue; // a view mapped after the arming: no "before"
					const uint64_t lo = std::max<uint64_t>(c, v.off), hi = std::min<uint64_t>(c + kDChunk, v.off + v.size);
					const uint64_t va = v.va + (lo - v.off), np = (hi - lo) / 4096u;
					bool dirty = false;
					if (pm >= 0 && np != 0 && np <= 512 && pread(pm, pe.data(), np * 8, static_cast<off_t>((va / 4096u) * 8u)) == static_cast<ssize_t>(np * 8))
						for (uint64_t k = 0; k < np && !dirty; k++) dirty = ((pe[k] >> 55u) & 1u) != 0;
					if (!dirty) {
						journal("pm439: t %.3f s: GPU-FIRST chunk 0x%" PRIx64 " (view 0x%" PRIx64 "+0x%" PRIx64 "): the run is promoted at the next submit\n", timing_now(), va, v.va, v.size);
						std::fprintf(stderr, "[bc5] exp 0439 (tag pm439): t %.3f s: GPU-first chunk 0x%" PRIx64 ": promotion\n", timing_now(), va);
						g_pm_state.store(1);
						break;
					}
				}
				if (g_pm_state.load() != 0) break;
			}
			if (g_pm_state.load() != 0) break;
		}
	}
	if (pm >= 0) close(pm);
}
// on the submit thread, at each dt412 pass: start the detector once; carry out an asked promotion
static void pm439_pass() {
	if (!pm439_on()) return;
	static std::once_flag once;
	std::call_once(once, [] { std::thread(pm439_detect).detach(); });
	if (g_pm_state.load() != 1) return;
	std::vector<uint64_t> named;
	{
		std::lock_guard lk(g_pr_mu);
		for (const auto& kv: g_pr_named) named.push_back(kv.first << 21);
	}
	g_pm_state.store(2);
	const double t0 = timing_now();
	for (const uint64_t va: named) pm439_promote_view(va);
	journal("pm439: PROMOTED at %.3f s: %" PRIu64 " views imported whole, %.1f MiB (%.2f s); named-target imports before: %" PRIu64 "\n", t0, g_pm_views.load(), g_pm_bytes.load() / 1048576.0, timing_now() - t0,
	        g_pm_named_force.load());
}
'''
# the code goes before dt412_pass (after mkdt439's and mktg439's blocks; pr439's named set and direct_force are above)
rep("static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n", CODE + "static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n")
# the pass at the start of each dt412 pass (dt412_pass runs only with BC5_GUARD_DESC_TARGETS set)
rep("\t{ // exp 0439 (tag tg439)\n\t\tconst auto tg_pm = g_dev->sorted_mappings();\n",
    "\tpm439_pass(); // exp 0439 (tag pm439)\n\t{ // exp 0439 (tag tg439)\n\t\tconst auto tg_pm = g_dev->sorted_mappings();\n")
# tg439's targets imported: tg439_note is the one place each is named (before its own file check)
rep("static void tg439_note(const char* cls, const char* kind, uint32_t n, uint64_t lo, uint64_t hi) {\n",
    "static void pm439_force(uint64_t lo, uint64_t hi); // exp 0439 (tag pm439)\n"
    "static void tg439_note(const char* cls, const char* kind, uint32_t n, uint64_t lo, uint64_t hi) {\n"
    "\tpm439_force(lo, hi); // exp 0439 (tag pm439): rule 1, a named target is imported\n")
# tg439 returns early when its file word is unset: let it scan when PROMOTE is on
rep("static void tg439_scan(const uint32_t* ib, uint32_t n, const char* kind, const bc5::direct::MappingIndex* pm) {\n\tstatic const char* path = std::getenv(\"BC5_0439_DT_TGT\");\n\tif (path == nullptr || path[0] == 0 || ib == nullptr || n == 0) return;\n",
    "static bool pm439_on();\nstatic void tg439_scan(const uint32_t* ib, uint32_t n, const char* kind, const bc5::direct::MappingIndex* pm) {\n\tstatic const char* path = std::getenv(\"BC5_0439_DT_TGT\");\n\tif (((path == nullptr || path[0] == 0) && !pm439_on()) || ib == nullptr || n == 0) return;\n")
# dt412's own imports: only spans under 64 MiB when PROMOTE is on; after the promotion, the view whole
rep("\t\tconst uint64_t asked = mode == 1 ? direct_force(lo, hi) : dt412_missing(lo, hi);\n",
    "\t\tconst bool     pm_wide = pm439_on() && hi - lo >= (64ull << 20u); // exp 0439 (tag pm439): a capped span is not imported\n"
    "\t\tif (pm439_on() && !pm_wide && g_pm_state.load() == 2) pm439_promote_view(lo);\n"
    "\t\tconst uint64_t asked = (mode == 1 && !pm_wide) ? direct_force(lo, hi) : dt412_missing(lo, hi);\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpm439: patched', U)
