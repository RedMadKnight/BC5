#!/usr/bin/env python3
# BC5 exp 0448 (tag cs448, 2026-11-28): a census-only private build of the LIVE shared tree (unit b479b513), normal
# build only: every edit is under `#ifndef BC5_LEAN`, so the lean unit compiles as the live one. Default behaviour is
# the live tree's. Four parts:
#   a  per posted dcb replay, counted per 10 s by: the site that posted it (the guard at the end of Direct::submit,
#      the chain's own submit by its owner / by another thread / closed by a flip, chain_end, the push itself, a replay
#      outside the chain slot); whether the buffer's own Direct::submit appended a chain segment (of the buffer itself,
#      or only of another pointer, e.g. a rebuilt copy); whether marks for the buffer were produced during its own
#      submit; whether marks that covered it were cleared earlier, during its own submit, by a post that carried no
#      replay of it (claim 4's population exactly), and by which site; the marks the replay runs with (empty, covering
#      the buffer, non-empty and not covering it); behind a failed job or not. Also Direct::submit's early returns.
#   b  CPU writes of DATA_SEL 3 timestamps per 10 s, every single write, by the same key of the replay that made them
#      (or "outside a dcb replay").
#   c  the render size per 10 s: the colour-target sizes the draw buffers set, by a scan of each dcb and the buffers
#      it chains or calls, SET_CONTEXT_REG and the LOAD_CONTEXT_REG tables (the port of exp 0439's kit scan, tags
#      sc111-sc113; every read of guest memory through process_vm_readv, which cannot fault).
#   d  exp 0439's slot-field fix (claim 4; sf439's second form) behind BC5_0439_SF_GUARD. In THIS build the word is
#      off unless "1" (in exp 0439's own build it was on unless "0"), so one binary gives both arms and its default is
#      the live behaviour. Every census line says which arm ran.
# Second form (2026-11-29, after the first run's table):
#   e  one more bit per posted replay: a submit of this slot's chain was in flight on a thread when the replay was
#      posted (the chain submit takes the segments out under the slot's lock, submits without it, and adds the marks
#      after: a push or chain_end in that window posts the replay without them).
#   f  the candidate fix for that, behind BC5_0448_POST_AFTER_FLIGHT, off unless "1": the push, chain_end and the
#      guard do not post while a submit of the slot's chain is in flight; the submit's own tail posts when it
#      returns, with the marks.
#   c'' (third form, 2026-11-29) the draws per bound target: at every draw packet the scan adds one draw, and its
#      vertex or index count when the packet carries it, to the pair (colour target 0 size, depth size) bound at
#      that point of the scan. One more journal line per 10 s, "cs448 draws". It answers which target a title
#      draws its scene into; the first two forms counted only the dcbs that SET a size.
#   c' the size scan follows a chained buffer (bit 20 of the size dword) at the caller's depth and ends the
#      caller's buffer there, as the live soft CP does; only calls count against the depth. The first form recursed
#      and stopped at depth 8, which is 8 pieces of the third title's 73-piece chain.
# Lines in the journal start with "cs448". Cost: the scan copies every dcb once more per submit; this build is for
# counting, never for fps.
# Usage: python3 mkcs448.py <bc5LleAgc.cpp>      (edits in place; refuses an anchor that is not found exactly once)
import sys

U = sys.argv[1]
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag cs448)' not in s and '(tag sf439)' not in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')
n_if0, n_end0 = s.count('\n#if'), s.count('\n#endif')
edits = 0


def rep(a, b):
    global s, edits
    assert s.count(a) == 1, (a[:90], s.count(a))
    s = s.replace(a, b)
    edits += 1


def lean(body, old=None):
    """body for the normal build; old (or nothing) for lean."""
    if old is None:
        return '#ifndef BC5_LEAN\n' + body + '#endif\n'
    return '#ifndef BC5_LEAN\n' + body + '#else\n' + old + '#endif\n'


