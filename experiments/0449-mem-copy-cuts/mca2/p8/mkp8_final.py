#!/usr/bin/env python3
# BC5 kit mca2, part p8: the AFTER-ACCEPTANCE form of the packet index, for the ORIGINAL unit (not on top of the test
# form). No word, no compare word, no counters: the index is always built and always read where it covers the buffer.
# Usage: python3 mkp8_final.py <dir>    (<dir>/bc5LleAgc.cpp, LF or CRLF, kept as found; bc5/mca2_p8.hpp is p8.hpp)
# A second run, or a run on the test form, is refused (the file already names the kit part).
#
# Honest size statement: this is FEWER WALKS, NOT LESS CODE. One old walk goes for good (piece_check's wait scan,
# unit 10142-10150, 9 lines: the index walk replaces it). The others must stay as they are, because buffers without
# an index still need them:
#   ib_cond_past_end, f10_note   chain_append also gets host-built buffers (state prefixes "dcb-state" / "acb-state",
#                                unit 9772, 10800) and the acb heads of submit_segment (unit 6646-6701), on threads
#                                and at moments where no submit_split is open
#   ib_has_draw                  pc439_chain_draw asks it for chained and called pieces (unit 8380)
#   submit_split's loop          stays as the per-packet code; it is only stepped from one indexed packet to the next
# Bake 0448f (unit 3ac8bbf4) and later: with exp 0439's tsp439 cut in submit_split (normal build) 3 more lines (a flag,
# its reset, the line behind tsp_at's definition) and the step's test reads the flag; units without tsp439 get exactly
# the patch of before (NOTES-p8.md, "Bake 0448f (b)").
# Lines: 9 removed, about 30 added in the unit, plus the header (its test-form half is compiled out by
# BC5_MCA2_P8_FINAL and can be deleted from the header at the same time).
import hashlib
import os
import re
import sys

assert len(sys.argv) == 2, 'usage: mkp8_final.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
rawb = open(path, 'rb').read()
print('mkp8_final: %s md5 %s' % (name, hashlib.md5(rawb).hexdigest()))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'mca2 (p8)' not in raw and 'mca2 p8' not in raw and 'mca2_p8' not in raw, name + ': already applied (the file names mca2 p8); the final form goes on the ORIGINAL unit'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'))


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:90], s.count(a), count)
    return s.replace(a, b)


# ---- the facts the change rests on (the same as the test form's, mkp8.py) ------------------------------------------
assert len(re.findall(r'\bpiece_check\(', s)) == 2, 'piece_check: not one definition and one call'
assert s.count('\tpiece_check(ib, num_dwords, kind);\n\tif (std::strcmp(kind, "ring") == 0) {\n') == 1, 'Direct::submit no longer calls piece_check right in front of the ring test'
assert s.count('\t\tacb_inherit_census_slice(); // experiment 0403\n\t\treturn;\n\t}\n\tsubmit_split(ib, num_dwords, kind);\n}\n') == 1, 'Direct::submit no longer ends in submit_split(ib, num_dwords, kind)'
assert len(re.findall(r'\bsubmit_split\(', s)) == 3, 'submit_split: not one definition and two calls'
assert len(re.findall(r'\bib_cond_past_end\(', s)) == 2 and s.count('\tconst bool cond_past = ib_cond_past_end(ib, n, &any_cond);\n') == 1, 'ib_cond_past_end has another caller'
assert len(re.findall(r'\bf10_note\(', s)) == 2 and s.count('\t\t\t\tf10_note(s.f10_writes, ib, n); // exp 0430 F10 (graphics and compute chains)\n') == 1, 'f10_note has another caller'
i0 = s.index('static void submit_split(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n')
i1 = s.index('\n}\n', s.index('\tsubmit_one(ib, num_dwords, kind);\n}\n', i0))
fn = s[i0:i1]
# F3, second form (bake 0448f): exp 0439's tsp439 cut at the root's tail chain (normal build); see mkp8.py.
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
    fn = fn[:j] + fn[k:]
else:
    assert 'tsp439' not in s, 'tsp439 is in the unit without tsp_at'
starts = re.findall(r'\bstart\s*=\s*[^=;]+;', fn)
assert sorted(re.sub(r'\s+', ' ', x) for x in starts) == ['start = i;', 'start = i;'], 'submit_split sets start to something other than i: %r' % starts
tail = fn[fn.index('\t\ti += len;\n\t}\n\tif ((start > 0 || prefix_all() || cs_used) && full_used && !full_prefix.empty()) {\n'):]
assert re.search(r'[^a-z_]i[^a-z_(]', tail.replace('\t\ti += len;\n', '', 1).replace('if (', 'IF(')) is None, 'submit_split reads i behind its loop'
for call in re.findall(r'submit_(?:prefixed|one)\(([^;]*)\);', fn):
    args = re.sub(r'\s+', ' ', call)
    assert args in ('part, n, kind', 'one.data(), static_cast<uint32_t>(one.size()), kind', 'full_prefix, ib + start, i - start', 'ib + start, i - start, kind',
                    'full_prefix, ib + start, num_dwords - start', 'pre, n, "dcb-state"', 'ib + start, num_dwords - start, kind', 'ib, num_dwords, kind'), 'submit_split submits a piece of another shape: %r' % args
