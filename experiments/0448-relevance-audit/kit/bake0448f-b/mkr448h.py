#!/usr/bin/env python3
# bake 0448f (r), on the kitRg unit b16c8a5a (tags fs448, fm448): the flip label's set and clear counted per buffer,
# and two candidate fixes, each with its own word, for the held flip-label wait of the first title.
# What kitRg's catcher showed (za-NW1-132015, at the held wait): the buffer (9023 dwords) waits on buffer 0's label at
# 8472, and its own flip marker for buffer 0 is at 8969 (tail); this thread's due list holds one request for buffer 0
# (called 1042 ms before), matched at the submit's start to that tail marker, so due at the submit's end; no open
# request, no early marker; buffer 0's label reads 1, written 1048.6 ms before (6 ms BEFORE that call), and no flip of
# buffer 0 is posted or pending other than the due one; buffer 1's label 0, nothing pending; vo439: all 130 flips
# presented. So the 1 on buffer 0's label belongs to a marker whose flip is either already presented and cleared
# (the write came after its clear: a stale write) or was never posted (the request that should own it was matched to
# the next marker, the tail one: the due request is that write's own flip, one marker late).
# Counted now, per buffer b (lean too: they are the fixes' state): S[b] the soft CP's writes of a non-zero value into
# b's label (a marker executed), C[b] VideoOut's clears of it (bc5-flipdone, after the flip's copy).
# - fs448 (BC5_0448_FLIP_STALE, on unless "0"): a marker write whose ordinal is not above the clears so far (S <= C)
#   belongs to a flip already presented and cleared: the write is skipped, so the label is not set again after its
#   clear. On the PS5 the set always comes before its flip's clear; here the order only.
# - fm448 (BC5_0448_FLIP_CLAIM, on unless "0"): at a top-level flip-label wait that holds, when b's executed markers
#   outnumber its cleared and posted flips (S > C + queued posts: a marker executed whose flip was never posted) and
#   the front of this thread's due list is a request for b, that request is finished now (it is that marker's flip,
#   matched one marker late), behind what the GPU has been given so far; then the wait.
# Normal: fc448's dump gains S, C and the counts; one line for each of the first 16 skips and claims, then at powers of
# two. The words off: kitRg's behaviour (the counters are kept).
#   mkr448h.py <bc5LleAgc.cpp b16c8a5a> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'b16c8a5a', 'not the kitRg unit b16c8a5a'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# the counters and the words, beside g_flip_pending (namespace Bc5Gc: seen by SoftCp, Direct and VideoOut)
rep('''static std::atomic<int>  g_flip_pending[64];
''', r'''static std::atomic<int>  g_flip_pending[64];
// exp 0448 (tags fs448, fm448): see mkr448h.py. Per buffer: the soft CP's marker writes into its label, VideoOut's clears.
static std::atomic<uint64_t> g_fs448_set[64] = {}, g_fs448_clr[64] = {};
static std::atomic<uint64_t> g_fs448_skips {0}, g_fm448_claims {0};
static bool fs448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_FLIP_STALE");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool fm448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_FLIP_CLAIM");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
''')
# the soft CP's write: count a marker into a flip label; skip a stale one
rep('''	if (data_sel != 0 && ro112_skip(address)) return; // exp 0439 (tag ro112)
''', r'''	if (data_sel != 0 && ro112_skip(address)) return; // exp 0439 (tag ro112)
	if ((data_sel == 1 || data_sel == 2) && address >= reinterpret_cast<uint64_t>(g_labels) && address < reinterpret_cast<uint64_t>(g_labels) + kLabelsBytes &&
	    (data_sel == 1 ? lo : (lo | (static_cast<uint64_t>(hi) << 32u))) != 0) { // exp 0448 (tags fs448, fm448): a flip marker's write
		const size_t   b = static_cast<size_t>((address - reinterpret_cast<uint64_t>(g_labels)) / sizeof(uint64_t));
		const uint64_t k = ++g_fs448_set[b];
		if (fs448_on() && k <= g_fs448_clr[b].load()) { // its flip has been presented and the label cleared: not set again
			const uint64_t n = ++g_fs448_skips;
#ifndef BC5_LEAN // exp 0448 (tag fs448): a diagnostic line
			if (n <= 16 || (n & (n - 1)) == 0)
				std::fprintf(stderr, "[bc5] exp 0448 (tag fs448): %" PRIu64 " stale flip-label writes skipped (this one: buffer %zu, marker %" PRIu64 ", clears %" PRIu64 ")\n", n, b, k, g_fs448_clr[b].load());
#else
			(void)n;
#endif
			return;
		}
	}
''')
# VideoOut's clear after the flip's copy (the deferred path, bc5-flipdone): counted before the label goes to 0
rep('''							Bc5Gc::g_labels[it.second] = 0;
							Bc5Gc::g_flip_pending[it.second]--;
''', '''							Bc5Gc::g_fs448_clr[it.second]++; // exp 0448 (tags fs448, fm448): before the clear, so a racing stale write sees it
							Bc5Gc::g_labels[it.second] = 0;
							Bc5Gc::g_flip_pending[it.second]--;
''')
# the claim, declared beside fh448's
rep('''static void fh448_flips(const uint32_t* head, uint32_t n); // with ef439, below
''', '''static void fh448_flips(const uint32_t* head, uint32_t n); // with ef439, below
static void fm448_claim(size_t b);                          // exp 0448 (tag fm448): with ef439, below
''')
rep('''#ifndef BC5_LEAN // exp 0448 (tag fc448)
							t_fc448_ib = ib, t_fc448_n = num_dwords, t_fc448_at = i;
#endif
''', '''							if (fm448_on() && !wait_satisfied(p, op == 0x93)) fm448_claim(static_cast<size_t>((label - l0) / sizeof(uint64_t))); // exp 0448 (tag fm448)
#ifndef BC5_LEAN // exp 0448 (tag fc448)
							t_fc448_ib = ib, t_fc448_n = num_dwords, t_fc448_at = i;
#endif
''')
rep('''static void fh448_flips(const uint32_t* head, uint32_t n) {
''', r'''// exp 0448 (tag fm448): a marker of buffer b executed whose flip was never posted, and this thread's next due request is
// for b: that request is the marker's flip, finished now (behind what the GPU has been given so far)
static void fm448_claim(size_t b) {
	if (!ef_on() || t_ef_completing || !on_game_thread() || b >= 64 || t_ef_due.empty()) return;
	const uint64_t set = g_fs448_set[b].load(), clr = g_fs448_clr[b].load();
	const uint64_t posted = static_cast<uint64_t>(std::max(0, g_ep448_queued[b].load()));
	if (set <= clr + posted) return; // every executed marker has its flip posted or done
	const EfReq r = t_ef_due.front();
	if (r.i != static_cast<int>(b)) return; // an older request of another buffer comes first: not out of call order
	t_ef_due.erase(t_ef_due.begin());
	if (!r.before) g_ef_marked[b]++; // exp 0439 (tag ew3439)
#ifndef BC5_LEAN
	{
		std::lock_guard lk(g_ef_mu);
		ef_hist(r.t_call);
	}
#endif
	chain_flush(1); // what the thread holds reaches the kernel before the flip's post
	t_ef_completing = true;
	if (g_ef_complete != nullptr) g_ef_complete(r.h, r.i, r.m, r.a);
	t_ef_completing = false;
	const uint64_t n = ++g_fm448_claims;
#ifndef BC5_LEAN // exp 0448 (tag fm448): a diagnostic line
	if (n <= 16 || (n & (n - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0448 (tag fm448): %" PRIu64 " flips claimed by an executed marker at a held flip-label wait (this one: buffer %zu, markers %" PRIu64 ", clears %" PRIu64 ", posted %" PRIu64 ", called %.1f ms before)\n",
		             n, b, set, clr, posted, static_cast<double>(SoftCp::now_ns() - r.t_call) / 1e6);
#else
	(void)n;
#endif
}
static void fh448_flips(const uint32_t* head, uint32_t n) {
''')
# fc448's dump: S and C per buffer
rep('''	for (int b = 0; b < 4; b++)
		std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   buffer %d: label 0x%" PRIx64 ", pending %d, queued posts %d, marked %d\\n", b,
		             static_cast<uint64_t>(*reinterpret_cast<const volatile uint64_t*>(l0 + 8u * static_cast<uint64_t>(b))), g_flip_pending[b].load(), g_ep448_queued[b].load(), g_ef_marked[b].load());
''', '''	for (int b = 0; b < 4; b++)
		std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   buffer %d: label 0x%" PRIx64 ", pending %d, queued posts %d, marked %d, marker writes %" PRIu64 ", clears %" PRIu64 "\\n", b,
		             static_cast<uint64_t>(*reinterpret_cast<const volatile uint64_t*>(l0 + 8u * static_cast<uint64_t>(b))), g_flip_pending[b].load(), g_ep448_queued[b].load(), g_ef_marked[b].load(),
		             g_fs448_set[b].load(), g_fs448_clr[b].load());
	std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   stale writes skipped %" PRIu64 ", flips claimed %" PRIu64 "\\n", g_fs448_skips.load(), g_fm448_claims.load());
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
