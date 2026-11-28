#!/usr/bin/env python3
# BC5 exp 0439 (tag ts112 / ro112 / sc112, 11-27): priv112 on top of priv111's kit (after mkts111.py).
#   (a) ts112: TS_KEEP's behaviour is the default in both builds and layouts: a dcb replay with no GPU marks never
#       overwrites the GPU's DATA_SEL 3 timestamps (priv111: pinned lean Performance 22.3 -> 28.07 flips/s, stock 15.91 ->
#       20.11, one run each). BC5_0439_TS_KEEP=0 turns it off for one more round.
#   (b) ro112: BC5_0439_REPLAY_HOST_ONLY=1 (default off, both builds): in a dcb replay with no GPU marks the CPU waits
#       nothing (WAIT_REG_MEM, WAIT_REG_MEM64) and writes no guest memory (WRITE_DATA, COPY_DATA to memory, ATOMIC_MEM, the
#       data of RELEASE_MEM / EVENT_WRITE_EOP); writes to host addresses (outside the guest's address space, below
#       kRo112GuestTop = 1 TiB: every guest view of the fault records lies below 0x10000000000, TODO(verify) the bound
#       from the guest memory map) are kept, the EOP events still fire. Stall 143305: a no-marks replay timed out at a
#       CPU wait and then wrote frame D's label values over frame D+1's (0x2000008000 0x137d -> 0x137c, 0x2000008100
#       0x137e -> 0x137d), and D+1's GPU work waited on undone values. priv110's REPLAY_OBSERVE (every write skipped)
#       ended the title on the compressed video-out read; the first host-address writes the replay keeps are named in
#       c109's line (the candidates for that consumer, e.g. 0x7f..: a host flip or EOP word).
#       With the word on, the no-marks replay still executes on the CPU: the EOP events of RELEASE_MEM / EVENT_WRITE_EOP
#       (the title's event queue: nothing else fires them), writes to host addresses (BC5's own flip / EOP words, whose
#       consumers are the flip path and the video-out mark: named by the census), the register state packets
#       (SET_*_REG, dispatch records: CPU-side state only, no memory). Waits and guest writes: none (counted).
#   (d) the census also counts the CPU waits that replays WITH marks still run (packets the filter took off the GPU) and
#       names their first 8 label words: the same roll-back could come from there.
#   (c) sc112: sc111's scan read only SET_CONTEXT_REG; the title binds its context through LOAD_CONTEXT_REG_INDEX (0x9f)
#       and LOAD_CONTEXT_REG (0x61) tables (tg439's reading, same file): read those too, as tg439 does.
# Usage: python3 mkts112.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag ts112)' not in s and '(tag ts111)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:100], s.count(a))
    s = s.replace(a, b)


# (a) default on, "0" off
rep('''		const char* e = std::getenv("BC5_0439_TS_KEEP");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag ts111): BC5_0439_TS_KEEP=1: a dcb replay with no GPU marks keeps the GPU's timestamps (DATA_SEL 3 not written by the CPU)\\n");''',
    '''		const char* e = std::getenv("BC5_0439_TS_KEEP");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0); // exp 0439 (tag ts112): the default; "0" turns it off
		if (!b) std::fprintf(stderr, "[bc5] exp 0439 (tag ts112): BC5_0439_TS_KEEP=0: no-marks dcb replays overwrite the GPU's timestamps with the host clock (the old behaviour)\\n");''')
