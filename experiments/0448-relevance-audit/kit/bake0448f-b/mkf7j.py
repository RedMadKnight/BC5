#!/usr/bin/env python3
# bake 0448f (g): the known-good placement as the default (tag pl448g). Bake (f) hung on the third title (za-SW1-210807:
# two compute rings and the GFX ring stuck together at 63.5 s), after (d) hung on the second; the placement known to run
# both titles clean is (c)'s pl439 with the 2-s placement (lean 460fdee2 with BC5_0448_PL_NOSHARE=0). So the queue hold
# and everything that came with it is off unless BC5_0448_PL_QUEUE=1: bc5-ring takes whole slices, acb_ring places
# before its refusal test as in (c), and the placement does not read finished jobs from the kernel (pl448r). The 2-s
# placement stays the default (pl448e). VA_DEFER=4, the PRT sweep, one completion queue and rd448 are unchanged.
# The faithful queue hold continues as its own experiment behind BC5_0448_PL_QUEUE=1.
#   mkf7j.py <unit after mkf7i.py (b4f00762)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'b4f00762', 'not the unit after mkf7i.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''// exp 0448 (tag pl448f2): bc5-ring's questions before it takes a queue's run; BC5_0448_PL_QUEUE (std::getenv: lean too; on
// unless "0")
static bool pl448_queue_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PL_QUEUE");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();''', '''// exp 0448 (tag pl448f2): bc5-ring's questions before it takes a queue's run; BC5_0448_PL_QUEUE (std::getenv: lean too; off
// unless "1", tag pl448g: the experiment, not the default)
static bool pl448_queue_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PL_QUEUE");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();''')
rep('''static bool pl439_pick_locked(int queue, int rings, bool w, int* pick_out) {
	const bool hold = pl439_pick_calc_locked(queue, rings, w, pick_out);''', '''static bool pl448_queue_on(); // tag pl448g
static bool pl439_pick_locked(int queue, int rings, bool w, int* pick_out) {
	const bool hold = pl439_pick_calc_locked(queue, rings, w, pick_out);
	if (!pl448_queue_on()) return hold; // tag pl448g: the kernel's view only with the queue hold''')
rep('''	const Pl448Acb* ra  = pl448_run_find(ib, num_dwords); // exp 0448 (tag pl448f2): decided when bc5-ring took the run
	const char*     why = ra != nullptr ? ra->why : bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
	if (ra == nullptr) why = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
	if (why == nullptr) { // exp 0448 (tag pl448f): placed only when the compute ring takes it (no reservation for a refused acb)
		if (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
		else
		if (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue's ring index
		return ring;
	}''', '''	const bool pq = pl448_queue_on(); // exp 0448 (tag pl448g): without the queue hold, the placement comes first, as in (c)
	auto       place = [&] {
		if (const int pr = w428_rings() > 1 ? pl439_ring_for(t_queue_idx, w428_rings(), ib, num_dwords) : -1; pr >= 0) ring = pr; // exp 0439 (tag pl439); exp 0448 (tag uf448): both builds
		else
		if (w428_rings() > 1) ring = w428_queue_ring(); // exp 0428 (tag w428): this guest queue's ring index
	};
	if (!pq) place();
	const Pl448Acb* ra  = pl448_run_find(ib, num_dwords); // exp 0448 (tag pl448f2): decided when bc5-ring took the run
	const char*     why = ra != nullptr ? ra->why : bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
	if (ra == nullptr) why = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
	if (why == nullptr) { // exp 0448 (tag pl448f): with the queue hold, placed only when the compute ring takes it
		if (pq) place();
		return ring;
	}''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7j: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
