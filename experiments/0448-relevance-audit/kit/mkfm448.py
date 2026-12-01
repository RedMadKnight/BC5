#!/usr/bin/env python3
# BC5 exp 0448 (tag fm448), 2026-12-01: a compressed display surface at a flip that is NOT deferred: the line that
# decides why the presenter reads it compressed, and the candidate fix behind its own switch. On the title-free build
# (mktf448.py applied: unit 882f1d04; videoOut.cpp 11f5e977). Two files.
# What is known (kit/TITLE-FREE-INVENTORY.md, section I): with flips not deferred the third title ends at 3 s, the
# presenter refusing a compressed surface; the order change of mkdf448.py did not help and its line never printed, so
# every flip of those 3 s left dc439_flip before its block test. THE READING, not shown by a run: the mark "this
# surface is plain now" belongs to the surface, the presenter reads a queued flip later and takes the mark of the
# surface with that data address that was flipped LAST, and every new dc439_flip first sets its mark to "not plain";
# a later flip of another index of the same buffer can take the mark away before the presenter read the earlier one.
# 1. The line (normal build only), in videoOut.cpp where the presenter is about to read a compressed surface whose
#    latest state is "not plain":
#      [bc5] exp 0448 (tag fm448): flip of index I (request R): the surface 0x.. is not plain by its latest state; the
#      mark kept for this request: M (1 plain, 0 not, -1 none kept); registered ..; last flipped index .. seq ..,
#      mark .., left: <how dc439_flip last left for it>
#    the first 16, then every 1024th. "left" is one of: never called / judged plain by its keys / no colour block /
#    decompress passed / decompress failed / judging now.
# 2. The candidate fix, BC5_0448_FLIP_MARK=1 (off unless exactly "1"): the mark travels with the flip REQUEST. When
#    the request is made (VideoOutSubmitFlip, on the thread that just ran dc439_flip for this index), the mark judged
#    for this flip is kept under the request's id; the presenter uses THAT mark for this request instead of the
#    surface's latest state. A flip shows the buffer as it stood when the flip was asked for.
#    Kept in a ring of 64 slots by request id (the flip queue is far shorter); a slot overwritten in between reads as
#    "none kept" and the old rule decides.
# Usage: python3 mkfm448.py <dir with bc5LleAgc.cpp and videoOut.cpp>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkfm448.py <dir>'
D = sys.argv[1]


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf):
    open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def rep(s, a, b, what):
    assert s.count(a) == 1, '%s: found %d times, not once' % (what, s.count(a))
    return s.replace(a, b)


