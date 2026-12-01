#!/usr/bin/env python3
# BC5 exp 0448 (tag gs448): the gate census and the candidate rule, on top of mkgw448.py. Steps B and D of
# kit/GATE-OPENER.md in one build. Normal build only (every added line is under #ifndef BC5_LEAN), nothing keyed to a
# title.
# Usage: python3 mkgs448.py <dir>      (<dir>/bc5LleAgc.cpp with mkwt448.py, mkwp448.py and mkgw448.py applied)
#
# THE CENSUS (with BC5_0448_WRITERS=1, the writers census's switch; lines "[gw448] ...", where its lines go):
#   hold begins   the acb gate (acb_ready through acb_wait_unready) finds a compute buffer's wait unready for the first
#                 time: the buffer, the wait's dword, its ring, the label and what it reads
#   hold ends     the same wait is found ready: after how long, what the label reads, and why (it reads satisfied, or
#                 a writer of it is in flight)
#   job ended     the job of a registered write to a watched label left the pending-write table (forget_label_writes,
#                 from the completion thread when the job's fence is signalled; a job that timed out or was cancelled
#                 clears the whole table instead and is not counted, here or by the rule): label, value, sequence
#                 number, ring
#   latch         a registered write that satisfies a held wait ended AFTER that hold began, and the gate still finds
#                 the wait unready (the label was written again in between): the case the candidate rule is about.
#                 Written with the rule off too ("held: the rule is off"), once per hold: these lines count the cases.
#   held at ...   at a fault record: every compute buffer the gate holds, since when, what its label reads
# and the write watch's stores (the arms) are written out every 5 s instead of only at a long wait, and the writers
# census writes its first 200000 packet lines directly instead of 30000.
#
# THE CANDIDATE RULE (BC5_0448_GATE_LATCH=1; off unless exactly "1"; the census lines do not depend on it):
#   A compute buffer held at its gate is let through when a registered write to the gate's label, with a value that
#   satisfies the wait, ended after the gate first found this wait unready, even if the label reads otherwise now.
#   Why: on the console the buffer waits ON THE GPU from its submit; the wait passes when the release executes and a
#   later store to the label cannot undo it. The host's gate reads the label's value at its next look instead.
#   The rule passes that one wait once (the submit path's own check of the same packet sees it satisfied too), then
#   forgets it: after the submit path has reached that wait, at the next wait it reaches, the next submit of the
#   thread or the gate's next question; or when the gate is asked about another buffer. One passed wait per thread
#   at a time: a second one in the same buffer replaces the first, which is then read by its value.
#   What it leaves alone: a release that ended before the hold began (the console's wait would start after it and
#   read the new value too); a release still in flight (the existing rule keeps the wait for the GPU); a release
#   narrower than the wait (32-bit data, 64-bit wait); every wait outside the acb gate.
#   Where it can be wrong: the host starts a hold when the buffer reaches its gate, the console's wait starts when
#   the buffers before it on the same queue have FINISHED on the GPU. A release that ends in between, followed by a
#   new store to the label before those buffers finish, passes here and would hold there.
import os
import sys

assert len(sys.argv) == 2, 'usage: mkgs448.py <dir>'
D = sys.argv[1]


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    assert 'gs448' not in raw, name + ': already applied'
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf, n0):
    assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1], name + ': the #if / #endif balance changed'
    open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def rep(s, a, b, name, count=1):
    assert s.count(a) == count, '%s: anchor %r found %d times, not %d' % (name, a[:70], s.count(a), count)
    return s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


EARLY = r'''// exp 0448 (tag gs448): the one wait packet the candidate rule has passed on this thread (mkgs448.py); nullptr: none.
static thread_local const uint32_t* t_gs448_passed = nullptr;
'''

