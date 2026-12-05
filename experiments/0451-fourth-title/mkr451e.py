# BC5 exp 0451 (tag ec451): an EOP flip whose marker has executed completes, though the marker scan never saw it.
# usage: python3 -I mkr451e.py <src/libs/bc5LleAgc.cpp in> <out>   (after mkr451a.py and mkr451d.py)
# Exp 0439's ef439 completes a title's EOP flip at its marker: Direct::submit scans each dcb for the RELEASE_MEM that
# writes the buffer's flip label (ef_scan) and, at the submit's end, does the flip's work on the game's thread. A
# request whose marker the scan never sees stays open; only ef_timeouts' 1 s fallback ends it, and that runs from the
# game thread's next flip call or submit. The fourth title's thread instead blocks in the next frame's flip-label wait
# (fw448_wait, unbounded) on a label that only that flip's completion clears: run 00:55 of 2026-12-05 held 4 open
# requests (buffers 0,1,0,1), no early markers, while the replay had written both labels ~1 s before (marker writes 1,
# clears 0) and the watchdog ended the title at 80 s. On the console the flip happens when the GPU reaches the marker,
# whatever buffer carried it.
# BC5_0451_EF_CLAIM: on unless "0" (lean too, a fix): inside the flip-label wait the game's thread takes the oldest
# open request whose buffer has more executed marker writes than flips done, posted or due (exp 0448's counters
# g_fs448_set/g_fs448_clr/g_ep448_queued), in call order, and completes it as ef_run_due does. Nothing changes for a
# request the scan matched, nor while the scan keeps up.
# The catcher (normal build only): the first 24 flip-marker writes, with the buffer kind and thread that executed them.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# 1. the catcher at the flip marker's write
sub("""		const uint64_t k = ++g_fs448_set[b];
""", """		const uint64_t k = ++g_fs448_set[b];
#ifndef BC5_LEAN // exp 0451 (tag ec451): a catcher, the buffer kind and thread of each early flip-marker write
		{
			static std::atomic<uint32_t> n_ec {0};
			if (n_ec.fetch_add(1) < 24) {
				char thr[16] = {};
				pthread_getname_np(pthread_self(), thr, sizeof(thr));
				std::fprintf(stderr, "[bc5] exp 0451 (tag ec451): flip-marker write: buffer %zu <- 0x%" PRIx64 " (DATA_SEL %u, marker %" PRIu64 ", clears %" PRIu64 ") by a %s of %u dwords at %p, thread %s\\n",
				             b, data_sel == 1 ? static_cast<uint64_t>(lo) : (lo | (static_cast<uint64_t>(hi) << 32u)), data_sel, k, g_fs448_clr[b].load(), t_cur_kind, t_cur_n,
				             static_cast<const void*>(t_cur_buf), thr);
			}
		}
#endif
""")

# 2. the forward declaration, next to fm448's
sub("""static void fm448_claim(size_t b);                          // exp 0448 (tag fm448): with ef439, below
""", """static void fm448_claim(size_t b);                          // exp 0448 (tag fm448): with ef439, below
static void ec451_claim();                                  // exp 0451 (tag ec451): with ef439, below
""")

# 3. inside the unbounded flip-label wait
sub("""	while (!wait_satisfied(p, is64) && !g_pl_exit.load()) {
		std::this_thread::sleep_for(std::chrono::microseconds(50));
#ifndef BC5_LEAN
		if (!said""", """	while (!wait_satisfied(p, is64) && !g_pl_exit.load()) {
		ec451_claim(); // exp 0451 (tag ec451): a flip whose marker has executed completes here
		std::this_thread::sleep_for(std::chrono::microseconds(50));
#ifndef BC5_LEAN
		if (!said""")

# 4. the claim, before fh448_flips' definition
sub("""static void fh448_flips(const uint32_t* head, uint32_t n) {
""", """// exp 0451 (tag ec451): see mkr451e.py. BC5_0451_EF_CLAIM (std::getenv: lean too; on unless "0").
static bool ec451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_EF_CLAIM");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0451 (tag ec451): BC5_0451_EF_CLAIM=%d (%s)\\n", b ? 1 : 0,
		             b ? "an EOP flip whose marker has executed completes in the flip-label wait" : "off: only the marker scan and the 1 s fallback complete EOP flips");
		return b;
	}();
	return v;
}
static void ec451_claim() {
	if (!ef_on() || !ec451_on() || t_ef_completing || !on_game_thread()) return;
	uint32_t n = 0;
	{
		std::lock_guard lk(g_ef_mu);
		while (!g_ef_reqs.empty() && !g_ef_reqs.front().matched) {
			const EfReq r = g_ef_reqs.front();
			if (r.i < 0 || r.i >= 64) break;
			uint64_t due = 0; // this buffer's flips already due on this thread (their markers counted)
			for (const EfReq& d: t_ef_due)
				if (d.i == r.i) due++;
			const uint64_t set = g_fs448_set[r.i].load(), clr = g_fs448_clr[r.i].load();
			const uint64_t posted = static_cast<uint64_t>(std::max(0, g_ep448_queued[r.i].load()));
			if (set <= clr + posted + due) break; // its marker has not executed yet
			g_ef_reqs.pop_front();
			EfReq q   = r;
			q.matched = true;
			t_ef_due.push_back(q);
			ef_take_front();
			n++;
		}
	}
	if (n == 0) return;
#ifndef BC5_LEAN // exp 0451 (tag ec451): a diagnostic line
	static std::atomic<uint64_t> n_all {0};
	const uint64_t               k = (n_all += n);
	if (k <= 16 || (k & (k - 1)) == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag ec451): %" PRIu64 " EOP flips completed by their executed marker in a flip-label wait (%u now)\\n", k, n);
#endif
	ef_run_due(); // the due flips' work, in call order
}
static void fh448_flips(const uint32_t* head, uint32_t n) {
""")
open(out, "wb").write(t.encode("utf-8"))
print("ec451: an EOP flip whose marker has executed completes in the flip-label wait")
