#!/usr/bin/env python3
# bake 0448f (r), on the kitRh unit 5b6d0514 (tags lc448, lw448): the third title's hang on kitRg (20261203-132505).
# The GFX ring's head (dcb #8789, 1639 dwords) waits at a piece+22 for 0x20000081c0 == 0x51d (reads 0x51c); acb #8788
# (queue 24) waits for 0x2013172fc0 == 1; neither has a writer in flight. Both labels are among the 7 writes of the
# compute ring slice 6125 (t 24.8 s) that r438 registered early and that "never reached the ring" (b438's BUG line):
# the slice's jobs did not carry them, and acbs are never replayed on the host (acbs.txt: 0 replays of 112), so no one
# writes them and every wait on them stands until the kernel's timeout. The same BUG line is in 15 earlier records,
# (k) and (r) included: an old bug, not one of kitRf's parts.
# - lc448 (a catcher, normal only): at a slice's end with lost writes, one block names the slice's ring part(s), each
#   IB target it points at (address, size, the part already done, whether the GPU has it mapped), and for each lost
#   write where it sits (IB, offset, packet), whether its address is GPU-mapped now, and how many writes the slice's jobs
#   registered for real. That tells a dropped packet (filter: unmapped operand) from a target IB NOP-ed or never sent.
# - lw448 (BC5_0448_LOST_WRITES, std::getenv: lean too; on unless "0"), the H2 candidate: a label write the GPU cannot
#   do because its address is not in the GPU's mappings is done on the CPU, in stream order:
#     (a) a lost write of a compute slice whose address is not GPU-mapped: written on the CPU behind the slice's last
#         job (post_on its completion class), as the acb's RELEASE_MEM would have written it at the job's end;
#     (b) a no-marks dcb replay (ro112) no longer skips a guest write whose address is not GPU-mapped (the GPU never
#         got that packet: the filter dropped it as unmapped), so the replay writes it.
#   A lost write whose address IS GPU-mapped is left as it is (its packet did not go for another reason: lc448 says
#   which). Note: the hung dcb waits on 0x20000081c0 on the GPU, so that address was GPU-mapped at its submit; (a) may
#   then not fire for it. lc448 decides.
#   mkr448i.py <bc5LleAgc.cpp 5b6d0514> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '5b6d0514', 'not the kitRh unit 5b6d0514'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# the word, beside fs448's (namespace Bc5Gc: seen by SoftCp and Direct)
rep('''static bool fm448_on() {
''', r'''static bool lw448_on() { // exp 0448 (tag lw448): see mkr448i.py. BC5_0448_LOST_WRITES (std::getenv: lean too; on unless "0")
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_LOST_WRITES");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool fm448_on() {
''')
# the GPU-mapped test, declared in the first Direct block (before SoftCp)
rep('''static void post_on(int cls, std::function<void(bool failed)> fn); // exp 0448 (tag cs448): 0 the graphics queue
''', '''static void post_on(int cls, std::function<void(bool failed)> fn); // exp 0448 (tag cs448): 0 the graphics queue
static bool lw448_gpu_mapped(uint64_t a, uint64_t bytes);           // exp 0448 (tag lw448): below, with r438
static int  lw448_cls();                                            // exp 0448 (tag lw448): t_cq_class, below
''')
# (b): ro112 writes on the CPU what the GPU could not
rep('''	if (!t_ro112) return false;
	if (a < kRo112GuestTop) {
''', '''	if (!t_ro112) return false;
	if (a < kRo112GuestTop && lw448_on() && !Direct::lw448_gpu_mapped(a, 4)) return false; // exp 0448 (tag lw448): the GPU never got this write
	if (a < kRo112GuestTop) {
''')
# the slice's ring parts, kept for lc448
rep('''static void r438_begin(const uint32_t* s1, uint32_t n1, const uint32_t* s2, uint32_t n2) {
	if (!r438_on() || !g_async) return; // exp 0438 (r438h): sync mode registers no pending write, so nothing early
''', r'''// exp 0448 (tag lw448): is [a, a + bytes) in the GPU's mappings now
static bool lw448_gpu_mapped(uint64_t a, uint64_t bytes) {
	if (!g_dev) return true;
	const auto maps = g_dev->sorted_mappings();
	return maps == nullptr || covered_sorted(*maps, a, bytes);
}
static thread_local const uint32_t* t_lc448_s1 = nullptr; // exp 0448 (tags lc448, lw448): the slice's ring parts
static thread_local const uint32_t* t_lc448_s2 = nullptr;
static thread_local uint32_t        t_lc448_n1 = 0, t_lc448_n2 = 0;
#ifndef BC5_LEAN // exp 0448 (tag lc448): see mkr448i.py
static void lc448_dump(const std::vector<PendingLabelWrite>& lost) {
	static std::atomic<uint32_t> n_said {0};
	if (n_said++ >= 16) return;
	journal("lc448 (exp 0448): slice %" PRIu64 " ended with %zu lost writes; its jobs registered %zu writes for real; ring parts %p+%u, %p+%u\n", t_r438_slice, lost.size(), t_r438_real.size(),
	        static_cast<const void*>(t_lc448_s1), t_lc448_n1, static_cast<const void*>(t_lc448_s2), t_lc448_n2);
	for (const auto& w: lost) journal("lc448 (exp 0448):   lost 0x%" PRIx64 " <- 0x%" PRIx64 " (%u bits): GPU-mapped now %s\n", w.label, w.value, w.is64 ? 64u : 32u, lw448_gpu_mapped(w.label, w.is64 ? 8 : 4) ? "yes" : "NO");
	auto part = [&](const uint32_t* ring_part, uint32_t n) {
		for (uint32_t k = 0; ring_part != nullptr && k < n;) {
			const uint32_t hh = ring_part[k];
			uint32_t       ll = 1;
			if ((hh >> 30u) == 3) { const uint32_t c = (hh >> 16u) & 0x3fffu; ll = c == 0x3fffu ? 1 : c + 2; }
			if ((hh >> 30u) == 3 && (((hh >> 8u) & 0xffu) == 0x3f || ((hh >> 8u) & 0xffu) == 0x33) && ll >= 4 && k + ll <= n) {
				const uint64_t ta = (ring_part[k + 1] & ~3u) | (static_cast<uint64_t>(ring_part[k + 2] & 0xffu) << 32u);
				const uint32_t tn = ring_part[k + 3] & 0xfffffu;
				const auto*    ib = reinterpret_cast<const uint32_t*>(ta);
				uint32_t       done = 0;
				for (const auto& e: g_acb_heads)
					if (e.ib == ib && e.num_dwords == tn) done = e.done;
				journal("lc448 (exp 0448):   ring part +%u: IB 0x%" PRIx64 " %u dwords (done to %u), GPU-mapped %s\n", k, ta, tn, done, lw448_gpu_mapped(ta, static_cast<uint64_t>(tn) * 4u) ? "yes" : "NO");
				for (uint32_t q = done; ta != 0 && q < tn;) {
					const uint32_t* w = ib + q;
					const uint32_t  h = w[0];
					uint32_t        len = 1;
					if ((h >> 30u) == 3 || (h >> 30u) == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
					if (q + len > tn) break;
					const uint32_t op = (h >> 8u) & 0xffu;
					auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
					uint64_t a = 0;
					if ((h >> 30u) == 3 && op == 0x49 && len >= 8) a = addr(3, 4);
					else if ((h >> 30u) == 3 && op == 0x47 && len >= 6) a = addr(2, 3);
					else if ((h >> 30u) == 3 && op == 0x37 && len >= 5) a = addr(2, 3);
					for (const auto& lw: lost)
						if (a != 0 && a == lw.label) journal("lc448 (exp 0448):     0x%" PRIx64 " written by op 0x%x (%u dwords) at %u of that IB\n", a, op, len, q);
					q += len;
				}
			}
			k += ll;
		}
	};
	part(t_lc448_s1, t_lc448_n1);
	part(t_lc448_s2, t_lc448_n2);
}
#endif
static void r438_begin(const uint32_t* s1, uint32_t n1, const uint32_t* s2, uint32_t n2) {
	t_lc448_s1 = s1, t_lc448_n1 = n1, t_lc448_s2 = s2, t_lc448_n2 = n2; // exp 0448 (tags lc448, lw448)
	if (!r438_on() || !g_async) return; // exp 0438 (r438h): sync mode registers no pending write, so nothing early
''')
# at the slice's end: the catcher, and (a)
rep('''#ifndef BC5_LEAN
	for (const auto& w: lost) {
		const uint64_t k = g_r438_lost++;
''', r'''	if (lw448_on() && !lost.empty()) { // exp 0448 (tag lw448): what the GPU cannot write is written on the CPU, behind the slice's last job
		std::vector<PendingLabelWrite> cpu;
		for (const auto& w: lost)
			if (!lw448_gpu_mapped(w.label, w.is64 ? 8 : 4)) cpu.push_back(w);
		if (!cpu.empty()) {
			static std::atomic<uint64_t> n_lw {0};
			n_lw += cpu.size();
#ifndef BC5_LEAN
			journal("lw448 (exp 0448): %zu lost writes of slice %" PRIu64 " not GPU-mapped: written on the CPU behind its last job (%" PRIu64 " so far)\n", cpu.size(), t_r438_slice, n_lw.load());
#endif
			post_on(lw448_cls(), [cpu](bool) {
				for (const auto& w: cpu) {
					if (w.is64) *reinterpret_cast<volatile uint64_t*>(w.label) = w.value;
					else *reinterpret_cast<volatile uint32_t*>(w.label) = static_cast<uint32_t>(w.value);
				}
			});
		}
	}
#ifndef BC5_LEAN
	if (!lost.empty()) lc448_dump(lost); // exp 0448 (tag lc448)
	for (const auto& w: lost) {
		const uint64_t k = g_r438_lost++;
''')
rep('''static void post_on(int cls, std::function<void(bool failed)> fn) { // exp 0448 (tag cs448)
''', '''static int lw448_cls() { return t_cq_class; } // exp 0448 (tag lw448): the class of this thread's last fence
static void post_on(int cls, std::function<void(bool failed)> fn) { // exp 0448 (tag cs448)
''')
rep('''static void post_on(int, std::function<void(bool failed)> fn) { fn(false); } // exp 0448 (tag cs448)
''', '''static void post_on(int, std::function<void(bool failed)> fn) { fn(false); } // exp 0448 (tag cs448)
static bool lw448_gpu_mapped(uint64_t, uint64_t) { return true; } // exp 0448 (tag lw448)
static int  lw448_cls() { return 0; }                             // exp 0448 (tag lw448)
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
