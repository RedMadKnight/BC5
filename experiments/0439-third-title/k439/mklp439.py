#!/usr/bin/env python3
# BC5 exp 0439 (tag lp439, 11-26, for the pin boot with LABEL_UC=2): a timeline of chosen labels, to answer "queue 24's
# release at 0x20000082e0: written, landed, seen by the waiter, with times". Default off; normal build only.
#   BC5_0439_LABEL_POLL=<hex,hex,...>  (e.g. 2000008000,20000082e0,20000080c0,20000080e0,20000081c0)
#   BC5_0439_LABEL_POLL_OUT=<file>     the record (default: no record even with the list set)
# (a) a host thread reads each listed 32-bit word every 100 us with process_vm_readv (a read that cannot fault) and writes
#     "t poll addr old new" on every change: when the value landed in memory as the CPU sees it (with LABEL_UC=2 every
#     guest mapping is MTYPE_UC, so the GPU's write is not held in its L2 for this read);
# (b) at each submit, the root and every chained piece (bc5::ib_chain::collect, as tg439 walks them) are read for
#     RELEASE_MEM (PKT3 0x49, address dwords 3-4, data dword 5; layout as wr439/tk439 read it) and WAIT_REG_MEM (PKT3 0x3C,
#     memory space: address dwords 2-3, reference dword 4, function dword 1 bits 2:0; Mesa src/amd/common/sid.h
#     PKT3_WAIT_REG_MEM 0x3C, WAIT_REG_MEM_EQUAL 3) whose address is listed: "t rel|wait ring kind dwords piece@dword addr
#     value/reference function": when a write and a wait were handed to the kernel.
# "Seen by the waiter" is then the watchdog record's head standing wait (xw439: the label, reference and value read at
# the hang): a waiter still standing on a label whose landed value meets its reference is a write the waiter did not see.
# Usage: python3 mklp439.py <d2/new>   (after mkdt439.py and mktg439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag lp439)' not in s and '(tag tg439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// exp 0439 (tag lp439): a timeline of listed labels (BC5_0439_LABEL_POLL, BC5_0439_LABEL_POLL_OUT; see mklp439.py)
struct Lp439 {
	std::vector<uint64_t> a;
	FILE*                 f = nullptr;
	std::mutex            mu;
	uint64_t              lines = 0;
};
static Lp439* lp439() {
	static Lp439* p = [] {
		const char* e = std::getenv("BC5_0439_LABEL_POLL");
		const char* o = std::getenv("BC5_0439_LABEL_POLL_OUT");
		if (e == nullptr || e[0] == 0 || o == nullptr || o[0] == 0) return static_cast<Lp439*>(nullptr);
		auto*       q = new Lp439;
		std::string s = e;
		for (size_t i = 0; i < s.size();) {
			size_t j = s.find(',', i);
			if (j == std::string::npos) j = s.size();
			if (j > i) q->a.push_back(std::strtoull(s.substr(i, j - i).c_str(), nullptr, 16) & ~3ull);
			i = j + 1;
		}
		q->f = std::fopen(o, "w");
		if (q->f == nullptr || q->a.empty()) return static_cast<Lp439*>(nullptr);
		std::fprintf(q->f, "# exp 0439 lp439: %zu labels, poll every 100 us; lines: t poll addr old new | t rel|wait ring kind dwords piece@dword addr value|reference function\n", q->a.size());
		std::fflush(q->f);
		std::fprintf(stderr, "[bc5] exp 0439 (tag lp439): polling %zu labels into %s\n", q->a.size(), o);
		std::thread([q] {
			pthread_setname_np(pthread_self(), "bc5-lp439");
			std::vector<uint32_t> last(q->a.size(), 0);
			std::vector<char>     have(q->a.size(), 0);
			while (true) {
				for (size_t k = 0; k < q->a.size(); k++) {
					uint32_t     v = 0;
					struct iovec l {&v, 4}, r {reinterpret_cast<void*>(q->a[k]), 4};
					if (process_vm_readv(getpid(), &l, 1, &r, 1, 0) != 4) continue;
					if (have[k] != 0 && v == last[k]) continue;
					std::lock_guard lk(q->mu);
					if (q->lines++ < 4000000) std::fprintf(q->f, "%.6f poll 0x%" PRIx64 " 0x%08x 0x%08x\n", timing_now(), q->a[k], have[k] != 0 ? last[k] : 0u, v);
					last[k] = v;
					have[k] = 1;
				}
				std::this_thread::sleep_for(std::chrono::microseconds(100));
				static uint64_t nf = 0;
				if ((++nf & 1023u) == 0) { std::lock_guard lk(q->mu); std::fflush(q->f); }
			}
		}).detach();
		return q;
	}();
	return p;
}
static void lp439_scan(const uint32_t* ib, uint32_t n, int ring, const char* kind) {
	Lp439* q = lp439();
	if (q == nullptr || ib == nullptr || n == 0 || !g_dev) return;
	std::vector<std::pair<const uint32_t*, uint32_t>> bufs;
	bufs.push_back({ib, n});
	{
		const auto pm = g_dev->sorted_mappings();
		if (pm != nullptr) {
			const auto cr = bc5::ib_chain::collect(ib, n, [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
			for (const auto& p: cr.pieces)
				if (p.src != ib) bufs.push_back({p.src, p.n});
		}
	}
	const double t = timing_now();
	for (size_t pi = 0; pi < bufs.size(); pi++) {
		const uint32_t* b = bufs[pi].first;
		const uint32_t  bn = bufs[pi].second;
		for (uint32_t i = 0; i < bn;) {
			const uint32_t h = b[i], typ = h >> 30u, cnt = (h >> 16u) & 0x3fffu;
			const uint32_t len = typ == 3 ? (cnt == 0x3fffu ? 1u : cnt + 2u) : (typ == 0 ? cnt + 2u : 1u);
			if (len > bn - i) break;
			const uint32_t op = (h >> 8u) & 0xffu;
			uint64_t       a = 0;
			const char*    what = nullptr;
			uint32_t       val = 0, fn = 0;
			if (typ == 3 && op == 0x49u && len >= 8) { a = (b[i + 3] & ~3ull) | (static_cast<uint64_t>(b[i + 4] & 0xffffu) << 32u); what = "rel"; val = b[i + 5]; }
			else if (typ == 3 && op == 0x3cu && len >= 7 && ((b[i + 1] >> 4u) & 1u) != 0) { a = (b[i + 2] & ~3ull) | (static_cast<uint64_t>(b[i + 3] & 0xffffu) << 32u); what = "wait"; val = b[i + 4]; fn = b[i + 1] & 7u; }
			if (what != nullptr && std::find(q->a.begin(), q->a.end(), a) != q->a.end()) {
				std::lock_guard lk(q->mu);
				if (q->lines++ < 4000000) std::fprintf(q->f, "%.6f %s %d %s %u %zu@%u 0x%" PRIx64 " 0x%08x %u\n", t, what, ring, kind, n, pi, i, a, val, fn);
			}
			i += len;
		}
	}
}
'''
SUB = "static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {\n\tif (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) {\n\t\treturn;\n\t}\n"
rep(SUB, "#ifndef BC5_LEAN\n" + CODE + "#endif\n" + SUB + "#ifndef BC5_LEAN\n\tlp439_scan(ib, num_dwords, ring, kind); // exp 0439 (tag lp439)\n#endif\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mklp439: patched', U)
