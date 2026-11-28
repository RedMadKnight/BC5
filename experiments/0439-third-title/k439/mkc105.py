#!/usr/bin/env python3
# BC5 exp 0439 (tag c105, 11-27, the top session's priv105): one ib_chain::collect per buffer per submit, shared by every
# user. game-main's samples in k12 (priv104 normal): ib_chain::targets_of, covered_sorted and collect lead BC5's own share;
# the same buffer's chain is collected by several users of one submit (the flat-aperture rewrite, the chain writers'
# registration, pl439's placement, the piece imports, ...), each walking it again with the same coverage test.
# c105_collect(ib, n, index) returns the result of bc5::ib_chain::collect(ib, n, covered_sorted on index, rule on), from a
# thread-local cache of 8 entries keyed by (submit generation, ib, n, the index's address and size). The
# generation steps at every submit_now's return, so a buffer's walk is reused only within the submit that carries it (a
# title cannot rewrite a buffer it has not yet had submitted). Universal, no switch.
# Normal build only: every cache hit is checked against a fresh walk (pieces' src, n, depth, parent, chained, and the
# counters); a mismatch is counted and printed (the first 8 and at powers of two). Lean has no check.
# Every call of the form collect(X, Y, [&pm]/[pm] covered_sorted(*pm, ...), true) and the flat-aperture rewrite's walk
# (cov over *maps_p) go through it.
# Usage: python3 mkc105.py <d2/new>   (after mkpl439e.py)
import os
import re
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag c105)' not in s and '(tag pl439e)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


MOD = r'''static bool covered_sorted(const bc5::direct::MappingIndex& maps, uint64_t a, uint64_t bytes);
// ---- exp 0439 (tag c105): one ib_chain::collect per buffer per submit (see mkc105.py) ----
static std::atomic<uint64_t> g_c105_gen {1}; // steps at every submit_now's return
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_c105_hits {0}, g_c105_bad {0};
#endif
struct C105Ent {
	uint64_t                gen = 0;
	const uint32_t*         ib  = nullptr;
	size_t                  n = 0, isz = 0;
	const void*             idx = nullptr;
	bc5::ib_chain::Result   r;
};
static thread_local C105Ent  t_c105[8];
static thread_local unsigned t_c105_next = 0;
static bc5::ib_chain::Result c105_collect(const uint32_t* ib, size_t n, const bc5::direct::MappingIndex& idx) {
	const uint64_t gen = g_c105_gen.load(std::memory_order_relaxed);
	auto           cov = [&idx](uint64_t a, uint64_t b) { return covered_sorted(idx, a, b); };
	for (const C105Ent& e: t_c105) {
		if (e.gen != gen || e.ib != ib || e.n != n || e.idx != &idx || e.isz != idx.size()) continue;
#ifndef BC5_LEAN
		{ // the proof: the cached walk equals a fresh one
			const auto f  = bc5::ib_chain::collect(ib, n, cov, true);
			bool       eq = f.pieces.size() == e.r.pieces.size() && f.chains == e.r.chains && f.longest_chain == e.r.longest_chain && f.over_depth == e.r.over_depth &&
			          f.over_cap == e.r.over_cap && f.cycle == e.r.cycle && f.chain_cap == e.r.chain_cap;
			for (size_t k = 0; eq && k < f.pieces.size(); k++) {
				const auto &a = f.pieces[k], &b = e.r.pieces[k];
				eq = a.src == b.src && a.n == b.n && a.depth == b.depth && a.parent == b.parent && a.chained == b.chained;
			}
			const uint64_t h = ++g_c105_hits;
			if (!eq) {
				const uint64_t m = ++g_c105_bad;
				if (m <= 8 || (m & (m - 1)) == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag c105): MISMATCH %" PRIu64 " (of %" PRIu64 " hits): ib %p n %zu: cached %zu pieces, fresh %zu\n", m, h, static_cast<const void*>(ib), n, e.r.pieces.size(), f.pieces.size());
			}
			if ((h & (h - 1)) == 0 && h >= 1024) std::fprintf(stderr, "[bc5] exp 0439 (tag c105): %" PRIu64 " cache hits, %" PRIu64 " mismatches\n", h, g_c105_bad.load());
		}
#endif
		return e.r;
	}
	auto      r = bc5::ib_chain::collect(ib, n, cov, true);
	C105Ent&  e = t_c105[t_c105_next++ & 7u];
	e.gen = gen; e.ib = ib; e.n = n; e.idx = &idx; e.isz = idx.size();
	e.r   = r;
	return r;
}
struct C105Step { // at submit_now's return
	~C105Step() { g_c105_gen.fetch_add(1, std::memory_order_relaxed); }
};
'''
rep('''static bool covered_sorted(const bc5::direct::MappingIndex& maps, uint64_t a, uint64_t bytes);
''', MOD)
# the standard calls
pat = re.compile(r'bc5::ib_chain::collect\(([^;]*?), \[&?pm\]\(uint64_t a, uint64_t b\) \{ return covered_sorted\(\*pm, a, b\); \}, true\)')
s, k = pat.subn(lambda m: 'c105_collect(' + m.group(1) + ', *pm)', s)
assert k >= 12, k
# the flat-aperture rewrite's walk (lean too)
rep('''			const auto            cov = [&maps_p](uint64_t a, uint64_t b) { return covered_sorted(*maps_p, a, b); };
			const auto            cr  = bc5::ib_chain::collect(ib, num_dwords, cov, true);''',
    '''			const auto            cov = [&maps_p](uint64_t a, uint64_t b) { return covered_sorted(*maps_p, a, b); };
			const auto            cr  = c105_collect(ib, num_dwords, *maps_p); // exp 0439 (tag c105)''')
# the generation steps at submit_now's return
rep('''	const Pl439Inflight pl439_inflight_; // exp 0439 (tag pl439b): in flight until this submit returns (its kernel submit and its record)
''', '''	const Pl439Inflight pl439_inflight_; // exp 0439 (tag pl439b): in flight until this submit returns (its kernel submit and its record)
	const C105Step      c105_step_; // exp 0439 (tag c105): the collect cache's generation steps when this submit returns
''')
print('mkc105: %d standard calls replaced' % k)
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkc105: patched', U)
