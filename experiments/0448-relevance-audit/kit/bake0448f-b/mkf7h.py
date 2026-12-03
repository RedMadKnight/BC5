#!/usr/bin/env python3
# bake 0448f (e): pl448f's cost (tag pl448f2). Bake (d) had bc5-ring take one acb per queue per pass, so a queue's run of
# acbs, one chained submission before (ADR 0010), became one kernel submission each, and every acb's carries and refusal
# scans ran twice; the third title's lean fell from 29.56 to 20.87 flips/s (za-SW1-204605). Now bc5-ring decides a
# queue's run once: it adds the run's acbs in order (pl448_run_add) while the run as a whole can still be placed (one
# ring, holding a wait when any acb of the run carries one: the same pl439_pick_locked decision), and cuts the run before
# the first acb that would make it unplaceable; that acb stays in its queue for the next pass, the other queues are
# served. The run's acbs are then placed as the run was decided (pl439_ring_for uses the run's wait flag), and each acb's
# carries and refusal results are kept for its placement, so every scan runs once. BC5_0448_PL_QUEUE=0 (std::getenv:
# lean too; on unless "0") turns the queue hold off: bc5-ring takes the whole slice and pl439_ring_for holds as before
# (A/B).
#   mkf7h.py <unit after mkf7g.py (a1c08daa)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'a1c08daa', 'not the unit after mkf7g.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static bool pl448_one_ib();                                          // exp 0448 (tag pl448f): bc5-ring decides each acb's placement
static bool pl448_ready(int queue, const uint32_t* ib, uint32_t n); // exp 0448 (tag pl448f): the queue's next acb can be placed now
''', '''static bool pl448_one_ib();                                             // exp 0448 (tag pl448f): bc5-ring decides the placement
static void pl448_run_begin();                                          // exp 0448 (tag pl448f2): a queue's run, decided once
static bool pl448_run_add(int queue, const uint32_t* ib, uint32_t n); // exp 0448 (tag pl448f2): the run with this acb can be placed
''')
rep('''				const bool pl1       = Direct::pl448_one_ib(); // exp 0448 (tag pl448f): one acb per queue per pass
				bool       pl_held = false, pl_seen = false;
''', '''				const bool pl1       = Direct::pl448_one_ib(); // exp 0448 (tag pl448f2): the queue's run, cut before an unplaceable acb
				bool       pl_held   = false;
				if (pl1) Direct::pl448_run_begin();
''')
rep('''						if (pl1 && pl_seen) { ready = false; break; } // the next acb waits for the next pass
						if (ta != 0 && tn != 0 && !Direct::acb_ready(reinterpret_cast<const uint32_t*>(ta), tn)) ready = false;
						else if (pl1 && ta != 0 && tn != 0 && !Direct::pl448_ready(t_queue_idx, reinterpret_cast<const uint32_t*>(ta), tn)) ready = false, pl_held = true;
						pl_seen = true;
''', '''						if (ta != 0 && tn != 0 && !Direct::acb_ready(reinterpret_cast<const uint32_t*>(ta), tn)) ready = false;
						else if (pl1 && ta != 0 && tn != 0 && !Direct::pl448_run_add(t_queue_idx, reinterpret_cast<const uint32_t*>(ta), tn)) ready = false, pl_held = ready_len == 0;
''')
rep('''// exp 0448 (tag pl448f): the carries test of the acb bc5-ring just asked about, used once by its placement
static thread_local const uint32_t* t_pl448_ib = nullptr;
static thread_local uint32_t        t_pl448_n  = 0;
static thread_local bool            t_pl448_w  = false;
''', '''// exp 0448 (tag pl448f2): the run bc5-ring takes from one queue in this pass: each acb with its carries and refusal
// results (computed once), and whether the run as a whole holds a wait
struct Pl448Acb {
	const uint32_t* ib  = nullptr;
	uint32_t        n   = 0;
	bool            w   = false;
	const char*     why = nullptr; // the compute ring's refusal (it goes to the GFX ring), nullptr when taken
};
static thread_local std::vector<Pl448Acb> t_pl448_run;
static thread_local bool                  t_pl448_run_w = false;
static const Pl448Acb* pl448_run_find(const uint32_t* ib, uint32_t n) {
	for (const Pl448Acb& a: t_pl448_run)
		if (a.ib == ib && a.n == n) return &a;
	return nullptr;
}
''')
rep('''	const bool w = t_pl448_ib == ib && t_pl448_n == n && ib != nullptr ? t_pl448_w : pl439_carries(ib, n); // tag pl448f
	t_pl448_ib   = nullptr;
	t_pl_w       = w;
''', '''	const Pl448Acb* ra = pl448_run_find(ib, n); // tag pl448f2
	const bool      w  = ra != nullptr ? ra->w : pl439_carries(ib, n);
	const bool      wp = w || (ra != nullptr && t_pl448_run_w); // placed as its run was decided
	t_pl_w             = w;
''')
rep('''		bool       hold = pl439_pick_locked(queue, rings, w, &pick);''', '''		bool       hold = pl439_pick_locked(queue, rings, wp, &pick);''')
rep('''			if (!g_pl_exit.load()) g_pl_reserved[queue] = {pick, w}; // tag pl439e: none after the exit flag''',
    '''			if (!g_pl_exit.load()) g_pl_reserved[queue] = {pick, wp}; // tag pl439e: none after the exit flag''')
rep('''// exp 0448 (tag pl448f): bc5-ring's question before it takes a queue's next acb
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
''', '''// exp 0448 (tag pl448f2): bc5-ring's questions before it takes a queue's run; BC5_0448_PL_QUEUE (std::getenv: lean too; on
// unless "0")
static bool pl448_queue_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PL_QUEUE");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool pl448_one_ib() { return pl448_queue_on() && pl439_on() && w428_rings() > 1 && compute_ring_env() >= 0; }
static void pl448_run_begin() {
	t_pl448_run.clear();
	t_pl448_run_w = false;
}
static bool pl448_run_add(int queue, const uint32_t* ib, uint32_t n) {
	Pl448Acb a;
	a.ib = ib, a.n = n;
	a.why = w428_mec_refusal(ib, n, bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, n)));
	if (a.why == nullptr) a.w = pl439_carries(ib, n);
	const bool wr = t_pl448_run_w || a.w;
	if (a.why == nullptr && !g_pl_exit.load()) {
		int rings = w428_rings();
		if (rings > bc5::direct::kComputeRings) rings = bc5::direct::kComputeRings;
		std::lock_guard lk(g_pl_mu);
		int pick = -1;
		if (pl439_pick_locked(queue, rings, wr, &pick)) return false; // the run stops before this acb
	}
	t_pl448_run.push_back(a);
	t_pl448_run_w = wr;
	return true;
}
''')
rep('''	const char* why = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
	why             = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
	if (why == nullptr) { // exp 0448 (tag pl448f)''', '''	const Pl448Acb* ra  = pl448_run_find(ib, num_dwords); // exp 0448 (tag pl448f2): decided when bc5-ring took the run
	const char*     why = ra != nullptr ? ra->why : bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
	if (ra == nullptr) why = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
	if (why == nullptr) { // exp 0448 (tag pl448f)''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7h: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
