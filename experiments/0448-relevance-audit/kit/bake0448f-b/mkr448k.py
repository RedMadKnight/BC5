#!/usr/bin/env python3
# bake 0448f (r), on the kitRi unit 8a7e394e (tag zw448): who zeroes a slot set. A catcher, normal build only, no
# change in behaviour. The first title's hangs on kitRi (20261203-145503 and the others): a cross-queue wait stands on a
# slot label whose writer has run (the acb's RELEASE_MEM of 1 "ran", every compute fence signalled) and the label reads
# 0: it was set and zeroed before the consumer read it. BC5_0439_RR_WATCH showed the 2d00 set going 1 for two frames
# and 0 for one, a three-frame cycle. Who writes the 0, the title's CPU or a GPU packet of another job, decides the fix.
# With BC5_0448_ZW_RANGE=<base>,<size> (hex; size at most 0x10000; std::getenv, read once; unset: the catcher is off)
# every submission to the kernel (submit_now) is
#   (1) scanned, its top level and the pieces it reaches, for packets that write 0 into the range (WRITE_DATA,
#       RELEASE_MEM / EVENT_WRITE_EOP with 32/64-bit data): "GPU packet", with the submission's number, kind, ring and
#       offset (it runs later, when the GPU reaches it);
#   (2) preceded by a sample of the range (where the GPU has it mapped): every 64-bit word that went from non-zero to 0
#       since the previous sample is logged as "went to 0 before submission N" (a CPU write or a GPU write that landed).
# The last 512 events stay in a ring; at a fault record (fr412) they are written to the journal, oldest first, so the
# record's journal-tail shows, for the label a head waits on, its last "went to 0" and any GPU packet that zeroes it.
# A "went to 0" with no GPU packet of 0 for that label in the ring before it: the title's CPU zeroed it.
#   mkr448k.py <bc5LleAgc.cpp 8a7e394e> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '8a7e394e', 'not the kitRi unit 8a7e394e'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


