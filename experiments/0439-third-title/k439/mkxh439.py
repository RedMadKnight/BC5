#!/usr/bin/env python3
# BC5 exp 0439 (tag xh439, 11-25 evening; design (c) of the README, the top session's review points 1-5): the GFX dcb's
# order against the compute queues kept on the host, nothing waiting on the GPU.
#   BC5_0439_XQ_HOST=1 (off by default; normal and lean): a dcb the title submits on its own thread is flattened
#   (bc5::ib_chain::flatten: chained pieces laid out after the root, so a piece's wait is a root wait) and cut at its
#   first cross-queue memory wait that memory does not meet yet (a GPU-mapped label, not a host flip label, not written
#   earlier in the buffer). The head goes through the usual path (piece_check, submit_split); the rest is held on the
#   host and the call returns, so the title's thread goes on (and can submit or ring the writer). Held items are taken
#   in order, on the title's thread, at its next submits (when their wait is met) and at its flip (waiting until met):
#   the head of a held item is its wait; once met, the item is cut again at its next unmet wait. While anything is
#   held, every later dcb of that thread is queued behind it (a whole item), so the GFX order is the title's order.
#   piece_check (the register tracker) runs on each part as it is submitted, in order, so the full-state prefix of a
#   later part is the state the earlier parts left.
#   A wait the cut cannot make exact keeps today's handling and is counted per reason: inside a COND_EXEC span, with
#   predication on, inside a CLEAR_STATE push without its pop.
#   The acb gate counts a label as proven only by a write registered at a kernel submit (g_plw); a release in a held
#   item is not submitted, so it is unproven, and the acb waits until memory meets it (review point 1; no change needed:
#   held items are never registered).
# Normal build only (compiled out of lean): the counters (a journal line every 10 s: cuts, items held and their hold
# times as a histogram, re-cuts per dcb, items queued behind a held one, cuts refused per reason, parts submitted with
# their first wait unmet: must be 0, flips that waited on a held item longer than one frame, with its label and pending
# writers) and the 1-s recorder (a held item whose wait is unmet for 1 s: its label, value and pending writers are
# journaled, the wait is met by a CPU write, and the run stops, exit 89; a test safety, never a path a play takes).
# The flip as an item (review point 3, the top session's order of 11-25 ~19:05): with parts held, the title's
# SubmitEopFlip does not wait. The buffer's flip is marked pending at once (g_flip_pending: the title's flip-label waits
# on it hold, as for any deferred flip), the flip's own work (dc439's decompress, the per-flip catchers, FLIP_DEFER's
# post that hands the buffer to the presenter, whose copy clears the label) is queued as an item behind the held parts,
# and the call returns. When the item's turn comes (the title's next submit or flip, on its thread), SubmitEopFlip runs
# for it as it would have, with the early pending mark taken back first. So the title sees the flip complete (its label
# cleared) only after the real post and copy, and its thread is not blocked by the flip, as on the console.
# Usage: python3 mkxh439.py <d2/new>   (after mkxq439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag xh439)' not in s and '(tag xq439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// ---- exp 0439 (tag xh439): the dcb's order against the compute queues kept on the host (see mkxh439.py) ----
static bool xh_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_XQ_HOST");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0439 (tag xh439): BC5_0439_XQ_HOST=%d (a dcb cut at its unmet cross-queue waits, the rest held on the host)\n", b ? 1 : 0);
#endif
		return b;
	}();
	return v;
}
struct XhItem {
	std::vector<uint32_t> buf;     // a flat copy: the held rest of a dcb, or a whole dcb queued behind a held one
	uint32_t              pos = 0; // the next dword to submit
	uint64_t              t0  = 0; // held since
	uint32_t              cuts = 0;
	bool                  behind = false; // queued whole behind another held item
	bool                  flip   = false; // a title flip queued behind the held parts (handle, index, mode, arg)
	int                   f_handle = 0, f_index = 0, f_mode = 0;
	int64_t               f_arg = 0;
};
static void (*g_xh_flip_replay)(int handle, int index, int mode, int64_t arg) = nullptr; // VideoOut's flip, set at the first deferral
static thread_local bool t_xh_replaying_flip = false;
static std::deque<XhItem> g_xh_held; // the title's thread only (submit and its flip)
#ifndef BC5_LEAN
struct XhCounts {
	uint64_t dcbs = 0, cut_dcbs = 0, cuts = 0, behind = 0, refused[3] = {}, early = 0, flip_waits = 0, flip_long = 0, flattened = 0, flat_refused = 0;
	uint64_t hold_hist[7] = {}; // < 0.1, < 1, < 4, < 16, < 64, < 256, >= 256 ms
	uint64_t recuts_max = 0;
	uint64_t cuts_midstate = 0; // cuts whose tail begins inside a draw's state sequence
	uint64_t flips_queued = 0, flips_replayed = 0, flip_hist[4] = {}; // queued flips by time to their turn: < 4, < 16, < 64, >= 64 ms
};
static XhCounts g_xh;
static void xh_hist_flip(uint64_t ns) {
	const double ms = static_cast<double>(ns) / 1e6;
	g_xh.flip_hist[ms < 4 ? 0 : ms < 16 ? 1 : ms < 64 ? 2 : 3]++;
}
static void xh_hist(uint64_t ns) {
	const double ms = static_cast<double>(ns) / 1e6;
	const int    k  = ms < 0.1 ? 0 : ms < 1 ? 1 : ms < 4 ? 2 : ms < 16 ? 3 : ms < 64 ? 4 : ms < 256 ? 5 : 6;
	g_xh.hold_hist[k]++;
}
static void xh_report(bool force = false) {
	static double last = -1.0;
	const double  t    = timing_now();
	if (!force && last >= 0 && t - last < 10.0) return;
	last = t;
	journal("xh439: t %.0f s: dcbs %" PRIu64 " (flattened %" PRIu64 ", refused %" PRIu64 "), cut %" PRIu64 " with %" PRIu64 " cuts (at most %" PRIu64 " in one dcb; %" PRIu64 " inside a draw's state sequence), queued behind a held item %" PRIu64
	        "; cuts refused: COND_EXEC %" PRIu64 ", predication %" PRIu64 ", inside a push %" PRIu64 "; parts submitted with their first wait unmet %" PRIu64 " (must be 0); held items by time held: <0.1 ms %" PRIu64
	        ", <1 %" PRIu64 ", <4 %" PRIu64 ", <16 %" PRIu64 ", <64 %" PRIu64 ", <256 %" PRIu64 ", >=256 %" PRIu64 "; flips that waited on a held item %" PRIu64 ", longer than a frame %" PRIu64 "; flips queued %" PRIu64 ", replayed %" PRIu64 " (to their turn: <4 ms %" PRIu64 ", <16 %" PRIu64 ", <64 %" PRIu64 ", >=64 %" PRIu64 "); held now %zu\n",
	        t, g_xh.dcbs, g_xh.flattened, g_xh.flat_refused, g_xh.cut_dcbs, g_xh.cuts, g_xh.recuts_max, g_xh.cuts_midstate, g_xh.behind, g_xh.refused[0], g_xh.refused[1], g_xh.refused[2], g_xh.early, g_xh.hold_hist[0], g_xh.hold_hist[1],
	        g_xh.hold_hist[2], g_xh.hold_hist[3], g_xh.hold_hist[4], g_xh.hold_hist[5], g_xh.hold_hist[6], g_xh.flip_waits, g_xh.flip_long, g_xh.flips_queued,
	        g_xh.flips_replayed, g_xh.flip_hist[0], g_xh.flip_hist[1], g_xh.flip_hist[2], g_xh.flip_hist[3], g_xh_held.size());
}
#endif
// The first cut position at or after `from`: a memory WAIT_REG_MEM on a GPU-mapped label (not a host flip label) that no
// earlier packet of the buffer writes and that memory does not meet now. -1: none. A wait the cut cannot make exact
// (inside a COND_EXEC span, predication on, inside a CLEAR_STATE push) is not a cut (counted).
static thread_local bool t_xh_cut_midstate = false; // the last cut found lies after a SET_*_REG with no draw or dispatch since
static int64_t xh_find_cut(const uint32_t* b, uint32_t n, uint32_t from) {
	t_xh_cut_midstate = false;
	bool state_open = false;
	if (!g_dev) return -1;
	const auto pm = g_dev->sorted_mappings();
	if (pm == nullptr) return -1;
	const uint64_t        l0 = reinterpret_cast<uint64_t>(g_labels);
	std::vector<uint64_t> written;
	uint32_t              cond_end = 0;
	bool                  pred     = false;
	int                   depth    = 0;
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = b[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (i + len > n) break;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = b + i;
		if (type == 3) {
			if (op == 0x69 || op == 0x76 || op == 0x79 || op == 0x6a || op == 0x6b) state_open = true; // SET_CONTEXT/SH/UCONFIG_REG (+ indexed)
			else if (op == 0x2d || op == 0x27 || op == 0x26 || op == 0x24 || op == 0x25 || op == 0x2c || op == 0x38 || op == 0x35 || op == 0x15 || op == 0x16) state_open = false; // draws, dispatches
			const uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;
			if (op == 0x37 && len >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
			else if (op == 0x49 && len >= 6) written.push_back((p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u));
			else if ((op == 0x47 || op == 0x1e) && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
			else if (op == 0x22 && len >= 5) cond_end = std::max(cond_end, i + len + p[4]); // COND_EXEC: the next EXEC_COUNT dwords
			else if (op == 0x20 && len >= 2) pred = ((p[1] >> 16u) & 7u) != 0;                // SET_PREDICATION: PRED_OP 0 clears
			else if (op == 0x12 && len >= 2) depth += (p[1] == 1u) ? 1 : (p[1] == 2u && depth > 0) ? -1 : 0; // CLEAR_STATE push / pop
			else if (i >= from && ((op == 0x3c && len >= 6) || (op == 0x93 && len >= 9)) && ((p[1] >> 4u) & 1u) != 0) {
				const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
				const bool     cand  = !(label >= l0 && label < l0 + kLabelsBytes) && std::find(written.begin(), written.end(), label) == written.end() &&
				                  covered_sorted(*pm, label & ~7ull, 8) && !wait_satisfied(p, op == 0x93);
				if (cand) {
					const int why = i < cond_end ? 0 : pred ? 1 : depth > 0 ? 2 : -1;
					if (why < 0) {
						t_xh_cut_midstate = state_open;
						return i;
					}
#ifndef BC5_LEAN
					g_xh.refused[why]++;
#endif
				}
			}
		}
		i += len;
	}
	return -1;
}
// The parts of a flattened or held buffer are host copies; the soft CP replays a buffer's CPU-side packets after its job's
// fence, so a part's memory must outlive its job: the last 1024 parts are kept (a dcb is a few KiB).
static std::deque<std::vector<uint32_t>> g_xh_keep;
static void xh_submit_part(const uint32_t* b, uint32_t n, bool copy = true) { // through the usual path: the tracker, then submit_split
	if (n == 0) return;
	if (copy) {
		g_xh_keep.emplace_back(b, b + n);
		if (g_xh_keep.size() > 1024) g_xh_keep.pop_front();
		b = g_xh_keep.back().data();
	}
	if (!chain_on()) SoftCp::clear_gpu_executed();
	piece_check(b, n, "dcb");
	submit_split(b, n, "dcb");
	chain_flush(1); // ADR 0010: the part reaches the kernel now; a part left in the thread's chain is neither pending nor done, so a
	               // writer it holds is invisible to the acb gate, and the flip's wait would never flush it (HT2: the cycle on 0x2000008300)
}
// Takes the held items in order while their wait is met; with `block`, waits for each (the title's flip). False: an
// item is still held (not blocking).
static bool xh_flush(bool block) {
	while (!g_xh_held.empty()) {
		if (g_xh_held.front().flip) { // a queued flip: its turn, everything before it is submitted
			const XhItem f = g_xh_held.front();
			g_xh_held.pop_front();
			if (f.f_index >= 0 && f.f_index < 64) Bc5Gc::g_flip_pending[f.f_index]--; // the early mark: SubmitEopFlip sets its own
#ifndef BC5_LEAN
			g_xh.flips_replayed++;
			xh_hist_flip(SoftCp::now_ns() - f.t0);
#endif
			t_xh_replaying_flip = true;
			if (g_xh_flip_replay != nullptr) g_xh_flip_replay(f.f_handle, f.f_index, f.f_mode, f.f_arg);
			t_xh_replaying_flip = false;
			continue;
		}
		XhItem& it = g_xh_held.front();
		const uint32_t n = static_cast<uint32_t>(it.buf.size());
		while (it.pos < n) {
			const int64_t c = xh_find_cut(it.buf.data(), n, it.pos);
			if (c < 0) { // no unmet wait left
				xh_submit_part(it.buf.data() + it.pos, n - it.pos);
				it.pos = n;
				break;
			}
			if (static_cast<uint32_t>(c) > it.pos) { // the part before the next unmet wait
				xh_submit_part(it.buf.data() + it.pos, static_cast<uint32_t>(c) - it.pos);
				it.pos = static_cast<uint32_t>(c);
				it.cuts++;
#ifndef BC5_LEAN
				g_xh.cuts++;
				if (t_xh_cut_midstate) g_xh.cuts_midstate++;
				if (it.cuts > g_xh.recuts_max) g_xh.recuts_max = it.cuts;
#endif
				it.t0 = SoftCp::now_ns();
			}
			// the item's head is an unmet wait
			const uint32_t* p    = it.buf.data() + it.pos;
			const bool      is64 = ((p[0] >> 8u) & 0xffu) == 0x93;
			if (!block) {
#ifndef BC5_LEAN
				if (SoftCp::now_ns() - it.t0 >= 1'000'000'000ull) goto recorder;
#endif
				return false;
			}
			{
				[[maybe_unused]] const uint64_t tw = SoftCp::now_ns();
#ifndef BC5_LEAN
				g_xh.flip_waits++;
				bool long_said = false;
#endif
				while (!wait_satisfied(p, is64)) {
#ifndef BC5_LEAN
					const uint64_t waited = SoftCp::now_ns() - tw;
					if (!long_said && waited >= 33'000'000ull) { // longer than a frame at 30 fps
						long_said = true;
						const uint64_t k = ++g_xh.flip_long;
						if (k <= 64) {
							const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
							char           pend[160];
							describe_pending(label, pend, sizeof(pend));
							journal("xh439: the flip waits on a held dcb part longer than a frame: label 0x%" PRIx64 " fn %u ref 0x%x value 0x%x; pending writes: %s (%" PRIu64 " such)\n", label, p[1] & 7u, p[4],
							        *reinterpret_cast<const volatile uint32_t*>(label), pend, k);
						}
					}
					if (SoftCp::now_ns() - it.t0 >= 1'000'000'000ull) goto recorder;
#endif
					std::this_thread::sleep_for(std::chrono::microseconds(20));
				}
			}
			// met: the wait is the next part's first packet; the next cut is searched after it
			{
				const uint32_t h   = p[0];
				const uint32_t len = ((h >> 16u) & 0x3fffu) + 2;
				const int64_t  c2  = xh_find_cut(it.buf.data(), n, it.pos + len);
				const uint32_t end = c2 < 0 ? n : static_cast<uint32_t>(c2);
#ifndef BC5_LEAN
				xh_hist(SoftCp::now_ns() - it.t0);
				if (!wait_satisfied(p, is64)) g_xh.early++;
#endif
				xh_submit_part(it.buf.data() + it.pos, end - it.pos);
				it.pos = end;
				if (c2 >= 0) {
					it.cuts++;
#ifndef BC5_LEAN
					g_xh.cuts++;
					if (t_xh_cut_midstate) g_xh.cuts_midstate++;
					if (it.cuts > g_xh.recuts_max) g_xh.recuts_max = it.cuts;
#endif
					it.t0 = SoftCp::now_ns();
				}
			}
		}
		g_xh_held.pop_front();
	}
	return true;
#ifndef BC5_LEAN
recorder: { // the 1-s recorder (a test safety): the wait's facts, a CPU write that meets it, the stop
	XhItem&         it    = g_xh_held.front();
	const uint32_t* p     = it.buf.data() + it.pos;
	const bool      is64  = ((p[0] >> 8u) & 0xffu) == 0x93;
	const uint64_t  label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
	char            pend[160];
	describe_pending(label, pend, sizeof(pend));
	journal("xh439 recorder: a held dcb part waited 1 s: label 0x%" PRIx64 " fn %u ref 0x%x value 0x%x, item of %zu dwords at %u (%u cuts, %s), %zu items held; pending writes: %s; met by a CPU write, the run stops (exit 89)\n",
	        label, p[1] & 7u, p[4], *reinterpret_cast<const volatile uint32_t*>(label), it.buf.size(), it.pos, it.cuts, it.behind ? "queued behind" : "a cut rest", g_xh_held.size(), pend);
	const uint64_t ref = is64 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
	if (is64) *reinterpret_cast<volatile uint64_t*>(label) = ref;
	else *reinterpret_cast<volatile uint32_t*>(label) = static_cast<uint32_t>(ref);
	{ // what the acb gate holds, and the labels the held part releases (the cycle, if one crosses the cut)
		const uint64_t ul = g_unready_label.load();
		char           up[160];
		describe_pending(ul, up, sizeof(up));
		std::string rel;
		bool        ul_held = false, ul_sub = false;
		auto scan = [&](uint32_t from, uint32_t to, bool held) {
			for (uint32_t i = from; i < to && i < it.buf.size();) {
				const uint32_t h = it.buf[i], type = h >> 30u;
				uint32_t       l = 1;
				if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
				const uint32_t  op = (h >> 8u) & 0xffu;
				const uint32_t* q  = it.buf.data() + i;
				uint64_t        w  = 0;
				if (type == 3 && op == 0x49 && l >= 6) w = (q[3] & ~3u) | (static_cast<uint64_t>(q[4] & 0xffffu) << 32u);
				else if (type == 3 && op == 0x37 && l >= 4) w = (q[2] & ~3u) | (static_cast<uint64_t>(q[3] & 0xffffu) << 32u);
				if (w != 0) {
					if (w == ul) (held ? ul_held : ul_sub) = true;
					if (held && rel.size() < 600) { char b[40]; std::snprintf(b, sizeof(b), " %u:0x%" PRIx64, i, w); rel += b; }
				}
				i += l;
			}
		};
		scan(0, it.pos, false);
		scan(it.pos, static_cast<uint32_t>(it.buf.size()), true);
		journal("xh439 recorder: the acb gate holds a buffer at its wait on 0x%" PRIx64 " (pending writes: %s); that label is released %s; the held part releases:%s\n", ul, up,
		        ul_held ? "IN THE HELD PART (a cycle across the cut)" : ul_sub ? "in this item's submitted part" : "not in this item", rel.c_str());
	}
	xh_report(true);
	std::fprintf(stderr, "[bc5] exp 0439 (tag xh439): the 1-s recorder stopped the run (label 0x%" PRIx64 ")\n", label);
	std::fflush(nullptr);
	std::_Exit(89);
}
#endif
}
// The title's flip with parts held: queued behind them; true = deferred (the caller returns).
static bool xh_defer_flip(int handle, int index, int mode, int64_t arg, void (*replay)(int, int, int, int64_t)) {
	static const bool flip_item = [] {
		const char* e = std::getenv("BC5_0439_XH_FLIP");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	if (!flip_item || !xh_on() || t_xh_replaying_flip || !on_game_thread()) return false; // BC5_0439_XH_FLIP=0: the drain form
	xh_flush(false); // what is met goes first
	if (g_xh_held.empty()) return false; // nothing held: the flip as before
	g_xh_flip_replay = replay;
	XhItem f;
	f.flip     = true;
	f.f_handle = handle, f.f_index = index, f.f_mode = mode, f.f_arg = arg;
	f.t0       = SoftCp::now_ns();
	if (index >= 0 && index < 64) Bc5Gc::g_flip_pending[index]++; // the buffer is being flipped from now on, as with FLIP_DEFER
	g_xh_held.push_back(std::move(f));
#ifndef BC5_LEAN
	g_xh.flips_queued++;
	xh_report();
#endif
	return true;
}
// The title's dcb on its own thread: queued whole behind a held item, or cut at its first unmet cross-queue wait.
static void xh_dcb(const uint32_t* ib, uint32_t num_dwords) {
#ifndef BC5_LEAN
	g_xh.dcbs++;
#endif
	xh_flush(false); // what is held and now met goes first
	std::vector<uint32_t>              flat;
	std::vector<bc5::ib_chain::FlatSeg> segs;
	const uint32_t*                    b = ib;
	uint32_t                           n = num_dwords;
	if (g_dev) {
		const auto pm = g_dev->sorted_mappings();
		const auto fr = bc5::ib_chain::flatten(std::span<const uint32_t>(ib, num_dwords), [&pm](uint64_t a, uint64_t bytes) { return covered_sorted(*pm, a, bytes); }, flat, segs);
		if (fr == bc5::ib_chain::FlatResult::Flattened) {
			b = flat.data();
			n = static_cast<uint32_t>(flat.size());
#ifndef BC5_LEAN
			g_xh.flattened++;
#endif
		}
#ifndef BC5_LEAN
		else if (fr == bc5::ib_chain::FlatResult::Refused) g_xh.flat_refused++;
#endif
	}
	if (!g_xh_held.empty()) { // behind what is held: the GFX order is the title's order
		XhItem it;
		it.buf.assign(b, b + n);
		it.t0     = SoftCp::now_ns();
		it.behind = true;
		g_xh_held.push_back(std::move(it));
#ifndef BC5_LEAN
		g_xh.behind++;
		xh_report();
#endif
		return;
	}
	const int64_t c = xh_find_cut(b, n, 0);
	if (c < 0) { // nothing to hold: the buffer as it came (the guest's own layout)
		xh_submit_part(ib, num_dwords, false); // guest memory, as without the switch
#ifndef BC5_LEAN
		xh_report();
#endif
		return;
	}
	xh_submit_part(b, static_cast<uint32_t>(c)); // the head
	XhItem it;
	it.buf.assign(b + c, b + n);
	it.t0   = SoftCp::now_ns();
	it.cuts = 1;
	g_xh_held.push_back(std::move(it));
#ifndef BC5_LEAN
	g_xh.cut_dcbs++;
	g_xh.cuts++;
	if (t_xh_cut_midstate) g_xh.cuts_midstate++;
	if (g_xh.recuts_max < 1) g_xh.recuts_max = 1;
	xh_report();
#endif
	xh_flush(false); // an item whose wait met meanwhile goes now
}
// ---- end of exp 0439 (tag xh439)

'''

# the code before the title's submit entry (after piece_check and submit_split)
rep("static void submit(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n",
    CODE + "static void submit(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n")
# the entry: a dcb on the title's thread goes through xh439
rep("\tconst ChainInSubmit in_submit(chain_cross()); // ADR 0010 section B\n\tpiece_check(ib, num_dwords, kind);\n\tif (std::strcmp(kind, \"ring\") == 0) {\n",
    "\tconst ChainInSubmit in_submit(chain_cross()); // ADR 0010 section B\n"
    "\tif (xh_on() && std::strcmp(kind, \"dcb\") == 0 && on_game_thread()) { // exp 0439 (tag xh439)\n"
    "\t\txh_dcb(ib, num_dwords);\n"
    "\t\treturn;\n"
    "\t}\n"
    "\tpiece_check(ib, num_dwords, kind);\n\tif (std::strcmp(kind, \"ring\") == 0) {\n")
# the flip: the held dcb parts go first, waited for (the flip's EOP comes after the dcb's end on the console)
rep("static KYTY_SYSV_ABI int SubmitEopFlip(int handle, int index, int flip_mode, int64_t flip_arg,\n                                       void* unk) {\n\tPRINT_NAME();\n",
    "static KYTY_SYSV_ABI int SubmitEopFlip(int handle, int index, int flip_mode, int64_t flip_arg,\n                                       void* unk) {\n\tPRINT_NAME();\n"
    "\tif (Bc5Gc::Direct::xh_defer_flip(handle, index, flip_mode, flip_arg, [](int h, int i, int m, int64_t a) { SubmitEopFlip(h, i, m, a, nullptr); })) // exp 0439 (tag xh439)\n"
    "\t\treturn 0;\n")
rep("static void dc439_flip(int index) {\n",
    "static void dc439_flip(int index) {\n"
    "\tif (xh_on() && !g_xh_held.empty()) { // exp 0439 (tag xh439): the held dcb parts before the flip, in order\n"
    "\t\tconst ChainInSubmit in_submit(chain_cross());\n"
    "\t\txh_flush(true);\n"
    "\t}\n")
rep("static void dc439_flip(int) {}\n", "static void dc439_flip(int) {}\nstatic bool xh_defer_flip(int, int, int, int64_t, void (*)(int, int, int, int64_t)) { return false; } // exp 0439 (tag xh439)\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkxh439: patched', U)
