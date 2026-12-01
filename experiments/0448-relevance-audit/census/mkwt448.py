#!/usr/bin/env python3
# BC5 exp 0448 (tag wt448): the waits census: who registers the writer of a label a host wait was held on, and when.
# The measured first step of kit/DEADLOCK-TEST.md. Logged only: no behaviour changes. Normal build only (every added
# line is under #ifndef BC5_LEAN), off unless BC5_0448_WAITS=1, nothing keyed to a title.
# Usage: python3 mkwt448.py <dir>      (<dir>/bc5LleAgc.cpp: the live unit, the unit after bake 0448a, or either
#                                       with mkde448.py already applied; the two patchers do not depend on each other)
# Lines (the file BC5_0448_OUT names, or stderr without it), each starting "[wt448]":
#   wait: ...        a wait of the submit path that lasted 1 ms or more, at its end: label, thread, game thread or
#                    consumer, how long, how it ended (satisfied, GIVEN UP, CYCLE), and whether a writer of the label
#                    was registered during it (by which thread, how, when) or not
#   queue held: ...  a deferred queue held 100 ms or more on a label (once per hold)
#   writer after: .. the first writer registered for a label whose wait or hold saw none: thread (the waiter itself
#                    or another), how, and the delay since the wait began
# "How" a writer is seen: "submitted" a label write of a submitted buffer entering the pending-write table,
# "submitted (m11)" the same from the second registration, "cpu" the soft CP writing the label's value itself.
# Not seen: a wait that the two-ring path kept for the GPU or saw satisfied inside its first 8 ms (it leaves the loop
# before the hook); a label written by the GPU from a buffer the scan does not register.
import os
import sys

assert len(sys.argv) == 2, 'usage: mkwt448.py <dir>'
P = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
assert 'wt448' not in s, 'already applied'
n0 = (s.count('\n#if'), s.count('\n#endif'))


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:70], s.count(a), count)
    s = s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


BLOCK = r'''// exp 0448 (tag wt448): the waits census, off unless BC5_0448_WAITS=1. Logged only.
static bool wt448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_WAITS");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static FILE* wt448_out() { // the file BC5_0448_OUT names (appended, line by line; the declarations census's too), or stderr
	static FILE* const f = [] {
		const char* e = std::getenv("BC5_0448_OUT");
		FILE*       g = e != nullptr && e[0] != 0 ? std::fopen(e, "a") : nullptr;
		if (g != nullptr) std::setvbuf(g, nullptr, _IOLBF, 4096);
		return g != nullptr ? g : stderr;
	}();
	return f;
}
static int wt448_tid() { // a small number per host thread, in the order the census first sees them
	static std::atomic<int> n {0};
	static thread_local int id = ++n;
	return id;
}
static double wt448_ms() {
	static const auto t0 = std::chrono::steady_clock::now();
	return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
}
struct Wt448Open {
	double start_ms;
	int    tid;
	int    queue; // 1: a deferred queue's hold, 0: a wait of the submit path
};
struct Wt448Writer {
	double at_ms;
	int    tid;
	int    how;
};
static std::mutex                      g_wt448_mu;
static std::map<uint64_t, Wt448Open>   g_wt448_open;  // label -> the wait or hold that saw no writer yet
static std::map<uint64_t, Wt448Writer> g_wt448_last;  // label -> its last registered writer
static std::map<uint64_t, double>      g_wt448_qseen; // label -> the start of the hold already reported
static uint64_t                        g_wt448_lines = 0;
static const char* wt448_how(int how) { return how == 0 ? "submitted" : (how == 1 ? "submitted (m11)" : "cpu"); }
// A writer of `label` is registered (how: 0 a submitted buffer's label write, 1 the same from the second
// registration, 2 the soft CP's own write of the value).
static void wt448_writer(uint64_t label, int how) {
	if (!wt448_on() || label == 0) return;
	const double    at  = wt448_ms();
	const int       tid = wt448_tid();
	const uint64_t  key = label & ~3ull;
	std::lock_guard lk(g_wt448_mu);
	if (g_wt448_last.size() > 200000) g_wt448_last.clear();
	g_wt448_last[key] = {at, tid, how};
	const auto it     = g_wt448_open.find(key);
	if (it == g_wt448_open.end()) return;
	if (g_wt448_lines++ < 200000) {
		std::fprintf(wt448_out(), "[wt448] writer after: label 0x%" PRIx64 " %s by thread %d (%s), %.1f ms after the %s began (waiter thread %d)\n", key, wt448_how(how), tid,
		             tid == it->second.tid ? "the waiter itself" : "another thread", at - it->second.start_ms, it->second.queue != 0 ? "hold" : "wait", it->second.tid);
	}
	g_wt448_open.erase(it);
}
// Called with g_wt448_mu held: the writer part of a line, and whether a writer was registered since start_ms.
static bool wt448_during(uint64_t key, double start_ms, int tid, char* out, size_t cap) {
	const auto it = g_wt448_last.find(key);
	if (it != g_wt448_last.end() && it->second.at_ms >= start_ms) {
		std::snprintf(out, cap, "writer %s during it by thread %d (%s) at +%.1f ms", wt448_how(it->second.how), it->second.tid, it->second.tid == tid ? "the waiter itself" : "another thread",
		              it->second.at_ms - start_ms);
		return true;
	}
	if (it != g_wt448_last.end()) std::snprintf(out, cap, "no writer during it (the last one %.1f ms before it began, thread %d, %s)", start_ms - it->second.at_ms, it->second.tid, wt448_how(it->second.how));
	else std::snprintf(out, cap, "no writer during it (none seen before either)");
	return false;
}
// A wait of the submit path ended (how_ended: 0 satisfied, 1 given up or timed out, 2 a cycle).
static void wt448_wait(uint64_t label, uint64_t dur_ns, int how_ended, bool game) {
	if (!wt448_on() || dur_ns < 1'000'000ull) return;
	const double    dur_ms = static_cast<double>(dur_ns) / 1e6;
	const double    start  = wt448_ms() - dur_ms;
	const int       tid    = wt448_tid();
	const uint64_t  key    = label & ~3ull;
	char            w[200];
	std::lock_guard lk(g_wt448_mu);
	const bool      during = wt448_during(key, start, tid, w, sizeof(w));
	if (g_wt448_lines++ < 200000) {
		std::fprintf(wt448_out(), "[wt448] wait: label 0x%" PRIx64 " thread %d (%s) %.1f ms, %s; %s\n", key, tid, game ? "game thread" : "consumer", dur_ms,
		             how_ended == 0 ? "satisfied" : (how_ended == 1 ? "GIVEN UP" : "CYCLE"), w);
	}
	if (!during && how_ended != 0) g_wt448_open[key] = {start, tid, 0};
}
// A deferred queue is held on `label` (called at every look of the consumer while it is held).
static void wt448_deferred(uint64_t label, uint64_t held_ns) {
	if (!wt448_on() || held_ns < 100'000'000ull || label == 0) return;
	const double    start = wt448_ms() - static_cast<double>(held_ns) / 1e6;
	const int       tid   = wt448_tid();
	const uint64_t  key   = label & ~3ull;
	char            w[200];
	std::lock_guard lk(g_wt448_mu);
	const auto      seen = g_wt448_qseen.find(key);
	if (seen != g_wt448_qseen.end() && start - seen->second < 50.0 && seen->second - start < 50.0) return; // this hold is reported
	if (g_wt448_qseen.size() > 200000) g_wt448_qseen.clear();
	g_wt448_qseen[key] = start;
	const bool during  = wt448_during(key, start, tid, w, sizeof(w));
	if (g_wt448_lines++ < 200000) std::fprintf(wt448_out(), "[wt448] queue held: label 0x%" PRIx64 " thread %d, 100 ms and going on; %s\n", key, tid, w);
	if (!during) g_wt448_open[key] = {start, tid, 1};
}
'''