CORE = r'''// exp 0448 (tag gs448): the gate census and the candidate rule (mkgs448.py). The census with BC5_0448_WRITERS=1, the rule
// with BC5_0448_GATE_LATCH=1 (off unless exactly "1").
namespace gw448 {
static bool on();
static bool watched(uint64_t a);
} // namespace gw448
namespace gs448 {
static bool rule_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_GATE_LATCH");
		const bool  r = e != nullptr && e[0] == '1' && e[1] == 0;
		if (gw448::on() || r) std::fprintf(wt448_out(), "[gw448] gate: the census %s, the candidate rule BC5_0448_GATE_LATCH %s\n", gw448::on() ? "on" : "off", r ? "ON" : "off");
		return r;
	}();
	return v;
}
struct Held {
	const uint32_t* ib;
	uint32_t        n, off;
	uint64_t        label;
	double          t0;
	bool            rel, rel64, told; // rel: a registered write of the label ended after t0
	double          rel_t;
	uint64_t        rel_value, rel_seq;
	int             rel_ring;
};
static std::mutex            g_mu;
static std::vector<Held>     g_held;                                // under g_mu; at most 64
static std::atomic<uint64_t> g_lines {0}, g_passed {0}, g_seen {0}; // lines written; waits the rule passed; cases seen
static std::atomic<int>      g_any {0};                             // held buffers now (a quick no for ended())
static std::atomic<double>   g_dump_t {0};
static thread_local const uint32_t* t_passed_ib = nullptr; // the buffer of t_gs448_passed
static thread_local bool            t_used      = false;   // the submit path has reached the passed wait
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static uint64_t reads(uint64_t label, bool is64) {
	return is64 ? *reinterpret_cast<const volatile uint64_t*>(label & ~7ull) : *reinterpret_cast<const volatile uint32_t*>(label & ~3ull);
}
static bool line() { return gw448::on() && g_lines.fetch_add(1) < 60000; }
// Would the value a write left satisfy this wait packet? The compare is wait_satisfied's.
static bool satisfies(const uint32_t* p, bool is64, uint64_t v) {
	const uint32_t function = p[1] & 7u;
	if (!is64) return SoftCp::compare(function, static_cast<uint32_t>(v), p[5], p[4]);
	const uint64_t ref = p[4] | (static_cast<uint64_t>(p[5]) << 32u), mask = p[6] | (static_cast<uint64_t>(p[7]) << 32u);
	const uint64_t vm = v & mask, rm = ref & mask;
	switch (function) {
		case 1: return vm < rm;
		case 2: return vm <= rm;
		case 3: return vm == rm;
		case 4: return vm != rm;
		case 5: return vm >= rm;
		case 6: return vm > rm;
		default: return true;
	}
}
// From forget_label_writes (under g_plw_mutex): the job of a registered write of `label` left the table.
static void ended(uint64_t label, uint64_t value, bool is64, uint64_t seq, int ring) {
	const bool census = gw448::on() && gw448::watched(label);
	if (!census && g_any.load(std::memory_order_relaxed) == 0) return;
	const double    t = now();
	std::lock_guard lk(g_mu);
	for (Held& e: g_held) {
		if (e.label != label) continue;
		e.rel       = true;
		e.rel64     = is64;
		e.rel_t     = t;
		e.rel_value = value;
		e.rel_seq   = seq;
		e.rel_ring  = ring;
	}
	if (census && line()) std::fprintf(wt448_out(), "[gw448] job ended: t=%.6f seq 0x%" PRIx64 " ring %d wrote 0x%" PRIx64 " to 0x%" PRIx64 " (%d-bit)\n", t, seq, ring, value, label, is64 ? 64 : 32);
}
// From acb_wait_unready, when acb_ready asks for a buffer's wait. true: the candidate rule passes this wait.
static bool gate(const uint32_t* ib, uint32_t n, uint32_t off, const uint32_t* p, bool is64, uint64_t label, int ring, bool unready) {
	if (ib == nullptr || (!gw448::on() && !rule_on())) return false;
	if (t_gs448_passed != nullptr && (t_used || t_passed_ib != ib)) t_gs448_passed = nullptr; // the submit path has had it, or the gate is at another buffer
	const double    t = now();
	std::lock_guard lk(g_mu);
	auto            it = std::find_if(g_held.begin(), g_held.end(), [&](const Held& e) { return e.ib == ib && e.n == n && e.off == off; });
	if (!unready) {
		if (it == g_held.end()) return false;
		const uint64_t v = reads(label, is64);
		if (gw448::watched(label) && line())
			std::fprintf(wt448_out(), "[gw448] hold ends: t=%.6f acb %u dwords wait at %u ring %d on 0x%" PRIx64 " after %.3f ms; it reads 0x%" PRIx64 ": %s\n", t, n, off, ring, label, (t - it->t0) * 1e3, v,
			             satisfies(p, is64, v) ? "satisfied" : "a writer is in flight");
		g_held.erase(it);
		g_any.store(static_cast<int>(g_held.size()), std::memory_order_relaxed);
		return false;
	}
	if (it == g_held.end()) {
		if (g_held.size() >= 64) g_held.erase(g_held.begin());
		g_held.push_back({ib, n, off, label, t, false, false, false, 0, 0, 0, 0});
		g_any.store(static_cast<int>(g_held.size()), std::memory_order_relaxed);
		if (gw448::watched(label) && line())
			std::fprintf(wt448_out(), "[gw448] hold begins: t=%.6f acb %u dwords wait at %u ring %d on 0x%" PRIx64 "; it reads 0x%" PRIx64 "\n", t, n, off, ring, label, reads(label, is64));
		return false;
	}
	if (!it->rel || (is64 && !it->rel64) || !satisfies(p, is64, it->rel_value)) return false;
	const bool pass = rule_on();
	if (!it->told || pass) {
		if (!it->told) g_seen++;
		it->told = true;
		std::fprintf(wt448_out(), "[gw448] latch: t=%.6f acb %u dwords wait at %u ring %d on 0x%" PRIx64 ": the job seq 0x%" PRIx64 " ring %d that wrote 0x%" PRIx64 " to it ended %.3f ms after the hold began, %.3f ms ago; it reads 0x%" PRIx64
		             " now: %s (%" PRIu64 " such cases so far, %" PRIu64 " passed)\n",
		             t, n, off, ring, label, it->rel_seq, it->rel_ring, it->rel_value, (it->rel_t - it->t0) * 1e3, (t - it->rel_t) * 1e3, reads(label, is64), pass ? "PASSED BY THE RULE" : "held: the rule is off", g_seen.load(),
		             g_passed.load() + (pass ? 1 : 0));
	}
	if (!pass) return false;
	g_passed++;
	g_held.erase(it);
	g_any.store(static_cast<int>(g_held.size()), std::memory_order_relaxed);
	t_gs448_passed = p;
	t_passed_ib    = ib;
	t_used         = false;
	return true;
}
// From the submit path's wait site, at each wait it reaches: the passed wait is read there once, then it is over.
static void at_site(const uint32_t* p) {
	if (t_gs448_passed == nullptr) return;
	if (p == t_gs448_passed) t_used = true;
	else if (t_used) t_gs448_passed = nullptr;
}
// From the submit: a buffer of this thread went to the ring.
static void submitted() {
	if (t_gs448_passed != nullptr && t_used) t_gs448_passed = nullptr;
	if (!gw448::on() || !wp448_on()) return;
	const double t = now();
	double       l = g_dump_t.load();
	if (t - l < 5.0 || !g_dump_t.compare_exchange_strong(l, t)) return;
	bc5_wp448_dump(wt448_out(), "every 5 s, for the writers census");
}
static void fault() { // a fault record is being written
	if (!gw448::on() && !rule_on()) return;
	const double    t = now();
	std::lock_guard lk(g_mu);
	std::fprintf(wt448_out(), "[gw448] held at a fault record: t=%.6f, %zu compute buffers at the gate; the rule %s, %" PRIu64 " cases seen, %" PRIu64 " passed\n", t, g_held.size(), rule_on() ? "ON" : "off", g_seen.load(), g_passed.load());
	for (const Held& e: g_held) {
		std::fprintf(wt448_out(), "[gw448] held: acb %u dwords wait at %u on 0x%" PRIx64 " for %.3f ms; a write to it %s\n", e.n, e.off, e.label, (t - e.t0) * 1e3, e.rel ? "ended during the hold" : "did not end during the hold");
	}
}
} // namespace gs448
'''

