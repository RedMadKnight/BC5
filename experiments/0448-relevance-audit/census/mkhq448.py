#!/usr/bin/env python3
# BC5 exp 0448 (tag hq448): the COMPARE form of the held graphics queue (kit/HOLD-QUEUE-DESIGN.md), a census of what
# follows a give-up, the game thread's wait bound as a run word, and the host-label line naming the replayed buffer.
# The unit only. Nothing the GPU gets changes unless the bound's word is set.
#
# 1. BC5_DIRECT_HOLD_QUEUE=compare (normal build only in this form; any other value: off). Today's path decides
#    everything. At every cross-queue wait of a game thread's graphics buffer that is not met when the thread reaches
#    it, a record is opened and a small thread watches the label until the design's holder would have released the
#    part:   a  a registered write of the label with a satisfying value whose job ENDED after the wait was reached
#            b  such a write is PENDING (its job is in the kernel)
#            c  the label READS met
#    One line "[hq448] wait" per record (the first 400, then every 64th): the label, its value at the wait, what
#    the thread did today (kept for the GPU / served / GIVEN UP, after how long), when a, b and c first held, the
#    label's changes meanwhile (value and time, up to 6), and whether the label read unmet again after its release
#    had ended (the window a test that only reads the label can miss). Once a second "[hq448] sum".
#    Where it runs: the open and the close on the submitting thread (the registry's mutex, then the census's own);
#    one hook in forget_label_writes (under the registry's mutex, a loop over at most 64 open records); the watcher
#    thread only while a record is open, every 500 us, asleep otherwise. Nothing periodic inside a sync.
# 2. With the same word: after a give-up, per buffer the thread submits while the given-up label is still unmet, the
#    buffer and its indirect draws are counted (a header walk); one line "[hq448] after a give-up" when the label is
#    met (as seen at the thread's next buffer), or after 2 s.
# 3. BC5_DIRECT_DCB_WAIT_MS=<1..2000> (lean and normal): the game thread's wait bound, 8 ms unless set. A test lever,
#    not a fix: the constant of exp 0419 was this word.
# 4. The "[hl448] ahead" line also names the buffer the soft CP is replaying (kind, dwords) and how many GPU marks it
#    replays with (0: the whole buffer is replayed on the CPU).
# Usage: python3 mkhq448.py <dir with bc5LleAgc.cpp, every earlier patcher of the chain applied>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkhq448.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
assert 'hq448' not in raw, name + ': already applied'
assert 'namespace gs448' in raw and 'bt448' in raw, name + ': the earlier patchers are not applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))

