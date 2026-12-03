#!/usr/bin/env python3
# BC5 kit mca1, the "after acceptance" form of proposals 3, 4 and 7: to be baked once BC5_MCA_CHECK=1 has shown
# DIFFERENCES 0 on the box for all three titles. Applied to the ORIGINAL backend (not on top of mkmca_backend.py):
# no word, no compare word, no bc5/mca.hpp, no counters. What it leaves:
#   src/full_state.cpp   Tracker::emit_prefix with exp 0367's C1 loop in place of the byte-by-byte one (proposal 7).
#   src/direct.cpp       executed_offsets_of is gone; survey() does its walk and takes three facts on the way
#                        (proposal 4); the main buffer is written to the scratch from its own vector (proposal 3).
#   indirect_check       + checked_packet(), as in the test form.
# What it cannot remove, said plainly:
#   - the copy of the main buffer into the image stays for a job over the IB size limit (ib_split reads the executed
#     image as one span): a branch, not a deletion;
#   - indirect_check::any_checked, has_draw_or_dispatch and the re-point walk stay as the path for a buffer the
#     survey calls not plain, and for nested pieces.
#   So this form reads and writes less (one copy of every main buffer, and two to three walks per job) but it is not
#   fewer lines than today: direct.cpp +51 lines (22 of them the survey's comment and struct), full_state.cpp +23
#   (this script prints the counts at its end).
# Usage: python3 mkmca_final_backend.py <backend dir> [--anchors-only] [--cuts=3,4,7]
#   --cuts names the proposals to bake (default all three). A cut that failed its compare run is left out by not
#   naming it: the files it alone would change are then not written at all, and the lines of direct.cpp that
#   proposals 3 and 4 share are written for the one that is named.
# A second run, or a run over the test form, is refused.
import hashlib
import os
import sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
flags = [a for a in sys.argv[1:] if a.startswith('--')]
assert len(args) == 1 and all(f == '--anchors-only' or f.startswith('--cuts=') for f in flags), 'usage: mkmca_final_backend.py <backend dir> [--anchors-only] [--cuts=3,4,7]'
CUTS = set('3,4,7'.split(','))
for f in flags:
    if f.startswith('--cuts='):
        CUTS = set(c for c in f[len('--cuts='):].split(',') if c)
assert CUTS and CUTS <= {'3', '4', '7'}, 'cuts are 3, 4 and 7'
P3, P4, P7 = '3' in CUTS, '4' in CUTS, '7' in CUTS
D = args[0]
ANCHORS_ONLY = '--anchors-only' in flags

PINS = {  # main f6f7604a, read 2026-11-30; direct.cpp also as bake 0448f (b) has it (2fb13fe4, 12-02)
    'src/direct.cpp': ('c666fb632c078059daae2e9d3e108ece', '2fb13fe474c25f38529fe2ca9191b33a'),
    'src/full_state.cpp': 'c49ae21fe4526f800afd36b193392501',
    'src/indirect_check.cpp': 'f07ba4bfd87456f1437f30a7b1fe1f5c',
    'include/bc5/indirect_check.hpp': '389f6add51c2e153086ecea023d3c751',
}



def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:80], s.count(a), count)
    return s.replace(a, b)


def load(rel):
    raw = open(os.path.join(D, *rel.split('/')), 'rb').read()
    md5 = hashlib.md5(raw).hexdigest()
    ok = md5 in (PINS[rel] if isinstance(PINS[rel], tuple) else (PINS[rel],))
    print('mkmca_final_backend: %s md5 %s%s' % (rel, md5, '' if ok else ' (NOT an md5 this kit was written against, %s)' % (PINS[rel],)))
    assert ANCHORS_ONLY or ok, rel + ': not the input this kit was written against; --anchors-only lets the anchors decide'
    s = raw.decode('utf-8', 'surrogateescape')
    assert 'mca1' not in s and 'bc5/mca.hpp' not in s, rel + ': the test form is applied here; the final form goes on the original'
    assert 'checked_packet' not in s and 'struct Survey' not in s and 'exp 0367\'s C1' not in s and 'const bool main_direct = ' not in s, rel + ': already applied'
    assert '\r\n' not in s, rel + ': CRLF line ends, not expected in the backend'
    return s


