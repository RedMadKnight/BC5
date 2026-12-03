#!/usr/bin/env python3
# bake 0448f (r), on the kitRi unit 8a7e394e (tag lw448b): a count of what lw448 (b) does, normal only. lw448 (b) makes a
# no-marks dcb replay (ro112) write on the CPU a guest write whose address the GPU has not mapped; kitRi gave it no line,
# so its clean first-title runs cannot say whether it acted. Now: one line for each of the first 16 such writes (the
# address), then at powers of two, with the number of distinct 4-KiB pages seen so far (up to 64 kept). No behaviour
# change; lean is kitRi's.
#   mkr448j.py <bc5LleAgc.cpp 8a7e394e> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '8a7e394e', 'not the kitRi unit 8a7e394e'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static bool ro112_skip(uint64_t a) { // true: a guest write of an ro112 replay, not done
''', r'''#ifndef BC5_LEAN // exp 0448 (tag lw448b): see mkr448j.py
static void lw448b_note(uint64_t a) {
	static std::atomic<uint64_t> n {0};
	static std::mutex            mu;
	static uint64_t              pages[64];
	static uint32_t              n_pages = 0;
	uint32_t                     np      = 0;
	{
		std::lock_guard lk(mu);
		const uint64_t  pg    = a & ~0xfffull;
		bool            known = false;
		for (uint32_t k = 0; k < n_pages; k++)
			if (pages[k] == pg) { known = true; break; }
		if (!known && n_pages < 64) pages[n_pages++] = pg;
		np = n_pages;
	}
	const uint64_t k = ++n;
	if (k <= 16 || (k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0448 (tag lw448b): %" PRIu64 " guest writes of no-marks dcb replays done on the CPU, the address not GPU-mapped (this one 0x%" PRIx64 "; %u pages so far)\n", k, a, np);
}
#endif
static bool ro112_skip(uint64_t a) { // true: a guest write of an ro112 replay, not done
''')
rep('''	if (a < kRo112GuestTop && lw448_on() && !Direct::lw448_gpu_mapped(a, 4)) return false; // exp 0448 (tag lw448): the GPU never got this write
''', '''	if (a < kRo112GuestTop && lw448_on() && !Direct::lw448_gpu_mapped(a, 4)) { // exp 0448 (tag lw448): the GPU never got this write
#ifndef BC5_LEAN
		lw448b_note(a); // exp 0448 (tag lw448b)
#endif
		return false;
	}
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