CORE = r'''#ifndef BC5_LEAN
// exp 0448 (tag hq448): the compare form of the held graphics queue and the census of what follows a give-up
// (mkhq448.py, kit/HOLD-QUEUE-DESIGN.md). BC5_DIRECT_HOLD_QUEUE=compare; counts and lines only.
namespace hq448 {
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_DIRECT_HOLD_QUEUE");
		return e != nullptr && std::strcmp(e, "compare") == 0;
	}();
	return v;
}
struct Rec {
	uint64_t id = 0;
	uint32_t pkt[8] {};
	bool     is64 = false;
	uint64_t label = 0, v0 = 0, last_v = 0;
	double   t0 = 0, ta = -1, tb = -1, tc = -1, t_out = -1; // seconds; a, b, c and the thread's end, after t0
	int      out = 0;                                        // 0 not yet, 1 kept for the GPU, 2 served, 3 given up
	bool     armed_again = false;                            // read unmet at a look after a
	uint32_t changes = 0;
	char     chg[200] {};
	size_t   chg_at = 0;
};
static std::mutex              g_mu; // taken after g_plw_mutex, never before it
static std::condition_variable g_cv;
static std::vector<Rec>        g_open; // at most 64
static std::atomic<uint64_t>   g_ids {0}, g_lines {0}, g_dropped {0}, g_out[4] = {}, g_first[4] = {}, g_armed_again {0}, g_gu_late_b {0}, g_gu_late_a {0}, g_after {0};
static std::atomic<int64_t>    g_last_sum {0};
static thread_local uint64_t   t_id   = 0;
static thread_local bool       t_gave = false;
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static void sum(double t) {
	const int64_t sec = static_cast<int64_t>(t);
	int64_t       l   = g_last_sum.load();
	if (sec > l && g_last_sum.compare_exchange_strong(l, sec))
		std::fprintf(DE448_OUT, "[hq448] sum: t=%.3f unmet cross-queue waits of the game thread %" PRIu64 " (not followed: %" PRIu64 "); the thread: kept for the GPU %" PRIu64 ", served %" PRIu64 ", GIVEN UP %" PRIu64 "; the holder's test first met by: a release ended %" PRIu64 ", a writer pending %" PRIu64 ", the label read met %" PRIu64 ", none in 2 s %" PRIu64 "; the label read unmet again after its release ended %" PRIu64 "; of the give-ups: a writer came later %" PRIu64 ", a release ended later %" PRIu64 "; give-ups followed to the end %" PRIu64 "\n",
		             t, g_ids.load(), g_dropped.load(), g_out[1].load(), g_out[2].load(), g_out[3].load(), g_first[1].load(), g_first[2].load(), g_first[3].load(), g_first[0].load(), g_armed_again.load(),
		             g_gu_late_b.load(), g_gu_late_a.load(), g_after.load());
}
// Under g_mu: the record's line, and the counts.
static void close_locked(const Rec& r, double t) {
	const int first = r.ta >= 0 && (r.tb < 0 || r.ta <= r.tb) && (r.tc < 0 || r.ta <= r.tc) ? 1 : (r.tb >= 0 && (r.tc < 0 || r.tb <= r.tc) ? 2 : (r.tc >= 0 ? 3 : 0));
	g_first[first]++;
	g_out[r.out]++;
	if (r.armed_again) g_armed_again++;
	if (r.out == 3 && r.tb > r.t_out) g_gu_late_b++;
	if (r.out == 3 && r.ta > r.t_out) g_gu_late_a++;
	const uint64_t k = g_lines++;
	if (k < 400 || (k & 0x3fu) == 0 || r.out == 3 || r.armed_again || first == 0) {
		static const char* const kOut[4] = {"not known", "kept for the GPU", "served", "GIVEN UP"};
		char ta[24] = "-", tb[24] = "-", tc[24] = "-";
		if (r.ta >= 0) std::snprintf(ta, sizeof(ta), "%.3f ms", r.ta * 1e3);
		if (r.tb >= 0) std::snprintf(tb, sizeof(tb), "%.3f ms", r.tb * 1e3);
		if (r.tc >= 0) std::snprintf(tc, sizeof(tc), "%.3f ms", r.tc * 1e3);
		std::fprintf(DE448_OUT, "[hq448] wait: t=%.6f #%" PRIu64 " label 0x%" PRIx64 " value 0x%" PRIx64 "; the thread: %s after %.3f ms; a release ended after %s; a writer pending after %s; the label read met after %s; changes %u:%s; unmet again after its release ended: %s\n",
		             r.t0, r.id, r.label, r.v0, kOut[r.out], r.t_out * 1e3, ta, tb, tc, r.changes, r.chg, r.armed_again ? "YES" : "no");
	}
	sum(t);
}
// The watcher: only while a record is open.
static void watcher() {
	pthread_setname_np(pthread_self(), "bc5-hq448");
	for (;;) {
		{
			std::unique_lock lk(g_mu);
			g_cv.wait(lk, [] { return !g_open.empty(); });
		}
		std::this_thread::sleep_for(std::chrono::microseconds(500));
		std::lock_guard pl(g_plw_mutex);
		std::lock_guard lk(g_mu);
		const double    t = now();
		for (size_t k = 0; k < g_open.size();) {
			Rec&           r = g_open[k];
			const uint64_t v = gs448::reads(r.label, r.is64);
			const bool     met = gs448::satisfies(r.pkt, r.is64, v);
			if (v != r.last_v) {
				r.last_v = v;
				r.changes++;
				if (r.chg_at < sizeof(r.chg) - 40 && r.changes <= 6) r.chg_at += static_cast<size_t>(std::max(0, std::snprintf(r.chg + r.chg_at, sizeof(r.chg) - r.chg_at, " 0x%" PRIx64 "@%.3fms", v, (t - r.t0) * 1e3)));
			}
			if (met && r.tc < 0) r.tc = t - r.t0;
			if (!met && r.ta >= 0) r.armed_again = true;
			if (r.tb < 0) {
				for (const auto& w: g_plw) {
					if ((w.label & ~7ull) == (r.label & ~7ull) && (w.seq & kR438Early) == 0 && gs448::satisfies(r.pkt, r.is64, w.value)) {
						r.tb = t - r.t0;
						break;
					}
				}
			}
			const bool any = r.ta >= 0 || r.tb >= 0 || r.tc >= 0;
			// closed when the thread is done with the wait and a test has held (then 5 ms more, to see an arm), or at 2 s
			if (t - r.t0 >= 2.0 || (r.out != 0 && any && t - r.t0 >= r.t_out + 0.005)) {
				if (r.out == 0) r.t_out = t - r.t0;
				close_locked(r, t);
				g_open.erase(g_open.begin() + static_cast<std::ptrdiff_t>(k));
				continue;
			}
			k++;
		}
	}
}
// The game thread reached a wait that is not met.
static void begin(const uint32_t* p, bool is64, uint64_t label) {
	static std::once_flag started;
	std::call_once(started, [] { std::thread(watcher).detach(); });
	Rec r;
	r.id = g_ids.fetch_add(1) + 1;
	std::memcpy(r.pkt, p, (is64 ? 8u : 6u) * sizeof(uint32_t));
	r.is64   = is64;
	r.label  = label;
	r.v0     = gs448::reads(label, is64);
	r.last_v = r.v0;
	r.t0     = now();
	t_id     = r.id;
	t_gave   = false;
	{
		std::lock_guard pl(g_plw_mutex);
		for (const auto& w: g_plw) {
			if ((w.label & ~7ull) == (label & ~7ull) && (w.seq & kR438Early) == 0 && gs448::satisfies(r.pkt, is64, w.value)) {
				r.tb = 0;
				break;
			}
		}
		std::lock_guard lk(g_mu);
		if (g_open.size() >= 64) {
			g_dropped++;
			t_id = 0;
			return;
		}
		g_open.push_back(r);
	}
	g_cv.notify_one();
}
// The thread is done with the wait: out 1 kept for the GPU, 2 served, 3 given up.
static void end(int out) {
	if (t_id == 0) return;
	std::lock_guard lk(g_mu);
	for (Rec& r: g_open) {
		if (r.id == t_id) {
			r.out   = out;
			r.t_out = now() - r.t0;
		}
	}
	t_id = 0;
}
// From forget_label_writes, under g_plw_mutex: a registered write's job has ended.
static void job_ended(uint64_t label, uint64_t value) {
	if (!on()) return;
	std::lock_guard lk(g_mu);
	if (g_open.empty()) return;
	const double t = now();
	for (Rec& r: g_open) {
		if ((r.label & ~7ull) == (label & ~7ull) && r.ta < 0 && gs448::satisfies(r.pkt, r.is64, value)) r.ta = t - r.t0;
	}
}
// What follows a give-up on this thread.
struct After {
	bool     active = false, is64 = false;
	uint32_t pkt[8] {};
	uint64_t label = 0;
	double   t0 = 0;
	uint32_t bufs = 0, single = 0, multi = 0;
};
static thread_local After t_after;
static void gave_up(const uint32_t* p, bool is64, uint64_t label) {
	After& a = t_after;
	if (a.active) return; // the first give-up is followed to its end
	a = After {};
	a.active = true;
	a.is64   = is64;
	std::memcpy(a.pkt, p, (is64 ? 8u : 6u) * sizeof(uint32_t));
	a.label = label;
	a.t0    = now();
}
// At the start of every buffer the thread hands over.
static void buffer(const uint32_t* ib, uint32_t n, const char* kind) {
	After& a = t_after;
	if (!a.active) return;
	const double t   = now();
	const bool   met = gs448::satisfies(a.pkt, a.is64, gs448::reads(a.label, a.is64));
	if (met || t - a.t0 >= 2.0) {
		g_after++;
		std::fprintf(DE448_OUT, "[hq448] after a give-up: t=%.6f label 0x%" PRIx64 ": %s %.3f ms later (seen at the thread's next buffer); buffers the thread handed over in between %u, indirect draws in them %u single, %u MULTI\n",
		             a.t0, a.label, met ? "met" : "STILL UNMET", (t - a.t0) * 1e3, a.bufs, a.single, a.multi);
		a.active = false;
		return;
	}
	if (std::strcmp(kind, "acb") == 0) return;
	a.bufs++;
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = ib[i], type = h >> 30u, cnt = (h >> 16u) & 0x3fffu;
		uint32_t       len = 1;
		if (type == 3 || type == 0) len = cnt == 0x3fffu ? 1 : cnt + 2;
		if (i + len > n) break;
		if (type == 3 && cnt != 0x3fffu) {
			const uint32_t op = (h >> 8u) & 0xffu;
			if (op == 0x24 || op == 0x25) a.single++;
			else if (op == 0x2c || op == 0x38) a.multi++;
		}
		i += len;
	}
}
// Around the handling of one wait in submit_split.
struct Scope {
	const uint32_t* p = nullptr;
	bool            is64 = false, active = false;
	uint64_t        label = 0;
	Scope(const uint32_t* p_, bool is64_, uint64_t label_, const char* kind, bool game, bool unmet): p(p_), is64(is64_), label(label_) {
		if (!on() || !game || !unmet || std::strcmp(kind, "dcb") != 0) return;
		active = true;
		begin(p, is64, label);
	}
	~Scope() {
		if (!active) return;
		const bool kept = !t_keep_waits.empty() && t_keep_waits.back() == p;
		end(kept ? 1 : (t_gave ? 3 : 2));
		if (t_gave && !kept) gave_up(p, is64, label);
		t_gave = false;
	}
};
} // namespace hq448
#endif
'''


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:70], s.count(a), count)
    s = s.replace(a, b)