# ---- SoftCp: the state, the marks note, the census and the timestamp count ----
rep('static thread_local std::vector<GpuDone> t_gpu_done; // the IB and its INDIRECT_BUFFER targets\n',
    'static thread_local std::vector<GpuDone> t_gpu_done; // the IB and its INDIRECT_BUFFER targets\n' + lean('''// ---- exp 0448 (tag cs448): the census of posted dcb replays (normal build only) ----
// A replay's tag: bit 0 its own submit appended a chain segment of the buffer, bit 1 marks for the buffer were made
// during its own submit, bit 2 its own submit appended a segment of another pointer, bit 3 the buffer of the push is
// not the one Direct::submit last ran on this thread; bits 4-6 the posting site; bits 7-9 the site whose post cleared
// marks covering it during its own submit (0: none); bits 10-11 the marks it runs with; bit 12 behind a failed job; bit 13 a submit of the slot's chain was in flight at the post.
struct Cs448Cur {
	const uint32_t* buf = nullptr;
	uint32_t        n   = 0;
	bool            seg = false, marked = false, seg_other = false;
};
static thread_local Cs448Cur t_cs448_cur;      // the buffer Direct::submit is in (or last was in) on this thread
static thread_local uint32_t t_cs448_tag = 0;  // of the replay about to run, set by its poster (0: outside the chain slot)
static thread_local uint32_t t_cs448_key = ~0u; // the key of the dcb replay running on this thread (~0: none)
static std::atomic<uint64_t> g_cs448_early {0}, g_cs448_dcb {0}, g_cs448_t0 {0};
static std::atomic<int>      g_cs448_fix {-1}; // the slot-field fix's arm, for the lines
static std::atomic<int>      g_cs448_paf {-1}; // the post-after-flight arm, for the lines
static std::mutex            g_cs448_mu;
static std::map<uint32_t, uint64_t> g_cs448_cells, g_cs448_ts; // key -> replays; key -> DATA_SEL 3 writes (~0: outside)
static void cs448_note_marks(const uint32_t* b) {
	Cs448Cur& c = t_cs448_cur;
	if (c.buf != nullptr && b >= c.buf && b < c.buf + c.n) c.marked = true;
}
static uint32_t cs448_push_flags(const uint32_t* dwords) { // at the push, right after the buffer's own Direct::submit
	const Cs448Cur& c = t_cs448_cur;
	if (c.buf != dwords) return 8u;
	return (c.seg ? 1u : 0u) | (c.marked ? 2u : 0u) | (c.seg_other ? 4u : 0u);
}
static std::string cs448_name(uint32_t key) {
	if (key == ~0u) return "outside-a-dcb-replay";
	static const char* const site[8] = {"no-slot", "guard", "chain-owner", "chain-other-thread", "chain-end", "push", "chain-flip", "?"};
	static const char* const cls[4]  = {"marks-empty", "marks-cover", "marks-not-covering", "?"};
	std::string o = site[(key >> 4u) & 7u];
	o += (key & 8u) != 0 ? ",other-buffer" : (key & 1u) != 0 ? ",own-seg" : (key & 4u) != 0 ? ",seg-of-another-pointer" : ",no-seg";
	o += (key & 2u) != 0 ? ",own-marks" : ",no-own-marks";
	if (((key >> 7u) & 7u) != 0) {
		o += ",cleared-by-";
		o += site[(key >> 7u) & 7u];
	}
	o += ",";
	o += cls[(key >> 10u) & 3u];
	if ((key & 0x1000u) != 0) o += ",failed-job";
	if ((key & 0x2000u) != 0) o += ",submit-in-flight";
	return o;
}
static void cs448_census(const char* kind, const uint32_t* buf) {
	uint32_t key = t_cs448_tag;
	t_cs448_tag  = 0;
	t_cs448_key  = ~0u;
	if (kind == nullptr || std::strcmp(kind, "dcb") != 0) return;
	uint32_t cls = t_gpu_done.empty() ? 0u : 2u;
	for (const auto& g: t_gpu_done) {
		if (buf >= g.buf && buf < g.buf + g.done.size()) {
			cls = 1u;
			break;
		}
	}
	key |= cls << 10u;
	t_cs448_key = key;
	g_cs448_dcb++;
	const uint64_t now = now_ns();
	std::string    cells, ts;
	uint64_t       dcb = 0, early = 0;
	{
		std::lock_guard lk(g_cs448_mu);
		g_cs448_cells[key]++;
		uint64_t t0 = g_cs448_t0.load();
		if (t0 == 0) {
			g_cs448_t0.store(now);
			return;
		}
		if (now - t0 < 10'000'000'000ull) return;
		g_cs448_t0.store(now);
		char t[48];
		for (const auto& [k, c]: g_cs448_cells) {
			std::snprintf(t, sizeof t, "=%" PRIu64, c);
			cells += " [" + cs448_name(k) + "]" + t;
		}
		for (const auto& [k, c]: g_cs448_ts) {
			std::snprintf(t, sizeof t, "=%" PRIu64, c);
			ts += " [" + cs448_name(k) + "]" + t;
		}
		g_cs448_cells.clear();
		g_cs448_ts.clear();
		dcb   = g_cs448_dcb.exchange(0);
		early = g_cs448_early.exchange(0);
	}
	const int fix = g_cs448_fix.load(), paf = g_cs448_paf.load();
	Direct::journal("cs448 replays (exp 0448): 10 s, slot-field fix %s, post-after-flight %s: dcb replays %" PRIu64 ", submit early returns %" PRIu64 ":%s\\n", fix == 1 ? "ON" : fix == 0 ? "off" : "unread",
	                paf == 1 ? "ON" : paf == 0 ? "off" : "unread", dcb, early,
	                cells.c_str());
	Direct::journal("cs448 ts3 (exp 0448): 10 s, slot-field fix %s: CPU writes of DATA_SEL 3 timestamps by the replay that made them:%s\\n", fix == 1 ? "ON" : fix == 0 ? "off" : "unread",
	                ts.empty() ? " none" : ts.c_str());
}
static void cs448_ts3() { // one CPU write of a DATA_SEL 3 timestamp
	std::lock_guard lk(g_cs448_mu);
	g_cs448_ts[t_cs448_key]++;
}
'''))
rep('\tt_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {',
    lean('\tcs448_note_marks(buf); // exp 0448 (tag cs448)\n') + '\tt_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {')
