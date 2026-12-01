#!/usr/bin/env python3
# BC5 exp 0448, the "no behaviour change" bake, cut 2, block 1, on top of cut 1 (mk0448a.py, groups abc):
#   e  the backend device's seven exp-0380 arms: the zero-dimension guard, the forced start, the lowered y and z
#      limits, the argument copy with its 4 KiB slot, the GL2 write-back, the partial flush before dispatches and the
#      one before draws. Each is a field of the device that is declared false / off and assigned nowhere (the words
#      that set them were removed earlier; the only assignment left sets the copy's flag to false inside its own dead
#      block). So the slot is never allocated, its handle is always null, its address always 0, the sums are always 0
#      and their summary lines never print. The CP check is then called with those arguments left at their defaults,
#      which are the same values (false, off, 0), and with the host's limits directly (the lowered copy was a copy).
#      The check pass itself (indirect_check.cpp) keeps its arms for now: its tests and the self-test tool call them.
#      That is block 2.
#   s  BC5_DIRECT_SKIP_PGM in the unit: a list of program addresses whose dispatches are dropped. Set by nothing,
#      readable in both builds, and what it does is not a fix (the scene loses the work). This one is a deletion of
#      a reachable reader, not dead code: with the word unset, as in every launcher and shortcut, nothing changes.
#      The list parser goes with it (it has no other user).
#   r  (block 3) the soft CP's three catchers whose options exp 0419 removed: REWIND, DROP and SUBMIT_EOP_EVENT. Their
#      flags are assigned the literal false where the others are read, so the three functions behind them are never
#      called: the functions and their three call sites go. The flags, the counters and the CPU test's seams that read
#      them stay (they report 0 as before), so the test program still compiles.
#   z  (block 4) what exp 0442 left of the zero scan: its hook ww412_scan and the soft-dirty writer census behind it
#      (wc412_begin, wc412_dirty, wc412_va_dirty, the namespace wc412 and the five state variables only they use).
#      The scan's thread went with the zero list in exp 0442; since then nothing calls the hook or wc412_begin, so
#      none of it is in a binary (unreferenced file-scope statics are not emitted). A source-only cut: the text of
#      both builds must come out byte-equal in size to the build without it. ww412_name and its set stay (called).
# Usage: python3 mk0448c.py [--tags es] <dir>      (tags: e s r z; the default is block 1, es)
#   <dir> holds, by base name: direct.cpp (cut 1's, c666fb63) for e, bc5LleAgc.cpp (cut 1's, 6c191c41) for s.
# Every anchor must be found exactly once; files are written only when every edit applied.
import os
import re
import sys

args = sys.argv[1:]
tags = 'es'
if args and args[0] == '--tags':
    tags = args[1]
    args = args[2:]
assert len(args) == 1 and tags and set(tags) <= set('esrz'), 'usage: mk0448c.py [--tags esrz] <dir>'
D = args[0]
files = {}


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    crlf = '\r\n' in raw
    L = raw.replace('\r\n', '\n').split('\n')
    files[name] = [L, crlf, len(L)]
    return L


def one(L, text, exact=False, start=0):
    hits = [i for i in range(start, len(L)) if (L[i] == text if exact else text in L[i])]
    assert len(hits) == 1, 'anchor %r found %d times' % (text[:70], len(hits))
    return hits[0]


def first(L, text, start):
    for i in range(start, len(L)):
        if L[i] == text:
            return i
    raise AssertionError('no line %r after line %d' % (text, start + 1))


def cut(L, a, b, expect):
    """Removes lines a..b inclusive; expect = the number of lines this edit was written for."""
    assert b - a + 1 == expect, 'the block at line %d spans %d lines, not %d' % (a + 1, b - a + 1, expect)
    del L[a:b + 1]


def code_only(L):
    s = '\n'.join(L)
    s = re.sub(r'//[^\n]*', '', s)
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    return s


def balanced(L, name):
    s = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', code_only(L))
    s = re.sub(r"'(?:\\.|[^'\\\n])'", "''", s)
    for o, c in ('{}', '()', '[]'):
        assert s.count(o) == s.count(c), '%s: %s%s do not balance after the edit' % (name, o, c)


