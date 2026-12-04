#!/usr/bin/env python3
# bake 0448f kitS3 (tag rd450, the guard's second rule; exp 0450), on the unit dace7578 (mkr450b.py). kitS3 hung every
# title within seconds with the ring order on (BC5_0450_RING_DEPS=dcb), and ran with it off (bisect of 12-04, third
# title lean). The second title's record (12-04 11:51:38): a dcb stood on a label written by a compute job that had no
# GPU wait in the title's packets, and wait-free jobs on two compute rings never ran.
# The guard read the title's packets only (waits_of over ib, ho430's job_waits). A compute job of an open submit call
# also carries the submit gate's GPU wait (sg448, F951): a WAIT_REG_MEM64 on its gate word in the job's prologue
# (FilterOptions::prologue), released by the CPU when the game thread's call returns or reaches a CPU wait. The guard
# did not see it, so a GFX job could get a kernel dependency on a compute job still held by an open gate; a CPU wait of
# that call on the GFX job, or on anything behind it, then closes the cycle (the 2-s fence timeout of the record).
# The second rule: rd450 records, for each compute-ring job, the gate word and ticket of its prologue; a GFX-ring job
# gets no dependency on a compute ring that holds a job whose gate is not yet open. An entry leaves when its word reaches
# its ticket. Same word (BC5_0450_RING_DEPS); normal only: a journal line for the first 64 such skips, the count in the
# 10-s line.
#   mkr450c.py <unit dace7578> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'dace7578', 'not the kitS3 unit dace7578 (mkr450b.py)'
s = raw.decode('utf-8', 'surrogateescape')
assert 'gate_note' not in s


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


# ---- the registry: the open gates per compute ring, and a count
rep(T('''    std::multimap<int, std::vector<uint64_t>>    in; // compute ring -> the kept-wait labels of a job inside its submit_now
'''), T('''    std::multimap<int, std::vector<uint64_t>>    in; // compute ring -> the kept-wait labels of a job inside its submit_now
    std::vector<std::pair<uint64_t, uint64_t>>   gated[bc5::direct::kComputeRings]; // compute ring -> (gate word, ticket) of its jobs, until open
'''))
rep(T('''    std::atomic<uint64_t> given {0}, free {0}, skip_in {0}, skip_flight {0}, deps {0}, last_ns {0};
'''), T('''    std::atomic<uint64_t> given {0}, free {0}, skip_in {0}, skip_flight {0}, skip_gate {0}, deps {0}, last_ns {0};
'''))

# ---- gate_note, after the Inflight class
rep(T('''    std::multimap<int, std::vector<uint64_t>>::iterator it_;
    bool                                                has_ = false;
};
'''), T('''    std::multimap<int, std::vector<uint64_t>>::iterator it_;
    bool                                                has_ = false;
};
// the submit gate's wait in a compute job's prologue (sg448_prologue: WAIT_REG_MEM64, function 5 >=, memory), with r.m held
// by the caller: entries whose word has reached the ticket leave
static void gate_purge(std::vector<std::pair<uint64_t, uint64_t>>& g) {
    g.erase(std::remove_if(g.begin(), g.end(),
                           [](const std::pair<uint64_t, uint64_t>& e) { return __atomic_load_n(reinterpret_cast<const uint64_t*>(e.first), __ATOMIC_ACQUIRE) >= e.second; }),
            g.end());
}
static void gate_note(const std::vector<uint32_t>& pro, int ring) {
    if (mode() == 0 || ring == bc5::direct::kGfxRing || ring < 0 || ring >= bc5::direct::kComputeRings) return;
    for (size_t q = 0; q + 9 <= pro.size(); q++) {
        if (pro[q] != 0xC0079300u || pro[q + 1] != 0x04000015u) continue;
        const uint64_t a = pro[q + 2] | (static_cast<uint64_t>(pro[q + 3]) << 32u);
        const uint64_t t = pro[q + 4] | (static_cast<uint64_t>(pro[q + 5]) << 32u);
        if (a != reinterpret_cast<uint64_t>(&g_sg448_gate[0]) + 8u * ((a - reinterpret_cast<uint64_t>(&g_sg448_gate[0])) / 8u) ||
            a < reinterpret_cast<uint64_t>(&g_sg448_gate[0]) || a >= reinterpret_cast<uint64_t>(&g_sg448_gate[512]))
            continue; // only the gate's own words
        std::lock_guard lk(reg().m);
        auto&           g = reg().gated[ring];
        gate_purge(g);
        if (__atomic_load_n(reinterpret_cast<const uint64_t*>(a), __ATOMIC_ACQUIRE) < t) g.emplace_back(a, t);
    }
}
'''))

# ---- arm: the second rule, after the label rule
rep(T('''    static_assert(bc5::direct::kComputeRings <= 32, "rd450's skip mask");
'''), T('''    [[maybe_unused]] bool gate_k[bc5::direct::kComputeRings] {};
    { // the second rule: no dependency on a ring that holds a job behind a submit gate not yet open
        std::lock_guard lk(r.m);
        for (int k = 0; k < bc5::direct::kComputeRings; k++) {
            gate_purge(r.gated[k]);
            if (!r.gated[k].empty() && (skip & (1u << k)) == 0) {
                skip |= 1u << k;
                gate_k[k] = true;
                why[k]    = r.gated[k].front().first;
            }
        }
    }
    static_assert(bc5::direct::kComputeRings <= 32, "rd450's skip mask");
'''))
rep(T('''            const uint64_t i = flight[k] ? r.skip_flight++ : r.skip_in++;
'''), T('''            if (gate_k[k]) {
                const uint64_t g = r.skip_gate++;
                if (g < 64 || (g & 0xfffu) == 0)
                    journal("rd450 (exp 0450): %s %u dwords: no dependency on compute ring %d (its job %" PRIu64 " or one before it is held by the submit gate at 0x%" PRIx64 ", not yet open)\\n",
                            kind != nullptr ? kind : "?", n, k, seq, why[k]);
                continue;
            }
            const uint64_t i = flight[k] ? r.skip_flight++ : r.skip_in++;
'''))
rep('''rings skipped by the guard: a job inside its submit %" PRIu64 ", a job in flight %" PRIu64 "\\n",
			timing_now(), r.given.load(), r.deps.load(), r.free.load(), r.skip_in.load(), r.skip_flight.load());''',
    '''rings skipped by the guard: a job inside its submit %" PRIu64 ", a job in flight %" PRIu64 ", a submit gate not yet open %" PRIu64 "\\n",
			timing_now(), r.given.load(), r.deps.load(), r.free.load(), r.skip_in.load(), r.skip_flight.load(), r.skip_gate.load());''')

# ---- the call site: before the job's Inflight record
rep('\tconst rd450::Inflight rd450_in(ib, num_dwords, qring);',
    '\trd450::gate_note(opt.prologue, qring); // exp 0450 (tag rd450): the submit gate\'s wait in a compute job\'s prologue, for the guard\n'
    '\tconst rd450::Inflight rd450_in(ib, num_dwords, qring);')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr450c:', sys.argv[2], hashlib.md5(out).hexdigest()[:8])
