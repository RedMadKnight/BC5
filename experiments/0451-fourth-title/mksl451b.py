# BC5 exp 0451 (tags sl451, so451): u77's backend part, backend/direct.cpp (after mkpv451b.py).
# usage: python3 -I mksl451b.py <direct.cpp> <out>
#
# Why (u76a): the title keeps a ring of slots in its own memory, each "RELEASE_MEM, REWIND, CHAIN to the next work".
# Once rn451 chains the first slot's REWIND in place, the gfx CP follows that ring and stays in title memory (wg451 put
# CP_IB1 at a guest address). The PS5's CP does the same: it follows the title's ring, and a buffer the title links
# there is reached that way only. If the title also hands such a buffer to BC5 as a separate gfx submit, BC5 runs it a
# second time, in another order (or queues it behind a CP that does not come back).
#
# sl451, the tracker (runs while BC5_0451_SLOT_RING=1 or BC5_0451_STREAM_ONCE=1; started at rn451's first in-place
#   REWIND; one backend archive serves normal and lean, so it is in lean too, off by word): a thread reads every known
#   slot (its REWIND and the 4-dword CHAIN after it) every 0.2 ms with process_vm_readv. When a slot's VALID is set and
#   its CHAIN target is new, the link is recorded and the chain from the target is walked (CHAIN only; calls are not the
#   ring): every buffer start on the way is a "linked" address with its time; a REWIND met on the way is a new slot.
#   Bounds: 256 slots, 65536 linked and 65536 submitted addresses (oldest dropped), 64 buffers per walk.
# sl451's lines (BC5_0451_SLOT_RING=1 only): each link (slot, target, size, VALID time), each walked buffer that BC5 had
#   already received as a gfx submit (with the gap), each gfx submit of an already linked buffer (with the gap); at
#   BC5's record (wg451) the slot list, the last 32 links, and where CP_IB1 sits against them.
# extern "C" for the unit (mksl451h.py): bc5_sl451_submit(p, n) at each dcb submit (records it, says whether p is
#   linked) and bc5_sl451_linked(p): 1 when p is a buffer the live slot ring reaches. Run-time state only.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


