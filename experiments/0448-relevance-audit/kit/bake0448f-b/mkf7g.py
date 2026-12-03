#!/usr/bin/env python3
# bake 0448f (d): the second title's hangs on the pinned layout, three host-made cycles (runs of 12-02 evening).
# (1) tag pl448f: pl448 held an acb that no ring could take inside pl439_ring_for, polling on bc5-ring, the thread that
#     submits every guest compute queue: the job that would have freed the ring (another queue's write a GPU-waiting job
#     stands on) was never submitted (zs-SW1-201639: bc5-ring asleep in the poll from the hang on; the 2-s placement of
#     BC5_0448_PL_NOSHARE=0 ran clean, zs-SW1-202121). Now the hold is the queue's own: bc5-ring asks first whether the
#     queue's next acb can be placed (pl448_ready, the same decision without a reservation); if not, the acb stays in its
#     queue (read pointer kept) and the other queues are served; it is asked again on the next pass. With the placement
#     on, bc5-ring takes one acb per queue per pass, so each acb's placement is decided with the state its own submit sees.
#     A held queue never takes the old 10-s "proceeding" path. pl439_ring_for keeps its poll as the fallback for a
#     placement asked elsewhere (BC5_0448_PL_NOSHARE=0 still gives the 2-s placement there). An acb the compute ring
#     refuses (it goes to the GFX ring) is no longer placed first, so it leaves no reservation that counts against others.
# (2) tag cq448d: the split completion queues (part 6) are off by default: with them the early hang (zs-SW1-201250, 8 s)
#     came back; one queue (with its flip-label bound) ran past it. BC5_0448_CQ_ONE=0 gives the split queues (A/B); the
#     faithful fix (a post never behind an unrelated waiting job's fence, no unbounded flip-label wait) is not written.
# (3) tag va448d: the pinned layout's default BC5_0439_VA_DEFER is 4 (every UNMAP/CLEAR a REPLACE with PRT pages, no
#     page-table clear behind a GPU-waiting job; zs-NW1-195011's hang). The backend clears those ranges at a submit with
#     nothing of the VM in flight (mkva448.py, tag va448s). BC5_0439_VA_DEFER=3 gives mode 3 back.
#   mkf7g.py <unit after mkf7f.py (bfbcd976)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'bfbcd976', 'not the unit after mkf7f.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# (3)
rep('{"BC5_DIRECT_FLIP_DEFER", "1"}, {"BC5_0439_VA_DEFER", "3"}};',
    '{"BC5_DIRECT_FLIP_DEFER", "1"}, {"BC5_0439_VA_DEFER", "4"}}; // tag va448d: mode 4')
# (2)
rep('''// BC5_0448_CQ_ONE=1, the stand-in one queue (off unless "1")''',
    '''// exp 0448 (tag cq448d): off by default, one queue; BC5_0448_CQ_ONE=0 gives the split queues (A/B)''')
rep('''		const char* e = std::getenv("BC5_0448_CQ_ONE");
		return !(e != nullptr && e[0] == '1' && e[1] == 0) && p443_pinned() && xq_acb_on();''',
    '''		const char* e = std::getenv("BC5_0448_CQ_ONE");
		return e != nullptr && e[0] == '0' && e[1] == 0 && p443_pinned() && xq_acb_on(); // tag cq448d''')
# (1) declarations, beside acb_ready's
rep('static bool acb_ready(const uint32_t* ib, uint32_t num_dwords);\n',
    'static bool acb_ready(const uint32_t* ib, uint32_t num_dwords);\n'
    'static bool pl448_one_ib();                                          // exp 0448 (tag pl448f): bc5-ring decides each acb\'s placement\n'
    'static bool pl448_ready(int queue, const uint32_t* ib, uint32_t n); // exp 0448 (tag pl448f): the queue\'s next acb can be placed now\n')
