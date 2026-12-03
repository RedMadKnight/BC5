#!/usr/bin/env python3
# BC5 kit mca1 (the memory-copy audit of 2026-11-30, notes/mem-copy-audit/PLAN.md): proposals 3, 4 and 7 and the
# compare word, applied to an export of the backend. One patcher, four switches, each OFF unless exactly "1"
# (bc5/mca.hpp says what each does). Nothing is keyed to a title, nothing is kept between runs, and with every
# word unset the code runs today's statements in today's order.
# Usage: python3 mkmca_backend.py <backend dir> [--anchors-only]
#   <backend dir> holds src/direct.cpp, src/full_state.cpp, src/indirect_check.cpp, include/bc5/indirect_check.hpp;
#   mca.hpp must lie beside this script and is copied to include/bc5/mca.hpp.
#   Without --anchors-only the four inputs must have the md5 this kit was written against (main f6f7604a); with it
#   only the anchors decide, and the md5 of each input is printed for the record.
# A second run is refused (the files already name the kit).
#
# What changes, file by file:
#   include/bc5/indirect_check.hpp, src/indirect_check.cpp
#       + checked_packet(header, len, compute_ring): checked_dims of one packet, exported for the survey. No change
#         to any existing function.
#   src/full_state.cpp (proposal 7, BC5_MCA_PREFIX_FAST)
#       Tracker::emit_prefix: with the word on, each register space is emitted by mca::emit_space_fast (exp 0367's
#       C1); with BC5_MCA_CHECK the old loop runs too, the two vectors are compared and the old one is returned.
#   src/direct.cpp
#       proposal 4 (BC5_MCA_SURVEY): mca::survey in place of executed_offsets_of; indirect_check::any_checked, the
#       main buffer's re-point walk and has_draw_or_dispatch are skipped where the survey answers them.
#       proposal 3 (BC5_MCA_ONE_COPY): the main buffer is not copied into the image; the scratch is written from the
#       image's head, the main vector, a small tail and the image's rest. A job over the IB size limit (ib_split
#       reads the image) keeps the old copy.
#       BC5_MCA_CHECK: every skipped walk and the old image copy run as well and are compared; counts in the
#       summary line ("bc5-direct: mca1 ...") at open, every 4,096 jobs and at close.
import hashlib
import os
import shutil
import sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
flags = [a for a in sys.argv[1:] if a.startswith('--')]
assert len(args) == 1 and all(f == '--anchors-only' for f in flags), 'usage: mkmca_backend.py <backend dir> [--anchors-only]'
D = args[0]
ANCHORS_ONLY = '--anchors-only' in flags
HERE = os.path.dirname(os.path.abspath(__file__))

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
    p = os.path.join(D, *rel.split('/'))
    raw = open(p, 'rb').read()
    md5 = hashlib.md5(raw).hexdigest()
    ok = md5 in (PINS[rel] if isinstance(PINS[rel], tuple) else (PINS[rel],))
    print('mkmca_backend: %s md5 %s%s' % (rel, md5, '' if ok else ' (NOT an md5 this kit was written against, %s)' % (PINS[rel],)))
    assert ANCHORS_ONLY or ok, rel + ': not the input this kit was written against; --anchors-only lets the anchors decide'
    s = raw.decode('utf-8', 'surrogateescape')
    assert 'mca1' not in s and 'bc5/mca.hpp' not in s, rel + ': already applied'
    assert '\r\n' not in s, rel + ': CRLF line ends, not expected in the backend'
    return s


def store(rel, s, n0):
    assert (s.count('\n#if') - n0[0]) == (s.count('\n#endif') - n0[1]), rel + ': the #if / #endif balance changed'
    assert s.count('{') - s.count('}') == n0[2], rel + ': the brace balance changed'
    open(os.path.join(D, *rel.split('/')), 'wb').write(s.encode('utf-8', 'surrogateescape'))


def balance(s):
    return (s.count('\n#if'), s.count('\n#endif'), s.count('{') - s.count('}'))


out = {}