assert s.count('\t\tt_fs_valid = !waits.empty();\n') == 1

# ---- 1. the include -------------------------------------------------------------------------------------------------
a = '#include "bc5/cw0439.hpp"      // exp 0439 (tag cw439): the chain-following writer scan\n'
s = rep(s, a, a + '#define BC5_MCA2_P8_FINAL 1 // kit mca2 (p8): the header without its test form\n'
                  '#include "bc5/mca2_p8.hpp" // kit mca2 (p8): one packet index per command buffer\n')

# ---- 2. the helper block --------------------------------------------------------------------------------------------
a = '// ADR 0010 section A: a COND_EXEC\'s skip count only covers dwords of its own buffer, and the passes that\n'
BLOCK = '''// kit mca2 (p8) block: one packet index per command buffer (bc5/mca2_p8.hpp). The index is this thread's: built by
// kit mca2 (p8): piece_check's one walk (a dcb) or at submit_split's entry (every other buffer), read only inside that submit_split
// kit mca2 (p8): call for the buffer itself and the pieces it cuts at its waits, dropped when submit_split returns. A host-built
// kit mca2 (p8): buffer, a chain copy and any other thread have no index and take the walks of ib_cond_past_end, f10_note, ib_has_draw.
static thread_local bc5::mca2p8::Index t_mca_p8_ix;        // kit mca2 (p8)
static thread_local int                t_mca_p8_state = 0; // kit mca2 (p8): 0 none, 1 built by piece_check for the submit_split that follows, 2 live inside submit_split
@NS1@static const bc5::mca2p8::Index* mca_p8_at(const uint32_t* ib, uint32_t n, uint32_t* lo) { // kit mca2 (p8)
	return t_mca_p8_state == 2 && bc5::mca2p8::covers(t_mca_p8_ix, ib, n, lo) ? &t_mca_p8_ix : nullptr; // kit mca2 (p8)
} // kit mca2 (p8)
struct McaP8Scope { // kit mca2 (p8): submit_split's use of the index, from its entry to its return
	McaP8Scope(const uint32_t* ib, uint32_t n) { // kit mca2 (p8)
@NS2@		if (!(t_mca_p8_state == 1 && t_mca_p8_ix.base == ib && t_mca_p8_ix.n == n)) bc5::mca2p8::build(t_mca_p8_ix, ib, n); // kit mca2 (p8): cc, hib, acb: no piece_check walk came first
		t_mca_p8_state = 2; // kit mca2 (p8)
	} // kit mca2 (p8)
	~McaP8Scope() { t_mca_p8_state = 0; } // kit mca2 (p8)
	McaP8Scope(const McaP8Scope&)            = delete; // kit mca2 (p8)
	McaP8Scope& operator=(const McaP8Scope&) = delete; // kit mca2 (p8)
}; // kit mca2 (p8)
// kit mca2 (p8): end of the block
'''
if tsp:  # the unit has exp 0439's tsp439 cut (bake 0448f): the loop walks packet by packet when it is armed
    BLOCK = BLOCK.replace('@NS1@', 'static thread_local bool               t_mca_p8_nostep = false; // kit mca2 (p8): tsp439 cuts this buffer at its tail chain (not a wait): no step\n')
    BLOCK = BLOCK.replace('@NS2@', '\t\tt_mca_p8_nostep = false; // kit mca2 (p8)\n')
    assert BLOCK.count('~McaP8Scope() { t_mca_p8_state = 0; } // kit mca2 (p8)') == 1
    BLOCK = BLOCK.replace('~McaP8Scope() { t_mca_p8_state = 0; } // kit mca2 (p8)', '~McaP8Scope() { t_mca_p8_state = 0; t_mca_p8_nostep = false; } // kit mca2 (p8)')
else:
    for k in ('@NS1@', '@NS2@'):
        BLOCK = BLOCK.replace(k, '')
assert '@NS' not in BLOCK
s = rep(s, a, BLOCK + a)

# ---- 3. ib_cond_past_end --------------------------------------------------------------------------------------------
a = 'static bool ib_cond_past_end(const uint32_t* ib, uint32_t n, bool* any) {\n\tbool past = false;\n'
s = rep(s, a, a + '\t{ uint32_t mca_p8_lo = 0; if (const auto* mca_p8_x = mca_p8_at(ib, n, &mca_p8_lo); mca_p8_x != nullptr) return bc5::mca2p8::ix_cond_past_end(*mca_p8_x, ib, mca_p8_lo, n, any); } // kit mca2 (p8): the walk below is for buffers without an index\n')

