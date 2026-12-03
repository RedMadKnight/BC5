#!/usr/bin/env python3
# BC5 exp 0439 (tag sl439b, 11-29): the base of the gf439 candidate on the shared tree of bake 0448a (unit 49237a33,
# switch_defaults 716a58d0, backend direct.cpp c666fb63). It replaces mknb439.py --no-eager in prepgf439.sh: bake 0448a
# already holds two of mknb439's edits (item 4, the title-keyed table, and item 5, the neutral resolution warning;
# exp 0448 tags dc448t and dc448c, which also removed kIgnored), so only the two that the earlier gf439/sd439 builds
# carried and the bake does not are applied here, unchanged:
#   2. switch_defaults.hpp kSoft: {"BC5_0439_PASS_CONTEXT_CONTROL", "1"} (pcc439, the border-blocks fix; =0 turns it off).
#   3. backend direct.cpp: a chained or called piece is filtered without the ROOT's offset lists (pw439 mode 1; on unless
#      BC5_0439_PIECE_WAITS=0).
# No EAGER_GPU_WRITE row (gf439's first-write rule imports instead), no title row.
# Usage: python3 mkbase448.py <switch_defaults.hpp> <backend src/direct.cpp>   (edits in place; refuses an anchor that is
#        not found exactly once)
import sys

SW, BE = sys.argv[1], sys.argv[2]


def edit(path, pairs):
    s = open(path, 'rb').read().decode('utf-8', 'surrogateescape')
    crlf = '\r\n' in s
    s = s.replace('\r\n', '\n')
    assert 'sl439b' not in s, path
    for a, b in pairs:
        assert s.count(a) == 1, (path, a[:80], s.count(a))
        s = s.replace(a, b)
    if crlf:
        s = s.replace('\n', '\r\n')
    open(path, 'wb').write(s.encode('utf-8', 'surrogateescape'))


A_DCC = '''    {"BC5_DIRECT_DCC_PRESENT", "2"}, // exp 0439 (dc439, F891)'''
edit(SW, [(A_DCC, '''    {"BC5_0439_PASS_CONTEXT_CONTROL", "1"}, // exp 0439 (sl439b, as next bake 0439n): the title's CONTEXT_CONTROL passes unchanged (pcc439, the border-blocks fix)
''' + A_DCC)])

edit(BE, [('''        policy::FilterOptions nested_opt = fopt;
        nested_opt.stat_sample_va = 0;
''', '''        policy::FilterOptions nested_opt = fopt;
        nested_opt.stat_sample_va = 0;
        { // exp 0439 (sl439b, as next bake 0439n; pw439 mode 1): the root's offset lists hold ROOT dword offsets; a piece has its own
            static const bool root_lists = [] {
                const char *e = std::getenv("BC5_0439_PIECE_WAITS");
                return e != nullptr && e[0] == '0' && e[1] == 0; // "0": the root's lists as before (one round)
            }();
            if (!root_lists) {
                nested_opt.drop_offsets.clear();
                nested_opt.keep_wait_offsets.clear();
            }
        }
''')])

t = open(SW, 'rb').read().decode('utf-8', 'surrogateescape')
for gone in ("BC5_DIRECT_EAGER_GPU_WRITE\", \"1\"", "kTitleDefaults[]", "ApplyTitle("):
    assert gone not in t, gone
print('mkbase448: patched', SW, BE)