rep('\t\tt_gpu_done.erase(it);\n\t\tt_gpu_done.push_back(std::move(h));\n',
    '\t\tt_gpu_done.erase(it);\n\t\tt_gpu_done.push_back(std::move(h));\n' + lean('\t\tcs448_note_marks(orig); // exp 0448 (tag cs448)\n'))
# the timestamp writer stands above the census in the unit: its count is declared ahead (the box's first build of
# this script stopped on the use before the declaration)
WTS = 'static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {\n'
rep(WTS, lean('static void cs448_ts3(); // exp 0448 (tag cs448): defined with the census, below\n') + WTS)
rep('\t\tcase 3:\n\t\t\tif (r3gpu().ts100) {', lean('\t\tcase 3:\n\t\t\tcs448_ts3(); // exp 0448 (tag cs448)\n', '\t\tcase 3:\n') + '\t\t\tif (r3gpu().ts100) {')
rep('\tt_cur_kind = kind;\n\texecute(buf, num_dwords, 0);\n',
    '\tt_cur_kind = kind;\n' + lean('\tcs448_census(kind, buf); // exp 0448 (tag cs448)\n') + '\texecute(buf, num_dwords, 0);\n' + lean('\tt_cs448_key = ~0u; // exp 0448 (tag cs448)\n'))

# ---- the chain slot: the replay's tag, the generation, the orphaned marks, the fix's field ----
rep('\tuint64_t pub = 0; // exp 0417 (BC5_R3_EOP_STAT): the running number of this chained EOP publication, 0 when not counted\n};',
    '\tuint64_t pub = 0; // exp 0417 (BC5_R3_EOP_STAT): the running number of this chained EOP publication, 0 when not counted\n' +
    lean('\tuint32_t cs448 = 0, cs448_gen = 0; // exp 0448 (tag cs448): the census tag; the slot\'s submit count at the push\n') + '};')