SL = r'''namespace sl451 { // exp 0451 (tags sl451, so451): see mksl451b.py
inline bool env1(const char *k) { const char *e = std::getenv(k); return e != nullptr && e[0] == '1' && e[1] == 0; }
inline bool log_on() {
    static const bool b = [] {
        const bool v = env1("BC5_0451_SLOT_RING");
        std::fprintf(stderr, "[bc5] exp 0451 (tag sl451): BC5_0451_SLOT_RING=%d (1: the title's REWIND slot ring tracked and logged: links, buffers it reaches, gfx submits of the same buffers)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline bool once_on() {
    static const bool b = [] {
        const bool v = env1("BC5_0451_STREAM_ONCE");
        std::fprintf(stderr, "[bc5] exp 0451 (tag so451): BC5_0451_STREAM_ONCE=%d (1: a dcb the live slot ring already reaches is not submitted again)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline bool need() { return log_on() || once_on(); }
inline std::uint64_t now_ns() { return static_cast<std::uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()); }
inline bool rd(std::uint64_t a, std::uint32_t *o, std::size_t n) {
    iovec l{o, n * 4}, r{reinterpret_cast<void *>(a), n * 4};
    return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(n * 4);
}
struct Slot { std::uint64_t a = 0, last_t = 0; std::uint32_t last_n = 0; std::uint64_t last_target = 0; };
struct Link { std::uint64_t t = 0, slot = 0, target = 0; std::uint32_t n = 0; };
inline std::mutex g_mu;
inline std::vector<Slot> g_slots;                          // under g_mu
inline std::map<std::uint64_t, std::uint64_t> g_linked;    // buffer start -> link time, under g_mu
inline std::deque<std::uint64_t> g_linked_order;           // under g_mu
inline std::map<std::uint64_t, std::uint64_t> g_sub;       // dcb start -> submit time, under g_mu
inline std::deque<std::uint64_t> g_sub_order;              // under g_mu
inline std::deque<Link> g_links;                           // the last 256, under g_mu
inline std::atomic<std::uint64_t> g_n_links{0}, g_n_bufs{0}, g_n_sub_linked{0}, g_n_link_sub{0}, g_lines{0};
inline bool say_ok() { return log_on() && ++g_lines <= 4000; }
inline void add_slot_locked(std::uint64_t a) {
    for (const Slot &s : g_slots) if (s.a == a) return;
    if (g_slots.size() >= 256) return;
    Slot s; s.a = a; g_slots.push_back(s);
    if (say_ok()) std::fprintf(stderr, "[bc5] exp 0451 (tag sl451): slot #%zu at %p (REWIND)\n", g_slots.size() - 1, reinterpret_cast<void *>(a));
}
inline void add_linked_locked(std::uint64_t a, std::uint64_t t) {
    if (g_linked.emplace(a, t).second) { g_linked_order.push_back(a); g_n_bufs++; }
    else g_linked[a] = t;
    while (g_linked_order.size() > 65536) { g_linked.erase(g_linked_order.front()); g_linked_order.pop_front(); }
    auto it = g_sub.find(a);
    if (it != g_sub.end()) {
        g_n_link_sub++;
        if (say_ok()) std::fprintf(stderr, "[bc5] exp 0451 (tag sl451): the ring now reaches %p, which BC5 received as a gfx submit %.3f ms before (#%llu)\n",
                                   reinterpret_cast<void *>(a), static_cast<double>(t - it->second) / 1e6, static_cast<unsigned long long>(g_n_link_sub.load()));
    }
}
// the chain from a new link's target: CHAIN-ends only; a REWIND on the way is the next slot
inline void walk_locked(std::uint64_t a, std::uint32_t n, std::uint64_t t) {
    for (int b = 0; b < 64 && a != 0 && n != 0 && n <= (1u << 20); ++b) {
        add_linked_locked(a, t);
        std::vector<std::uint32_t> d(n);
        if (!rd(a, d.data(), n)) return;
        std::uint64_t na = 0; std::uint32_t nn = 0;
        for (std::size_t i = 0; i < n;) {
            const std::uint32_t h = d[i], type = h >> 30;
            std::size_t len = 1;
            if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
            if (i + len > n) break;
            const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
            if (op == 0x59) { add_slot_locked(a + i * 4); return; } // REWIND: the next slot; the tracker reads it from now on
            if (op == 0x3f && len >= 4 && ((d[i + 3] >> 20) & 1u) != 0) {
                na = (static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32);
                nn = d[i + 3] & 0xfffffu;
                break;
            }
            i += len;
        }
        a = na, n = nn;
    }
}
inline void tracker() {
    pthread_setname_np(pthread_self(), "bc5-sl451");
    for (;;) {
        std::this_thread::sleep_for(std::chrono::microseconds(200));
        std::lock_guard<std::mutex> lk(g_mu);
        for (std::size_t k = 0; k < g_slots.size(); ++k) {
            std::uint32_t w[6];
            if (!rd(g_slots[k].a, w, 6)) continue;
            if ((w[0] >> 30) != 3 || ((w[0] >> 8) & 0xffu) != 0x59 || (w[1] & 0x80000000u) == 0) continue; // not a REWIND, or VALID clear
            if ((w[2] >> 30) != 3 || ((w[2] >> 8) & 0xffu) != 0x3f) continue;
            const std::uint64_t ta = (static_cast<std::uint64_t>(w[3]) & ~3ull) | (static_cast<std::uint64_t>(w[4] & 0xffffu) << 32);
            const std::uint32_t tn = w[5] & 0xfffffu;
            if (ta == 0 || tn == 0 || (ta == g_slots[k].last_target && tn == g_slots[k].last_n)) continue;
            const std::uint64_t t = now_ns();
            g_slots[k].last_target = ta, g_slots[k].last_n = tn, g_slots[k].last_t = t;
            g_n_links++;
            g_links.push_back({t, k, ta, tn});
            if (g_links.size() > 256) g_links.pop_front();
            if (say_ok()) std::fprintf(stderr, "[bc5] exp 0451 (tag sl451): link #%llu: slot #%zu chains to %p (%u dwords)\n", static_cast<unsigned long long>(g_n_links.load()), k,
                                       reinterpret_cast<void *>(ta), tn);
            walk_locked(ta, tn, t);
        }
    }
}
inline void start(const std::uint32_t *rw) { // rn451 chained this REWIND in place: the ring's first slot
    if (!need()) return;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        add_slot_locked(reinterpret_cast<std::uint64_t>(rw));
    }
    static std::once_flag f;
    std::call_once(f, [] { std::thread(tracker).detach(); });
}
inline void where(std::uint64_t ib1) { // at BC5's record
    if (!log_on()) return;
    std::unique_lock<std::mutex> lk(g_mu, std::try_to_lock);
    if (!lk.owns_lock()) { std::fprintf(stderr, "[bc5] exp 0451 (tag sl451): at the record: the tracker's lock is busy\n"); return; }
    std::fprintf(stderr, "[bc5] exp 0451 (tag sl451): at the record: %zu slots, %llu links, %llu buffers reached, %llu gfx submits of reached buffers, %llu reached after their submit\n",
                 g_slots.size(), static_cast<unsigned long long>(g_n_links.load()), static_cast<unsigned long long>(g_n_bufs.load()),
                 static_cast<unsigned long long>(g_n_sub_linked.load()), static_cast<unsigned long long>(g_n_link_sub.load()));
    const std::uint64_t t = now_ns();
    for (std::size_t k = 0; k < g_slots.size(); ++k) {
        std::uint32_t w[6] = {};
        const bool ok = rd(g_slots[k].a, w, 6);
        std::fprintf(stderr, "[bc5] exp 0451 (tag sl451):   slot #%zu %p: %s VALID %u, CHAIN words %08x %08x %08x; last link to %p %.3f ms ago\n", k, reinterpret_cast<void *>(g_slots[k].a),
                     ok ? "now" : "unreadable,", (w[1] >> 31) & 1u, w[3], w[4], w[5], reinterpret_cast<void *>(g_slots[k].last_target),
                     g_slots[k].last_t ? static_cast<double>(t - g_slots[k].last_t) / 1e6 : -1.0);
    }
    const std::size_t from = g_links.size() > 32 ? g_links.size() - 32 : 0;
    for (std::size_t i = from; i < g_links.size(); ++i)
        std::fprintf(stderr, "[bc5] exp 0451 (tag sl451):   link: slot #%llu -> %p (%u dwords) %.3f ms ago%s\n", static_cast<unsigned long long>(g_links[i].slot),
                     reinterpret_cast<void *>(g_links[i].target), g_links[i].n, static_cast<double>(t - g_links[i].t) / 1e6,
                     ib1 >= g_links[i].target && ib1 < g_links[i].target + g_links[i].n * 4ull ? "  <- CP_IB1 is in this buffer" : "");
    auto it = g_linked.upper_bound(ib1);
    if (it != g_linked.begin()) {
        --it;
        std::fprintf(stderr, "[bc5] exp 0451 (tag sl451):   CP_IB1 %p: the nearest reached buffer at or below it starts at %p (+0x%llx), reached %.3f ms ago\n", reinterpret_cast<void *>(ib1),
                     reinterpret_cast<void *>(it->first), static_cast<unsigned long long>(ib1 - it->first), static_cast<double>(t - it->second) / 1e6);
    } else {
        std::fprintf(stderr, "[bc5] exp 0451 (tag sl451):   CP_IB1 %p: below every reached buffer\n", reinterpret_cast<void *>(ib1));
    }
}
} // namespace sl451
// the unit's: a dcb at its submit (mksl451h.py); returns 1 when the live slot ring already reaches it
extern "C" int bc5_sl451_submit(const std::uint32_t *p, std::uint32_t n) {
    if (!sl451::need() || p == nullptr) return 0;
    const std::uint64_t a = reinterpret_cast<std::uint64_t>(p), t = sl451::now_ns();
    std::lock_guard<std::mutex> lk(sl451::g_mu);
    if (sl451::g_sub.emplace(a, t).second) sl451::g_sub_order.push_back(a);
    else sl451::g_sub[a] = t;
    while (sl451::g_sub_order.size() > 65536) { sl451::g_sub.erase(sl451::g_sub_order.front()); sl451::g_sub_order.pop_front(); }
    auto it = sl451::g_linked.find(a);
    if (it == sl451::g_linked.end()) return 0;
    const std::uint64_t k = ++sl451::g_n_sub_linked;
    if (sl451::say_ok())
        std::fprintf(stderr, "[bc5] exp 0451 (tag sl451): a dcb submit of %p (%u dwords) that the slot ring reached %.3f ms before (#%llu)%s\n", static_cast<const void *>(p), n,
                     static_cast<double>(t - it->second) / 1e6, static_cast<unsigned long long>(k), sl451::once_on() ? ": not submitted (so451)" : "");
    return 1;
}
'''

sub("namespace rn451 { // exp 0451 (tag rn451): see mkrn451b.py\n", SL + "namespace rn451 { // exp 0451 (tag rn451): see mkrn451b.py\n")
sub("    if (pv_on()) pv_watch(rw, rest, nested); // exp 0451 (tag pv451)\n",
    "    if (pv_on()) pv_watch(rw, rest, nested); // exp 0451 (tag pv451)\n    sl451::start(rw); // exp 0451 (tag sl451)\n")
sub("extern \"C\" void bc5_wg451_where(std::uint64_t ib1, std::uint32_t ib1_dw, std::uint64_t ib2, std::uint32_t ib2_dw, FILE *f, char *sum, std::size_t sumn) {\n",
    "extern \"C\" void bc5_wg451_where(std::uint64_t ib1, std::uint32_t ib1_dw, std::uint64_t ib2, std::uint32_t ib2_dw, FILE *f, char *sum, std::size_t sumn) {\n"
    "    bc5::direct::sl451::where(ib1); // exp 0451 (tag sl451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("sl451b: the title's REWIND slot ring tracked (BC5_0451_SLOT_RING), its reached buffers for so451 (BC5_0451_STREAM_ONCE)")
