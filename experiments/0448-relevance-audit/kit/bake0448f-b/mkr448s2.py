#!/usr/bin/env python3
# bake 0448f kitS2 (tag xp448), on kitS0's unit 15924f6a: F3 restored without learning, beside the submit gate (sg448).
# The slot words' race has two faces (RUNS.md, "Today's classes against the history"): a lost 0 (the GPU frees before
# the title's CPU re-arm: F946, held by the gate) and a stale 0 (a waiter's == 0 runs before the CPU re-arm and meets the
# previous 0: the junk-grid fault, F848/F852/F853/F858/F865). Exp 0430's F3 (BC5_DIRECT_XQ_ACQUIRE) covered the stale 0
# by presetting the label at the writer's submit; F859 took it out. F3 learned its labels from met waits (F853: a slot it
# never learned faulted). Here the key is the writer's own packets: at a guest buffer's submission (submit_split, before
# any of it reaches the GPU), for each 64-bit label the buffer releases with 0 (RELEASE_MEM data_sel 2, WRITE_DATA of two
# dwords), if the label reads 0 now, the host sets it to 1 first (compare-and-swap 0 -> 1, so a CPU mark landing at the
# same moment stays). Only that release brings the 0 back, as with the title's own mark on the console. Refused (no
# preset) when the release is inside a COND_EXEC range, when the buffer waits on the label before the release, when a
# job in flight (or a queue slice taken early, r438) still writes the label, when a job in flight keeps a GPU wait on it
# (ho430's job_waits), or when the label is not GPU-mapped. A preset whose release did not run (the job's executed
# offsets lack it) is undone (CAS 1 -> 0) at that job's submission. Nothing is learned: no table outlives the release.
# Word BC5_0448_XQ_PRESET (std::getenv: lean too; on unless "0"). Normal builds: counters every 60 s, the first presets
# and refusals in the journal, and with BC5_0448_SLOT_TRACE=1 each preset and undo in st448's ring (zw448's dump).
#   mkr448s2.py <unit 15924f6a> <out>
import hashlib, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '15924f6a', 'not kitS0 unit 15924f6a'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


assert 'xp448' not in s

