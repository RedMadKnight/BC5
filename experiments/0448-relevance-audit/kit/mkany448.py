#!/usr/bin/env python3
# BC5 exp 0448 (tag an448), 2026-12-01: step (b) of kit/UNIFIED-MEMORY.md as a TEST value. The unit only, on the
# title-free build (mktf448.py applied: unit 882f1d04).
# BC5_DIRECT_EAGER_GPU_WRITE gets a fourth value, "any": a view of direct memory is imported whole at its map when its
# map call gave the GPU ANY access (one of the protection bits 0x10, 0x20, 0x40, 0x80), not only write (0x20). The
# default row stays "1"; "0", "1" and "unnamed" behave as before. Bits 0x40 and 0x80 have no public source in this
# repository (TODO(verify)); what is known is measured: the GPU references views mapped with those two bits alone
# (the inventory's section G1).
# Normal build only (tag an448): at most once a second, when it changed, one line with the direct views by their map
# call: how many and how many MiB are GPU-writable, have a GPU bit without write, have none, and how many are imported
# at their map under the mode in force. It is counted while the view table is built, which already walks every view;
# no walk of its own, no lock of its own (the table is built under its mutex).
# Usage: python3 mkany448.py <dir with bc5LleAgc.cpp>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkany448.py <dir>'
P = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
assert 'an448' not in raw, 'bc5LleAgc.cpp: already applied'
assert 'tf448' in raw, 'bc5LleAgc.cpp: not the title-free build (mktf448.py)'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))


def rep(a, b, what):
    global s
    assert s.count(a) == 1, '%s: found %d times, not once' % (what, s.count(a))
    s = s.replace(a, b)


rep('''		const int   m = e == nullptr ? 0 : ((e[0] == '1' && e[1] == 0) ? 1 : (std::strcmp(e, "unnamed") == 0 ? 2 : 0));
''', '''		const int   m = e == nullptr ? 0 : ((e[0] == '1' && e[1] == 0) ? 1 : (std::strcmp(e, "unnamed") == 0 ? 2 : (std::strcmp(e, "any") == 0 ? 3 : 0))); // exp 0448 (tag an448): 3, the value any
''', 'the mode')
rep('''only those the title gave no name that cover at least one whole import chunk of %llu bytes, exp 0448)\\n",''',
    '''only those the title gave no name that cover at least one whole import chunk of %llu bytes, exp 0448; 3, the value any: every view with a GPU protection bit, exp 0448 step b)\\n",''', 'the start line')
rep('''	return m != 0 && (prot & 0x20) != 0 && !bd412_name(name) && (m == 1 || (mw439_unnamed(name) && mw439_chunk(off, size)));
}
''', '''	if (m == 3) return (prot & 0xf0) != 0 && !bd412_name(name); // exp 0448 (tag an448): any GPU bit of the map call
	return m != 0 && (prot & 0x20) != 0 && !bd412_name(name) && (m == 1 || (mw439_unnamed(name) && mw439_chunk(off, size)));
}
#ifndef BC5_LEAN
// exp 0448 (tag an448): the direct views by their map call, counted while the view table is built (under its mutex).
namespace an448 {
static uint64_t g_n[4] = {}, g_b[4] = {}, g_last[8] = {}; // 0 GPU-writable, 1 a GPU bit without write, 2 no GPU bit, 3 imported at the map
static int64_t  g_sec = 0;
} // namespace an448
static void an448_count(int prot, uint64_t size, bool at_map) {
	const int c = (prot & 0x20) != 0 ? 0 : ((prot & 0xf0) != 0 ? 1 : 2);
	an448::g_n[c]++;
	an448::g_b[c] += size;
	if (at_map) {
		an448::g_n[3]++;
		an448::g_b[3] += size;
	}
}
// Called at the start of a build: the line for the table built before, if it changed and a second has passed.
static void an448_begin() {
	uint64_t now[8];
	for (int k = 0; k < 4; k++) {
		now[k]     = an448::g_n[k];
		now[4 + k] = an448::g_b[k];
	}
	const int64_t sec = static_cast<int64_t>(std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count());
	if (now[0] + now[1] + now[2] != 0 && std::memcmp(now, an448::g_last, sizeof(now)) != 0 && sec != an448::g_sec) {
		std::memcpy(an448::g_last, now, sizeof(now));
		an448::g_sec = sec;
		std::fprintf(stderr, "[bc5] exp 0448 (tag an448): direct views by the map call: GPU-writable %llu (%.1f MiB), a GPU bit without write %llu (%.1f MiB), no GPU bit %llu (%.1f MiB); imported at the map %llu (%.1f MiB); mode %d\\n",
		             static_cast<unsigned long long>(now[0]), static_cast<double>(now[4]) / 1048576.0, static_cast<unsigned long long>(now[1]), static_cast<double>(now[5]) / 1048576.0,
		             static_cast<unsigned long long>(now[2]), static_cast<double>(now[6]) / 1048576.0, static_cast<unsigned long long>(now[3]), static_cast<double>(now[7]) / 1048576.0, mw439_mode());
	}
	for (int k = 0; k < 4; k++) an448::g_n[k] = an448::g_b[k] = 0;
}
#endif
''', 'the test')
rep('''static std::vector<DView> direct_views_build(const DState& S) {
	std::vector<DView> v;
	if (S.kind == 0) {
''', '''static std::vector<DView> direct_views_build(const DState& S) {
	std::vector<DView> v;
	if (S.kind == 0) {
#ifndef BC5_LEAN
		an448_begin(); // exp 0448 (tag an448)
#endif
''', 'the build head')
rep('''				const bool gw = mw439_eager(prot, name, offset, size); // exp 0439 (tag mw439); exp 0448: the view and its place
''', '''				const bool gw = mw439_eager(prot, name, offset, size); // exp 0439 (tag mw439); exp 0448: the view and its place
#ifndef BC5_LEAN
				an448_count(prot, size, gw); // exp 0448 (tag an448)
#endif
''', 'the view line')
assert (s.count('\n#if'), s.count('\n#endif')) == (n0[0] + 3, n0[1] + 3), 'the #if / #endif balance is not three pairs more'
open(P, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkany448: bc5LleAgc.cpp: the value any of BC5_DIRECT_EAGER_GPU_WRITE, and the views line')
