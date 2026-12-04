#!/usr/bin/env python3
# bake 0448f kitS3 (tags rd450, gu450, ac450; exp 0450's restore plan, items 2, 3 and 4), on kitS3's unit de40ed83:
# - rd450, the ring order of F385/F386 back (BC5_0450_RING_DEPS, std::getenv: lean too; default "dcb", "all", "0" off).
#   A GFX-ring job that carries a dispatch (a dcb with DISPATCH_DIRECT/INDIRECT or an INDIRECT_BUFFER, which may hold
#   one; an acb kept on the GFX ring) starts after the last job of every compute ring (exp 0129's CS dependency, no CPU
#   wait), through Device::add_next_submit_dependency with the last seq each ring had when the job was decided. "all":
#   every GFX-ring job. All kComputeRings indices of the backend are covered (8 on the pinned layout).
#   The guard (required by the plan): no dependency on a compute ring that holds, in flight or inside its own
#   submit_now, a job with a kept GPU wait on a label this GFX job writes (ho430's cycle rule, F2): that job cannot end
#   before this one runs, so the kernel and the GPU would wait on each other (F946's stand-off). Any value, not only
#   "== 0 released to 0": a superset of the plan's rule. Normal only: counts, the first 64 skips journaled, a slot-trace
#   event (BC5_0448_SLOT_TRACE=1), a 10-s line.
# - gu450, the held tail's measurement (BC5_0450_GIVEUP_COUNT, normal only; on unless "0"): every time bound of the
#   wait layer that ends a wait (nb448's letters w c s e l f p i; c is the cycle break) is counted where it fires, with
#   the label for the label waits; a journal line every 10 s, also with nothing counted. Lean: the bounds as they were.
# - ac450, the grid copy (BC5_0450_ARGS_COPY=1, normal only, off): before each kept compute-form DISPATCH_INDIRECT
#   (4 dwords, the address), three COPY_DATAs copy the grid's three dwords from memory (SRC_SEL 2, TC L2) into a
#   record of the code area (+7.5 MiB, 16384 records of 32 bytes, DST_SEL 5 memory, WR_CONFIRM) and a WRITE_DATA then
#   writes the record's tag. The host compares what the CP read with the grid at submit; a differing or over-limit grid
#   is journaled (first 64), a 10-s count, and at a fault record the last open records. On a compute ring the buffer is
#   rebuilt by exp 0038's mec rebuild (COND_EXEC counts and offsets handled there) with the dispatch kept as it is.
#   Field values: the unit's own COPY_DATA probe (0x00100500, exp 0405) and soft CP (copy_data: SRC_SEL 2 = memory
#   through TC L2, COUNT_SEL bit 16, DST_SEL 5 = memory), Mesa src/amd/common/sid.h COPY_DATA_* / WRITE_DATA.
#   mkr450.py <unit de40ed83> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'de40ed83', 'not the kitS3 unit de40ed83'
s = raw.decode('utf-8', 'surrogateescape')
assert 'rd450' not in s and 'gu450' not in s and 'ac450' not in s


def T(x):  # four leading spaces -> one tab, line by line (the unit is tab-indented)
    out = []
    for line in x.split('\n'):
        m = re.match(r'^((?:    )*)', line)
        out.append('\t' * (len(m.group(1)) // 4) + line[len(m.group(1)):])
    return '\n'.join(out)


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:90], s.count(a))
    s = s.replace(a, b)


