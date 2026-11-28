#!/usr/bin/env python3
# BC5 exp 0439 (tag rm439, 11-27, the top session's candidate (a) after LUt3): label releases to memory, not to GPU L2.
# LUt3 (priv104 lean, the ten-ring module): a cycle through the frame label's cache line. In k10's kept dcb #8868, in
# execution order: root 1603 the last full GL2 write-back (ACQUIRE_MEM GCR 0xc3e1), root 1627 RELEASE_MEM 0x2000008000
# DST_SEL TC_L2, piece 20 dword 0 RELEASE_MEM 0x2000008020 TC_L2 (the same 64-byte line), piece 85 dword 22 WAIT_REG_MEM
# on 0x20000081c0 (q40's release); every ACQUIRE_MEM between them is a ranged GL2_WB over other ranges. heads.txt: q24
# polls 0x2000008000 and q40 polls 0x2000008020 with the CPU reading the old values in both words; the dcb waits for q40.
# The releases sat in GL2 and the compute rings' memory polls did not see them (inferred from the stall; TODO(verify):
# exp 0443's title-free test).
# BC5_0439_REL_MEM (every build; the top session's rule for the test period: on in the pinned layout, "0" off, "1" on anywhere): at every submit, before the kernel call, every RELEASE_MEM that writes
# data (DATA_SEL, dword 2 bits 31:29, not 0) with DST_SEL TC_L2 (dword 2 bits 17:16 == 1) gets DST_SEL MEM (0), in the
# root and in every chained or called piece (c105's walk), in place in guest memory (as fp439's rewrite of pieces).
# DST_SEL: Mesa src/amd/common/sid.h EOP_DST_SEL_MEM 0, EOP_DST_SEL_TC_L2 1 (field at bit 16 of dword 2). The packet's
# length and everything else are unchanged. EVENT_WRITE_EOP likewise in its dword 3 (Mesa 0866ae7 src/amd/common/sid.h:157-167, the
# EOP_DST_SEL/INT_SEL/DATA_SEL fields shared by EVENT_WRITE_EOP and RELEASE_MEM; ac_cmdbuf_cp.c:542-545 emits them in EVENT_WRITE_EOP's
# dword 3 with the address's high bits). This title emits none: k10's kept dcb #8868 (166 pieces) and acb #8869: 0 EVENT_WRITE_EOP, 163 RELEASE_MEM. Normal build: root and piece counts every
# 10 s (per frame = the 10-s step over that period's flips).
# Usage: python3 mkrm106.py <d2/new>   (after mkc105.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag rm439)' not in s and '(tag c105)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''	std::shared_ptr<const bc5::direct::MappingIndex> maps_p = g_dev->sorted_mappings();
#ifndef BC5_LEAN
	if (srb439::g_recording.load(std::memory_order_relaxed)) {''', '''	std::shared_ptr<const bc5::direct::MappingIndex> maps_p = g_dev->sorted_mappings();
	{ // exp 0439 (tag rm439): label RELEASE_MEMs to memory (see mkrm106.py)
		static const bool rm = [] {
			const char* e = std::getenv("BC5_0439_REL_MEM"); // on in the pinned layout unless "0"; "1" on anywhere (the stock proof)
			const bool  v = e != nullptr ? (e[0] == '1' && e[1] == 0) : p443_pinned();
#ifndef BC5_LEAN
			std::fprintf(stderr, "[bc5] exp 0439 (tag rm439): BC5_0439_REL_MEM=%d (data-writing RELEASE_MEMs DST_SEL MEM instead of TC_L2, root and pieces)\\n", v ? 1 : 0);
#endif
			return v;
		}();
		if (rm && maps_p != nullptr) {
			auto one = [](const uint32_t* cb, size_t n) { // RELEASE_MEM: DATA_SEL/DST_SEL in dword 2; EVENT_WRITE_EOP: in dword 3 (policy.cpp's data_cntl
			                                              // rule; Mesa sid.h:157-167 and ac_cmdbuf_cp.c:542-545, commit 0866ae7)
				uint32_t* b = const_cast<uint32_t*>(cb); // guest memory, rewritten in place before the kernel call (as fp439)
				size_t    k = 0;
				for (size_t i = 0; i < n;) {
					const uint32_t h = b[i], type = h >> 30u;
					size_t         len = 1;
					if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
					if (i + len > n) break;
					const uint32_t op = (h >> 8u) & 0xffu;
					if (type == 3 && ((op == 0x49u && len >= 6) || (op == 0x47u && len >= 5))) {
						const size_t   dc = op == 0x49u ? 2 : 3;
						const uint32_t d  = b[i + dc];
						if (((d >> 29u) & 7u) != 0 && ((d >> 16u) & 3u) == 1u) { b[i + dc] = d & ~(3u << 16u); k++; }
					}
					i += len;
				}
				return k;
			};
			const auto cr = c105_collect(ib, num_dwords, *maps_p);
			const size_t k_root = one(ib, num_dwords);
			size_t       k      = k_root;
			for (const auto& q: cr.pieces)
				if (q.src != ib) k += one(q.src, q.n);
#ifndef BC5_LEAN
			static std::atomic<uint64_t> n_root {0}, n_piece {0}, t_last {0};
			n_root += k_root;
			n_piece += k - k_root;
			uint64_t       tl  = t_last.load();
			const uint64_t now = SoftCp::now_ns();
			if (now - tl >= 10'000'000'000ull && t_last.compare_exchange_strong(tl, now))
				std::fprintf(stderr, "[bc5] exp 0439 (tag rm439): at %.0f s: label releases given DST_SEL MEM so far: root %" PRIu64 ", pieces %" PRIu64 "\\n", timing_now(), n_root.load(), n_piece.load());
#else
			(void)k;
#endif
		}
	}
#ifndef BC5_LEAN
	if (srb439::g_recording.load(std::memory_order_relaxed)) {''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkrm106: patched', U)
