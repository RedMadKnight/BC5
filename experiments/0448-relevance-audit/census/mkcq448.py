#!/usr/bin/env python3
# BC5 exp 0448 (tag cq448): the census of the compute queues' registers, on top of mkgs448.py. The read for item 1 of
# kit/DEAD-CODE-BAKE.md ("State that can outlive a process"). Normal build only (every added line is under
# #ifndef BC5_LEAN), one switch, nothing keyed to a title, no change of behaviour: it only reads the trackers exp 0424
# already keeps and writes lines.
# Usage: python3 mkcq448.py <dir>      (<dir>/bc5LleAgc.cpp with mkwt448.py, mkwp448.py, mkgw448.py, mkgs448.py applied)
#
# With BC5_0448_CQREGS=1 (off unless exactly "1"), lines "[cq448] ..." where the other census lines go:
#   first   a guest queue's first part that dispatches, in this process: the time, the queue, the ring it is submitted
#           on, the thread, the part's size, the dwords of state put in front, the SH compute registers (0x204-0x3ff,
#           register numbers as offsets in the SH space) the queue's tracker holds at that moment, the registers the
#           part itself sets before its first dispatch, the dword of that dispatch, and whether an INDIRECT_BUFFER comes
#           before it (then the part may set more than this scan sees).
#   ring    a later dispatching part of the queue goes to another ring than its last one: from, to, parts so far.
#   grew    after a part was applied to the queue's tracker, the tracker holds SH compute registers it did not hold
#           before (or lost some): which. The union of "first" and every "grew" is the set at the run's end; no line
#           at the exit is needed, so a run that stalls or is killed has its lists too.
# Register numbers and counts only: no value, no program address, no buffer content.
# What "ring" is: the libdrm compute ring index the host picked (the backend's ring, -1 = the GFX ring). Without the
# pin module the kernel re-picks the hardware queue behind an index when it is idle (exp 0427), so the index names a
# hardware queue only on a boot with pinned rings.
# What the scan of the part does not see: registers set inside a called buffer, and SET_SH_REG_INDEX / other packets
# that write SH registers (only op 0x76, SET_SH_REG, is read); the tracker's lists are bc5::full_state's own.
# Cost: one walk of each dispatching acb part and, when the tracker's register count changed, one pass over 508
# registers, under the tracker's mutex. Normal builds only; no figure of a census run is a perf figure.
import os
import sys

assert len(sys.argv) == 2, 'usage: mkcq448.py <dir>'
D = sys.argv[1]


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:70], s.count(a), count)
    return s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