name = 'bc5LleAgc.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
assert 'namespace gw448 {' in s, name + ': mkgw448.py is not applied'
a = 'static bool wait_satisfied(const uint32_t* p, bool is64) {\n\tconst uint32_t function = p[1] & 7u;\n'
s = rep(s, a, lean(EARLY) + 'static bool wait_satisfied(const uint32_t* p, bool is64) {\n' +
        lean('\tif (p == t_gs448_passed) return true; // exp 0448 (tag gs448): the wait the candidate rule passed at the acb gate\n') +
        '\tconst uint32_t function = p[1] & 7u;\n', name)
a = "// exp 0438 (q438ng, inflight_ng, wd438): ib / n / off: the acb and the wait's offset, for wd438's record (acb_ready's call).\nstatic bool acb_wait_unready("
s = rep(s, a, lean(CORE) + a, name)
a = '\treturn unready;\n}\n// ---- end of exp 0438 (tag q438ng)\n'
s = rep(s, a, lean('\tif (gs448::gate(ib, n, off, p, is64, label, ring, unready)) unready = false; // exp 0448 (tag gs448): the census, and the candidate rule when it is on\n') + a, name)
a = '\tho430::job_done(seq, ring, all); // exp 0430 (tag ho430)\n'
s = rep(s, a, a + lean('\tif (!all) { // exp 0448 (tag gs448): the registered writes of this job, before they leave the table\n'
                       '\t\tfor (const auto& gs448_w: g_plw) {\n'
                       '\t\t\tif (gs448_w.seq == seq && gs448_w.ring == ring) gs448::ended(gs448_w.label, gs448_w.value, gs448_w.is64, seq, ring);\n'
                       '\t\t}\n\t}\n'), name)
