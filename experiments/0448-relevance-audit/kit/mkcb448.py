#!/usr/bin/env python3
# BC5 exp 0448 (tag cb448): the queue's SET_BASE carried into the next buffer, as a console's command processor
# keeps it. The defect (kit/STALL-CATCHER-PLAN.md): the unit carries base index 1 across the buffers of a kind and
# counts an indirect draw or dispatch with a carried base as checked by the GPU, while the backend starts every
# buffer with no base and gives such a packet a PFP_SYNC_ME alone; and on the one GFX ring the base the command
# processor holds is whatever the last buffer set, of any queue. About 30,000 such packets a run of the second title.
# The fix, behind BC5_DIRECT_CARRIED_BASE=1 (off unless set and not "0"; read in lean and normal; no title key):
#   - the unit hands the kind's carried base to the backend with the buffer (FilterOptions::carried_base1);
#   - the backend starts its walk with it (the check and exp 0381's argument journal), and before a buffer's first
#     base-relative indirect draw or dispatch that has no SET_BASE of this buffer in front of it, it emits
#     SET_BASE index 1 = the carried base (4 dwords, once per buffer): what a console has as state at that packet.
#     A buffer that sets its own base first is left as it is, also when it sets the base to address 0.
# Counted (FilterStats, the unit's "gpu check:" journal line): bases set again, and of the packets still without a
# base those that follow the buffer's own SET_BASE to 0.
# Usage: python3 mkcb448.py <backend dir> [<dir with bc5LleAgc.cpp>]
#   <backend dir>: include/bc5/indirect_check.hpp, include/bc5/policy.hpp, src/indirect_check.cpp, src/direct.cpp,
#   tests/indirect_check_test.cpp (the test file is optional). The unit is patched when its directory is given.
import os
import sys

assert len(sys.argv) in (2, 3), 'usage: mkcb448.py <backend dir> [<unit dir>]'
B = sys.argv[1]
U = sys.argv[2] if len(sys.argv) == 3 else None
done = []