# 1. The preset and its undo, after ho430 (job_waits) and before submit_split.
rep('} // namespace ho430\n', r'''} // namespace ho430
// exp 0448 (tag xp448): see mkr448s2.py. F3 restored, keyed on the writer's own releases of 0.
[[maybe_unused]] static void xp448_trace(uint8_t what, uint64_t label, uint64_t value, const char* kind, uint32_t off);
namespace xp448 {
inline bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_XQ_PRESET");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0448 (tag xp448): BC5_0448_XQ_PRESET=%d (1: a 64-bit label a buffer releases with 0 that already reads 0 is set to 1 first)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
enum : int { kPreset = 0, kUndone, kReleased, kNotZero, kRefWriter, kRefWait, kRefSelf, kRefCond, kRefMap, kN };
struct Store {
	std::mutex            m;
	std::vector<uint64_t> open; // preset labels whose release has not been seen submitted
	uint64_t              c[kN] {};
};
inline Store& st() {
	static Store s;
	return s;
}
inline uint64_t addr(const uint32_t* w, int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); }
// A 64-bit release of 0 at w (len dwords): its label, else 0.
inline uint64_t release0(const uint32_t* w, uint32_t len) {
	const uint32_t op = (w[0] >> 8u) & 0xffu;
	if (op == 0x49 && len >= 8 && (w[2] >> 29u) == 2 && w[5] == 0 && w[6] == 0) return addr(w, 3, 4);
	if (op == 0x37 && len == 6) {
		const uint32_t dst = (w[1] >> 8u) & 0xfu;
		if ((dst == 1 || dst == 2 || dst == 5) && w[4] == 0 && w[5] == 0) return addr(w, 2, 3);
	}
	return 0;
}
#ifndef BC5_LEAN
inline void say(const char* what, uint64_t label, const char* kind, uint32_t off, int k) {
	static std::atomic<uint64_t> n[kN] = {};
	const uint64_t               i = n[k]++;
	if (i < 32 || (i & 0x3ffu) == 0) journal("xp448 (exp 0448): %s release of 0x%" PRIx64 " at %u: %s (%" PRIu64 " so far)\n", kind != nullptr ? kind : "?", label, off, what, i + 1);
}
inline void tick() {
	static std::atomic<uint64_t> last {0};
	const uint64_t               now = SoftCp::now_ns();
	uint64_t                     was = last.load();
	if (now - was < 60'000'000'000ull || !last.compare_exchange_strong(was, now)) return;
	Store&          s = st();
	std::lock_guard lk(s.m);
	journal("xp448 (exp 0448): t %.1f s: presets %" PRIu64 ", undone %" PRIu64 ", released %" PRIu64 ", open %zu; label not 0 %" PRIu64 "; refused: a writer in flight %" PRIu64 ", a kept wait in flight %" PRIu64
	        ", the buffer waits on it first %" PRIu64 ", inside COND_EXEC %" PRIu64 ", not mapped %" PRIu64 "\n",
	        timing_now(), s.c[kPreset], s.c[kUndone], s.c[kReleased], s.open.size(), s.c[kNotZero], s.c[kRefWriter], s.c[kRefWait], s.c[kRefSelf], s.c[kRefCond], s.c[kRefMap]);
}
#endif
// At a guest buffer's submission, before any of it goes to the GPU.
inline void at_buffer(const uint32_t* ib, uint32_t num_dwords, [[maybe_unused]] const char* kind) {
	if (!on() || ib == nullptr) return;
#ifndef BC5_LEAN
	tick();
#endif
	std::vector<std::pair<uint32_t, uint32_t>> conds;  // COND_EXEC ranges [from, to)
	std::vector<uint64_t>                      waited; // labels this buffer waits on before the position
	std::vector<uint64_t>                      done;
	for (uint32_t q = 0; q < num_dwords;) {
		const uint32_t h = ib[q], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (q + len > num_dwords) break;
		if (type == 3) {
			const uint32_t* w  = ib + q;
			const uint32_t  op = (h >> 8u) & 0xffu;
			if (op == 0x22 && len >= 5) conds.emplace_back(q + len, q + len + (w[4] & 0x3fffu));
			if ((op == 0x3c || op == 0x93) && len >= 4 && ((w[1] >> 4u) & 1u) != 0) waited.push_back(addr(w, 2, 3));
			const uint64_t a = release0(w, len);
			if (a != 0 && (a & 7u) == 0 && std::find(done.begin(), done.end(), a) == done.end()) {
				done.push_back(a);
				int why = -1;
				if (std::any_of(conds.begin(), conds.end(), [q](const auto& r) { return q >= r.first && q < r.second; })) why = kRefCond;
				else if (std::find(waited.begin(), waited.end(), a) != waited.end()) why = kRefSelf;
				else if (*reinterpret_cast<const volatile uint64_t*>(a) != 0) why = kNotZero;
				else {
					const auto maps = g_dev ? g_dev->sorted_mappings() : nullptr;
					if (maps == nullptr || !covered_sorted(*maps, a, 8)) why = kRefMap;
				}
				if (why < 0) {
					std::lock_guard lk(g_plw_mutex);
					for (const auto& pw: g_plw)
						if (pw.label == a && !(t_r438_own != 0 && pw.seq == t_r438_own)) { why = kRefWriter; break; }
				}
				if (why < 0) {
					ho430::Store&   hs = ho430::st();
					std::lock_guard lk(hs.m);
					for (const auto& [job, labels]: hs.job_waits)
						if (std::find(labels.begin(), labels.end(), a) != labels.end()) { why = kRefWait; break; }
				}
				uint64_t zero = 0;
				if (why < 0 && !__atomic_compare_exchange_n(reinterpret_cast<uint64_t*>(a), &zero, 1ull, false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST)) why = kNotZero;
				Store& s = st();
				{
					std::lock_guard lk(s.m);
					s.c[why < 0 ? kPreset : why]++;
					if (why < 0) {
						if (s.open.size() >= 4096) s.open.erase(s.open.begin(), s.open.begin() + 2048);
						s.open.push_back(a);
					}
				}
#ifndef BC5_LEAN
				if (why < 0) {
					say("the label held 0: set to 1 first", a, kind, q, kPreset);
					xp448_trace(6, a, 1, kind, q);
				} else if (why != kNotZero) {
					say(why == kRefWriter ? "no preset, a job in flight still writes the label" : why == kRefWait ? "no preset, a job in flight keeps a GPU wait on the label"
					    : why == kRefSelf ? "no preset, the buffer waits on the label before it" : why == kRefCond ? "no preset, inside a COND_EXEC range" : "no preset, the label is not GPU-mapped",
					    a, kind, q, why);
				}
#endif
			}
		}
		q += len;
	}
}
// At a job's submission (after the kernel call): its releases of preset labels close them; one that did not run is undone.
inline void job_submitted(const uint32_t* ib, uint32_t num_dwords, const std::vector<uint32_t>& executed, [[maybe_unused]] const char* kind) {
	if (!on() || ib == nullptr) return;
	Store& s = st();
	{
		std::lock_guard lk(s.m);
		if (s.open.empty()) return;
	}
	size_t e = 0;
	for (uint32_t q = 0; q < num_dwords;) {
		const uint32_t h = ib[q], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (q + len > num_dwords) break;
		const uint64_t a = type == 3 ? release0(ib + q, len) : 0;
		if (a != 0) {
			while (e < executed.size() && executed[e] < q) e++;
			const bool ran   = e < executed.size() && executed[e] == q;
			bool       found = false;
			{
				std::lock_guard lk(s.m);
				const auto      it = std::find(s.open.begin(), s.open.end(), a);
				if (it != s.open.end()) {
					s.open.erase(it);
					found = true;
					s.c[ran ? kReleased : kUndone]++;
				}
			}
			if (found && !ran) {
				uint64_t one = 1;
				__atomic_compare_exchange_n(reinterpret_cast<uint64_t*>(a), &one, 0ull, false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST);
#ifndef BC5_LEAN
				say("the preset's release did not run: undone", a, kind, q, kUndone);
				xp448_trace(7, a, 0, kind, q);
#endif
			}
		}
		q += len;
	}
}
} // namespace xp448
''')

