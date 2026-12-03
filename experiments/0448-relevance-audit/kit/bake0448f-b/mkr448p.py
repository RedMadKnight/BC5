#!/usr/bin/env python3
# bake 0448f kitRp (tag pr448), on kitRo's unit 5879c9fe: rule 2 of DECL-RESULTS.md section 6, the source fix for the
# first title's memory edge. Today (mw439, BC5_DIRECT_EAGER_GPU_WRITE=1 in the soft defaults) every direct map the title
# made GPU-writable is imported whole at its map call; on the first title that is all 12,406 MiB, of which about
# 4.3 GiB are pages nobody wrote that the import makes real and pins (DECLARED-MEMORY.md section 6, the census).
# With BC5_0448_WRITE_PROMOTE (std::getenv: lean too; on unless "0"): a GPU-writable map (the protection bit 0x20 of
# the title's map call, not a by-data name) is imported whole only once the command stream shows the GPU writing into
# it, before that submit: the address of a label write (RELEASE_MEM / EVENT_WRITE_EOP with data, WRITE_DATA to memory)
# in the buffer or a piece it calls or chains to, or the base of a colour or depth target (hint_targets). The map is the
# unit: the title's own map call is the extent (no window guess); a promoted map stays whole. Everything else stays with
# the by-data import and the zero cover, as without mw439. With the word, a target in a GPU-writable map no longer forces
# hint_targets' 32-MiB window: the map itself is promoted. "0" gives mw439's behaviour back (whatever its own word says).
# No list, no size, no title id: the title's map calls and the command stream before each submit.
# Normal only, the census the rule cannot answer by itself: a compute stage's buffer (a V# in COMPUTE_USER_DATA, ud434's
# rule) inside a GPU-writable map that has not been promoted: one line per such map (the first 32), and the MiB of all
# such maps at powers of two. If a compute shader writes into one of them before any label or target names it, the
# write lands where nothing is imported; these lines say how much memory that is.
#   mkr448p.py <bc5LleAgc.cpp 5879c9fe> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '5879c9fe', 'not the kitRo unit 5879c9fe'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''struct DView {
	uint64_t    va, size, off;
	std::string name;
	bool        lazy;
	bool        eager;
};
''', '''struct DView {
	uint64_t    va, size, off;
	std::string name;
	bool        lazy;
	bool        eager;
	bool        gpuw = false; // exp 0448 (tag pr448): the title's map call gave GPU write (direct memory only)
};
''')
rep('''static std::vector<DView> direct_views_build(const DState& S) {
''', r'''// exp 0448 (tag pr448): see mkr448p.py. BC5_0448_WRITE_PROMOTE (std::getenv: lean too; on unless "0").
static bool pr448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_WRITE_PROMOTE");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0448 (tag pr448): BC5_0448_WRITE_PROMOTE=%d (1: a GPU-writable map is imported whole once the stream shows the GPU writing into it)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static std::mutex            g_pr448_mu;
static std::set<uint64_t>    g_pr448_set; // the start addresses of the maps promoted
static std::atomic<uint64_t> g_pr448_gen {0};
static bool pr448_is(uint64_t start) {
	std::lock_guard lk(g_pr448_mu);
	return g_pr448_set.count(start) != 0;
}
static std::vector<DView> direct_views_build(const DState& S) {
''')
rep('''				const bool gw = mw439_eager(prot, name, offset, size); // exp 0439 (tag mw439); exp 0448: the view and its place
				static_cast<std::vector<DView>*>(p)->push_back({start, size, offset, name != nullptr ? name : "", ls415_name_class(name, false) && !gw && !ev448_on(), ls415_name_class(name, true) || gw || ev448_on()}); // exp 0448 (tag ev448)''',
    '''				const bool gw = pr448_on() ? ((prot & 0x20) != 0 && !bd412_name(name) && pr448_is(start)) : mw439_eager(prot, name, offset, size); // exp 0439 (tag mw439); exp 0448 (tag pr448): whole once promoted
				static_cast<std::vector<DView>*>(p)->push_back({start, size, offset, name != nullptr ? name : "", ls415_name_class(name, false) && !gw && !ev448_on(), ls415_name_class(name, true) || gw || ev448_on(), (prot & 0x20) != 0}); // exp 0448 (tags ev448, pr448)''')
# the views cache follows the promotions
rep('''	static uint64_t                      gen[2] = {0, 0};
''', '''	static uint64_t                      gen[2] = {0, 0};
	static uint64_t                      pgen[2] = {0, 0}; // exp 0448 (tag pr448): the promotions the list was made with
''')
rep('''	if (g != 0 && g == gen[k] && cache[k] != nullptr && (k == 0 || now - built_ns[k] < 1'000'000'000ull)) return cache[k];
''', '''	const uint64_t                       pg = g_pr448_gen.load(); // exp 0448 (tag pr448)
	if (g != 0 && g == gen[k] && pg == pgen[k] && cache[k] != nullptr && (k == 0 || now - built_ns[k] < 1'000'000'000ull)) return cache[k];
	pgen[k] = pg;
''')
rep('''		for (const uint64_t x: {v.va, v.size, v.off}) sig = (sig ^ x) * 1099511628211ull;''',
    '''		for (const uint64_t x: {v.va, v.size, v.off, static_cast<uint64_t>(v.eager)}) sig = (sig ^ x) * 1099511628211ull; // exp 0448 (tag pr448): a promotion changes it''')
# the promotion and the scan, before hint_targets (after direct_force and direct_views)
rep('''static void hint_targets(const uint32_t* ib, uint32_t num_dwords) {
''', r'''// exp 0448 (tag pr448): the GPU writes at a: the GPU-writable direct map that holds it is imported whole, now
static bool pr448_promote(uint64_t a, const char* why) {
	if (!pr448_on() || a == 0 || !g_dev) return false;
	const auto   vp    = direct_views(g_d[0]);
	const auto&  views = vp->v;
	const DView* hit   = nullptr;
	if (vp->sorted) {
		const auto it = std::partition_point(views.begin(), views.end(), [a](const DView& v) { return v.va + v.size <= a; });
		if (it != views.end() && it->va <= a) hit = &*it;
	} else {
		for (const auto& v: views)
			if (v.va <= a && a < v.va + v.size) { hit = &v; break; }
	}
	if (hit == nullptr || !hit->gpuw) return false; // not direct memory, or a map the title gave no GPU write
	bool fresh = false;
	{
		std::lock_guard lk(g_pr448_mu);
		fresh = g_pr448_set.insert(hit->va).second;
		if (fresh) g_pr448_gen++;
	}
	if (!fresh) return true; // promoted (and imported) before
	const uint64_t    va = hit->va, size = hit->size;
	const std::string name = hit->name;
	const uint64_t    asked = direct_force(va, va + size);
#ifndef BC5_LEAN // exp 0448 (tag pr448): a diagnostic line
	static std::atomic<uint64_t> n_pr {0}, mib {0};
	mib += size >> 20u;
	const uint64_t k = ++n_pr;
	if (k <= 64 || (k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0448 (tag pr448): %" PRIu64 " maps promoted whole (%" PRIu64 " MiB in all); this one: 0x%" PRIx64 " %.1f MiB \"%s\" by a GPU %s at 0x%" PRIx64 ", %.1f MiB more imported now\n", k, mib.load(), va,
		             static_cast<double>(size) / 1048576.0, name.c_str(), why, a, static_cast<double>(asked) / 1048576.0);
#else
	(void)asked;
#endif
	return true;
}
#ifndef BC5_LEAN
// exp 0448 (tag pr448): the census: a compute stage's buffer in a GPU-writable map not promoted (yet)
static void pr448_census(uint64_t a, uint64_t n) {
	const auto   vp = direct_views(g_d[0]);
	const DView* hit = nullptr;
	for (const auto& v: vp->v)
		if (v.va <= a && a < v.va + v.size) { hit = &v; break; }
	if (hit == nullptr || !hit->gpuw || pr448_is(hit->va)) return;
	static std::mutex         mu;
	static std::set<uint64_t> seen;
	static uint64_t           mib = 0, maps = 0;
	std::lock_guard           lk(mu);
	if (!seen.insert(hit->va).second) return;
	mib += hit->size >> 20u;
	const uint64_t k = ++maps;
	if (k <= 32 || (k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0448 (tag pr448): %" PRIu64 " GPU-writable maps named by a compute stage's buffer and not promoted (%" PRIu64 " MiB in all); this one: 0x%" PRIx64 " %.1f MiB \"%s\" (buffer 0x%" PRIx64 " +%" PRIu64 ")\n", k, mib,
		             hit->va, static_cast<double>(hit->size) / 1048576.0, hit->name.c_str(), a, n);
}
#endif
static void hint_targets(const uint32_t* ib, uint32_t num_dwords) {
''')
rep('''} // namespace ud434
static void k1f412_pass(''', r'''} // namespace ud434
// exp 0448 (tag pr448): before a submit: the label writes of the buffer and of the pieces it reaches promote their maps
static void pr448_scan(const uint32_t* ib, uint32_t num_dwords) {
	if (!pr448_on() || !g_dev || ib == nullptr) return;
	auto one = [&](const uint32_t* src, uint32_t len) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3) {
				const uint32_t  op = (h >> 8u) & 0xffu;
				const uint32_t* w  = src + i;
				auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
				if (op == 0x49 && l >= 8 && ((w[2] >> 29u) == 1 || (w[2] >> 29u) == 2)) pr448_promote(addr(3, 4), "label write");
				else if (op == 0x47 && l >= 6 && ((w[3] >> 29u) == 1 || (w[3] >> 29u) == 2)) pr448_promote(addr(2, 3), "label write");
				else if (op == 0x37 && l >= 5 && (((w[1] >> 8u) & 0xfu) == 1 || ((w[1] >> 8u) & 0xfu) == 2 || ((w[1] >> 8u) & 0xfu) == 5)) pr448_promote(addr(2, 3), "memory write");
#ifndef BC5_LEAN
				else if ((op == 0x76 || op == 0x9b) && l >= 3 && (w[1] & 0xffffu) >= 0x240u && (w[1] & 0xffffu) < 0x250u)
					ud434::scan(w, l, [](uint64_t ba, uint64_t bn) { pr448_census(ba, bn); });
#endif
			}
			i += l;
		}
	};
	one(ib, num_dwords);
	if (const auto pm = g_dev->sorted_mappings(); pm != nullptr) {
		const auto cr = c105_collect(ib, num_dwords, *pm);
		for (const auto& q: cr.pieces)
			if (q.src != ib) one(q.src, static_cast<uint32_t>(q.n));
	}
}
static void k1f412_pass(''')
# a target in a GPU-writable map promotes the map instead of the window
rep('''			if (vma == nullptr) { // a target in direct memory (ADR 0006)
''', '''			if (vma == nullptr && pr448_promote(addr, b.name)) continue; // exp 0448 (tag pr448): the map, not the window
			if (vma == nullptr) { // a target in direct memory (ADR 0006)
''')
rep('''	hint_targets(ib, num_dwords);
	const uint64_t t2 = SoftCp::now_ns();
''', '''	pr448_scan(ib, num_dwords); // exp 0448 (tag pr448): before the targets and the submit
	hint_targets(ib, num_dwords);
	const uint64_t t2 = SoftCp::now_ns();
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
