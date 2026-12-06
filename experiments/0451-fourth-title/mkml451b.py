# BC5 exp 0451 (tags ml451, lo451): u29u's backend part, after mkpm451b.py (direct.cpp, normal and lean; off by default).
# usage: python3 -I mkml451b.py <direct.cpp after mkpm451b.py> <out>
# BC5_0451_LABEL_MULTI=<hex>,<hex>,... (up to 6; needs BC5_0451_LABEL_TRACE for the job ids): catcher.
#   - A sampler thread reads every listed label (after a clflush, from memory) in a loop and keeps each value change.
#     Every step back is logged with the image, ring and kind (gfx or compute) whose release carries the new value and
#     the old one.
#   - Every image BC5 builds (job and rc451 continuation pieces) is scanned for releases and waits on the labels. A
#     wait the guest's commands hold that BC5's copy does not hold the same (dropped, NOP-ed or changed) is logged:
#     a gfx wait that BC5 lets pass would let the next frame's compute writer overlap this frame's.
#   - At a job timeout: each label's value, its steps back, its last 48 changes with their writers.
# BC5_0451_LABEL_ORDER=1: fix candidate (fallback). A compute job that releases data to a label waits, by kernel
#   fence (exp 0430's add_next_submit_dependency), for the last compute job on another ring that released to the same
#   label. Each label's compute releases then land in submission order, whatever ring each job runs on. Keyed on
#   run-time state only.
# Why (u29t): the dcb waited for 0x1004278bc0 >= 0x87f; frame 0x87f's compute writer had finished, frame 0x87e's ran at
# the same time on another ring, and the label read 0x87e. The title's own order (gfx waits on the label before the
# next frame's gfx write that starts the next compute writer) should keep them apart; this says where BC5 differs.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


