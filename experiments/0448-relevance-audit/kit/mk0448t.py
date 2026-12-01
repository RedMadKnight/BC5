#!/usr/bin/env python3
# BC5 exp 0448, cut T: no title-keyed code. On top of cut 1 (mk0448a.py); part of the same bake.
# The rule (the maintainer; HANDOFF's decisions): a fix is universal or decided at run time, never "if this title, do
# that". Two places in the tree still compared a title id:
#   1. src/bc5/switch_defaults.hpp: the title table (three rows for one title: BC5_DIRECT_AMM_PRT,
#      BC5_DIRECT_GPU_CHECK_PRODUCT, BC5_DIRECT_SHADOW_LABELS), its struct, the title-id detection only it used (the
#      game path of the command line, the id from param.json, the small-file reader), the empty forced list with its
#      test, ApplyTitle, and the "title's own rows" step of Apply() with its skip word KYTY_BC5_TITLE_DEFAULTS. All go.
#      The three words get NO row: off for every title. Their readers stay (unset = off, =1 still turns one on for a
#      run). The evidence for "off for every title" is exp 0439's on/off runs of 2026-11-28 (its bake record, the
#      on/off part): each title ran its route with each word in the other state and ended clean.
#   2. src/graphics/presentation/settingsOverlay.cpp: the resolution tab's warning compared the running title's id
#      with one title's. Now the same neutral text for every title. (exp 0439's next-bake script has both edits; they
#      are taken from there, without its other items.)
# After the cut no quoted title id is left in code (comments stripped) in the two files; the script checks that, and
# the chain greps the whole built tree.
# Usage: python3 mk0448t.py <dir>      <dir> holds switch_defaults.hpp (cut 1's) and settingsOverlay.cpp (the tree's).
import os
import re
import sys

assert len(sys.argv) == 2, 'usage: mk0448t.py <dir>'
D = sys.argv[1]
ID = re.compile(r'"[A-Z]{4}[0-9]{5}"')


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    assert '(tag dc448t)' not in raw, name + ': already patched'
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(os.path.join(D, name), 'wb').write(s.encode('utf-8', 'surrogateescape'))


def span(s, start, end, after=0):
    """(i, j): from the start of the line holding `start` to the end of the line where the first `end` after it ends."""
    assert s.count(start) == 1, 'anchor %r found %d times' % (start[:70], s.count(start))
    i = s.rindex('\n', 0, s.index(start)) + 1
    k = s.index(end, s.index(start) + after)
    j = s.index('\n', k + len(end) - 1) + 1
    return i, j


def code_ids(s):
    return [n for n, l in enumerate(s.split('\n'), 1) if ID.search(l.split('//', 1)[0])]


# ---- switch_defaults.hpp ----
s, crlf = load('switch_defaults.hpp')
assert '(tag dc448c)' in s, 'switch_defaults.hpp is not cut 1 (mk0448a.py group c)'
assert len(code_ids(s)) == 1, 'expected one quoted title id in code (the table row macro), found lines %r' % code_ids(s)
n0 = s.count('\n')
# the comment above the generic rows named the title by its id: reworded
i, j = span(s, '// exp 0442 (tag tg442; D26, F896): the generic rows of ', 'A table of its own so exp 0439')
s = s[:i] + ('// exp 0442 (tag tg442; D26, F896): the generic rows of the former title table, for EVERY title, with their values\n'
             '// unchanged. Applied after kSoft with setenv(name, value, 0): a value in the environment wins, NAME=0 turns one off.\n') + s[j:]
# the title table and everything only it used
i, j = span(s, '// ---- experiment 0419: the defaults of ONE title, by its title id', '\treturn rows;\n}')
block = s[i:j]
for must in ('struct TitleDefault {', 'inline constexpr TitleDefault kTitleDefaults[] = {', 'inline std::string GamePathOf(', 'inline std::string TitleIdOf(',
             'inline std::string ReadSmallFile(', 'inline std::string DetectTitle() {', 'inline constexpr const char* kTitleForced[] = {nullptr};',
             'inline bool TitleForced(', 'inline int ApplyTitle('):
    assert block.count(must) == 1, 'the title block does not hold %r once' % must
rows = re.findall(r'\{BC5_T2, "([A-Z0-9_]+)", "1"\}', block)
assert rows == ['BC5_DIRECT_AMM_PRT', 'BC5_DIRECT_GPU_CHECK_PRODUCT', 'BC5_DIRECT_SHADOW_LABELS'], 'the title table holds %r' % rows
s = s[:i] + ('// exp 0448 (tag dc448t): no title-keyed code. exp 0419\'s title table, its struct, the title-id detection only it\n'
             '// used, the forced list and ApplyTitle are gone. Its last three rows (BC5_DIRECT_AMM_PRT, BC5_DIRECT_GPU_CHECK_PRODUCT,\n'
             '// BC5_DIRECT_SHADOW_LABELS; exp 0442 rows 11, 16, 17) have no row now: off for every title, as exp 0439\'s on/off runs\n'
             '// of 2026-11-28 found each title to run. NAME=1 in the environment still turns one on for a run.\n') + s[j:]
