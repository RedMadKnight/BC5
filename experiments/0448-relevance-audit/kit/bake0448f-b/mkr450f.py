#!/usr/bin/env python3
# bake 0448f kitS6 (tag wf450; exp 0450), on the kitS5 unit 0980509b (mkr450e.py). The second title's early hang
# (10-15 s), five records across kitS0-kitS5 (the newest 20261204-133706), one shape:
# - the GFX ring's head dcb stands at a `== 0` wait on a +0x038 slot label;
# - its writer is the next acb on compute ring 0, the head of its ring, with no wait of its own, never done;
# - between the dcb's submit and the acb's, the acb's own sync step adds mappings (+2 to +6);
# - the acb's CS ioctl returns at once (cs 0.45 ms) and its fence times out (2009 ms).
# Reading (L09, F948's mechanism): the page-table update for the acb's new mappings is ordered behind the dcb in flight,
# which waits for the acb. TODO(verify): which kernel dependency holds the acb (kitS6's tracepoint runs name it).
# The dcb's wait was kept for the GPU by xq439 (xq_keeps) with no writer on a ring yet (BC5_0448_XQ_WRITER is off).
# BC5_0450_WRITER_FIRST (std::getenv: lean too; on unless "0"): writer first, a run-time situation handler.
# - A dcb whose wait xq439 would keep for the GPU, unmet now, with no submitted writer of its label (ring_will_satisfy
#   without the early-writer wait), is held on the host at that wait, before any of the dcb goes to the kernel. The
#   thread's held chain goes first, as at a CPU-served wait (sg448's hold point, chain_flush).
# - It is released at the first of:
#   1. the label is met;
#   2. a submitted job writes it (its imports and mappings came first);
#   3. bc5-ring is blocked on a label this dcb writes before the wait (exp 0132's cycle; the old order);
#   4. the exit or a wedged device;
#   5. bc5-ring has made two full passes since the hold began and no taken (early-registered, r438) writer of the
#      label exists: the writer's doorbell has not been rung, so it may be this very thread's next work (the old
#      order).
# - After a release the wait goes on as before (xq_keeps). No time bound; the 200 us sleep is the poll period.
# Catcher, normal only: every dcb wait kept by xq439 and unmet at its filter is followed until met. Any later submit that
# finds more mappings than the dcb's own submit did while the wait is still unmet is journaled (the first 32 and every
# 4096th): `wf450 (exp 0450): catch ...`. Each hold's release is journaled too (`wf450 (exp 0450): dcb ... held`).
#   mkr450f.py <unit 0980509b> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '0980509b', 'not the kitS5 unit 0980509b (mkr450e.py)'
s = raw.decode('utf-8', 'surrogateescape')
assert 'wf450' not in s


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


# ---- bc5-ring's pass counter (namespace Direct, next to g_unready_label)
rep('static std::mutex            g_unready_mutex;\n',
    'static std::mutex            g_unready_mutex;\n'
    'static std::atomic<uint64_t> g_wf450_pass {0}; // exp 0450 (tag wf450): full passes of bc5-ring (the doorbell consumer)\n')
rep('\t\t\tDirect::cy448_tick(); // exp 0448 (tag cy448): only when bc5-ring idles\n\t\t}\n',
    '\t\t\tDirect::cy448_tick(); // exp 0448 (tag cy448): only when bc5-ring idles\n\t\t}\n'
    '\t\tDirect::g_wf450_pass.fetch_add(1, std::memory_order_relaxed); // exp 0450 (tag wf450): one more full pass\n')