def edit(path, pairs, mark):
    raw = open(path, 'rb').read().decode('utf-8', 'surrogateescape')
    assert mark not in raw, path + ': already applied'
    crlf = '\r\n' in raw
    s = raw.replace('\r\n', '\n')
    for a, b in pairs:
        assert s.count(a) == 1, '%s: anchor %r found %d times, not 1' % (os.path.basename(path), a[:60], s.count(a))
        s = s.replace(a, b)
    assert mark in s
    open(path, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
    done.append(os.path.basename(path))


edit(os.path.join(B, 'include', 'bc5', 'indirect_check.hpp'), [
    ('    std::uint32_t unbased = 0;         // dispatches without a known base: PFP_SYNC_ME only\n',
     '    std::uint32_t unbased = 0;         // dispatches without a known base: PFP_SYNC_ME only\n'
     '    std::uint32_t unbased_zero = 0;    // ... of them behind this buffer\'s own SET_BASE to address 0 (exp 0448)\n'
     '    std::uint32_t base_reemitted = 0;  // SET_BASE index 1 emitted with the caller\'s base (exp 0448, reemit_base)\n'),
    ('                                 ArgsFlush args_flush = ArgsFlush::off, bool flush_draws = false);\n',
     '                                 ArgsFlush args_flush = ArgsFlush::off, bool flush_draws = false,\n'
     '                                 bool reemit_base = false);\n'
     '// Experiment 0448 (reemit_base): `base` is then the base the queue\'s earlier buffer left (a console\'s command\n'
     '// processor keeps SET_BASE across the buffers of a queue; here several queues share the GFX ring\'s). Before the\n'
     '// first base-relative packet this pass checks, when no SET_BASE index 1 of this buffer precedes it and the base\n'
     '// is not 0, SET_BASE index 1 = base is emitted once (4 dwords, Stats::base_reemitted). Not on a compute ring.\n'),
], 'reemit_base')

edit(os.path.join(B, 'src', 'indirect_check.cpp'), [
    ('                                 std::uint64_t copy_va, ArgsFlush args_flush, bool flush_draws) {\n',
     '                                 std::uint64_t copy_va, ArgsFlush args_flush, bool flush_draws,\n'
     '                                 bool reemit_base) {\n'),
    ('    std::uint64_t base = base_in;\n',
     '    std::uint64_t base = base_in;\n'
     '    bool own_base = false;  // experiment 0448: a SET_BASE index 1 of this buffer was seen\n'
     '    bool reemitted = false; // experiment 0448: the caller\'s base was set again, once\n'),
    ('            base = (static_cast<std::uint64_t>(ib[i + 2]) & ~3ull) |\n'
     '                   (static_cast<std::uint64_t>(ib[i + 3] & 0xffffu) << 32);\n'
     '        }\n'
     '        std::uint64_t restore_base = 0;',
     '            base = (static_cast<std::uint64_t>(ib[i + 2]) & ~3ull) |\n'
     '                   (static_cast<std::uint64_t>(ib[i + 3] & 0xffffu) << 32);\n'
     '            own_base = true;\n'
     '        }\n'
     '        std::uint64_t restore_base = 0;'),
    ('            if (base != 0 || compute_ring) {\n',
     '            if (base != 0 || compute_ring) {\n'
     '                if (reemit_base && !compute_ring && !own_base && !reemitted) {\n'
     '                    // experiment 0448: the queue\'s base as its earlier buffer left it (kSetBase: index, low, high)\n'
     '                    out.insert(out.end(), {kSetBase, 1u, static_cast<std::uint32_t>(base & 0xfffffffcull),\n'
     '                                           static_cast<std::uint32_t>((base >> 32) & 0xffffu)});\n'
     '                    reemitted = true;\n'
     '                    stats.base_reemitted++;\n'
     '                }\n'),
    ('                out.insert(out.end(), {kPfpSyncMe, 0u});\n                stats.unbased++;\n',
     '                out.insert(out.end(), {kPfpSyncMe, 0u});\n                stats.unbased++;\n'
     '                if (own_base)\n                    stats.unbased_zero++; // experiment 0448\n'),
], 'reemit_base')

edit(os.path.join(B, 'include', 'bc5', 'policy.hpp'), [
    ('    std::uint64_t gpu_check_unbased = 0; // the same without a known base: PFP_SYNC_ME only\n',
     '    std::uint64_t gpu_check_unbased = 0; // the same without a known base: PFP_SYNC_ME only\n'
     '    std::uint64_t gpu_check_unbased_zero = 0;   // ... of them behind the buffer\'s own SET_BASE to 0 (exp 0448)\n'
     '    std::uint64_t gpu_check_base_reemitted = 0; // SET_BASE index 1 set again from carried_base1 (exp 0448)\n'),
    ('    std::uint64_t mec_indirect_base = 0;\n',
     '    std::uint64_t mec_indirect_base = 0;\n'
     '    // Experiment 0448: the SET_BASE index 1 base the queue\'s earlier buffer left (0: none, or not given), and\n'
     '    // whether Device::submit sets it again in front of a GFX buffer\'s first base-relative indirect packet that\n'
     '    // has no SET_BASE of its own before it (indirect_check::apply, reemit_base). Used only when\n'
     '    // mec_indirect_base is 0 and the job goes to the GFX ring.\n'
     '    std::uint64_t carried_base1 = 0;\n'
     '    bool reemit_base = false;\n'),
], 'carried_base1')

edit(os.path.join(B, 'src', 'direct.cpp'), [
    ('    std::vector<std::size_t> flag_refs;\n    std::vector<draw_args::Rec> da_recs;',
     '    std::vector<std::size_t> flag_refs;\n'
     '    // experiment 0448: the base the walk starts with: the queue\'s carried one on the GFX ring when the caller gives it\n'
     '    const std::uint64_t base0 = (!comp && opt.mec_indirect_base == 0) ? opt.carried_base1 : opt.mec_indirect_base;\n'
     '    std::vector<draw_args::Rec> da_recs;'),
    ('        da_recs = draw_args::scan(main_out, opt.mec_indirect_base, &Impl::da_read, &unbased);\n',
     '        da_recs = draw_args::scan(main_out, base0, &Impl::da_read, &unbased);\n'),
    ('        main_out = indirect_check::apply(main_out, opt.mec_indirect_base, check_max,\n',
     '        main_out = indirect_check::apply(main_out, base0, check_max,\n'),
    ('                                         impl_->env_args_flush, impl_->env_flush_draws); // experiment 0380 (F617)\n',
     '                                         impl_->env_args_flush, impl_->env_flush_draws, // experiment 0380 (F617)\n'
     '                                         opt.reemit_base && !comp && opt.mec_indirect_base == 0); // experiment 0448\n'),
    ('        r.filter.gpu_check_unbased += st.unbased;\n',
     '        r.filter.gpu_check_unbased += st.unbased;\n'
     '        r.filter.gpu_check_unbased_zero += st.unbased_zero;     // experiment 0448\n'
     '        r.filter.gpu_check_base_reemitted += st.base_reemitted; // experiment 0448\n'),
], 'carried_base1')

T = os.path.join(B, 'tests', 'indirect_check_test.cpp')
if os.path.exists(T):
    raw = open(T, 'rb').read().decode('utf-8', 'surrogateescape')
    assert 'exp 0448' not in raw, 'indirect_check_test.cpp: already applied'
    crlf = '\r\n' in raw
    s = raw.replace('\r\n', '\n')
    s = s.rstrip('\n') + '\n' + r'''
TEST_CASE("indirect_check: exp 0448, a base carried from the queue's earlier buffer is set again and checked",
          "[indirect_check]") {
    const std::uint64_t carried = 0x12'3456'7000ull;
    const auto run = [&](const std::vector<std::uint32_t> &ib, std::uint64_t base, bool reemit,
                         indirect_check::Stats &st) {
        std::vector<std::size_t> refs;
        return indirect_check::apply(ib, base, kMax, kDrawMax, refs, st, false, nullptr, false, false, false,
                                     indirect_check::ArgsWb::off, 0, indirect_check::ArgsFlush::off, false, reemit);
    };
    { // no SET_BASE in the buffer: the carried base is set once, both dispatches are checked against it
        const std::vector<std::uint32_t> ib = {kDispatchIndirect, 0x40u, 0x41u, kDispatchIndirect, 0x80u, 0x41u};
        indirect_check::Stats st;
        const auto out = run(ib, carried, true, st);
        CHECK(st.checked == 2);
        CHECK(st.unbased == 0);
        CHECK(st.base_reemitted == 1);
        REQUIRE(out.size() == ib.size() + 4 + 2 * indirect_check::kCheckDwords);
        CHECK(out[0] == 0xC0021100u); // SET_BASE
        CHECK(out[1] == 1u);
        CHECK(out[2] == 0x34567000u);
        CHECK(out[3] == 0x12u);
        CHECK(out[4] == 0xC0033700u); // the check's first WRITE_DATA follows
        CHECK(st.inserted_dwords == 4 + 2 * indirect_check::kCheckDwords);
    }
    { // the buffer's own SET_BASE first: nothing is added in front, its base is the one checked
        const std::vector<std::uint32_t> ib = {0xC0021100u, 1u, 0x00002000u, 0x11u, kDispatchIndirect, 0x40u, 0x41u};
        indirect_check::Stats st;
        const auto out = run(ib, carried, true, st);
        CHECK(st.checked == 1);
        CHECK(st.base_reemitted == 0);
        REQUIRE(out.size() == ib.size() + indirect_check::kCheckDwords);
        CHECK(out[0] == 0xC0021100u);
        CHECK(out[2] == 0x00002000u);
        CHECK(out[4] == 0xC0033700u);
    }
    { // the buffer's own SET_BASE to address 0: left as it is (PFP_SYNC_ME only), counted apart
        const std::vector<std::uint32_t> ib = {0xC0021100u, 1u, 0u, 0u, kDispatchIndirect, 0x40u, 0x41u};
        indirect_check::Stats st;
        const auto out = run(ib, carried, true, st);
        CHECK(st.checked == 0);
        CHECK(st.unbased == 1);
        CHECK(st.unbased_zero == 1);
        CHECK(st.base_reemitted == 0);
        CHECK(out.size() == ib.size() + 2);
    }
    { // no carried base, or the switch off with no base given: as before
        const std::vector<std::uint32_t> ib = {kDispatchIndirect, 0x40u, 0x41u};
        indirect_check::Stats st;
        const auto out = run(ib, 0, true, st);
        CHECK(st.unbased == 1);
        CHECK(st.unbased_zero == 0);
        CHECK(st.base_reemitted == 0);
        CHECK(out.size() == ib.size() + 2);
        indirect_check::Stats st2;
        const auto out2 = run(ib, 0, false, st2);
        CHECK(out2 == out);
    }
    { // a caller's base without reemit_base (the compute-form rewrite's base): checked, no SET_BASE added
        const std::vector<std::uint32_t> ib = {kDispatchIndirect, 0x40u, 0x41u};
        indirect_check::Stats st;
        const auto out = run(ib, carried, false, st);
        CHECK(st.checked == 1);
        CHECK(st.base_reemitted == 0);
        CHECK(out.size() == ib.size() + indirect_check::kCheckDwords);
    }
}
'''
    open(T, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
    done.append('indirect_check_test.cpp')

if U is not None:
    edit(os.path.join(U, 'bc5LleAgc.cpp'), [
        ('\topt.gpu_check_draw_max[0] = 1u << 20;\n\topt.gpu_check_draw_max[1] = 64;\n',
         '\topt.gpu_check_draw_max[0] = 1u << 20;\n\topt.gpu_check_draw_max[1] = 64;\n'
         '\t{ // exp 0448 (tag cb448), BC5_DIRECT_CARRIED_BASE=1 (off unless set and not "0"): the kind\'s carried SET_BASE index 1\n'
         '\t  // goes to the backend with the buffer, which sets it again in front of the buffer\'s first base-relative\n'
         '\t  // indirect packet that has no SET_BASE of its own before it (a console\'s command processor keeps the base\n'
         '\t  // across a queue\'s buffers; here the GFX ring\'s holds whatever the last buffer of any queue set).\n'
         '\t\tstatic const bool cb448 = bc5::env_on(std::getenv("BC5_DIRECT_CARRIED_BASE"));\n'
         '\t\topt.carried_base1 = 0;\n'
         '\t\topt.reemit_base   = false;\n'
         '\t\tif (cb448) {\n'
         '\t\t\tstd::lock_guard<std::mutex> lk(g_carried_mutex);\n'
         '\t\t\topt.carried_base1 = g_carried[std::strncmp(kind, "acb", 3) == 0 ? 1 : 0].base1;\n'
         '\t\t\topt.reemit_base   = true;\n'
         '\t\t}\n'
         '\t}\n'),
        ('\t\tstatic std::atomic<uint64_t> checked {0}, unbased {0}, skipped {0}, ibs {0};\n',
         '\t\tstatic std::atomic<uint64_t> checked {0}, unbased {0}, skipped {0}, ibs {0};\n'
         '\t\tstatic std::atomic<uint64_t> cb448_zero {0}, cb448_set {0}; // exp 0448 (tag cb448)\n'
         '\t\tcb448_zero += r.filter.gpu_check_unbased_zero;\n'
         '\t\tcb448_set += r.filter.gpu_check_base_reemitted;\n'),
        ('NOP-ed (a COND_EXEC range too long)\\n", checked.load(), unbased.load(),\n\t\t\t        skipped.load());\n',
         'NOP-ed (a COND_EXEC range too long); exp 0448: of those without a base %" PRIu64 " behind their buffer\'s own SET_BASE to 0, carried bases set again %" PRIu64 "\\n", checked.load(), unbased.load(),\n'
         '\t\t\t        skipped.load(), cb448_zero.load(), cb448_set.load());\n'),
    ], 'cb448')

print('mkcb448: ' + ', '.join(done))
