#!/usr/bin/env python3
# BC5 exp 0439 (tag tg439, 11-26, the top session's order after ZL6): what could have written each GPU-first chunk, from
# packets BC5 already parses. BC5_0439_DT_TGT=<file> (default off; rides on dt412_pass, so BC5_GUARD_DESC_TARGETS=1 or
# 2 must be set): at each submit, the root and every piece (bc5::ib_chain::collect, as xq439 walks them) are read for
#   (a) colour and depth targets and their metadata set through SET_CONTEXT_REG (0x69): CB_COLORn_BASE (+ _BASE_EXT), CB_COLORn_CMASK,
#       _FMASK, _DCC_BASE, DB_Z_WRITE_BASE / DB_STENCIL_WRITE_BASE (+ _HI), DB_HTILE_DATA_BASE; byte addresses from Mesa
#       src/amd/registers/gfx10.json (commit 0866ae70): CB_COLOR0_BASE 0x28c60 (target stride 0x3c), _CMASK 0x28c7c,
#       _FMASK 0x28c84, _DCC_BASE 0x28c94, CB_COLOR0_BASE_EXT 0x28e40 (stride 4), CB_COLOR0_ATTRIB2 0x28ec0 (stride 4;
#       MIP0_HEIGHT 13:0, MIP0_WIDTH 27:14, MAX_MIP 31:28), DB_HTILE_DATA_BASE 0x28014, DB_Z_WRITE_BASE 0x28050,
#       DB_STENCIL_WRITE_BASE 0x28054, DB_Z_WRITE_BASE_HI 0x28070, DB_STENCIL_WRITE_BASE_HI 0x28074 (BASE_HI 7:0); the
#       context register index of a SET_CONTEXT_REG is (address - 0x28000) / 4 (Mesa src/amd/common/sid.h
#       SI_CONTEXT_REG_OFFSET 0x00028000). Base registers hold the address >> 8. The span: a colour target's
#       MIP0_WIDTH x MIP0_HEIGHT x 16 bytes x 2 (an upper bound: the format and tiling are not decoded), every other
#       base 64 MiB (a bound); both written as such.
#   (b) every memory operand of a packet (bc5::policy::memory_operands, as k1f412 reads them: DMA_DATA, COPY_DATA,
#       WRITE_DATA, RELEASE_MEM, ...), reads and writes alike.
# Each (class, lo, hi) is written once with the time it was first seen: "t class kind dwords lo hi". The analysis joins
# these with the sampler's zgpu chunks offline. Diagnostics only, normal build; nothing is imported.
# Usage: python3 mktg439.py <d2/new>   (after mkdt439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag tg439)' not in s and '(tag dt439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// exp 0439 (tag tg439): colour/depth targets and packet operands per submit, BC5_0439_DT_TGT=<file> (see mktg439.py)
static void tg439_note(const char* cls, const char* kind, uint32_t n, uint64_t lo, uint64_t hi) {
	static const char* path = std::getenv("BC5_0439_DT_TGT");
	if (path == nullptr || path[0] == 0 || lo == 0 || hi <= lo) return;
	static std::mutex mu;
	static FILE* f = nullptr;
	static std::unordered_map<uint64_t, char> seen;
	std::lock_guard lk(mu);
	if (f == nullptr) {
		f = std::fopen(path, "w");
		if (f == nullptr) return;
		std::fprintf(f, "# exp 0439 tg439: t class kind dwords lo hi; classes cb (colour base, span W*H*16*2 bound), cbmeta (CMASK/FMASK/DCC, 64 MiB bound), db (depth/stencil write base, 64 MiB bound), htile (64 MiB bound), op (a packet memory operand)\n");
	}
	const uint64_t key = (lo * 0x9e3779b97f4a7c15ull) ^ hi ^ reinterpret_cast<uintptr_t>(cls);
	if (seen.size() > 400000 || !seen.emplace(key, 0).second) return;
	pr439_name(lo, hi); // exp 0439 (tag pr439): colour/depth targets and packet operands are rule 1's names
	std::fprintf(f, "%.3f %s %s %u 0x%" PRIx64 " 0x%" PRIx64 "\n", timing_now(), cls, kind, n, lo, hi);
	std::fflush(f);
}
static void tg439_scan(const uint32_t* ib, uint32_t n, const char* kind, const bc5::direct::MappingIndex* pm) {
	static const char* path = std::getenv("BC5_0439_DT_TGT");
	if (path == nullptr || path[0] == 0 || ib == nullptr || n == 0) return;
	std::vector<std::pair<const uint32_t*, uint32_t>> bufs;
	bufs.push_back({ib, n});
	if (pm != nullptr) {
		const auto cr = bc5::ib_chain::collect(ib, n, [pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
		for (const auto& q: cr.pieces)
			if (q.src != ib) bufs.push_back({q.src, q.n});
	}
	uint32_t cbase[8] = {}, cext[8] = {}, cattr2[8] = {};
	for (const auto& [b, bn]: bufs) {
		for (uint32_t i = 0; i < bn;) {
			const uint32_t h = b[i], typ = h >> 30u, cnt = (h >> 16u) & 0x3fffu;
			const uint32_t len = typ == 3 ? (cnt == 0x3fffu ? 1u : cnt + 2u) : (typ == 0 ? cnt + 2u : 1u);
			if (len > bn - i) break;
			const uint32_t op = (h >> 8u) & 0xffu;
			if (typ == 3) {
				for (const auto& [a, bytes]: bc5::policy::memory_operands(b + i, len)) tg439_note("op", kind, n, a & ~0xfffull, a + (bytes != 0 ? bytes : 4));
			}
			auto ctx = [&](uint32_t addr, uint32_t v) { // one context register write (its byte address, its value)
				if (addr >= 0x28c60u && addr < 0x28c60u + 8u * 0x3cu) {
					const uint32_t t = (addr - 0x28c60u) / 0x3cu, o = (addr - 0x28c60u) % 0x3cu;
					if (o == 0) cbase[t] = v;
					else if (o == 0x1c || o == 0x24 || o == 0x34) tg439_note("cbmeta", kind, n, static_cast<uint64_t>(v) << 8u, (static_cast<uint64_t>(v) << 8u) + (64ull << 20u));
				} else if (addr >= 0x28e40u && addr < 0x28e60u) cext[(addr - 0x28e40u) / 4u] = v & 0xffu;
				else if (addr >= 0x28ec0u && addr < 0x28ee0u) cattr2[(addr - 0x28ec0u) / 4u] = v;
				else if (addr == 0x28050u || addr == 0x28054u) tg439_note("db", kind, n, static_cast<uint64_t>(v) << 8u, (static_cast<uint64_t>(v) << 8u) + (64ull << 20u));
				else if (addr == 0x28014u) tg439_note("htile", kind, n, static_cast<uint64_t>(v) << 8u, (static_cast<uint64_t>(v) << 8u) + (64ull << 20u));
			};
			if (typ == 3 && op == 0x69 && len >= 3) { // SET_CONTEXT_REG
				const uint32_t r0 = b[i + 1] & 0xffffu;
				for (uint32_t k = 2; k < len; k++) ctx(0x28000u + (r0 + (k - 2)) * 4u, b[i + k]);
			}
			// 11-26 (PM1's record: the title binds its context registers through tables, 79 LOAD_CONTEXT_REG_INDEX and 6
			// LOAD_CONTEXT_REG in one dcb, no SET_CONTEXT_REG): LOAD_CONTEXT_REG_INDEX (Mesa sid.h PKT3 0x9F) read as dt412
			// reads LOAD_SH_REG_INDEX (0x63): table address dwords 1-2 (lo & ~3, hi & 0xffff); dword 3 bit 31 set = a table of
			// (register offset, value) pairs, count in dword 4 bits 13:0; bit 31 clear = consecutive values from register
			// offset dword 3 bits 15:0, count dword 4 bits 13:0. LOAD_CONTEXT_REG (PKT3 0x61): base dwords 1-2, register
			// offset dword 3, count dword 4, the values at base + offset * 4. TODO(verify) both layouts against a public PM4
			// reference (PAL's pm4 packet headers) before this goes into docs. The table is read with process_vm_readv on our
			// own pid (an unreadable table is skipped).
			if (typ == 3 && (op == 0x9fu || op == 0x61u) && len >= 5) {
				const uint64_t ta = (b[i + 1] & ~3u) | (static_cast<uint64_t>(b[i + 2] & 0xffffu) << 32u);
				const uint32_t cnt2 = b[i + 4] & 0x3fffu;
				const bool     pairs = op == 0x9fu && (b[i + 3] >> 31u) != 0;
				const uint32_t r0 = b[i + 3] & 0xffffu;
				const uint64_t src = op == 0x61u ? ta + static_cast<uint64_t>(r0) * 4u : ta;
				const uint32_t dws = pairs ? 2u * cnt2 : cnt2;
				if (ta != 0 && dws != 0 && dws <= 8192) {
					std::vector<uint32_t> t(dws);
					struct iovec l {t.data(), dws * 4u}, r {reinterpret_cast<void*>(src), dws * 4u};
					if (process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(dws * 4u)) {
						if (pairs)
							for (uint32_t k = 0; k < cnt2; k++) ctx(0x28000u + (t[2 * k] & 0xffffu) * 4u, t[2 * k + 1]);
						else
							for (uint32_t k = 0; k < cnt2; k++) ctx(0x28000u + (r0 + k) * 4u, t[k]);
					}
				}
			}
			i += len;
		}
	}
	for (int t = 0; t < 8; t++) {
		if (cbase[t] == 0) continue;
		const uint64_t a = (static_cast<uint64_t>(cbase[t]) << 8u) | (static_cast<uint64_t>(cext[t]) << 40u);
		const uint64_t w = ((cattr2[t] >> 14u) & 0x3fffu) + 1u, hh = (cattr2[t] & 0x3fffu) + 1u;
		uint64_t span = w * hh * 16u * 2u;
		if (cattr2[t] == 0 || span > (256ull << 20u)) span = 256ull << 20u;
		tg439_note("cb", kind, n, a, a + span);
	}
}
'''
rep("static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n",
    CODE + "static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {\n")
rep("\tconst int mode = dt412::mode();\n\tif (mode == 0 || ib == nullptr || n == 0 || !g_dev) return;\n",
    "\tconst int mode = dt412::mode();\n\tif (mode == 0 || ib == nullptr || n == 0 || !g_dev) return;\n"
    "\t{ // exp 0439 (tag tg439)\n\t\tconst auto tg_pm = g_dev->sorted_mappings();\n\t\ttg439_scan(ib, n, kind, tg_pm.get());\n\t}\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mktg439: patched', U)