ZW = r'''#ifndef BC5_LEAN // exp 0448 (tag zw448): see mkr448k.py
struct Zw448Ev {
	uint64_t t = 0, label = 0, sub = 0, value = 0;
	int      ring = 0;
	uint32_t off = 0;
	uint8_t  src = 0; // 0: a GPU packet writing 0, found at its submission; 1: sampled, went to 0 before that submission
	char     kind[8] = {};
};
static Zw448Ev               g_zw448[512];
static std::atomic<uint64_t> g_zw448_n {0}, g_zw448_sub {0};
static std::mutex            g_zw448_mu;
static std::vector<uint64_t> g_zw448_prev;
struct Zw448Range {
	uint64_t base = 0, size = 0;
};
static const Zw448Range& zw448_range() {
	static const Zw448Range v = [] {
		Zw448Range  r;
		const char* e = std::getenv("BC5_0448_ZW_RANGE");
		if (e != nullptr && e[0] != 0) {
			char* end = nullptr;
			r.base    = std::strtoull(e, &end, 16) & ~7ull;
			if (end != nullptr && *end == ',') r.size = std::strtoull(end + 1, &end, 16) & ~7ull;
			if (r.size > 0x10000) r.size = 0x10000;
		}
		std::fprintf(stderr, "[bc5] exp 0448 (tag zw448): slot zeroing catcher %s (range 0x%" PRIx64 " + 0x%" PRIx64 ")\n", r.size != 0 ? "on" : "off", r.base, r.size);
		return r;
	}();
	return v;
}
static void zw448_add(uint8_t src, uint64_t label, uint64_t value, uint64_t sub, const char* kind, int ring, uint32_t off) {
	const uint64_t k = g_zw448_n.fetch_add(1);
	Zw448Ev&       e = g_zw448[k & 511u];
	e.t = SoftCp::now_ns(), e.label = label, e.value = value, e.sub = sub, e.ring = ring, e.off = off, e.src = src;
	std::snprintf(e.kind, sizeof e.kind, "%s", kind != nullptr ? kind : "?");
}
static void zw448_submit(const uint32_t* ib, uint32_t n, const char* kind, int ring) {
	const Zw448Range& r = zw448_range();
	if (r.size == 0 || !g_dev || ib == nullptr) return;
	const uint64_t sub = ++g_zw448_sub;
	const auto     pm  = g_dev->sorted_mappings();
	if (pm != nullptr && covered_sorted(*pm, r.base, r.size)) { // (2) the sample before this submission
		std::lock_guard lk(g_zw448_mu);
		const size_t    words = static_cast<size_t>(r.size / 8u);
		if (g_zw448_prev.size() != words) g_zw448_prev.assign(words, 0);
		for (size_t w = 0; w < words; w++) {
			const uint64_t a = r.base + 8u * w;
			const uint64_t v = *reinterpret_cast<const volatile uint64_t*>(a);
			if (g_zw448_prev[w] != 0 && v == 0) zw448_add(1, a, g_zw448_prev[w], sub, kind, ring, 0);
			g_zw448_prev[w] = v;
		}
	}
	auto one = [&](const uint32_t* src, uint32_t len) { // (1) packets of this submission that write 0 into the range
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3) {
				const uint32_t op = (h >> 8u) & 0xffu;
				const uint32_t* w = src + i;
				auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
				uint64_t a = 0, v = 1;
				if (op == 0x49 && l >= 8) { const uint32_t ds = w[2] >> 29u; if (ds == 1 || ds == 2) { a = addr(3, 4); v = ds == 1 ? w[5] : (w[5] | (static_cast<uint64_t>(w[6]) << 32u)); } }
				else if (op == 0x47 && l >= 6) { const uint32_t ds = w[3] >> 29u; if (ds == 1 || ds == 2) { a = addr(2, 3); v = ds == 1 ? w[4] : (w[4] | (static_cast<uint64_t>(w[5]) << 32u)); } }
				else if (op == 0x37 && l >= 5) { const uint32_t d = (w[1] >> 8u) & 0xfu; if (d == 1 || d == 2 || d == 5) { a = addr(2, 3); v = w[4]; } }
				if (a >= r.base && a < r.base + r.size && v == 0) zw448_add(0, a, 0, sub, kind, ring, src == ib ? i : 0x80000000u | i);
			}
			i += l;
		}
	};
	one(ib, n);
	if (pm != nullptr) {
		const auto cr = c105_collect(ib, n, *pm);
		for (const auto& q: cr.pieces)
			if (q.src != ib) one(q.src, static_cast<uint32_t>(q.n));
	}
}
static void zw448_dump() {
	if (zw448_range().size == 0) return;
	const uint64_t n     = g_zw448_n.load();
	const uint64_t first = n > 512 ? n - 512 : 0;
	const uint64_t now   = SoftCp::now_ns();
	journal("zw448 (exp 0448): the last %" PRIu64 " zeroing events in 0x%" PRIx64 " + 0x%" PRIx64 " (of %" PRIu64 "), oldest first; %" PRIu64 " submissions so far\n", n - first, zw448_range().base,
	        zw448_range().size, n, g_zw448_sub.load());
	for (uint64_t k = first; k < n; k++) {
		const Zw448Ev& e = g_zw448[k & 511u];
		if (e.src == 1)
			journal("zw448:   %.3f ms ago: 0x%" PRIx64 " went 0x%" PRIx64 " -> 0 before submission %" PRIu64 " (%s, ring %d)\n", static_cast<double>(now - e.t) / 1e6, e.label, e.value, e.sub, e.kind, e.ring);
		else
			journal("zw448:   %.3f ms ago: GPU packet writing 0 to 0x%" PRIx64 " in submission %" PRIu64 " (%s, ring %d) at %s%u\n", static_cast<double>(now - e.t) / 1e6, e.label, e.sub, e.kind, e.ring,
			        (e.off & 0x80000000u) != 0 ? "a piece's " : "", e.off & 0x7fffffffu);
	}
	std::fprintf(stderr, "[bc5] exp 0448 (tag zw448): %" PRIu64 " zeroing events written to the journal at the fault\n", n - first);
}
#endif
'''

rep('''[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc); // exp 0412 (tag fr412), below
''', '''[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc); // exp 0412 (tag fr412), below
#ifndef BC5_LEAN
static void zw448_dump(); // exp 0448 (tag zw448), with submit_now
#endif
''')
rep('''	g_fp448_fault.store(true); // exp 0448 (tag fp448)
#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean
	gw448_line();              // exp 0448 (tag gw448)
#endif
''', '''	g_fp448_fault.store(true); // exp 0448 (tag fp448)
#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean
	gw448_line();              // exp 0448 (tag gw448)
	zw448_dump();              // exp 0448 (tag zw448)
#endif
''')
rep('''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
#ifndef BC5_LEAN''', ZW + '''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
#ifndef BC5_LEAN''')
rep('''	pl439_gate(); // exp 0439 (tag pl439): the exit drain's block, and its arming at the first pinned submit
''', '''	pl439_gate(); // exp 0439 (tag pl439): the exit drain's block, and its arming at the first pinned submit
#ifndef BC5_LEAN
	zw448_submit(ib, num_dwords, kind, ring); // exp 0448 (tag zw448)
#endif
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
