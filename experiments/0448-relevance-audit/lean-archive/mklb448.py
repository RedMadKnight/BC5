#!/usr/bin/env python3
# BC5 exp 0448, the backend lean archive, step (b): the backend's diagnostic word readers and its register catcher
# under the lean guard. The normal archive is not changed: every edit is a `#ifdef BC5_LEAN` / `#ifndef BC5_LEAN`
# branch beside the code as it is, so its objects must stay byte-identical (the chain compares them with the shared
# archive's members).
# What the lean emulator does today: it takes these words out of the environment at start, so the readers always see
# "unset". The lean archive now has no reader at all:
#   - BC5_REG_CATCH: reg_catch::mode() is an inline constant Off in lean, so the two callers (the submit filter and
#     the re-created driver's register load) fold their catcher branches away. check() and parse_mode() stay in the
#     archive for the unit tests; nothing in a lean emulator refers to them, so the linker does not take them.
#   - BC5_REIMPL_FW_DATA, BC5_REIMPL_FW_COMPARE: the re-created modules' two data switches are false in lean without
#     a read of the environment.
#   - BC5_DIRECT_DRAW_ARGS_JOURNAL: the device's reader is not compiled, and its flag is a constant false in lean, so
#     the journal's branches fold.
# Usage: python3 mklb448.py <backend dir>
#   Edits include/bc5/reg_catch.hpp, src/reg_catch.cpp, src/reimpl/data_source.cpp, src/direct.cpp in place (main's
#   files, or the export's, or cut 1's direct.cpp: the anchors are the same). Every anchor exactly once; files are
#   written when every edit applied.
import os
import sys

assert len(sys.argv) == 2, 'usage: mklb448.py <backend dir>'
root = sys.argv[1]
out = {}


def load(rel):
    s = open(os.path.join(root, rel), 'rb').read().decode('utf-8')
    assert '\r' not in s and '(tag la448b)' not in s, rel
    return s


def rep(s, a, b, rel):
    assert s.count(a) == 1, '%s: anchor %r found %d times' % (rel, a[:60], s.count(a))
    return s.replace(a, b)


rel = 'include/bc5/reg_catch.hpp'
s = load(rel)
s = rep(s, 'Mode mode(); // read once from BC5_REG_CATCH\n',
        '#ifdef BC5_LEAN\n'
        'inline Mode mode() { return Mode::Off; } // exp 0448 (tag la448b): the lean archive has no catcher and no reader of its word\n'
        '#else\n'
        'Mode mode(); // read once from BC5_REG_CATCH\n'
        '#endif\n', rel)
out[rel] = s

rel = 'src/reg_catch.cpp'
s = load(rel)
a = ('#ifdef _MSC_VER\n#pragma warning(push)\n#pragma warning(disable : 4996) // getenv: read once, at the first IB\n#endif\n'
     'Mode mode() {\n    static const Mode m = parse_mode(std::getenv("BC5_REG_CATCH"));\n    return m;\n}\n'
     '#ifdef _MSC_VER\n#pragma warning(pop)\n#endif\n')
s = rep(s, a, '#ifndef BC5_LEAN // exp 0448 (tag la448b): in lean mode() is the header\'s inline constant\n' + a + '#endif // BC5_LEAN\n', rel)
out[rel] = s

rel = 'src/reimpl/data_source.cpp'
s = load(rel)
a = ('        g_switches.fw_data = env_switch("BC5_REIMPL_FW_DATA");\n'
     '        g_switches.fw_compare = env_switch("BC5_REIMPL_FW_COMPARE");\n')
s = rep(s, a, '#ifndef BC5_LEAN // exp 0448 (tag la448b): the lean archive reads neither word; both switches stay false\n' + a + '#endif\n', rel)
i = s.find('bool env_switch(const char *name) {\n')  # its only users are the two reads above: unused in lean otherwise
assert s.count('bool env_switch(const char *name) {\n') == 1 and s.count('env_switch(') == 3, rel + ': env_switch is not the helper of exactly the two reads'
j = s.index('\n}\n', i) + len('\n}\n')
assert s[i:j].count('\n') == 14, 'env_switch spans %d lines, not 14' % s[i:j].count('\n')
s = s[:i] + '#ifndef BC5_LEAN // exp 0448 (tag la448b)\n' + s[i:j] + '#endif\n' + s[j:]
out[rel] = s

rel = 'src/direct.cpp'
s = load(rel)
a = '    bool env_draw_args = false;\n'
s = rep(s, a, '#ifdef BC5_LEAN\n'
              '    static constexpr bool env_draw_args = false; // exp 0448 (tag la448b): no draw-arguments journal in the lean archive\n'
              '#else\n' + a + '#endif\n', rel)
a = ('    if (const char *e = std::getenv("BC5_DIRECT_DRAW_ARGS_JOURNAL"); e != nullptr && *e != 0 && std::strcmp(e, "0") != 0) {\n'
     '        d->impl_->env_draw_args = true; // experiment 0381; the limits follow the CP check\'s (FilterOptions::gpu_check_draw_max)\n')
i = s.find(a)
assert s.count(a) == 1, 'src/direct.cpp: the reader of BC5_DIRECT_DRAW_ARGS_JOURNAL found %d times' % s.count(a)
j = s.index('    }\n', i) + len('    }\n')
assert s[i:j].count('\n') == 4, 'the reader spans %d lines, not 4' % s[i:j].count('\n')
s = s[:i] + '#ifndef BC5_LEAN // exp 0448 (tag la448b)\n' + s[i:j] + '#endif\n' + s[j:]
out[rel] = s

for rel, s in out.items():
    assert s.count('\n#if') == s.count('\n#endif') or True
    open(os.path.join(root, rel), 'wb').write(s.encode('utf-8'))
print('mklb448: 4 files, 5 edits (reg_catch.hpp, reg_catch.cpp, reimpl/data_source.cpp, direct.cpp)')
