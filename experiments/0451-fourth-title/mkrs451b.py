# BC5 exp 0451 (tags rs451, rt451): u27's backend, applied to direct.cpp after mkhp451b.py.
# usage: python3 -I mkrs451b.py <direct.cpp after mkhp451b.py> <out>
# Why: at u26a's stall the gfx CP's IB1 was inside rc451's pool (CP_IB1_BASE 0x120000100240, buffer 1, record #7)
# and its ME stood on a WAIT_REG_MEM, while gp451's wait list does not see rc451's images. rc451 also reported pieces
# of three earlier continuations that the title changed after rc451 copied them.
#   rs451, BC5_0451_RC_STALE=1: each continuation keeps the guest words it copied and its layout in the pool (piece j:
#     pool address, size, source). At sw451's stall, ~/bc5-data/captures/faults/rs451-<time>-<pid>-<n>.txt gets, per
#     built record: the layout (so CP_IB1_BASE names the piece), every piece the guest changed since the copy with its
#     first differing dwords (old and new) and the packet there, and every memory WAIT_REG_MEM of the image with its
#     value now (CPU view). A summary goes to stderr. The file holds the title's command words: never commit it.
#   rt451, BC5_0451_RC_SETTLE_US=N (default 0, off): a candidate, not a fix: rc451 builds a continuation only N us
#     after it first saw VALID, so that a guest still writing the tail is copied after it is done. A test of the stale
#     hypothesis, not of the cause.
# Packet layouts as mkgp451b.py's scan (Mesa src/amd/common/sid.h).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("    std::uint64_t t_built = 0; std::uint32_t polls = 0; std::size_t img_n = 0; bool valid_at_reg = false; // exp 0451 (tag rl451)\n",
    "    std::uint64_t t_built = 0; std::uint32_t polls = 0; std::size_t img_n = 0; bool valid_at_reg = false; // exp 0451 (tag rl451)\n"
    "    std::vector<std::uint32_t> rs_src;                                                      // exp 0451 (tag rs451): the guest words copied\n"
    "    std::vector<std::pair<const std::uint32_t *, std::pair<std::size_t, std::size_t>>> rs_lay; // (source, (dwords, dword offset in the buffer))\n"
    "    std::uint64_t rt_seen = 0;                                                               // exp 0451 (tag rt451): VALID first seen\n")
sub("        snaps.push_back({pc.src, {pc.n, pi451::fnv(live.data(), pc.n)}});\n",
    "        snaps.push_back({pc.src, {pc.n, pi451::fnv(live.data(), pc.n)}});\n"
    "        if (pi451::env1(\"BC5_0451_RC_STALE\")) { // exp 0451 (tag rs451)\n"
    "            rec.rs_src.insert(rec.rs_src.end(), live.begin(), live.end());\n"
    "            rec.rs_lay.push_back({pc.src, {pc.n, off[j]}});\n"
    "        }\n")
sub("                } else if ((v & 0x80000000u) != 0) {\n                    due.push_back(p.get());\n",
    "                } else if ((v & 0x80000000u) != 0) {\n"
    "                    static const std::uint64_t settle_ns = [] { // exp 0451 (tag rt451)\n"
    "                        const char *e = std::getenv(\"BC5_0451_RC_SETTLE_US\");\n"
    "                        const std::uint64_t us = e != nullptr ? std::strtoull(e, nullptr, 10) : 0;\n"
    "                        if (us != 0) std::fprintf(stderr, \"[bc5] exp 0451 (tag rt451): BC5_0451_RC_SETTLE_US=%llu (rc451 builds a continuation that long after it first sees VALID)\\n\", static_cast<unsigned long long>(us));\n"
    "                        return us * 1000;\n"
    "                    }();\n"
    "                    if (p->rt_seen == 0) p->rt_seen = now;\n"
    "                    if (settle_ns != 0 && now - p->rt_seen < settle_ns) continue;\n"
    "                    due.push_back(p.get());\n")