# (b) ro112
rep('''static thread_local bool     t_ts111_keep = false; // exp 0439 (tag ts111): this replay keeps the GPU's DATA_SEL 3 values''',
    '''static thread_local bool     t_ts111_keep = false; // exp 0439 (tag ts111): this replay keeps the GPU's DATA_SEL 3 values
static thread_local bool     t_ro112 = false; // exp 0439 (tag ro112): this no-marks dcb replay waits nothing and writes no guest memory
static constexpr uint64_t    kRo112GuestTop = 0x10000000000ull; // TODO(verify): the guest address space's top (see mkts112.py)
static std::atomic<uint64_t> g_ro112_waits {0}, g_ro112_writes {0}, g_ro112_host {0};
static std::mutex            g_ro112_mu;
static std::vector<uint64_t> g_ro112_host_addrs; // the first distinct host addresses kept
static std::atomic<uint64_t> g_ro112_mwaits {0}; // CPU waits in replays with marks (all so far)
static std::vector<uint64_t> g_ro112_mwait_addrs; // their first 8 distinct label words
static bool ro112_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_REPLAY_HOST_ONLY");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0439 (tag ro112): BC5_0439_REPLAY_HOST_ONLY=1: a dcb replay with no GPU marks waits nothing and writes no guest memory (host-address writes and EOP events kept)\\n");
		return b;
	}();
	return v;
}
static bool ro112_skip(uint64_t a) { // true: a guest write of an ro112 replay, not done
	if (!t_ro112) return false;
	if (a < kRo112GuestTop) {
		g_ro112_writes++;
		return true;
	}
	g_ro112_host++;
	std::lock_guard lk(g_ro112_mu);
	if (g_ro112_host_addrs.size() < 8 && std::find(g_ro112_host_addrs.begin(), g_ro112_host_addrs.end(), a & ~0xfffull) == g_ro112_host_addrs.end()) g_ro112_host_addrs.push_back(a & ~0xfffull);
	return false;
}''')
rep('''static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}''', '''static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {
	if (address == 0) {
		return;
	}
	if (data_sel != 0 && ro112_skip(address)) return; // exp 0439 (tag ro112)''')
rep('''	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0 || payload < 3) {
		return;
	}
	const uint32_t n = payload - 3;''', '''	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0 || payload < 3) {
		return;
	}
	if (ro112_skip(a)) return; // exp 0439 (tag ro112)
	const uint32_t n = payload - 3;''')
rep('''	const uint32_t base  = op & 0x1fu; // TC_OP without the RTN/64 modifiers
	if (addr == 0) {
		return;
	}''', '''	const uint32_t base  = op & 0x1fu; // TC_OP without the RTN/64 modifiers
	if (addr == 0) {
		return;
	}
	if (ro112_skip(addr)) return; // exp 0439 (tag ro112)''')
rep('''		case 5: { // memory
			const uint64_t a = addr64(p[4], p[5]);''', '''		case 5: { // memory
			const uint64_t a = addr64(p[4], p[5]);
			if (ro112_skip(a)) return; // exp 0439 (tag ro112)''')
rep('''static void wait_reg_mem(const uint32_t* p, bool is64) {
	const uint32_t function  = p[1] & 7u;''', '''static void wait_reg_mem(const uint32_t* p, bool is64) {
	if (t_ro112) { // exp 0439 (tag ro112): the GPU already passed this wait
		g_ro112_waits++;
		return;
	}
	const uint32_t function  = p[1] & 7u;''')
rep('''	t_ts111_keep = ts111_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ts111)''',
    '''	t_ts111_keep = ts111_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ts111)
	t_ro112 = ro112_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ro112)''')
rep('''	t_ts111_keep = false; // exp 0439 (tag ts111)''', '''	t_ts111_keep = false; // exp 0439 (tag ts111)
	t_ro112 = false; // exp 0439 (tag ro112)''')
