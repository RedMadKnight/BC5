#!/usr/bin/env python3
# BC5 exp 0439 (tag pl439, 11-27, the top session's priv101): the pinned layout as a player gets it, in the LEAN build, and
# an exit drain in both builds.
#   1. Exit drain (both builds; the top's defect of k9e: at "Event: quit" two acbs stood in their label waits, the process
#      closed the device and the kernel timed out compute rings 1.2.0 and 1.1.0 after 10 s). With the pinned layout's GPU
#      waits on (p443_pinned() and XQ_GFX or XQ_ACB), the first submit arms: at_quick_exit (the window's quit returns into
#      std::quick_exit(0), emulator.cpp Execute), atexit, and SIGTERM/SIGINT (a handler writes an eventfd; a thread runs the
#      drain and ends with _Exit(128 + signal)). The drain: new submits blocked at submit_now (pl439_gate), then every 20 ms
#      each ring's oldest job in flight gets the wait it stands at released by a forward CPU write (as the xq439 watchdog's
#      drain: ==, >= the reference, > the reference + 1; never <, <=, !=), until no job is in flight (the completion thread
#      marks them done from their fences) or 5 s (under the kernel's 10-s job timeout). One stderr line with the counts.
#      Normal: on rr439's job record (BC5_0439_RR_RECORD=1, as every pinned kit sets); lean: on pl439's own record (2).
#   2. Lean: a minimal job record (ring, queue, kernel seq, done, carries-a-wait, the buffer as submitted), filled at the
#      same submit and completion points as rr439's (which is normal-only), no journal.
#   3. Lean: XQ_RING's wait-aware ring placement (xq_ring_for without the census, its journal, XQ_RING_SKIP): a queue with
#      a job in flight keeps its ring; a wait-carrying job takes a ring with no other queue's job, any job a ring with no
#      other queue's wait-carrying job; else it is held (20-us polls). Where normal STOPs the run (its queue's ring holds
#      another queue's wait-carrying job), lean holds too; a hold is bounded at 2 s, then the least-loaded ring is taken
#      (counted, one stderr line per 2^k).
#   4. Lean: xw439's F4 gate: no kernel dependency of a job on a writer job that itself waits on the GPU (the stub returned
#      false, so F4 always added it: ZT16's cycle).
# All of it only when p443_pinned() and a GPU-side wait switch is on; on stock nothing changes. BC5_0439_PL_FORCE=1 turns it on
# anywhere (the stock proof of the code; both builds; to be removed at a bake).
# Usage: python3 mkpl439.py <d2/new>   (after mkcl439.py)
import os
import re
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pl439)' not in s and '(tag cl439)' in s and '(tag xw439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


MOD = r'''// ---- exp 0439 (tag pl439, 11-27): the pinned layout in lean and the exit drain in both builds (see mkpl439.py) ----
static bool pl439_force() { // BC5_0439_PL_FORCE=1: the stock proof of pl439's code (record, placement, F4 gate, exit drain) without pinning; removed at a bake
	static const bool v = [] { const char* e = std::getenv("BC5_0439_PL_FORCE"); const bool b = e != nullptr && e[0] == '1' && e[1] == 0; if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): BC5_0439_PL_FORCE=1 (the stock proof)\n"); return b; }();
	return v;
}
static bool pl439_on() { return (p443_pinned() && (xq_gfx_on() || xq_acb_on())) || pl439_force(); }
static std::atomic<bool> g_pl_exit {false};
static int               g_pl_efd = -1;
static void pl439_exit_drain();
static void pl439_exit_arm() {
	static std::once_flag f;
	std::call_once(f, [] {
		if (!pl439_on()) return;
		std::at_quick_exit(pl439_exit_drain);
		std::atexit(pl439_exit_drain);
		g_pl_efd = eventfd(0, EFD_CLOEXEC);
		if (g_pl_efd >= 0) {
			struct sigaction sa {};
			sa.sa_handler = [](int sig) { const uint64_t v = static_cast<uint64_t>(sig); const ssize_t w = write(g_pl_efd, &v, sizeof v); (void)w; };
			sigemptyset(&sa.sa_mask);
			sigaction(SIGTERM, &sa, nullptr);
			sigaction(SIGINT, &sa, nullptr);
			std::thread([] {
				pthread_setname_np(pthread_self(), "bc5-pl-exit");
				uint64_t v = 0;
				while (read(g_pl_efd, &v, sizeof v) != static_cast<ssize_t>(sizeof v)) {}
				pl439_exit_drain();
				std::_Exit(128 + static_cast<int>(v > 64 ? 15 : v));
			}).detach();
		}
		std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): exit drain armed (quit, exit, SIGTERM, SIGINT)\n");
	});
}
static void pl439_gate() { // at submit_now: nothing new goes once the exit drain has begun
	pl439_exit_arm();
	if (g_pl_exit.load())
		for (;;) std::this_thread::sleep_for(std::chrono::seconds(1));
}
#ifdef BC5_LEAN
struct Pl439Job {
	uint64_t              id = 0, kseq = 0;
	int                   ring = 0, queue = -1;
	bool                  done = true, xqw = false;
	std::vector<uint32_t> ibc;
};
static std::mutex                          g_pl_mu;
static Pl439Job                            g_pl_jobs[512];
static uint64_t                            g_pl_next = 1;   // under g_pl_mu
static std::map<int, std::pair<int, bool>> g_pl_reserved;   // under g_pl_mu: queue -> (ring, carries) chosen, not yet recorded
static thread_local bool                   t_pl_w = false;  // the compute job this thread places carries a memory wait
static std::atomic<uint64_t>               g_pl_bounds {0};
static uint64_t pl439_submit(int ring, int queue, const uint32_t* ib, uint32_t n, uint64_t kseq) {
	if (!pl439_on()) return 0;
	std::lock_guard lk(g_pl_mu);
	const uint64_t id = g_pl_next++;
	Pl439Job&      j  = g_pl_jobs[id & 511u];
	j                 = Pl439Job {};
	j.id = id; j.kseq = kseq; j.ring = ring; j.queue = queue; j.done = false;
	j.xqw = ring != bc5::direct::kGfxRing && t_pl_w;
	if (ring != bc5::direct::kGfxRing) { t_pl_w = false; g_pl_reserved.erase(queue); }
	if (n <= 16384) j.ibc.assign(ib, ib + n);
	return id;
}
static void pl439_done(uint64_t id) {
	if (id == 0) return;
	std::lock_guard lk(g_pl_mu);
	Pl439Job& j = g_pl_jobs[id & 511u];
	if (j.id == id) j.done = true;
}
// the memory waits of a stream (root and chained pieces) on GPU-mapped labels it has not written earlier itself (xq_carries)
static bool pl439_carries(const uint32_t* ib, uint32_t n) {
	if (!g_dev) return false;
	const auto pm = g_dev->sorted_mappings();
	if (pm == nullptr) return false;
	auto one = [&pm](const uint32_t* src, uint32_t len) {
		std::vector<uint64_t> written;
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			const uint32_t  op = (h >> 8u) & 0xffu;
			const uint32_t* p  = src + i;
			if (type == 3) {
				const uint32_t dst_sel = l >= 2 ? (p[1] >> 8u) & 0xfu : 0;
				if (op == 0x37 && l >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
				else if (op == 0x49 && l >= 6) written.push_back((p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u));
				else if ((op == 0x47 || op == 0x1e) && l >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
				else if (((op == 0x3c && l >= 6) || (op == 0x93 && l >= 9)) && ((p[1] >> 4u) & 1u) != 0) {
					const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
					if (std::find(written.begin(), written.end(), label) == written.end() && covered_sorted(*pm, label & ~7ull, 8)) return true;
				}
			}
			i += l;
		}
		return false;
	};
	if (one(ib, n)) return true;
	const auto cr = bc5::ib_chain::collect(ib, n, [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
	for (const auto& q: cr.pieces)
		if (q.src != ib && one(q.src, q.n)) return true;
	return false;
}
// XQ_RING's placement (xq_ring_for), lean: -1 when off
static int pl439_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {
	if (!pl439_on()) return -1;
	if (rings > bc5::direct::kComputeRings) rings = bc5::direct::kComputeRings;
	const bool w = pl439_carries(ib, n);
	t_pl_w       = w;
	const uint64_t th = SoftCp::now_ns();
	for (;;) {
		{
		int own = -1;
		int other_jobs[bc5::direct::kComputeRings] = {}, other_wait[bc5::direct::kComputeRings] = {}, load[bc5::direct::kComputeRings] = {};
		std::lock_guard lk(g_pl_mu);
		for (const Pl439Job& j: g_pl_jobs) {
			if (j.id == 0 || j.done || j.ring < 0 || j.ring >= rings) continue;
			load[j.ring]++;
			if (j.queue == queue) own = j.ring;
			else {
				other_jobs[j.ring]++;
				if (j.xqw) other_wait[j.ring]++;
			}
		}
		for (const auto& [q, rw]: g_pl_reserved) {
			if (rw.first < 0 || rw.first >= rings) continue;
			load[rw.first]++;
			if (q == queue) { if (own < 0) own = rw.first; continue; }
			other_jobs[rw.first]++;
			if (rw.second) other_wait[rw.first]++;
		}
		int  pick = -1;
		bool hold = false;
		if (own >= 0) {
			pick = own;
			hold = other_wait[own] != 0 || (w && other_jobs[own] != 0); // normal: the first STOPs the run, the second holds
		} else {
			for (int r = 0; r < rings; r++) {
				const bool ok = w ? other_jobs[r] == 0 : other_wait[r] == 0;
				if (ok && (pick < 0 || load[r] < load[pick])) pick = r;
			}
			hold = pick < 0;
		}
		if (hold && SoftCp::now_ns() - th >= 2'000'000'000ull) {
			if (pick < 0)
				for (int r = 0; r < rings; r++)
					if (pick < 0 || load[r] < load[pick]) pick = r;
			const uint64_t b = ++g_pl_bounds;
			if ((b & (b - 1)) == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): %" PRIu64 " ring placements at the 2-s hold bound (queue %d -> ring %d)\n", b, queue, pick);
			hold = false;
		}
		if (!hold) {
			g_pl_reserved[queue] = {pick, w};
			return pick;
		}
		} // g_pl_mu released before the poll's sleep
		std::this_thread::sleep_for(std::chrono::microseconds(20));
	}
}
// xw439's F4 gate, lean: the writer job (ring, kernel seq) waits on the GPU in its root or pieces
static bool pl439_f4_writer_waits_gpu(int ring, uint64_t seq) {
	if (!pl439_on()) return false;
	std::vector<uint32_t> ibc;
	{
		std::lock_guard lk(g_pl_mu);
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done && j.ring == ring && j.kseq == seq) { ibc = j.ibc; break; }
	}
	if (ibc.empty()) return false;
	auto scan = [](const uint32_t* b, uint32_t n) {
		for (uint32_t i = 0; i < n;) {
			const uint32_t h = b[i], type = h >> 30u;
			uint32_t       len = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
			if (i + len > n) break;
			const uint32_t op = (h >> 8u) & 0xffu;
			if (type == 3 && (((op == 0x3c && len >= 6) || (op == 0x93 && len >= 9)) && ((b[i + 1] >> 4u) & 1u) != 0)) return true;
			i += len;
		}
		return false;
	};
	if (scan(ibc.data(), static_cast<uint32_t>(ibc.size()))) return true;
	if (!g_dev) return false;
	const auto pm = g_dev->sorted_mappings();
	if (pm == nullptr) return false;
	const auto cr = bc5::ib_chain::collect(ibc.data(), static_cast<uint32_t>(ibc.size()), [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
	for (const auto& q: cr.pieces)
		if (q.src != ibc.data() && scan(q.src, q.n)) return true;
	return false;
}
// the drain's walk (xw439's xw_walk / xw_head_wait / xw_release, lean copies)
struct Pl439Wait {
	uint64_t cpu = 0, cur = 0, ref = 0, mask = 0;
	uint32_t fn  = 0;
	bool     is64 = false;
};
static uint64_t pl439_cpu_of(uint64_t label, const bc5::direct::MappingIndex* pm) {
	if (pm != nullptr && covered_sorted(*pm, label & ~7ull, 8)) return label;
	if (g_dev && g_dev->code_area() != nullptr && label >= bc5::direct::Device::kCodeVa && label < bc5::direct::Device::kCodeVa + (8ull << 20))
		return reinterpret_cast<uint64_t>(g_dev->code_area()) + (label - bc5::direct::Device::kCodeVa);
	return 0;
}
static int pl439_walk(const uint32_t* ib, uint32_t n, const bc5::direct::MappingIndex* pm, int depth, uint32_t& budget, Pl439Wait& out) {
	for (uint32_t i = 0; i < n;) {
		if (budget == 0) return -1;
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t cn = (h >> 16u) & 0x3fffu; len = cn == 0x3fffu ? 1 : cn + 2; }
		else if (type != 2) return 0;
		if (i + len > n) return 0;
		budget = budget > len ? budget - len : 0;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = ib + i;
		if (type == 3 && op == 0x22 && len >= 5) {
			const uint64_t a  = (p[1] & ~3u) | (static_cast<uint64_t>(p[2] & 0xffffu) << 32u);
			const uint64_t ca = a != 0 ? pl439_cpu_of(a, pm) : 0;
			if (ca != 0 && *reinterpret_cast<const volatile uint32_t*>(ca) == 0) len += p[4] & 0x3fffu;
		} else if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) {
			const uint64_t a     = (p[1] & ~3u) | (static_cast<uint64_t>(p[2] & 0xffu) << 32u);
			const uint32_t sz    = p[3] & 0xfffffu;
			const bool     chain = ((p[3] >> 20u) & 1u) != 0;
			const bool     ok    = sz != 0 && pm != nullptr && covered_sorted(*pm, a, static_cast<uint64_t>(sz) * 4u);
			if (chain) {
				if (!ok) return 2;
				ib = reinterpret_cast<const uint32_t*>(a);
				n  = sz;
				i  = 0;
				continue;
			}
			if (depth < 8 && ok) {
				const int r = pl439_walk(reinterpret_cast<const uint32_t*>(a), sz, pm, depth + 1, budget, out);
				if (r == 1 || r == -1) return r;
			}
		} else if (type == 3 && ((op == 0x3c && len >= 6) || (op == 0x93 && len >= 9)) && ((p[1] >> 4u) & 1u) != 0) {
			const bool     is64  = op == 0x93;
			const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
			const uint64_t cpu   = pl439_cpu_of(label, pm);
			if (cpu != 0) {
				const uint64_t cur  = is64 ? *reinterpret_cast<const volatile uint64_t*>(cpu) : *reinterpret_cast<const volatile uint32_t*>(cpu);
				const uint64_t ref  = is64 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
				const uint64_t mask = is64 ? (p[6] | (static_cast<uint64_t>(p[7]) << 32u)) : p[5];
				const uint64_t cv = cur & mask, rv = ref & mask;
				const uint32_t fn = p[1] & 7u;
				bool           met = false;
				switch (fn) {
					case 0: met = true; break;
					case 1: met = cv < rv; break;
					case 2: met = cv <= rv; break;
					case 3: met = cv == rv; break;
					case 4: met = cv != rv; break;
					case 5: met = cv >= rv; break;
					case 6: met = cv > rv; break;
					default: met = true; break;
				}
				const bool above = (fn == 3 || fn == 5 || fn == 6) && !met && static_cast<uint32_t>(cv - rv) < 0x80000000u;
				if (!met && !above) {
					out.cpu = cpu; out.cur = cur; out.ref = ref; out.mask = mask; out.fn = fn; out.is64 = is64;
					return 1;
				}
			}
		}
		i += len;
	}
	return 0;
}
static bool pl439_release(const Pl439Wait& w) {
	if (w.cpu == 0 || !(w.fn == 3 || w.fn == 5 || w.fn == 6)) return false;
	const uint64_t v = (w.cur & ~w.mask) | ((w.fn == 6 ? w.ref + 1 : w.ref) & w.mask);
	if (w.is64) *reinterpret_cast<volatile uint64_t*>(w.cpu) = v;
	else *reinterpret_cast<volatile uint32_t*>(w.cpu) = static_cast<uint32_t>(v);
	return true;
}
static void pl439_drain_jobs(size_t* released, size_t* left) {
	const uint64_t t0 = SoftCp::now_ns();
	while (SoftCp::now_ns() - t0 < 5'000'000'000ull) {
		std::vector<Pl439Job> hd(bc5::direct::kComputeRings + 1);
		size_t                live = 0;
		{
			std::lock_guard lk(g_pl_mu);
			for (const Pl439Job& j: g_pl_jobs) {
				if (j.id == 0 || j.done) continue;
				live++;
				const int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
				if (slot >= 0 && (hd[slot].id == 0 || j.id < hd[slot].id)) hd[slot] = j;
			}
		}
		*left = live;
		if (live == 0) return;
		const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
		for (const Pl439Job& h: hd) {
			if (h.id == 0 || h.ibc.empty()) continue;
			Pl439Wait w;
			uint32_t  budget = 1u << 22;
			if (pl439_walk(h.ibc.data(), static_cast<uint32_t>(h.ibc.size()), pm.get(), 0, budget, w) == 1 && pl439_release(w)) (*released)++;
		}
		std::this_thread::sleep_for(std::chrono::milliseconds(20));
	}
}
#else
static void pl439_drain_rr(size_t* released, size_t* left); // normal: on rr439's job record, defined after xw_release
#endif
static void pl439_exit_drain() {
	static std::atomic<bool> once {false};
	if (once.exchange(true)) return;
	g_pl_exit.store(true);
	const uint64_t t0       = SoftCp::now_ns();
	size_t         released = 0, left = 0;
#ifdef BC5_LEAN
	pl439_drain_jobs(&released, &left);
#else
	pl439_drain_rr(&released, &left);
#endif
	std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): exit drain: %zu waits released, %zu job(s) still in flight, %.3f s\n", released, left, static_cast<double>(SoftCp::now_ns() - t0) / 1e9);
	std::fflush(stderr);
}
'''

# 1. the module, before acb_ring
rep('''#ifndef BC5_LEAN
static int rb439_ring(int queue, int rings); // exp 0439 (tag rb439): defined with the job table; -1 when off
#endif
''', '''#ifndef BC5_LEAN
static int rb439_ring(int queue, int rings); // exp 0439 (tag rb439): defined with the job table; -1 when off
#endif
''' + MOD)
# 2. lean placement in acb_ring
rep('''	else if (const int rb = w428_rings() > 1 ? rb439_ring(t_queue_idx, w428_rings()) : -1; rb >= 0) ring = rb; // exp 0439 (tag rb439)
	else
#endif
''', '''	else if (const int rb = w428_rings() > 1 ? rb439_ring(t_queue_idx, w428_rings()) : -1; rb >= 0) ring = rb; // exp 0439 (tag rb439)
	else
#else
	if (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439)
	else
#endif
''')
# 3. the job's lean record id
rep('''	uint64_t                 rr   = 0;    // exp 0439 (tag rr439): its job-table id (0: not recorded)
#endif
''', '''	uint64_t                 rr   = 0;    // exp 0439 (tag rr439): its job-table id (0: not recorded)
#else
	uint64_t                 pl   = 0;    // exp 0439 (tag pl439): its lean job-record id (0: not recorded)
#endif
''')
# 4. record at submit, done at completion (lean)
m = re.search(r'(\t\tit\.job\.rr   = rr439_submit\(n, kind, ring, t_queue_idx, ib, num_dwords, r\.seq_no\);[^\n]*\n)#endif\n', s)
assert m and s.count(m.group(0)) == 1
s = s.replace(m.group(0), m.group(1) + '#else\n\t\tit.job.pl = pl439_submit(ring, t_queue_idx, ib, num_dwords, r.seq_no); // exp 0439 (tag pl439)\n#endif\n')
rep('''			rr439_done(j.rr);                                // exp 0439 (tag rr439)
#endif
''', '''			rr439_done(j.rr);                                // exp 0439 (tag rr439)
#else
			pl439_done(j.pl); // exp 0439 (tag pl439)
#endif
''')
# 5. the F4 gate in lean
rep('''static inline bool xw_f4_writer_waits_gpu(int, uint64_t) { return false; }''',
    '''static inline bool xw_f4_writer_waits_gpu(int ring, uint64_t seq) { return pl439_f4_writer_waits_gpu(ring, seq); } // exp 0439 (tag pl439)''')
# 6. the gate (and the arming) at every submit, both builds
rep('''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
	if (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) {
		return;
	}
''', '''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
	if (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) {
		return;
	}
	pl439_gate(); // exp 0439 (tag pl439): the exit drain's block, and its arming at the first pinned submit
''')
# 7. normal: the drain on rr439's record, after xw_release
rep('''	if (w.is64) *reinterpret_cast<volatile uint64_t*>(w.cpu) = v;
	else *reinterpret_cast<volatile uint32_t*>(w.cpu) = static_cast<uint32_t>(v);
	return true;
}
// the record's backtrace''', '''	if (w.is64) *reinterpret_cast<volatile uint64_t*>(w.cpu) = v;
	else *reinterpret_cast<volatile uint32_t*>(w.cpu) = static_cast<uint32_t>(v);
	return true;
}
static void pl439_drain_rr(size_t* released, size_t* left) { // exp 0439 (tag pl439): the exit drain, normal build
	const uint64_t t0 = SoftCp::now_ns();
	while (SoftCp::now_ns() - t0 < 5'000'000'000ull) {
		std::vector<Rr439Job> hd(bc5::direct::kComputeRings + 1);
		size_t                live = 0;
		{
			std::lock_guard lk(g_rr_mu);
			for (const Rr439Job& j: g_rr_jobs) {
				if (j.id == 0 || j.done) continue;
				live++;
				const int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
				if (slot >= 0 && (hd[slot].id == 0 || j.id < hd[slot].id)) hd[slot] = j;
			}
		}
		*left = live;
		if (live == 0) return;
		const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
		for (const Rr439Job& h: hd) {
			if (h.id == 0) continue;
			XwWait w;
			if (xw_head_wait(h, pm.get(), w) && xw_release(w)) (*released)++;
		}
		std::this_thread::sleep_for(std::chrono::milliseconds(20));
	}
}
// the record's backtrace''')
if '#include <sys/eventfd.h>' not in s:
    s = '#include <sys/eventfd.h> // exp 0439 (tag pl439)\n' + s
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpl439: patched', U)
