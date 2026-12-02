#!/usr/bin/env python3
# bake 0448f (b), part 8 (tags vp448, ln448) on the backend's direct.cpp of bake 0448f (a) (md5 fee7e3b7):
# - the busy probes that only count (va439s, va439r2: up to 1 + the ring count fence queries per mapping or unmap, under
#   the device mutex) and the piece filter's lines (pw439) compile only with BC5_0448_BE_PROBES, a backend build option
#   off by default (as BC5_0438_A2_CHECK_BUILD): the shared archive, which normal and lean both link, has none. The VA
#   log's busy column stays (it runs only with its own word, BC5_0439_VA_LOG).
# - PIECE_WAITS=3 out (R): its weak hooks, counts, the per-job label list and the decision; PIECE_WAITS reads 1 or 2.
# VA_DEFER=3 itself stays (the ten-ring module carries 0006 and 0008, the in-place REPLACE: exp 0443 README 33.36-33.37,
# vmrepl at bc5_vm_nohole=3 PASS on the k11-0008 module).
import hashlib, sys

src, out = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'fee7e3b7', 'not the bake 0448f (a) direct.cpp'
s = raw.decode('utf-8')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('#include "bc5/pw0439.hpp" // exp 0439 (tag pw439, mode 3)\n', '')
rep('''#include <atomic> // exp 0439 (tag pw439, mode 3): the counts below come before the file's own system includes
// exp 0439 (tag pw439, mode 3): the host's answer for one open piece wait (bc5::pw439::Decision), and its note of each
// decision (the unit prints dropped labels once); weak: a host without them drops every open wait, as today.
extern "C" int bc5_pw439_piece_wait(const std::uint32_t *pkt, int is64, int ring) __attribute__((weak));
extern "C" void bc5_pw439_piece_note(std::uint64_t label, int decision, int ring) __attribute__((weak));
''', '''#include <atomic> // exp 0439: before the file's own system includes
''')
rep('''static std::atomic<std::uint64_t> g_pw439_counts[bc5::pw439::kCount] = {}; // exp 0439 (tag pw439, mode 3)
extern "C" void bc5_pw439_counts(std::uint64_t *out) { // exp 0439 (tag pw439, mode 3): totals since the start
    for (int k = 0; k < bc5::pw439::kCount; ++k) out[k] = g_pw439_counts[k].load(std::memory_order_relaxed);
}
''', '')
rep('''    std::vector<std::uint64_t> pw3_job; // exp 0439 (tag pw439, mode 3): every label this job writes, sorted
    bool pw3_job_done = false;
''', '')
rep('''            const int v = e != nullptr && e[0] >= '1' && e[0] <= '3' && e[1] == 0 ? e[0] - '0' : 0;
            std::fprintf(stderr, "[bc5] exp 0439 (tag pw439): piece filter options %s%s\\n",
                         v == 0 ? "the root's (off)" : v == 1 ? "without the root's offset lists" : v == 2 ? "without the root's offset lists, memory waits kept"
                                                                                                 : "without the root's offset lists, open waits kept when a submitted writer or memory proves them (mode 3)",
                         v == 3 && bc5_pw439_piece_wait == nullptr ? "; NO host hook: every open wait dropped" : "");
            return v;''', '''            const int v = e != nullptr && e[0] >= '1' && e[0] <= '2' && e[1] == 0 ? e[0] - '0' : 0; // exp 0448: mode 3 removed
#ifdef BC5_0448_BE_PROBES // exp 0448 (tag vp448)
            std::fprintf(stderr, "[bc5] exp 0439 (tag pw439): piece filter options %s\\n",
                         v == 0 ? "the root's (off)" : v == 1 ? "without the root's offset lists" : "without the root's offset lists, memory waits kept");
#endif
            return v;''')
a = s.index('        if (pw439 == 3) { // exp 0439 (tag pw439, mode 3)\n')
b = s.index('        std::vector<std::uint32_t> cs_io; // exp 0439 (tag cs439)', a)
assert s[a:b].count('\n') == 17, s[a:b].count('\n')
s = s[:a] + s[b:]
rep('''        { // exp 0439 (tag pw439): piece waits dropped as unsatisfiable, root-list hits in pieces
            static std::atomic<std::uint64_t> pw_n{0}, pw_drop{0}, pw_kept{0}, pw_off{0};''', '''#ifdef BC5_0448_BE_PROBES // exp 0448 (tag vp448)
        { // exp 0439 (tag pw439): piece waits dropped as unsatisfiable, root-list hits in pieces
            static std::atomic<std::uint64_t> pw_n{0}, pw_drop{0}, pw_kept{0}, pw_off{0};''')
rep('''                             static_cast<unsigned long long>(pw_kept.load()), static_cast<unsigned long long>(pw_off.load()), pw439);
        }
''', '''                             static_cast<unsigned long long>(pw_kept.load()), static_cast<unsigned long long>(pw_off.load()), pw439);
        }
#endif
''')
rep('"[bc5] exp 0439 (tag pw439): %llu pieces filtered: waits dropped %llu, kept by a root offset or mode 3 %llu,', '"[bc5] exp 0439 (tag pw439): %llu pieces filtered: waits dropped %llu, kept by a root offset %llu,')
# the counting probes
rep('''std::atomic<std::uint64_t> g_va439_res_n {0}, g_va439_res_fail {0}, g_va439_res_ns {0}, g_va439_map_busy {0}; // exp 0439 (tag va439r2)
''', '''std::atomic<std::uint64_t> g_va439_res_n {0}, g_va439_res_fail {0}, g_va439_res_ns {0}, g_va439_map_busy {0}; // exp 0439 (tag va439r2)
// exp 0448 (tag vp448): a busy probe that only counts (fence queries under the device mutex) compiles only with the backend
// build option BC5_0448_BE_PROBES, off in the shared archive; off, its condition is not evaluated
#ifdef BC5_0448_BE_PROBES
#define BC5_VA439_PROBE(cond, counter) do { if (cond) (counter)++; } while (0)
#else
#define BC5_VA439_PROBE(cond, counter) do { } while (0)
#endif
''')
rep('if (va439_env_mode() < 4 && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++;',
    'BC5_VA439_PROBE(va439_env_mode() < 4 && vd439_any_busy(), g_va439_plain_busy);', 4)
rep('if (s.va && s.bo && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++;',
    'BC5_VA439_PROBE(s.va && s.bo && va439_env_mode() < 4 && vd439_any_busy(), g_va439_plain_busy);')
rep('if (scratch.va && scratch.bo && va439_env_mode() < 4 && vd439_any_busy()) g_va439_plain_busy++;',
    'BC5_VA439_PROBE(scratch.va && scratch.bo && va439_env_mode() < 4 && vd439_any_busy(), g_va439_plain_busy);')
rep('if (impl_->vd439_any_busy()) g_va439_map_busy++;', 'BC5_VA439_PROBE(impl_->vd439_any_busy(), g_va439_map_busy);')
assert 'pw439::' not in s and 'bc5_pw439' not in s and 'pw3_' not in s
open(out, 'wb').write(s.encode('utf-8'))
print('mkbe8: direct.cpp', hashlib.md5(s.encode('utf-8')).hexdigest()[:8])