rep('''; ts111: %" PRIu64 " GPU timestamps kept (all so far)\\n", l.c_str(), la.empty() ? " none" : la.c_str(), g_ro110_replays.load(), g_ts111_kept.load());''',
    '''; ts111: %" PRIu64 " GPU timestamps kept (all so far); ro112: %" PRIu64 " waits and %" PRIu64 " guest writes skipped, %" PRIu64 " host writes kept, at:%s; CPU waits in replays with marks: %" PRIu64 " at:%s\\n", l.c_str(), la.empty() ? " none" : la.c_str(), g_ro110_replays.load(), g_ts111_kept.load(),
	                g_ro112_waits.load(), g_ro112_writes.load(), g_ro112_host.load(), [] { std::lock_guard lk(g_ro112_mu); std::string o; char t[24]; for (uint64_t x: g_ro112_host_addrs) { std::snprintf(t, sizeof t, " 0x%" PRIx64, x); o += t; } return o.empty() ? std::string(" none") : o; }().c_str(),
	                g_ro112_mwaits.load(), [] { std::lock_guard lk(g_ro112_mu); std::string o; char t[24]; for (uint64_t x: g_ro112_mwait_addrs) { std::snprintf(t, sizeof t, " 0x%" PRIx64, x); o += t; } return o.empty() ? std::string(" none") : o; }().c_str());''')
# (d) the CPU waits that replays WITH marks still run (the filter-dropped packets): count and the first 8 label words
rep('''		return; // register polls are meaningless here
	}
	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0) {
		return;
	}''', '''		return; // register polls are meaningless here
	}
	const uint64_t a = addr64(p[2], p[3]);
	if (a == 0) {
		return;
	}
	if (!t_gpu_done.empty()) { // exp 0439 (tag ro112): a CPU wait in a replay WITH marks (the filter took it off the GPU)
		g_ro112_mwaits++;
		std::lock_guard lk(g_ro112_mu);
		if (g_ro112_mwait_addrs.size() < 8 && std::find(g_ro112_mwait_addrs.begin(), g_ro112_mwait_addrs.end(), a) == g_ro112_mwait_addrs.end()) g_ro112_mwait_addrs.push_back(a);
	}''')
# (c) sc112: LOAD_CONTEXT_REG_INDEX / LOAD_CONTEXT_REG tables
rep('''				if (type == 3 && ((h >> 8u) & 0xffu) == 0x69u && len >= 3) { // SET_CONTEXT_REG
					const uint32_t reg = b[i + 1] & 0xffffu;
					for (size_t k = 2; k < len; k++) {
						const uint32_t r = reg + static_cast<uint32_t>(k - 2), v = b[i + k];''',
    '''				std::vector<std::pair<uint32_t, uint32_t>> rv; // exp 0439 (tag sc112): (context register, value) of this packet
				const uint32_t op112 = (h >> 8u) & 0xffu;
				if (type == 3 && op112 == 0x69u && len >= 3)
					for (size_t k = 2; k < len; k++) rv.push_back({(b[i + 1] & 0xffffu) + static_cast<uint32_t>(k - 2), b[i + k]});
				if (type == 3 && (op112 == 0x9fu || op112 == 0x61u) && len >= 5) { // tag sc112: read as tg439 reads them
					const uint64_t ta    = (b[i + 1] & ~3u) | (static_cast<uint64_t>(b[i + 2] & 0xffffu) << 32u);
					const uint32_t cnt2  = b[i + 4] & 0x3fffu;
					const bool     pairs = op112 == 0x9fu && (b[i + 3] >> 31u) != 0;
					const uint32_t r0    = b[i + 3] & 0xffffu;
					const uint64_t src   = op112 == 0x61u ? ta + static_cast<uint64_t>(r0) * 4u : ta;
					const uint32_t dws   = pairs ? 2u * cnt2 : cnt2;
					if (ta != 0 && dws != 0 && dws <= 8192) {
						std::vector<uint32_t> t(dws);
						struct iovec          l {t.data(), dws * 4u}, rr {reinterpret_cast<void*>(src), dws * 4u};
						if (process_vm_readv(getpid(), &l, 1, &rr, 1, 0) == static_cast<ssize_t>(dws * 4u)) {
							if (pairs)
								for (uint32_t k = 0; k < cnt2; k++) rv.push_back({t[2 * k] & 0xffffu, t[2 * k + 1]});
							else
								for (uint32_t k = 0; k < cnt2; k++) rv.push_back({r0 + k, t[k]});
						}
					}
				}
				{
					for (const auto& [r, v]: rv) {''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkts112: patched', U)