RS = r"""
// exp 0451 (tag rs451): u27, see mkrs451b.py
namespace rs451 {
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_RC_STALE");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag rs451): BC5_0451_RC_STALE=1 (rc451 keeps what it copied; at a stall: the pool layout, the pieces changed since, the image's waits)\n");
        return v;
    }();
    return b;
}
inline void stall() {
    if (!on() || !rc451::on()) return;
    static std::atomic<int> n_st {0};
    const int k = ++n_st;
    if (k > 4) return;
    struct R { std::uint64_t id, seq; std::size_t buf, img_n; int ring, nest; bool done; std::vector<std::uint32_t> src; std::vector<std::pair<const std::uint32_t *, std::pair<std::size_t, std::size_t>>> lay; };
    std::vector<R> rs;
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = rc451::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) {
        std::fprintf(stderr, "[bc5] exp 0451 (tag rs451): stall #%d: rc451's lock not free in 1 s\n", k);
        return;
    }
    {
        std::lock_guard<std::mutex> lk(rc451::g_mu, std::adopt_lock);
        for (const auto &p : rc451::g_recs)
            if (p->done) rs.push_back({p->id, p->seq, p->buf, p->img_n, p->ring, p->nest, p->done, p->rs_src, p->rs_lay});
    }
    FILE *f = nullptr;
    char path[256] = "";
    if (const char *home = std::getenv("HOME"); home != nullptr) {
        const std::time_t tt = std::time(nullptr);
        std::tm tmv {};
        localtime_r(&tt, &tmv);
        std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/rs451-%04d%02d%02d-%02d%02d%02d-%d-%d.txt", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min,
                      tmv.tm_sec, static_cast<int>(getpid()), k);
        f = std::fopen(path, "w");
    }
    const std::uint64_t span = static_cast<std::uint64_t>(rc451::kBufDw) * 4;
    std::size_t changed_all = 0, unmet_all = 0;
    for (const R &r : rs) {
        const std::uint64_t base = rc451::kPoolVa + r.buf * span;
        std::size_t changed = 0, unmet = 0, at = 0;
        if (f != nullptr) std::fprintf(f, "record #%llu ring %d seq %llu nest %d buffer %zu (0x%llx), image %zu dwords, %zu pieces:\n", static_cast<unsigned long long>(r.id), r.ring,
                                       static_cast<unsigned long long>(r.seq), r.nest, r.buf, static_cast<unsigned long long>(base), r.img_n, r.lay.size());
        for (std::size_t j = 0; j < r.lay.size(); ++j) {
            const auto &[s, nof] = r.lay[j];
            const std::size_t n = nof.first, o = nof.second;
            std::vector<std::uint32_t> now(n);
            const bool rd = pi451::read_safe(s, n, now.data());
            std::size_t first = ~std::size_t {0}, ndiff = 0;
            if (rd && at + n <= r.src.size())
                for (std::size_t i = 0; i < n; ++i)
                    if (now[i] != r.src[at + i]) { ndiff++; if (first == ~std::size_t {0}) first = i; }
            if (f != nullptr) {
                std::fprintf(f, "  piece %zu: pool 0x%llx +%zu dw, source %p%s", j, static_cast<unsigned long long>(base + o * 4), n, static_cast<const void *>(s), rd ? "" : " (unreadable now)");
                if (ndiff != 0) {
                    std::fprintf(f, ": CHANGED since the copy, %zu dwords, the first at +%zu:", ndiff, first);
                    for (std::size_t i = first; i < n && i < first + 8; ++i) std::fprintf(f, " [%zu] %08x->%08x", i, r.src[at + i], now[i]);
                    // the packet that holds the first change, in the copied words
                    for (std::size_t i = 0; i < n;) {
                        const std::size_t len = gp451::plen(r.src[at + i]);
                        if (first < i + len) {
                            std::fprintf(f, " (in the copy's packet at +%zu, header %08x)", i, r.src[at + i]);
                            break;
                        }
                        i += len;
                    }
                }
                std::fputc('\n', f);
            }
            if (ndiff != 0) changed++;
            at += n;
        }
        // the image's memory waits, as the CP will read them (the image in the pool, after the filter)
        const std::uint32_t *img = rc451::g_pool[r.buf].cpu;
        for (std::size_t i = rc451::kD; img != nullptr && i < r.img_n && i < rc451::kBufDw;) {
            const std::uint32_t h = img[i];
            const std::size_t len = gp451::plen(h);
            if ((h >> 30) == 3 && ((h >> 8) & 0xffu) == 0x3c && len >= 7 && ((img[i + 1] >> 4) & 1u) != 0) {
                gp451::Wt x;
                x.addr = gp451::a64(img[i + 2], img[i + 3]), x.fn = img[i + 1] & 7u, x.ref = img[i + 4], x.mask = img[i + 5];
                std::uint32_t v = 0;
                const bool rv = gp451::read_safe(x.addr, &v, 4);
                const bool met = rv && gp451::met(x, v);
                if (!met) unmet++;
                if (f != nullptr && (!met || unmet < 4))
                    std::fprintf(f, "  wait at pool 0x%llx: 0x%llx fn %u ref 0x%llx mask 0x%llx: now %s0x%x %s\n", static_cast<unsigned long long>(base + i * 4), static_cast<unsigned long long>(x.addr), x.fn,
                                 static_cast<unsigned long long>(x.ref), static_cast<unsigned long long>(x.mask), rv ? "" : "(unread) ", v, met ? "met" : "NOT MET");
            }
            i += len;
        }
        std::fprintf(stderr, "[bc5] exp 0451 (tag rs451): stall #%d: record #%llu (seq %llu, nest %d, buffer %zu at 0x%llx): %zu of %zu copied pieces changed since the copy; %zu memory waits in its image unmet now\n",
                     k, static_cast<unsigned long long>(r.id), static_cast<unsigned long long>(r.seq), r.nest, r.buf, static_cast<unsigned long long>(base), changed, r.lay.size(), unmet);
        changed_all += changed, unmet_all += unmet;
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag rs451): stall #%d: %zu built records, %zu changed pieces, %zu unmet image waits; the layouts in %s\n", k, rs.size(), changed_all, unmet_all,
                 f != nullptr ? path : "(no file)");
    if (f != nullptr) std::fclose(f);
    std::fflush(stderr);
}
} // namespace rs451
"""
sub("} // namespace hp451\n", "} // namespace hp451\n" + RS)
sub('extern "C" void bc5_rc451_stall(const std::uint64_t *labels, std::size_t nl) { bc5::direct::hp451::rc_stall(labels, nl); }\n',
    'extern "C" void bc5_rc451_stall(const std::uint64_t *labels, std::size_t nl) {\n'
    '    bc5::direct::rs451::stall(); // exp 0451 (tag rs451): u27, first\n'
    '    bc5::direct::hp451::rc_stall(labels, nl);\n'
    '}\n')
open(out, "wb").write(t.encode("utf-8"))
print("rs451b: rc451 copies kept, pool layout and changed pieces at a stall; rt451 settle (off)")