def balance(s):
    return (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'))


out = {}

# ---- indirect_check: the one-packet test, exported -------------------------------------------------------------------
rel = 'include/bc5/indirect_check.hpp'
s = load(rel)
n0 = (balance(s), s.count('\n'))
a = 'bool any_checked(std::span<const std::uint32_t> ib, bool compute_ring);\n'
s = rep(s, a, a + '// The same test for one packet (its header and its length in dwords), for Device::submit\'s survey.\n'
        'bool checked_packet(std::uint32_t header, std::size_t len, bool compute_ring);\n')
if P4:
    out[rel] = (s, n0)

rel = 'src/indirect_check.cpp'
s = load(rel)
n0 = (balance(s), s.count('\n'))
a = '''bool any_checked(std::span<const std::uint32_t> ib, bool compute_ring) {
    for (std::size_t i = 0; i < ib.size();) {
        const std::size_t len = packet_len(ib[i]);
        if (checked_dims(ib[i], len, compute_ring) != 0)
            return true;
        i += len;
    }
    return false;
}
'''
s = rep(s, a, a + '''
bool checked_packet(std::uint32_t header, std::size_t len, bool compute_ring) {
    return checked_dims(header, len, compute_ring) != 0;
}
''')
if P4:
    out[rel] = (s, n0)

# ---- src/full_state.cpp (proposal 7): exp 0367's C1, the loop of experiments/0367-direct-path-cpu/full_state-0367.diff
rel = 'src/full_state.cpp'
s = load(rel)
n0 = (balance(s), s.count('\n'))
a = '#include <algorithm>\n'
s = rep(s, a, a + '#include <cstring>\n')
a = '''std::vector<std::uint32_t> Tracker::emit_prefix() const {
    std::vector<std::uint32_t> out;
    // CONTEXT_CONTROL with load and shadow enables 0x80000000, the form the policy forces.
'''
s = rep(s, a, '''std::vector<std::uint32_t> Tracker::emit_prefix() const {
    std::vector<std::uint32_t> out;
    // exp 0367's C1 (F483; baked by kit mca1 after its compare word showed no difference): the output is reserved once
    // (at most a header and an offset per register) and each run is written in place, its header patched when it
    // closes; the flat arrays are scanned eight slots at a time, so the empty stretches cost one load per eight
    // registers. The packets are the same, in the same order, as the byte-by-byte loop gave.
    std::size_t regs = 0;
    for (int s = 0; s < Spaces; ++s) regs += regs_[s].n;
    out.reserve(16 + 3 * regs + 8 * (packets_.set_base.size() + 5));
    // CONTEXT_CONTROL with load and shadow enables 0x80000000, the form the policy forces.
''')
a = '''        std::uint32_t first = 0;
        std::vector<std::uint32_t> values;
        const auto flush = [&] {
            if (values.empty()) return;
            put_header(out, kSetOp[s], values.size() + 1);
            out.push_back(first);
            out.insert(out.end(), values.begin(), values.end());
            values.clear();
        };
        regs_[s].for_each([&](std::uint32_t off, std::uint32_t v) {
            if (values.empty() || off != first + values.size() || values.size() >= 0x3fff - 1) {
                flush();
                first = off;
            }
            values.push_back(v);
        });
        flush();
    }
'''
s = rep(s, a, '''        std::uint32_t first = 0;
        std::size_t count = 0, head = 0; // the open run: its value count and its header's index in out
        const auto flush = [&] {
            if (count == 0) return;
            out[head] = 0xC0000000u | (static_cast<std::uint32_t>(count) << 16) | (static_cast<std::uint32_t>(kSetOp[s]) << 8);
            count = 0;
        };
        const auto add = [&](std::uint32_t off, std::uint32_t v) {
            if (count == 0 || off != first + count || count >= 0x3fff - 1) {
                flush();
                first = off;
                head = out.size();
                out.push_back(0); // the header, patched by flush
                out.push_back(first);
            }
            out.push_back(v);
            count++;
        };
        const RegFile &r = regs_[s];
        const std::size_t size = r.has.size();
        std::size_t k = 0;
        for (; k + 8 <= size; k += 8) {
            std::uint64_t w = 0;
            std::memcpy(&w, &r.has[k], sizeof(w));
            if (w == 0) continue;
            for (std::size_t j = k; j < k + 8; ++j)
                if (r.has[j] != 0) add(static_cast<std::uint32_t>(j), r.value[j]);
        }
        for (; k < size; ++k)
            if (r.has[k] != 0) add(static_cast<std::uint32_t>(k), r.value[k]);
        for (const auto &[off, v] : r.overflow) add(off, v);
        flush();
    }
''')
if P7:
    out[rel] = (s, n0)

# ---- src/direct.cpp (proposals 4 and 3) -----------------------------------------------------------------------------
rel = 'src/direct.cpp'
s = load(rel)
n0 = (balance(s), s.count('\n'))

# 1. executed_offsets_of becomes survey()
a = '''// Which type-3 packets of `src` survived the filter into `dst` (the filter NOPs in place).
void executed_offsets_of(std::span<const std::uint32_t> src, const std::uint32_t *dst,
                         std::vector<std::uint32_t> &out) {
    for (std::size_t i = 0; i < src.size();) {
        const std::uint32_t h = src[i];
        const std::uint32_t type = h >> 30;
        std::size_t len = 1;
        if (type == 3) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            len = count == 0x3fff ? 1 : count + 2;
            const std::uint32_t op_in = (h >> 8) & 0xff;
            const std::uint32_t op_out = (dst[i] >> 8) & 0xff;
            if (op_in != 0x10 && (dst[i] >> 30) == 3 && op_out != 0x10)
                out.push_back(static_cast<std::uint32_t>(i));
        } else if (type == 0) {
            len = ((h >> 16) & 0x3fff) + 2;
        } else if (type == 2) {
            len = 1;
        } else {
            break;
        }
        i += len;
    }
}
'''
b = '''// One walk over a buffer `src` and its filtered copy `out` (the filter NOPs in place): `executed` gets the type-3
// packets that survived, and three facts about `out` are taken on the way, so that the walks that asked for them one
// by one need not run (the memory-copy audit of 2026-11-30, proposal 4; baked by kit mca1). The facts hold only while
// `plain`: `out` has src's packet boundaries wherever a packet survived. It is not plain after a packet type the
// later walks step over differently (type 1; type 0 with the count 0x3fff), a packet running past the end, or a
// packet whose header length changed without every dword of it being the one-dword NOP; then those walks run.
struct Survey {
    bool plain = true;
    bool any_draw = false;    // a draw or a dispatch (has_draw_or_dispatch's test)
    bool any_ib = false;      // an INDIRECT_BUFFER of 4 dwords or more (the re-point pass's test)
    bool any_checked = false; // a packet indirect_check::apply would check (indirect_check::any_checked's test)
};
Survey survey(std::span<const std::uint32_t> src, const std::uint32_t *out, bool compute_ring, std::vector<std::uint32_t> &executed) {
    Survey s;
    for (std::size_t i = 0; i < src.size();) {
        const std::uint32_t h = src[i];
        const std::uint32_t type = h >> 30;
        std::size_t len = 1;
        if (type == 3) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            len = count == 0x3fff ? 1 : count + 2;
            const std::uint32_t op_in = (h >> 8) & 0xff;
            const std::uint32_t op_out = (out[i] >> 8) & 0xff;
            if (op_in != 0x10 && (out[i] >> 30) == 3 && op_out != 0x10)
                executed.push_back(static_cast<std::uint32_t>(i));
        } else if (type == 0) {
            if (((h >> 16) & 0x3fff) == 0x3fff) s.plain = false;
            len = ((h >> 16) & 0x3fff) + 2;
        } else if (type == 2) {
            len = 1;
        } else {
            s.plain = false;
            break;
        }
        if (i + len > src.size()) {
            s.plain = false;
            break;
        }
        const std::uint32_t ho = out[i];
        const std::uint32_t count_o = (ho >> 16) & 0x3fff;
        std::size_t len_o = 1;
        if (ho >> 30 == 3 || ho >> 30 == 0) len_o = count_o == 0x3fff ? 1 : count_o + 2;
        if (len_o != len) {
            for (std::size_t k = 0; k < len; ++k)
                if (out[i + k] != policy::kNop) s.plain = false;
        } else if (ho >> 30 == 3) {
            const auto op = static_cast<std::uint8_t>((ho >> 8) & 0xff);
            if (count_o != 0x3fff && policy::is_draw_or_dispatch(op)) s.any_draw = true;
            if ((op == 0x3f || op == 0x33) && len >= 4) s.any_ib = true;
            if (indirect_check::checked_packet(ho, len, compute_ring)) s.any_checked = true;
        }
        i += len;
    }
    return s;
}
'''
if P4:
    s = rep(s, a, b)
a = '''    executed_offsets_of(ib, main_out.data(), r.executed_offsets);
'''
if P4:
    s = rep(s, a, '''    Survey sv = survey(ib, main_out.data(), comp, r.executed_offsets);
''')
a = '''        executed_offsets_of(std::span<const std::uint32_t>(pc.src, pc.n), dst + pc.off, ex);
'''
if P4:
    s = rep(s, a, '''        (void)survey(std::span<const std::uint32_t>(pc.src, pc.n), dst + pc.off, comp, ex);
''')
a = '''            executed_offsets_of(std::span<const std::uint32_t>(pc.src, pc.n), cs_io.data(), ex); // in the guest's offsets
'''
if P4 and s.count(a) == 1:
    s = rep(s, a, '''            (void)survey(std::span<const std::uint32_t>(pc.src, pc.n), cs_io.data(), comp, ex); // in the guest's offsets
''')
# bake 0448f: exp 0439's sr439c census inserts a block into the main buffer after the survey: its facts are dropped
a = '''            if (indirect_check::insert_before(main_out, {{at, blk}})) {
                sc439_blocks++;
'''
if P4 and s.count(a) == 1:
    s = rep(s, a, a + '''                sv.plain = false; // a block came in after the survey: the walks decide for this job
''')
assert not P4 or 'executed_offsets_of' not in s, 'a caller of executed_offsets_of is left'

# 2. any_checked from the survey (no pass between the filter and this question adds an indirect draw or dispatch)
a = '(!impl_->gc_nocopy || indirect_check::any_checked(main_out, comp))'
if P4:
    s = rep(s, a, '(!impl_->gc_nocopy || (sv.plain ? sv.any_checked : indirect_check::any_checked(main_out, comp)))')

# 3. the main buffer stays in its vector unless ib_split has to read the image
HAS_DK = 'BC5_0439_DCC_UNCOMPRESSED' in s # bake 0448f's backend has dk439; 0448d's has not
a ='''    for (std::size_t i = 0; i < pro; ++i) dst[i] = pro_v[i];
    for (std::size_t i = pro; i < pro_padded; ++i) dst[i] = policy::kNop;
'''
if P3:
    s = rep(s, '''        if (k == 0) { // filtered above; the epilogue sits between the IB and its padding
            for (std::size_t i = 0; i < main_n; ++i) dst[pc.off + i] = main_out[i];
            for (std::size_t i = main_n; i < pc.padded; ++i) dst[pc.off + i] = policy::kNop;
            for (std::size_t i = 0; i < epi; ++i) dst[pc.off + main_n + i] = epi_v[i];
            continue;
        }
''', '''        if (k == 0) { // filtered above; the epilogue sits between the IB and its padding
            if (!main_direct) { // only a job that ib_split will cut needs the main buffer in the image
                for (std::size_t i = 0; i < main_n; ++i) dst[pc.off + i] = main_out[i];
                for (std::size_t i = main_n; i < pc.padded; ++i) dst[pc.off + i] = policy::kNop;
                for (std::size_t i = 0; i < epi; ++i) dst[pc.off + main_n + i] = epi_v[i];
            }
            continue;
        }
''')
if P3:
    s = rep(s, a, '''    // The main buffer goes from its vector straight to the scratch (below); it is copied into the image first only for
    // a job over the IB size limit, which ib_split cuts and reads as one span (the memory-copy audit, proposal 3).
    // Not with exp 0439's dk439 either (BC5_0439_DCC_UNCOMPRESSED=1): it rewrites the main piece where it lies in the image.
    static const bool dk439_on = [] { const char *e = std::getenv("BC5_0439_DCC_UNCOMPRESSED"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
    const bool main_direct = !dk439_on && pro_padded + pieces[0].padded <= impl_->ib_max_dw;
''' + a)
    if not HAS_DK: # bake 0448d's backend has no dk439: no guard, no word (12-02)
        s = rep(s, '''    // Not with exp 0439's dk439 either (BC5_0439_DCC_UNCOMPRESSED=1): it rewrites the main piece where it lies in the image.
    static const bool dk439_on = [] { const char *e = std::getenv("BC5_0439_DCC_UNCOMPRESSED"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
    const bool main_direct = !dk439_on && pro_padded + pieces[0].padded <= impl_->ib_max_dw;
''', '''    const bool main_direct = pro_padded + pieces[0].padded <= impl_->ib_max_dw;
''')

# 4. the re-point pass
a = '''    for (std::size_t k = 0; k < pieces.size(); ++k) {
        const Piece &pc = pieces[k];
        std::uint32_t *d = dst + pc.off;
        const std::size_t pc_n = k == 0 ? main_n : pc.n'''
assert s.count(a) == 1, 'the re-point loop head found %d times, not once' % s.count(a)
i = s.index(a)
j = s.index(chr(10), i + len(a)) + 1
pcn_line = s[i + len(a) - len('        const std::size_t pc_n = k == 0 ? main_n : pc.n'):j]
s = s[:i] + '''    for (std::size_t k = 0; k < pieces.size(); ++k) {
        const Piece &pc = pieces[k];
''' + ('''        if (k == 0 && sv.plain && !sv.any_ib) continue; // the main buffer holds no INDIRECT_BUFFER, and no pass adds one
''' if P4 else '') + ('''        std::uint32_t *d = k == 0 && main_direct ? main_out.data() : dst + pc.off;
''' if P3 else '''        std::uint32_t *d = dst + pc.off;
''') + pcn_line + s[j:]

# 5. the copy into the scratch
a = '''    // One sequential copy into the uncached scratch (MTYPE_UC, F25); nothing reads it back.
    std::memcpy(impl_->slots[impl_->cur].cpu, impl_->image.data(), bytes);
'''
if P3:
    s = rep(s, a, '''    // Sequential copies into the uncached scratch (MTYPE_UC, F25), front to back; nothing reads it back.
    auto *cpu = static_cast<unsigned char *>(impl_->slots[impl_->cur].cpu);
    if (main_direct) { // the image up to the main buffer, the buffer, its epilogue and NOPs, the image behind it
        const Piece &pc = pieces[0];
        static thread_local std::vector<std::uint32_t> tail;
        tail.assign(pc.padded - main_n, policy::kNop);
        std::copy(epi_v.begin(), epi_v.end(), tail.begin());
        const std::size_t behind = (pc.off + pc.padded) * sizeof(std::uint32_t);
        std::memcpy(cpu, impl_->image.data(), pc.off * sizeof(std::uint32_t));
        std::memcpy(cpu + pc.off * sizeof(std::uint32_t), main_out.data(), main_n * sizeof(std::uint32_t));
        if (!tail.empty()) std::memcpy(cpu + (pc.off + main_n) * sizeof(std::uint32_t), tail.data(), tail.size() * sizeof(std::uint32_t));
        std::memcpy(cpu + behind, reinterpret_cast<const unsigned char *>(impl_->image.data()) + behind, static_cast<std::size_t>(bytes) - behind);
    } else {
        std::memcpy(cpu, impl_->image.data(), bytes);
    }
''')

# 6. the draw question
a = '''        draws = has_draw_or_dispatch(dst + pieces[0].off, main_n);
'''
MAIN = 'main_direct ? main_out.data() : dst + pieces[0].off' if P3 else 'dst + pieces[0].off'
if P4:
    s = rep(s, a, '''        // the filter left no draw or dispatch and no pass adds one: no walk; else the walk decides as before
        draws = !(sv.plain && !sv.any_draw) && has_draw_or_dispatch(''' + MAIN + ''', main_n);
''')
elif P3:
    s = rep(s, a, '''        draws = has_draw_or_dispatch(''' + MAIN + ''', main_n);
''')
if P3 or P4:
    out[rel] = (s, n0)

for rel, (text, (b0, lines0)) in out.items():
    b1 = balance(text)
    assert (b1[0] - b0[0]) == (b1[1] - b0[1]), rel + ': the #if / #endif balance changed'
    assert b1[2] == b0[2], rel + ': the brace balance changed'
    open(os.path.join(D, *rel.split('/')), 'wb').write(text.encode('utf-8', 'surrogateescape'))
    print('mkmca_final_backend: wrote %s md5 %s (%+d lines)' % (rel, hashlib.md5(text.encode('utf-8', 'surrogateescape')).hexdigest(), text.count('\n') - lines0))
print('mkmca_final_backend: done: cuts %s; no word, no compare word, no bc5/mca.hpp%s' % (','.join(sorted(CUTS)), '; executed_offsets_of removed' if P4 else ''))
