#!/usr/bin/env python3
# BC5 exp 0448 (tag un448): a third value for BC5_DIRECT_EAGER_GPU_WRITE (kit/THIRD-TITLE-SHARED.md). The unit only.
# The word today: "1" imports whole, at its map, every view of direct memory the title mapped GPU-writable (the third
# title needs that to start; on the first title it pins about 5 GiB the title mapped and never used, F924; the second
# title reaches the box's limit with it). New: "unnamed" imports at its map only a GPU-writable view the title gave NO
# name (no name, an empty name, or the host's own fill-in "anon") AND that covers at least one whole import chunk.
# Unset, "0" and "1" behave as before.
# What it is: a rule from the map call itself, with no title id and no name list. It imports a subset of what "1"
# imports, never more. It is a guess for a fourth title.
# "Covers at least one whole import chunk" (the top session's decision of 2026-12-01 10:02): the import works on chunks
# of kDChunk bytes (2 MiB) at fixed places of the direct file (the offset rounded down to a multiple of kDChunk), so a
# view covers a chunk when [offset, offset + size) holds one such chunk entirely. A view smaller than a chunk never
# does, whether it lies inside one chunk or straddles the boundary of two. A view of one chunk or more that is not
# aligned and holds no whole chunk (under two chunks long, across a boundary) does not either. Such views stay with the
# by-data import as before: their chunks are partly other maps' memory. The bound is the import's own constant, read
# from kDChunk, not a number of this rule. The second title maps thousands of unnamed 16 KiB pieces; the third title's
# two unnamed views are 618 MiB and 3.4 GiB.
# Read in lean and normal (the word already is). The normal build's one start line names the mode and the chunk.
# Usage: python3 mkun448.py <dir with bc5LleAgc.cpp>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkun448.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
assert 'un448' not in raw, name + ': already applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')

A = '''static bool mw439_on() {
	static const bool v = [] {
		const char* e  = std::getenv("BC5_DIRECT_EAGER_GPU_WRITE");
		const bool  on = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0439 (tag mw439): BC5_DIRECT_EAGER_GPU_WRITE=%d (1: GPU-writable direct views eager)\\n", on ? 1 : 0);
#endif
		return on;
	}();
	return v;
}
static bool mw439_eager(int prot, const char* name) {
	return mw439_on() && (prot & 0x20) != 0 && !bd412_name(name);
}
'''
B = '''// exp 0448 (tag un448): 0 off, 1 every GPU-writable view (as before), 2 "unnamed": only a GPU-writable view the title
// gave no name AND that covers at least one whole import chunk (mkun448.py). A smaller view, and a view that holds no
// whole chunk, stays with the by-data import.
static int mw439_mode() {
	static const int v = [] {
		const char* e = std::getenv("BC5_DIRECT_EAGER_GPU_WRITE");
		const int   m = e == nullptr ? 0 : ((e[0] == '1' && e[1] == 0) ? 1 : (std::strcmp(e, "unnamed") == 0 ? 2 : 0));
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0439 (tag mw439): BC5_DIRECT_EAGER_GPU_WRITE=%d (1: GPU-writable direct views eager; 2, the value unnamed: only those the title gave no name that cover at least one whole import chunk of %llu bytes, exp 0448)\\n", m, static_cast<unsigned long long>(kDChunk));
#endif
		return m;
	}();
	return v;
}
static bool mw439_unnamed(const char* name) { // no name, an empty one, or the host's fill-in for a map without a name
	return name == nullptr || name[0] == 0 || std::strcmp(name, "anon") == 0;
}
static bool mw439_chunk(uint64_t off, uint64_t size) { // [off, off + size) of the direct file holds one whole import chunk
	const uint64_t first = (off + kDChunk - 1) & ~(kDChunk - 1); // the first chunk boundary at or after the view's start
	return first >= off && size >= kDChunk && first - off <= size - kDChunk;
}
static bool mw439_eager(int prot, const char* name, uint64_t off, uint64_t size) {
	const int m = mw439_mode();
	return m != 0 && (prot & 0x20) != 0 && !bd412_name(name) && (m == 1 || (mw439_unnamed(name) && mw439_chunk(off, size)));
}
'''
C = 'const bool gw = mw439_eager(prot, name); // exp 0439 (tag mw439)'
C2 = 'const bool gw = mw439_eager(prot, name, offset, size); // exp 0439 (tag mw439); exp 0448: the view and its place'
assert s.count(A) == 1, 'the word\'s reader is found %d times, not 1' % s.count(A)
assert s.count('mw439_on()') == 2, 'mw439_on is used elsewhere: %d' % s.count('mw439_on()')
assert s.count(C) == 1, 'the reader\'s call is found %d times, not 1' % s.count(C)
assert s.index('constexpr uint64_t kDChunk') < s.index(A), 'kDChunk is not defined before the reader'
s = s.replace(A, B).replace(C, C2)
open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkun448: bc5LleAgc.cpp: the word\'s third value (unnamed views that cover a whole import chunk)')