CORE = r'''// exp 0448 (tag cq448): the census of the compute queues' registers (mkcq448.py). BC5_0448_CQREGS=1, off unless "1".
namespace cq448 {
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_CQREGS");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
constexpr uint32_t kLo = 0x204u, kHi = 0x400u; // the range acb_restore_runs replays
using Set = std::bitset<kHi - kLo>;
struct Q {
	bool     first = false;
	int      ring  = -99;
	size_t   count = static_cast<size_t>(-1);
	uint64_t parts = 0;
	Set      have;
};
static std::mutex       g_mu; // taken after g_acb_cs_mutex, never before it
static std::map<int, Q> g_q;
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static std::string list(const Set& b) { // "0x204-0x207 0x20c": runs of register numbers
	std::string s;
	char        t[40];
	for (uint32_t o = 0; o < kHi - kLo;) {
		if (!b[o]) { o++; continue; }
		uint32_t e = o;
		while (e + 1 < kHi - kLo && b[e + 1]) e++;
		if (e == o) std::snprintf(t, sizeof t, " 0x%x", kLo + o);
		else std::snprintf(t, sizeof t, " 0x%x-0x%x", kLo + o, kLo + e);
		s += t;
		o = e + 1;
	}
	return s.empty() ? " none" : s;
}
static Set tracked(const bc5::full_state::Tracker& t) {
	Set b;
	for (uint32_t o = kLo; o < kHi; o++) {
		uint32_t v = 0;
		if (t.get(bc5::full_state::Sh, o, v)) b.set(o - kLo);
	}
	return b;
}
// After a part was applied to queue q's tracker. The caller holds g_acb_cs_mutex.
static void grew_locked(int q, const bc5::full_state::Tracker& t) {
	if (!on()) return;
	std::lock_guard lk(g_mu);
	Q&              e = g_q[q];
	const size_t    c = t.count(bc5::full_state::Sh);
	if (c == e.count) return;
	e.count = c;
	const Set cur = tracked(t), add = cur & ~e.have, lost = e.have & ~cur;
	e.have = cur;
	if (add.none() && lost.none()) return;
	std::fprintf(DE448_OUT, "[cq448] grew: t=%.6f queue %d ring %d tid %d: +%zu SH compute registers:%s; lost %zu:%s; now %zu\n", now(), q, t_ring,
	             static_cast<int>(syscall(SYS_gettid)), add.count(), list(add).c_str(), lost.count(), list(lost).c_str(), cur.count());
}
// A part that dispatches, at acb_cs_prefix, after the queue's state for it was made (front = its dwords).
static void part(const uint32_t* p, uint32_t n, size_t front) {
	if (!on() || p == nullptr) return;
	Set  own;
	int  at  = -1;
	bool ib2 = false;
	for (uint32_t i = 0; i < n && at < 0;) {
		const uint32_t h = p[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (type == 3 && i + len <= n) {
			const uint32_t op = (h >> 8u) & 0xffu;
			if (op == 0x15 || op == 0x16) at = static_cast<int>(i); // DISPATCH_DIRECT, DISPATCH_INDIRECT
			else if (op == 0x3f) ib2 = true; // INDIRECT_BUFFER
			else if (op == 0x76 && len >= 3) { // SET_SH_REG: the offset, then len - 2 values
				const uint32_t o = p[i + 1] & 0xffffu;
				for (uint32_t k = 0; k < len - 2; k++)
					if (o + k >= kLo && o + k < kHi) own.set(o + k - kLo);
			}
		}
		i += len;
	}
	Set  cur;
	bool has = false;
	{
		std::lock_guard lk(g_acb_cs_mutex);
		const auto      it = g_acb_cs.find(t_queue_idx);
		if (it != g_acb_cs.end()) {
			cur = tracked(it->second);
			has = true;
		}
	}
	std::lock_guard lk(g_mu);
	Q&              e = g_q[t_queue_idx];
	e.parts++;
	if (!e.first) {
		e.first = true;
		std::fprintf(DE448_OUT,
		             "[cq448] first: t=%.6f queue %d ring %d tid %d part %u dwords, %zu dwords of state in front; tracker %s, tracked %zu:%s; set by the part before its first dispatch %zu:%s; "
		             "first dispatch at dword %d; an INDIRECT_BUFFER before it: %s\n",
		             now(), t_queue_idx, t_ring, static_cast<int>(syscall(SYS_gettid)), n, front, has ? "present" : "ABSENT", cur.count(), list(cur).c_str(), own.count(), list(own).c_str(), at,
		             ib2 ? "yes" : "no");
	} else if (e.ring != t_ring) {
		std::fprintf(DE448_OUT, "[cq448] ring: t=%.6f queue %d from ring %d to ring %d tid %d; dispatching parts so far %" PRIu64 "; tracked %zu\n", now(), t_queue_idx, e.ring, t_ring,
		             static_cast<int>(syscall(SYS_gettid)), e.parts, cur.count());
	}
	e.ring = t_ring;
}
} // namespace cq448
'''

name = 'bc5LleAgc.cpp'
raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
assert 'cq448' not in raw, name + ': already applied'
assert 'namespace gs448' in raw, name + ': mkgs448.py is not applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))
if '#include <bitset>' not in s:
    a = '#include <sys/syscall.h>'
    i = s.index(a)
    s = s[:i] + lean('#include <bitset> // exp 0448 (tag cq448)\n') + s[i:]
a = 'static std::vector<uint32_t> acb_cs_prefix(const uint32_t* part, uint32_t n) {\n'
s = rep(s, a, lean(CORE) + a)
a = '\t(cs.empty() ? g_aq424_none : g_aq424_parts)++;\n'
s = rep(s, a, a + lean('\tcq448::part(part, n, cs.size()); // exp 0448 (tag cq448)\n'))
a = '\tg_acb_cs[t_queue_idx].apply(std::span<const uint32_t>(part, n), read, st);\n'
s = rep(s, a, a + lean('\tcq448::grew_locked(t_queue_idx, g_acb_cs[t_queue_idx]); // exp 0448 (tag cq448)\n'))
assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1], name + ': the #if / #endif balance changed'
open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkcq448: bc5LleAgc.cpp: the block before acb_cs_prefix, the hook at a dispatching part, the hook after the tracker\'s apply')