# (1) the decision, shared by the ring thread's question and pl439_ring_for
rep('''// XQ_RING's placement (xq_ring_for), lean: -1 when off
static int pl439_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {
#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean
	const Gw448 gw448("the compute-ring placement of guest queue", queue); // exp 0448 (tag gw448)
#endif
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
		for (const Pl439Job& j: g_pl_jobs) {''', '''// exp 0448 (tag pl448f): one placement decision, under g_pl_mu: true = held; *pick_out = the ring (own, best, or the
// least-loaded one when held with no own ring)
static bool pl439_pick_locked(int queue, int rings, bool w, int* pick_out) {
		int own = -1;
		int other_jobs[bc5::direct::kComputeRings] = {}, other_wait[bc5::direct::kComputeRings] = {}, load[bc5::direct::kComputeRings] = {};
		for (const Pl439Job& j: g_pl_jobs) {''')
rep('''		int  pick = -1;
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
		if (hold && (g_pl_exit.load() || (!pl448_noshare() && SoftCp::now_ns() - th >= 2'000'000'000ull))) { // exp 0448 (tag pl448)
			if (pick < 0)
				for (int r = 0; r < rings; r++)
					if (pick < 0 || load[r] < load[pick]) pick = r;
#ifndef BC5_LEAN''', '''		int  pick = -1;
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
			if (pick < 0)
				for (int r = 0; r < rings; r++)
					if (pick < 0 || load[r] < load[pick]) pick = r;
		}
		*pick_out = pick;
		return hold;
}
// exp 0448 (tag pl448f): the carries test of the acb bc5-ring just asked about, used once by its placement
static thread_local const uint32_t* t_pl448_ib = nullptr;
static thread_local uint32_t        t_pl448_n  = 0;
static thread_local bool            t_pl448_w  = false;
// XQ_RING's placement (xq_ring_for), lean: -1 when off
static int pl439_ring_for(int queue, int rings, const uint32_t* ib, uint32_t n) {
#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean
	const Gw448 gw448("the compute-ring placement of guest queue", queue); // exp 0448 (tag gw448)
#endif
	if (!pl439_on()) return -1;
	if (rings > bc5::direct::kComputeRings) rings = bc5::direct::kComputeRings;
	const bool w = t_pl448_ib == ib && t_pl448_n == n && ib != nullptr ? t_pl448_w : pl439_carries(ib, n); // tag pl448f
	t_pl448_ib   = nullptr;
	t_pl_w       = w;
	const uint64_t th = SoftCp::now_ns();
	for (;;) {
		{
		std::lock_guard lk(g_pl_mu);
		int        pick = -1;
		bool       hold = pl439_pick_locked(queue, rings, w, &pick);
		if (hold && (g_pl_exit.load() || (!pl448_noshare() && SoftCp::now_ns() - th >= 2'000'000'000ull))) { // exp 0448 (tag pl448)
#ifndef BC5_LEAN''')
rep('''		std::this_thread::sleep_for(std::chrono::microseconds(20));
	}
}
// xw439's F4 gate, lean: the writer job (ring, kernel seq) waits on the GPU in its root or pieces''', '''		std::this_thread::sleep_for(std::chrono::microseconds(20));
	}
}
// exp 0448 (tag pl448f): bc5-ring's question before it takes a queue's next acb
static bool pl448_one_ib() { return pl439_on() && w428_rings() > 1 && compute_ring_env() >= 0; }
static bool pl448_ready(int queue, const uint32_t* ib, uint32_t n) {
	if (!pl448_one_ib() || g_pl_exit.load()) return true;
	const char* why = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, n));
	if (w428_mec_refusal(ib, n, why) != nullptr) return true; // it goes to the GFX ring: no placement
	const bool w = pl439_carries(ib, n);
	t_pl448_ib = ib, t_pl448_n = n, t_pl448_w = w;
	int rings = w428_rings();
	if (rings > bc5::direct::kComputeRings) rings = bc5::direct::kComputeRings;
	std::lock_guard lk(g_pl_mu);
	int pick = -1;
	return !pl439_pick_locked(queue, rings, w, &pick);
}
// xw439's F4 gate, lean: the writer job (ring, kernel seq) waits on the GPU in its root or pieces''')
# (1) a reservation for an acb the compute ring refused
rep('''	if (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
	else
	if (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue's ring index
	const char* why = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
	why             = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
	if (why == nullptr) return ring;
''', '''	const char* why = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
	why             = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
	if (why == nullptr) { // exp 0448 (tag pl448f): placed only when the compute ring takes it (no reservation for a refused acb)
		if (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
		else
		if (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue's ring index
		return ring;
	}
''')
# (1) bc5-ring: one acb per queue per pass, held in its queue while it cannot be placed
rep('''			uint32_t take = pending;
			if (g_direct_rings) {
				bool     ready     = true;
				uint32_t ready_len = 0;
				for (uint32_t k = 0; k < pending && ready;) {
					const uint32_t off = (r + k) % n;
					const uint32_t hh  = ring[off];
					const uint32_t ll  = packet_len(off);
					if ((hh >> 30u) == 3 && (((hh >> 8u) & 0xffu) == IT_INDIRECT_BUFFER || ((hh >> 8u) & 0xffu) == IT_INDIRECT_BUFFER_CNST) && ll >= 4 && off + ll <= n) {
						const uint64_t ta = (ring[off + 1] & ~3u) | (static_cast<uint64_t>(ring[off + 2] & 0xffu) << 32u);
						const uint32_t tn = ring[off + 3] & 0xfffffu;
						if (ta != 0 && tn != 0 && !Direct::acb_ready(reinterpret_cast<const uint32_t*>(ta), tn)) ready = false;
					}
					k += ll;
					if (ready) ready_len = k < pending ? k : pending;
				}
				const uint64_t now = now_ns();
				if (!ready && ready_len != 0) {
					take             = ready_len;
					s.deferred_since = 0;
				} else if (!ready) {
''', '''			uint32_t take = pending;
			if (g_direct_rings) {
				bool       ready     = true;
				uint32_t   ready_len = 0;
				const bool pl1       = Direct::pl448_one_ib(); // exp 0448 (tag pl448f): one acb per queue per pass
				bool       pl_held = false, pl_seen = false;
				for (uint32_t k = 0; k < pending && ready;) {
					const uint32_t off = (r + k) % n;
					const uint32_t hh  = ring[off];
					const uint32_t ll  = packet_len(off);
					if ((hh >> 30u) == 3 && (((hh >> 8u) & 0xffu) == IT_INDIRECT_BUFFER || ((hh >> 8u) & 0xffu) == IT_INDIRECT_BUFFER_CNST) && ll >= 4 && off + ll <= n) {
						const uint64_t ta = (ring[off + 1] & ~3u) | (static_cast<uint64_t>(ring[off + 2] & 0xffu) << 32u);
						const uint32_t tn = ring[off + 3] & 0xfffffu;
						if (pl1 && pl_seen) { ready = false; break; } // the next acb waits for the next pass
						if (ta != 0 && tn != 0 && !Direct::acb_ready(reinterpret_cast<const uint32_t*>(ta), tn)) ready = false;
						else if (pl1 && ta != 0 && tn != 0 && !Direct::pl448_ready(t_queue_idx, reinterpret_cast<const uint32_t*>(ta), tn)) ready = false, pl_held = true;
						pl_seen = true;
					}
					k += ll;
					if (ready) ready_len = k < pending ? k : pending;
				}
				const uint64_t now = now_ns();
				if (!ready && ready_len != 0) {
					take             = ready_len;
					s.deferred_since = 0;
				} else if (pl_held) { // tag pl448f: held in its queue until a ring qualifies; the others are served
					s.deferred_since = 0;
					continue;
				} else if (!ready) {
''')
# pl439_pick_locked's body came from inside the old loop: one tab out
_a = s.index('static bool pl439_pick_locked(')
_b = s.index('// exp 0448 (tag pl448f): the carries test', _a)
s = s[:_a] + '\n'.join(l[1:] if l.startswith('\t\t') else l for l in s[_a:_b].split('\n')) + s[_b:]
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7g: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
