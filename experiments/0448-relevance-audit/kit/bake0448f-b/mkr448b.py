#!/usr/bin/env python3
# bake 0448f (r), the swap form of ic448 (on the acceptance unit 3b22e643): no host cap of jobs in flight, as on the PS5.
# The global cap (was exp 0045's 24, 256 with a 50-ms bound in 3b22e643) goes; what stays is the backend's real limit,
# each ring's slot pool (32 GFX, 24 per compute ring; a full pool gives -EBUSY), held per ring with no bound and no
# escape. BC5_0448_INFLIGHT_CAP=<n> (1-4096; std::getenv, lean too) brings a global cap back, unbounded as the old one:
# CAP=24 is the old behaviour (the A/B). BC5_0448_INFLIGHT_BOUND is gone. The normal-only line now counts submits that
# found their ring's pool full (a real limit reached), at powers of two.
#   mkr448b.py <bc5LleAgc.cpp 3b22e643> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '3b22e643', 'not the (r) acceptance unit 3b22e643'
s = raw.decode('utf-8', 'surrogateescape')


def cut(a, b):
    global s
    i = s.index(a)
    j = s.index(b, i) + len(b)
    assert s.count(a) == 1
    return i, j


i, j = cut('		static const uint32_t max_in_flight = [] { // exp 0448 (tag ic448): was a constant 24', '		xw_mark(nullptr);\n')
s = s[:i] + '''		// exp 0448 (tag ic448, the swap form): no host cap of jobs in flight, as on the PS5; BC5_0448_INFLIGHT_CAP=<n> brings a
		// global cap back for the A/B (24: exp 0045's, unbounded as it was)
		static const uint32_t max_in_flight = [] {
			const char* e = std::getenv("BC5_0448_INFLIGHT_CAP");
			const long  v = e != nullptr ? std::strtol(e, nullptr, 10) : 0;
			return static_cast<uint32_t>(v >= 1 && v <= 4096 ? v : 0);
		}();
		const uint64_t t_cap = SoftCp::now_ns();
		if (max_in_flight != 0) {
			if (g_cq_fences.load() >= max_in_flight) xw_mark("the in-flight cap"); // exp 0439 (tag xw439)
			while (g_cq_fences.load() >= max_in_flight) std::this_thread::sleep_for(std::chrono::microseconds(50));
		}
		// the backend's own limit, per ring: a ring's next slot must be free (else the submit gets -EBUSY)
		if (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) {
			xw_mark("a ring's slots");
#ifndef BC5_LEAN // exp 0448 (tag ic448): a diagnostic line: a real limit reached
			static std::atomic<uint64_t> n_ic {0};
			const uint64_t               k = ++n_ic;
			if ((k & (k - 1)) == 0) std::fprintf(stderr, "[bc5] exp 0448 (tag ic448): %" PRIu64 " submits found ring %d's %u slots in use\\n", k, ring, ic448_pool(ring));
#endif
			while (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) std::this_thread::sleep_for(std::chrono::microseconds(50));
		}
		xw_mark(nullptr);
''' + s[j:]
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
