#!/usr/bin/env python3
# BC5 exp 0439 (tag cw107, 11-27, after LUu11): the CPU's writes into guest memory by the soft CP, recorded for the fault.
# LUu11 (priv106 lean): q16's acb stood (hardware IB_RPTR = its root+141) on WAIT_REG_MEM == 1 at 0x20135fa6e0 while the
# CPU read 0. The question to settle: did BC5's CPU write that word? In the unit the CPU writes guest memory as the soft
# CP's execution of title packets: write_timestamp_or_data (RELEASE_MEM / EOP data), write_data (WRITE_DATA to memory),
# copy_data (COPY_DATA to memory) and r3gpu_cond_write (COND_WRITE). (The flip-label clears write BC5's own g_labels, not
# guest memory; e11's replay of lost writes runs only after a GPU reset.)
# Both builds, no switch: each such store also goes into a ring of the last 1,024 (address, value, time, site, thread
# name), and the fault record (fr412) writes the ring as cpuwrites.txt, oldest first (matching its addresses against
# heads.txt's standing waits is left to the reader). Cost: an atomic increment and a
# 40-byte store per soft-CP write.
# Usage: python3 mkcw107.py <d2/new>   (after mkrp107.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag cw107)' not in s and '(tag rp107)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


RING = r'''// exp 0439 (tag cw107): the soft CP's writes into guest memory, the last 1,024 (see mkcw107.py)
struct Cw107 {
	uint64_t addr, value, t;
	uint32_t site;
	char     thr[12];
};
static Cw107                 g_cw107[1024];
static std::atomic<uint64_t> g_cw107_n {0};
static inline void cw107(uint64_t addr, uint64_t value, uint32_t site) {
	const uint64_t k = g_cw107_n.fetch_add(1, std::memory_order_relaxed);
	Cw107&         e = g_cw107[k & 1023u];
	e.addr = addr; e.value = value; e.t = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count()); e.site = site;
	pthread_getname_np(pthread_self(), e.thr, sizeof(e.thr));
}
static const char* cw107_site(uint32_t s) {
	switch (s) {
		case 1: return "release/eop data";
		case 2: return "write_data";
		case 3: return "copy_data";
		case 4: return "cond_write";
		default: return "?";
	}
}
'''
rep('''static void r3gpu_cond_write(const uint32_t* buf, uint32_t at, uint32_t len) {''',
    RING + '''static void r3gpu_cond_write(const uint32_t* buf, uint32_t at, uint32_t len) {''')
rep('''	if (hit) *reinterpret_cast<volatile uint32_t*>(dst) = p[8];''',
    '''	if (hit) { *reinterpret_cast<volatile uint32_t*>(dst) = p[8]; cw107(dst, p[8], 4); } // tag cw107''')
rep('''		case 1: *reinterpret_cast<volatile uint32_t*>(address) = lo; break;
		case 2:
			*reinterpret_cast<volatile uint64_t*>(address) = lo | (static_cast<uint64_t>(hi) << 32u);
			break;''', '''		case 1: *reinterpret_cast<volatile uint32_t*>(address) = lo; cw107(address, lo, 1); break; // tag cw107
		case 2:
			*reinterpret_cast<volatile uint64_t*>(address) = lo | (static_cast<uint64_t>(hi) << 32u);
			cw107(address, lo | (static_cast<uint64_t>(hi) << 32u), 1); // tag cw107
			break;''')
rep('''			if (is64) {
				*reinterpret_cast<volatile uint64_t*>(a) = value;
			} else {
				*reinterpret_cast<volatile uint32_t*>(a) = static_cast<uint32_t>(value);
			}
			break;''', '''			if (is64) {
				*reinterpret_cast<volatile uint64_t*>(a) = value;
			} else {
				*reinterpret_cast<volatile uint32_t*>(a) = static_cast<uint32_t>(value);
			}
			cw107(a, value, 3); // tag cw107
			break;''')
rep('''	for (uint32_t i = 0; i < n; i++) {
		if (one_addr) {
			*d = p[4 + i];
		} else {
			d[i] = p[4 + i];
		}
	}''', '''	for (uint32_t i = 0; i < n; i++) {
		if (one_addr) {
			*d = p[4 + i];
		} else {
			d[i] = p[4 + i];
		}
		cw107(one_addr ? a : a + 4ull * i, p[4 + i], 2); // tag cw107
	}''')
# the fault record writes it (after heads.txt in lean, at the same place in normal)
rep('''	if (FILE* f = std::fopen((dir + "/record.txt").c_str(), "w")) {
		std::fprintf(f, "BC5 GPU fault record (exp 0412, tag fr412).''', '''	if (FILE* f = std::fopen((dir + "/cpuwrites.txt").c_str(), "w")) { // exp 0439 (tag cw107)
		const uint64_t n = SoftCp::g_cw107_n.load();
		const uint64_t t1 = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count());
		std::fprintf(f, "BC5 exp 0439 (tag cw107): the soft CP's last CPU writes into guest memory (%" PRIu64 " in this run; up to 1,024 shown, oldest first; age = before this record)\\n", n);
		for (uint64_t k = n > 1024 ? n - 1024 : 0; k < n; k++) {
			const SoftCp::Cw107& e = SoftCp::g_cw107[k & 1023u];
			std::fprintf(f, "age %.6f s  %-16s  thread %-12.12s  0x%" PRIx64 " <- 0x%" PRIx64 "\\n", static_cast<double>(t1 - e.t) / 1e9, SoftCp::cw107_site(e.site), e.thr, e.addr, e.value);
		}
		std::fclose(f);
	}
	if (FILE* f = std::fopen((dir + "/record.txt").c_str(), "w")) {
		std::fprintf(f, "BC5 GPU fault record (exp 0412, tag fr412).''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkcw107: patched', U)
