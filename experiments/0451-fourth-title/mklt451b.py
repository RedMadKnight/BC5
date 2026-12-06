# BC5 exp 0451 (tag lt451): u29q's backend catcher, after mklw451b.py (direct.cpp, normal and lean; off by default).
# usage: python3 -I mklt451b.py <direct.cpp after mklw451b.py> <out>
# BC5_0451_LABEL_TRACE=<hex address> (default off): a trace of one label's writes and waits.
#   Static, at every image BC5 builds (a job's copy at the submit, each rc451 continuation at its build): every packet
#   in the image as the CP will run it that writes the label (RELEASE_MEM 0x49, WRITE_DATA 0x37, EVENT_WRITE_EOP 0x47)
#   or waits on it (WAIT_REG_MEM 0x3c, memory) is kept as a site: the image (job # and slot, or continuation # and its
#   nest), the piece, the dword offset, the op and the value. Logged at once:
#     - a torn pair: in one piece a release of V followed by an equal-wait on W != V (the copy caught the title
#       between its two writes), with the guest's words now;
#     - a release value that two different images both carry (one write that would run twice).
#   Run time: a sampler thread reads the label continuously (process_vm_readv) and keeps every change of its value
#   with its time; a step back or a jump of more than 1 is logged (the first 32, then powers of two).
#   At a job timeout and at a stall: the last 160 changes (each with the image whose release carries that value), and
#   the last 240 sites: image value, the guest's value now at the same place, and whether the sampler saw it.
# Why (the top's hypothesis after u29n, u29o, u29p): the label's only writer is the gfx dcb, in pairs (RELEASE_MEM V,
# then WAIT_REG_MEM == V); the hangs stop at such a wait one short (u29n, u29o) or past by 0x5c (u29p). That reads like
# writes run zero times or more than once: rc451 replaces everything from a REWIND on and replays the tail.
# Limit: the sampler sees values, not executions; a value held for less than its read loop (about a microsecond) can
# be missed, and a write of the value already there shows no change.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


