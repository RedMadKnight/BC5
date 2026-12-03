#!/usr/bin/env python3
# bake 0448f (r), on the kitRk unit a744b863 (tag pf448): what the GPU got for a timed-out job, and why BC5 called it
# timed out. A catcher, normal build only, no change in behaviour.
# Why (record 20261203-152846 with the stall sampler's event 152838): a stuck CP wait, no shader (no waves, every compute
# ring idle from the first sample); the GFX dcb waits for 0x4002039c0 that acb #6831 (queue 40) writes at +478; the
# kernel shows that acb's ring signalled up to its sequence (comp_1.2.0 0x8cd = its kseq 2253) and the sampler logged no
# stall on that ring, yet BC5's completion waited 2 s on it ("FAILED rc 0 TIMEOUT 2024.69 ms") and its writes read 0.
# The timeout probe's "ran" says the write packets were not NOP-ed; what they were rewritten to is not kept.
# With BC5_0448_PF=1 (std::getenv; normal only) every submission keeps, beside its job record:
#   - the buffer as the filter makes it from what submit_now sends (bc5::policy::filter with the submission's own
#     FilterOptions; the backend's later passes, state stack, CU tables and nested copies, are not in it);
#   - for each top-level packet that the filter did not pass as it is, and for every label write and memory wait:
#     its offset, opcode, the verdict (pass, rewrite, NOP) and, for a NOP, the reason (an unmapped memory operand, a wait
#     served on the CPU, a graphics-only packet on a compute ring, a drop offset, a register write, the register policy
#     or another rule).
# When a job's fence wait times out, the catcher writes <dump dir>/pf-timeout-<submission>-<kind>-<n>.bin (the filtered
# buffer) and journals the marks, and one line on the wait itself: the job's sequence and slot, the ring it was sent to
# (cs448_ring), the ring Device::finish() waited on (the slot's ring at that time), the wait's length, and the result of
# asking the same fence again at once (signalled now, or still not).
#   mkr448l.py <bc5LleAgc.cpp a744b863> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'a744b863', 'not the kitRk unit a744b863'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''	uint8_t                  x439 = 0;    // exp 0439 (tag dir439): 0 other, 1 GFX, 2 compute
''', '''	uint8_t                  x439 = 0;    // exp 0439 (tag dir439): 0 other, 1 GFX, 2 compute
	std::vector<uint32_t>    pf_out;      // exp 0448 (tag pf448): the filtered buffer
	std::vector<uint32_t>    pf_marks;    // exp 0448 (tag pf448): offset | verdict << 24 | reason << 26 | opcode high bits elsewhere
	std::vector<uint8_t>     pf_ops;      // exp 0448 (tag pf448): the marks' opcodes
