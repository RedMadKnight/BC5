#!/usr/bin/env python3
# BC5 exp 0448 (tag fl448): two counts on top of mkhq448.py. The unit only; normal build only; they read and write
# lines, nothing the GPU gets or the title reads changes.
#
# 1. BC5_0448_FLIPLABEL=1 (off unless exactly "1"): the order of events on each flip label. A title arms its flip
#    label with a packet (a non-zero RELEASE_MEM / WRITE_DATA on the label, which the host's soft CP executes), asks
#    for the flip, and waits for the label to be 0 before it renders into that buffer again; the host's wait finds the
#    label still set thousands of times a run and clears it itself. The census keeps per label its last 12 events:
#      A  the soft CP wrote a non-zero value (the arm)      Z  the soft CP wrote 0
#      F  a flip of that buffer was accepted (not deferred)  D  that flip was presented and its label cleared
#      C  the waiter found the label set and cleared it (the case in question)
#    At each C, to stderr (the play log): "[fl448] still set: ..." with the events before it, oldest first, each with
#    its time before the C in ms and the flips outstanding (the first 60, then every 256th); once a second
#    "[fl448] sum" with the C counted by the two events before it (for example "D A": the arm came after the flip was
#    done; "A F": the flip was accepted and is not done; "Z A" or "C A": armed and no flip asked for yet).
#    Where it runs: one mutex of its own, taken per event (some tens of events a frame at most); no walk, no period.
# 2. The "[hl448] ahead" line (BC5_0448_HOSTLABELS=1) also says how the replayed buffer was posted: through a chain
#    slot's post, and then whether the slot's chain was empty, its owner inside a submit, a submit of it in flight,
#    and whether the submission had failed; or not through a chain post at all.
# Usage: python3 mkfl448.py <dir with bc5LleAgc.cpp, mkhq448.py applied>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkfl448.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
assert 'fl448' not in raw, name + ': already applied'
assert 'namespace hq448' in raw, name + ': mkhq448.py is not applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))

CORE = r'''#ifndef BC5_LEAN
// exp 0448 (tag fl448): the order of events on each flip label (mkfl448.py). BC5_0448_FLIPLABEL=1, off unless "1".
namespace fl448 {
struct Ev {
	double   t = 0;
	char     kind = 0;
	uint64_t v = 0;
};
constexpr int               kKeep = 12;
static std::mutex           g_mu;
static Ev                   g_ev[64][kKeep];
static uint32_t             g_n[64];
static uint64_t             g_cases = 0, g_pat[6][6]; // [the event two before][the event before]: 0 none, 1 A, 2 Z, 3 F, 4 D, 5 C
static int64_t              g_last_sum = 0;
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_FLIPLABEL");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static int code(char k) { return k == 'A' ? 1 : (k == 'Z' ? 2 : (k == 'F' ? 3 : (k == 'D' ? 4 : (k == 'C' ? 5 : 0)))); }
} // namespace fl448
// One event on flip label idx; for 'C' v is the count of flips outstanding (deferred + not deferred).
static void fl448_ev(int idx, char kind, uint64_t v) {
	if (!fl448::on() || idx < 0 || idx >= 64) return;
	const double    t = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
	std::lock_guard lk(fl448::g_mu);
	fl448::Ev*      e = fl448::g_ev[idx];
	const uint32_t  n = fl448::g_n[idx];
	if (kind == 'C') {
		const char k1 = n >= 1 ? e[(n - 1) % fl448::kKeep].kind : 0, k2 = n >= 2 ? e[(n - 2) % fl448::kKeep].kind : 0;
		fl448::g_pat[fl448::code(k2)][fl448::code(k1)]++;
		const uint64_t c = fl448::g_cases++;
		if (c < 60 || (c & 0xffu) == 0) {
			char   line[640];
			size_t at = 0;
			for (uint32_t k = n > fl448::kKeep ? n - fl448::kKeep : 0; k < n && at < sizeof(line) - 48; k++) {
				const fl448::Ev& x = e[k % fl448::kKeep];
				if (x.kind == 'A') at += static_cast<size_t>(std::max(0, std::snprintf(line + at, sizeof(line) - at, " A(0x%" PRIx64 ")@-%.2fms", x.v, (t - x.t) * 1e3)));
				else at += static_cast<size_t>(std::max(0, std::snprintf(line + at, sizeof(line) - at, " %c@-%.2fms", x.kind, (t - x.t) * 1e3)));
			}
			line[std::min(at, sizeof(line) - 1)] = 0;
			std::fprintf(stderr, "[fl448] still set: t=%.6f label %d; flips outstanding %" PRIu64 "; the events before, oldest first:%s\n", t, idx, v, at != 0 ? line : " none");
		}
	}
	e[n % fl448::kKeep] = {t, kind, v};
	fl448::g_n[idx]   = n + 1;
	const int64_t sec = static_cast<int64_t>(t);
	if (sec > fl448::g_last_sum && fl448::g_cases != 0) {
		fl448::g_last_sum = sec;
		static const char* const kName[6] = {"-", "A", "Z", "F", "D", "C"};
		char                     line[400];
		size_t                   at = 0;
		for (int a = 0; a < 6; a++)
			for (int b = 0; b < 6; b++)
				if (fl448::g_pat[a][b] != 0 && at < sizeof(line) - 32) at += static_cast<size_t>(std::max(0, std::snprintf(line + at, sizeof(line) - at, " \"%s %s\" %" PRIu64, kName[a], kName[b], fl448::g_pat[a][b])));
		line[std::min(at, sizeof(line) - 1)] = 0;
		std::fprintf(stderr, "[fl448] sum: t=%.3f the waiter found a flip label set and cleared it %" PRIu64 " times; by the two events before it:%s\n", t, fl448::g_cases, line);
	}
}
#endif
'''


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:70], s.count(a), count)
    s = s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