# ---- gu450: the counter, after nb448_hold (namespace Direct)
rep(T(r'''    return true;
}
// exp 0448 (tag fh448): see mkr448f.py.'''), T(r'''    return true;
}
// exp 0450 (tag gu450): see mkr450.py. BC5_0450_GIVEUP_COUNT (normal only; on unless "0"): the wait layer's time bounds
// that end a wait, counted where they fire (nb448's letters), with the label of a label wait; a line every 10 s.
#ifndef BC5_LEAN
static bool gu450_on() {
    static const bool v = [] {
        const char* e = std::getenv("BC5_0450_GIVEUP_COUNT");
        const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0450 (tag gu450): BC5_0450_GIVEUP_COUNT=%d (1: the wait layer's bounds that fire are counted, a journal line every 10 s)\n", b ? 1 : 0);
        return b;
    }();
    return v;
}
struct Gu450 {
    std::mutex                   m;
    uint64_t                     win[8] {}, all[8] {};
    std::map<uint64_t, uint64_t> win_label, all_label;
    std::atomic<uint64_t>        last_ns {0};
};
static Gu450& gu450() {
    static Gu450 g;
    return g;
}
static constexpr char kGu450Letters[] = "wcselfpi";
static void gu450_note(char which, uint64_t label) {
    if (!gu450_on()) return;
    const char* at = std::strchr(kGu450Letters, which);
    if (at == nullptr || which == 0) return;
    Gu450&          g = gu450();
    std::lock_guard lk(g.m);
    g.win[at - kGu450Letters]++;
    g.all[at - kGu450Letters]++;
    if (label != 0) {
        if (g.win_label.size() < 4096 || g.win_label.count(label) != 0) g.win_label[label]++;
        if (g.all_label.size() < 4096 || g.all_label.count(label) != 0) g.all_label[label]++;
    }
}
static void gu450_tick() { // from register_label_writes
    if (!gu450_on()) return;
    Gu450&         g    = gu450();
    const uint64_t now  = SoftCp::now_ns();
    uint64_t       last = g.last_ns.load();
    if (last == 0) {
        g.last_ns.compare_exchange_strong(last, now);
        return;
    }
    if (now - last < 10'000'000'000ull || !g.last_ns.compare_exchange_strong(last, now)) return;
    std::lock_guard lk(g.m);
    auto top = [](const std::map<uint64_t, uint64_t>& m) {
        std::vector<std::pair<uint64_t, uint64_t>> v(m.begin(), m.end());
        std::sort(v.begin(), v.end(), [](const auto& a, const auto& b) { return a.second > b.second; });
        std::string out;
        char        one[64];
        for (size_t k = 0; k < v.size() && k < 6; k++) {
            std::snprintf(one, sizeof(one), " 0x%" PRIx64 ":%" PRIu64, v[k].first, v[k].second);
            out += one;
        }
        return out.empty() ? std::string(" none") : out;
    };
    uint64_t wsum = 0, asum = 0;
    for (int k = 0; k < 8; k++) {
        wsum += g.win[k];
        asum += g.all[k];
    }
    journal("gu450 (exp 0450): t %.1f s: bounds fired in the last %.1f s %" PRIu64 " (w %" PRIu64 " c %" PRIu64 " s %" PRIu64 " e %" PRIu64 " l %" PRIu64 " f %" PRIu64 " p %" PRIu64 " i %" PRIu64 "), labels%s; "
            "in all %" PRIu64 " (w %" PRIu64 " c %" PRIu64 " s %" PRIu64 " e %" PRIu64 " l %" PRIu64 " f %" PRIu64 " p %" PRIu64 " i %" PRIu64 "), labels%s\n",
            timing_now(), static_cast<double>(now - last) / 1e9, wsum, g.win[0], g.win[1], g.win[2], g.win[3], g.win[4], g.win[5], g.win[6], g.win[7], top(g.win_label).c_str(),
            asum, g.all[0], g.all[1], g.all[2], g.all[3], g.all[4], g.all[5], g.all[6], g.all[7], top(g.all_label).c_str());
    for (auto& w: g.win) w = 0;
    g.win_label.clear();
}
#endif
// a bound's test, passed through: counted when it fires (normal); `fired` is the test that ends the wait
static inline bool gu450_fire([[maybe_unused]] char which, bool fired, [[maybe_unused]] uint64_t label) {
#ifndef BC5_LEAN
    if (fired) gu450_note(which, label);
#endif
    return fired;
}
// the "still inside the bound" form: counted when it is false
static inline bool gu450_left(char which, bool inside, uint64_t label) {
    gu450_fire(which, !inside, label);
    return inside;
}
// exp 0448 (tag fh448): see mkr448f.py.'''))

