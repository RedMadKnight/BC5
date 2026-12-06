# BC5 exp 0451 (tags fh451, ft451): u29c's host part, bc5LleAgc.cpp after mkwd451h.py.
# usage: python3 -I mkfh451h.py <src/libs/bc5LleAgc.cpp after mkwd451h.py> <out>
# Why: in u29b fx451 walked a continuation (5 dispatches, every program known, no table unreadable) and the run had no
# rewrite line, as in u28a: flat_aperture_fix (experiment 0190, F249, F908) returned without one. It returns silently
# when BC5's sorted maps do not cover the program's window for the host. covered_sorted treats a mapping that is shared
# (an imported memfd range) and readonly (r-x or r-- guest pages: shader code) as a hole for the host (exp 0412's cv412).
#   ft451 (normal only, always): each program's first decision in direct.log: the window as the host's maps see it
#     (mapped, or not, with the mapping that holds the program: va, size, shared, readonly), its first s_endpgm, the
#     sites found and rewritten, how it was bound.
#   fh451, BC5_0451_FA_HOLE=1 (default off; normal and lean): a candidate fix. When the window is not covered because
#     the program's mapping is such a hole, the window is the rest of that mapping (at most 64 KiB); the pages from the
#     program to its s_endpgm get PROT_READ|PROT_WRITE for the rewrite and their old protection back after it (read from
#     /proc/self/maps). The GPU reads the same memfd pages, so it sees the rewrite. Keyed on the mapping's run-time
#     flags, not on a title.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""	while (n >= 0x400 && !covered_sorted(maps, pgm, static_cast<uint64_t>(n) * 4)) n -= 0x400;
	if (n < 0x400) return;
""", r"""	while (n >= 0x400 && !covered_sorted(maps, pgm, static_cast<uint64_t>(n) * 4)) n -= 0x400;
	// exp 0451 (tags fh451, ft451): see mkfh451h.py
	static const bool fh451 = [] {
		const char* e = std::getenv("BC5_0451_FA_HOLE");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag fh451): BC5_0451_FA_HOLE=1 (the flat-aperture rewrite also in a shared read-only mapping, under a brief PROT_WRITE)\n");
#endif
		return b;
	}();
	bool        fh_prot = false;
	char        fh_win[160];
	std::snprintf(fh_win, sizeof fh_win, "host-mapped window %u dwords", n);
	if (n < 0x400) {
		auto it0 = std::upper_bound(maps.begin(), maps.end(), pgm, [](uint64_t v, const bc5::direct::Mapping& mp) { return v < mp.va; });
		const bc5::direct::Mapping* mm = nullptr;
		if (it0 != maps.begin()) {
			--it0;
			if (pgm < it0->va + it0->size) mm = &*it0;
		}
		if (mm != nullptr)
			std::snprintf(fh_win, sizeof fh_win, "not host-mapped: mapping 0x%llx +0x%llx shared %d readonly %d", static_cast<unsigned long long>(mm->va), static_cast<unsigned long long>(mm->size),
			              mm->shared ? 1 : 0, mm->readonly ? 1 : 0);
		else
			std::snprintf(fh_win, sizeof fh_win, "not host-mapped: in no mapping");
		if (fh451 && mm != nullptr && cv412::hole(mm->shared, mm->readonly)) {
			const uint64_t left = (mm->va + mm->size - pgm) / 4;
			n = static_cast<uint32_t>(left < 0x10000 / 4 ? left : 0x10000 / 4);
			fh_prot = n >= 8;
		}
		if (!fh_prot) {
#ifndef BC5_LEAN
			static std::set<uint64_t> told;
			if (told.insert(pgm).second) journal("ft451: program 0x%" PRIx64 " via %s: %s; not rewritten\n", pgm, via, fh_win);
#endif
			return;
		}
	}
""")
sub("""	uint32_t sites = 0, brevs = 0;
	for (uint32_t k = 0; k + 2 < end; k++) {
""", r"""	uint32_t sites = 0, brevs = 0;
	uintptr_t fh_lo = 0, fh_hi = 0;
	int       fh_old = -1;
	if (fh_prot) { // exp 0451 (tag fh451): write access for the rewrite, the old protection kept
		fh_lo = static_cast<uintptr_t>(pgm) & ~static_cast<uintptr_t>(0xfff);
		fh_hi = (static_cast<uintptr_t>(pgm) + static_cast<uintptr_t>(end) * 4 + 8 + 0xfff) & ~static_cast<uintptr_t>(0xfff);
		if (FILE* mf = std::fopen("/proc/self/maps", "r")) {
			char ln[512];
			while (std::fgets(ln, sizeof ln, mf) != nullptr) {
				unsigned long long a = 0, b = 0;
				char               pr[8] = {};
				if (std::sscanf(ln, "%llx-%llx %4s", &a, &b, pr) == 3 && a <= fh_lo && fh_lo < b) {
					fh_old = (pr[0] == 'r' ? PROT_READ : 0) | (pr[1] == 'w' ? PROT_WRITE : 0) | (pr[2] == 'x' ? PROT_EXEC : 0);
					break;
				}
			}
			std::fclose(mf);
		}
		if (fh_old < 0 || mprotect(reinterpret_cast<void*>(fh_lo), fh_hi - fh_lo, fh_old | PROT_READ | PROT_WRITE) != 0) {
#ifndef BC5_LEAN
			journal("fh451: program 0x%" PRIx64 ": %s; protection %d, mprotect refused (errno %d); not rewritten\n", pgm, fh_win, fh_old, errno);
#endif
			return;
		}
	}
	for (uint32_t k = 0; k + 2 < end; k++) {
""")
sub("""	std::atomic_thread_fence(std::memory_order_seq_cst);
	// exp 0439 (tag fp439): a literal already 0x10000000""", r"""	std::atomic_thread_fence(std::memory_order_seq_cst);
	if (fh_prot && fh_old >= 0) mprotect(reinterpret_cast<void*>(fh_lo), fh_hi - fh_lo, fh_old); // exp 0451 (tag fh451)
#ifndef BC5_LEAN
	journal("ft451: program 0x%" PRIx64 " via %s: %s%s; s_endpgm at +0x%x; %u sites rewritten (%u s_brev_b32)\n", pgm, via, fh_win, fh_prot ? " (fh451: written under a brief PROT_WRITE)" : "", end * 4, sites,
	        brevs);
#endif
	// exp 0439 (tag fp439): a literal already 0x10000000""")
open(out, "wb").write(t.encode("utf-8"))
print("fh451h: flat_aperture_fix's decisions in direct.log (ft451); the rewrite in shared read-only code mappings (fh451, off)")
