#!/usr/bin/env python3
# bake 0448f kitRq (tag pw448), on kitRp's unit e9817e4f: rule 2's write evidence widened to every place in the stream
# from which the GPU can learn an address it then writes. kitRp's records (20261203-174124, -174255) are two GPU write
# faults in GPU-writable maps that no label and no target had named: the second title in an "AMM" map, the third in its
# 3.4-GB unnamed map. Neither address was a V# that SET_SH_REG put into COMPUTE_USER_DATA (that is ud434's import and
# pr448's census, which named neither map). What reaches a shader and is not that:
#   - user data loaded from memory: LOAD_SH_REG (0x5f) and LOAD_SH_REG_INDEX's pair form (0x63), the third title's way
#     of setting every program (exp 0441, bc5/fp0439.hpp), and SET_SH_REG_INDEX (0x9b); every stage, not only compute;
#   - a 64-bit pointer in user data, and the descriptors and pointers in the table it points to (one level): a shader
#     loads its V#s from there (s_load) or writes through the pointer (global/flat stores);
#   - packets that write memory themselves: DMA_DATA's destination, COPY_DATA to memory, ATOMIC_MEM, EVENT_WRITE with an
#     address, COND_WRITE, MEM_SEMAPHORE, DUMP_CONST_RAM, STRMOUT_BUFFER_UPDATE.
# Each address found inside a GPU-writable direct map not yet promoted promotes it (pr448_promote, the map whole, before
# the submit). The rule cannot tell a read from a write: a buffer the GPU can name is a buffer it may write, as mw439
# assumed for the whole map; the map is promoted only once the stream names it. Image descriptors (T#) are left out by
# default (the texture heaps the rule is there to spare); BC5_0448_WRITE_SEEN=images counts them too.
# Word BC5_0448_WRITE_SEEN (std::getenv: lean too): on unless "0"; "0" is kitRp's pr448 as it was. No list, no size, no
# title id: the stream and the title's map calls. Normal only: one census line per map named by an image descriptor and
# not promoted, so the "images" question has a number.
# Packet layouts: Mesa src/amd/common/sid.h (PKT3_DMA_DATA, PKT3_COPY_DATA with COPY_DATA_DST_SEL 1/2/5 as WRITE_DATA's,
# PKT3_ATOMIC_MEM, PKT3_EVENT_WRITE, PKT3_COND_WRITE, PKT3_MEM_SEMAPHORE, PKT3_DUMP_CONST_RAM, PKT3_STRMOUT_BUFFER_UPDATE);
# TODO(verify) the dword positions of COND_WRITE, DUMP_CONST_RAM and STRMOUT_BUFFER_UPDATE against the PM4 document. T#:
# base address bits 39:8 in dword 0 and 47:40 in dword 1 bits 7:0, TYPE in dword 3 bits 31:28 (8 and up: an image);
# TODO(verify) against the RDNA2 ISA document's image resource table.
#   mkr448q.py <bc5LleAgc.cpp e9817e4f> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'e9817e4f', 'not the kitRp unit e9817e4f'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


OLD = r'''// exp 0448 (tag pr448): before a submit: the label writes of the buffer and of the pieces it reaches promote their maps
static void pr448_scan(const uint32_t* ib, uint32_t num_dwords) {
	if (!pr448_on() || !g_dev || ib == nullptr) return;
	auto one = [&](const uint32_t* src, uint32_t len) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3) {
				const uint32_t  op = (h >> 8u) & 0xffu;
				const uint32_t* w  = src + i;
				auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
				if (op == 0x49 && l >= 8 && ((w[2] >> 29u) == 1 || (w[2] >> 29u) == 2)) pr448_promote(addr(3, 4), "label write");
				else if (op == 0x47 && l >= 6 && ((w[3] >> 29u) == 1 || (w[3] >> 29u) == 2)) pr448_promote(addr(2, 3), "label write");
				else if (op == 0x37 && l >= 5 && (((w[1] >> 8u) & 0xfu) == 1 || ((w[1] >> 8u) & 0xfu) == 2 || ((w[1] >> 8u) & 0xfu) == 5)) pr448_promote(addr(2, 3), "memory write");
#ifndef BC5_LEAN
				else if ((op == 0x76 || op == 0x9b) && l >= 3 && (w[1] & 0xffffu) >= 0x240u && (w[1] & 0xffffu) < 0x250u)
					ud434::scan(w, l, [](uint64_t ba, uint64_t bn) { pr448_census(ba, bn); });
#endif
			}
			i += l;
		}
	};
	one(ib, num_dwords);
	if (const auto pm = g_dev->sorted_mappings(); pm != nullptr) {
		const auto cr = c105_collect(ib, num_dwords, *pm);
		for (const auto& q: cr.pieces)
			if (q.src != ib) one(q.src, static_cast<uint32_t>(q.n));
	}
}
'''

