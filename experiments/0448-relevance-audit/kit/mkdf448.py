#!/usr/bin/env python3
# BC5 exp 0448 (tag df448), 2026-12-01: a compressed display surface at a flip that is NOT deferred. The unit only,
# after mktf448.py.
# RESULT, 2026-12-01 12:33 (the top session's run of the candidate that held this change): the third title ended at 3 s
# exactly as before, and the counted line below never printed. The hypothesis is NOT confirmed; this change is NOT in
# the title-free build. Kept for a later private build of the investigation.
# What was seen (the top session's runs of 12:00 to 12:08, read on the box): the third title, started with the same
# words twice, ends at 3 s with "compressed video-out read requires clean native GPU contents" when
# BC5_DIRECT_FLIP_DEFER is not set, and runs when it is. Nothing else differs between the two starts.
# What the code does (read): at the title's flip, dc439_flip decides whether the surface is plain. It reads the
# surface's DCC keys and the colour block the tracker remembered for it FIRST, and waits for the frame's jobs (drain)
# only later, just before its own decompress job. The tracker learns the block when a job is SUBMITTED; with
# submission chains the frame's last buffers are still in the chain when the title calls the flip. So the keys read
# are those of a frame the GPU has not finished, and the block may not be known yet: the function returns "no
# matching block", the present reads the surface as compressed, and the presenter stops the emulator.
# HYPOTHESIS, not shown by a run: that this early read is why the undeferred start fails (how the deferred flip avoids
# it was not found by reading). The normal build's new line below says, at each flip that is left compressed, why.
# The change, for every title, no word: the frame's jobs are submitted and finished BEFORE the keys and the block are
# read. A flip stands behind the buffers submitted before it; the function waited for them anyway, a few lines later.
# It acts only when a compressed display surface is registered (a title without one never gets here).
# Normal build only: one counted line per flip left compressed, with the reason.
# Usage: python3 mkdf448.py <dir with bc5LleAgc.cpp, mktf448.py applied>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkdf448.py <dir>'
P = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
assert 'df448' not in raw, 'bc5LleAgc.cpp: already applied'
assert 'tf448' in raw, 'bc5LleAgc.cpp: mktf448.py is not applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))

A = '''static void dc439_flip(int index) {
	if (dc439::mode() != 2 || !dc439::g_any.load()) return;
'''
assert s.count(A) == 1, 'the head of dc439_flip is found %d times, not once' % s.count(A)
assert s.index('static void drain();') < s.index(A), 'drain is not declared before dc439_flip'
s = s.replace(A, A + '''	// exp 0448 (tag df448): the frame's jobs are submitted and done BEFORE the surface's keys and its colour block are
	// read: a flip stands behind the buffers submitted before it. (The keys and the block were read first, and the
	// drain came only before the decompress job below: with buffers still in a chain the block was not known yet.)
	drain();
''')
B = '''	if (!s.block.valid || !s.block.dcc_enable() || s.block.base() != s.data) return; // no matching block: presented as before
'''
assert s.count(B) == 1, 'the block test of dc439_flip is found %d times, not once' % s.count(B)
s = s.replace(B, '''	if (!s.block.valid || !s.block.dcc_enable() || s.block.base() != s.data) { // no matching block: presented as before
#ifndef BC5_LEAN
		static std::atomic<uint64_t> df448_n {0}; // exp 0448 (tag df448)
		const uint64_t               k = df448_n++;
		if (k < 16 || (k & 1023u) == 0)
			std::fprintf(stderr, "[bc5] exp 0448 (tag df448): flip of index %d: the surface 0x%" PRIx64 " is left compressed (%s; %" PRIu64 " so far)\\n", index, s.data,
			             !s.block.valid ? "no colour block seen for it" : (!s.block.dcc_enable() ? "its colour block has DCC off" : "its colour block has another base"), k + 1);
#endif
		return;
	}
''')
assert (s.count('\n#if'), s.count('\n#endif')) == (n0[0] + 1, n0[1] + 1), 'the #if / #endif balance is not one pair more'
open(P, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkdf448: bc5LleAgc.cpp: dc439_flip waits for the frame before it reads the keys and the block')
