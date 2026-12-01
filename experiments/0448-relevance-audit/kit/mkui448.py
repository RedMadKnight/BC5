#!/usr/bin/env python3
# BC5 exp 0448 (tag ui448): the prefix replays an indexed uconfig write as the title wrote it. The tracker
# (backend full_state) stored a SET_UCONFIG_REG_INDEX (0x7A) write by its register offset alone and the prefix put
# every uconfig register back with the plain packet (0x79). A title writes the primitive type, the index type and
# the instance count in the indexed form; in the stalled job of 2026-11-29 the stuck draw's primitive type was last
# written by the host's prefix, plain (kit/STALL-CATCHER-PLAN.md).
# The fix, behind BC5_DIRECT_UCONFIG_INDEXED=1 (off unless set and not "0"; read in lean and normal; no title key):
#   - the tracker keeps, per uconfig register, the index field of its last indexed write (a later plain write or a
#     LOAD forgets it);
#   - Tracker::emit_prefix(true) puts such a register back with SET_UCONFIG_REG_INDEX and that index, one packet a
#     register; every other register as before. emit_prefix() without the argument is byte for byte the old prefix.
# The census, normal build only, BC5_0448_UCFORM=1 (off unless exactly "1"): once a second a line "[uc448] sum" with
# the prefixes made, those that held at least one register the title last wrote indexed, whether they were replayed
# plain or indexed, and the same count for the primitive type, the index type and the instance count.
# Usage: python3 mkui448.py <backend dir> [<dir with bc5LleAgc.cpp, the census patchers and mkcb448.py applied>]
#   <backend dir>: include/bc5/full_state.hpp, src/full_state.cpp, tests/full_state_test.cpp (optional).
import os
import sys

assert len(sys.argv) in (2, 3), 'usage: mkui448.py <backend dir> [<unit dir>]'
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


edit(os.path.join(B, 'include', 'bc5', 'full_state.hpp'), [
    ('    std::vector<std::uint32_t> emit_prefix() const;\n',
     '    // Experiment 0448 (indexed_uconfig): a uconfig register whose last write was SET_UCONFIG_REG_INDEX (0x7A) is\n'
     '    // put back with that packet and its index field, one packet a register, instead of the plain SET_UCONFIG_REG.\n'
     '    // Without the argument the prefix is byte for byte the one before the experiment.\n'
     '    std::vector<std::uint32_t> emit_prefix(bool indexed_uconfig = false) const;\n'
     '    // Experiment 0448: how many uconfig registers were last written in the indexed form, and the index field of\n'
     '    // one (offset from 0xc000 in dwords; -1: its last write was plain or it was never written).\n'
     '    std::size_t uconfig_indexed() const { return uconfig_index_.size(); }\n'
     '    int uconfig_index_of(std::uint32_t offset) const;\n'),
    ('    PacketState packets_;\n};\n',
     '    PacketState packets_;\n'
     '    std::map<std::uint32_t, std::uint32_t> uconfig_index_; // experiment 0448: offset -> index field of its last 0x7A write\n'
     '};\n'),
], 'uconfig_index_')

