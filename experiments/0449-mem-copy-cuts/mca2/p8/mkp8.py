#!/usr/bin/env python3
# BC5 kit mca2, part p8 (the memory-copy audit of 2026-11-30, PLAN.md proposal 8): one packet index per command
# buffer in the unit. TEST FORM: behind BC5_MCA_PKT_INDEX (exactly "1", plain getenv, lean and normal), with the
# compare word BC5_MCA_CHECK. With the word unset the patched unit runs today's statements in today's order.
# Usage: python3 mkp8.py <dir>     (<dir>/bc5LleAgc.cpp, LF or CRLF, kept as found; bc5/mca2_p8.hpp is p8.hpp,
#                                   copied by hand or by the dry run to <tree>/src/bc5/mca2_p8.hpp)
# A second run is refused (the file already names the kit part).
#
# What changes (line numbers of the unit with md5 49237a33, LF):
#   include           behind line 51 (bc5/cw0439.hpp): #include "bc5/mca2_p8.hpp"
#   helper block      in front of line 7103 (the comment above ib_cond_past_end): the thread's index, its scope, five
#                     thin front ends
#   ib_cond_past_end  7107-7108: one line at the top; the index answers for a piece of the buffer in hand
#   f10_note          7349: one line at the top
#   ib_has_draw       8347: one line at the top (whole buffer only)
#   submit_split      9323-9324: the scope (index taken over from piece_check or built here; dropped at return)
#                     9446: one line at the top of the loop: step to the next label-write or wait packet
#   piece_check       10142: the wait scan's `for` starts at the end when the index gave the list
# Bake 0448f (unit 3ac8bbf4) and later: submit_split's tsp439 arm (normal build) cuts at a tail chain; with it armed the
# loop is not stepped (one line behind tsp_at's definition, a flag in the block). Units without tsp439 get exactly
# the patch of before. Both forms are accepted (anchors, not hashes); NOTES-p8.md, section "Bake 0448f (b)".
# Not touched: everything in submit_now, the tracker apply, k1f412_pass, hint_targets, fp439, SoftCp (NOTES-p8.md).
import hashlib
import os
import re
import sys

assert len(sys.argv) == 2, 'usage: mkp8.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
rawb = open(path, 'rb').read()
print('mkp8: %s md5 %s' % (name, hashlib.md5(rawb).hexdigest()))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'mca2 (p8)' not in raw and 'mca2 p8' not in raw and 'mca2_p8' not in raw, name + ': already applied (the file names mca2 p8)'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'))


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:90], s.count(a), count)
    return s.replace(a, b)


