#!/usr/bin/env python3
# BC5 exp 0448, the "no behaviour change" bake, cut 2, block 2, on top of block 1 (mk0448c.py tag e): the CP check
# pass loses the six exp-0380 arms that only the device called and block 1 took out of the device: the forced start,
# the argument copy with its slot address, the GL2 write-back, the partial flush before dispatches and before draws,
# and the lowered y and z limits (parse_yz_limit, tighten). After block 1 nothing but the pass's own unit tests
# passes them: the device, the self-test tool and the ring experiment call apply() with at most its first nine
# arguments. The zero-dimension guard STAYS: the self-test tool has an option that runs it on the hardware.
# With the six at their defaults the pass emitted exactly what it emits without them, so the remaining tests (the
# check, the base, the COND_EXEC growth, draws, the compute ring, the product staircase, the zero guard) are the proof:
# they are not changed and must pass. The seven test cases of the removed arms go with them.
# Usage: python3 mk0448d.py <dir>
#   <dir> holds, by base name: indirect_check.cpp, indirect_check.hpp, indirect_check_test.cpp (main's, as the shared
#   archive was built from them). Every anchor must be found exactly once; files are written when every edit applied.
import os
import sys

assert len(sys.argv) == 2, 'usage: mk0448d.py <dir>'
D = sys.argv[1]
out = {}


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8')
    assert '\r' not in raw, name
    assert '(tag dc448f)' not in raw, name + ': already patched'
    return raw.split('\n')


def one(L, text, start=0, exact=False):
    hits = [i for i in range(start, len(L)) if (L[i] == text if exact else text in L[i])]
    assert len(hits) == 1, 'anchor %r found %d times' % (text[:70], len(hits))
    return hits[0]


def nxt(L, text, start, exact=True):
    for i in range(start, len(L)):
        if (L[i] == text) if exact else (text in L[i]):
            return i
    raise AssertionError('no %r after line %d' % (text[:60], start + 1))


def cut(L, a, b, expect):
    """Removes lines a..b inclusive."""
    assert b - a + 1 == expect, 'the block at line %d spans %d lines, not %d' % (a + 1, b - a + 1, expect)
    del L[a:b + 1]


# ---- indirect_check.cpp ----
L = load('indirect_check.cpp')
for text, n in (('constexpr std::uint32_t kOpIndexBase = 0x26;', 1), ('constexpr std::uint32_t kForceStartAt000 = 1u << 2;', 1),
                ('constexpr std::uint32_t kSetBase = 0xC0021100u;', 1), ('constexpr std::uint32_t kGcrGl2Wb = 1u << 15;', 1),
                ('constexpr std::uint32_t kEventWrite = 0xC0004600u;', 1), ('constexpr std::uint32_t kCsPartialFlush = 7u | (4u << 8);', 1)):
    a = one(L, text)
    cut(L, a, a, n)
a = one(L, '// experiment 0380 (F566): PKT3(COPY_DATA, 4, 0); SRC_SEL memory (1)')
cut(L, a, one(L, 'constexpr std::uint32_t kAcquireMem = 0xC0065800u;'), 9)
a = one(L, '                                 bool compute_ring, const ProductLimit *product, bool zero_dims,', exact=True)
assert L[a + 1].strip() == 'bool force_start, bool args_copy, ArgsWb args_wb,' and L[a + 2].strip() == 'std::uint64_t copy_va, ArgsFlush args_flush, bool flush_draws) {'
L[a:a + 3] = ['                                 bool compute_ring, const ProductLimit *product, bool zero_dims) {']
a = one(L, '    bool after_index_base = false; // experiment 0380')
cut(L, a, a, 1)
a = one(L, '        if (h >> 30 == 3 && op == kOpIndexBase)', exact=True)
assert L[a + 1].strip() == 'after_index_base = true;'
cut(L, a, a + 1, 2)
a = one(L, '        std::uint64_t restore_base = 0; // experiment 0380')
cut(L, a, a, 1)
a = one(L, '                // experiment 0380 (F566): the CP copies the arguments into the flag area first; the check')
b = nxt(L, '                out.insert(out.end(), {kWriteData, kWriteDataMem});', a)
assert b - a == 46, 'the copy / flush / write-back block spans %d lines, not 46' % (b - a)
L[a:b] = ['                const auto poll = [&](std::uint32_t k) { // exp 0448 (tag dc448f): the arguments where the title has them',
          '                    const std::uint64_t a = args + 4 * k;',
          '                    out.push_back(static_cast<std::uint32_t>(a) & ~3u);',
          '                    out.push_back(static_cast<std::uint32_t>(a >> 32) & 0xffffu);',
          '                };']