edit(os.path.join(B, 'src', 'full_state.cpp'), [
    ('void Tracker::set(Space space, std::uint32_t offset, std::uint32_t value) {\n    regs_[space].set(offset & 0xffffu, value);\n}\n',
     'void Tracker::set(Space space, std::uint32_t offset, std::uint32_t value) {\n    regs_[space].set(offset & 0xffffu, value);\n'
     '    if (space == Uconfig && !uconfig_index_.empty()) uconfig_index_.erase(offset & 0xffffu); // experiment 0448: a plain write or a LOAD\n'
     '}\n\n'
     'int Tracker::uconfig_index_of(std::uint32_t offset) const {\n'
     '    const auto it = uconfig_index_.find(offset & 0xffffu);\n'
     '    return it == uconfig_index_.end() ? -1 : static_cast<int>(it->second);\n'
     '}\n'),
    ('                set(static_cast<Space>(sp), off + static_cast<std::uint32_t>(k - 2), p[k]);\n                stats.registers_set++;\n',
     '                set(static_cast<Space>(sp), off + static_cast<std::uint32_t>(k - 2), p[k]);\n'
     '                if (op == 0x7a) // experiment 0448: SET_UCONFIG_REG_INDEX, the index field in bits 31:28 of the offset dword\n'
     '                    uconfig_index_[(off + static_cast<std::uint32_t>(k - 2)) & 0xffffu] = p[1] >> 28;\n'
     '                stats.registers_set++;\n'),
    ('std::vector<std::uint32_t> Tracker::emit_prefix() const {\n', 'std::vector<std::uint32_t> Tracker::emit_prefix(bool indexed_uconfig) const {\n'),
    ('        regs_[s].for_each([&](std::uint32_t off, std::uint32_t v) {\n            if (values.empty() ||',
     '        regs_[s].for_each([&](std::uint32_t off, std::uint32_t v) {\n'
     '            if (indexed_uconfig && s == Uconfig && !uconfig_index_.empty()) { // experiment 0448: as the title wrote it\n'
     '                if (const auto it = uconfig_index_.find(off); it != uconfig_index_.end()) {\n'
     '                    flush();\n'
     '                    put_header(out, 0x7a, 2);\n'
     '                    out.push_back((off & 0xffffu) | (it->second << 28));\n'
     '                    out.push_back(v);\n'
     '                    return;\n'
     '                }\n'
     '            }\n'
     '            if (values.empty() ||'),
], 'uconfig_index_')

