# BC5 exp 0451 (tag fx452): u29x's host part, bc5LleAgc.cpp after mkcn451h.py. Normal and lean.
# usage: python3 -I mkfx452h.py <src/libs/bc5LleAgc.cpp after mkcn451h.py> <out>
# bc5_fx452_job(words, n), BC5_0451_FA_JOB=1 (off by default): the backend's copy of a job (see mkfx452b.py) walked with
# fp439's decode; every dispatch's program goes through flat_aperture_fix, which rewrites a program once (cached by
# address and identity), so a program the submit walk saw costs a lookup. A program first met here gets an ft451 line
# "via a job copy past a REWIND (fx452)" in direct.log. The normal build prints a count line at powers of two.
# The hook runs inside the backend's submit, which holds the device mutex, so it must not call sorted_mappings() (u29x:
# a self-deadlock at the first submit, the title's watchdog after 33 s). fp439's submit walk on the same thread keeps
# its snapshot in t_fx452_maps, and the hook uses that; with none it skips the copy (counted).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


FA = r"""// exp 0451 (tag fx452): u29x, see mkfx452h.py; called on the submitting thread with each job's copy before the submit
static thread_local std::shared_ptr<const bc5::direct::MappingIndex> t_fx452_maps; // exp 0451 (tag fx452): fp439's snapshot
extern "C" void bc5_fx452_job(const uint32_t* w, size_t n) {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_FA_JOB");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (tag fx452): BC5_0451_FA_JOB=%d (the flat-aperture rewrite walks each job's copy, REWIND tails included, before the submit)\n", b ? 1 : 0);
#endif
		return b;
	}();
	if (!on || w == nullptr || n == 0) return;
	const auto                   maps_p = t_fx452_maps; // never sorted_mappings() here: the caller holds the device mutex
	static std::atomic<uint64_t> n_nomap {0};
	if (!maps_p) {
		n_nomap++;
		return;
	}
	const auto        cov = [&maps_p](uint64_t a, uint64_t b) { return covered_sorted(*maps_p, a, b); };
	bc5::fp439::State st;
	bc5::fp439::Stats ss;
	bc5::fp439::walk(w, static_cast<uint32_t>(n), st, ss, cov, [&](uint64_t p, bc5::fp439::Via) {
		if (p != 0) flat_aperture_fix(p, *maps_p, "a job copy past a REWIND (fx452)");
	});
#ifndef BC5_LEAN
	static std::atomic<uint64_t> n_job {0}, n_disp {0}, n_none {0}, n_unread {0};
	n_disp += ss.dispatches, n_none += ss.no_pgm, n_unread += ss.after_unreadable;
	const uint64_t k = ++n_job;
	if (k <= 4 || (k & (k - 1)) == 0) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag fx452): %llu job copies walked (%llu skipped with no snapshot): %llu dispatches, %llu with no program set in the copy, %llu after an unreadable table\n",
		             static_cast<unsigned long long>(k), static_cast<unsigned long long>(n_nomap.load()), static_cast<unsigned long long>(n_disp.load()), static_cast<unsigned long long>(n_none.load()),
		             static_cast<unsigned long long>(n_unread.load()));
		std::fflush(stderr);
	}
#endif
}

"""
sub("static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n",
    FA + "static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n")
sub("			const auto            cr  = c105_collect(ib, num_dwords, *maps_p); // exp 0439 (tag c105)\n",
    "			const auto            cr  = c105_collect(ib, num_dwords, *maps_p); // exp 0439 (tag c105)\n"
    "			t_fx452_maps = maps_p; // exp 0451 (tag fx452): for the backend's call on this thread\n")
open(out, "wb").write(t.encode("utf-8"))
print("fx452h: the host's flat-aperture walk of each job's copy (BC5_0451_FA_JOB)")
