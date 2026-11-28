#!/usr/bin/env python3
# BC5 exp 0439 (tag ro110, 11-27, the top session's priv110): the host observes, the GPU writes.
# priv109's census on the pinned layout (k17, Performance): per frame two dcb replays by the soft CP, one with NO GPU marks,
# whose every packet runs on the CPU after the GPU ran the same buffer: ~132 waits, ~218 WRITE_DATA and ~142 release data
# writes per frame into the title's labels, beside the GPU's own writes of the same words. A CPU copy of a label write
# racing the GPU's is a defect by construction (k14's start stall: a replay gave up two waits and went on writing).
# BC5_0439_REPLAY_OBSERVE=1 (default off, both builds, the test period): a dcb replay with no GPU marks executes no data
# writes and no waits on the CPU (WRITE_DATA, COPY_DATA, ATOMIC_MEM, COND_WRITE, the data of RELEASE_MEM / EVENT_WRITE_EOP,
# WAIT_REG_MEM(64)); it still fires the EOP events (release_mem / event_write_eop with write = false) and does everything
# else as before. A replay WITH marks is untouched: the packets it runs on the CPU are the ones the filter took off the GPU
# (nothing else executes them). The census (normal) counts the skipped packets per kind ("observed").
# Usage: python3 mkro110.py <d2/new>   (after mka109.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ro110)' not in s and '(tag a109)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''static void execute(const uint32_t* buf, uint32_t num_dwords, int depth) {
	uint32_t i = 0;''', '''static thread_local bool     t_ro110 = false; // exp 0439 (tag ro110): this replay only observes (no marks, the word on)
static bool ro110_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_REPLAY_OBSERVE");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag ro110): BC5_0439_REPLAY_OBSERVE=1: a dcb replay with no GPU marks writes and waits nothing on the CPU (EOP events still fire)\\n");
		return b;
	}();
	return v;
}
static void execute(const uint32_t* buf, uint32_t num_dwords, int depth) {
	uint32_t i = 0;''')
rep('''		const bool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU''',
    '''		const bool done = t_ro110 || (!t_gpu_done.empty() && gpu_packet_done(buf + i)); // this packet ran on the real GPU (ro110: an observing replay takes every packet as done)''')
rep('''	t_a109_cpu = 0; // exp 0439 (tag a109)
	execute(buf, num_dwords, 0);''', '''	t_a109_cpu = 0; // exp 0439 (tag a109)
	t_ro110 = ro110_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ro110)
	if (t_ro110) g_ro110_replays++;
	execute(buf, num_dwords, 0);
	t_ro110 = false;''')
# the counter is declared before the c109 census (which comes earlier in the file than execute())
rep('''static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {''',
    '''static std::atomic<uint64_t> g_ro110_replays {0}; // exp 0439 (tag ro110)
static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {''')
# the census line names the observed replays
rep('''	Direct::journal("c109 (exp 0439): host replays in the last 10 s by kind:%s label-page addresses written or waited on by the CPU:%s\\n", l.c_str(), la.empty() ? " none" : la.c_str());''',
    '''	Direct::journal("c109 (exp 0439): host replays in the last 10 s by kind:%s label-page addresses written or waited on by the CPU:%s; ro110: %" PRIu64 " replays observed only (all so far)\\n", l.c_str(), la.empty() ? " none" : la.c_str(), g_ro110_replays.load());''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkro110: patched', U)
