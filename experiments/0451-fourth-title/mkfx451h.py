# BC5 exp 0451 (tag fx451; was named fa451 in build u29, a tag u19's allocation catcher already had): u29's host part, bc5LleAgc.cpp after mkcx451h.py. Normal and lean (a fix candidate).
# usage: python3 -I mkfx451h.py <src/libs/bc5LleAgc.cpp after mkcx451h.py> <out>
#   fx451, BC5_0451_FA_CONT=1 (default off): bc5_fx451_image(words, n), called by rc451 (mkfx451b.py) with each
#     continuation image before it is published, walks it with fp439's decode (bc5/fp0439.hpp: SET_SH_REG,
#     LOAD_SH_REG, LOAD_SH_REG_INDEX pairs, DISPATCH_DIRECT/INDIRECT) and calls flat_aperture_fix (experiment 0190,
#     F249, F908) on every dispatch's program. It acts only where BC5_DIRECT_FLAT_APERTURE does (a default row for every
#     title since F934). Normal only: a count line on stderr (the first four images, then at powers of two).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


FA = r"""// exp 0451 (tag fx451): u29, see mkfx451h.py; called on bc5-rc451 with each continuation image before it is published
extern "C" void bc5_fx451_image(const uint32_t* w, size_t n) {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_FA_CONT");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag fx451): BC5_0451_FA_CONT=1 (the flat-aperture rewrite walks each rc451 continuation image before it is published)\n");
#endif
		return b;
	}();
#ifndef BC5_LEAN
	static std::atomic<bool> first {true}; // u29b: one line at the first call, whatever the word says
	if (first.exchange(false)) {
		const char* e = std::getenv("BC5_0451_FA_CONT");
		std::fprintf(stderr, "[bc5] exp 0451 (tag fx451): first call of the hook (%zu dwords); BC5_0451_FA_CONT=%s, on %d, device %d\n", n, e != nullptr ? e : "(unset)", on ? 1 : 0, g_dev ? 1 : 0);
		std::fflush(stderr);
	}
#endif
	if (!on || !g_dev || w == nullptr || n == 0) return;
	const auto maps_p = g_dev->sorted_mappings();
	if (!maps_p) return;
	const auto        cov = [&maps_p](uint64_t a, uint64_t b) { return covered_sorted(*maps_p, a, b); };
	bc5::fp439::State st;
	bc5::fp439::Stats ss;
	bc5::fp439::walk(w, static_cast<uint32_t>(n), st, ss, cov, [&](uint64_t p, bc5::fp439::Via) {
		if (p != 0) flat_aperture_fix(p, *maps_p, "an rc451 continuation (fx451)");
	});
#ifndef BC5_LEAN
	static std::atomic<uint64_t> n_img {0}, n_disp {0}, n_none {0}, n_unread {0};
	n_disp += ss.dispatches, n_none += ss.no_pgm, n_unread += ss.after_unreadable;
	const uint64_t k = ++n_img;
	if (k <= 4 || (k & (k - 1)) == 0) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag fx451): %llu continuation images walked: %llu dispatches, %llu with no program set in the image, %llu after an unreadable table\n",
		             static_cast<unsigned long long>(k), static_cast<unsigned long long>(n_disp.load()), static_cast<unsigned long long>(n_none.load()),
		             static_cast<unsigned long long>(n_unread.load()));
		std::fflush(stderr);
	}
#endif
}

"""
sub("static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n",
    FA + "static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n")
open(out, "wb").write(t.encode("utf-8"))
print("fx451h: the host's flat-aperture walk of rc451's continuation images (BC5_0451_FA_CONT)")