''')
rep('''[[maybe_unused]] static void timeout_probe(''', r'''#ifndef BC5_LEAN // exp 0448 (tag pf448): see mkr448l.py
static bool pf448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PF");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0448 (tag pf448): BC5_0448_PF=1: every submission keeps its filtered buffer and marks for a timeout\n");
		return b;
	}();
	return v;
}
static uint32_t pf448_reason(const uint32_t* p, uint32_t len, uint32_t off, const bc5::policy::FilterOptions& opt) {
	const uint32_t op = (p[0] >> 8u) & 0xffu;
	if (opt.mapped)
		for (const auto& [a, b]: bc5::policy::memory_operands(p, len))
			if (!opt.mapped(a, b == 0 ? 4 : b)) return 1; // an unmapped memory operand
	if ((op == 0x3c || op == 0x93) && len >= 4) return 2;                                                   // a wait served on the CPU
	if (opt.compute_ring && bc5::policy::is_graphics_only(static_cast<uint8_t>(op), len)) return 3;          // graphics-only on a compute ring
	if (std::find(opt.drop_offsets.begin(), opt.drop_offsets.end(), off) != opt.drop_offsets.end()) return 4; // a drop offset
	if (op == 0x37 && len >= 2 && ((p[1] >> 8u) & 0xfu) == 0) return 5;                                    // a register write
	return 6;                                                                                               // the register policy or another rule
}
template <typename J> static void pf448_take(J& job, const uint32_t* ib, uint32_t n, const bc5::policy::FilterOptions& opt) {
	job.pf_out.assign(n, 0);
	bc5::policy::FilterStats st;
	bc5::policy::filter(bc5::policy::Policy::builtin(), std::span<const uint32_t>(ib, n), job.pf_out, opt, st);
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       l = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
		if (i + l > n) break;
		if (type == 3) {
			const uint32_t op      = (h >> 8u) & 0xffu;
			const uint32_t oh      = job.pf_out[i];
			const bool     same    = std::equal(ib + i, ib + i + l, job.pf_out.begin() + i);
			const bool     nop     = !same && (oh >> 30u) == 3 && ((oh >> 8u) & 0xffu) == 0x10 && op != 0x10;
			const uint32_t verdict = same ? 0u : (nop ? 2u : 1u);
			const bool     watched = op == 0x49 || op == 0x47 || op == 0x37 || op == 0x3c || op == 0x93;
			if ((verdict != 0 || watched) && i < (1u << 24)) {
				const uint32_t reason = verdict == 2 ? pf448_reason(ib + i, l, i, opt) : 0u;
				job.pf_marks.push_back(i | (verdict << 24u) | (reason << 26u));
				job.pf_ops.push_back(static_cast<uint8_t>(op));
			}
		}
		i += l;
	}
}
template <typename J> static void pf448_dump(const J& j, const bc5::direct::SubmitResult& r) {
	if (!pf448_on() || !g_dev) return;
	const bc5::direct::SubmitResult r2 = g_dev->finish(j.seq, j.slot, 0); // the same fence, asked again at once
	journal("pf448 (exp 0448): %s #%" PRIu64 " timed out: seq %" PRIu64 " slot %u, sent to ring %d; finish() waited %.1f ms on ring %d (rc %d); asked again at once on ring %d: %s (rc %d)\n", j.kind, j.n,
	        j.seq, j.slot, j.cs448_ring, r.fence_ms, r.ring, r.rc, r2.ring, r2.ok ? "SIGNALLED" : (r2.timed_out ? "not signalled" : "error"), r2.rc);
	if (!j.pf_out.empty() && !g_dump_dir.empty()) {
		char name[512];
		std::snprintf(name, sizeof(name), "%s/pf-timeout-%08" PRIu64 "-%.8s-%zu.bin", g_dump_dir.c_str(), j.n, j.kind, j.pf_out.size());
		if (FILE* f = std::fopen(name, "wb"); f != nullptr) {
			std::fwrite(j.pf_out.data(), sizeof(uint32_t), j.pf_out.size(), f);
			std::fflush(f);
			fsync(fileno(f));
			std::fclose(f);
			journal("pf448 (exp 0448):   the filtered buffer (%zu dwords) is in %s\n", j.pf_out.size(), name);
		}
	}
	static const char* const verdicts[3] = {"pass", "REWRITE", "NOP"};
	static const char* const reasons[7]  = {"", " (an unmapped memory operand)", " (a wait served on the CPU)", " (graphics-only on a compute ring)", " (a drop offset)", " (a register write)", " (the register policy or another rule)"};
	size_t shown = 0;
	for (size_t k = 0; k < j.pf_marks.size() && shown < 600; k++, shown++) {
		const uint32_t m = j.pf_marks[k];
		const uint32_t off = m & 0xffffffu, v = (m >> 24u) & 3u, rs = (m >> 26u) & 7u;
		journal("pf448 (exp 0448):   at %u: op 0x%02x %s%s\n", off, j.pf_ops[k], verdicts[v < 3 ? v : 0], reasons[rs < 7 ? rs : 0]);
	}
}
#endif
[[maybe_unused]] static void timeout_probe(''')
rep('''it.job.ran_copy = r.executed_offsets; } // experiment 0160 (+ exp 0404: without the crumbs)
''', '''it.job.ran_copy = r.executed_offsets; } // experiment 0160 (+ exp 0404: without the crumbs)
#ifndef BC5_LEAN
		if (pf448_on() && sub_ib != nullptr && sub_n != 0) pf448_take(it.job, sub_ib, sub_n, opt); // exp 0448 (tag pf448)
#endif
''')
rep('''			if (r.timed_out && !j.ib_copy.empty()) timeout_probe(j.ib_copy.data(), static_cast<uint32_t>(j.ib_copy.size()), j.kind, j.n, &j.ran_copy, &j.ge_probe); // experiment 0160
''', '''			if (r.timed_out && !j.ib_copy.empty()) timeout_probe(j.ib_copy.data(), static_cast<uint32_t>(j.ib_copy.size()), j.kind, j.n, &j.ran_copy, &j.ge_probe); // experiment 0160
#ifndef BC5_LEAN
			if (r.timed_out) pf448_dump(j, r); // exp 0448 (tag pf448)
#endif
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