# 1. the flip label's events
a = 'static std::atomic<int>  g_flip_out[64]; // exp 0448 (tag fw448): undeferred flips accepted and not yet presented, per buffer\n'
rep(a, a + CORE)
a = 'Bc5Gc::g_flip_out[index]++; // exp 0448 (tag fw448): before the clearing thread can see the request\n'
rep(a, a + lean("Bc5Gc::fl448_ev(index, 'F', 0); // exp 0448 (tag fl448)\n"))
a = 'Bc5Gc::g_flip_out[it.second]--; // exp 0448 (tag fw448): after the label was cleared\n'
rep(a, a + lean("Bc5Gc::fl448_ev(it.second, 'D', 0); // exp 0448 (tag fl448)\n"))
a = '\t\t\t\t\t\t\tjournal("flip label 0x%" PRIx64 " still set at the wait: cleared\\n", label);\n'
rep(a, a + lean("\t\t\t\t\t\t\tfl448_ev(static_cast<int>((label - l0) / sizeof(uint64_t)), 'C', static_cast<uint64_t>(g_flip_pending[(label - l0) / sizeof(uint64_t)].load() + g_flip_out[(label - l0) / sizeof(uint64_t)].load())); // exp 0448 (tag fl448)\n"))
a = '\tif (!hl448::on() || site < 0 || site >= hl448::kSites || label == 0) return;\n'
rep(a, '\tif (site >= 0 && site <= 2) { // exp 0448 (tag fl448): a soft-CP write of a flip label\n'
       '\t\tconst auto fl448_l0 = reinterpret_cast<uint64_t>(&g_labels[0]);\n'
       "\t\tif (label >= fl448_l0 && label < fl448_l0 + kLabelsBytes) fl448_ev(static_cast<int>((label - fl448_l0) / sizeof(uint64_t)), value != 0 ? 'A' : 'Z', value);\n"
       '\t}\n' + a)
# 2. how the replayed buffer was posted
a = 'static void chain_post_soft_locked(ChainSlot& s) {\n'
rep(a, lean('// exp 0448 (tag fl448): how the buffer the soft CP replays now was posted: 0 not through a chain post; else 8 | 1 the\n'
            '// chain was empty | 2 its owner inside a submit | 4 a submit of it in flight | 16 the submission failed\n'
            'static thread_local int t_hl448_post = 0;\n') + a)
a = '\tauto marks = std::make_shared<std::vector<SoftCp::GpuDone>>(s.marks);\n'
rep(a, a + lean('\tconst int hl448_pm = 8 | (s.c.segs.empty() ? 1 : 0) | (s.in_submit ? 2 : 0) | (s.paf448_flight != 0 ? 4 : 0); // exp 0448 (tag fl448)\n'))
rep('\t\tpost([e, marks](bool failed) {\n',
    '#ifndef BC5_LEAN\n\t\tpost([e, marks, hl448_pm](bool failed) {\n\t\t\tt_hl448_post = hl448_pm | (failed ? 16 : 0); // exp 0448 (tag fl448)\n#else\n\t\tpost([e, marks](bool failed) {\n#endif\n')
a = '\t\t\tSoftCp::submit(e.dwords, e.n, e.kind);\n'
rep(a, a + lean('\t\t\tt_hl448_post = 0; // exp 0448 (tag fl448)\n'))
rep('; replaying %s %u dwords with %zu GPU marks\\n", t,\n',
    '; replaying %s %u dwords with %zu GPU marks; posted %s%s%s%s%s\\n", t,\n')
rep('SoftCp::t_gpu_done.size() : static_cast<size_t>(0)); // exp 0448 (tag hq448)\n',
    'SoftCp::t_gpu_done.size() : static_cast<size_t>(0), // exp 0448 (tag hq448)\n'
    '\t\t\t             t_hl448_post == 0 ? "not through a chain post" : "through a chain post:", (t_hl448_post & 1) != 0 ? " the chain empty," : (t_hl448_post != 0 ? " the chain NOT empty," : ""),\n'
    '\t\t\t             (t_hl448_post & 2) != 0 ? " its owner inside a submit," : "", (t_hl448_post & 4) != 0 ? " a submit of it IN FLIGHT," : "", (t_hl448_post & 16) != 0 ? " the submission FAILED" : ""); // exp 0448 (tag fl448)\n')
assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1] == 8, name + ': the #if / #endif balance changed (%d, %d)' % (s.count('\n#if') - n0[0], s.count('\n#endif') - n0[1])
open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkfl448: bc5LleAgc.cpp: the flip label events, the posting mark')