NS = r"""// exp 0451 (tag lt451): see mklt451b.py
namespace lt451 {
inline std::uint64_t addr() {
    static const std::uint64_t a = [] {
        const char *e = std::getenv("BC5_0451_LABEL_TRACE");
        const std::uint64_t v = e != nullptr ? std::strtoull(e, nullptr, 16) & ~3ull : 0;
        if (v != 0) std::fprintf(stderr, "[bc5] exp 0451 (tag lt451): BC5_0451_LABEL_TRACE=0x%llx (its writes and waits in every image BC5 builds; its values sampled)\n", static_cast<unsigned long long>(v));
        return v;
    }();
    return a;
}
inline bool on() { return addr() != 0; }
struct Site { std::uint64_t t = 0, id = 0; char kind = 0; int nest = 0, slot = -1; std::uint32_t piece = 0, off = 0, op = 0, val = 0, fn = 0; const std::uint32_t *src = nullptr; };
constexpr std::size_t kSites = 8192, kTr = 65536;
inline std::mutex g_mu;
inline Site g_site[kSites];
inline std::uint64_t g_site_n = 0;                    // under g_mu
inline std::map<std::uint32_t, std::pair<char, std::uint64_t>> g_rel; // release value -> (kind, id) of the image that carries it, under g_mu
inline std::uint64_t g_jobs = 0;                      // under g_mu
inline thread_local std::uint64_t t_jid = 0;
inline std::atomic<std::uint64_t> g_torn{0}, g_twice{0}, g_back{0}, g_jump{0};
struct Tr { std::uint64_t t; std::uint32_t v; };
inline Tr g_tr[kTr];
inline std::atomic<std::uint64_t> g_tr_n{0};
inline std::uint64_t now() { timespec ts{}; clock_gettime(CLOCK_MONOTONIC, &ts); return static_cast<std::uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<std::uint64_t>(ts.tv_nsec); }
inline bool rd(std::uint64_t a, std::uint32_t &v) {
    iovec l{&v, 4}, r{reinterpret_cast<void *>(a), 4};
    return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == 4;
}
inline void sampler() {
    pthread_setname_np(pthread_self(), "bc5-lt451");
    std::uint32_t prev = 0;
    bool have = false;
    for (;;) {
        std::uint32_t v = 0;
        if (!rd(addr(), v)) { std::this_thread::sleep_for(std::chrono::milliseconds(1)); continue; }
        if (have && v == prev) continue;
        const std::uint64_t k = g_tr_n.load(std::memory_order_relaxed);
        g_tr[k % kTr] = {now(), v};
        g_tr_n.store(k + 1, std::memory_order_release);
        if (have) {
            const std::int32_t d = static_cast<std::int32_t>(v - prev);
            if (d < 0 || d > 1) {
                const std::uint64_t c = d < 0 ? ++g_back : ++g_jump;
                if (c <= 32 || (c & (c - 1)) == 0)
                    std::fprintf(stderr, "[bc5] exp 0451 (tag lt451): the label went 0x%x -> 0x%x (%s #%llu)\n", prev, v, d < 0 ? "a step back" : "a jump", static_cast<unsigned long long>(c));
            }
        }
        prev = v, have = true;
    }
}
inline void start() {
    static std::once_flag f;
    std::call_once(f, [] { std::thread(sampler).detach(); });
}
// one image as the CP will run it: its sites, torn pairs, values carried twice; caller does not hold g_mu
inline void scan(const std::uint32_t *d, std::size_t n, char kind, std::uint64_t id, int nest, int slot, std::size_t piece, const std::uint32_t *src) {
    if (!on() || d == nullptr) return;
    start();
    const std::uint64_t A = addr(), tn = now();
    auto at = [&](std::uint32_t lo, std::uint32_t hi) { return ((static_cast<std::uint64_t>(lo) & ~3ull) | (static_cast<std::uint64_t>(hi & 0xffffu) << 32)) == A; };
    std::lock_guard<std::mutex> lk(g_mu);
    bool rel = false;
    std::uint32_t rv = 0, roff = 0;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = d[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) break;
        const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
        int what = 0; // 1 a write, 2 a wait
        std::uint32_t val = 0, fn = 0;
        if (op == 0x49 && len >= 8 && at(d[i + 3], d[i + 4])) what = 1, val = d[i + 5];
        else if (op == 0x37 && len >= 5 && at(d[i + 2], d[i + 3])) what = 1, val = d[i + 4];
        else if (op == 0x47 && len >= 6 && at(d[i + 2], d[i + 3])) what = 1, val = d[i + 4];
        else if (op == 0x3c && len >= 7 && (d[i + 1] & 0x10u) != 0 && at(d[i + 2], d[i + 3])) what = 2, val = d[i + 4], fn = d[i + 1] & 7u;
        if (what != 0) {
            Site &s = g_site[g_site_n++ % kSites];
            s.t = tn, s.id = id, s.kind = kind, s.nest = nest, s.slot = slot, s.piece = static_cast<std::uint32_t>(piece), s.off = static_cast<std::uint32_t>(i), s.op = op, s.val = val, s.fn = fn, s.src = src;
            if (what == 1) {
                rel = true, rv = val, roff = static_cast<std::uint32_t>(i);
                auto [it, fresh] = g_rel.try_emplace(val, kind, id);
                if (!fresh && (it->second.first != kind || it->second.second != id)) {
                    const std::uint64_t c = ++g_twice;
                    if (c <= 32 || (c & (c - 1)) == 0)
                        std::fprintf(stderr, "[bc5] exp 0451 (tag lt451): release 0x%x is in two images: %s #%llu and %s #%llu (nest %d) piece %zu +%zu (#%llu)\n", val,
                                     it->second.first == 'j' ? "job" : "continuation", static_cast<unsigned long long>(it->second.second), kind == 'j' ? "job" : "continuation",
                                     static_cast<unsigned long long>(id), nest, piece, i, static_cast<unsigned long long>(c));
                    it->second = {kind, id};
                }
                if (g_rel.size() > 65536) g_rel.erase(g_rel.begin());
            } else if (fn == 3 && rel && val != rv) {
                const std::uint64_t c = ++g_torn;
                std::uint32_t g_r = 0, g_w = 0;
                const bool okr = src != nullptr && pi451::read_safe(src + roff + 5, 1, &g_r), okw = src != nullptr && pi451::read_safe(src + i + 4, 1, &g_w);
                if (c <= 64 || (c & (c - 1)) == 0)
                    std::fprintf(stderr, "[bc5] exp 0451 (tag lt451): TORN pair in %s #%llu (nest %d, slot %d) piece %zu at %p: release 0x%x at +%u, wait == 0x%x at +%zu; the guest now: release %s0x%x, wait %s0x%x (#%llu)\n",
                                 kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(id), nest, slot, piece, static_cast<const void *>(src), rv, roff, val, i,
                                 okr ? "" : "(unreadable) ", g_r, okw ? "" : "(unreadable) ", g_w, static_cast<unsigned long long>(c));
            }
        }
        i += len;
    }
}
inline std::uint64_t job() { std::lock_guard<std::mutex> lk(g_mu); return t_jid = ++g_jobs; }
inline void note_seq(std::uint64_t jid, int ring, std::uint64_t seq) {
    if (!on() || jid == 0) return;
    std::lock_guard<std::mutex> lk(g_mu);
    for (std::uint64_t k = g_site_n, m = 0; k > 0 && m < 2048; --k, ++m) { // the job's sites are the last ones it wrote
        Site &s = g_site[(k - 1) % kSites];
        if (s.kind == 'j' && s.id == jid) s.fn |= static_cast<std::uint32_t>(seq << 8) | (ring < 0 ? 0x80u : 0u);
    }
}
inline void dump(const char *why) {
    if (!on()) return;
    static std::atomic<int> said{0};
    if (said.fetch_add(1) >= 4) return;
    std::lock_guard<std::mutex> lk(g_mu);
    const std::uint64_t tr_n = g_tr_n.load(std::memory_order_acquire);
    std::uint32_t v_now = 0;
    const bool ok = rd(addr(), v_now);
    std::fprintf(stderr, "[bc5] exp 0451 (tag lt451): %s: the label 0x%llx = %s0x%x; %llu value changes (%llu steps back, %llu jumps), %llu sites, %llu torn pairs, %llu releases in two images\n", why,
                 static_cast<unsigned long long>(addr()), ok ? "" : "(unreadable) ", v_now, static_cast<unsigned long long>(tr_n), static_cast<unsigned long long>(g_back.load()),
                 static_cast<unsigned long long>(g_jump.load()), static_cast<unsigned long long>(g_site_n), static_cast<unsigned long long>(g_torn.load()), static_cast<unsigned long long>(g_twice.load()));
    auto seen = [&](std::uint32_t v) {
        for (std::uint64_t k = tr_n, m = 0; k > 0 && m < kTr; --k, ++m) if (g_tr[(k - 1) % kTr].v == v) return true;
        return false;
    };
    const std::uint64_t t_end = now();
    for (std::uint64_t k = tr_n > 160 ? tr_n - 160 : 0; k < tr_n; ++k) {
        const Tr &x = g_tr[k % kTr];
        const Site *w = nullptr;
        for (std::uint64_t j = g_site_n, m = 0; j > 0 && m < kSites; --j, ++m) {
            const Site &s = g_site[(j - 1) % kSites];
            if (s.op != 0x3c && s.val == x.v) { w = &s; break; }
        }
        if (w != nullptr)
            std::fprintf(stderr, "[bc5] exp 0451 (tag lt451):   value 0x%x at -%.3f ms: released by %s #%llu (nest %d, slot %d) piece %u +%u\n", x.v, static_cast<double>(t_end - x.t) / 1e6,
                         w->kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(w->id), w->nest, w->slot, w->piece, w->off);
        else
            std::fprintf(stderr, "[bc5] exp 0451 (tag lt451):   value 0x%x at -%.3f ms: no image kept carries its release\n", x.v, static_cast<double>(t_end - x.t) / 1e6);
    }
    for (std::uint64_t k = g_site_n > 240 ? g_site_n - 240 : 0; k < g_site_n; ++k) {
        const Site &s = g_site[k % kSites];
        std::uint32_t g = 0;
        const bool gok = s.src != nullptr && pi451::read_safe(s.src + s.off + (s.op == 0x49 ? 5 : 4), 1, &g);
        std::fprintf(stderr, "[bc5] exp 0451 (tag lt451):   site %s #%llu%s (nest %d, slot %d) piece %u +%u: %s 0x%x; the guest now %s0x%x; %s; built -%.3f ms\n",
                     s.kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(s.id),
                     s.kind == 'j' && (s.fn >> 8) != 0 ? (std::string(" seq ") + std::to_string(s.fn >> 8)).c_str() : "", s.nest, s.slot, s.piece, s.off,
                     s.op == 0x3c ? "wait ==" : s.op == 0x49 ? "RELEASE_MEM" : s.op == 0x37 ? "WRITE_DATA" : "EVENT_WRITE_EOP", s.val, gok ? "" : "(unreadable) ", g,
                     s.op == 0x3c ? (seen(s.val) ? "the value was seen" : "the value was NEVER seen") : (seen(s.val) ? "seen by the sampler" : "NOT seen by the sampler"),
                     static_cast<double>(t_end - s.t) / 1e6);
    }
}
} // namespace lt451
"""
sub("namespace rc451 {\ninline bool on() {", NS + "namespace rc451 {\ninline bool on() {")