if 'e' in tags:
    L = load('direct.cpp')
    assert not any('std::getenv("BC5_DIRECT_IB_MAX_DW")' in l for l in L), 'direct.cpp is not cut 1 (mk0448a.py group c)'
    # nothing assigns the seven fields except the dead block's own reset
    code = code_only(L)
    for f in ('env_zero', 'env_force_start', 'env_yz', 'env_args_copy', 'env_flush_draws'):
        sets = re.findall(r'\b%s\s*=\s*(\w+)' % f, code)
        assert set(sets) <= {'false'}, '%s is assigned %r somewhere' % (f, sets)
    for f, off in (('env_args_wb', 'ArgsWb::off'), ('env_args_flush', 'ArgsFlush::off')):
        sets = re.findall(r'\b%s\s*=\s*([\w:]+)' % f, code)
        assert sets == ['indirect_check::' + off], '%s is assigned %r somewhere' % (f, sets)
    assert len(re.findall(r'&\s*(?:d->)?impl_->(?:args_slot\b|args_slot_va\b|args_slot_vah\b)', code)) == 3, 'the slot is written outside its block'
    # 1. the fields
    a = one(L, '    // Experiment 0380: BC5_DIRECT_GPU_CHECK_ZERO')
    b = one(L, '    bool env_force_start = false;', exact=True)
    cut(L, a, b, 7)
    a = one(L, '    // Experiment 0380 (F555): BC5_DIRECT_GPU_CHECK_YZ')
    b = one(L, '    std::uint64_t start_forced_sum = 0, start_seen_sum = 0;', exact=True)
    cut(L, a, b, 19)
    # 2. the summary lines
    a = one(L, '        if (env_zero) // experiment 0380')
    b = one(L, 'static_cast<unsigned long long>(start_forced_sum), static_cast<unsigned long long>(start_seen_sum));')
    cut(L, a, b, 15)
    # 3. the copy's slot: handles, allocation, release, the job's BO list
    a = one(L, "    // Experiment 0380 (F574): BC5_DIRECT_ARGS_COPY's slot")
    b = one(L, '    std::uint64_t args_slot_va = 0;', exact=True)
    cut(L, a, b, 5)
    a = one(L, '    if (d->impl_->env_args_copy) { // experiment 0380 (F574)')
    b = first(L, '    }', one(L, '            d->impl_->env_args_copy = false;', exact=True))
    cut(L, a, b, 29)
    a = one(L, '    if (impl_->args_slot) { // experiment 0380 (F574)', exact=True)
    cut(L, a, first(L, '    }', a), 5)
    a = one(L, '    if (impl_->args_slot) bos.push_back(impl_->args_slot); // experiment 0380 (F574)', exact=True)
    cut(L, a, a, 1)
    # 4. the call: the arguments at their defaults, the host's limits directly
    a = one(L, '        std::uint32_t check_max[3] = {opt.gpu_check_max[0], opt.gpu_check_max[1], opt.gpu_check_max[2]};', exact=True)
    want = ['        if (impl_->env_yz) indirect_check::tighten(check_max, impl_->yz); // experiment 0380',
            '        main_out = indirect_check::apply(main_out, opt.mec_indirect_base, check_max,',
            '                                         opt.gpu_check_draw_max, flag_refs, st, comp,',
            '                                         impl_->env_product && !comp ? &impl_->product : nullptr, // experiment 0341',
            '                                         impl_->env_zero, impl_->env_force_start,',
            '                                         impl_->env_args_copy, impl_->env_args_wb, impl_->args_slot_va, // experiment 0380',
            '                                         impl_->env_args_flush, impl_->env_flush_draws); // experiment 0380 (F617)',
            '        impl_->product_sum += st.product_checked;',
            '        impl_->zero_sum += st.zero_checked;',
            '        impl_->start_forced_sum += st.start_forced;',
            '        impl_->args_copied_sum += st.args_copied;',
            '        impl_->args_wb_sum += st.args_written_back;',
            '        impl_->args_flush_sum += st.args_flushed; // experiment 0380 (F617)',
            '        if (impl_->env_force_start) impl_->start_seen_sum += st.checked + st.unbased;']
    assert L[a + 1:a + 1 + len(want)] == want, 'the CP check call is not the one this edit was written for'
    L[a:a + 1 + len(want)] = [
        '        // exp 0448 (tag dc448e): the seven exp-0380 arms are gone from the device; the check pass keeps its defaults',
        '        main_out = indirect_check::apply(main_out, opt.mec_indirect_base, opt.gpu_check_max,',
        '                                         opt.gpu_check_draw_max, flag_refs, st, comp,',
        '                                         impl_->env_product && !comp ? &impl_->product : nullptr); // experiment 0341',
        '        impl_->product_sum += st.product_checked;']
    code = code_only(L)
    for w in ('env_zero', 'env_force_start', 'env_yz', 'env_args_', 'env_flush_draws', 'args_slot', 'zero_sum', 'args_copied_sum',
              'args_wb_sum', 'args_flush_sum', 'start_forced_sum', 'start_seen_sum', 'YzLimit', 'tighten', 'check_max['):
        assert w not in code, '%r is still in direct.cpp' % w
    balanced(L, 'direct.cpp')