# the bounds, each wrapped where it fires
rep("SoftCp::now_ns() - th >= 2'000'000'000ull", "gu450_fire('p', SoftCp::now_ns() - th >= 2'000'000'000ull, static_cast<uint64_t>(queue))")
rep("label)) && SoftCp::now_ns() - t0 >= 2'000'000ull)", "label)) && gu450_fire('f', SoftCp::now_ns() - t0 >= 2'000'000ull, label))", 2)
rep("|| SoftCp::now_ns() - tw < 100'000'000ull)) // exp 0448 (tags fl448, ep448, nb448)",
    "|| gu450_left('e', SoftCp::now_ns() - tw < 100'000'000ull, static_cast<uint64_t>(ew_idx)))) // exp 0448 (tags fl448, ep448, nb448); exp 0450 (tag gu450)")
rep("} else if (SoftCp::now_ns() - t2 >= 8'000'000ull) { res = 4; break; }", "} else if (gu450_fire('w', SoftCp::now_ns() - t2 >= 8'000'000ull, label)) { res = 4; break; }")
rep("} else if (SoftCp::now_ns() - t1 >= 8'000'000ull) break;", "} else if (gu450_fire('w', SoftCp::now_ns() - t1 >= 8'000'000ull, label)) break;")
rep("} else if (SoftCp::now_ns() - t0 >= limit) break;", "} else if (gu450_fire('s', SoftCp::now_ns() - t0 >= limit, label)) break;")
rep("} else if (SoftCp::now_ns() - t1 >= limit) break;", "} else if (gu450_fire('s', SoftCp::now_ns() - t1 >= limit, label)) break;")
rep("\t\t\t\t\t\tif (broken) {\n", "\t\t\t\t\t\tif (gu450_fire('c', broken, label)) { // exp 0450 (tag gu450): the cycle break counted\n")
rep("SoftCp::now_ns() - tw < fl_bound))", "gu450_left('l', SoftCp::now_ns() - tw < fl_bound, label)))")
rep("nb448_hold(t0, \"waitIdle: the completion queues\", 0)) && SoftCp::now_ns() - t0 >= 2'000'000'000ull)",
    "nb448_hold(t0, \"waitIdle: the completion queues\", 0)) && Direct::gu450_fire('i', SoftCp::now_ns() - t0 >= 2'000'000'000ull, 0))")
rep(T(r'''    ng438_tick(); // exp 0438 (ng438): its 60-s line while BC5_0438_INFLIGHT_NG=1
'''), T(r'''    ng438_tick(); // exp 0438 (ng438): its 60-s line while BC5_0438_INFLIGHT_NG=1
    gu450_tick(); // exp 0450 (tag gu450): its 10-s line
'''))