# continuation images, as built (hooks in), before the CP can run them
sub("    if (bc5_fx451_image != nullptr) bc5_fx451_image(img.data(), img.size()); // exp 0451 (tag fx451): before the CP can run it\n",
    "    if (lt451::on()) // exp 0451 (tag lt451)\n"
    "        for (std::size_t j = 0; j < np; ++j)\n"
    "            lt451::scan(img.data() + (off[j] - kD), (room[j] + 7) & ~std::size_t{7}, 'c', rec.id, rec.nest, rec.slot, j, cr.pieces[j].src);\n"
    "    if (bc5_fx451_image != nullptr) bc5_fx451_image(img.data(), img.size()); // exp 0451 (tag fx451): before the CP can run it\n")
# a job's copy at the submit, after rc451's hooks
sub("    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB\n",
    "    if (lt451::on()) { // exp 0451 (tag lt451): the job's image as the CP will run it\n"
    "        const std::uint64_t jid = lt451::job();\n"
    "        for (std::size_t k = 0; k < pieces.size(); ++k)\n"
    "            lt451::scan(dst + pieces[k].off, k == 0 ? main_n : pieces[k].padded, 'j', jid, 0, static_cast<int>(impl_->cur), k, k == 0 ? nullptr : pieces[k].src);\n"
    "    }\n"
    "    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB\n")
sub("    if (r.rc == 0 && pi451::detect_on() && !pi_snaps.empty()) pi451::record(cur, ring, req.seq_no, std::move(pi_snaps)); // exp 0451 (tag pi451)\n",
    "    if (r.rc == 0 && lt451::on()) lt451::note_seq(lt451::t_jid, ring, req.seq_no); // exp 0451 (tag lt451)\n"
    "    if (r.rc == 0 && pi451::detect_on() && !pi_snaps.empty()) pi451::record(cur, ring, req.seq_no, std::move(pi_snaps)); // exp 0451 (tag pi451)\n")
sub("    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)\n",
    "    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)\n"
    "    if (r.timed_out) lt451::dump(\"job timed out\"); // exp 0451 (tag lt451)\n")
sub('extern "C" void bc5_pi451_stall() { bc5::direct::pi451::stall_all(); }',
    'extern "C" void bc5_pi451_stall() { bc5::direct::pi451::stall_all(); bc5::direct::lt451::dump("stall"); } // exp 0451 (tag lt451)')
open(out, "wb").write(t.encode("utf-8"))
print("lt451b: one label's writes and waits traced (BC5_0451_LABEL_TRACE=<hex>)")