rep('\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)\n',
    '\tbool                         ng_marked = false; // exp 0438 (ngcount): counted in g_ng_live (under mu)\n' + lean('''	// exp 0448 (tag cs448), all under mu: the owner's Direct::submit count; marks cleared by a post that carried no replay
	// of their buffer (buffer, dwords, the slot's submit count then, the site); exp 0439's slot-field fix's note
	struct Cs448Orphan {
		const uint32_t* buf;
		size_t          n;
		uint32_t        gen, site;
	};
	uint32_t                 cs448_gen = 0;
	std::vector<Cs448Orphan> cs448_orph;
	bool                     sf439_push_pending = false; // the owner's push of the buffer just submitted is to come
	uint32_t                 cs448_flight = 0; // chain submits of this slot between taking the segments and adding the marks
'''))
rep('static void chain_post_soft_locked(ChainSlot& s) {\n\tif (s.soft.empty()) return;\n',
    lean('''// exp 0448 (tag cs448): the site of the next chain_post_soft_locked on this thread; the fix's word and the owner's note
static thread_local uint32_t t_cs448_site = 7;
static thread_local bool     t_sf439_push_follows = false; // set by submit_ib_packet / submit_raw around Direct::submit
static bool sf439_guard_on() { // exp 0439's slot-field fix (claim 4): in this census build off unless "1"
	static const bool v = [] {
		const char* e  = std::getenv("BC5_0439_SF_GUARD");
		const bool  on = e != nullptr && e[0] == '1' && e[1] == 0;
		SoftCp::g_cs448_fix.store(on ? 1 : 0);
		return on;
	}();
	return v;
}
static bool cs448_clears(const ChainSlot& s) { return !s.in_submit && !(sf439_guard_on() && s.sf439_push_pending); }
static bool cs448_paf_on() { // the candidate fix of the post race: off unless "1"
	static const bool v = [] {
		const char* e  = std::getenv("BC5_0448_POST_AFTER_FLIGHT");
		const bool  on = e != nullptr && e[0] == '1' && e[1] == 0;
		SoftCp::g_cs448_paf.store(on ? 1 : 0);
		return on;
	}();
	return v;
}
// true: a post from the push, chain_end or the guard waits for the chain submit in flight (its tail posts)
static bool cs448_hold(const ChainSlot& s) { return cs448_paf_on() && s.cs448_flight != 0; }
static void cs448_tag_and_orphans(ChainSlot& s) { // caller holds s.mu; before the replays are posted and the marks cleared
	const uint32_t site = t_cs448_site & 7u;
	t_cs448_site        = 7;
	for (ChainSoft& e: s.soft) {
		uint32_t by = 0;
		for (auto it = s.cs448_orph.rbegin(); it != s.cs448_orph.rend(); ++it) {
			if (it->gen == e.cs448_gen && e.dwords >= it->buf && e.dwords < it->buf + it->n) {
				by = it->site;
				break;
			}
		}
		e.cs448 = (e.cs448 & 0xfu) | (site << 4u) | (by << 7u) | (s.cs448_flight != 0 && site != 2 && site != 3 && site != 6 ? 0x2000u : 0u);
	}
	if (!cs448_clears(s)) return;
	for (const auto& g: s.marks) { // a mark entry no replay of this post takes with it is lost here
		bool taken = false;
		for (const ChainSoft& e: s.soft) {
			if ((e.dwords >= g.buf && e.dwords < g.buf + g.done.size()) || (g.buf >= e.dwords && g.buf < e.dwords + e.n)) {
				taken = true;
				break;
			}
		}
		if (!taken) s.cs448_orph.push_back({g.buf, g.done.size(), s.cs448_gen, site});
	}
	if (s.cs448_orph.size() > 512) s.cs448_orph.erase(s.cs448_orph.begin(), s.cs448_orph.begin() + 256);
}
''') + 'static void chain_post_soft_locked(ChainSlot& s) {\n\tif (s.soft.empty()) return;\n' + lean('\tcs448_tag_and_orphans(s); // exp 0448 (tag cs448)\n'))
rep('\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n\t\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417\n',
    '\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n' +
    lean('\t\t\tSoftCp::t_cs448_tag = e.cs448 | (failed ? 0x1000u : 0u); // exp 0448 (tag cs448)\n') + '\t\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417\n')
rep('\ts.soft.clear();\n\tif (!s.in_submit) s.marks.clear();\n',
    '\ts.soft.clear();\n' + lean('\tif (cs448_clears(s)) s.marks.clear(); // exp 0448 (tag cs448): the live rule, or exp 0439\'s fix when its word is 1\n', '\tif (!s.in_submit) s.marks.clear();\n'))
# the posting sites
rep('\t\tSoftCp::t_gpu_done.clear();\n\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n\t}\n}\nstatic void chain_flush(int why) {',
    '\t\tSoftCp::t_gpu_done.clear();\n' + lean('\t\tt_cs448_site = why == 5 ? 6 : foreign ? 3 : 2; // exp 0448 (tag cs448)\n') +
    '\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n\t}\n}\nstatic void chain_flush(int why) {')