NS = r"""} // namespace lt451
namespace ml451 { // exp 0451 (tag ml451): BC5_0451_LABEL_MULTI, see mkml451b.py
constexpr std::size_t kL = 6;
struct Cfg { std::uint64_t a[kL] = {}; std::size_t n = 0; };
inline const Cfg &cfg() {
    static const Cfg c = [] {
        Cfg x;
        const char *p = std::getenv("BC5_0451_LABEL_MULTI");
        while (p != nullptr && *p != 0 && x.n < kL) {
            char *end = nullptr;
            const std::uint64_t v = std::strtoull(p, &end, 16) & ~3ull;
            if (end == p) break;
            if (v != 0) x.a[x.n++] = v;
            if (*end != ',') break;
            p = end + 1;
        }
        if (x.n != 0 && lt451::on()) {
            std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): BC5_0451_LABEL_MULTI: %zu labels (each change sampled from memory; every step back with its writers; every wait on them BC5's copy does not hold as the guest does):", x.n);
            for (std::size_t i = 0; i < x.n; ++i) std::fprintf(stderr, " 0x%llx", static_cast<unsigned long long>(x.a[i]));
            std::fprintf(stderr, "\n");
        } else if (x.n != 0) {
            std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): BC5_0451_LABEL_MULTI needs BC5_0451_LABEL_TRACE: off\n");
            x.n = 0;
        }
        return x;
    }();
    return c;
}
inline bool on() { return cfg().n != 0; }
inline int idx(std::uint64_t a) {
    for (std::size_t i = 0; i < cfg().n; ++i) if (cfg().a[i] == a) return static_cast<int>(i);
    return -1;
}
struct Site { std::uint64_t t = 0, id = 0, seq = 0; char kind = 0; int ring = 0; bool comp = false; std::uint32_t piece = 0, off = 0, op = 0, val = 0, fn = 0; int lab = 0; };
constexpr std::size_t kSites = 32768, kTr = 65536;
inline std::mutex g_mu;
inline Site g_site[kSites];
inline std::uint64_t g_site_n = 0;                       // under g_mu
inline std::map<std::uint32_t, std::uint64_t> g_rel[kL]; // value -> its release's site number, under g_mu
struct Tr { std::uint64_t t; std::uint32_t v; int lab; };
inline Tr g_tr[kTr];
inline std::atomic<std::uint64_t> g_tr_n{0}, g_drop{0}, g_back_all{0};
inline std::atomic<std::uint64_t> g_back[kL];
inline std::string who(int lab, std::uint32_t v) { // caller holds g_mu
    auto it = g_rel[static_cast<std::size_t>(lab)].find(v);
    if (it == g_rel[static_cast<std::size_t>(lab)].end() || g_site_n - it->second > kSites) return "no image kept releases it";
    const Site &s = g_site[it->second % kSites];
    char b[224];
    std::snprintf(b, sizeof b, "%s #%llu (%s ring %d, seq %llu) piece %u +%u, built -%.3f ms", s.kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(s.id),
                  s.comp ? "compute" : "gfx", s.ring, static_cast<unsigned long long>(s.seq), s.piece, s.off, static_cast<double>(lt451::now() - s.t) / 1e6);
    return b;
}
inline void sampler() {
    pthread_setname_np(pthread_self(), "bc5-ml451");
    std::uint32_t prev[kL] = {};
    bool have[kL] = {};
    for (;;) {
        bool any = false;
        for (std::size_t i = 0; i < cfg().n; ++i) {
            std::uint32_t chk = 0;
            if (!lt451::rd(cfg().a[i], chk)) continue;
            const volatile std::uint32_t *p = reinterpret_cast<const volatile std::uint32_t *>(cfg().a[i]);
            __builtin_ia32_mfence();
            __builtin_ia32_clflush(const_cast<const void *>(static_cast<const volatile void *>(p)));
            __builtin_ia32_mfence();
            const std::uint32_t v = *p;
            if (have[i] && v == prev[i]) continue;
            any = true;
            const std::uint64_t k = g_tr_n.load(std::memory_order_relaxed);
            g_tr[k % kTr] = {lt451::now(), v, static_cast<int>(i)};
            g_tr_n.store(k + 1, std::memory_order_release);
            if (have[i] && static_cast<std::int32_t>(v - prev[i]) < 0) {
                const std::uint64_t c = ++g_back[i];
                g_back_all++;
                if (c <= 400 || (c & (c - 1)) == 0) {
                    std::lock_guard<std::mutex> lk(g_mu);
                    const std::string wn = who(static_cast<int>(i), v), wo = who(static_cast<int>(i), prev[i]);
                    std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): label 0x%llx went 0x%x -> 0x%x (step back #%llu): 0x%x is released by %s; 0x%x by %s\n",
                                 static_cast<unsigned long long>(cfg().a[i]), prev[i], v, static_cast<unsigned long long>(c), v, wn.c_str(), prev[i], wo.c_str());
                }
            }
            prev[i] = v, have[i] = true;
        }
        if (!any) std::this_thread::yield();
    }
}
inline void start() {
    static std::once_flag f;
    std::call_once(f, [] { std::thread(sampler).detach(); });
}
inline std::uint64_t at(const std::uint32_t *d, std::size_t i, std::size_t lo, std::size_t hi) {
    return (static_cast<std::uint64_t>(d[i + lo]) & ~3ull) | (static_cast<std::uint64_t>(d[i + hi] & 0xffffu) << 32);
}
// one piece as BC5 will run it (d, n dwords) and as the guest holds it (src, src_n dwords)
inline void scan(const std::uint32_t *d, std::size_t n, const std::uint32_t *src, std::size_t src_n, char kind, std::uint64_t id, int ring, bool comp, std::size_t piece) {
    if (!on() || d == nullptr) return;
    start();
    const std::uint64_t tn = lt451::now();
    {
        std::lock_guard<std::mutex> lk(g_mu);
        for (std::size_t i = 0; i < n;) {
            const std::uint32_t h = d[i], type = h >> 30;
            std::size_t len = 1;
            if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
            if (i + len > n) break;
            const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
            int lab = -1;
            std::uint32_t val = 0, fn = 0;
            if (op == 0x49 && len >= 8 && (lab = idx(at(d, i, 3, 4))) >= 0) val = d[i + 5];
            else if (op == 0x37 && len >= 5 && (lab = idx(at(d, i, 2, 3))) >= 0) val = d[i + 4];
            else if (op == 0x3c && len >= 7 && (d[i + 1] & 0x10u) != 0 && (lab = idx(at(d, i, 2, 3))) >= 0) val = d[i + 4], fn = d[i + 1];
            if (lab >= 0) {
                Site &s = g_site[g_site_n % kSites];
                s.t = tn, s.id = id, s.seq = 0, s.kind = kind, s.ring = ring, s.comp = comp, s.piece = static_cast<std::uint32_t>(piece), s.off = static_cast<std::uint32_t>(i), s.op = op, s.val = val, s.fn = fn, s.lab = lab;
                if (op != 0x3c) {
                    g_rel[static_cast<std::size_t>(lab)][val] = g_site_n;
                    if (g_rel[static_cast<std::size_t>(lab)].size() > 65536) g_rel[static_cast<std::size_t>(lab)].erase(g_rel[static_cast<std::size_t>(lab)].begin());
                }
                g_site_n++;
            }
            i += len;
        }
    }
    if (src == nullptr || src_n == 0 || src_n > 0xfffffu) return;
    std::vector<std::uint32_t> g(src_n);
    if (!pi451::read_safe(src, src_n, g.data())) return;
    for (std::size_t i = 0; i < src_n;) { // the guest's waits on the labels, up to its first REWIND (rc451 replaces what follows)
        const std::uint32_t h = g[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > src_n) break;
        const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
        if (op == 0x59) break;
        if (op == 0x3c && len >= 7 && (g[i + 1] & 0x10u) != 0 && idx(at(g.data(), i, 2, 3)) >= 0) {
            bool same = i + len <= n;
            for (std::size_t q = 0; same && q < 6; ++q) same = d[i + q] == g[i + q];
            if (!same) {
                const std::uint64_t c = ++g_drop;
                if (c <= 200 || (c & (c - 1)) == 0)
                    std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): %s #%llu (%s ring %d) piece %zu +%zu: the guest waits on 0x%llx (dword 1 0x%08x, ref 0x%x); BC5's copy holds 0x%08x 0x%08x 0x%08x 0x%08x 0x%08x there (#%llu)\n",
                                 kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(id), comp ? "compute" : "gfx", ring, piece, i,
                                 static_cast<unsigned long long>(at(g.data(), i, 2, 3)), g[i + 1], g[i + 4], i < n ? d[i] : 0u, i + 1 < n ? d[i + 1] : 0u, i + 2 < n ? d[i + 2] : 0u,
                                 i + 3 < n ? d[i + 3] : 0u, i + 4 < n ? d[i + 4] : 0u, static_cast<unsigned long long>(c));
            }
        }
        i += len;
    }
}
inline void note_seq(std::uint64_t jid, std::uint64_t seq) {
    if (!on() || jid == 0) return;
    std::lock_guard<std::mutex> lk(g_mu);
    for (std::uint64_t k = g_site_n, m = 0; k > 0 && m < 4096; --k, ++m) {
        Site &s = g_site[(k - 1) % kSites];
        if (s.kind == 'j' && s.id == jid) s.seq = seq;
    }
}
inline void dump() {
    if (!on()) return;
    static std::atomic<int> said{0};
    if (said.fetch_add(1) >= 1) return;
    std::lock_guard<std::mutex> lk(g_mu);
    const std::uint64_t tr_n = g_tr_n.load(std::memory_order_acquire), t_end = lt451::now();
    std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): a job timed out: %llu steps back in all, %llu waits not held as the guest holds them, %llu sites\n",
                 static_cast<unsigned long long>(g_back_all.load()), static_cast<unsigned long long>(g_drop.load()), static_cast<unsigned long long>(g_site_n));
    for (std::size_t l = 0; l < cfg().n; ++l) {
        std::uint32_t v = 0;
        const bool ok = lt451::rd(cfg().a[l], v);
        std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): label 0x%llx = %s0x%x, %llu steps back; its last changes:\n", static_cast<unsigned long long>(cfg().a[l]), ok ? "" : "(unreadable) ", v,
                     static_cast<unsigned long long>(g_back[l].load()));
        std::size_t shown = 0;
        for (std::uint64_t k = tr_n, m = 0; k > 0 && m < kTr && shown < 48; --k, ++m) {
            const Tr &x = g_tr[(k - 1) % kTr];
            if (x.lab != static_cast<int>(l)) continue;
            shown++;
            const std::string w = who(static_cast<int>(l), x.v);
            std::fprintf(stderr, "[bc5] exp 0451 (tag ml451):   0x%x at -%.3f ms: %s\n", x.v, static_cast<double>(t_end - x.t) / 1e6, w.c_str());
        }
    }
}
} // namespace ml451
namespace lo451 { // exp 0451 (tag lo451): BC5_0451_LABEL_ORDER, see mkml451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_LABEL_ORDER");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag lo451): BC5_0451_LABEL_ORDER=1 (a compute job releasing data to a label waits by kernel fence for the last compute job on another ring that released to it)\n");
        return v;
    }();
    return b;
}
inline std::mutex g_mu;
inline std::unordered_map<std::uint64_t, std::pair<int, std::uint64_t>> g_last; // label -> (ring, seq) of its last compute releaser, under g_mu
inline thread_local std::vector<std::uint64_t> t_labels;
inline std::atomic<std::uint64_t> g_deps{0};
inline void before(const std::uint32_t *d, std::size_t n, int ring) {
    t_labels.clear();
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = d[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) break;
        if (type == 3 && ((h >> 8) & 0xff) == 0x49 && len >= 8 && ((d[i + 2] >> 29) & 7u) != 0) {
            const std::uint64_t a = (static_cast<std::uint64_t>(d[i + 3]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 4] & 0xffffu) << 32);
            if (a != 0 && std::find(t_labels.begin(), t_labels.end(), a) == t_labels.end()) t_labels.push_back(a);
        }
        i += len;
    }
    if (t_labels.empty()) return;
    std::vector<std::pair<int, std::uint64_t>> deps;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        for (const std::uint64_t a : t_labels) {
            auto it = g_last.find(a);
            if (it == g_last.end() || it->second.first == ring || it->second.second == 0) continue;
            if (std::find(deps.begin(), deps.end(), it->second) == deps.end()) deps.push_back(it->second);
        }
    }
    for (const auto &[r2, s2] : deps) {
        bc5::direct::Device::add_next_submit_dependency(r2, s2);
        const std::uint64_t c = ++g_deps;
        if (c <= 16 || (c & (c - 1)) == 0)
            std::fprintf(stderr, "[bc5] exp 0451 (tag lo451): a compute job on ring %d releasing to a label waits for ring %d seq %llu, its last releaser (#%llu)\n", ring, r2,
                         static_cast<unsigned long long>(s2), static_cast<unsigned long long>(c));
    }
}
inline void after(int ring, std::uint64_t seq) {
    if (t_labels.empty()) return;
    std::lock_guard<std::mutex> lk(g_mu);
    if (g_last.size() > 65536) g_last.clear();
    for (const std::uint64_t a : t_labels) g_last[a] = {ring, seq};
    t_labels.clear();
}
} // namespace lo451
namespace pm451 { // exp 0451 (tag pm451)"""
sub("} // namespace lt451\nnamespace pm451 { // exp 0451 (tag pm451)", NS)