# ---- the namespace, before submit_split (after g_plw, g_plw_cv, ring_will_satisfy, xq_keeps, chain_flush)
rep('static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n', T(r'''// exp 0450 (tag wf450): see mkr450f.py. BC5_0450_WRITER_FIRST (on unless "0", lean too).
namespace wf450 {
static bool on() {
    static const bool v = [] {
        const char* e = std::getenv("BC5_0450_WRITER_FIRST");
        const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0450 (tag wf450): BC5_0450_WRITER_FIRST=%d (%s)\n", b ? 1 : 0,
                     b ? "a dcb whose kept wait has no writer on a ring yet is held on the host until one is submitted" : "off");
        return b;
    }();
    return v;
}
static std::atomic<uint64_t> g_held {0}, g_why[6] {}, g_held_ns {0}, g_held_max_ns {0};
static bool early_writer(uint64_t label) { // a taken (r438 early-registered) writer of the label, not in the kernel yet
    std::lock_guard lk(g_plw_mutex);
    for (const auto& w: g_plw) {
        if (w.label == label && (w.seq & kR438Early) != 0) return true;
    }
    return false;
}
[[maybe_unused]] static const char* const kWhy[6] = {"", "the label met", "its writer submitted", "a cycle with bc5-ring (old order)", "the exit or a wedged device", "no writer handed over (old order)"};
// At a dcb's wait that xq439 would keep for the GPU: hold the dcb until its writer is ahead (see mkr450f.py).
static void hold(const char* kind, uint64_t label, const uint32_t* p, bool is64, int ring, const std::vector<uint64_t>& written) {
    if (!on() || kind == nullptr || std::strcmp(kind, "dcb") != 0) return;
    if (!p443_pinned() || !xq_gfx_on() || !xq_label_ok(label)) return; // only a wait xq_keeps would keep
    if (wait_satisfied(p, is64) || ring_will_satisfy(p, is64, ring, true)) return;
    sg448_hold_point(); // exp 0448 (tag sg448): the call's earlier work goes now
    chain_flush(1);     // ADR 0010: the thread's held chain goes first
    const uint64_t t0 = SoftCp::now_ns(), pass0 = g_wf450_pass.load();
    int            why = 0;
    for (;;) {
        if (wait_satisfied(p, is64)) { why = 1; break; }
        if (ring_will_satisfy(p, is64, ring, true)) { why = 2; break; }
        const uint64_t blocked = g_unready_label.load();
        if (blocked != 0 && std::find(written.begin(), written.end(), blocked) != written.end()) { why = 3; break; }
        if (g_pl_exit.load() || (g_dev && g_dev->wedged())) { why = 4; break; }
        if (g_wf450_pass.load() - pass0 >= 2 && !early_writer(label)) { why = 5; break; }
        std::unique_lock lk(g_plw_mutex);
        g_plw_cv.wait_for(lk, std::chrono::microseconds(200)); // the poll period; woken when a job registers its writes
    }
    const uint64_t d = SoftCp::now_ns() - t0;
    const uint64_t k = ++g_held;
    g_why[why]++;
    g_held_ns += d;
    for (uint64_t m = g_held_max_ns.load(); d > m && !g_held_max_ns.compare_exchange_weak(m, d);) {
    }
#ifndef BC5_LEAN
    if (k <= 32 || (k & 0xfffu) == 0)
        journal("wf450 (exp 0450): dcb held %.3f ms at its wait on 0x%" PRIx64 ": released by %s (%" PRIu64 " held so far: met %" PRIu64 ", writer %" PRIu64 ", cycle %" PRIu64 ", exit %" PRIu64 ", no writer %" PRIu64 "; longest %.3f ms)\n",
                static_cast<double>(d) / 1e6, label, kWhy[why], k, g_why[1].load(), g_why[2].load(), g_why[3].load(), g_why[4].load(), g_why[5].load(), static_cast<double>(g_held_max_ns.load()) / 1e6);
#else
    (void)k;
#endif
}
#ifndef BC5_LEAN
// The catcher: a dcb's kept wait, unmet at its filter, followed until met; a later submit with more mappings is journaled.
struct Open {
    uint64_t seq = 0, label = 0;
    uint32_t pkt[8] = {};
    bool     is64   = false;
    size_t   maps   = 0;
    uint32_t n      = 0;
};
static std::mutex                     g_open_mu;
static std::vector<Open>              g_open;
static thread_local std::vector<Open> t_kept;
static std::atomic<uint64_t>          g_catch {0};
static std::atomic<size_t>            g_open_n {0}; // g_open.size(), for the unlocked test
static void note_kept(const uint32_t* p, uint32_t len, bool is64, uint64_t label) {
    if (t_kept.size() >= 16 || len < 7 || wait_satisfied(p, is64)) return;
    Open o;
    o.label = label;
    o.is64  = is64;
    for (uint32_t k = 0; k < 8 && k < len; k++) o.pkt[k] = p[k];
    t_kept.push_back(o);
}
static void after_submit(const char* kind, uint32_t n, uint64_t seq) {
    const bool dcb = kind != nullptr && std::strcmp(kind, "dcb") == 0;
    if (!g_dev || (!dcb && g_open_n.load() == 0)) return;
    const auto   mp   = g_dev->sorted_mappings();
    const size_t maps = mp != nullptr ? mp->size() : 0;
    std::lock_guard lk(g_open_mu);
    if (dcb) {
        for (Open& o: t_kept) {
            o.seq  = seq;
            o.maps = maps;
            o.n    = n;
            g_open.push_back(o);
        }
        t_kept.clear();
    }
    for (auto it = g_open.begin(); it != g_open.end();) {
        if (mp == nullptr || !covered_sorted(*mp, it->label & ~7ull, 8) || wait_satisfied(it->pkt, it->is64)) {
            it = g_open.erase(it);
            continue;
        }
        if (it->seq != seq && maps > it->maps) {
            const uint64_t k = ++g_catch;
            if (k <= 32 || (k & 0xfffu) == 0)
                journal("wf450 (exp 0450): catch %" PRIu64 ": job #%" PRIu64 " (%s, %u dwords) went with %zu mappings, %zu more than at dcb #%" PRIu64 " (%u dwords), whose kept wait on 0x%" PRIx64 " is still unmet\n",
                        k, seq, kind != nullptr ? kind : "?", n, maps, maps - it->maps, it->seq, it->n, it->label);
            it->maps = maps;
        }
        ++it;
    }
    if (g_open.size() > 64) g_open.erase(g_open.begin(), g_open.begin() + static_cast<std::ptrdiff_t>(g_open.size() - 64));
    g_open_n.store(g_open.size());
}
#endif
} // namespace wf450
static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {
'''))