NEW = r'''// exp 0448 (tag pw448): see mkr448q.py. BC5_0448_WRITE_SEEN (std::getenv: lean too): on unless "0"; "images" also
// counts image descriptors. 0 off, 1 on, 2 on with images.
static int pw448_mode() {
	static const int v = [] {
		const char* e = std::getenv("BC5_0448_WRITE_SEEN");
		const int   m = (e != nullptr && e[0] == '0' && e[1] == 0) ? 0 : ((e != nullptr && std::strcmp(e, "images") == 0) ? 2 : 1);
		std::fprintf(stderr, "[bc5] exp 0448 (tag pw448): BC5_0448_WRITE_SEEN=%d (1: every address the stream gives the GPU promotes its GPU-writable map: user data from SET_SH_REG and LOAD_SH_REG, the tables its pointers name, the packets that write memory; 2: image descriptors too)\n", m);
		return m;
	}();
	return v;
}
// exp 0448 (tag pr448, pw448): before a submit: the addresses the GPU can write through promote their maps
static void pr448_scan(const uint32_t* ib, uint32_t num_dwords) {
	if (!pr448_on() || !g_dev || ib == nullptr) return;
	const int  pw   = pw448_mode();
	const auto pm   = g_dev->sorted_mappings();
	const auto vp   = pw != 0 ? direct_views(g_d[0]) : nullptr;
	std::set<uint64_t> done;   // pw448: the maps this scan has settled (promoted now or before, or not GPU-writable)
	std::set<uint64_t> tables; // pw448: the tables this scan has read
	// pw448: an address the GPU is given: promote its map when that is a GPU-writable direct map not promoted yet
	auto cand = [&](uint64_t a, const char* why, bool image) {
		if (a == 0 || (a >> 48u) != 0 || vp == nullptr) return;
		const auto&  views = vp->v;
		const DView* hit   = nullptr;
		if (vp->sorted) {
			const auto it = std::partition_point(views.begin(), views.end(), [a](const DView& v) { return v.va + v.size <= a; });
			if (it != views.end() && it->va <= a) hit = &*it;
		} else {
			for (const auto& v: views)
				if (v.va <= a && a < v.va + v.size) { hit = &v; break; }
		}
		if (hit == nullptr || !hit->gpuw || done.count(hit->va) != 0) return;
		if (image && pw != 2) {
#ifndef BC5_LEAN // exp 0448 (tag pw448): the census of maps named only by an image descriptor
			if (!pr448_is(hit->va)) {
				static std::mutex         mu;
				static std::set<uint64_t> seen;
				static uint64_t           mib = 0, maps = 0;
				std::lock_guard           lk(mu);
				if (seen.insert(hit->va).second) {
					mib += hit->size >> 20u;
					const uint64_t k = ++maps;
					if (k <= 32 || (k & (k - 1)) == 0)
						std::fprintf(stderr, "[bc5] exp 0448 (tag pw448): %" PRIu64 " GPU-writable maps named by an image descriptor and not promoted (%" PRIu64 " MiB in all); this one: 0x%" PRIx64 " %.1f MiB \"%s\" (%s at 0x%" PRIx64 ")\n", k, mib, hit->va,
						             static_cast<double>(hit->size) / 1048576.0, hit->name.c_str(), why, a);
				}
			}
#endif
			return;
		}
		done.insert(hit->va);
		pr448_promote(a, why);
	};
	// pw448: one descriptor quad or pointer pair at p (user data or a table): a V#, a T#, or a 64-bit pointer
	auto quad = [&](const uint32_t* p, const char* v_why, const char* t_why) {
		const uint32_t w0 = p[0], w1 = p[1], w3 = p[3];
		if ((w3 >> 30u) == 0) cand(static_cast<uint64_t>(w0) | (static_cast<uint64_t>(w1 & 0xffffu) << 32u), v_why, false); // a V#
		else if ((w3 >> 28u) >= 8u) cand((static_cast<uint64_t>(w0) << 8u) | (static_cast<uint64_t>(w1 & 0xffu) << 40u), t_why, true); // a T#
	};
	auto table = [&](uint64_t a) { // pw448: the table a user-data pointer names, one level, at most 4 KiB the GPU has mapped
		if (a == 0 || (a & 3u) != 0 || (a >> 48u) != 0 || pm == nullptr || !tables.insert(a).second) return;
		uint64_t bytes = 4096;
		while (bytes >= 16 && !covered_sorted(*pm, a, bytes)) bytes >>= 1u;
		if (bytes < 16) return;
		uint32_t t[1024];
		const auto* src = reinterpret_cast<const volatile uint32_t*>(a);
		const uint32_t n = static_cast<uint32_t>(bytes / 4);
		for (uint32_t k = 0; k < n; k++) t[k] = src[k];
		for (uint32_t k = 0; k + 1 < n; k += 2) cand(static_cast<uint64_t>(t[k]) | (static_cast<uint64_t>(t[k + 1]) << 32u), "pointer in a table a user-data pointer names", false);
		for (uint32_t k = 0; k + 3 < n; k += 4) quad(t + k, "V# in a table a user-data pointer names", "T# in a table a user-data pointer names");
	};
	// pw448: the user-data registers of every stage as the packets set them (pieces run in order)
	static thread_local uint32_t ud[0x250];
	static thread_local uint8_t  udset[0x250];
	std::memset(udset, 0, sizeof(udset));
	auto ud_write = [&](uint32_t r, uint32_t v) {
		if (r < 0x250u && ud434::stage_base(r) != ~0u) ud[r] = v, udset[r] = 1;
	};
	auto ud_scan = [&](uint32_t lo, uint32_t hi, const char* via) { // the stage quads and pairs that registers [lo, hi) touch
		char vwhy[96], twhy[96], pwhy[96];
		std::snprintf(vwhy, sizeof(vwhy), "V# in user data (%s)", via);
		std::snprintf(twhy, sizeof(twhy), "T# in user data (%s)", via);
		std::snprintf(pwhy, sizeof(pwhy), "pointer in user data (%s)", via);
		for (uint32_t r = lo; r < hi && r < 0x250u; r++) {
			const uint32_t b = ud434::stage_base(r);
			if (b == ~0u) continue;
			const uint32_t end = b == 0x240u ? 0x250u : b + 32u;
			const uint32_t q0  = b + ((r - b) & ~3u), p0 = b + ((r - b) & ~1u);
			if (((r - b) & 3u) == 0 || r == lo) {
				if (q0 + 4 <= end && udset[q0] && udset[q0 + 1] && udset[q0 + 3]) quad(ud + q0, vwhy, twhy);
			}
			if (((r - b) & 1u) == 0 || r == lo) {
				if (p0 + 2 <= end && udset[p0] && udset[p0 + 1] && (ud[p0 + 1] >> 16u) == 0) {
					const uint64_t a = static_cast<uint64_t>(ud[p0]) | (static_cast<uint64_t>(ud[p0 + 1]) << 32u);
					cand(a, pwhy, false);
					table(a);
				}
			}
		}
	};
	auto one = [&](const uint32_t* src, uint32_t len) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3) {
				const uint32_t  op = (h >> 8u) & 0xffu;
				const uint32_t* w  = src + i;
				auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
				if (op == 0x49 && l >= 8 && ((w[2] >> 29u) == 1 || (w[2] >> 29u) == 2)) pr448_promote(addr(3, 4), "label write");
				else if (op == 0x47 && l >= 6 && ((w[3] >> 29u) == 1 || (w[3] >> 29u) == 2)) pr448_promote(addr(2, 3), "label write");
				else if (op == 0x37 && l >= 5 && (((w[1] >> 8u) & 0xfu) == 1 || ((w[1] >> 8u) & 0xfu) == 2 || ((w[1] >> 8u) & 0xfu) == 5)) pr448_promote(addr(2, 3), "memory write");
				else if (pw != 0) { // exp 0448 (tag pw448)
					const uint32_t sel = (w[1] >> 8u) & 0xfu;
					if (op == 0x50 && l >= 7 && (((w[1] >> 20u) & 3u) == 0 || ((w[1] >> 20u) & 3u) == 3)) cand(addr(4, 5), "DMA_DATA destination", false);
					else if (op == 0x40 && l >= 6 && (sel == 1 || sel == 2 || sel == 5)) cand(addr(4, 5), "COPY_DATA destination", false);
					else if (op == 0x1e && l >= 4) cand(addr(2, 3), "ATOMIC_MEM", false);
					else if (op == 0x46 && l >= 4) cand(addr(2, 3), "EVENT_WRITE with an address", false);
					else if (op == 0x45 && l >= 9 && ((w[1] >> 8u) & 1u) != 0) cand(addr(6, 7), "COND_WRITE", false);
					else if (op == 0x39 && l >= 3) cand(addr(1, 2), "MEM_SEMAPHORE", false);
					else if (op == 0x83 && l >= 5) cand(addr(3, 4), "DUMP_CONST_RAM", false);
					else if (op == 0x34 && l >= 4) cand(addr(2, 3), "STRMOUT_BUFFER_UPDATE", false);
					else if ((op == 0x76 || op == 0x9b) && l >= 3) {
						const uint32_t r0 = w[1] & 0xffffu;
						for (uint32_t j = 0; j + 2 < l; j++) ud_write(r0 + j, w[2 + j]);
						ud_scan(r0, r0 + (l - 2), op == 0x76 ? "SET_SH_REG" : "SET_SH_REG_INDEX");
					} else if (op == 0x5f && l >= 5) { // LOAD_SH_REG: (register offset, count) pairs from base + 4 x offset (bc5/fp0439.hpp)
						const uint64_t a = addr(1, 2);
						for (uint32_t j = 3; j + 1 < l; j += 2) {
							const uint32_t ro = w[j] & 0xffffu, cnt = w[j + 1] & 0x3fffu;
							if (cnt == 0 || ro >= 0x250u || pm == nullptr || !covered_sorted(*pm, a + 4ull * ro, 4ull * cnt)) continue;
							const auto* t = reinterpret_cast<const volatile uint32_t*>(a);
							for (uint32_t k = 0; k < cnt && ro + k < 0x250u; k++) ud_write(ro + k, t[ro + k]);
							ud_scan(ro, ro + cnt, "LOAD_SH_REG");
						}
					} else if (op == 0x63 && l >= 5 && (w[3] >> 31u) != 0) { // LOAD_SH_REG_INDEX, pair form (bc5/fp0439.hpp)
						const uint64_t ta = addr(1, 2);
						const uint32_t tn = w[4] & 0x3fffu;
						if (ta != 0 && tn != 0 && tn <= 4096 && pm != nullptr && covered_sorted(*pm, ta, static_cast<uint64_t>(tn) * 8)) {
							const auto* t = reinterpret_cast<const volatile uint32_t*>(ta);
							for (uint32_t k = 0; k < tn; k++) ud_write(t[2 * k] & 0xffffu, t[2 * k + 1]);
							for (uint32_t k = 0; k < tn; k++) ud_scan(t[2 * k] & 0xffffu, (t[2 * k] & 0xffffu) + 1, "LOAD_SH_REG_INDEX");
						}
					}
				}
#ifndef BC5_LEAN
				if ((op == 0x76 || op == 0x9b) && l >= 3 && (w[1] & 0xffffu) >= 0x240u && (w[1] & 0xffffu) < 0x250u)
					ud434::scan(w, l, [](uint64_t ba, uint64_t bn) { pr448_census(ba, bn); });
#endif
			}
			i += l;
		}
	};
	one(ib, num_dwords);
	if (pm != nullptr) {
		const auto cr = c105_collect(ib, num_dwords, *pm);
		for (const auto& q: cr.pieces)
			if (q.src != ib) one(q.src, static_cast<uint32_t>(q.n));
	}
}
'''

rep(OLD, NEW)
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