# the block: in the first part of namespace Direct, after the unready record (everything it uses is the standard library's)
rep('static thread_local UnreadyWait t_unready;\n', 'static thread_local UnreadyWait t_unready;\n' + lean(BLOCK))
# 1. the soft CP writes a label's value itself
a = 'static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {\n'
rep(a, a + lean('\tDirect::wt448_writer(address, 2); // exp 0448 (tag wt448)\n'))
# 2. a submitted buffer's label writes enter the pending-write table (two sites), and the second registration
a = '\tg_plw.insert(g_plw.end(), found.begin(), found.end());\n'
rep(a, a + lean('\tfor (const auto& wt448_w: found) wt448_writer(wt448_w.label, 0); // exp 0448 (tag wt448)\n'), count=2)
a = '\tw.order = g_plw.size() + 1;\n\tg_plw.push_back(w);\n'
if s.count(a) == 0:  # cut 1 (mk0448a.py) removed this registration with its caller
    assert 'bc5_m11_0401_plw_add' not in s, 'the second label registration is there in another form'
else:
    rep(a, a + lean('\twt448_writer(label, 1); // exp 0448 (tag wt448)\n'))
# 3. the end of a wait of the submit path
a = '\t\t\t\t\tif (!ok) t_wait_given_up = true;\n'
rep(a, lean('\t\t\t\t\twt448_wait(label, SoftCp::now_ns() - t0, ok ? 0 : (broken ? 2 : 1), on_game_thread()); // exp 0448 (tag wt448)\n') + a)
# 4. a deferred queue held on a label
a = "\t\t\t\t\tif (now - s.deferred_since < 10'000'000'000ull) continue; // served later\n"
rep(a, lean('\t\t\t\t\tDirect::wt448_deferred(Direct::t_unready.label, now - s.deferred_since); // exp 0448 (tag wt448)\n') + a)

n1 = (s.count('\n#if'), s.count('\n#endif'))
assert n1[0] - n0[0] == n1[1] - n0[1], 'unbalanced conditionals added'
# every name the patch adds is first seen in its definition
names = ['wt448_on', 'wt448_out', 'wt448_tid', 'wt448_ms', 'Wt448Open', 'Wt448Writer', 'g_wt448_mu', 'g_wt448_open', 'g_wt448_last', 'g_wt448_qseen', 'g_wt448_lines', 'wt448_how',
         'wt448_writer', 'wt448_during', 'wt448_wait', 'wt448_deferred']
lines = s.split('\n')
for nm in names:
    first = next(i for i, l in enumerate(lines) if nm in l.split('//')[0])
    assert lines[first].startswith(('static ', 'struct ')), '%s is used on line %d before its definition' % (nm, first + 1)
open(P, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkwt448: bc5LleAgc.cpp: the census block, %d writer hooks, the wait end, the queue hold' % (3 + (1 if 'wt448_writer(label, 1)' in s else 0)))
