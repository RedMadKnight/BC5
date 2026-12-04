#!/usr/bin/env python3
# bake 0448f kitS8 (tag wf450c; exp 0450), on the kitS7 unit 1541d432 (mkr450g.py). kitS7's first-title lean run
# za-SW1-153116 timed out at 180.5 s (record 20261204-153421): only compute rings 1.1.0 and 1.2.0 timed out, their
# queues polling WAIT_REG_MEM64 in the title's VM, no GFX timeout, no page fault, at the memory wall (MemAvailable
# 484 MiB). The A/B with BC5_0450_WRITER_FIRST=0 ran 4/4 clean with the same multi-second GPU-idle stalls (F941).
# Reading: a writer-first hold kept a dcb (and the call's jobs behind F951's submit gate) away from the GPU while
# compute jobs already on the GPU waited on labels those write; a host stall stretched the hold past the kernel's
# 10 s. Without the hold the dcb is on the GPU and a host stall only freezes frames.
# The rule (same word BC5_0450_WRITER_FIRST, lean too): a hold must never be what a job on the GPU waits for.
# - Every submitted job's kept waits (FilterOptions::keep_wait_offsets, read as packets in the submitted buffer) are
#   recorded with its seq and ring, under g_plw_mutex; the completion's forget_label_writes drops them.
# - Before a hold, and at every poll of it: the labels the held dcb writes (its root and every chained or called
#   piece, bc5::cw439::each_piece) and the labels of this call's jobs still behind the submit gate (submitted by this
#   thread under the open ticket) are matched against the recorded kept waits that are still unmet. A match: no hold,
#   or the hold ends at once (old order), release 6.
# - No time bound. Normal only: a journal line per refusal or release by this rule (the first 32, every 4096th).
#   mkr450h.py <unit 1541d432> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '1541d432', 'not the kitS7 unit 1541d432 (mkr450g.py)'
s = raw.decode('utf-8', 'surrogateescape')
assert 'wf450c' not in s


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


# ---- E1: the record of kept waits of jobs in flight, next to g_plw (same mutex)
rep('static std::vector<PendingLabelWrite>      g_plw;\n',
    'static std::vector<PendingLabelWrite>      g_plw;\n' + T('''struct Wf450Kept { // exp 0450 (tag wf450c): a kept (GPU-served) wait of a submitted job, until the job completes
    uint64_t label = 0, seq = 0;
    int      ring  = 0;
    uint32_t pkt[8] = {};
    bool     is64   = false;
};
static std::vector<Wf450Kept> g_wf450_kept; // exp 0450 (tag wf450c): under g_plw_mutex
'''))

# ---- E2: the completion drops a job's kept waits with its label writes
rep('\tho430::job_done(seq, ring, all); // exp 0430 (tag ho430)\n',
    '\tho430::job_done(seq, ring, all); // exp 0430 (tag ho430)\n'
    '\tif (all) g_wf450_kept.clear(); // exp 0450 (tag wf450c)\n'
    '\telse g_wf450_kept.erase(std::remove_if(g_wf450_kept.begin(), g_wf450_kept.end(), [seq, ring](const Wf450Kept& k) { return k.seq == seq && k.ring == ring; }), g_wf450_kept.end());\n')

