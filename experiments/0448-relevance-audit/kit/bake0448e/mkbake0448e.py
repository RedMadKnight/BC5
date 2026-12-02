#!/usr/bin/env python3
# BC5 exp 0448, bake 0448e (2026-12-01): the third title's picture and film fixes of exp 0439's private build priv113 (the
# maintainer's test shortcut, t3fix0439.sh, LEAN), ported to the shared tree for every title, no row per title, no title
# condition. Every part is on by default and has its own word to turn it off ("0"); see kit/BAKE-0448E.md.
#   rt448e (unit, ports of exp 0439's ro112 and ts111/ts112): a dcb replay that the soft CP runs with NO GPU marks after a
#     submission that did NOT fail (the GPU ran the buffer; only its marks were lost) waits on nothing and writes no
#     guest memory (BC5_0439_REPLAY_HOST_ONLY), and never overwrites the GPU's own timestamps with the host clock
#     (BC5_0439_TS_KEEP). Host-address writes and the EOP events stay. A replay posted after a FAILED submission is
#     replayed in full as before (new in the port: priv113 keyed on empty marks alone, which a failed submission also
#     has).
#   vd439 (libVideoDec2.cpp, KYTY_BC5_VD2_SIZES) and vf439 (videoDec2Decoder.cpp + bc5/vf0439.hpp, KYTY_BC5_VD2_FILL):
#     exp 0439's own scripts, unchanged, beside this one.
#   pw448e (backend src/direct.cpp, port of exp 0439's pw439 mode 1): a chained or called piece is filtered without the
#     ROOT buffer's offset lists (drop_offsets, keep_wait_offsets are offsets into the root, not into the piece);
#     BC5_0439_PIECE_WAITS=0 keeps the old options.
# Usage: python3 mkbake0448e.py <KytyPlus tree root> <backend root>   (both written in place; every anchor exactly once)
import os
import runpy
import shutil
import sys

assert len(sys.argv) == 3, 'usage: mkbake0448e.py <KytyPlus tree root> <backend root>'
T, BE = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))


def load(p):
    raw = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    return '\r\n' in raw, raw.replace('\r\n', '\n')