rep('\ts.soft.push_back({dwords, n, kind});\n\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s); // nothing of the buffer is held back (flushed at a wait, or never appended)\n',
    '\ts.soft.push_back({dwords, n, kind});\n' + lean('''	s.soft.back().cs448     = SoftCp::cs448_push_flags(dwords); // exp 0448 (tag cs448)
	s.soft.back().cs448_gen = s.cs448_gen;
	s.sf439_push_pending    = false; // exp 0439's fix: the pending push is this one
	t_cs448_site            = 5;
''') + '\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s); // nothing of the buffer is held back (flushed at a wait, or never appended)\n')
rep('\t\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n\t\t}\n\t\tif (over) chain_flush(10);',
    lean('\t\t\tt_cs448_site = 4; // exp 0448 (tag cs448)\n') + '\t\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n\t\t}\n\t\tif (over) chain_flush(10);')
FLY = '\t\tmine.buf.swap(c.buf);\n\t\tmine.segs.swap(c.segs);\n'
rep(FLY, FLY + lean('\t\ts.cs448_flight++; // exp 0448 (tag cs448): in flight until the marks are added below\n'))
LAND = '\t{ // exp 0430 F10: its writes are registered now\n\t\tstd::lock_guard lk(s.mu);\n\t\ts.f10_flight.clear();\n'
LAND2 = '\t\tSoftCp::t_gpu_done.clear();\n'
rep('\tif (s.cross) { // section B.4: the marks this submission produced belong to the slot; replays wait for the chain to be empty\n\t\tstd::lock_guard lk(s.mu);\n',
    lean('\tif (!s.cross) { // exp 0448 (tag cs448): the flight ends here for a slot that keeps no marks\n\t\tstd::lock_guard lk(s.mu);\n\t\ts.cs448_flight--;\n\t}\n') +
    '\tif (s.cross) { // section B.4: the marks this submission produced belong to the slot; replays wait for the chain to be empty\n\t\tstd::lock_guard lk(s.mu);\n' +
    lean('\t\ts.cs448_flight--; // exp 0448 (tag cs448): the marks are added under this lock, below\n'))
rep('\t\tstd::lock_guard lk(s->mu);\n\t\ts->in_submit = true;\n', '\t\tstd::lock_guard lk(s->mu);\n\t\ts->in_submit = true;\n' + lean('\t\ts->cs448_gen++; // exp 0448 (tag cs448)\n'))
rep('\t\t\ts->in_submit = false;\n\t\t\ts->marks.insert(s->marks.end(), SoftCp::t_gpu_done.begin(), SoftCp::t_gpu_done.end());\n',
    '\t\t\ts->in_submit = false;\n' + lean('\t\t\tif (t_sf439_push_follows) s->sf439_push_pending = true; // exp 0439\'s fix (tag cs448): before any post can clear\n\t\t\tt_cs448_site = 1;\n') +
    '\t\t\ts->marks.insert(s->marks.end(), SoftCp::t_gpu_done.begin(), SoftCp::t_gpu_done.end());\n')
PUSH_COPY = '\ts.soft.push_back({owned->data(), n, kind, owned, eop_stat_on() ? g_eop_stat_pub.fetch_add(1, std::memory_order_relaxed) + 1 : 0}); // exp 0417: its running number\n'
rep(PUSH_COPY, PUSH_COPY + lean('\tt_cs448_site = 7; // exp 0448 (tag cs448): the push of a host-made replay\n'))
# a segment of the buffer Direct::submit is in
rep('\t\t\t\tc.segs.push_back(std::move(seg));\n', '\t\t\t\tc.segs.push_back(std::move(seg));\n' + lean('''				if (!host_built) { // exp 0448 (tag cs448)
					SoftCp::Cs448Cur& cc = SoftCp::t_cs448_cur;
					if (cc.buf != nullptr && ib >= cc.buf && ib < cc.buf + cc.n) cc.seg = true;
					else cc.seg_other = true;
				}
'''))

