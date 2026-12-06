# BC5 exp 0451 (tag el451): a fix: a flip-label wait whose label proves an executed marker completes the EOP flips up
# to that marker's request, in call order, and puts the buffer's marker count right.
# usage: python3 -I mkr451k.py <src/libs/bc5LleAgc.cpp of kit u1, 3996bf6c (mkr451j.py may come first)> <out>
# Found past CONTINUE (runs b4 to g4): at the loading screen the game's thread stands for ever in fw448's flip-label
# wait on buffer 0 (label 1: its marker has executed, its flip never posted). The open EOP requests (call order) start
# with one of buffer 1; ec451 completes a request only once its buffer's marker writes exceed clears + posted + due, and
# buffer 1's counters had drifted (marker writes 2533, clears 2547, run e4): 14 of its flips were posted with no marker
# write counted, so its front request can never be claimed and every request behind it waits. The 1-s fallback
# (ef_timeouts) runs only at the end of a submit, which the waiting thread never reaches. In this title the marker scan
# matches none of the requests (725 open at one held wait): the counters are the only match.
# The GPU executes one gfx stream in order: when buffer X's marker has executed, every flip requested before X's request
# has had its marker executed too, or has none. BC5_0451_EF_LABEL (std::getenv: lean too; on unless "0"): in the
# flip-label wait on buffer X, when X's label is set, no post of X is queued, no due request of X is on this thread and
# X has an open request: if X's count (markers + correction - clears - posted - due) is below 1, the correction of X
# rises by what it lacks (the label proves the marker), and the requests from the front up to X's first open one are
# completed in call order (ef_run_due). The correction is also counted by ec451's and fm448's claims and by fs448's
# stale test. No time bound, nothing title-specific.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static std::atomic<uint64_t> g_fs448_set[64] = {}, g_fs448_clr[64] = {};
""", """static std::atomic<uint64_t> g_fs448_set[64] = {}, g_fs448_clr[64] = {};
static std::atomic<uint64_t> g_el451_adj[64] = {}; // exp 0451 (tag el451): markers proven by a set label beyond the counted writes
""")
sub("""		if (fs448_on() && k <= g_fs448_clr[b].load()) { // its flip has been presented and the label cleared: not set again
""", """		if (fs448_on() && k + g_el451_adj[b].load() <= g_fs448_clr[b].load()) { // its flip has been presented and the label cleared: not set again (tag el451: with the correction)
""")
# fm448_claim
sub("""	const uint64_t set = g_fs448_set[b].load(), clr = g_fs448_clr[b].load();
	const uint64_t posted = static_cast<uint64_t>(std::max(0, g_ep448_queued[b].load()));
	if (set <= clr + posted) return;""", """	const uint64_t set = g_fs448_set[b].load() + g_el451_adj[b].load(), clr = g_fs448_clr[b].load(); // tag el451: with the correction
	const uint64_t posted = static_cast<uint64_t>(std::max(0, g_ep448_queued[b].load()));
	if (set <= clr + posted) return;""")
# ec451_claim
sub("""			const uint64_t set = g_fs448_set[r.i].load(), clr = g_fs448_clr[r.i].load();
""", """			const uint64_t set = g_fs448_set[r.i].load() + g_el451_adj[r.i].load(), clr = g_fs448_clr[r.i].load(); // tag el451: with the correction
""")
sub("""static void fh448_flips(const uint32_t* head, uint32_t n) {
""", """// exp 0451 (tag el451): see mkr451k.py. BC5_0451_EF_LABEL (std::getenv: lean too; on unless "0").
static bool el451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_EF_LABEL");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0451 (tag el451): BC5_0451_EF_LABEL=%d (%s)\\n", b ? 1 : 0,
		             b ? "a set label in a flip-label wait completes the EOP flips up to its request" : "off: only the counted markers complete EOP flips in the wait");
		return b;
	}();
	return v;
}
static void el451_claim(size_t x) {
	if (!ef_on() || !el451_on() || t_ef_completing || !on_game_thread() || x >= 64) return;
	if (*reinterpret_cast<const volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(x)) == 0) return; // no marker shown
	if (g_ep448_queued[x].load() > 0) return; // a queued post of X explains the label
	for (const EfReq& d: t_ef_due)
		if (d.i == static_cast<int>(x)) return; // a due request of X explains it
	uint32_t n = 0;
	uint64_t lacked = 0;
	{
		std::lock_guard lk(g_ef_mu);
		size_t j = 0;
		for (; j < g_ef_reqs.size(); j++)
			if (!g_ef_reqs[j].matched && g_ef_reqs[j].i == static_cast<int>(x)) break;
		if (j == g_ef_reqs.size()) return; // no open request of X
		const int64_t have = static_cast<int64_t>(g_fs448_set[x].load() + g_el451_adj[x].load()) - static_cast<int64_t>(g_fs448_clr[x].load());
		if (have < 1) {
			lacked = static_cast<uint64_t>(1 - have);
			g_el451_adj[x] += lacked; // the label proves one executed marker the counters lack
		}
		for (size_t k = 0; k <= j; k++) { // call order: the requests before X's were executed before its marker
			EfReq q = g_ef_reqs.front();
			g_ef_reqs.pop_front();
			q.matched = true;
			t_ef_due.push_back(q);
			n++;
		}
		ef_take_front();
	}
#ifndef BC5_LEAN // exp 0451 (tag el451): a diagnostic line
	static std::atomic<uint64_t> n_all {0}, n_fix {0};
	const uint64_t               k = ++n_all;
	if (lacked != 0) n_fix += lacked;
	if (k <= 16 || (k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag el451): %" PRIu64 " flip-label waits completed by their set label (this one: buffer %zu, %u requests, correction +%" PRIu64 ", %" PRIu64 " in all)\\n", k, x, n, lacked, n_fix.load());
#else
	(void)lacked;
#endif
	ef_run_due(); // the due flips' work, in call order
}
static void fh448_flips(const uint32_t* head, uint32_t n) {
""")
sub("""static void fh448_flips(const uint32_t* head, uint32_t n); // with ef439, below
""", """static void fh448_flips(const uint32_t* head, uint32_t n); // with ef439, below
static void el451_claim(size_t x);                          // exp 0451 (tag el451), with ef439
""")
sub("""		ec451_claim(); // exp 0451 (tag ec451): a flip whose marker has executed completes here
""", """		ec451_claim(); // exp 0451 (tag ec451): a flip whose marker has executed completes here
		el451_claim(idx); // exp 0451 (tag el451): a set label completes the flips up to its request
""")
open(out, "wb").write(t.encode("utf-8"))
print("el451: a set label in a flip-label wait completes the EOP flips up to its request")