# ---- E5: the hold, replaced; the new helpers before it
a0 = "// At a dcb's wait that xq439 would keep for the GPU: hold the dcb until its writer is ahead (see mkr450f.py).\n"
a1 = "#ifndef BC5_LEAN\n// The catcher: a dcb's kept wait"
i = s.index(a0)
j = s.index(a1, i)
assert s.count(a0) == 1 and s.count(a1) == 1
new_hold = T(r'''// exp 0450 (tag wf450c): see mkr450h.py. A hold must never be what a job on the GPU waits for.
static thread_local std::vector<Wf450Kept>                   t_kept_now;         // this submit's kept waits, before its seq is known
static thread_local std::vector<std::pair<uint64_t, int>>    t_gated;            // (seq, ring) of this call's jobs behind the gate
static thread_local uint64_t                                 t_gated_ticket = 0; // the call's ticket they were submitted under
static std::atomic<uint64_t>                                 g_refused {0}, g_c_lines {0};
static bool write_label(const uint32_t* p, uint32_t len, uint64_t* out) { // the label a packet writes, as submit_split's `written`
    const uint32_t h = p[0], op = (h >> 8u) & 0xffu;
    if ((h >> 30u) != 3u) return false;
    const uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;
    if (op == 0x37 && len >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) *out = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
    else if (op == 0x49 && len >= 6) *out = (p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u);
    else if ((op == 0x47 || op == 0x1e) && len >= 4) *out = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
    else return false;
    return true;
}
static void scan_writes(const uint32_t* p, uint32_t n, std::vector<uint64_t>& w) {
    for (uint32_t i = 0; i < n;) {
        const uint32_t h = p[i], type = h >> 30u;
        uint32_t       len = 1;
        if (type == 3 || type == 0) {
            const uint32_t c = (h >> 16u) & 0x3fffu;
            len = c == 0x3fffu ? 1 : c + 2;
        }
        if (i + len > n) break;
        uint64_t l = 0;
        if (write_label(p + i, len, &l)) w.push_back(l);
        i += len;
    }
}
// the labels the held dcb writes: its root and every chained or called piece
static std::vector<uint64_t> dcb_writes(const uint32_t* ib, uint32_t n) {
    std::vector<uint64_t> w;
    if (ib == nullptr || n == 0 || !g_dev) return w;
    scan_writes(ib, n, w);
    const auto mp = g_dev->sorted_mappings();
    if (mp != nullptr)
        bc5::cw439::each_piece(ib, n, [&mp](uint64_t a, uint64_t b) { return covered_sorted(*mp, a, b); },
                               [&w](const uint32_t* src, uint32_t pn, const std::vector<uint32_t>&) { scan_writes(src, pn, w); });
    return w;
}
// submit_now, once its kept waits are known (both builds)
static void collect_kept(const uint32_t* ib, uint32_t n, const std::vector<uint32_t>& offs) {
    t_kept_now.clear();
    if (!on() || ib == nullptr) return;
    for (const uint32_t o: offs) {
        if (o >= n) continue;
        const uint32_t* p = ib + o;
        const uint32_t  h = p[0], op = (h >> 8u) & 0xffu;
        if ((h >> 30u) != 3u || (op != 0x3c && op != 0x93)) continue;
        const uint32_t len = ((h >> 16u) & 0x3fffu) + 2;
        if (len < 7 || o + len > n || ((p[1] >> 4u) & 1u) == 0) continue; // a memory wait only
        Wf450Kept k;
        k.label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
        k.is64  = op == 0x93;
        for (uint32_t d = 0; d < 8 && d < len; d++) k.pkt[d] = p[d];
        t_kept_now.push_back(k);
    }
}
// submit_now, after the kernel took the job (both builds): its kept waits recorded; a job of an open call noted as gated
static void inflight(uint64_t seq, int ring) {
    if (!on()) return;
    if (sg448_on() && g_sg448_mapped.load()) {
        ChainSlot*     c = t_sg448_from != nullptr ? t_sg448_from : &g_chain_tl;
        const uint64_t t = c->sg448_t.load();
        if (t != 0) {
            if (t != t_gated_ticket) {
                t_gated.clear();
                t_gated_ticket = t;
            }
            t_gated.emplace_back(seq, ring);
        }
    }
    if (t_kept_now.empty()) return;
    std::lock_guard lk(g_plw_mutex);
    for (Wf450Kept& k: t_kept_now) {
        k.seq  = seq;
        k.ring = ring;
        g_wf450_kept.push_back(k);
    }
    t_kept_now.clear();
    if (g_wf450_kept.size() > 8192) g_wf450_kept.erase(g_wf450_kept.begin(), g_wf450_kept.begin() + 4096);
}
// a job on the GPU waits (kept, unmet) on a label the held dcb or this call's gated jobs write; *who: that job's seq
static bool gpu_waits_on_us(const std::vector<uint64_t>& mine, uint64_t* lab, uint64_t* who) {
    const uint64_t ticket = g_chain_tl.sg448_t.load();
    if (ticket != t_gated_ticket) t_gated.clear();
    const auto mp = g_dev ? g_dev->sorted_mappings() : nullptr;
    std::lock_guard lk(g_plw_mutex);
    if (g_wf450_kept.empty()) return false;
    std::vector<uint64_t> w = mine;
    if (!t_gated.empty()) {
        for (const auto& pw: g_plw) {
            if ((pw.seq & kR438Early) == 0 && std::find(t_gated.begin(), t_gated.end(), std::make_pair(pw.seq, pw.ring)) != t_gated.end()) w.push_back(pw.label);
        }
    }
    for (const Wf450Kept& k: g_wf450_kept) {
        if (std::find(w.begin(), w.end(), k.label) == w.end()) continue;
        if (mp == nullptr || !covered_sorted(*mp, k.label & ~7ull, 8)) continue;
        if (wait_satisfied(k.pkt, k.is64)) continue;
        *lab = k.label;
        *who = k.seq;
        return true;
    }
    return false;
}
[[maybe_unused]] static void c_line(const char* what, uint64_t label, uint64_t lab, uint64_t who) {
#ifndef BC5_LEAN
    const uint64_t k = ++g_c_lines;
    if (k <= 32 || (k & 0xfffu) == 0)
        journal("wf450c (exp 0450): dcb %s at its wait on 0x%" PRIx64 ": job #%" PRIu64 " on the GPU waits on 0x%" PRIx64 ", which this dcb or its call's gated jobs write (%" PRIu64 " refused so far)\n",
                what, label, who, lab, g_refused.load());
#else
    (void)what, (void)label, (void)lab, (void)who;
#endif
}
// At a dcb's wait that xq439 would keep for the GPU: hold the dcb until its writer is ahead (see mkr450f.py, mkr450h.py).
static void hold(const char* kind, uint64_t label, const uint32_t* p, bool is64, int ring, const std::vector<uint64_t>& written, const uint32_t* ib, uint32_t num_dwords) {
    if (!on() || kind == nullptr || std::strcmp(kind, "dcb") != 0) return;
    if (!p443_pinned() || !xq_gfx_on() || !xq_label_ok(label)) return; // only a wait xq_keeps would keep
    if (wait_satisfied(p, is64) || ring_will_satisfy(p, is64, ring, true)) return;
    const std::vector<uint64_t> mine = dcb_writes(ib, num_dwords); // exp 0450 (tag wf450c)
    uint64_t                    lab = 0, who = 0;
    if (gpu_waits_on_us(mine, &lab, &who)) { // exp 0450 (tag wf450c): no hold; the old order
        g_refused++;
        c_line("not held", label, lab, who);
        return;
    }
    chain_flush(1); // ADR 0010: the thread's held chain goes first; exp 0450 (tag wf450b): the submit gate stays closed (F951)
    const uint64_t t0 = SoftCp::now_ns(), pass0 = g_wf450_pass.load();
    int            why = 0;
    for (;;) {
        if (wait_satisfied(p, is64)) { why = 1; break; }
        if (ring_will_satisfy(p, is64, ring, true)) { why = 2; break; }
        const uint64_t blocked = g_unready_label.load();
        if (blocked != 0 && std::find(written.begin(), written.end(), blocked) != written.end()) { why = 3; break; }
        if (g_pl_exit.load() || (g_dev && g_dev->wedged())) { why = 4; break; }
        if (g_wf450_pass.load() - pass0 >= 2 && !early_writer(label)) { why = 5; break; }
        if (gpu_waits_on_us(mine, &lab, &who)) { why = 6; break; } // exp 0450 (tag wf450c)
        std::unique_lock lk(g_plw_mutex);
        g_plw_cv.wait_for(lk, std::chrono::microseconds(200)); // the poll period; woken when a job registers its writes
    }
    if (why == 6) c_line("released", label, lab, who);
    const uint64_t d = SoftCp::now_ns() - t0;
    const uint64_t k = ++g_held;
    g_why[why]++;
    g_held_ns += d;
    for (uint64_t m = g_held_max_ns.load(); d > m && !g_held_max_ns.compare_exchange_weak(m, d);) {
    }
#ifndef BC5_LEAN
    if (k <= 32 || (k & 0xfffu) == 0)
        journal("wf450 (exp 0450): dcb held %.3f ms at its wait on 0x%" PRIx64 ": released by %s (%" PRIu64 " held so far: met %" PRIu64 ", writer %" PRIu64 ", cycle %" PRIu64 ", exit %" PRIu64 ", no writer %" PRIu64 ", a GPU waiter %" PRIu64 "; longest %.3f ms)\n",
                static_cast<double>(d) / 1e6, label, kWhy[why], k, g_why[1].load(), g_why[2].load(), g_why[3].load(), g_why[4].load(), g_why[5].load(), g_why[6].load(), static_cast<double>(g_held_max_ns.load()) / 1e6);
#else
    (void)k;
#endif
}
''')
s = s[:i] + new_hold + s[j:]