# ---- the facts the change rests on, checked in the file that is being patched --------------------------------------
# F1: piece_check has one call, directly in front of the submit_split of the same buffer (the index piece_check
#     builds is taken over only by a submit_split with the same pointer and count on the same thread).
assert len(re.findall(r'\bpiece_check\(', s)) == 2, 'piece_check: not one definition and one call'
assert s.count('\tpiece_check(ib, num_dwords, kind);\n\tif (std::strcmp(kind, "ring") == 0) {\n') == 1, 'Direct::submit no longer calls piece_check right in front of the ring test'
assert s.count('\t\tacb_inherit_census_slice(); // experiment 0403\n\t\treturn;\n\t}\n\tsubmit_split(ib, num_dwords, kind);\n}\n') == 1, 'Direct::submit no longer ends in submit_split(ib, num_dwords, kind)'
assert len(re.findall(r'\bsubmit_split\(', s)) == 3, 'submit_split: not one definition and two calls'
# F2: ib_cond_past_end and f10_note are called from chain_append only, on the thread that appends.
assert len(re.findall(r'\bib_cond_past_end\(', s)) == 2 and s.count('\tconst bool cond_past = ib_cond_past_end(ib, n, &any_cond);\n') == 1, 'ib_cond_past_end has another caller'
assert len(re.findall(r'\bf10_note\(', s)) == 2 and s.count('\t\t\t\tf10_note(s.f10_writes, ib, n); // exp 0430 F10 (graphics and compute chains)\n') == 1, 'f10_note has another caller'
# F3: submit_split cuts its buffer only at the wait packet it stands on, and reads nothing of `i` behind the loop.
#     Second form (bake 0448f, unit 3ac8bbf4): exp 0439's tsp439 arm (normal build only, BC5_0439_DCB_TAIL_SPLIT=1, a
#     dcb) also cuts at tsp_at, the root's final CHAIN packet (bc5::f4p439::tail_chain_at), tested at every packet start
#     of the loop. That cut is not at a wait: covers() refuses its pieces (the old walks run), and the loop must not step
#     over tsp_at, so with tsp_at >= 0 the patch makes the loop walk packet by packet (t_mca_p8_nostep).
i0 = s.index('static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n')
i1 = s.index('\n}\n', s.index('\tsubmit_one(ib, num_dwords, kind);\n}\n', i0))
fn = s[i0:i1]
TSP_DEF = '#ifndef BC5_LEAN\n\tconst int64_t tsp_at = tsp439_on() && std::strcmp(kind, "dcb") == 0 ? bc5::f4p439::tail_chain_at(ib, num_dwords) : -1; // exp 0439 (tag tsp439)\n#endif\n'
TSP_HEAD = '#ifndef BC5_LEAN\n\t\tif (tsp_at >= 0 && static_cast<int64_t>(i) == tsp_at && i > start) { // exp 0439 (tag tsp439, arm C): the root before its tail chain goes first\n'
tsp = 'tsp_at' in s
if tsp:
    assert s.count('tsp_at') == 3 and fn.count('tsp_at') == 3, 'tsp_at is read somewhere else than its definition and its one test'
    assert fn.count(TSP_DEF) == 1 and fn.count(TSP_HEAD) == 1, 'the tsp439 definition or test is not in the known form'
    assert fn.count('\t\tconst uint32_t* p  = ib + i;\n' + TSP_HEAD) == 1, 'the tsp439 test is not right behind the loop\'s packet parse'
    j = fn.index(TSP_HEAD)
    k = fn.index('\n#endif\n', j) + len('\n#endif\n')
    tsp_block = fn[j:k]
    assert tsp_block.count('\n#if') == 0 and tsp_block.count('\n#endif') == 1, 'the tsp439 block holds a conditional'
    assert [re.sub(r'\s+', ' ', x) for x in re.findall(r'\bstart\s*=\s*[^=;]+;', tsp_block)] == ['start = i;'], 'the tsp439 block does not cut at i once'
    assert 'i +=' not in tsp_block and 'i =' not in tsp_block.replace('i == tsp_at', ''), 'the tsp439 block moves i'
    fn_rest = fn[:j] + fn[k:]
else:
    assert 'tsp439' not in s, 'tsp439 is in the unit without tsp_at'
    fn_rest = fn
starts = re.findall(r'\bstart\s*=\s*[^=;]+;', fn_rest)
assert sorted(re.sub(r'\s+', ' ', x) for x in starts) == ['start = i;', 'start = i;'], 'submit_split sets start to something other than i: %r' % starts
assert 'uint32_t start = 0, i = 0;\n' in fn
tail = fn[fn.index('\t\ti += len;\n\t}\n\tif ((start > 0 || prefix_all() || cs_used) && full_used && !full_prefix.empty()) {\n'):]
assert re.search(r'[^a-z_]i[^a-z_(]', tail.replace('\t\ti += len;\n', '', 1).replace('if (', 'IF(')) is None, 'submit_split reads i behind its loop'
for call in re.findall(r'submit_(?:prefixed|one)\(([^;]*)\);', fn):
    args = re.sub(r'\s+', ' ', call)
    assert args in ('part, n, kind', 'one.data(), static_cast<uint32_t>(one.size()), kind', 'full_prefix, ib + start, i - start', 'ib + start, i - start, kind',
                    'full_prefix, ib + start, num_dwords - start', 'pre, n, "dcb-state"', 'ib + start, num_dwords - start, kind', 'ib, num_dwords, kind'), 'submit_split submits a piece of another shape: %r' % args