# 2. The preset at the guest buffer's submission.
rep('static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\tt_wait_given_up = false;\n',
    'static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\txp448::at_buffer(ib, num_dwords, kind); // exp 0448 (tag xp448)\n\tt_wait_given_up = false;\n')

# 3. The close or undo at each job's submission.
rep('\t\tho430::job_submitted(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring, kind); // exp 0430 (tag ho430)\n',
    '\t\tho430::job_submitted(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring, kind); // exp 0430 (tag ho430)\n'
    '\t\txp448::job_submitted(ib, num_dwords, r.executed_offsets, kind); // exp 0448 (tag xp448)\n')

# 4. The trace: st448's ring (zw448's dump), sources 6 (preset) and 7 (undone).
rep('''static void sg448_trace(uint8_t what, uint64_t ticket, int idx) { // exp 0448 (tag st448): the gate's events in zw448's ring
''', '''static void xp448_trace(uint8_t what, uint64_t label, uint64_t value, const char* kind, uint32_t off) { // exp 0448 (tag xp448)
	if (!st448_on() || zw448_range().size == 0) return;
	zw448_add(what, label, value, g_zw448_sub.load(), kind, -1, off);
}
static void sg448_trace(uint8_t what, uint64_t ticket, int idx) { // exp 0448 (tag st448): the gate's events in zw448's ring
''')
rep('static void sg448_trace(uint8_t, uint64_t, int) {}\n#endif\n',
    'static void sg448_trace(uint8_t, uint64_t, int) {}\n[[maybe_unused]] static void xp448_trace(uint8_t, uint64_t, uint64_t, const char*, uint32_t) {}\n#endif\n')
rep('''		else if (e.src >= 3) // exp 0448 (tag st448)
''', r'''		else if (e.src >= 6) // exp 0448 (tag xp448)
			journal("xp448:   %.3f ms ago: 0x%" PRIx64 " %s (%s at %u; submissions so far %" PRIu64 ")\n", static_cast<double>(now - e.t) / 1e6, e.label,
			        e.src == 6 ? "held 0 at its writer's submission: preset to 1" : "preset undone (its release did not run)", e.kind, e.off, e.sub);
		else if (e.src >= 3) // exp 0448 (tag st448)
''')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr448s2: unit', hashlib.md5(out).hexdigest()[:8])