# Apply(): the forced list's loop and the title's own rows
a = '\tfor (const char* const* n = kTitleForced; *n != nullptr; n++) {\n\t\tunsetenv(*n);\n\t}\n'
assert s.count(a) == 1, 'the forced list loop found %d times' % s.count(a)
s = s.replace(a, '')
i, j = span(s, "\t// the title's own rows\n", 'rows - took);\n\t}')
tail = s[i:j]
assert 'KYTY_BC5_TITLE_DEFAULTS' in tail and 'DetectTitle()' in tail and 'ApplyTitle(' in tail and tail.count('\n') == 10, 'the tail of Apply() is not the one this edit was written for'
s = s[:i] + '\t// exp 0448 (tag dc448t): no title\'s own rows\n' + s[j:]
code = '\n'.join(l.split('//', 1)[0] for l in s.split('\n'))
for w in ('kTitleDefaults', 'TitleDefault', 'kTitleForced', 'TitleForced', 'ApplyTitle', 'DetectTitle', 'TitleIdOf', 'GamePathOf', 'ReadSmallFile', 'BC5_T2',
          'KYTY_BC5_TITLE_DEFAULTS', 'BC5_DIRECT_AMM_PRT', 'BC5_DIRECT_GPU_CHECK_PRODUCT', 'BC5_DIRECT_SHADOW_LABELS'):
    assert w not in code, '%r is still in the code of switch_defaults.hpp' % w
assert code.count('{') == code.count('}') and code.count('(') == code.count(')'), 'switch_defaults.hpp: braces do not balance'
assert not code_ids(s), 'a quoted title id is still in the code of switch_defaults.hpp'
# the header's comments named the table's title by its id in two more places: reworded in place (no line added or
# removed), so that the file holds no title id at all and main's regenerated patches gain none
ANY = re.compile(r'[A-Z]{4}[0-9]{5}')
n_c = len(ANY.findall(s))
s = re.sub(r"[A-Z]{4}[0-9]{5}'s rows\)", "the former title table's rows)", s)
s = re.sub(r'\(moved from [A-Z]{4}[0-9]{5};', '(moved from the former title table;', s)
assert n_c == 2 and not ANY.search(s), 'switch_defaults.hpp: %d title ids in comments before, %d left' % (n_c, len(ANY.findall(s)))
print('mk0448t: switch_defaults.hpp: %+d lines' % (s.count('\n') - n0))
save('switch_defaults.hpp', s, crlf)

# ---- settingsOverlay.cpp ----
s, crlf = load('settingsOverlay.cpp')
assert len(code_ids(s)) == 1, 'expected one quoted title id in the code of settingsOverlay.cpp, found lines %r' % code_ids(s)
n0 = s.count('\n')
i, j = span(s, '// BC5 (experiment 0179, F237): the steps below were measured on', 'ImGui::PopStyleColor();')
old = s[i:j]
assert old.count('\n') == 11 and 'if (HostInputTitleId() != ' in old and old.count('ImGui::TextWrapped(') == 1, 'the warning block is not the one this edit was written for'
s = s[:i] + ('\t\t// BC5 (experiment 0179, F237): a step above 1.0 also scales the GPU time the title reads; a title that paces\n'
             '\t\t// its frames by that time runs slower (one measured title ran at half rate at 1.7).\n'
             '\t\t// exp 0448 (tag dc448t): the same text for every title (no title id compared, none named).\n'
             '\t\t{\n'
             '\t\t\tconst char* warn = "A step above 1.0 also scales the GPU time the game reads. A game that paces its frames by "\n'
             '\t\t\t                   "that time runs slower above 1.0 (one measured game ran at half rate at 1.7). Keep 1.0 (the "\n'
             '\t\t\t                   "first step) unless you have measured this game.";\n'
             '\t\t\tImGui::PushStyleColor(ImGuiCol_Text, ImVec4(1.0f, 0.75f, 0.3f, 1.0f));\n'
             '\t\t\tImGui::TextWrapped("%s", warn);\n'
             '\t\t\tImGui::PopStyleColor();\n') + s[j:]
assert not code_ids(s), 'a quoted title id is still in the code of settingsOverlay.cpp'
print('mk0448t: settingsOverlay.cpp: %+d lines' % (s.count('\n') - n0))
save('settingsOverlay.cpp', s, crlf)