# ---- rd450 and ac450, after xp448's namespace
rep('} // namespace xp448\n', T(r'''} // namespace xp448

// exp 0450 (tag rd450): see mkr450.py. The ring order of F385/F386 (exp 0129's CS dependency), with the stand-off guard.
namespace rd450 {
static int mode() { // 0 off, 1 dcb (the jobs that dispatch), 2 all
    static const int v = [] {
        const char* e = std::getenv("BC5_0450_RING_DEPS");
        const int   m = e == nullptr || e[0] == 0 ? 1 : (std::strcmp(e, "0") == 0 ? 0 : (std::strcmp(e, "all") == 0 ? 2 : 1));
        std::fprintf(stderr, "[bc5] exp 0450 (tag rd450): BC5_0450_RING_DEPS=%s (%s)\n", m == 0 ? "0" : (m == 2 ? "all" : "dcb"),
                     m == 0 ? "off: the rings run side by side"
                            : (m == 2 ? "every GFX-ring job starts after every compute ring's last job, unless that ring holds a wait on a label it writes"
                                      : "a GFX-ring job that dispatches starts after every compute ring's last job, unless that ring holds a wait on a label it writes"));
        return m;
    }();
    return v;
}
struct Reg {
    std::mutex                                   m;
    std::multimap<int, std::vector<uint64_t>>    in; // compute ring -> the kept-wait labels of a job inside its submit_now
#ifndef BC5_LEAN
    std::atomic<uint64_t> given {0}, free {0}, skip_in {0}, skip_flight {0}, deps {0}, last_ns {0};
#endif
};
static Reg& reg() {
    static Reg r;
    return r;
}
// the labels of a buffer's GPU waits on memory (WAIT_REG_MEM / WAIT_REG_MEM64, memory space), as ho430::job_submitted reads them
static std::vector<uint64_t> waits_of(const uint32_t* ib, uint32_t n) {
    std::vector<uint64_t> out;
    for (uint32_t q = 0; q < n;) {
        const uint32_t h = ib[q], len = ho430::pkt_len(h);
        if (q + len > n) break;
        const uint32_t op = (h >> 8u) & 0xffu;
        if ((h >> 30u) == 3 && (op == 0x3c || op == 0x93) && len >= 4 && ((ib[q + 1] >> 4u) & 1u) != 0)
            out.push_back((static_cast<uint64_t>(ib[q + 2]) & ~3ull) | (static_cast<uint64_t>(ib[q + 3] & 0xffffu) << 32u));
        q += len;
    }
    return out;
}
// the labels a buffer writes, as ho430::at_wait's cycle check reads them (RELEASE_MEM, WRITE_DATA, EVENT_WRITE_EOP)
static std::vector<uint64_t> writes_of(const uint32_t* ib, uint32_t n) {
    std::vector<uint64_t> out;
    for (uint32_t q = 0; q < n;) {
        const uint32_t h = ib[q], len = ho430::pkt_len(h);
        if (q + len > n) break;
        const uint32_t op = (h >> 8u) & 0xffu;
        if ((h >> 30u) == 3 && ((op == 0x49 && len >= 6) || (op == 0x37 && len >= 4) || (op == 0x47 && len >= 4))) {
            const uint32_t lo = op == 0x49 ? 3 : 2;
            out.push_back((static_cast<uint64_t>(ib[q + lo]) & ~3ull) | (static_cast<uint64_t>(ib[q + lo + 1] & 0xffffu) << 32u));
        }
        q += len;
    }
    return out;
}
// DISPATCH_DIRECT 0x15, DISPATCH_INDIRECT 0x16, or an INDIRECT_BUFFER 0x3f / 0x33 (it may hold one): F386's "dispatching dcb"
static bool dispatches(const uint32_t* ib, uint32_t n) {
    for (uint32_t q = 0; q < n;) {
        const uint32_t h = ib[q], len = ho430::pkt_len(h);
        if (q + len > n) break;
        const uint32_t op = (h >> 8u) & 0xffu;
        if ((h >> 30u) == 3 && (op == 0x15 || op == 0x16 || op == 0x3f || op == 0x33)) return true;
        q += len;
    }
    return false;
}
static bool meets(const std::vector<uint64_t>& a, const std::vector<uint64_t>& b, uint64_t* which) {
    for (const uint64_t x: a)
        if (std::find(b.begin(), b.end(), x) != b.end()) {
            *which = x;
            return true;
        }
    return false;
}
// a compute-ring job's kept waits, known from before its kernel call until its submit_now returns (ho430 has them after)
class Inflight {
public:
    Inflight(const uint32_t* ib, uint32_t n, int ring) {
        if (mode() == 0 || ring == bc5::direct::kGfxRing || ring < 0) return;
        std::vector<uint64_t> w = waits_of(ib, n);
        if (w.empty()) return;
        std::lock_guard lk(reg().m);
        it_  = reg().in.emplace(ring, std::move(w));
        has_ = true;
    }
    ~Inflight() {
        if (!has_) return;
        std::lock_guard lk(reg().m);
        reg().in.erase(it_);
    }
    Inflight(const Inflight&)            = delete;
    Inflight& operator=(const Inflight&) = delete;

private:
    std::multimap<int, std::vector<uint64_t>>::iterator it_;
    bool                                                has_ = false;
};
#ifndef BC5_LEAN
static void tick() {
    Reg&           r    = reg();
    const uint64_t now  = SoftCp::now_ns();
    uint64_t       last = r.last_ns.load();
    if (last == 0) {
        r.last_ns.compare_exchange_strong(last, now);
        return;
    }
    if (now - last < 10'000'000'000ull || !r.last_ns.compare_exchange_strong(last, now)) return;
    journal("rd450 (exp 0450): t %.1f s: GFX-ring jobs ordered %" PRIu64 " (%" PRIu64 " dependencies), draw-only left free %" PRIu64 "; rings skipped by the guard: a job inside its submit %" PRIu64 ", a job in flight %" PRIu64 "\n",
            timing_now(), r.given.load(), r.deps.load(), r.free.load(), r.skip_in.load(), r.skip_flight.load());
}
#endif
// before a GFX-ring job's submit (and its -EFAULT retry): its dependencies, consumed by that submit
static void arm(const uint32_t* ib, uint32_t n, const char* kind, int qring) {
    if (mode() == 0 || qring != bc5::direct::kGfxRing || !g_dev || ib == nullptr) return;
    Reg& r = reg();
#ifndef BC5_LEAN
    tick();
#endif
    if (mode() == 1) {
        const bool acb = kind != nullptr && std::strncmp(kind, "acb", 3) == 0;
        const bool dcb = kind != nullptr && std::strncmp(kind, "dcb", 3) == 0;
        if (!acb && !dcb) return;
        if (dcb && !dispatches(ib, n)) {
#ifndef BC5_LEAN
            r.free++;
#endif
            return;
        }
    }
    const std::vector<uint64_t> writes = writes_of(ib, n);
    uint32_t                    skip   = 0;
    [[maybe_unused]] uint64_t   why[bc5::direct::kComputeRings] {};
    [[maybe_unused]] bool       flight[bc5::direct::kComputeRings] {};
    if (!writes.empty()) {
        {
            std::lock_guard lk(r.m);
            for (const auto& [ring, w]: r.in)
                if (ring >= 0 && ring < bc5::direct::kComputeRings && (skip & (1u << ring)) == 0 && meets(w, writes, &why[ring])) skip |= 1u << ring;
        }
        ho430::Store&   hs = ho430::st();
        std::lock_guard lk(hs.m);
        for (const auto& [job, labels]: hs.job_waits) {
            const int ring = job.first;
            if (ring >= 0 && ring < bc5::direct::kComputeRings && (skip & (1u << ring)) == 0 && meets(labels, writes, &why[ring])) {
                skip |= 1u << ring;
                flight[ring] = true;
            }
        }
    }
    static_assert(bc5::direct::kComputeRings <= 32, "rd450's skip mask");
    uint32_t added = 0;
    for (int k = 0; k < bc5::direct::kComputeRings; k++) {
        const uint64_t seq = g_dev->last_submitted(k);
        if (seq == 0) continue;
        if ((skip & (1u << k)) != 0) {
#ifndef BC5_LEAN
            const uint64_t i = flight[k] ? r.skip_flight++ : r.skip_in++;
            if (i < 64 || (i & 0xfffu) == 0)
                journal("rd450 (exp 0450): %s %u dwords: no dependency on compute ring %d (its job %" PRIu64 " or one before it waits on 0x%" PRIx64 ", which this job writes; %s)\n", kind != nullptr ? kind : "?", n, k, seq,
                        why[k], flight[k] ? "in flight" : "inside its submit");
            xp448_trace(8, why[k], static_cast<uint64_t>(k), kind != nullptr ? kind : "?", 0);
#endif
            continue;
        }
        bc5::direct::Device::add_next_submit_dependency(k, seq);
        added++;
    }
#ifndef BC5_LEAN
    r.given++;
    r.deps += added;
#else
    (void)added;
#endif
}
} // namespace rd450

// exp 0450 (tag ac450): see mkr450.py. BC5_0450_ARGS_COPY=1 (normal only, off): what the CP read as a compute-form
// DISPATCH_INDIRECT's grid, copied into the code area right before the dispatch, against the grid at submit.
#ifndef BC5_LEAN
namespace ac450 {
constexpr uint64_t kOff  = 0x780000; // +7.5 MiB: dc439 uses +7 MiB and +7 MiB + 256, exp 0137/0141 the start and +4 MiB
constexpr uint32_t kRecs = 16384;    // 32 bytes each: tag, the CP's x y z (dwords 0..3); the rest unused
struct Info {
    uint64_t a = 0, sub = 0;
    uint32_t tag = 0, host[3] {};
    int      ring = 0;
    bool     open = false;
};
struct St {
    std::mutex        m;
    std::vector<Info> info = std::vector<Info>(kRecs);
    uint64_t          next = 0, checked = 0, copies = 0, seen = 0, same = 0, differ = 0, junk = 0, lost = 0, last_ns = 0;
};
static St& st() {
    static St s;
    return s;
}
static bool on() {
    static const bool v = [] {
        const char* e = std::getenv("BC5_0450_ARGS_COPY");
        const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0450 (tag ac450): BC5_0450_ARGS_COPY=%d (1: the grid a compute-form DISPATCH_INDIRECT's CP reads is copied and compared)\n", b ? 1 : 0);
        return b;
    }();
    return v;
}
static bool insane(const uint32_t* v) { // the walk's too_many_groups (exp 0038)
    return v[0] > 65536u * 64u || v[1] > 65536u * 64u || v[2] > 65536u * 64u || static_cast<uint64_t>(v[0]) * v[1] > 65536ull * 64ull ||
           static_cast<uint64_t>(v[0]) * v[1] * v[2] > 65536ull * 64ull;
}
static volatile uint32_t* rec(uint32_t idx) {
    auto* code = static_cast<volatile uint32_t*>(g_dev ? g_dev->code_area() : nullptr);
    return code == nullptr ? nullptr : code + (kOff / 4) + static_cast<size_t>(idx) * 8;
}
// under st().m: the records whose tag landed since the last look
static void scan_locked(St& s) {
    while (s.checked < s.next) {
        Info& i = s.info[s.checked % kRecs];
        if (!i.open) {
            s.checked++;
            continue;
        }
        volatile uint32_t* r = rec(static_cast<uint32_t>(s.checked % kRecs));
        if (r == nullptr) return;
        if (r[0] != i.tag) {
            if (s.next - s.checked < kRecs / 2) return; // not reached yet
            s.lost++;                                   // never reached (a dropped job, or far behind)
            i.open = false;
            s.checked++;
            continue;
        }
        const uint32_t g[3] = {r[1], r[2], r[3]};
        s.seen++;
        const bool bad = insane(g), diff = g[0] != i.host[0] || g[1] != i.host[1] || g[2] != i.host[2];
        (diff ? s.differ : s.same)++;
        if (bad) s.junk++;
        if ((bad || diff) && (s.differ + s.junk < 64 || bad))
            journal("ac450 (exp 0450): submission %" PRIu64 " ring %d: DISPATCH_INDIRECT at 0x%" PRIx64 ": the CP read %u %u %u, at submit %u %u %u%s\n", i.sub, i.ring, i.a, g[0], g[1], g[2], i.host[0], i.host[1],
                    i.host[2], bad ? ": A JUNK GRID (over the walk's limit)" : "");
        i.open = false;
        s.checked++;
    }
}
// in mec_expand_ib's rebuild, before the dispatch at q: the copies; a slot per dispatch, kept over the rebuild's attempts
static void copy(std::vector<uint32_t>& out, uint64_t a, uint32_t q, std::vector<std::pair<uint32_t, uint32_t>>& slots, uint64_t sub, int ring) {
    uint32_t idx = ~0u, tag = 0;
    for (const auto& [at, k]: slots)
        if (at == q) idx = k;
    St& s = st();
    {
        std::lock_guard lk(s.m);
        if (idx == ~0u) {
            if (rec(0) == nullptr) return;
            scan_locked(s);
            idx     = static_cast<uint32_t>(s.next % kRecs);
            Info& i = s.info[idx];
            if (i.open) s.lost++;
            s.next++;
            i      = Info {};
            i.a    = a;
            i.sub  = sub;
            i.ring = ring;
            i.tag  = static_cast<uint32_t>(s.next) | 1u; // never 0
            i.open = true;
            const auto* t = reinterpret_cast<const volatile uint32_t*>(a); // the walk found the 12 bytes mapped
            for (int k = 0; k < 3; k++) i.host[k] = t[k];
            volatile uint32_t* r = rec(idx);
            r[0]                 = 0;
            s.copies++;
            slots.emplace_back(q, idx);
            const uint64_t now = SoftCp::now_ns();
            if (s.last_ns == 0) s.last_ns = now;
            if (now - s.last_ns >= 10'000'000'000ull) {
                s.last_ns = now;
                journal("ac450 (exp 0450): t %.1f s: grids copied %" PRIu64 ", seen %" PRIu64 ": as at submit %" PRIu64 ", different %" PRIu64 ", junk %" PRIu64 "; never reached %" PRIu64 "\n", timing_now(), s.copies, s.seen, s.same,
                        s.differ, s.junk, s.lost);
            }
        }
        tag = s.info[idx].tag;
    }
    const uint64_t r = bc5::direct::Device::kCodeVa + kOff + static_cast<uint64_t>(idx) * 32;
    for (uint32_t k = 0; k < 3; k++) {
        const uint64_t from = a + 4u * k, to = r + 4u + 4u * k;
        // COPY_DATA: SRC_SEL 2 (memory through TC L2), DST_SEL 5 (memory), WR_CONFIRM
        out.insert(out.end(), {0xC0044000u, 0x00100502u, static_cast<uint32_t>(from), static_cast<uint32_t>(from >> 32u) & 0xffffu, static_cast<uint32_t>(to), static_cast<uint32_t>(to >> 32u) & 0xffffu});
    }
    // WRITE_DATA: DST_SEL 5 (memory), WR_CONFIRM; the tag says the three copies went
    out.insert(out.end(), {0xC0033700u, 0x00100500u, static_cast<uint32_t>(r), static_cast<uint32_t>(r >> 32u) & 0xffffu, tag});
}
// at a fault record: the records the CP reached and not yet looked at, and the open ones (the hung job's are among them)
static void dump(const char* why) {
    if (!on()) return;
    St&             s = st();
    std::lock_guard lk(s.m);
    scan_locked(s);
    journal("ac450 (exp 0450): at %s: %" PRIu64 " grids copied, %" PRIu64 " different, %" PRIu64 " junk; the open records, oldest first:\n", why, s.copies, s.differ, s.junk);
    uint32_t shown = 0;
    for (uint64_t k = s.checked; k < s.next && shown < 64; k++) {
        const Info& i = s.info[k % kRecs];
        if (!i.open) continue;
        volatile uint32_t* r = rec(static_cast<uint32_t>(k % kRecs));
        if (r == nullptr) break;
        const bool reached = r[0] == i.tag;
        journal("ac450:   submission %" PRIu64 " ring %d at 0x%" PRIx64 ": at submit %u %u %u; %s %u %u %u\n", i.sub, i.ring, i.a, i.host[0], i.host[1], i.host[2], reached ? "the CP read" : "not reached; record holds",
                r[1], r[2], r[3]);
        shown++;
    }
}
} // namespace ac450
#endif
'''))