# ---- the unit ----
s, crlf = load('bc5LleAgc.cpp')
assert 'fm448' not in s, 'bc5LleAgc.cpp: already applied'
assert 'tf448' in s and 'df448' not in s, 'bc5LleAgc.cpp: not the title-free build (mktf448.py alone)'
n0 = (s.count('\n#if'), s.count('\n#endif'))
s = rep(s, '''	uint64_t          flip_seq = 0;  // the order of its last flip (indices sharing a buffer: the latest decides)
''', '''	uint64_t          flip_seq = 0;  // the order of its last flip (indices sharing a buffer: the latest decides)
	int               how = 0;       // exp 0448 (tag fm448): how dc439_flip last left: 0 never called, 1 plain by its keys, 2 no colour block, 3 decompress passed, 4 decompress failed, 5 judging now
''', 'the surface')
s = rep(s, '''		it->plain    = false;
		it->flip_seq = ++dc439::g_flip_seq;
''', '''		it->plain    = false;
		it->flip_seq = ++dc439::g_flip_seq;
		it->how      = 5; // exp 0448 (tag fm448)
''', 'the start of a flip')
s = rep(s, '''				if (x.index == index) x.plain = true;
''', '''				if (x.index == index) {
					x.plain = true;
					x.how   = 1; // exp 0448 (tag fm448)
				}
''', 'plain by the keys')
s = rep(s, '''	if (!s.block.valid || !s.block.dcc_enable() || s.block.base() != s.data) return; // no matching block: presented as before
''', '''	if (!s.block.valid || !s.block.dcc_enable() || s.block.base() != s.data) { // no matching block: presented as before
		std::lock_guard lk(dc439::g_mu);
		for (auto& x: dc439::g_surf)
			if (x.index == index) x.how = 2; // exp 0448 (tag fm448)
		return;
	}
''', 'the block test')
s = rep(s, '''			if (x.index == index) x.plain = ok;
''', '''			if (x.index == index) {
				x.plain = ok;
				x.how   = ok ? 3 : 4; // exp 0448 (tag fm448)
			}
''', 'after the decompress')
A = '''extern "C" int bc5_dc439_plain(uint64_t data) {
'''
assert s.count(A) == 1, 'bc5_dc439_plain'
s = s.replace(A, '''// exp 0448 (tag fm448): the mark as judged for the flip of this index just now (1 plain, 0 not; -1: no such surface or
// the mode is off). Called on the thread that ran dc439_flip, when the flip request is made.
extern "C" int bc5_dc439_index_plain(int index) {
	if (Libs::Bc5Gc::Direct::dc439::mode() != 2) return -1;
	std::lock_guard lk(Libs::Bc5Gc::Direct::dc439::g_mu);
	for (const auto& x: Libs::Bc5Gc::Direct::dc439::g_surf)
		if (x.index == index && x.flip_seq != 0) return x.plain ? 1 : 0;
	return -1;
}
// exp 0448 (tag fm448): what is known for a data address, for the presenter's line.
extern "C" void bc5_dc439_describe(uint64_t data, char* out, unsigned long n) {
	if (out == nullptr || n == 0) return;
	static const char* const kHow[] = {"never called", "judged plain by its keys", "no colour block", "decompress passed", "decompress failed", "judging now"};
	std::lock_guard lk(Libs::Bc5Gc::Direct::dc439::g_mu);
	const Libs::Bc5Gc::Direct::dc439::Surface* last = nullptr;
	unsigned                                   reg  = 0;
	for (const auto& x: Libs::Bc5Gc::Direct::dc439::g_surf) {
		if (x.data != data) continue;
		reg++;
		if (x.flip_seq != 0 && (last == nullptr || x.flip_seq > last->flip_seq)) last = &x;
	}
	if (last == nullptr) {
		std::snprintf(out, n, "registered with this address: %u surface(s), none flipped yet", reg);
	} else {
		std::snprintf(out, n, "registered with this address: %u surface(s); last flipped index %d seq %llu, mark %d, left: %s", reg, last->index, static_cast<unsigned long long>(last->flip_seq),
		              last->plain ? 1 : 0, kHow[last->how >= 0 && last->how <= 5 ? last->how : 0]);
	}
}
''' + A)
B = '''extern "C" int  bc5_dc439_plain(uint64_t) { return 0; }
'''
assert s.count(B) == 1, 'the stub'
s = s.replace(B, B + '''extern "C" int  bc5_dc439_index_plain(int) { return -1; } // exp 0448 (tag fm448)
extern "C" void bc5_dc439_describe(uint64_t, char* out, unsigned long n) {
	if (out != nullptr && n != 0) out[0] = 0;
}
''')
assert (s.count('\n#if'), s.count('\n#endif')) == n0, 'bc5LleAgc.cpp: the #if / #endif balance changed'
save('bc5LleAgc.cpp', s, crlf)