T = os.path.join(B, 'tests', 'full_state_test.cpp')
if os.path.exists(T):
    raw = open(T, 'rb').read().decode('utf-8', 'surrogateescape')
    assert 'exp 0448' not in raw, 'full_state_test.cpp: already applied'
    crlf = '\r\n' in raw
    s = raw.replace('\r\n', '\n')
    s = s.rstrip('\n') + '\n' + r'''
TEST_CASE("full state: exp 0448, an indexed uconfig write is replayed in the indexed form when asked",
          "[full_state]") {
    using namespace bc5::full_state;
    const Tracker::Reader none = [](std::uint64_t, std::uint64_t) -> const std::uint32_t * { return nullptr; };
    // primitive type 0x242 index 1 = 4, index type 0x243 index 2 = 1 (indexed); 0x25b = 0x201 (plain)
    const std::vector<std::uint32_t> ib = {0xC0017A00u, 0x10000242u, 4u, 0xC0017A00u, 0x20000243u, 1u,
                                           0xC0017900u, 0x25bu,      0x201u};
    Tracker t;
    Stats st;
    t.apply(ib, none, st);
    CHECK(t.uconfig_indexed() == 2);
    CHECK(t.uconfig_index_of(0x242) == 1);
    CHECK(t.uconfig_index_of(0x243) == 2);
    CHECK(t.uconfig_index_of(0x25b) == -1);
    const auto has = [](const std::vector<std::uint32_t> &p, std::initializer_list<std::uint32_t> seq) {
        return std::search(p.begin(), p.end(), seq.begin(), seq.end()) != p.end();
    };
    const auto plain = t.emit_prefix();
    CHECK(plain == t.emit_prefix(false));
    CHECK_FALSE(has(plain, {0xC0017A00u}));
    CHECK(has(plain, {0xC0027900u, 0x242u, 4u, 1u})); // the old form: one plain run over both registers
    const auto idx = t.emit_prefix(true);
    CHECK(has(idx, {0xC0017A00u, 0x10000242u, 4u}));
    CHECK(has(idx, {0xC0017A00u, 0x20000243u, 1u}));
    CHECK(has(idx, {0xC0017900u, 0x25bu, 0x201u}));
    CHECK(idx.size() == plain.size() + 2); // two packets of three dwords instead of one of four
    // the replay itself restores the same state, form included
    Tracker fresh;
    Stats st2;
    fresh.apply(idx, none, st2);
    CHECK(fresh.uconfig_index_of(0x242) == 1);
    CHECK(fresh.emit_prefix(true) == idx);
    // a later plain write forgets the form
    const std::vector<std::uint32_t> later = {0xC0017900u, 0x242u, 5u};
    t.apply(later, none, st);
    CHECK(t.uconfig_index_of(0x242) == -1);
    CHECK(t.uconfig_indexed() == 1);
    CHECK(has(t.emit_prefix(true), {0xC0017900u, 0x242u, 5u}));
}
'''
    if '#include <algorithm>' not in s:
        i = s.index('#include ')
        s = s[:i] + '#include <algorithm>\n' + s[i:]
    open(T, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
    done.append('full_state_test.cpp')

if U is not None:
    CORE = r'''// exp 0448 (tag ui448): BC5_DIRECT_UCONFIG_INDEXED=1 (off unless set and not "0"): the prefix puts a uconfig register
// the title last wrote with SET_UCONFIG_REG_INDEX back in that form (mkui448.py).
static bool ui448_on() {
	static const bool v = bc5::env_on(std::getenv("BC5_DIRECT_UCONFIG_INDEXED"));
	return v;
}
#ifndef BC5_LEAN
// exp 0448 (tag uc448): the census of prefixes that replay such a register. BC5_0448_UCFORM=1, off unless "1".
static void uc448_note(const bc5::full_state::Tracker& t) {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0448_UCFORM");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	if (!on) return;
	static std::atomic<uint64_t> n_all {0}, n_idx {0}, n_prim {0}, n_itype {0}, n_inst {0};
	static std::atomic<int64_t>  last_sum {0};
	n_all++;
	if (t.uconfig_indexed() != 0) n_idx++;
	if (t.uconfig_index_of(0x242) >= 0) n_prim++;  // VGT_PRIMITIVE_TYPE (0x30908, Mesa regdb gfx10.json)
	if (t.uconfig_index_of(0x243) >= 0) n_itype++; // VGT_INDEX_TYPE (0x3090c)
	if (t.uconfig_index_of(0x24d) >= 0) n_inst++;  // VGT_NUM_INSTANCES (0x30934)
	const double  now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
	const int64_t s   = static_cast<int64_t>(now);
	int64_t       l   = last_sum.load();
	if (s > l && last_sum.compare_exchange_strong(l, s))
		std::fprintf(DE448_OUT, "[uc448] sum: t=%.3f prefixes %" PRIu64 ", holding a uconfig register the title last wrote indexed %" PRIu64 " (replayed %s); of them primitive type %" PRIu64 ", index type %" PRIu64 ", instance count %" PRIu64 "\n",
		             now, n_all.load(), n_idx.load(), ui448_on() ? "indexed" : "PLAIN", n_prim.load(), n_itype.load(), n_inst.load());
}
#endif
'''
    edit(os.path.join(U, 'bc5LleAgc.cpp'), [
        ('static std::vector<uint32_t> prefix_of(const bc5::full_state::Tracker& t) {\n\tstd::vector<uint32_t> p = t.emit_prefix();\n',
         CORE + 'static std::vector<uint32_t> prefix_of(const bc5::full_state::Tracker& t) {\n'
         '#ifndef BC5_LEAN\n\tuc448_note(t); // exp 0448 (tag uc448)\n#endif\n'
         '\tstd::vector<uint32_t> p = t.emit_prefix(ui448_on()); // exp 0448 (tag ui448)\n'),
        ('const auto     pre = dry->emit_prefix();\n', 'const auto     pre = dry->emit_prefix(ui448_on()); // exp 0448 (tag ui448)\n'),
    ], 'ui448')

print('mkui448: ' + ', '.join(done))