# the census block, before the registry's "forget"; its hook there
rep('static void forget_label_writes(uint64_t seq, int ring, bool all) {\n', CORE + 'static void forget_label_writes(uint64_t seq, int ring, bool all) {\n')
a = '\tg_plw.erase(std::remove_if(g_plw.begin(), g_plw.end(), [seq, ring](const PendingLabelWrite& w) { return w.seq == seq && w.ring == ring; }), g_plw.end());\n'
rep(a, '#ifndef BC5_LEAN\n'
       '\tif (hq448::on()) // exp 0448 (tag hq448): the writes of the job that ended, before they leave the table\n'
       '\t\tfor (const auto& hq448_w: g_plw)\n'
       '\t\t\tif (hq448_w.seq == seq && hq448_w.ring == ring) hq448::job_ended(hq448_w.label, hq448_w.value);\n'
       '#endif\n' + a)
# the wait's scope, the give-up mark, the buffer hook
rep('\t\t\t\t\tconst uint64_t t0 = SoftCp::now_ns();\n',
    '\t\t\t\t\tconst uint64_t t0 = SoftCp::now_ns();\n'
    '#ifndef BC5_LEAN\n'
    '\t\t\t\t\thq448::Scope hq448_scope(p, op == 0x93, label, kind, on_game_thread(), !wait_satisfied(p, op == 0x93)); // exp 0448 (tag hq448): a count only\n'
    '#endif\n')
