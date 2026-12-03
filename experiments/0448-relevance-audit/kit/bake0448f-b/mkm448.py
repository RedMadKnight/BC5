#!/usr/bin/env python3
# bake 0448f (m), backend (tag dm448): with BC5_0439_VA_DEFER=4 (the pinned default) the unmaps kept by va439 are issued
# when no job of the device is in flight, not at the next submit whatever runs.
# After (l), the first title still hung 2 times in 3 (50 s normal, 146 s lean) with the same GPU-wide coherency stall as
# the early hang (GRBM CP_COHERENCY_BUSY, every shader block idle, no fault); the last timing window before the normal hang
# held a mapping change. In mode 4, vd439_flush_idle issued every kept unmap at the next submit, busy or not, each a
# REPLACE with PRT pages, and on the ten-ring module each covered REPLACE is followed by 0007's KIQ flush of the VM's
# VMIDs while its jobs run. A dropped mapping is needed by no job, so it can wait for an idle moment.
# The bound: the kept unmaps go anyway, busy or not, when they cover 64 MiB or more, or when the oldest was kept 2 s ago
# (their BOs are freed only after the issue, so they hold memory meanwhile). A map over a kept range still issues it at
# once (vd439_flush_overlap, the va439r REPLACE), as before. Mode 3 and below are unchanged.
# BC5_0448_DROP_BUSY=1 (std::getenv; lean too) issues at every submit again (the A/B). No diagnostic line.
#   mkm448.py <direct.cpp 9feb714c> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '9feb714c', 'not direct.cpp 9feb714c'
s = raw.decode('utf-8')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''        std::vector<std::pair<std::uint64_t, std::uint64_t>> cov; // mode 3: parts already taken by a REPLACE
    };
''', '''        std::vector<std::pair<std::uint64_t, std::uint64_t>> cov; // mode 3: parts already taken by a REPLACE
        std::uint64_t    t_ns = 0; // exp 0448 (tag dm448): when it was kept
    };
    static bool dm448_hold() { // exp 0448 (tag dm448): mode 4 holds kept unmaps while busy; BC5_0448_DROP_BUSY=1 does not
        static const bool v = [] {
            const char *e = std::getenv("BC5_0448_DROP_BUSY");
            return va439_env_mode() == 4 && !(e != nullptr && e[0] == '1' && e[1] == 0);
        }();
        return v;
    }
''')
rep('''            if (vd439_unmaps.empty()) return;
            for (auto &u : vd439_unmaps) {
''', '''            if (vd439_unmaps.empty()) return;
            if (dm448_hold()) { // exp 0448 (tag dm448): not while a job runs, within 64 MiB and 2 s
                std::uint64_t bytes = 0, oldest = ~0ull;
                for (const auto &u : vd439_unmaps) {
                    bytes += u.size;
                    oldest = std::min(oldest, u.t_ns);
                }
                if (bytes < (64ull << 20) && fn439_now() - oldest < 2'000'000'000ull && vd439_any_busy()) return;
            }
            for (auto &u : vd439_unmaps) {
''')
rep('''            vd439_unmaps.push_back({bo, offset, size, va, {}});
''', '''            vd439_unmaps.push_back({bo, offset, size, va, {}, fn439_now()});
''')
out = s.encode('utf-8')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
