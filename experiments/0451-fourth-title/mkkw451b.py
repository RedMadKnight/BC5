# BC5 exp 0451 (tag kw451): u65's catcher, backend/direct.cpp (after mkci451b.py). BC5_0451_STALE_WHY=1.
# usage: python3 -I mkkw451b.py <direct.cpp> <out>
#
# Why (u63a, u64a): rc451 continuations of gfx jobs go stale in one burst at about 70-80 s, where the title's async
# compute starts ("its job ... passed its fence before VALID was seen"; u63a 907, u64a 39). Each one is a REWIND
# whose VALID never came while its job ran to its fence. Which wait or label stands in front of those REWINDs?
# kw451 (catcher; normal and lean alike, off unless set): at each stale record, in rc451::at_finish (under g_mu), one
# line with: the record (id, nest, its root record and whether that is built), how long since its registration and
# its polls, the REWIND's VALID dword now, and the packet in front of the REWIND in the guest's words: a RELEASE_MEM
# ending right before it (event type, label address, data, the label's value now) or a WAIT_REG_MEM ending right
# before it (function, address, reference, value now), else the 8 dwords raw. The first 128 lines, then every 64th;
# a count by nest depth at 1, 2, 4, 8 ... stale records.
# Packet layouts as wg451's walk reads them (Mesa src/amd/common/sid.h; TODO(verify) the commit for gfx10).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


KW = r"""                r.finished = true;
                if (pi451::env1("BC5_0451_STALE_WHY")) { // exp 0451 (tag kw451): see mkkw451b.py
                    static std::uint64_t kw_n = 0, kw_nest[8] = {};
                    const std::uint64_t kn = ++kw_n;
                    kw_nest[r.nest < 0 ? 0 : (r.nest > 7 ? 7 : r.nest)]++;
                    if (kn <= 128 || kn % 64 == 0) {
                        std::uint32_t g[10] = {};
                        const bool gr = pi451::read_safe(r.rw - 8, 10, g); // 8 dwords before the REWIND, the REWIND, its VALID dword
                        bool root_done = false;
                        for (const auto &q : g_recs) if (q->id == r.root) root_done = q->done;
                        char before[320] = "unread";
                        if (gr) {
                            const std::uint32_t h8 = g[0], h7 = g[1];
                            if ((h8 >> 30) == 3 && ((h8 >> 8) & 0xffu) == 0x49 && ((h8 >> 16) & 0x3fffu) == 6) {
                                const std::uint64_t la = (static_cast<std::uint64_t>(g[3]) & ~3ull) | (static_cast<std::uint64_t>(g[4] & 0xffffu) << 32);
                                std::uint32_t lv = 0;
                                const bool lr = la != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(la), 1, &lv);
                                std::snprintf(before, sizeof before, "RELEASE_MEM event 0x%x, label 0x%llx data 0x%x, the label now %s0x%x", g[1] & 0x3fu, static_cast<unsigned long long>(la), g[5], lr ? "" : "(unread) ", lv);
                            } else if ((h7 >> 30) == 3 && ((h7 >> 8) & 0xffu) == 0x3c && ((h7 >> 16) & 0x3fffu) == 5) {
                                const std::uint64_t wa = (static_cast<std::uint64_t>(g[3]) & ~3ull) | (static_cast<std::uint64_t>(g[4] & 0xffffu) << 32);
                                std::uint32_t wv = 0;
                                const bool wr = ((g[2] >> 4) & 1u) != 0 && pi451::read_safe(reinterpret_cast<const std::uint32_t *>(wa), 1, &wv);
                                std::snprintf(before, sizeof before, "WAIT_REG_MEM fn %u %s on 0x%llx ref 0x%x mask 0x%x, now %s0x%x", g[2] & 7u, ((g[2] >> 8) & 1u) != 0 ? "PFP" : "ME", static_cast<unsigned long long>(wa), g[5], g[6],
                                              wr ? "" : "(unread) ", wv);
                            } else {
                                std::snprintf(before, sizeof before, "raw %08x %08x %08x %08x %08x %08x %08x %08x", g[0], g[1], g[2], g[3], g[4], g[5], g[6], g[7]);
                            }
                        }
                        std::fprintf(stderr, "[bc5] exp 0451 (tag kw451): stale #%llu: continuation #%llu nest %d, root #%llu %s; registered %.1f ms ago, polls %u; REWIND at %p, VALID dword now %s0x%08x; in front of it: %s\n",
                                     static_cast<unsigned long long>(kn), static_cast<unsigned long long>(r.id), r.nest, static_cast<unsigned long long>(r.root), root_done ? "built" : "not built",
                                     static_cast<double>(pi451::now_ns() - r.t_reg) / 1e6, r.polls, static_cast<const void *>(r.rw), gr ? "" : "(unread) ", g[9], before);
                    }
                    if ((kn & (kn - 1)) == 0)
                        std::fprintf(stderr, "[bc5] exp 0451 (tag kw451): %llu stale records; by nest 0..7: %llu %llu %llu %llu %llu %llu %llu %llu\n", static_cast<unsigned long long>(kn),
                                     static_cast<unsigned long long>(kw_nest[0]), static_cast<unsigned long long>(kw_nest[1]), static_cast<unsigned long long>(kw_nest[2]), static_cast<unsigned long long>(kw_nest[3]),
                                     static_cast<unsigned long long>(kw_nest[4]), static_cast<unsigned long long>(kw_nest[5]), static_cast<unsigned long long>(kw_nest[6]), static_cast<unsigned long long>(kw_nest[7]));
                }
"""
sub("                r.finished = true;\n", KW)
open(out, "wb").write(t.encode("utf-8"))
print("kw451b: each stale rc451 continuation with the packet in front of its REWIND and the label or wait it names (BC5_0451_STALE_WHY=1)")
