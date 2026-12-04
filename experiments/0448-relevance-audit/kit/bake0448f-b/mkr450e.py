#!/usr/bin/env python3
# bake 0448f kitS5 (tag pg450; exp 0450), on the kitS4 unit a732714d (mkr450d.py). The second title's kitS4 run of 12-04
# (record 20261204-125436, 195.0 s): the kernel's fault is SQC (inst) at VA 0 (status 0x006012b1, F405's state). The
# timed-out acb (6629 dwords) is a chain segment:
# - dwords 0-15 are the segment's own head;
# - 16-64 are exp 0401/0424's queue-state prefix (acb_cs_prefix);
# - the title's part starts at 65.
# What goes wrong:
# - The prefix sets COMPUTE_PGM_LO/HI = 0/0 (the tracked program of guest queue 0 was 0). Its USER_DATA 0x240-0x24f
#   hold packet headers (a NOP c0001000, a RELEASE_MEM c0064900): the queue's tracker had parsed the title's stream
#   out of step.
# - The part itself starts with three zero dwords (65-67) before its first packet (a NOP at 68). A zero dword is a
#   type-0 header of register 0, so the CP walks the part out of step from there: it takes the NOP and the
#   RELEASE_MEMs as register data, and the first dispatch it reaches runs with the prefix's program 0.
# Where the zero dwords come from is not known yet: no head/rest cut ran in that run ("acb rest 0"), and a dropped
# packet is filled with 0xffff1000, not 0.
# BC5_0450_PART_GUARD (std::getenv: lean too; on unless "0"):
# - (a) An acb part's leading zero dwords (up to 16) are not sent: the part starts at its first non-zero dword.
# - (b) The queue-state prefix is not put in front when the queue's tracked program is 0. A prefix of program 0 can
#   only fault.
# - (c) The tracker does not take a part that does not walk as packets: a zero or type-1 header, or a packet running
#   past the part's end, after (a). The queue's tracked state is dropped instead, so no garbage is replayed in front
#   of later parts; the next part that walks cleanly starts it again.
# Normal only: a journal line for the first 32 of each case and every 4096th after. A trimmed part's line has the
# part's address and length, t_acb_from, its first 8 dwords and the 4 dwords before it when they are mapped. Those
# 4 dwords say whether the part's address is a few dwords early (the tail of the previous buffer) or the title wrote
# zeros.
#   mkr450e.py <unit a732714d> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'a732714d', 'not the kitS4 unit a732714d (mkr450d.py)'
s = raw.decode('utf-8', 'surrogateescape')
assert 'pg450' not in s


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


