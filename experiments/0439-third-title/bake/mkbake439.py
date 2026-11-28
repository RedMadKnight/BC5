#!/usr/bin/env python3
# BC5 exp 0439, bake 0439t (BAKE-PLAN.md, approved 11-27 as a plan): the two items as clean code in the shared
# bc5LleAgc.cpp (no census, no catcher; one off word). Rule 1: a no-marks dcb replay never writes the GPU clock (DATA_SEL 3)
# from the CPU. Rule 2 (on unless BC5_0439_REPLAY_HOST_ONLY=0): such a replay neither waits on memory nor writes guest
# memory; host words and the EOP events stay. "Guest" = the address lies in a range of the host's guest-range table
# (LibKernel's Bc5GuestRangesIn, reserved or mapped). The decisions live in bc5/replay_rule.hpp (backend, unit-tested).
# Usage: python3 mkbake439.py <bc5LleAgc.cpp>     (edits in place; refuses when an anchor is not found exactly once)
import sys

U = sys.argv[1]
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert 'bake 0439t' not in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:90], s.count(a))
    s = s.replace(a, b)


rep('''#include "bc5/start_state.hpp"''', '''#include "bc5/replay_rule.hpp" // exp 0439, bake 0439t: the replay rule (backend/include/bc5's copy)
#include "bc5/start_state.hpp"''')
rep('''// Writes `value` per DATA_SEL (bits 31:29 of the data-control dword) to `address`.
static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}''', '''// ---- exp 0439, bake 0439t: the replay of a dcb the GPU ran without marks (bc5/replay_rule.hpp) ----
static thread_local bc5::replay_rule::Replay t_rr; // this thread's replay, set by submit()
static bool rr_host_only() {                       // rule 2's one off word, for one round
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_REPLAY_HOST_ONLY");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool rr_guest(uint64_t a) { // the address lies in a guest range (reserved or mapped)
	static thread_local std::vector<std::pair<uint64_t, uint64_t>> r;
	Libs::LibKernel::Memory::Bc5GuestRangesIn(a, a + 8, &r);
	return !r.empty();
}
// true: the replay leaves this write to the GPU (rule 1 or 2)
static bool rr_skip_write(uint64_t a, uint32_t data_sel) {
	if (!bc5::replay_rule::observed(t_rr)) return false;
	return bc5::replay_rule::skip_write(t_rr, data_sel == 3 || rr_guest(a), data_sel);
}

// Writes `value` per DATA_SEL (bits 31:29 of the data-control dword) to `address`.
static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}
	if (data_sel != 0 && rr_skip_write(address, data_sel)) return; // bake 0439t''')
rep('''	const uint32_t base  = op & 0x1fu; // TC_OP without the RTN/64 modifiers
	if (addr == 0) {
		return;
	}''', '''	const uint32_t base  = op & 0x1fu; // TC_OP without the RTN/64 modifiers
	if (addr == 0) {
		return;
	}
	if (rr_skip_write(addr, 0)) return; // bake 0439t''')
rep('''	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0 || payload < 3) {
		return;
	}
	const uint32_t n = payload - 3;''', '''	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0 || payload < 3) {
		return;
	}
	if (rr_skip_write(a, 0)) return; // bake 0439t
	const uint32_t n = payload - 3;''')
rep('''		case 5: { // memory
			const uint64_t a = addr64(p[4], p[5]);
			if (a == 0) return;''', '''		case 5: { // memory
			const uint64_t a = addr64(p[4], p[5]);
			if (a == 0) return;
			if (rr_skip_write(a, 0)) return; // bake 0439t''')
rep('''static void wait_reg_mem(const uint32_t* p, bool is64) {
	const uint32_t function  = p[1] & 7u;''', '''static void wait_reg_mem(const uint32_t* p, bool is64) {
	if (bc5::replay_rule::skip_wait(t_rr)) return; // bake 0439t: the GPU already passed this wait
	const uint32_t function  = p[1] & 7u;''')
rep('''	t_cur_kind = kind;
	execute(buf, num_dwords, 0);''', '''	t_cur_kind = kind;
	t_rr = {kind != nullptr && std::strcmp(kind, "dcb") == 0, !t_gpu_done.empty(), rr_host_only()}; // bake 0439t
	execute(buf, num_dwords, 0);
	t_rr = {};                                                                                          // bake 0439t''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkbake439: patched', U)