a = one(L, '                out.insert(out.end(), {0u, static_cast<std::uint32_t>(len + (copy_here ? kSetBaseDwords : 0))});', exact=True)
L[a] = '                out.insert(out.end(), {0u, static_cast<std::uint32_t>(len)});'
a = one(L, "                if (copy_here) { // experiment 0380 (F566): the dispatch's base is the copy", exact=True)
cut(L, a, nxt(L, '                }', a), 5)
a = one(L, '        if (h >> 30 == 3 && op == kOpDispatchIndirect)', exact=True)
b = nxt(L, '        i += len;', a)
assert L[a + 1].strip() == 'after_index_base = false;' and L[a + 2].startswith('        if (force_start &&') and L[a + 8].startswith('        if (restore_base != 0) {')
cut(L, a, b - 1, 15)
a = one(L, 'bool parse_yz_limit(const char *s, YzLimit &out) {', exact=True)
b = one(L, 'bool insert_before(std::vector<std::uint32_t> &ib, const std::vector<Insert> &inserts) {', exact=True)
cut(L, a, b - 1, 25)
code = '\n'.join(l.split('//')[0] for l in L)
for w in ('force_start', 'args_copy', 'args_wb', 'copy_va', 'args_flush', 'flush_draws', 'after_index_base', 'restore_base', 'copy_here', 'flush_here', 'slot_at',
          'YzLimit', 'tighten', 'kSetBase', 'kCopyData', 'kAcquireMem', 'kArgsSlot', 'kEventWrite', 'ArgsWb', 'ArgsFlush', 'start_forced', 'args_copied'):
    assert w not in code, '%r is still in indirect_check.cpp' % w
out['indirect_check.cpp'] = L

# ---- indirect_check.hpp ----
H = load('indirect_check.hpp')
a = one(H, '    std::uint32_t start_forced = 0;    // dispatches given FORCE_START_AT_000 (experiment 0380)', exact=True)
assert 'args_copied' in H[a + 1] and 'args_written_back' in H[a + 2] and 'args_flushed' in H[a + 3]
cut(H, a, a + 3, 4)
a = one(H, 'inline constexpr std::size_t kSetBaseDwords = 4;')
b = one(H, 'inline constexpr std::size_t kArgsFlushDwords = 2;', exact=True)
assert H[a + 1].startswith('// Experiment 0380 (F566, after the 14:04 hang): args_copy')
cut(H, a, b, 55)
a = one(H, '// Experiment 0380 (the 12:12 hang, F555): tighter y and z limits for indirect dispatches.')
b = one(H, 'void tighten(std::uint32_t (&max)[3], const YzLimit &limit);', exact=True)
cut(H, a, b, 13)
a = one(H, '// force_start (experiment 0380, default off): every DISPATCH_INDIRECT the pass sees (checked or not,', exact=True)
b = nxt(H, 'std::vector<std::uint32_t> apply(std::span<const std::uint32_t> ib, std::uint64_t base,', a)
cut(H, a, b - 1, 7)
a = one(H, '                                 bool zero_dims = false, bool force_start = false,', exact=True)
assert H[a + 1].strip() == 'bool args_copy = false,' and H[a + 2].strip() == 'ArgsWb args_wb = ArgsWb::off, std::uint64_t copy_va = 0,' \
    and H[a + 3].strip() == 'ArgsFlush args_flush = ArgsFlush::off, bool flush_draws = false);'
H[a:a + 4] = ['                                 bool zero_dims = false); // exp 0448 (tag dc448f): the six other exp-0380 arms are gone']
code = '\n'.join(H)
for w in ('force_start', 'args_copy', 'args_wb', 'copy_va', 'args_flush', 'flush_draws', 'YzLimit', 'tighten', 'kSetBaseDwords', 'kArgs', 'ArgsWb', 'ArgsFlush'):
    assert w not in code, '%r is still in indirect_check.hpp' % w
out['indirect_check.hpp'] = H

# ---- indirect_check_test.cpp: the seven cases of the removed arms are the file's tail ----
T = load('indirect_check_test.cpp')
a = one(T, 'TEST_CASE("indirect_check: FORCE_START_AT_000 on indirect dispatches (experiment 0380)", "[indirect_check]") {', exact=True)
tail = [l for l in T[a:] if l.startswith('TEST_CASE(')]
assert len(tail) == 7 and all('experiment 0380' in l for l in tail), 'the tail is not the seven exp-0380 cases'
assert T[a - 1] == '' and T[a - 2] == '}'
del T[a - 1:]
T.append('')
code = '\n'.join(T)
for w in ('force_start', 'args_copied', 'args_written_back', 'args_flushed', 'YzLimit', 'tighten', 'ArgsWb', 'ArgsFlush', 'kArgs', 'kSetBaseDwords', 'start_forced'):
    assert w not in code, '%r is still in the tests' % w
out['indirect_check_test.cpp'] = T

for name, L in sorted(out.items()):
    open(os.path.join(D, name), 'wb').write('\n'.join(L).encode('utf-8'))
print('mk0448d: indirect_check.cpp, indirect_check.hpp and indirect_check_test.cpp cut')