# ---- the hold at the dcb's kept wait, and the catcher's note
rep('\t\t\t\t\tif (xq_keeps(kind, label, job_ring(kind), p, op == 0x93)) { // exp 0439 (tag xq439): the console\'s CP waits here; so does the GPU\n',
    '\t\t\t\t\twf450::hold(kind, label, p, op == 0x93, job_ring(kind), written); // exp 0450 (tag wf450): the writer first\n'
    '\t\t\t\t\tif (xq_keeps(kind, label, job_ring(kind), p, op == 0x93)) { // exp 0439 (tag xq439): the console\'s CP waits here; so does the GPU\n'
    '#ifndef BC5_LEAN\n'
    '\t\t\t\t\t\tif (std::strcmp(kind, "dcb") == 0) wf450::note_kept(p, len, op == 0x93, label); // exp 0450 (tag wf450): the catcher\n'
    '#endif\n')

# ---- the catcher at every submit (normal only)
rep('\t\tregister_label_writes(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring); // experiment 0055\n',
    '#ifndef BC5_LEAN\n'
    '\t\twf450::after_submit(kind, num_dwords, r.seq_no); // exp 0450 (tag wf450): the catcher\n'
    '#endif\n'
    '\t\tregister_label_writes(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring); // experiment 0055\n')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print(sys.argv[2], hashlib.md5(out).hexdigest()[:8])