# ---- Direct::submit: the buffer it is in, the early returns, the size scan ----
rep('static void submit(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\tmem_line_start(); // experiment 0401 series e3\n',
    lean('''// ---- exp 0448 (tag cs448): the render size, by a scan of the colour targets a dcb and its chained / called buffers set ----
// (the port of exp 0439's kit scan, tags sc111-sc113; guest memory only through process_vm_readv)
static bool cs448_read(uint64_t a, uint32_t dwords, std::vector<uint32_t>& out) {
	if (a == 0 || dwords == 0 || dwords > (1u << 20u)) return false;
	out.resize(dwords);
	struct iovec l {out.data(), static_cast<size_t>(dwords) * 4u}, r {reinterpret_cast<void*>(a), static_cast<size_t>(dwords) * 4u};
	return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(static_cast<size_t>(dwords) * 4u);
}
struct Cs448Size {
	std::set<uint64_t> colour;         // (w << 32 | h) of every CB_COLORn_ATTRIB2 set
	uint32_t           w0 = 0, h0 = 0; // the largest colour target 0
	uint32_t           dw = 0, dh = 0; // the largest depth size
	uint32_t           budget = 4096;  // buffers followed
	// the third form: the target bound at this point of the scan, and the draws made into each bound pair
	uint64_t cur_c = 0, cur_d = 0; // (w << 32 | h) of colour target 0 and of the depth target, 0: none set yet in this dcb
	struct Draws {
		uint64_t draws = 0, indirect = 0, verts = 0;
	};
	std::map<std::pair<uint64_t, uint64_t>, Draws> by_target;
};
static void cs448_scan(const uint32_t* b, size_t n, int depth, Cs448Size& z) {
	for (size_t i = 0; i < n;) {
		const uint32_t h = b[i], type = h >> 30u, op = (h >> 8u) & 0xffu;
		size_t         len = 1;
		if (type == 3 || type == 0) {
			const uint32_t c = (h >> 16u) & 0x3fffu;
			len              = c == 0x3fffu ? 1 : c + 2;
		}
		if (i + len > n) break;
		std::vector<std::pair<uint32_t, uint32_t>> rv; // (context register, value) of this packet
		if (type == 3 && op == 0x69u && len >= 3) {
			for (size_t k = 2; k < len; k++) rv.push_back({(b[i + 1] & 0xffffu) + static_cast<uint32_t>(k - 2), b[i + k]});
		} else if (type == 3 && (op == 0x9fu || op == 0x61u) && len >= 5) { // LOAD_CONTEXT_REG tables
			const uint64_t ta    = (b[i + 1] & ~3u) | (static_cast<uint64_t>(b[i + 2] & 0xffffu) << 32u);
			const uint32_t cnt   = b[i + 4] & 0x3fffu;
			const bool     pairs = op == 0x9fu && (b[i + 3] >> 31u) != 0;
			const uint32_t r0    = b[i + 3] & 0xffffu;
			const uint64_t src   = op == 0x61u ? ta + static_cast<uint64_t>(r0) * 4u : ta;
			const uint32_t dws   = pairs ? 2u * cnt : cnt;
			std::vector<uint32_t> t;
			if (dws <= 8192 && cs448_read(src, dws, t)) {
				for (uint32_t k = 0; k < cnt; k++) rv.push_back(pairs ? std::pair<uint32_t, uint32_t> {t[2 * k] & 0xffffu, t[2 * k + 1]} : std::pair<uint32_t, uint32_t> {r0 + k, t[k]});
			}
		} else if (type == 3 && op == 0x3fu && len == 4 && z.budget != 0) { // INDIRECT_BUFFER: a call, or a chain (bit 20 of the size dword)
			const bool chain = (b[i + 3] & (1u << 20u)) != 0; // a chain runs at the caller's depth and ends the caller's buffer
			if (chain || depth < 3) {
				z.budget--;
				std::vector<uint32_t> t;
				if (cs448_read(b[i + 1] | (static_cast<uint64_t>(b[i + 2] & 0xffffu) << 32u), b[i + 3] & 0xfffffu, t)) cs448_scan(t.data(), t.size(), chain ? depth : depth + 1, z);
				if (chain) return;
			}
		} else if (type == 3 && (op == 0x24u || op == 0x25u || op == 0x27u || op == 0x2cu || op == 0x2du || op == 0x35u || op == 0x38u)) {
			// A draw (the set of backend/include/bc5/full_state.hpp:118-120: DRAW_INDIRECT 0x24, DRAW_INDEX_INDIRECT 0x25,
			// DRAW_INDEX_2 0x27, DRAW_INDIRECT_MULTI 0x2C, DRAW_INDEX_AUTO 0x2D, DRAW_INDEX_OFFSET_2 0x35,
			// DRAW_INDEX_INDIRECT_MULTI 0x38). The count's place: TODO(verify) against Mesa sid.h / radv's emit of each packet:
			// DRAW_INDEX_AUTO body dword 0, DRAW_INDEX_2 body dword 3, DRAW_INDEX_OFFSET_2 body dword 2. An indirect draw has
			// its count in memory the scan does not read: counted as a draw with no vertices.
			auto& d = z.by_target[{z.cur_c, z.cur_d}];
			d.draws++;
			if (op == 0x2du && len >= 3) d.verts += b[i + 1];
			else if (op == 0x27u && len >= 6) d.verts += b[i + 4];
			else if (op == 0x35u && len >= 5) d.verts += b[i + 3];
			else d.indirect++;
		}
		for (const auto& [r, v]: rv) {
			if (r >= 0x3b0u && r <= 0x3b7u && v != 0) z.colour.insert((static_cast<uint64_t>(((v >> 14u) & 0x3fffu) + 1) << 32u) | ((v & 0x3fffu) + 1)); // CB_COLOR0-7_ATTRIB2
			if (r == 0x3b0u) {
				const uint32_t w = ((v >> 14u) & 0x3fffu) + 1, hh = (v & 0x3fffu) + 1;
				z.cur_c          = v != 0 ? (static_cast<uint64_t>(w) << 32u) | hh : 0;
				if (static_cast<uint64_t>(w) * hh > static_cast<uint64_t>(z.w0) * z.h0) {
					z.w0 = w;
					z.h0 = hh;
				}
			}
			if (r == 0x7u) { // DB_DEPTH_SIZE_XY
				const uint32_t w = (v & 0x3fffu) + 1, hh = ((v >> 16u) & 0x3fffu) + 1;
				z.cur_d          = (static_cast<uint64_t>(w) << 32u) | hh;
				if (static_cast<uint64_t>(w) * hh > static_cast<uint64_t>(z.dw) * z.dh) {
					z.dw = w;
					z.dh = hh;
				}
			}
		}
		i += len;
	}
}
static void cs448_size(const uint32_t* ib, uint32_t num_dwords) {
	static std::mutex                   mu;
	static std::map<uint64_t, uint32_t> all, col0, dep; // size -> dcbs
	static uint64_t                     t0 = 0, dcbs = 0, with_colour = 0;
	static std::map<std::pair<uint64_t, uint64_t>, Cs448Size::Draws> draws; // (colour 0 size, depth size) -> the draws made with that pair bound
	Cs448Size                           z;
	std::vector<uint32_t>               top;
	if (!cs448_read(reinterpret_cast<uint64_t>(ib), num_dwords, top)) return;
	cs448_scan(top.data(), top.size(), 0, z);
	std::lock_guard lk(mu);
	dcbs++;
	if (!z.colour.empty()) with_colour++;
	for (const uint64_t k: z.colour) all[k]++;
	if (z.w0 != 0) col0[(static_cast<uint64_t>(z.w0) << 32u) | z.h0]++;
	if (z.dw != 0) dep[(static_cast<uint64_t>(z.dw) << 32u) | z.dh]++;
	for (const auto& [k, d]: z.by_target) {
		auto& a = draws[k];
		a.draws += d.draws;
		a.indirect += d.indirect;
		a.verts += d.verts;
	}
	const uint64_t now = SoftCp::now_ns();
	if (t0 == 0) t0 = now;
	if (now - t0 < 10'000'000'000ull) return;
	t0 = now;
	auto top_of = [](const std::map<uint64_t, uint32_t>& m, size_t lim) {
		std::vector<std::pair<uint32_t, uint64_t>> v;
		for (const auto& [k, c]: m) v.push_back({c, k});
		std::sort(v.rbegin(), v.rend());
		std::string o;
		char        t[64];
		for (size_t k = 0; k < v.size() && k < lim; k++) {
			std::snprintf(t, sizeof t, " %ux%u (%u)", static_cast<uint32_t>(v[k].second >> 32u), static_cast<uint32_t>(v[k].second), v[k].first);
			o += t;
		}
		return o.empty() ? std::string(" none") : o;
	};
	journal("cs448 size (exp 0448): 10 s, %" PRIu64 " dcbs (%" PRIu64 " set a colour target): colour target sizes by the dcbs that set them:%s; the largest colour target 0 per dcb:%s; the largest depth per dcb:%s\\n",
	        dcbs, with_colour, top_of(all, 8).c_str(), top_of(col0, 4).c_str(), top_of(dep, 4).c_str());
	{ // the third form: the draws per bound pair, the 12 pairs with the most draws
		std::vector<std::pair<uint64_t, std::pair<uint64_t, uint64_t>>> v;
		for (const auto& [k, d]: draws) v.push_back({d.draws, k});
		std::sort(v.rbegin(), v.rend());
		std::string o;
		char        t[160];
		for (size_t k = 0; k < v.size() && k < 12; k++) {
			const auto& d = draws[v[k].second];
			std::snprintf(t, sizeof t, " c%ux%u/d%ux%u draws=%" PRIu64 " indirect=%" PRIu64 " verts=%" PRIu64 ";", static_cast<uint32_t>(v[k].second.first >> 32u), static_cast<uint32_t>(v[k].second.first),
			              static_cast<uint32_t>(v[k].second.second >> 32u), static_cast<uint32_t>(v[k].second.second), d.draws, d.indirect, d.verts);
			o += t;
		}
		journal("cs448 draws (exp 0448): 10 s, by the colour target 0 and depth target bound at the draw (0x0: none set yet in the dcb):%s\\n", o.empty() ? " none" : o.c_str());
		draws.clear();
	}
	all.clear();
	col0.clear();
	dep.clear();
	dcbs        = 0;
	with_colour = 0;
}
''') + 'static void submit(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\tmem_line_start(); // experiment 0401 series e3\n' +
    lean('''	SoftCp::t_cs448_cur = {ib, num_dwords, false, false, false}; // exp 0448 (tag cs448): the buffer this call is in
	if (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) SoftCp::g_cs448_early++;
	else if (kind != nullptr && std::strncmp(kind, "dcb", 3) == 0) cs448_size(ib, num_dwords);
	(void)sf439_guard_on(); // read once, so the census lines know the arm
	(void)cs448_paf_on();
'''))

