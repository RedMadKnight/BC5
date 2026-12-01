#!/usr/bin/env python3
# BC5 exp 0448 (tag hl448): the census of labels the HOST writes, on top of mkcq448.py. The question
# (kit/STALL-CATCHER-PLAN.md): does the host ever write a label while a GPU job that carries a title's own write of
# that label is submitted and not finished? A title takes such a label as "the GPU is through" and may reuse the
# frame's memory. Normal build only (every added line is under #ifndef BC5_LEAN), one switch, nothing keyed to a
# title, no change of behaviour: it reads the pending-write table the unit keeps and writes lines.
# Usage: python3 mkhl448.py <dir>      (<dir>/bc5LleAgc.cpp with the census patchers up to mkcq448.py applied)
#
# With BC5_0448_HOSTLABELS=1 (off unless exactly "1"), lines "[hl448] ..." where the other census lines go:
#   ahead   a host write of a label for which the pending-write table holds at least one entry at that moment (a
#           job submitted and not completed, or an early-registered slice, that writes this label): the time, the
#           site, the label, the value the host writes, the number of pending writes, the last one's ring, sequence
#           number, value and whether it is an early entry, and the thread. The first 200, then every 256th.
#   sum     once a second: per site the host writes so far and how many of them were ahead.
# Sites: 0 the soft CP's WRITE_DATA to memory, 1 its EVENT_WRITE_EOP, 2 its RELEASE_MEM (packets the filter took out
# of the stream or a job replayed in full: SoftCp::execute, only when the packet is not marked as run by the GPU),
# 3 the flip label cleared after the host's wait at a top-level wait, 4 the same in a chained piece.
# Not counted: the flip threads' own clears at the real flip, the soft CP's ATOMIC_MEM, COPY_DATA, COND_WRITE and
# timestamps (the table does not register those kinds, so "ahead" could not be told).
# Addresses and values only: no buffer content.
# What "ahead" does not prove: the pending job's write may be the very packet's twin on the GPU (a job replayed in
# full writes what its GPU run also writes); the line gives the ring and sequence number to tell which.
# Cost: one pass over the pending-write table under its mutex per host label write, only with the switch on.
import os
import sys

assert len(sys.argv) == 2, 'usage: mkhl448.py <dir>'
D = sys.argv[1]


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:70], s.count(a), count)
    return s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


CORE = r'''// exp 0448 (tag hl448): the census of labels the host writes (mkhl448.py). BC5_0448_HOSTLABELS=1, off unless "1".
namespace hl448 {
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_HOSTLABELS");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
constexpr int                kSites = 5;
static std::atomic<uint64_t> g_all[kSites] = {}, g_ahead[kSites] = {};
static std::atomic<uint64_t> g_lines {0};
static std::atomic<int64_t>  g_last_sum {0};
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
} // namespace hl448
static void hl448_note(int site, uint64_t label, uint64_t value) {
	if (!hl448::on() || site < 0 || site >= hl448::kSites || label == 0) return;
	static const char* const kSite[hl448::kSites] = {"soft-cp WRITE_DATA", "soft-cp EVENT_WRITE_EOP", "soft-cp RELEASE_MEM", "flip label at a wait", "flip label in a piece"};
	uint32_t n = 0;
	int      ring = -1;
	uint64_t seq = 0, pval = 0;
	bool     early = false;
	{
		std::lock_guard lk(g_plw_mutex);
		for (const auto& w: g_plw) {
			if ((w.label & ~7ull) != (label & ~7ull)) continue;
			n++;
			ring  = w.ring;
			seq   = w.seq & ~kR438Early;
			early = (w.seq & kR438Early) != 0;
			pval  = w.value;
		}
	}
	hl448::g_all[site]++;
	const double t = hl448::now();
	if (n != 0) {
		hl448::g_ahead[site]++;
		const uint64_t k = hl448::g_lines++;
		if (k < 200 || (k & 0xffu) == 0)
			std::fprintf(DE448_OUT, "[hl448] ahead: t=%.6f site %d (%s) label 0x%" PRIx64 " host value 0x%" PRIx64 "; pending writes %u, the last on ring %d seq %" PRIu64 "%s value 0x%" PRIx64 "; tid %d\n", t,
			             site, kSite[site], label, value, n, ring, seq, early ? " (early entry)" : "", pval, static_cast<int>(syscall(SYS_gettid)));
	}
	const int64_t s = static_cast<int64_t>(t);
	int64_t       last = hl448::g_last_sum.load();
	if (s > last && hl448::g_last_sum.compare_exchange_strong(last, s)) {
		std::fprintf(DE448_OUT, "[hl448] sum: t=%.3f host label writes (all/ahead) wd %" PRIu64 "/%" PRIu64 " eop %" PRIu64 "/%" PRIu64 " rel %" PRIu64 "/%" PRIu64 " flip %" PRIu64 "/%" PRIu64 " flip-piece %" PRIu64 "/%" PRIu64 "\n",
		             t, hl448::g_all[0].load(), hl448::g_ahead[0].load(), hl448::g_all[1].load(), hl448::g_ahead[1].load(), hl448::g_all[2].load(), hl448::g_ahead[2].load(), hl448::g_all[3].load(),
		             hl448::g_ahead[3].load(), hl448::g_all[4].load(), hl448::g_ahead[4].load());
	}
}
'''