if 's' in tags:
    L = load('bc5LleAgc.cpp')
    assert not any('fr412::on' in l for l in L) and any('(tag dc448' in l for l in L), 'bc5LleAgc.cpp is not cut 1 (mk0448a.py)'
    a = one(L, '\t\t\t// Experiment 0059: BC5_DIRECT_SKIP_PGM=<hex list> drops every dispatch')
    assert L[a + 4] == '\t\t\t{' and 'pgm_list("BC5_DIRECT_SKIP_PGM")' in L[a + 5]
    b = first(L, '\t\t\t}', a + 5)
    cut(L, a, b, 14)
    L[a:a] = ['\t\t\t// exp 0448 (tag dc448s): BC5_DIRECT_SKIP_PGM is gone (it dropped the dispatches of listed programs; nothing set it)']
    a = one(L, '\t\tstatic const auto pgm_list = [](const char* name) {', exact=True)
    cut(L, a, first(L, '\t\t};', a), 13)
    code = code_only(L)
    assert 'pgm_list' not in code and 'any_skip' not in code and '"BC5_DIRECT_SKIP_PGM"' not in code
    balanced(L, 'bc5LleAgc.cpp')

if 'r' in tags:
    L = files['bc5LleAgc.cpp'][0] if 'bc5LleAgc.cpp' in files else load('bc5LleAgc.cpp')
    assert any('(tag dc448' in l for l in L), 'bc5LleAgc.cpp is not cut 1 (mk0448a.py)'
    for f in ('rewind', 'drop', 'submit_eop'): # the flag is the literal false, set once, and never taken from a word
        a = one(L, '		v.%s' % f.ljust(10) + ' = false; /* exp 0419: option removed')
        assert len([l for l in L if ('v.%s ' % f) in l and '=' in l]) == 1, 'v.%s is assigned more than once' % f
    for fn, call, cmt, n_fn in (
            ('static void r3gpu_rewind(const uint32_t* buf, uint32_t at, uint32_t num_dwords, uint32_t len) {',
             '					if (r3gpu().rewind) r3gpu_rewind(buf, i, num_dwords, len);', '// G4 (BC5_R3_REWIND_CATCH), a catcher: nothing is executed.', 14),
            ('static void r3gpu_drop_note(const uint32_t* buf, uint32_t at, uint32_t header, uint32_t op) {',
             '			if (r3gpu().drop) r3gpu_drop_note(buf, i, header, op); // experiment 0405 G8 (BC5_R3_DROP_CATCH): a catcher, nothing executed',
             '// G8 (BC5_R3_DROP_CATCH), a catcher on the unit', 23),
            ('static void r3gpu_submit_eop(uint64_t eop_value) {',
             '			if (SoftCp::r3gpu().submit_eop) SoftCp::r3gpu_submit_eop(a->eop_value);', '// G6 (BC5_R3_SUBMIT_EOP_EVENT): the gc ioctl 0xc020810c', 21)):
        c = one(L, call, exact=True)
        cut(L, c, c, 1)
        a = one(L, fn, exact=True)
        b = first(L, '}', a)
        assert b - a + 1 == n_fn, '%s spans %d lines, not %d' % (fn[:30], b - a + 1, n_fn)
        k = one(L, cmt)
        assert k < a and all(l.startswith('//') for l in L[k:a]), 'the comment above %s is not a plain comment block' % fn[:30]
        del L[k:b + 1]
    a = one(L, '			// Experiment 0405 G6 (BC5_R3_SUBMIT_EOP_EVENT): the graphics EOP event with eop_value once the buffers above have')
    assert L[a + 1].lstrip().startswith('// run (SoftCp::r3gpu_submit_eop;')
    L[a:a + 2] = ['			// exp 0448 (tag dc448r): the EOP-event catcher of exp 0405 (G6) is gone; the value is stored only, as before']
    code = code_only(L)
    for w in ('r3gpu_rewind', 'r3gpu_drop_note', 'r3gpu_submit_eop'):
        assert w not in code, '%r is still in the unit' % w
    balanced(L, 'bc5LleAgc.cpp')

