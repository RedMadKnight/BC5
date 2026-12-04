#!/usr/bin/env python3
# bake 0448f kitS1, the backend part (tag va448h), on kitRy's direct.cpp e8fd65d8. With BC5_0439_VA_DEFER 3 or 4 (4 is
# the shared setting) every GPU unmap is kept and went to the kernel at the next submit, whatever was in flight. At the
# module's nohole 3 such an unmap (a REPLACE with PRT pages over the old BO, an UNMAP, a CLEAR of a rest) is the stock
# clear: its page-table job waits for every job of the VM in flight, and every later submission of the VM waits behind
# it. When one of those jobs stands on a label that a job not yet submitted writes (the two halves of the title's slot
# pair), the kernel holds the writer and the pair stands until the 10-s timeout (class E of the slot-trace series,
# records 20261204-090603, -091321, -091459).
# BC5_0448_VA_HOLD (on unless "0"; only with mode 3 or 4): the kept unmaps stay kept until a submit finds no job of the
# VM in flight, with no other submission in its kernel call (flight_mu taken, then mutex, as va448s's sweep); then they
# go, before that submit's own kernel call, so the clear waits for nothing. Ordered by the fences, no time bound. A map
# over a kept range is still the one REPLACE of mode 3 (unchanged). A stderr line at the first releases and at each
# power of two says how many were held, over how many submits, and the most waiting (count and bytes).
#   mkbe448s1.py <direct.cpp e8fd65d8> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'e8fd65d8', 'not kitRy direct.cpp e8fd65d8'
s = raw.decode('utf-8', 'surrogateescape')
E = []

# 1. the word and the counters
E.append(('''std::mutex                             g_va448_mu;  // held across every VA op while the sweep is on
''', '''// exp 0448 (tag va448h): BC5_0448_VA_HOLD (std::getenv; on unless "0", only with mode 3 or 4): the kept unmaps go to the
// kernel only at a submit that finds no job of the VM in flight (see mkbe448s1.py)
bool va448h_on() {
    static const bool v = [] {
        const char *e = std::getenv("BC5_0448_VA_HOLD");
        const bool  b = va439_env_mode() >= 3 && !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "bc5-direct: exp 0448 (tag va448h): BC5_0448_VA_HOLD %s\\n", b ? "on: kept unmaps go only at a submit with no job of the VM in flight" : "off");
        return b;
    }();
    return v;
}
std::atomic<std::size_t>   g_va448h_n {0}; // kept unmaps waiting (a hint for the submit's try-lock; exact under the device mutex)
std::atomic<std::uint64_t> g_va448h_rel {0}, g_va448h_held {0}, g_va448h_maxn {0}, g_va448h_maxb {0};
std::mutex                             g_va448_mu;  // held across every VA op while the sweep is on
''', 1))

# 2. the flush: kept unless released
E.append(('''    void vd439_flush_idle() { // at each submit: the kept unmaps go when no GFX job is in flight
        if (vd439_mode() >= 3) { // tag va439r: every submit; a plain UNMAP, or a CLEAR of what no REPLACE took
            if (vd439_unmaps.empty()) return;
''', '''    std::uint64_t vd448h_since = 0, vd448h_bytes = 0; // exp 0448 (tag va448h): submits that kept them, bytes kept, since the last release
    void vd439_flush_idle(bool va448h_release = false) { // at each submit: the kept unmaps go when no GFX job is in flight
        if (vd439_mode() >= 3) { // tag va439r: every submit; a plain UNMAP, or a CLEAR of what no REPLACE took
            if (vd439_unmaps.empty()) return;
            if (va448h_on()) { // exp 0448 (tag va448h): only from the submit's idle check (va448h_release)
                if (!va448h_release) {
                    vd448h_since++;
                    g_va448h_held++;
                    return;
                }
                std::uint64_t bytes = 0;
                for (const auto &u : vd439_unmaps) bytes += u.size;
                const std::uint64_t k = ++g_va448h_rel;
                if (k <= 8 || (k & (k - 1)) == 0)
                    std::fprintf(stderr, "bc5-direct: exp 0448 (tag va448h): %zu kept unmaps (%.1f MiB) go at a submit with no job of the VM in flight, after %llu submits that kept them; %llu releases so far, %llu keeping submits, at most %llu waiting (%.1f MiB kept between two releases)\\n",
                                 vd439_unmaps.size(), static_cast<double>(bytes) / 1048576.0, static_cast<unsigned long long>(vd448h_since), static_cast<unsigned long long>(k),
                                 static_cast<unsigned long long>(g_va448h_held.load()), static_cast<unsigned long long>(g_va448h_maxn.load()), static_cast<double>(g_va448h_maxb.load()) / 1048576.0);
                vd448h_since = 0, vd448h_bytes = 0;
            }
''', 1))
E.append(('''            vd439_unmaps.clear();
            vd439_free_ready();
            return;
        }
''', '''            vd439_unmaps.clear();
            g_va448h_n.store(0); // exp 0448 (tag va448h)
            vd439_free_ready();
            return;
        }
''', 1))

# 3. a kept unmap: the hint and the high-water marks
E.append(('''            vd439_unmaps.push_back({bo, offset, size, va, {}});
            vd439_kept++;
''', '''            vd439_unmaps.push_back({bo, offset, size, va, {}});
            vd439_kept++;
            if (va448h_on()) { // exp 0448 (tag va448h)
                const std::size_t n = vd439_unmaps.size();
                g_va448h_n.store(n);
                vd448h_bytes += size; // kept since the last release (an upper bound: a map may have taken some)
                if (n > g_va448h_maxn.load()) g_va448h_maxn.store(n);
                if (vd448h_bytes > g_va448h_maxb.load()) g_va448h_maxb.store(vd448h_bytes);
            }
''', 1))

# 4. the release, before the submit's own work (flight_mu, then mutex, as the sweep)
E.append(('''    SubmitResult r;
    if (va448_sweep_on() && g_va448_n.load() != 0) { // exp 0448 (tag va448s): flight_mu, then mutex, as everywhere
''', '''    SubmitResult r;
    if (va448h_on() && g_va448h_n.load() != 0) { // exp 0448 (tag va448h): no submission in its kernel call, none in flight
        std::unique_lock<std::shared_mutex> fx(impl_->flight_mu, std::try_to_lock);
        if (fx.owns_lock()) {
            std::unique_lock lx(impl_->mutex);
            bc5_va439_coalesce_flush();
            if (impl_->vd439_unmaps.empty()) g_va448h_n.store(0); // a map took them all (mode 3's REPLACE)
            else if (!impl_->vd439_any_busy()) impl_->vd439_flush_idle(true);
        }
    }
    if (va448_sweep_on() && g_va448_n.load() != 0) { // exp 0448 (tag va448s): flight_mu, then mutex, as everywhere
''', 1))

for a, b, n in E:
    assert s.count(a) == n, (a[:70], s.count(a))
    s = s.replace(a, b)
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