# the continuation's pieces
sub("off[j] - kD); // vw451: where the CP reads it\n",
    "off[j] - kD); // vw451: where the CP reads it\n"
    "    if (ml451::on()) // exp 0451 (tag ml451)\n"
    "        for (std::size_t j = 0; j < np; ++j)\n"
    "            ml451::scan(img.data() + (off[j] - kD), (room[j] + 7) & ~std::size_t{7}, cr.pieces[j].src, cr.pieces[j].n, 'c', rec.id, rec.ring, rec.comp, j);\n")
# the job's pieces, inside the lt451 block (its job id)
sub("""                        dst, pieces.back().off + pieces.back().padded, pieces[k].off); // vw451: the slot
""", """                        dst, pieces.back().off + pieces.back().padded, pieces[k].off); // vw451: the slot
        if (ml451::on()) // exp 0451 (tag ml451)
            for (std::size_t k = 0; k < pieces.size(); ++k)
                if (k >= inplace.size() || inplace[k] == 0)
                    ml451::scan(dst + pieces[k].off, k == 0 ? main_n : pieces[k].padded, k == 0 ? ib.data() : pieces[k].src, k == 0 ? ib.size() : pieces[k].n, 'j', jid,
                                static_cast<int>(ring), comp, k);
""")
# the fix: before the kernel call (the dependencies are read there), and the job's seq after it
sub("    if (pm_mark) { // exp 0451 (tag pm451): each copied piece's mark, in its gap\n",
    "    if (comp && lo451::on()) lo451::before(ib.data(), ib.size(), static_cast<int>(ring)); // exp 0451 (tag lo451)\n"
    "    if (pm_mark) { // exp 0451 (tag pm451): each copied piece's mark, in its gap\n")