if 'z' in tags:
    L = files['bc5LleAgc.cpp'][0] if 'bc5LleAgc.cpp' in files else load('bc5LleAgc.cpp')
    assert any('(tag dc448' in l for l in L), 'bc5LleAgc.cpp is not cut 1 (mk0448a.py)'
    code = code_only(L)
    for fn, n in (('ww412_scan', 1), ('wc412_begin', 1)):  # defined, never called
        assert len(re.findall(r'\b%s\b' % fn, code)) == n, '%s is referenced %d times, not %d (its definition alone)' % (fn, len(re.findall(r'\b%s\b' % fn, code)), n)
    # the functions: from wc412_va_dirty to the end of ww412_scan
    a = one(L, 'static bool wc412_va_dirty(uint64_t va, uint64_t bytes) {', exact=True)
    b = one(L, "// exp 0442 (tag zl442): exp 0379's zero list and skip (scan, canary, take-back, seams) removed whole.", exact=True)
    assert L[b - 1] == '}' and 97 <= b - a <= 99, 'the functions span %d lines, not about 98' % (b - a)
    del L[a:b]
    # the state only they used
    a = one(L, 'static std::map<std::string, std::vector<uint8_t>> g_ww_prev;')
    assert L[a + 5].startswith('static int                                         g_wc_ok = 0;'), 'the state lines are not the six this edit was written for'
    cut(L, a, a + 5, 6)
    # the namespace of the soft-dirty helpers (its include line stays: harmless, and nothing has to be proved about it)
    a = one(L, '// Experiment 0412 (tag wc412): wc0412.inc, BC5_GUARD_WRITERS=2, the CPU/GPU split by the soft-dirty bit.', exact=True)
    assert L[a + 1].startswith('#include <sys/sysmacros.h>') and L[a + 2] == 'namespace wc412 {'
    b = one(L, '} // namespace wc412', exact=True)
    L[a:b + 1] = ['// exp 0448 (tag dc448z): the soft-dirty writer census (wc412) and the zero scan\'s hook are gone: the scan that',
                  '// called them went in exp 0442.', L[a + 1]]
    code = code_only(L)
    for w in ('wc412', 'ww412_scan', 'g_ww_prev', 'g_wc_'):
        assert w not in code, '%r is still in the unit' % w
    assert len(re.findall(r'\bww412_name\b', code)) >= 3 and 'g_ww_named' in code, 'ww412_name or its set went with the cut'
    balanced(L, 'bc5LleAgc.cpp')

for name, (L, crlf, n0) in sorted(files.items()):
    out = '\n'.join(L)
    if crlf:
        out = out.replace('\n', '\r\n')
    open(os.path.join(D, name), 'wb').write(out.encode('utf-8', 'surrogateescape'))
    print('mk0448c: %s: %+d lines' % (name, len(L) - n0))
print('mk0448c: tags %s' % tags)
