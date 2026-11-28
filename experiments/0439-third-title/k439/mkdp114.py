#!/usr/bin/env python3
# BC5 exp 0439 (tag dp114, 11-27): how long dp113's present waits for a flip's decompress (both builds; after mkdp113.py).
# The top session's tenth pinned boot (priv113 lean, Performance): two single long frames, 649.9 ms and 1266.8 ms, both
# about 85 s after the start; the other runs' longest 67-133 ms. dp113 printed nothing (it prints only at its 2-s bound).
# Here every wait is timed: over 20 ms counted, over 100 ms one stderr line each (the first 32: lean writes stderr to its
# log), and every 64th wait a summary line (count, over 20 ms, over 100 ms, the longest). So a long frame is either dp113's
# wait (a line at that moment) or not (none).
# Usage: python3 mkdp114.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag dp114)' not in s and '(tag dp113)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''			static std::atomic<uint64_t> n_wait {0}, n_bound {0};
			n_wait++;
			if (!dc::g_cv.wait_for(lk, std::chrono::seconds(2), [&] { const dc::Surface* m = newest(); return m == nullptr || !m->pending; })) {
				if (n_bound++ == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag dp113): FINDING: a flip's decompress not done 2 s after its present asked (%" PRIu64 " waits so far): read as compressed\\n", n_wait.load());
			}''', '''			static std::atomic<uint64_t> n_wait {0}, n_bound {0};
			static std::atomic<uint64_t> n_20 {0}, n_100 {0}, max_ns {0}; // exp 0439 (tag dp114)
			n_wait++;
			const auto t0 = std::chrono::steady_clock::now(); // tag dp114
			if (!dc::g_cv.wait_for(lk, std::chrono::seconds(2), [&] { const dc::Surface* m = newest(); return m == nullptr || !m->pending; })) {
				if (n_bound++ == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag dp113): FINDING: a flip's decompress not done 2 s after its present asked (%" PRIu64 " waits so far): read as compressed\\n", n_wait.load());
			}
			{ // tag dp114
				const uint64_t ns = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count());
				uint64_t       m  = max_ns.load();
				while (ns > m && !max_ns.compare_exchange_weak(m, ns)) {}
				if (ns > 20'000'000ull) n_20++;
				if (ns > 100'000'000ull && n_100++ < 32) std::fprintf(stderr, "[bc5] exp 0439 (tag dp114): the present waited %.1f ms for a flip's decompress (wait %" PRIu64 ")\\n", static_cast<double>(ns) / 1e6, n_wait.load());
				if ((n_wait.load() & 63u) == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag dp114): %" PRIu64 " waits for a flip's decompress, %" PRIu64 " over 20 ms, %" PRIu64 " over 100 ms, the longest %.1f ms\\n", n_wait.load(), n_20.load(), n_100.load(), static_cast<double>(max_ns.load()) / 1e6);
			}''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkdp114: patched', U)