# ---- the namespace, before aq424_on (after t_acb_from, covered_sorted, journal, timing_now and t_queue_idx)
rep('static bool aq424_on() {\n', T(r'''// exp 0450 (tag pg450): see mkr450e.py. BC5_0450_PART_GUARD (on unless "0", lean too).
namespace pg450 {
static bool on() {
    static const bool v = [] {
        const char* e = std::getenv("BC5_0450_PART_GUARD");
        const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0450 (tag pg450): BC5_0450_PART_GUARD=%d (%s)\n", b ? 1 : 0,
                     b ? "an acb part starts at its first packet; no queue-state prefix of program 0; a part out of step is not tracked" : "off");
        return b;
    }();
    return v;
}
static std::atomic<uint64_t> g_trim {0}, g_pgm0 {0}, g_untracked {0};
static uint32_t lead_zeros(const uint32_t* p, uint32_t n) {
    uint32_t z = 0;
    while (z < n && z < 16u && p[z] == 0u) z++;
    return z;
}
// the part walks as packets: no zero or type-1 header, no packet past the end
static bool walks(const uint32_t* p, uint32_t n, uint32_t* bad) {
    for (uint32_t i = 0; i < n;) {
        const uint32_t h = p[i], t = h >> 30u;
        uint32_t       len = 1;
        if (h == 0u || t == 1u) {
            *bad = i;
            return false;
        }
        if (t == 3u || t == 0u) {
            const uint32_t c = (h >> 16u) & 0x3fffu;
            len              = c == 0x3fffu ? 1u : c + 2u;
        }
        if (i + len > n) {
            *bad = i;
            return false;
        }
        i += len;
    }
    return true;
}
[[maybe_unused]] static bool sample(std::atomic<uint64_t>& c) { // normal only
    const uint64_t k = c++;
    return k < 32u || (k & 0xfffu) == 0;
}
// (a): the caller's part loses its leading zero dwords
static void trim_front([[maybe_unused]] const char* where, const uint32_t*& p, uint32_t& n) {
    if (!on() || p == nullptr || n == 0 || p[0] != 0u) return;
    const uint32_t z = lead_zeros(p, n);
    if (z == 0 || z >= n) return;
#ifndef BC5_LEAN
    if (sample(g_trim)) {
        char before[64] = "not mapped";
        if (g_dev && covered_sorted(*g_dev->sorted_mappings(), reinterpret_cast<uint64_t>(p) - 16u, 16))
            std::snprintf(before, sizeof(before), "%08x %08x %08x %08x", p[-4], p[-3], p[-2], p[-1]);
        journal("pg450 (exp 0450): t %.3f s %s: acb part %p %u dwords (queue %d, from %u) starts with %u zero dword(s), sent from its first packet; "
                "first %08x %08x %08x %08x %08x %08x %08x %08x; the 4 before it %s (%" PRIu64 " such parts)\n",
                timing_now(), where, static_cast<const void*>(p), n, t_queue_idx, t_acb_from, z, p[0], n > 1 ? p[1] : 0u, n > 2 ? p[2] : 0u,
                n > 3 ? p[3] : 0u, n > 4 ? p[4] : 0u, n > 5 ? p[5] : 0u, n > 6 ? p[6] : 0u, n > 7 ? p[7] : 0u, before, g_trim.load());
    }
#else
    g_trim++;
#endif
    p += z;
    n -= z;
}
} // namespace pg450
static bool aq424_on() {
'''))

# ---- (b): no prefix of program 0
rep('\t(cs.empty() ? g_aq424_none : g_aq424_parts)++;\n', T('''    if (pg450::on() && !cs.empty() && pgm == 0) { // exp 0450 (tag pg450): a prefix of program 0 can only fault
#ifndef BC5_LEAN
        if (pg450::sample(pg450::g_pgm0))
            journal("pg450 (exp 0450): t %.3f s queue %d acb part %u dwords: the queue's tracked program is 0, no queue-state prefix (%zu dwords not put in front; %" PRIu64 " such parts)\\n",
                    timing_now(), t_queue_idx, n, cs.size(), pg450::g_pgm0.load());
#else
        pg450::g_pgm0++;
#endif
        cs.clear();
    }
    (cs.empty() ? g_aq424_none : g_aq424_parts)++;
'''))

# ---- (c): the tracker takes only a part that walks as packets
rep('\tstd::lock_guard        lk(g_acb_cs_mutex);\n\tg_acb_cs[t_queue_idx].apply(std::span<const uint32_t>(part, n), read, st);\n',
    T('''    pg450::trim_front("track", part, n); // exp 0450 (tag pg450)
    std::lock_guard        lk(g_acb_cs_mutex);
    if (uint32_t bad = 0; pg450::on() && !pg450::walks(part, n, &bad)) { // exp 0450 (tag pg450): no garbage into the queue's state
        g_acb_cs.erase(t_queue_idx);
#ifndef BC5_LEAN
        if (pg450::sample(pg450::g_untracked))
            journal("pg450 (exp 0450): t %.3f s queue %d acb part %p %u dwords does not walk as packets at %u (%08x): the queue's tracked state is dropped (%" PRIu64 " such parts)\\n",
                    timing_now(), t_queue_idx, static_cast<const void*>(part), n, bad, part[bad], pg450::g_untracked.load());
#else
        pg450::g_untracked++;
#endif
        return;
    }
    g_acb_cs[t_queue_idx].apply(std::span<const uint32_t>(part, n), read, st);
'''))

# ---- (a): every acb part submit_split gets
rep('static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n',
    'static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n'
    '\tif (std::strcmp(kind, "acb") == 0) pg450::trim_front("split", ib, num_dwords); // exp 0450 (tag pg450)\n')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr450e:', sys.argv[2], hashlib.md5(out).hexdigest()[:8])