# ---- the owner's note that its push follows (exp 0439's fix) ----
rep("\tDirect::submit(dcb, size, kind);\n\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B: posted behind the chain's fence, once it is submitted",
    lean("\tDirect::t_sf439_push_follows = use_soft_cp() && Direct::chain_cross(); // exp 0439's fix (tag cs448)\n\tDirect::submit(dcb, size, kind);\n\tDirect::t_sf439_push_follows = false;\n",
         "\tDirect::submit(dcb, size, kind);\n") +
    "\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B: posted behind the chain's fence, once it is submitted")
rep('\tDirect::submit(dwords, num, kind);\n\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B\n',
    lean("\tDirect::t_sf439_push_follows = use_soft_cp() && Direct::chain_cross(); // exp 0439's fix (tag cs448)\n\tDirect::submit(dwords, num, kind);\n\tDirect::t_sf439_push_follows = false;\n",
         '\tDirect::submit(dwords, num, kind);\n') +
    '\tif (use_soft_cp() && Direct::chain_cross()) { // ADR 0010 section B\n')

PUSH = '\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s); // nothing of the buffer is held back (flushed at a wait, or never appended)\n'
rep(PUSH, lean('\tif (s.c.segs.empty() && !s.in_submit && !cs448_hold(s)) chain_post_soft_locked(s); // exp 0448 (tag cs448): or after the submit in flight\n', PUSH))
CEND = '\t\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n\t\t}\n\t\tif (over) chain_flush(10);'
rep(CEND, lean('\t\t\tif (s.c.segs.empty() && !s.in_submit && !cs448_hold(s)) chain_post_soft_locked(s); // exp 0448 (tag cs448)\n', '\t\t\tif (s.c.segs.empty() && !s.in_submit) chain_post_soft_locked(s);\n') +
    '\t\t}\n\t\tif (over) chain_flush(10);')
GRD = '\t\t\tif (!open) chain_post_soft_locked(*s);\n'
rep(GRD, lean('\t\t\tif (!open && !cs448_hold(*s)) chain_post_soft_locked(*s); // exp 0448 (tag cs448)\n', GRD))
assert s.count('\n#if') - n_if0 == s.count('\n#endif') - n_end0, 'the #if / #endif balance changed'
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkcs448: patched %s (%d edits)' % (U, edits))