# F4: the wait scan's list is read as a list of offsets and for its emptiness.
assert s.count('\t\tt_fs_valid = !waits.empty();\n') == 1

# ---- 1. the include -------------------------------------------------------------------------------------------------
a = '#include "bc5/cw0439.hpp"      // exp 0439 (tag cw439): the chain-following writer scan\n'
s = rep(s, a, a + '#include "bc5/mca2_p8.hpp" // kit mca2 (p8): one packet index per command buffer (BC5_MCA_PKT_INDEX, BC5_MCA_CHECK)\n')

# ---- 2. the helper block --------------------------------------------------------------------------------------------
a = '// ADR 0010 section A: a COND_EXEC\'s skip count only covers dwords of its own buffer, and the passes that\n'
BLOCK = '''// kit mca2 (p8) block: one packet index per command buffer (bc5/mca2_p8.hpp), test form. BC5_MCA_PKT_INDEX=1 turns it on,
// kit mca2 (p8): BC5_MCA_CHECK=1 also runs each old walk, compares and uses the old result. The index is this thread's: built by
// kit mca2 (p8): piece_check's one walk (a dcb) or at submit_split's entry (every other buffer), read only inside that submit_split
// kit mca2 (p8): call for the buffer itself and the pieces it cuts at its waits, dropped when submit_split returns. A host-built
// kit mca2 (p8): buffer, a chain copy and any other thread have no index and take the old walks.
static thread_local bc5::mca2p8::Index t_mca_p8_ix;        // kit mca2 (p8)
static thread_local int                t_mca_p8_state = 0; // kit mca2 (p8): 0 none, 1 built by piece_check for the submit_split that follows, 2 live inside submit_split
@NS1@static const bc5::mca2p8::Index* mca_p8_at(const uint32_t* ib, uint32_t n, uint32_t* lo, int reader) { // kit mca2 (p8)
	if (!bc5::mca2p8::on()) return nullptr; // kit mca2 (p8)
	if (t_mca_p8_state == 2 && bc5::mca2p8::covers(t_mca_p8_ix, ib, n, lo)) return &t_mca_p8_ix; // kit mca2 (p8)
	bc5::mca2p8::miss(reader); // kit mca2 (p8): not the buffer in hand or not one of its cuts: the old walk
	return nullptr; // kit mca2 (p8)
} // kit mca2 (p8)
static bool mca_p8_piece(const uint32_t* ib, uint32_t n, std::vector<size_t>& waits) { // kit mca2 (p8): piece_check's wait list
	t_mca_p8_state = 0; // kit mca2 (p8)
	if (!bc5::mca2p8::on()) return false; // kit mca2 (p8)
	bc5::mca2p8::build(t_mca_p8_ix, ib, n); // kit mca2 (p8): the one walk
	t_mca_p8_state = 1; // kit mca2 (p8)
	return bc5::mca2p8::use_waits(t_mca_p8_ix, ib, n, waits); // kit mca2 (p8)
} // kit mca2 (p8)
struct McaP8Scope { // kit mca2 (p8): submit_split's use of the index, from its entry to its return
	McaP8Scope(const uint32_t* ib, uint32_t n) { // kit mca2 (p8)
@NS2@		if (!bc5::mca2p8::on()) return; // kit mca2 (p8)
		const bool adopt = t_mca_p8_state == 1 && t_mca_p8_ix.base == ib && t_mca_p8_ix.n == n; // kit mca2 (p8)
		if (!adopt) bc5::mca2p8::build(t_mca_p8_ix, ib, n); // kit mca2 (p8): cc, hib, acb: no piece_check walk came first
		t_mca_p8_state = 2; // kit mca2 (p8)
		const bool due = bc5::mca2p8::scope_opened(t_mca_p8_ix, ib, n, adopt); // kit mca2 (p8)
#ifndef BC5_LEAN // kit mca2 (p8)
		if (due) bc5::mca2p8::summary("periodic"); // kit mca2 (p8)
#else // kit mca2 (p8)
		(void)due; // kit mca2 (p8)
#endif // kit mca2 (p8)
	} // kit mca2 (p8)
	~McaP8Scope() { t_mca_p8_state = 0; } // kit mca2 (p8)
	McaP8Scope(const McaP8Scope&)            = delete; // kit mca2 (p8)
	McaP8Scope& operator=(const McaP8Scope&) = delete; // kit mca2 (p8)
}; // kit mca2 (p8)
static uint32_t mca_p8_next(const uint32_t* ib, uint32_t n, uint32_t i) { // kit mca2 (p8): submit_split's step
@NS3@	if (t_mca_p8_state != 2 || t_mca_p8_ix.base != ib || t_mca_p8_ix.n != n) return i; // kit mca2 (p8)
	return bc5::mca2p8::use_next_split(&t_mca_p8_ix, i); // kit mca2 (p8)
} // kit mca2 (p8)
static int mca_p8_draw(const uint32_t* ib, uint32_t n) { // kit mca2 (p8): ib_has_draw; -1 = not answered
	uint32_t    lo = 0; // kit mca2 (p8)
	const auto* x  = mca_p8_at(ib, n, &lo, bc5::mca2p8::kRDraw); // kit mca2 (p8)
	return bc5::mca2p8::use_draw(x, lo, ib, n); // kit mca2 (p8)
} // kit mca2 (p8)
static bool mca_p8_cond(const uint32_t* ib, uint32_t n, bool* any, bool* past) { // kit mca2 (p8): ib_cond_past_end
	uint32_t    lo = 0; // kit mca2 (p8)
	const auto* x  = mca_p8_at(ib, n, &lo, bc5::mca2p8::kRCond); // kit mca2 (p8)
	return bc5::mca2p8::use_cond(x, lo, ib, n, any, past); // kit mca2 (p8)
} // kit mca2 (p8)
static bool mca_p8_f10(std::vector<uint64_t>& out, const uint32_t* ib, uint32_t n) { // kit mca2 (p8): f10_note
	uint32_t    lo = 0; // kit mca2 (p8)
	const auto* x  = mca_p8_at(ib, n, &lo, bc5::mca2p8::kRF10); // kit mca2 (p8)
	return bc5::mca2p8::use_f10(x, lo, out, ib, n); // kit mca2 (p8)
} // kit mca2 (p8)
// kit mca2 (p8): end of the block
'''
if tsp:  # the unit has exp 0439's tsp439 cut (bake 0448f): the loop walks packet by packet when it is armed
    BLOCK = BLOCK.replace('@NS1@', 'static thread_local bool               t_mca_p8_nostep = false; // kit mca2 (p8): tsp439 cuts this buffer at its tail chain (not a wait): no step\n')
    BLOCK = BLOCK.replace('@NS2@', '\t\tt_mca_p8_nostep = false; // kit mca2 (p8)\n')
    BLOCK = BLOCK.replace('@NS3@', '\tif (t_mca_p8_nostep) { if (i == 0 && t_mca_p8_state == 2) bc5::mca2p8::miss(bc5::mca2p8::kRSplit); return i; } // kit mca2 (p8): tsp439 tests every packet start\n')
    assert BLOCK.count('~McaP8Scope() { t_mca_p8_state = 0; } // kit mca2 (p8)') == 1
    BLOCK = BLOCK.replace('~McaP8Scope() { t_mca_p8_state = 0; } // kit mca2 (p8)', '~McaP8Scope() { t_mca_p8_state = 0; t_mca_p8_nostep = false; } // kit mca2 (p8)')