# the slot trace names rd450's event
rep('e.src == 6 ? "held 0 at its writer\'s submission: preset to 1" : "preset undone (its release did not run)"',
    'e.src == 6 ? "held 0 at its writer\'s submission: preset to 1" : (e.src == 7 ? "preset undone (its release did not run)" : "rd450: a GFX job\'s ring-order dependency skipped (a compute ring waits on this label, which the job writes)")')

# ---- submit_now: rd450 before the submit and its retry
rep(T(r'''    dc439_track(sub_ib, sub_n, opt, qring); // exp 0439 (tag dc439): before the job, under the device lock
'''), T(r'''    const rd450::Inflight rd450_in(ib, num_dwords, qring); // exp 0450 (tag rd450): a compute job's kept waits, seen by the guard until this submit returns
    rd450::arm(ib, num_dwords, kind, qring);                 // exp 0450 (tag rd450): a GFX-ring job that dispatches starts after the compute rings' last jobs
    dc439_track(sub_ib, sub_n, opt, qring); // exp 0439 (tag dc439): before the job, under the device lock
'''))
rep(T(r'''        retried = true;
        r       = g_dev->submit('''), T(r'''        retried = true;
        rd450::arm(ib, num_dwords, kind, qring); // exp 0450 (tag rd450): the retry keeps the order
        r       = g_dev->submit('''))

