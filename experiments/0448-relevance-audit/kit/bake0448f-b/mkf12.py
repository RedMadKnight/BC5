#!/usr/bin/env python3
# bake 0448f (b), parts 1 and 2 (kit/PLAN-0448F-FAITHFUL.md), on the merged unit of 0448f (a):
#   part 1 (tag uf448): one path for lean and normal on the ten-ring module: priv113 LEAN's job record (pl439), ring
#     placement (pl439_ring_for), F4 gate (pl439_f4_writer_waits_gpu), exit drain and fault-record heads in BOTH builds;
#     the normal build keeps exp 0439's job table (rr439) and timeline as observers only, never a different decision.
#   part 2 (tag wd448): the xq439 watchdog (normal only) deleted with its submit gate (xq_gate), its label release
#     (xw_release) and its own exit drain (pl439_drain_rr): a stuck job ends at the kernel's timeout, in the fault record.
import sys

p = sys.argv[1]
s = open(p, encoding='utf-8', errors='surrogateescape').read()


def rep(a, b, n=1, what=''):
    global s
    assert s.count(a) == n, (what or a[:90], s.count(a))
    s = s.replace(a, b)


def cut(start, end, what):  # delete from the line holding `start` to the end of the line holding `end` (both once)
    global s
    assert s.count(start) == 1 and s.count(end) == 1, (what, s.count(start), s.count(end))
    a = s.rindex('\n', 0, s.index(start)) + 1
    b = s.index('\n', s.index(end) + len(end) - 1) + 1  # the end of the line holding the END of `end`
    assert a < b
    s = s[:a] + s[b:]


# ---- part 1
rep('''#ifdef BC5_LEAN
struct Pl439Job {''', '''// exp 0448 (tag uf448): priv113 lean's job record, placement, F4 gate and exit drain, now in both builds
struct Pl439Job {''', what='the lean record block')
rep('''#else
static void pl439_drain_rr(size_t* released, size_t* left); // normal: on rr439's job record, defined after xw_release
static int ex113_free_ring() { return p443_pinned() ? bc5::direct::kComputeRings - 1 : bc5::direct::kStockComputeRings - 1; } // exp 0439 (tag ex113): normal: the last ring
#endif
''', '', what='the normal side of the record block')
rep('''#ifdef BC5_LEAN
	if (pl439_force()) { // tag pl439c: the stock proof of heads.txt (the fault path cannot be provoked on stock)''',
    '''	if (pl439_force()) { // tag pl439c: the stock proof of heads.txt (the fault path cannot be provoked on stock)''', what='the exit drain fork')
rep('''#else
	pl439_drain_rr(&released, &left);
#endif
''', '', what='the normal exit drain')
rep('''#ifndef BC5_LEAN
	int xq_r = -1; // exp 0439 (tag xq439): the census scan, and the wait-aware ring with BC5_0439_XQ_RING=1
	if ((xq_ring_on() || xq_census_on()) && w428_rings() > 1) xq_r = xq_ring_for(t_queue_idx, w428_rings(), ib, num_dwords);
	if (xq_r >= 0) ring = xq_r;
	else if (const int rb = w428_rings() > 1 ? rb439_ring(t_queue_idx, w428_rings()) : -1; rb >= 0) ring = rb; // exp 0439 (tag rb439)
	else
#else
	if (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439)
	else
#endif
''', '''	if (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
	else
''', what='the placement fork')
rep('''static bool xw_f4_writer_waits_gpu(int ring, uint64_t seq); // exp 0439 (tag xw439): F4 gated on pinned rings
#else
static inline void xw_mark(const char*) {}
static inline void xw_drain_from(const char*) {}
static inline bool xw_f4_writer_waits_gpu(int ring, uint64_t seq) { return pl439_f4_writer_waits_gpu(ring, seq); } // exp 0439 (tag pl439)
#endif''', '''#else
static inline void xw_mark(const char*) {}
static inline void xw_drain_from(const char*) {}
#endif
static inline bool xw_f4_writer_waits_gpu(int ring, uint64_t seq) { return pl439_f4_writer_waits_gpu(ring, seq); } // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds''', what='the F4 fork')
rep('''#ifndef BC5_LEAN
	uint8_t                  x439 = 0;    // exp 0439 (tag dir439): 0 other, 1 GFX, 2 compute
	uint64_t                 rr   = 0;    // exp 0439 (tag rr439): its job-table id (0: not recorded)
#else
	uint64_t                 pl   = 0;    // exp 0439 (tag pl439): its lean job-record id (0: not recorded)
#endif''', '''#ifndef BC5_LEAN
	uint8_t                  x439 = 0;    // exp 0439 (tag dir439): 0 other, 1 GFX, 2 compute
	uint64_t                 rr   = 0;    // exp 0439 (tag rr439): its job-table id (0: not recorded; normal build, an observer)
#endif
	uint64_t                 pl   = 0;    // exp 0439 (tag pl439): its job-record id (0: not recorded); exp 0448 (tag uf448): both builds''', what='the job fields')
rep('''			}
#else
			pl439_done(j.pl); // exp 0439 (tag pl439)
#endif
			a109_fence(j.a109); // exp 0439 (tag a109)''', '''			}
#endif
			pl439_done(j.pl); // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
			a109_fence(j.a109); // exp 0439 (tag a109)''', what='the completion fork')
rep('''#else
		it.job.pl = pl439_submit(kind, ring, t_queue_idx, ib, num_dwords, r.seq_no); // exp 0439 (tag pl439; pl439c: the kind)
#endif''', '''#endif
		it.job.pl = pl439_submit(kind, ring, t_queue_idx, ib, num_dwords, r.seq_no); // exp 0439 (tag pl439; pl439c: the kind); exp 0448 (tag uf448): both builds''', what='the submit fork')
rep('''#ifdef BC5_LEAN
	pl439_heads(dir + "/heads.txt"); // exp 0439 (tag pl439c): the jobs in flight and each ring's standing wait
#endif''', '''	pl439_heads(dir + "/heads.txt"); // exp 0439 (tag pl439c): the jobs in flight and each ring's standing wait; exp 0448 (tag uf448): both builds''', what='the fault record heads')

rep('''static bool pl439e_placed(int queue) { // tag pl439e (normal: xq439's reservations)
	std::lock_guard lk(g_xq_mu);
	return g_xq_reserved.count(queue) != 0;
}
''', '', what="the normal build's own pl439e_placed (the record's one serves both)")

# ---- part 2
rep('''#ifndef BC5_LEAN
						xq_watchdog_start();
#endif
''', '', what='the watchdog start at a kept wait')
rep('''		if (xq_gfx_on() || xq_acb_on() || xq_ring_on() || xq_proof_on()) { xq_watchdog_start(); xq_gate(); } // exp 0439 (tag xq439): the test watchdog from the first submit; its gate''',
    '''		// exp 0448 (tag wd448): no watchdog and no gate of its own: a stuck job ends at the kernel's timeout, in the fault record''', what='the watchdog start at a submit')
rep('''static void xq_gate();                                                         // after the job record
static void xq_watchdog_start();                 // after the job record
''', '', what='the declarations')
cut('// v2 (11-25 evening, after QT2): on a job in flight for 2 s, or a stop asked by the ring rule, the watchdog drains before',
    '''		std::thread(xq_watchdog).detach();
	});
}''', 'the watchdog block')
open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(s)
print('mkf12: parts 1 (uf448) and 2 (wd448)')
