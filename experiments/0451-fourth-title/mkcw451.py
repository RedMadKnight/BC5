# BC5 exp 0451 (tags cw451, cg451; am451 off): the counter-wait catcher, the compare-code-1 candidate, am451 off.
# usage: python3 -I mkcw451.py <src/libs/libAmpr.cpp after mkap451.py and mkam451.py> <out>
# The top's order of 2026-12-05 (after run u7b), in one build, each with its own switch:
#
# am451 off. BC5_0451_AMM_QUEUE is now on only with "1" (it was on unless "0"). Run u7b: with it on, the title touched
# an AMM range whose map had not yet run (RUNS.md, F956). It goes into no kit as built.
#
# cw451, BC5_0451_CW_CATCH=1 (normal only, off by default): every counter wait (exp 0401's e4) at its first look:
# its buffer, counter, compare code, reference, mask and the counter's value then, and whether it was met. A wait
# not met is kept, and when it is met the catcher logs how long it waited and whether the counter's value moved
# from the first look (moved: a write met it; same: the compare met an unchanged value, which cannot happen for a
# pure compare, so "same" flags a bug). The first 64 first looks, every first look that waits at value ==
# reference (the first 64), every met wait of 100 ms or more, and powers of two.
#
# cg451, BC5_0451_CMP1_GE=1 (normal and lean, off by default): compare code 1 means ">=" instead of ">", in both the
# counter waits (Bc5CompareSatisfied) and the address waits (AprWaitSatisfied). A candidate only. Run u7b's catcher
# showed queue-1 waits of code 1 held with the counter exactly at the reference. Sources against it: AnyPS5's commit
# 5018b69fba (github.com/boykopovar/AnyPS5, 2026-10-04, "take the AMPR wait and counter signatures from ampr_emu")
# gives the values read from the console's ampr_emu as 0 ==, 1 > unsigned, 2 < unsigned, 3 !=. No second source
# was found in refs/ (KytyPS5_full, shadPS4, RPCSX, obliteration, OpenProspero, astraea, P5EMU have no AMPR wait
# code; RPCSX's sys_apr_* are TODO stubs). TODO(verify): kept off unless the catcher's data calls for an arm.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# am451 off by default
sub("""		const char* e = std::getenv("BC5_0451_AMM_QUEUE");
		const bool  v = !(e != nullptr && e[0] == '0' && e[1] == 0);""",
    """		const char* e = std::getenv("BC5_0451_AMM_QUEUE");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0; // exp 0451 (tag cw451): off unless "1" since run u7b""")

# cg451: the switch and the two compare tables
sub("""static bool AprWaitSatisfied(const CommandBufferState::WaitAddressCommand& w) {""",
    """// exp 0451 (tag cg451): BC5_0451_CMP1_GE=1 makes compare code 1 ">=" (std::getenv: lean too; off unless "1"). See mkcw451.py.
static bool Cg451Cmp1Ge() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_CMP1_GE");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag cg451): BC5_0451_CMP1_GE=1 (an APR wait's compare code 1 is >=, not >)\\n");
#endif
		return v;
	}();
	return b;
}
static bool AprWaitSatisfied(const CommandBufferState::WaitAddressCommand& w) {""")
sub("""		case 1: return now > w.value;""", """		case 1: return Cg451Cmp1Ge() ? now >= w.value : now > w.value; // exp 0451 (tag cg451)""")
sub("""		case 1: return value > reference;""", """		case 1: return Cg451Cmp1Ge() ? value >= reference : value > reference; // exp 0451 (tag cg451)""")

# cw451: the catcher
sub("""#ifndef BC5_LEAN // exp 0451 (tag ar451): see mkap451.py
static bool Ar451On() {""", """#ifndef BC5_LEAN // exp 0451 (tag cw451): see mkcw451.py
static bool Cw451On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_CW_CATCH");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag cw451): BC5_0451_CW_CATCH=1 (each counter wait at its first look, and when it is met)\\n");
		return b;
	}();
	return v;
}
static void Cw451Note(uint64_t cb, const CommandBufferState::Bc5CounterCommand& c, int run) {
	if (!Cw451On()) return;
	struct Open {
		uint64_t t0 = 0, v0 = 0;
	};
	static std::mutex                                     mu;
	static std::map<std::pair<uint64_t, uint64_t>, Open> open;
	static uint64_t                                       n_first = 0, n_eq = 0, n_met = 0;
	const uint64_t                                        v   = Bc5ReadCounter(c.counter, c.access);
	const uint64_t                                        now = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());
	const auto                                            key = std::make_pair(cb, c.record_offset);
	std::lock_guard                                       lk(mu);
	const auto                                            it = open.find(key);
	if (it == open.end()) {
		const uint64_t k  = ++n_first;
		const bool     eq = (v & c.mask) == (c.value & c.mask);
		const uint64_t ke = run == 1 && eq ? ++n_eq : 0;
		if (k <= 64 || (k & (k - 1)) == 0 || (ke != 0 && ke <= 64))
			std::fprintf(stderr, "[bc5] exp 0451 (tag cw451): first look #%" PRIu64 ": buffer 0x%016" PRIx64 " +0x%" PRIx64 " counter %u access %u compare %u reference 0x%" PRIx64 " mask 0x%" PRIx64
			             " value 0x%" PRIx64 " -> %s%s (%" PRIu64 " waits so far at value == reference)\\n",
			             k, cb, c.record_offset, static_cast<unsigned>(c.counter), static_cast<unsigned>(c.access), static_cast<unsigned>(c.compare), c.value, c.mask, v,
			             run == 1 ? "waits" : (run == 0 ? "met" : "failed"), eq ? ", value == reference" : "", n_eq);
		if (run == 1) open[key] = Open {now, v};
	} else if (run != 1) {
		const double   ms = static_cast<double>(now - it->second.t0) / 1e6;
		const uint64_t k  = ++n_met;
		if (k <= 64 || (k & (k - 1)) == 0 || ms >= 100.0)
			std::fprintf(stderr, "[bc5] exp 0451 (tag cw451): met #%" PRIu64 " after %.1f ms: buffer 0x%016" PRIx64 " +0x%" PRIx64 " counter %u compare %u reference 0x%" PRIx64 " value at the first look 0x%" PRIx64
			             " now 0x%" PRIx64 " (%s)\\n",
			             k, ms, cb, c.record_offset, static_cast<unsigned>(c.counter), static_cast<unsigned>(c.compare), c.value, it->second.v0, v,
			             v != it->second.v0 ? "moved: a write met it" : "same value");
		open.erase(it);
	}
}
#endif
#ifndef BC5_LEAN // exp 0451 (tag ar451): see mkap451.py
static bool Ar451On() {""")
sub("""				const int   run     = Bc5RunCounterCommand0401(command);
""", """				const int   run     = Bc5RunCounterCommand0401(command);
#ifndef BC5_LEAN // exp 0451 (tag cw451)
				if (command.kind == 1) Cw451Note(command_buffer, command, run);
#endif
""")
if "#include <map>" not in t:
    sub("#include <deque>", "#include <deque>\n#include <map> // exp 0451 (tag cw451)")
open(out, "wb").write(t.encode("utf-8"))
print("cw451 + cg451: the counter-wait catcher and the compare-code-1 candidate; am451 off")
