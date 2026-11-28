#!/usr/bin/env python3
# BC5 exp 0439 (tag eo110, 11-27, the top session's addition to priv110): when the title's EOP events fire, against when the
# GPU reached the packet. The soft CP's replays fire the title's EOP events (release_mem / event_write_eop with INT_SEL),
# inline on game-main at the end of the submit ioctl or posted on bc5-cq behind the job's fence. On the console the event
# comes when the GPU reaches the packet (TODO(verify): no public source read).
# Normal build, the timeline (BC5_0439_TL) only:
#   16  an EOP event fired to the title: arg = fire id | (1 << 62 if fired on game-main) | (1 << 61 if the release writes data)
#   17  the release's data seen in memory (the GPU reached the packet): arg = the fire id
#   19  the data was already in memory when the event fired: arg = the fire id
#   18  not seen within 500 ms (a timestamp write, or overwritten): arg = the fire id
# A poller thread (100 us) reads each pending release's address; the CPU sees a release within microseconds (exp 0443's hold
# sheet). Timestamps (DATA_SEL 3/4) count as landed when the word changes from its value at the fire.
# Usage: python3 mkeo110.py <d2/new>   (after mkro110.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag eo110)' not in s and '(tag ro110)' in s and '(tag tl108)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


MOD = r'''#ifndef BC5_LEAN
// exp 0439 (tag eo110): the EOP events' timing (see mkeo110.py)
struct Eo110 {
	unsigned long long id;
	uint64_t           a, want, before, t;
	uint32_t           sel;
};
static std::mutex          g_eo110_mu;
static std::vector<Eo110>  g_eo110;
static std::atomic<unsigned long long> g_eo110_id {1};
static void eo110_poller() {
	pthread_setname_np(pthread_self(), "bc5-eo110");
	for (;;) {
		std::this_thread::sleep_for(std::chrono::microseconds(100));
		const uint64_t now = now_ns();
		std::lock_guard lk(g_eo110_mu);
		for (size_t i = 0; i < g_eo110.size();) {
			const Eo110& e   = g_eo110[i];
			const uint64_t v = e.sel == 1 ? *reinterpret_cast<const volatile uint32_t*>(e.a) : *reinterpret_cast<const volatile uint64_t*>(e.a);
			const bool landed = (e.sel == 1 || e.sel == 2) ? v == e.want : v != e.before;
			if (landed || now - e.t > 500'000'000ull) {
				bc5_tl439(landed ? 17 : 18, e.id);
				g_eo110[i] = g_eo110.back();
				g_eo110.pop_back();
			} else {
				i++;
			}
		}
	}
}
static void eo110_fire(uint32_t data_sel, uint64_t a, uint32_t lo, uint32_t hi) {
	static const bool on = [] { const char* p = std::getenv("BC5_0439_TL"); return p != nullptr && p[0] != 0; }();
	if (!on) return;
	char tn[16] = {};
	pthread_getname_np(pthread_self(), tn, sizeof tn);
	const bool               game = std::strcmp(tn, "game-main") == 0;
	const bool               data = a != 0 && data_sel >= 1 && data_sel <= 4;
	const unsigned long long id   = g_eo110_id.fetch_add(1);
	bc5_tl439(16, id | (game ? (1ull << 62) : 0) | (data ? (1ull << 61) : 0));
	if (!data) return;
	const uint64_t want = data_sel == 1 ? lo : (lo | (static_cast<uint64_t>(hi) << 32u));
	const uint64_t now_v = data_sel == 1 ? *reinterpret_cast<const volatile uint32_t*>(a) : *reinterpret_cast<const volatile uint64_t*>(a);
	if ((data_sel == 1 || data_sel == 2) && now_v == want) {
		bc5_tl439(19, id);
		return;
	}
	static std::once_flag f;
	std::call_once(f, [] { std::thread(eo110_poller).detach(); });
	std::lock_guard lk(g_eo110_mu);
	g_eo110.push_back({id, a, want, now_v, now_ns(), data_sel});
}
#endif
'''
rep('''static void release_mem(const uint32_t* p, uint32_t payload, bool write) {''', MOD + '''static void release_mem(const uint32_t* p, uint32_t payload, bool write) {''')
rep('''	if (write) write_timestamp_or_data(data_sel, a, lo, hi);
	if (ae439_on()) { // exp 0439 (tag ae439): INT_SEL read as 3 bits (bits 26:24), the context id in dword 7''',
    '''	if (write) write_timestamp_or_data(data_sel, a, lo, hi);
#ifndef BC5_LEAN
	if (((data_cntl >> 24u) & 7u) != 0) eo110_fire(data_sel, a, lo, hi); // exp 0439 (tag eo110)
#endif
	if (ae439_on()) { // exp 0439 (tag ae439): INT_SEL read as 3 bits (bits 26:24), the context id in dword 7''')
rep('''	if (write) write_timestamp_or_data(data_sel, a, p[4], p[5]);
	if (ae439_on()) { // exp 0439 (tag ae439): EVENT_WRITE_EOP carries no context id: 0''',
    '''	if (write) write_timestamp_or_data(data_sel, a, p[4], p[5]);
#ifndef BC5_LEAN
	if (int_sel != 0) eo110_fire(data_sel, a, p[4], p[5]); // exp 0439 (tag eo110)
#endif
	if (ae439_on()) { // exp 0439 (tag ae439): EVENT_WRITE_EOP carries no context id: 0''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkeo110: patched', U)