# the release counters and names grow to 7
rep('static std::atomic<uint64_t> g_held {0}, g_why[6] {}, g_held_ns {0}, g_held_max_ns {0};\n',
    'static std::atomic<uint64_t> g_held {0}, g_why[7] {}, g_held_ns {0}, g_held_max_ns {0};\n')
rep('[[maybe_unused]] static const char* const kWhy[6] = {"", "the label met", "its writer submitted", "a cycle with bc5-ring (old order)", "the exit or a wedged device", "no writer handed over (old order)"};\n',
    '[[maybe_unused]] static const char* const kWhy[7] = {"", "the label met", "its writer submitted", "a cycle with bc5-ring (old order)", "the exit or a wedged device", "no writer handed over (old order)", "a job on the GPU waits on it (old order)"};\n')

# ---- the call site passes the buffer
rep('\t\t\t\t\twf450::hold(kind, label, p, op == 0x93, job_ring(kind), written); // exp 0450 (tag wf450): the writer first\n',
    '\t\t\t\t\twf450::hold(kind, label, p, op == 0x93, job_ring(kind), written, ib, num_dwords); // exp 0450 (tag wf450, wf450c): the writer first\n')

# ---- E3: submit_now collects its kept waits
rep('\t// Indirect draws and dispatches (runs 53',
    '\twf450::collect_kept(ib, num_dwords, opt.keep_wait_offsets); // exp 0450 (tag wf450c)\n\t// Indirect draws and dispatches (runs 53')

# ---- E4: and records them once the kernel took the job
rep('#ifndef BC5_LEAN\n\t\twf450::after_submit(kind, num_dwords, r.seq_no); // exp 0450 (tag wf450): the catcher\n',
    '\t\twf450::inflight(r.seq_no, r.ring); // exp 0450 (tag wf450c)\n'
    '#ifndef BC5_LEAN\n\t\twf450::after_submit(kind, num_dwords, r.seq_no); // exp 0450 (tag wf450): the catcher\n')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print(sys.argv[2], hashlib.md5(out).hexdigest()[:8])