else:
    for k in ('@NS1@', '@NS2@', '@NS3@'):
        BLOCK = BLOCK.replace(k, '')
assert '@NS' not in BLOCK
s = rep(s, a, BLOCK + a)

# ---- 3. ib_cond_past_end --------------------------------------------------------------------------------------------
a = 'static bool ib_cond_past_end(const uint32_t* ib, uint32_t n, bool* any) {\n\tbool past = false;\n'
s = rep(s, a, a + '\tif (mca_p8_cond(ib, n, any, &past)) return past; // kit mca2 (p8): from the packet index; the walk below otherwise\n')

# ---- 4. f10_note ----------------------------------------------------------------------------------------------------
a = 'static void f10_note(std::vector<uint64_t>& out, const uint32_t* ib, uint32_t n) {\n'
s = rep(s, a, a + '\tif (mca_p8_f10(out, ib, n)) return; // kit mca2 (p8): from the packet index; the walk below otherwise\n')

# ---- 5. ib_has_draw -------------------------------------------------------------------------------------------------
a = 'static bool ib_has_draw(const uint32_t* ib, uint32_t num_dwords) {\n'
s = rep(s, a, a + '\tif (const int mca_p8_d = mca_p8_draw(ib, num_dwords); mca_p8_d >= 0) return mca_p8_d != 0; // kit mca2 (p8): from the packet index; the walk below otherwise\n')