# ---- 4. f10_note ----------------------------------------------------------------------------------------------------
a = 'static void f10_note(std::vector<uint64_t>& out, const uint32_t* ib, uint32_t n) {\n'
s = rep(s, a, a + '\t{ uint32_t mca_p8_lo = 0; if (const auto* mca_p8_x = mca_p8_at(ib, n, &mca_p8_lo); mca_p8_x != nullptr) { bc5::mca2p8::ix_f10_note(*mca_p8_x, out, ib, mca_p8_lo, n); return; } } // kit mca2 (p8): the walk below is for buffers without an index\n')

# ---- 5. ib_has_draw -------------------------------------------------------------------------------------------------
a = 'static bool ib_has_draw(const uint32_t* ib, uint32_t num_dwords) {\n'
s = rep(s, a, a + '\t{ uint32_t mca_p8_lo = 0; if (const auto* mca_p8_x = mca_p8_at(ib, num_dwords, &mca_p8_lo); mca_p8_x != nullptr && mca_p8_lo == 0 && num_dwords == mca_p8_x->n) return bc5::mca2p8::ix_has_draw(*mca_p8_x); } // kit mca2 (p8): the walk below is for chained and called pieces\n')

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
assert s.count(a + '\t\tif (type == 3) {\n\t\t\tconst uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;\n') + s.count(a + TSP_HEAD) == 1, 'the loop head is followed by neither known form'
b = a.replace('\twhile (i < num_dwords) {\n', '\twhile (i < num_dwords) {\n'
              '\t\tif (' + ('!t_mca_p8_nostep && ' if tsp else '') + 't_mca_p8_state == 2 && t_mca_p8_ix.base == ib && t_mca_p8_ix.n == num_dwords) { // kit mca2 (p8): to the next label-write or wait packet (the end when none is left)\n'
              '\t\t\tif (const uint32_t mca_p8_i = bc5::mca2p8::ix_next_split(t_mca_p8_ix, i); mca_p8_i != i) { i = mca_p8_i; continue; } // kit mca2 (p8)\n'
              '\t\t} // kit mca2 (p8)\n', 1)
s = rep(s, a, b)
if tsp:  # tsp439 armed for this buffer: no step, the loop meets tsp_at as before
    s = rep(s, TSP_DEF, TSP_DEF[:-len('#endif\n')] + '\tif (tsp_at >= 0) t_mca_p8_nostep = true; // kit mca2 (p8): the tsp439 test needs every packet start: no packet index step in this call\n#endif\n')

# ---- 7. piece_check: the wait scan goes, the index walk gives its list ----------------------------------------------
a = ('\t\tstd::vector<size_t> waits;\n'
     '\t\tfor (uint32_t i = 0; i < num_dwords;) {\n'
     '\t\t\tconst uint32_t h = ib[i], type = h >> 30u;\n'
     '\t\t\tuint32_t len = 1;\n'
     '\t\t\tif (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }\n'
     '\t\t\tif (i + len > num_dwords) break;\n'
     '\t\t\tconst uint32_t op = (h >> 8u) & 0xffu;\n'
     '\t\t\tif (type == 3 && (op == 0x3c || op == 0x93) && len >= 4 && ((ib[i + 1] >> 4u) & 1u) != 0) waits.push_back(i);\n'
     '\t\t\ti += len;\n'
     '\t\t}\n'
     '\t\tt_fs_valid = !waits.empty();\n')
b = ('\t\tstd::vector<size_t> waits;\n'
     '\t\tbc5::mca2p8::build(t_mca_p8_ix, ib, num_dwords); // kit mca2 (p8): the buffer\'s one header walk; submit_split, which follows, takes it over\n'
     '\t\tt_mca_p8_state = 1; // kit mca2 (p8)\n'
     '\t\tbc5::mca2p8::ix_waits(t_mca_p8_ix, ib, num_dwords, waits); // kit mca2 (p8): the wait scan\'s list\n'
     '\t\tt_fs_valid = !waits.empty();\n')
s = rep(s, a, b)

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'))
assert n1[0] == n0[0] and n1[1] == n0[1], name + ': the #if / #endif balance changed'
assert (n1[2] - n0[2]) == (n1[3] - n0[3]), name + ': the brace balance changed'
old_lines = set(raw.replace('\r\n', '\n').split('\n'))
added = [ln for ln in s.split('\n') if ln not in old_lines]
assert all('kit mca2 (p8)' in ln for ln in added), 'an added line without the kit comment: %r' % [ln for ln in added if 'kit mca2 (p8)' not in ln][:3]
assert 'BC5_MCA_PKT_INDEX' not in s and 'BC5_MCA_CHECK' not in s, 'a word is left in the unit'
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(path, 'wb').write(outb)
print('mkp8_final: wrote %s md5 %s (%s line ends kept): %d lines added, net line change %+d (fewer walks, not less code); no word, no compare word' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF', len(added), s.count('\n') - raw.replace('\r\n', '\n').count('\n')))