def save(p, s, crlf):
    open(p, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def rep(s, a, b, what, n=1):
    assert s.count(a) == n, '%s: found %d times, not %d' % (what, s.count(a), n)
    return s.replace(a, b)


# ---------------------------------------------------------------- the unit: rt448e
U = os.path.join(T, 'src/libs/bc5LleAgc.cpp')
crlf, s = load(U)
assert 'rt448e' not in s and 'ro112' not in s, 'bc5LleAgc.cpp: already applied, or a private tree'
n0 = (s.count('\n#if'), s.count('\n#endif'))
s = rep(s, '''// Writes `value` per DATA_SEL (bits 31:29 of the data-control dword) to `address`.
static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}
	switch (data_sel) {''', '''// exp 0448 (tag rt448e; bake 0448e, the ports of exp 0439's ro112 and ts111/ts112): a dcb replay the soft CP runs with no
// GPU marks although its submission did not fail. The GPU ran that buffer: its waits are passed and its writes are made;
// only the marks that tell the soft CP which packets the GPU ran were lost on the way (exp 0448 README row A0, point 4).
// Without this, the replay ran every packet again on the CPU, wrote the frame's labels a second time over the next
// frame's (exp 0439 README, the stall of 11-27) and wrote the host clock over the GPU's own timestamps (ts110).
//   BC5_0439_REPLAY_HOST_ONLY (on unless "0"): such a replay waits on nothing and writes no guest memory; writes to host
//     addresses (BC5's own words) and the title's EOP events stay.
//   BC5_0439_TS_KEEP (on unless "0"): such a replay never writes a DATA_SEL 3 timestamp (the GPU is its only writer).
// A replay posted after a FAILED submission (t_replay_failed) is replayed in full, as before: the GPU did not run it.
static thread_local bool     t_replay_failed = false; // set by the posting site, cleared by submit()
static thread_local bool     t_rt448e_host   = false; // this replay: no waits, no guest writes
static thread_local bool     t_rt448e_ts     = false; // this replay: no DATA_SEL 3 timestamps
static constexpr uint64_t    kRt448eGuestTop = 0x10000000000ull; // TODO(verify): the top of the guest address space (exp 0439 mkts112.py)
static std::atomic<uint64_t> g_rt448e_replays {0}, g_rt448e_waits {0}, g_rt448e_writes {0}, g_rt448e_ts {0}, g_rt448e_failed {0};
static bool rt448e_host_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_REPLAY_HOST_ONLY");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool rt448e_ts_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_TS_KEEP");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool rt448e_skip(uint64_t a) { // true: a guest write of a host-only replay, not done
	if (!t_rt448e_host || a >= kRt448eGuestTop) return false;
	g_rt448e_writes++;
	return true;
}

// Writes `value` per DATA_SEL (bits 31:29 of the data-control dword) to `address`.
static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}
	if (data_sel != 0 && rt448e_skip(address)) return; // exp 0448 (tag rt448e)
	switch (data_sel) {''', 'write_timestamp_or_data')
s = rep(s, '''		case 3:
			if (r3gpu().ts100) { // experiment 0405 G14 (BC5_R3_TS_100MHZ): the GPU clock as a 100-MHz count; off, today's ns''', '''		case 3:
			if (t_rt448e_ts) { // exp 0448 (tag rt448e): the GPU's own timestamp stays
				g_rt448e_ts++;
				break;
			}
			if (r3gpu().ts100) { // experiment 0405 G14 (BC5_R3_TS_100MHZ): the GPU clock as a 100-MHz count; off, today's ns''', 'the timestamp case')
s = rep(s, '''	const uint32_t base  = op & 0x1fu; // TC_OP without the RTN/64 modifiers
	if (addr == 0) {
		return;
	}
''', '''	const uint32_t base  = op & 0x1fu; // TC_OP without the RTN/64 modifiers
	if (addr == 0) {
		return;
	}
	if (rt448e_skip(addr)) return; // exp 0448 (tag rt448e)
''', 'the atomic')
s = rep(s, '''			const uint64_t a = addr64(p[4], p[5]);
			if (a == 0) return;
			if (is64) {''', '''			const uint64_t a = addr64(p[4], p[5]);
			if (a == 0) return;
			if (rt448e_skip(a)) return; // exp 0448 (tag rt448e)
			if (is64) {''', 'COPY_DATA')
s = rep(s, '''	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0 || payload < 3) {
		return;
	}
	const uint32_t n = payload - 3;''', '''	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0 || payload < 3) {
		return;
	}
	if (rt448e_skip(a)) return; // exp 0448 (tag rt448e)
	const uint32_t n = payload - 3;''', 'WRITE_DATA')
s = rep(s, '''static void wait_reg_mem(const uint32_t* p, bool is64) {
	const uint32_t function  = p[1] & 7u;''', '''static void wait_reg_mem(const uint32_t* p, bool is64) {
	if (t_rt448e_host) { // exp 0448 (tag rt448e): the GPU passed this wait
		g_rt448e_waits++;
		return;
	}
	const uint32_t function  = p[1] & 7u;''', 'WAIT_REG_MEM')
s = rep(s, '''	t_cur_kind = kind;
	execute(buf, num_dwords, 0);
''', '''	t_cur_kind = kind;
	{ // exp 0448 (tag rt448e): a no-marks dcb replay of a submission that did not fail
		const bool lost = t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0;
		if (lost && t_replay_failed) g_rt448e_failed++;
		t_rt448e_host = lost && !t_replay_failed && rt448e_host_on();
		t_rt448e_ts   = lost && !t_replay_failed && rt448e_ts_on();
		if (lost && !t_replay_failed) {
			[[maybe_unused]] const uint64_t r = g_rt448e_replays++;
#ifndef BC5_LEAN
			if (r < 4 || (r & 1023u) == 0)
				std::fprintf(stderr, "[bc5] exp 0448 (tag rt448e): no-marks dcb replays %llu (host only %s, timestamps kept %s): waits passed %llu, guest writes left %llu, timestamps kept %llu; after a failed submission (in full) %llu\\n",
				             static_cast<unsigned long long>(r + 1), rt448e_host_on() ? "on" : "OFF", rt448e_ts_on() ? "on" : "OFF",
				             static_cast<unsigned long long>(g_rt448e_waits.load()), static_cast<unsigned long long>(g_rt448e_writes.load()),
				             static_cast<unsigned long long>(g_rt448e_ts.load()), static_cast<unsigned long long>(g_rt448e_failed.load()));
#endif
		}
	}
	execute(buf, num_dwords, 0);
	t_rt448e_host   = false; // exp 0448 (tag rt448e)
	t_rt448e_ts     = false;
	t_replay_failed = false;
''', 'SoftCp::submit')
s = rep(s, '''e.kind, e.n, static_cast<const void*>(e.dwords));
			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
''', '''e.kind, e.n, static_cast<const void*>(e.dwords));
			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
			SoftCp::t_replay_failed = failed; // exp 0448 (tag rt448e)
''', 'the chain slot post', 1)
s = rep(s, '''s.kind, s.n, static_cast<const void*>(s.dwords));
				SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
''', '''s.kind, s.n, static_cast<const void*>(s.dwords));
				SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
				SoftCp::t_replay_failed = failed; // exp 0448 (tag rt448e)
''', 'the pending post', 1)
s = rep(s, '''			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);
''', '''			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);
			SoftCp::t_replay_failed = failed; // exp 0448 (tag rt448e)
''', 'the direct post', 1)
assert (s.count('\n#if'), s.count('\n#endif')) == (n0[0] + 1, n0[1] + 1), 'the #if balance'
assert s.index('static thread_local bool     t_replay_failed') < s.index('SoftCp::t_replay_failed = failed'), 'declared after use'
save(U, s, crlf)

# ---------------------------------------------------------------- the films: exp 0439's own scripts, unchanged
for script, rel in (('mkvd439.py', 'src/libs/libVideoDec2.cpp'), ('mkvf439.py', 'src/libs/videoDec2Decoder.cpp')):
    p = os.path.join(T, rel)
    argv = sys.argv
    sys.argv = [script, p, p + '.new']
    runpy.run_path(os.path.join(HERE, script), run_name='__main__')
    sys.argv = argv
    os.replace(p + '.new', p)
shutil.copyfile(os.path.join(HERE, 'vf0439.hpp'), os.path.join(T, 'src/bc5/vf0439.hpp'))

# ---------------------------------------------------------------- the backend: pw448e
D = os.path.join(BE, 'src/direct.cpp')
crlf, s = load(D)
assert 'pw448e' not in s and 'pw439' not in s, 'direct.cpp: already applied'
s = rep(s, '''        nested_opt.stat_sample_va = 0;
''', '''        nested_opt.stat_sample_va = 0;
        // exp 0448 (tag pw448e; bake 0448e, the port of exp 0439's pw439 mode 1): the root's offset lists are offsets into
        // the ROOT buffer, not into this piece: a piece is filtered without them. BC5_0439_PIECE_WAITS=0: the old options.
        static const bool pw448e = [] {
            const char *e = std::getenv("BC5_0439_PIECE_WAITS");
            return !(e != nullptr && e[0] == '0' && e[1] == 0);
        }();
        if (pw448e) {
            nested_opt.drop_offsets.clear();
            nested_opt.keep_wait_offsets.clear();
        }
''', 'the piece filter options')
save(D, s, crlf)
print('mkbake0448e: rt448e (unit), vd439, vf439 (+ bc5/vf0439.hpp), pw448e (backend direct.cpp)')