# ---- 6. submit_split: the scope and the loop's step -------------------------------------------------------------------
a = 'static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n\tt_wait_given_up = false;\n'
s = rep(s, a, a + '\tconst McaP8Scope mca_p8_scope(ib, num_dwords); // kit mca2 (p8): the buffer\'s packet index, until this call returns\n')
a = ('\twhile (i < num_dwords) {\n'
     '\t\tconst uint32_t h = ib[i];\n'
     '\t\tconst uint32_t type = h >> 30u;\n'
     '\t\tuint32_t len = 1;\n'
     '\t\tif (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }\n'
     '\t\tif (i + len > num_dwords) break;\n'
     '\t\tconst uint32_t  op = (h >> 8u) & 0xffu;\n'
     '\t\tconst uint32_t* p  = ib + i;\n')
# (behind it: `if (type == 3) {` up to bake 0448d; tsp439's `#ifndef BC5_LEAN` block from bake 0448f on, fact F3)
assert s.count(a + '\t\tif (type == 3) {\n\t\t\tconst uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;\n') + s.count(a + TSP_HEAD) == 1, 'the loop head is followed by neither known form'
b = a.replace('\twhile (i < num_dwords) {\n', '\twhile (i < num_dwords) {\n'
              '\t\tif (const uint32_t mca_p8_i = mca_p8_next(ib, num_dwords, i); mca_p8_i != i) { i = mca_p8_i; continue; } // kit mca2 (p8): to the next label-write or wait packet (the end when none is left)\n', 1)
s = rep(s, a, b)
if tsp:  # tsp439 armed for this buffer: no step (mca_p8_next answers i), the loop meets tsp_at as before
    s = rep(s, TSP_DEF, TSP_DEF[:-len('#endif\n')] + '\tif (tsp_at >= 0) t_mca_p8_nostep = true; // kit mca2 (p8): the tsp439 test needs every packet start: no packet index step in this call\n#endif\n')

# ---- 7. piece_check: the wait scan ------------------------------------------------------------------------------------
a = '\t\tstd::vector<size_t> waits;\n\t\tfor (uint32_t i = 0; i < num_dwords;) {\n'
b = '\t\tstd::vector<size_t> waits;\n\t\tfor (uint32_t i = mca_p8_piece(ib, num_dwords, waits) ? num_dwords : 0; i < num_dwords;) { // kit mca2 (p8): no scan when the packet index gave the list\n'
s = rep(s, a, b)

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'))
assert n1[0] - n0[0] == 1 and n1[1] - n0[1] == 1, name + ': the #if / #endif balance is not +1 / +1'
assert (n1[2] - n0[2]) == (n1[3] - n0[3]), name + ': the brace balance changed'
old_lines = set(raw.replace('\r\n', '\n').split('\n'))
added = [ln for ln in s.split('\n') if ln not in old_lines]
assert all('kit mca2 (p8)' in ln for ln in added), 'an added line without the kit comment: %r' % [ln for ln in added if 'kit mca2 (p8)' not in ln][:3]
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(path, 'wb').write(outb)
print('mkp8: wrote %s md5 %s (%s line ends kept): %d lines added or changed, the packet index behind BC5_MCA_PKT_INDEX' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF', len(added)))