sub("    if (r.rc == 0 && lt451::on()) lt451::note_seq(lt451::t_jid, ring, req.seq_no); // exp 0451 (tag lt451)\n",
    "    if (r.rc == 0 && lt451::on()) lt451::note_seq(lt451::t_jid, ring, req.seq_no); // exp 0451 (tag lt451)\n"
    "    if (r.rc == 0 && ml451::on()) ml451::note_seq(lt451::t_jid, req.seq_no); // exp 0451 (tag ml451)\n"
    "    if (comp && lo451::on()) { if (r.rc == 0) lo451::after(static_cast<int>(ring), req.seq_no); else lo451::t_labels.clear(); } // exp 0451 (tag lo451)\n")
sub("    if (r.timed_out && pm451::on()) pm451::at_timeout(seq_no); // exp 0451 (tag pm451)\n",
    "    if (r.timed_out && pm451::on()) pm451::at_timeout(seq_no); // exp 0451 (tag pm451)\n"
    "    if (r.timed_out && ml451::on()) ml451::dump(); // exp 0451 (tag ml451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("ml451b/lo451b: several labels traced with their writers and the waits BC5 does not hold (BC5_0451_LABEL_MULTI); compute releases to one label kept in order by fence (BC5_0451_LABEL_ORDER=1)")