# ---- the presenter ----
s, crlf = load('videoOut.cpp')
assert 'fm448' not in s, 'videoOut.cpp: already applied'
n0 = (s.count('\n#if'), s.count('\n#endif'))
s = rep(s, '''extern "C" int  bc5_dc439_plain(uint64_t data); // exp 0439 (tag dc439)
''', '''extern "C" int  bc5_dc439_plain(uint64_t data); // exp 0439 (tag dc439)
extern "C" int  bc5_dc439_index_plain(int index); // exp 0448 (tag fm448)
extern "C" void bc5_dc439_describe(uint64_t data, char* out, unsigned long n); // exp 0448 (tag fm448)
// exp 0448 (tag fm448): the mark judged for a flip, kept under its request id (a ring: the flip queue is far shorter
// than 64). BC5_0448_FLIP_MARK=1 (off unless exactly "1"): the presenter uses the request's mark, not the surface's
// latest state. See kit/mkfm448.py of experiment 0448.
static std::atomic<uint64_t> g_fm448_id[64];
static std::atomic<int>      g_fm448_mark[64];
static bool fm448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_FLIP_MARK");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static void fm448_put(uint64_t request_id, int mark) {
	g_fm448_mark[request_id & 63u].store(mark);
	g_fm448_id[request_id & 63u].store(request_id + 1); // +1: a zero slot is "nothing kept"
}
static int fm448_get(uint64_t request_id) {
	return g_fm448_id[request_id & 63u].load() == request_id + 1 ? g_fm448_mark[request_id & 63u].load() : -1;
}
''', 'the declarations')
s = rep(s, '''		if (bc5_direct && source_info.metadata.compression != Graphics::VideoOutCompression::Uncompressed &&
		    bc5_dc439_plain(source_info.data.address) != 0) {
			source_info.metadata = {};
		}
''', '''		if (bc5_direct && source_info.metadata.compression != Graphics::VideoOutCompression::Uncompressed) {
			// exp 0448 (tag fm448): the surface's latest state, and the mark kept for THIS request when it was made
			const int fm448_now  = bc5_dc439_plain(source_info.data.address) != 0 ? 1 : 0;
			const int fm448_kept = fm448_get(request_id);
#ifndef BC5_LEAN
			if (fm448_now == 0) {
				static std::atomic<uint64_t> fm448_n {0};
				const uint64_t               k = fm448_n++;
				if (k < 16 || (k & 1023u) == 0) {
					char what[256];
					bc5_dc439_describe(source_info.data.address, what, sizeof(what));
					std::fprintf(stderr, "[bc5] exp 0448 (tag fm448): flip of index %d (request %llu): the surface 0x%llx is not plain by its latest state; the mark kept for this request: %d (1 plain, 0 not, -1 none kept); %s; BC5_0448_FLIP_MARK %d (%llu so far)\\n",
					             index, static_cast<unsigned long long>(request_id), static_cast<unsigned long long>(source_info.data.address), fm448_kept, what, fm448_on() ? 1 : 0,
					             static_cast<unsigned long long>(k + 1));
				}
			}
#endif
			if (fm448_on() && fm448_kept >= 0 ? fm448_kept == 1 : fm448_now == 1) source_info.metadata = {};
		}
''', 'the presenter test')
s = rep(s, '''	g_bc5_flip_submit_ns.store(Bc5FlipNowNs()); // BC5 (experiment 0070)
	g_video_out_driver->SubmitFlipPreparation(request_id);
''', '''	g_bc5_flip_submit_ns.store(Bc5FlipNowNs()); // BC5 (experiment 0070)
	fm448_put(request_id, bc5_dc439_index_plain(index)); // exp 0448 (tag fm448): the mark as judged for this flip
	g_video_out_driver->SubmitFlipPreparation(request_id);
''', 'the request')
assert (s.count('\n#if'), s.count('\n#endif')) == (n0[0] + 1, n0[1] + 1), 'videoOut.cpp: the #if / #endif balance is not one pair more'
save('videoOut.cpp', s, crlf)
print('mkfm448: bc5LleAgc.cpp and videoOut.cpp: the line of a compressed surface at the presenter, and the mark kept per flip request (BC5_0448_FLIP_MARK)')