# ---- ac450 in the walk and the mec rebuild
rep(T(r'''    std::vector<uint32_t> mec_positions;         // offsets of its compute-form DISPATCH_INDIRECT
'''), T(r'''    std::vector<uint32_t> mec_positions;         // offsets of its compute-form DISPATCH_INDIRECT
    bool                  ac450_any = false;     // exp 0450 (tag ac450): a compute-form DISPATCH_INDIRECT to copy the grid of
#ifndef BC5_LEAN
    std::vector<std::pair<uint32_t, uint32_t>> ac450_slots; // exp 0450 (tag ac450): (offset, record) over the rebuild's attempts
#endif
'''))
rep(T(r'''                if (mec && qring == bc5::direct::kGfxRing) {
                    mec_hi[ib[q + 2] & 0xffffu]++;'''), T(r'''#ifndef BC5_LEAN
                if (mec && ac450::on()) ac450_any = true; // exp 0450 (tag ac450)
#endif
                if (mec && qring == bc5::direct::kGfxRing) {
                    mec_hi[ib[q + 2] & 0xffffu]++;'''))
rep('\t\tif (!mec_hi.empty() && mec_on) mec_expand_ib = true;\n',
    '\t\tif ((!mec_hi.empty() && mec_on) || ac450_any) mec_expand_ib = true; // exp 0450 (tag ac450): also to lay in the grid copies\n')