a = '\t\tgw448::ctx(kind, n, t_cq); // exp 0448 (tag gw448): the buffer itself is piece 0, its pieces follow\n'
s = rep(s, a, a + '\t\tgs448::submitted(); // exp 0448 (tag gs448)\n', name)
a = '\t\t\t\t\tgw448::page(label); // exp 0448 (tag gw448)\n'
s = rep(s, a, a + '\t\t\t\t\tgs448::at_site(p); // exp 0448 (tag gs448)\n', name)
a = '\tgw448::fault(); // exp 0448 (tag gw448)\n'
s = rep(s, a, a + '\tgs448::fault(); // exp 0448 (tag gs448)\n', name)
a = '\tif (g_lines < 30000 && g_written + 1 == g_head) {\n'
s = rep(s, a, '\tif (g_lines < 200000 && g_written + 1 == g_head) { // exp 0448 (tag gs448): 30000 before\n', name)
i = s.index('namespace gs448 {')
assert s.index('static FILE* wt448_out()') < i and s.index('static bool wp448_on()') < i and s.index('extern "C" int bc5_wp448_dump(') < i, name + ': the block is before the census sink or the watch'
assert s.index('t_gs448_passed = nullptr;') < s.index('static bool wait_satisfied('), name + ': the passed wait is declared after wait_satisfied'
assert s.index('struct PendingLabelWrite {') < s.index('gs448::ended('), name + ': the pending-write record is declared after its use'
assert s.index('} // namespace SoftCp') < i, name + ': SoftCp::compare is not declared before the block'
for call in ('gs448::gate(', 'gs448::ended(', 'gs448::submitted()', 'gs448::fault()', 'gs448::at_site('):
    assert s.index(call) > i, name + ': ' + call + ' is before the block'
save(name, s, crlf, n0)
print('mkgs448: bc5LleAgc.cpp: the passed wait in wait_satisfied, the gate block, the gate hook, the job end, the wait site, the submit, the fault record, the 200000 lines')