# ---- include/bc5/indirect_check.hpp ---------------------------------------------------------------------------------
rel = 'include/bc5/indirect_check.hpp'
s = load(rel)
n0 = balance(s)
a = 'bool any_checked(std::span<const std::uint32_t> ib, bool compute_ring);\n'
s = rep(s, a, a + '// kit mca1: the same test for one packet (header and its length in dwords), for bc5/mca.hpp\'s survey.\n'
        'bool checked_packet(std::uint32_t header, std::size_t len, bool compute_ring);\n')
out[rel] = (s, n0)

# ---- src/indirect_check.cpp -----------------------------------------------------------------------------------------
rel = 'src/indirect_check.cpp'
s = load(rel)
n0 = balance(s)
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
bool checked_packet(std::uint32_t header, std::size_t len, bool compute_ring) { // kit mca1
    return checked_dims(header, len, compute_ring) != 0;
}
''')
out[rel] = (s, n0)

# ---- src/full_state.cpp (proposal 7) --------------------------------------------------------------------------------
rel = 'src/full_state.cpp'
s = load(rel)
n0 = balance(s)
a = '#include "bc5/full_state.hpp"\n'
s = rep(s, a, a + '#include "bc5/mca.hpp" // kit mca1 (BC5_MCA_PREFIX_FAST)\n')
a = '''std::vector<std::uint32_t> Tracker::emit_prefix() const {
    std::vector<std::uint32_t> out;
'''
s = rep(s, a, '''namespace {
thread_local int t_mca1_form = -1; // kit mca1: -1 the word decides, 0 the old loop (the compare word's reference)
} // namespace

std::vector<std::uint32_t> Tracker::emit_prefix() const {
    std::vector<std::uint32_t> out;
    const bool mca1_fast = t_mca1_form < 0 && mca::prefix_fast(); // kit mca1: exp 0367's C1, same packets
''')
a = '''    for (int s = 0; s < Spaces; ++s) {
        // Runs of consecutive registers, at most 0x3ffe values per packet.
        std::uint32_t first = 0;
        std::vector<std::uint32_t> values;
'''
s = rep(s, a, '''    for (int s = 0; s < Spaces; ++s) {
        if (mca1_fast) { // kit mca1
            mca::emit_space_fast(out, kSetOp[s], regs_[s].has, regs_[s].value, regs_[s].overflow);
            continue;
        }
        // Runs of consecutive registers, at most 0x3ffe values per packet.
        std::uint32_t first = 0;
        std::vector<std::uint32_t> values;
''')
a = '''    put(0x2a, packets_.index_type);
    put(0x2f, packets_.num_instances);
    return out;
}
'''
s = rep(s, a, '''    put(0x2a, packets_.index_type);
    put(0x2f, packets_.num_instances);
    if (mca1_fast) { // kit mca1: count it; with the compare word build the old prefix too and return that one
        mca::counters().prefixes++;
        if (mca::check()) {
            t_mca1_form = 0;
            std::vector<std::uint32_t> ref = emit_prefix();
            t_mca1_form = -1;
            if (ref != out) {
                mca::counters().bad_prefix++;
                if (mca::may_print())
                    std::fprintf(stderr, "bc5-direct: mca1 DIFFERENCE: prefix of %zu dwords by the fast loop, %zu by the old one\\n", out.size(), ref.size());
            }
            return ref;
        }
    }
    return out;
}
''')
out[rel] = (s, n0)

# ---- src/direct.cpp (proposals 4 and 3) -----------------------------------------------------------------------------
rel = 'src/direct.cpp'
s = load(rel)
n0 = balance(s)
a = '#include "bc5/indirect_check.hpp"\n'
s = rep(s, a, a + '#include "bc5/mca.hpp" // kit mca1\n')

# the summary: at close with the others, and once at open
a = '''    void summary(const char *when = "at close") { // also every 2000 shadowed jobs: a killed emulator never gets here
'''
s = rep(s, a, a + '''        if (when[0] == 'a') mca::summary("at close"); // kit mca1
''')
a = '''    if (const char *e = std::getenv("BC5_DIRECT_SHADOW_LABELS"); env_on(e)) {'''
s = rep(s, a, '''    mca::summary("at open"); // kit mca1: says which words are on (nothing when none is)
''' + a)

# helper for the any_checked question, beside has_draw_or_dispatch
a = '''// Does a filtered IB still hold a draw or a dispatch?
bool has_draw_or_dispatch(const std::uint32_t *d, std::size_t n) {'''
s = rep(s, a, '''// kit mca1 (BC5_MCA_SURVEY): indirect_check::any_checked answered by the survey where it is valid. The passes between
// the filter and this question insert waits and context registers, never an indirect draw or dispatch, so the answer
// taken right after the filter holds; the compare word asks the old walk as well and uses its answer.
bool mca1_any_checked(const mca::Survey &sv, std::span<const std::uint32_t> ib, bool comp) {
    if (!sv.valid) return indirect_check::any_checked(ib, comp);
    if (mca::check()) {
        const bool ref = indirect_check::any_checked(ib, comp);
        if (ref != sv.any_checked) {
            mca::counters().bad_checked++;
            if (mca::may_print())
                std::fprintf(stderr, "bc5-direct: mca1 DIFFERENCE: any_checked %d by the old walk, %d by the survey (%zu dwords)\\n", ref ? 1 : 0, sv.any_checked ? 1 : 0, ib.size());
        }
        return ref;
    }
    mca::counters().skipped_checked++;
    return sv.any_checked;
}

''' + a)

# 1. the survey in place of executed_offsets_of (the main buffer only)
a = '''    policy::filter(policy::Policy::builtin(), ib, main_out, fopt, r.filter);
    executed_offsets_of(ib, main_out.data(), r.executed_offsets);
'''
s = rep(s, a, '''    policy::filter(policy::Policy::builtin(), ib, main_out, fopt, r.filter);
    mca::Survey mca1_sv; // kit mca1 (BC5_MCA_SURVEY): not valid unless the word is on and the buffer is plain
    if (mca::survey_on()) {
        const std::size_t ex0 = r.executed_offsets.size();
        mca1_sv = mca::survey(ib, main_out.data(), policy::kNop, r.executed_offsets, [](std::uint8_t op) { return policy::is_draw_or_dispatch(op); },
                              [comp](std::uint32_t h, std::size_t len) { return indirect_check::checked_packet(h, len, comp); });
        mca::counters().survey_jobs++;
        if (!mca1_sv.valid) mca::counters().survey_not_uniform++;
        if (mca::check()) {
            std::vector<std::uint32_t> ref(r.executed_offsets.begin(), r.executed_offsets.begin() + static_cast<std::ptrdiff_t>(ex0));
            executed_offsets_of(ib, main_out.data(), ref);
            if (ref != r.executed_offsets) {
                mca::counters().bad_executed++;
                if (mca::may_print())
                    std::fprintf(stderr, "bc5-direct: mca1 DIFFERENCE: executed offsets, %zu by the old walk, %zu by the survey (%zu dwords)\\n", ref.size(), r.executed_offsets.size(), ib.size());
                r.executed_offsets = std::move(ref);
            }
        }
    } else {
        executed_offsets_of(ib, main_out.data(), r.executed_offsets);
    }
''')

# 2. any_checked
a = '(!impl_->gc_nocopy || indirect_check::any_checked(main_out, comp))'
s = rep(s, a, '(!impl_->gc_nocopy || mca1_any_checked(mca1_sv, main_out, comp))')

# 3. one copy: the decision, before the image is laid out
HAS_DK = 'BC5_0439_DCC_UNCOMPRESSED' in s # bake 0448f's backend has dk439; 0448d's has not (12-02: the guard's getenv added the word there)
a = '''    for (std::size_t i = 0; i < pro; ++i) dst[i] = pro_v[i];
    for (std::size_t i = pro; i < pro_padded; ++i) dst[i] = policy::kNop;
'''
s = rep(s, a, '''    // kit mca1 (BC5_MCA_ONE_COPY): the main buffer stays in its vector and is written to the scratch from there. Not
    // for a job over the IB size limit: ib_split reads the executed image as one span.
    // Not with exp 0439's dk439 either (BC5_0439_DCC_UNCOMPRESSED=1): it rewrites the main piece where it lies in the image.
    static const bool mca1_dk439 = [] { const char *e = std::getenv("BC5_0439_DCC_UNCOMPRESSED"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
    const bool mca1_direct = mca::one_copy() && !mca1_dk439 && pro_padded + pieces[0].padded <= impl_->ib_max_dw && main_n + epi <= pieces[0].padded &&
                             (pieces[0].off + pieces[0].padded) * sizeof(std::uint32_t) <= bytes;
    if (mca::one_copy() && !mca1_direct) mca::counters().one_copy_fallback++;
    const auto mca1_old_main = [&] { // the old copy of the main piece into the image (also the compare word's reference)
        const Piece &pc = pieces[0];
        for (std::size_t i = 0; i < main_n; ++i) dst[pc.off + i] = main_out[i];
        for (std::size_t i = main_n; i < pc.padded; ++i) dst[pc.off + i] = policy::kNop;
        for (std::size_t i = 0; i < epi; ++i) dst[pc.off + main_n + i] = epi_v[i];
    };
''' + a)
if not HAS_DK:
    s = rep(s, '''    // Not with exp 0439's dk439 either (BC5_0439_DCC_UNCOMPRESSED=1): it rewrites the main piece where it lies in the image.
    static const bool mca1_dk439 = [] { const char *e = std::getenv("BC5_0439_DCC_UNCOMPRESSED"); return e != nullptr && e[0] == '1' && e[1] == 0; }();
''', '''    static const bool mca1_dk439 = false; // this backend has no exp 0439 dk439 (it came with bake 0448f)
''')
a = '''        if (k == 0) { // filtered above; the epilogue sits between the IB and its padding
            for (std::size_t i = 0; i < main_n; ++i) dst[pc.off + i] = main_out[i];
            for (std::size_t i = main_n; i < pc.padded; ++i) dst[pc.off + i] = policy::kNop;
            for (std::size_t i = 0; i < epi; ++i) dst[pc.off + main_n + i] = epi_v[i];
            continue;
        }
'''
s = rep(s, a, '''        if (k == 0) { // filtered above; the epilogue sits between the IB and its padding
            if (!mca1_direct) mca1_old_main(); // kit mca1: the same three loops, moved into the lambda above
            continue;
        }
''')

# 4. the re-point pass: the main piece from its vector when it is not in the image; skipped when it holds no IB
# The pc_n line differs between backends (bake 0448f adds exp 0439's sr439c piece blocks to it): the anchor is the loop's
# head up to "pc_n = k == 0 ? main_n : pc.n", and the skip goes behind that line, whatever its tail.
a = '''    for (std::size_t k = 0; k < pieces.size(); ++k) {
        const Piece &pc = pieces[k];
        std::uint32_t *d = dst + pc.off;
        const std::size_t pc_n = k == 0 ? main_n : pc.n'''
assert s.count(a) == 1, 'the re-point loop\'s head found %d times, not once' % s.count(a)
i = s.index(a)
j = s.index('\n', i + len(a)) + 1
pcn_line = s[i + len(a) - len('        const std::size_t pc_n = k == 0 ? main_n : pc.n'):j]
s = s[:i] + '''    for (std::size_t k = 0; k < pieces.size(); ++k) {
        const Piece &pc = pieces[k];
        std::uint32_t *d = k == 0 && mca1_direct ? main_out.data() : dst + pc.off; // kit mca1
''' + pcn_line + '''        if (k == 0 && mca1_sv.valid && !mca1_sv.any_ib) { // kit mca1 (BC5_MCA_SURVEY): no INDIRECT_BUFFER in the main buffer
            if (!mca::check()) {
                mca::counters().skipped_repoint++;
                continue;
            }
            if (mca::any_ib_old(d, pc_n)) { // the old walk runs below
                mca::counters().bad_repoint++;
                if (mca::may_print()) std::fprintf(stderr, "bc5-direct: mca1 DIFFERENCE: the survey saw no INDIRECT_BUFFER, the re-point walk finds one (%zu dwords)\\n", pc_n);
            }
        }
''' + s[j:]

# 4b. bake 0448f: exp 0439's sr439c census inserts a block into the main buffer after the survey (an armed frame): the
# survey's three facts no longer describe that buffer, so they are dropped for it and the old walks run (only if present)
a = '''            if (indirect_check::insert_before(main_out, {{at, blk}})) {
                sc439_blocks++;
'''
if s.count(a) == 1:
    s = rep(s, a, a + '''                mca1_sv.valid = false; // kit mca1: a block came in after the survey; the old walks decide for this job
''')
else:
    assert s.count(a) == 0 and 'bc5_sr439c_block' not in s, 'the sr439c block is there in another form: re-anchor'

# 5. the copy into the scratch
a = '''    std::memcpy(impl_->slots[impl_->cur].cpu, impl_->image.data(), bytes);
    r.prep_copy_ms += now_ms() - t_phase;
'''
s = rep(s, a, '''    if (mca1_direct) { // kit mca1 (BC5_MCA_ONE_COPY)
        static thread_local std::vector<std::uint32_t> mca1_tail;
        mca::Writer mca1_w{static_cast<unsigned char *>(impl_->slots[impl_->cur].cpu), mca::check()};
        const bool wrote = mca::write_job(mca1_w, impl_->image.data(), static_cast<std::size_t>(bytes), pieces[0].off, pieces[0].padded,
                                          std::span<const std::uint32_t>(main_out.data(), main_n), epi_v, policy::kNop, mca1_tail);
        mca::counters().one_copy_jobs++;
        if (!wrote || mca::check()) {
            mca1_old_main(); // the image as the old code has it
            const bool same = wrote && mca::fnv(0xcbf29ce484222325ull, impl_->image.data(), static_cast<std::size_t>(bytes)) == mca1_w.h;
            if (!same) {
                mca::counters().bad_image++;
                if (mca::may_print()) std::fprintf(stderr, "bc5-direct: mca1 DIFFERENCE: the scratch written in pieces is not the old image (%llu bytes, main %zu dwords); the old copy is used\\n", static_cast<unsigned long long>(bytes), main_n);
                std::memcpy(impl_->slots[impl_->cur].cpu, impl_->image.data(), bytes);
            }
        }
    } else {
        std::memcpy(impl_->slots[impl_->cur].cpu, impl_->image.data(), bytes);
    }
    if (mca::check()) // kit mca1: the image is whole here in both forms
        mca::counters().stream_hash = mca::fnv(mca::counters().stream_hash.load(), impl_->image.data(), static_cast<std::size_t>(bytes));
    mca::job_done();
    r.prep_copy_ms += now_ms() - t_phase;
''')

# 6. has_draw_or_dispatch on the main buffer
a = '''        draws = has_draw_or_dispatch(dst + pieces[0].off, main_n);
'''
s = rep(s, a, '''        const std::uint32_t *mca1_main = mca1_direct ? main_out.data() : dst + pieces[0].off; // kit mca1
        if (mca1_sv.valid && !mca1_sv.any_draw && !mca::check()) { // kit mca1 (BC5_MCA_SURVEY): the filter left no draw, no pass adds one
            draws = false;
            mca::counters().skipped_draw++;
        } else {
            draws = has_draw_or_dispatch(mca1_main, main_n);
            if (draws && mca1_sv.valid && !mca1_sv.any_draw) {
                mca::counters().bad_draw++;
                if (mca::may_print()) std::fprintf(stderr, "bc5-direct: mca1 DIFFERENCE: the survey saw no draw, the old walk finds one (%zu dwords)\\n", main_n);
            }
        }
''')
out[rel] = (s, n0)

# every anchor held: write
for rel, (text, n0) in out.items():
    store(rel, text, n0)
shutil.copyfile(os.path.join(HERE, 'mca.hpp'), os.path.join(D, 'include', 'bc5', 'mca.hpp'))
for rel in list(out) + ['include/bc5/mca.hpp']:
    print('mkmca_backend: wrote %s md5 %s' % (rel, hashlib.md5(open(os.path.join(D, *rel.split('/')), 'rb').read()).hexdigest()))
print('mkmca_backend: done: checked_packet exported; emit_prefix (PREFIX_FAST); survey, any_checked, re-point, draw (SURVEY); one copy (ONE_COPY); compare word and summary (CHECK)')
