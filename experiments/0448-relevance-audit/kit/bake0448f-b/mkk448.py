#!/usr/bin/env python3
# bake 0448f (k), backend: every data-writing RELEASE_MEM whose destination is TC_L2 writes to memory (tag rm448), by default.
# The first title's hang (t1bcn, 12-02 23:49): the GFX dcb wrote a cross-queue label with RELEASE_MEM DST_SEL 1 (TC_L2) and
# a compute acb's WAIT_REG_MEM64 on it (cache policy 2) never saw the value, while the dcb later waited on that acb's own
# write: both heads stood, and a queue reset changed nothing. With exp 0439's rewrite (BC5_0439_REL_DST_MEM=1, DST_SEL MEM)
# the first title ran clean to its end on the ten-ring path (za-NW1-000527: 200 s, 59 flips/s, 4,194,305+ releases
# rewritten). On 11-26 the same word had been tried only against the third title's soft-CP timeouts, another symptom.
# Now the word is on unless "0" (BC5_0439_REL_DST_MEM=0 gives the console's TC_L2 back: the A/B word), and the total of
# rewritten releases is printed once at exit (the power-of-two lines stay, for a run that ends without exit handlers).
# A host difference the BC-250 needs; the faithful follow-up is F579 (the guest memory type carried to the GPU mapping).
#   mkk448.py <policy.cpp 85aa4072>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '85aa4072', 'not policy.cpp 85aa4072'
s = raw.decode('utf-8')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''namespace bc5::policy {
''', '''namespace bc5::policy {

namespace { // exp 0448 (tag rm448): data-writing RELEASE_MEM given DST_SEL MEM (BC5_0439_REL_DST_MEM, on unless "0")
std::atomic<std::uint64_t> g_rm448_n{0};
struct Rm448Total {
    ~Rm448Total() {
        const std::uint64_t n = g_rm448_n.load();
        if (n != 0) std::fprintf(stderr, "[bc5] exp 0448 (tag rm448): %llu RELEASE_MEM data writes given DST_SEL MEM in all\\n", static_cast<unsigned long long>(n));
    }
} g_rm448_total;
} // namespace
''')
rep('''            if (opcode == kOpReleaseMem && len >= 3) { // exp 0439 (tag uc439): BC5_0439_REL_DST_MEM=1
                static const bool dst_mem = [] { const char *e = std::getenv("BC5_0439_REL_DST_MEM"); const bool b = e != nullptr && e[0] == '1' && e[1] == 0; if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag uc439): RELEASE_MEM data writes DST_SEL MEM instead of TC_L2\\n"); return b; }();
                static std::atomic<std::uint64_t> n_dst{0};
                if (dst_mem && ((out[i + 2] >> 29) & 7) != 0 && ((out[i + 2] >> 16) & 3) == 1) {
                    out[i + 2] &= ~(3u << 16);
                    const std::uint64_t k = n_dst++;''',
    '''            if (opcode == kOpReleaseMem && len >= 3) { // exp 0439 (tag uc439), default since exp 0448 (tag rm448): BC5_0439_REL_DST_MEM, on unless "0"
                static const bool dst_mem = [] { const char *e = std::getenv("BC5_0439_REL_DST_MEM"); const bool b = !(e != nullptr && e[0] == '0' && e[1] == 0); if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag uc439): RELEASE_MEM data writes DST_SEL MEM instead of TC_L2\\n"); return b; }();
                if (dst_mem && ((out[i + 2] >> 29) & 7) != 0 && ((out[i + 2] >> 16) & 3) == 1) {
                    out[i + 2] &= ~(3u << 16);
                    const std::uint64_t k = g_rm448_n++;''')
out = s.encode('utf-8')
open(p, 'wb').write(out)
print(p, hashlib.md5(out).hexdigest()[:8])
