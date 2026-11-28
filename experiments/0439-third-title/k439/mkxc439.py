#!/usr/bin/env python3
# BC5 exp 0439 (tag xc439, 11-25 evening): xh439 reaches the waits inside called IBs. The 20-min rides (HR1, HR2) showed
# that xh439 never holds the waits that time out. xh_find_cut walks only the top level or the chain-flattened copy;
# ib_chain::flatten follows chains (bit 20) and leaves calls in place; and the labels whose soft-CP waits time out are
# waited on inside the 103-dword dcb's IB targets (ctr439).
# With BC5_0439_XH_CALLS=1 (default off), xh439's own copy of a title dcb lays each call out in place: the
# INDIRECT_BUFFER (0x3f, bit 20 clear) packet is replaced by its target's body, the target's own chains followed as
# ib_chain::flatten follows them. xh_find_cut then sees the waits inside, and a cut there goes the same way as any
# other: piece_check, submit_split, chain_flush, the tail held.
# Not laid out, and kept as the call packet (counted):
#   - a call after a COND_EXEC or a SET_PREDICATION in the buffer (a COND_EXEC's dword count, or a predicate that skips
#     the whole call, would no longer mean the same);
#   - a target that is unmapped, empty, refused by flatten, or would take the copy past kMaxFlatDwords;
#   - INDIRECT_BUFFER_CNST (0x33, the constant engine).
# Calls inside a target are left as they are (one level). When nothing is laid out, the buffer is the one xh439 had
# before. The no-cut path still submits the guest's own buffer, as before.
# Usage: python3 mkxc439.py <d2/new>   (after mkxh439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag xc439)' not in s and '(tag xh439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// ---- exp 0439 (tag xc439): xh439's copy with calls laid out in place (see mkxc439.py) ----
static bool xc_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_XH_CALLS");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0439 (tag xc439): BC5_0439_XH_CALLS=%d (calls laid out in xh439's copy)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
// true when at least one call was laid out (out holds the new buffer)
template <typename Mapped>
static bool xc_inline(const uint32_t* src, uint32_t n, const Mapped& mapped, std::vector<uint32_t>& out) {
	out.clear();
	bool any = false, gate = false; // gate: a COND_EXEC or SET_PREDICATION seen; no call after it is laid out
	std::vector<uint32_t>               tflat;
	std::vector<bc5::ib_chain::FlatSeg> tsegs;
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = src[i], type = h >> 30u;
		uint32_t       l = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
		if (i + l > n) { out.insert(out.end(), src + i, src + n); break; }
		const uint32_t op = (h >> 8u) & 0xffu;
		if (type == 3 && (op == 0x22 || op == 0x20)) gate = true;
		if (type == 3 && op == 0x3f && l >= 4 && !bc5::ib_chain::is_chain(src[i + 3])) {
			const uint64_t a  = (static_cast<uint64_t>(src[i + 1]) & ~3ull) | (static_cast<uint64_t>(src[i + 2] & 0xffu) << 32u);
			const uint32_t tn = src[i + 3] & 0xfffffu;
			bool           done = false;
			if (gate) {
#ifndef BC5_LEAN
				g_xh.calls_kept[0]++;
#endif
			} else if (a == 0 || tn == 0 || !mapped(a, static_cast<uint64_t>(tn) * 4)) {
#ifndef BC5_LEAN
				g_xh.calls_kept[1]++;
#endif
			} else {
				const uint32_t* t   = reinterpret_cast<const uint32_t*>(a);
				const auto      fr  = bc5::ib_chain::flatten(std::span<const uint32_t>(t, tn), mapped, tflat, tsegs);
				const uint32_t* body = fr == bc5::ib_chain::FlatResult::Flattened ? tflat.data() : t;
				const size_t    bn   = fr == bc5::ib_chain::FlatResult::Flattened ? tflat.size() : tn;
				if (fr == bc5::ib_chain::FlatResult::Refused || out.size() + bn + (n - i) > bc5::ib_chain::kMaxFlatDwords) {
#ifndef BC5_LEAN
					g_xh.calls_kept[2]++;
#endif
				} else {
					out.insert(out.end(), body, body + bn);
					any  = true;
					done = true;
#ifndef BC5_LEAN
					g_xh.calls_laid++;
#endif
				}
			}
			if (!done) out.insert(out.end(), src + i, src + i + l);
			i += l;
			continue;
		}
		out.insert(out.end(), src + i, src + i + l);
		i += l;
	}
	return any;
}
'''

# counters and their report
rep("flattened = 0, flat_refused = 0;", "flattened = 0, flat_refused = 0, calls_laid = 0, calls_kept[3] = {}, cut_in_call_dcbs = 0; // xc439: kept after a gate, unmapped, refused/too big")
rep('"); held now %zu\\n",', '"); held now %zu; xc439: calls laid out %" PRIu64 ", kept (after COND_EXEC/predication %" PRIu64 ", unmapped %" PRIu64 ", refused or too big %" PRIu64 "), dcbs with a call laid out %" PRIu64 "\\n",')
rep("g_xh.flip_hist[3], g_xh_held.size());", "g_xh.flip_hist[3], g_xh_held.size(), g_xh.calls_laid, g_xh.calls_kept[0], g_xh.calls_kept[1], g_xh.calls_kept[2], g_xh.cut_in_call_dcbs);")
# the code, before xh_dcb
rep("static void xh_dcb(const uint32_t* ib, uint32_t num_dwords) {\n", CODE + "static void xh_dcb(const uint32_t* ib, uint32_t num_dwords) {\n")
# xh_dcb: after the chain flatten, lay the calls out in place
rep("#ifndef BC5_LEAN\n\t\telse if (fr == bc5::ib_chain::FlatResult::Refused) g_xh.flat_refused++;\n#endif\n\t}\n",
    "#ifndef BC5_LEAN\n\t\telse if (fr == bc5::ib_chain::FlatResult::Refused) g_xh.flat_refused++;\n#endif\n"
    "\t\tif (xc_on() && xc_inline(b, n, [&pm](uint64_t a, uint64_t bytes) { return covered_sorted(*pm, a, bytes); }, inl)) { // exp 0439 (tag xc439)\n"
    "\t\t\tb = inl.data();\n"
    "\t\t\tn = static_cast<uint32_t>(inl.size());\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\tg_xh.cut_in_call_dcbs++;\n"
    "#endif\n"
    "\t\t}\n"
    "\t}\n")
rep("\tstd::vector<uint32_t>              flat;\n\tstd::vector<bc5::ib_chain::FlatSeg> segs;\n\tconst uint32_t*                    b = ib;\n",
    "\tstd::vector<uint32_t>              flat;\n\tstd::vector<uint32_t>              inl; // exp 0439 (tag xc439)\n\tstd::vector<bc5::ib_chain::FlatSeg> segs;\n\tconst uint32_t*                    b = ib;\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkxc439: patched', U)
