#!/usr/bin/env python3
# bake 0448f (f): the placement's view of the rings from the kernel, and the 2-s placement back as the default.
# (1) tag pl448r: a placement job left g_pl_jobs only when its completion queue reached its fence (pl439_done). With one
#     completion queue (cq448d) that is in submission order, so a compute job the GPU had finished still counted as in
#     flight while an earlier GFX job stood at a GPU wait; when that wait's writer was the held acb, the hold never ended
#     (bake (d), zs-SW1-204951: hang at 5.7 s, bc5-ring idle-polling a held queue). Now, when a decision would hold, the
#     oldest unfinished job of each compute ring is checked against its kernel fence (Device::fence_signaled, in ring
#     order, so one query per ring plus one per finished job) and marked done, and the decision is made again. A
#     decision that places costs nothing extra.
# (2) tag pl448e: BC5_0448_PL_NOSHARE is off by default again: a placement held for 2 s is made anyway on the
#     least-loaded ring, in pl439_ring_for and, now, in bc5-ring's queue hold (the held queue's slice is taken and its
#     acbs placed without the hold). BC5_0448_PL_NOSHARE=1 gives the hold without that bound (A/B for (1)).
#   mkf7i.py <unit after mkf7h.py (2fb572e7)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '2fb572e7', 'not the unit after mkf7h.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('static bool pl448_run_add(int queue, const uint32_t* ib, uint32_t n); // exp 0448 (tag pl448f2): the run with this acb can be placed\n',
    'static bool pl448_run_add(int queue, const uint32_t* ib, uint32_t n); // exp 0448 (tag pl448f2): the run with this acb can be placed\n'
    'static bool pl448_escape(uint64_t held_ns);                             // exp 0448 (tag pl448e): a queue held 2 s is placed anyway\n')
rep('''		uint64_t deferred_report = 0; // when the deferral was last journaled (run 118)
''', '''		uint64_t deferred_report = 0; // when the deferral was last journaled (run 118)
		uint64_t pl_since        = 0; // exp 0448 (tag pl448e): since when this queue's next acb is held by its placement
''')
rep('''				} else if (pl_held) { // tag pl448f: held in its queue until a ring qualifies; the others are served
					s.deferred_since = 0;
					continue;
				} else if (!ready) {''', '''				} else if (pl_held) { // tag pl448f: held in its queue until a ring qualifies; the others are served
					if (s.pl_since == 0) s.pl_since = now;
					s.deferred_since = 0;
					if (!Direct::pl448_escape(now - s.pl_since)) continue;
					s.pl_since = 0; // tag pl448e: the slice is taken; its acbs are placed without the hold
				} else if (!ready) {''')
rep('''				const uint64_t now = now_ns();
				if (!ready && ready_len != 0) {
					take             = ready_len;''', '''				const uint64_t now = now_ns();
				if (!pl_held) s.pl_since = 0; // tag pl448e
				if (!ready && ready_len != 0) {
					take             = ready_len;''')
# (2) the default
rep('''// exp 0448 (tag pl448): BC5_0448_PL_NOSHARE (std::getenv: lean too; on unless "0"): a held placement waits until a ring
// qualifies, never the 2-s placement behind another queue's waiting job
static bool pl448_noshare() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PL_NOSHARE");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();''', '''// exp 0448 (tag pl448): BC5_0448_PL_NOSHARE (std::getenv: lean too; off unless "1", tag pl448e): with "1" a held placement
// waits until a ring qualifies; by default it is made on the least-loaded ring after 2 s
static bool pl448_noshare() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PL_NOSHARE");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();''')
# (1) the kernel's view when a decision would hold
rep('''static bool pl439_pick_locked(int queue, int rings, bool w, int* pick_out) {
''', '''static bool pl439_pick_calc_locked(int queue, int rings, bool w, int* pick_out) {
''')
rep('''// exp 0448 (tag pl448f2): the run bc5-ring takes from one queue in this pass''', '''// exp 0448 (tag pl448r): the compute jobs the kernel has finished, marked done before their completion queue reaches them
// (in ring order: the oldest unfinished job of a ring first); true when one was
static bool pl448_reap_locked() {
	if (!g_dev) return false;
	bool any = false;
	for (int r = 0; r < bc5::direct::kComputeRings; r++)
		for (;;) {
			Pl439Job* o = nullptr;
			for (Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done && j.ring == r && j.kseq != 0 && (o == nullptr || j.kseq < o->kseq)) o = &j;
			if (o == nullptr || !g_dev->fence_signaled(r, o->kseq)) break;
			o->done = true;
			any     = true;
		}
	return any;
}
static bool pl439_pick_locked(int queue, int rings, bool w, int* pick_out) {
	const bool hold = pl439_pick_calc_locked(queue, rings, w, pick_out);
	return hold && pl448_reap_locked() ? pl439_pick_calc_locked(queue, rings, w, pick_out) : hold; // tag pl448r
}
static thread_local bool t_pl448_force = false; // exp 0448 (tag pl448e): this pass's slice is placed without the hold
// exp 0448 (tag pl448f2): the run bc5-ring takes from one queue in this pass''')
rep('''		if (hold && (g_pl_exit.load() || (!pl448_noshare() && SoftCp::now_ns() - th >= 2'000'000'000ull))) { // exp 0448 (tag pl448)''',
    '''		if (hold && (t_pl448_force || g_pl_exit.load() || (!pl448_noshare() && SoftCp::now_ns() - th >= 2'000'000'000ull))) { // exp 0448 (tag pl448; pl448e)''')
rep('''static void pl448_run_begin() {
	t_pl448_run.clear();
	t_pl448_run_w = false;
}''', '''static void pl448_run_begin() {
	t_pl448_run.clear();
	t_pl448_run_w = false;
	t_pl448_force = false; // tag pl448e
}
static bool pl448_escape(uint64_t held_ns) { // tag pl448e
	t_pl448_force = !pl448_noshare() && held_ns >= 2'000'000'000ull;
	return t_pl448_force;
}''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7i: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
