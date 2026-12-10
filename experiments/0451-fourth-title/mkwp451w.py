# BC5 exp 0451 (tag wp451, c15): src/bc5/wl_present.hpp after mktn451w.py.
# usage: python3 -I mkwp451w.py <src/bc5/wl_present.hpp> <out>
#
# c14t4k flipped at exactly 2/s from 80 to 290 s. That is fd451's 500-ms bound on the done-time clear, which fired
# 256+ times (c14t4norm: 3). COPY_DONE_FLIP was on, so a copied flip completes inside commit(). So the flips that
# waited were flips with no pool copy: c_prepare waits 20 ms for a free pool BO, and when none frees it sends that
# flip way A. The guest buffer itself is then attached, and the flip completes only when the compositor releases it.
# gamescope at 640x480 (EDID unread) does not scan our 3840x2160 buffer out directly: it scales and composites it
# with the GPU, whose queue our long gfx jobs held (sw451: jobs in flight 4-8 s). So it releases late: the 3 pool
# BOs stay held, and way-A guest buffers stay held until fd451. This is the reading; the catcher below checks it.
#   - wp451, BC5_0451_WL_POOL_GROW=1 (fix, normal and lean, off in code): option C's pool takes 4 BOs instead of 3
#     when they fit the 160-MiB cap (4 x 31.6 MiB at 3840x2160).
#   - Catcher (normal, with KYTY_BC5_WL_COPY_LOG=1, on in the session runs): each flip sent way A for want of a
#     free pool BO (or a broken copier) is counted, with a line at 1, 2, 4, 8, ... and its time.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, count=1):
    global t
    assert t.count(old) == count, "not exactly %d: %s (%d)" % (count, old[:90], t.count(old))
    t = t.replace(old, new)


sub("constexpr int      kPoolSize = 3;\n", """constexpr int      kPoolSize = 3;
inline int wp451_pool() { // exp 0451 (c15, tag wp451): BC5_0451_WL_POOL_GROW, see mkwp451w.py (off unless "1")
	static const int n = [] {
		const char* e = std::getenv("BC5_0451_WL_POOL_GROW");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (c15, tag wp451): BC5_0451_WL_POOL_GROW=1 (option C's pool takes 4 VRAM BOs, within the 160-MiB cap)\\n");
		return b ? 4 : kPoolSize;
	}();
	return n;
}
""")
sub("		for (int k = 0; k < kPoolSize; k++) {\n", "		for (int k = 0; k < wp451_pool(); k++) { // exp 0451 (c15, tag wp451)\n")
sub("""	s.n_copy_a++;
	std::lock_guard lk(s.m);
	if (x->a_id < 0)""", """	s.n_copy_a++;
#ifndef BC5_LEAN
	{ // exp 0451 (c15, tag wp451): a flip that goes way A: its guest buffer is held until the compositor releases it
		static const bool log = [] {
			const char* e = std::getenv("KYTY_BC5_WL_COPY_LOG");
			return e != nullptr && e[0] == '1';
		}();
		const uint64_t k = s.n_copy_a.load();
		if (log && (k & (k - 1)) == 0)
			std::fprintf(stderr, "[bc5] exp 0451 (c15, tag wp451): flip way A #%llu at %.3f s: %s; pool waits %llu, copied %llu\\n", static_cast<unsigned long long>(k),
			             static_cast<double>(mono_ns()) / 1e9, vc == nullptr ? "no copier (broken or off)" : "no pool BO freed in 20 ms (all held by the compositor)",
			             static_cast<unsigned long long>(s.n_pool_wait.load()), static_cast<unsigned long long>(s.n_copied.load()));
	}
#endif
	std::lock_guard lk(s.m);
	if (x->a_id < 0)""")

open(out, "wb").write(t.encode("utf-8"))
print("mkwp451w: ok")