rep(T(r'''                    const uint64_t a    = (ib[q + 1] & ~3ull) | (static_cast<uint64_t>(ib[q + 2] & 0xffffu) << 32u);
                    const uint64_t base = a & ~0xfffull;
'''), T(r'''                    const uint64_t a    = (ib[q + 1] & ~3ull) | (static_cast<uint64_t>(ib[q + 2] & 0xffffu) << 32u);
#ifndef BC5_LEAN
                    if (ac450::on()) ac450::copy(mec_ib, a, q, ac450_slots, n, qring); // exp 0450 (tag ac450): the grid, as the CP is about to read it
                    if (qring != bc5::direct::kGfxRing) { // exp 0450 (tag ac450): the compute ring keeps the compute form
                        old_to_new[q] = static_cast<uint32_t>(mec_ib.size());
                        mec_ib.insert(mec_ib.end(), ib + q, ib + q + len);
                        q += len;
                        continue;
                    }
#endif
                    const uint64_t base = a & ~0xfffull;
'''))
rep(T(r'''            fr412_record_and_exit(r.fault_addr, static_cast<uint32_t>(r.fault_status), r.timed_out, r.rc); // exp 0412 (tag fr412)
'''), T(r'''#ifndef BC5_LEAN
            ac450::dump("a fault record"); // exp 0450 (tag ac450)
#endif
            fr412_record_and_exit(r.fault_addr, static_cast<uint32_t>(r.fault_status), r.timed_out, r.rc); // exp 0412 (tag fr412)
'''))

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr450: bc5LleAgc.cpp', hashlib.md5(out).hexdigest()[:8])