name = 'bc5LleAgc.cpp'
raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
assert 'hl448' not in raw, name + ': already applied'
assert 'namespace cq448' in raw, name + ': mkcq448.py is not applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))
# 1. the declaration, in the first block of namespace Direct (the soft CP comes before the definition)
a = 'static double timing_now(); // experiment 0343: the journal\'s time base, for the soft CP\'s lines\n'
s = rep(s, a, a + lean('static void hl448_note(int site, uint64_t label, uint64_t value); // exp 0448 (tag hl448)\n'))
# 2. the definition, before ring_will_satisfy (the pending-write table and DE448_OUT are defined above it)
a = '// Will the last pending write of this wait\'s label satisfy it?'
s = rep(s, a, lean(CORE) + a)
# 3. the stub where the direct path is not built
a = 'static void fs415_flip(uint64_t) {} // experiment 0415 (fs415)\n'
s = rep(s, a, a + lean('static void hl448_note(int, uint64_t, uint64_t) {} // exp 0448 (tag hl448)\n'))
# 4. the soft CP: a packet the GPU did not run and that writes memory
a = '\t\t\t\tcase IT_WRITE_DATA: if (!done) write_data(p, len - 1); break;\n'
s = rep(s, a, '\t\t\t\tcase IT_WRITE_DATA:\n' + lean(
    '\t\t\t\t\tif (!done && len >= 5 && (((p[1] >> 8u) & 0xfu) == 1 || ((p[1] >> 8u) & 0xfu) == 2 || ((p[1] >> 8u) & 0xfu) == 5)) Direct::hl448_note(0, addr64(p[2] & ~3u, p[3]), p[4]); // exp 0448 (tag hl448)\n')
    + '\t\t\t\t\tif (!done) write_data(p, len - 1);\n\t\t\t\t\tbreak;\n')
a = '\t\t\t\tcase IT_EVENT_WRITE_EOP: event_write_eop(p, !done); break;\n'
s = rep(s, a, '\t\t\t\tcase IT_EVENT_WRITE_EOP:\n' + lean(
    '\t\t\t\t\tif (!done && len >= 6) Direct::hl448_note(1, addr64(p[2] & ~3u, p[3]), p[4] | (static_cast<uint64_t>(p[5]) << 32u)); // exp 0448 (tag hl448)\n')
    + '\t\t\t\t\tevent_write_eop(p, !done);\n\t\t\t\t\tbreak;\n')
a = '\t\t\t\tcase IT_RELEASE_MEM: release_mem(p, len - 1, !done); break;\n'
s = rep(s, a, '\t\t\t\tcase IT_RELEASE_MEM:\n' + lean(
    '\t\t\t\t\tif (!done && len >= 7) Direct::hl448_note(2, addr64(p[3] & ~3u, p[4]), p[5] | (static_cast<uint64_t>(p[6]) << 32u)); // exp 0448 (tag hl448)\n')
    + '\t\t\t\t\trelease_mem(p, len - 1, !done);\n\t\t\t\t\tbreak;\n')
# 5. the flip label the host clears after its own wait
a = 'journal("flip label 0x%" PRIx64 " still set at the wait: cleared\\n", label);\n'
assert s.count(a) == 1, 'flip-label anchor found %d times' % s.count(a)
i = s.index(a)
ind = s[s.rfind('\n', 0, i) + 1:i]
assert ind.strip() == '', 'the flip-label journal line does not start its line'
s = s[:i + len(a)] + lean(ind + 'hl448_note(3, label & ~7ull, 0); // exp 0448 (tag hl448)\n') + s[i + len(a):]
a = 'if (still) *reinterpret_cast<volatile uint64_t*>(label & ~7ull) = 0;\n'
assert s.count(a) == 1, 'piece flip-label anchor found %d times' % s.count(a)
i = s.index(a)
ind = s[s.rfind('\n', 0, i) + 1:i]
assert ind.strip() == '', 'the piece flip-label line does not start its line'
s = s[:i + len(a)] + lean(ind + 'if (still) hl448_note(4, label & ~7ull, 0); // exp 0448 (tag hl448)\n') + s[i + len(a):]
assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1], name + ': the #if / #endif balance changed'
open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkhl448: bc5LleAgc.cpp: the declaration, the block before ring_will_satisfy, the stub, three soft-CP hooks, two flip-label hooks')