rep('\t\t\t\t\tif (!ok) t_wait_given_up = true;\n',
    '\t\t\t\t\tif (!ok) t_wait_given_up = true;\n'
    '#ifndef BC5_LEAN\n'
    '\t\t\t\t\tif (!ok) hq448::t_gave = true; // exp 0448 (tag hq448)\n'
    '#endif\n')
rep('static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\tt_wait_given_up = false;\n',
    'static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n'
    '#ifndef BC5_LEAN\n'
    '\tif (hq448::on() && on_game_thread()) hq448::buffer(ib, num_dwords, kind); // exp 0448 (tag hq448): what follows a give-up\n'
    '#endif\n'
    '\tt_wait_given_up = false;\n')
# 3. the bound as a run word
rep("\t\t\t\t\tstatic constexpr uint64_t dcb_ns = 8ull * 1'000'000ull;\n",
    '\t\t\t\t\tstatic const uint64_t dcb_ns = [] { // exp 0448: BC5_DIRECT_DCB_WAIT_MS=<1..2000> again, a test lever (8 unless set)\n'
    '\t\t\t\t\t\tconst char*         e = std::getenv("BC5_DIRECT_DCB_WAIT_MS");\n'
    '\t\t\t\t\t\tconst unsigned long n = e != nullptr ? std::strtoul(e, nullptr, 10) : 0;\n'
    "\t\t\t\t\t\treturn static_cast<uint64_t>(n >= 1 && n <= 2000 ? n : 8) * 1'000'000ull;\n"
    '\t\t\t\t\t}();\n')
# 4. the host-label line names the replayed buffer
rep('"[hl448] ahead: t=%.6f site %d (%s) label 0x%" PRIx64 " host value 0x%" PRIx64 "; pending writes %u, the last on ring %d seq %" PRIu64 "%s value 0x%" PRIx64 "; tid %d\\n", t,\n',
    '"[hl448] ahead: t=%.6f site %d (%s) label 0x%" PRIx64 " host value 0x%" PRIx64 "; pending writes %u, the last on ring %d seq %" PRIu64 "%s value 0x%" PRIx64 "; tid %d; replaying %s %u dwords with %zu GPU marks\\n", t,\n')
rep('site, kSite[site], label, value, n, ring, seq, early ? " (early entry)" : "", pval, static_cast<int>(syscall(SYS_gettid)));\n',
    'site, kSite[site], label, value, n, ring, seq, early ? " (early entry)" : "", pval, static_cast<int>(syscall(SYS_gettid)),\n'
    '\t\t\t             site <= 2 && SoftCp::t_cur_kind != nullptr ? SoftCp::t_cur_kind : "-", site <= 2 ? SoftCp::t_cur_n : 0u, site <= 2 ? SoftCp::t_gpu_done.size() : static_cast<size_t>(0)); // exp 0448 (tag hq448)\n')
assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1] == 5, name + ': the #if / #endif balance changed'
open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkhq448: bc5LleAgc.cpp: the compare form, the give-up census, the wait bound word, the host-label line')
