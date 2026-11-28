#!/usr/bin/env python3
# BC5 exp 0439, the next bake (NEXT-BAKE-SCOPE.md; the maintainer's order of 11-27: first after bake 0439t's push): what
# the third title needs on stock, as the emulator's own (no per-title rows).
#   1. switch_defaults.hpp kSoft: {"BC5_DIRECT_EAGER_GPU_WRITE", "1"}. The rule is already run-time (mw439_eager): a view
#      of direct memory the title maps with GPU write (its own PROT_GPU_WRITE 0x20) is imported whole; without it the
#      third title faults 3.1 s in (fault record 20261127-221105, K1). Its unit comment already calls it a kSoft row;
#      the row is missing from the live table. =0 turns it off.
#   2. switch_defaults.hpp kSoft: {"BC5_0439_PASS_CONTEXT_CONTROL", "1"}: the title's own CONTEXT_CONTROL passes the
#      filter unchanged (backend pcc439; the border-blocks fix of 11-24). =0 turns it off.
#   3. backend direct.cpp: a chained or called piece is filtered without the ROOT's offset lists (drop_offsets,
#      keep_wait_offsets hold root dword offsets; applied to a piece they hit unrelated packets: exp 0439's pw439 mode 1,
#      the film-noise fix's backend half). On unless BC5_0439_PIECE_WAITS=0 (one round). The GPU-side form (the piece's
#      waits kept for the GPU: mode 2) deadlocked on the stock kernel (F916) and is not available today: the follow-up
#      with priv115's census of the acb-ring replays.
#   4. switch_defaults.hpp: the last title-keyed table goes (the maintainer, 11-27 night, through the top session: a switch
#      may be dynamic at most, never "if this title, do that"). kTitleDefaults' three rows for the second title
#      (BC5_DIRECT_AMM_PRT, BC5_DIRECT_GPU_CHECK_PRODUCT, BC5_DIRECT_SHADOW_LABELS; exp 0442's rows 11, 16, 17), its
#      struct, ApplyTitle and the title-id detection only it used are deleted, with the "title's own rows" step of
#      apply(). Each word gets one outcome for every title, decided by cknb439.sh onoff and passed here: --soft WORD (on
#      for every title: a kSoft row) or nothing (off for every title: no row; the backend's reading stays, unset = off).
#      KYTY_BC5_TITLE_DEFAULTS goes to kIgnored (nothing reads it any more).
#   5. settingsOverlay.cpp: the resolution tab's warning compared the running title's id with the first title's. Now the
#      same neutral text for every title (no game named, no id compared).
#   6. Checked here after the edits: no quoted title id in code (comments stripped) of the two KytyPlus files; cknb439.sh
#      idgrep checks the whole tree's BC5 additions.
#   Not needed: BC5_DIRECT_FLAT_APERTURE_PIECES (already on whenever FLAT_APERTURE is: "on unless 0"); the game's own
#   fakelib/ (runtimeLinker.cpp already loads <game>/fakelib first and keeps the pack's same-named modules out);
#   BC5_0439_SERIAL (a normal-build diagnostic arm, inert in lean).
# Usage: python3 mknb439.py <switch_defaults.hpp> <backend src/direct.cpp> <settingsOverlay.cpp> [--soft WORD ...]
#        (edits in place; WORD one of the three of item 4)
import re
import sys

SW, BE, SO = sys.argv[1], sys.argv[2], sys.argv[3]
G8 = ("BC5_DIRECT_AMM_PRT", "BC5_DIRECT_GPU_CHECK_PRODUCT", "BC5_DIRECT_SHADOW_LABELS")
SOFT = []
rest = sys.argv[4:]
while rest:
    assert rest[0] == "--soft" and len(rest) > 1 and rest[1] in G8 and rest[1] not in SOFT, rest
    SOFT.append(rest[1])
    rest = rest[2:]


def load(path):
    s = open(path, 'rb').read().decode('utf-8', 'surrogateescape')
    return s.replace('\r\n', '\n'), '\r\n' in s


def save(path, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(path, 'wb').write(s.encode('utf-8', 'surrogateescape'))


def edit(path, pairs):
    s, crlf = load(path)
    assert 'next bake 0439n' not in s, path
    for a, b in pairs:
        assert s.count(a) == 1, (path, a[:80], s.count(a))
        s = s.replace(a, b)
    save(path, s, crlf)


def cut(s, start, end, repl):
    """The lines from the one holding `start` to the one holding the first `end` after it, replaced by `repl`."""
    assert s.count(start) == 1, start
    i = s.rindex('\n', 0, s.index(start)) + 1
    j = s.index('\n', s.index(end, i) + len(end) - 1) + 1  # the end of the line where `end` ends
    return s[:i] + repl + s[j:]


ROWS = "".join('    {"%s", "1"}, // exp 0439, next bake 0439n: on for every title (exp 0442 row; cknb439.sh onoff)\n' % w
               for w in SOFT)
s, crlf = load(SW)
assert 'next bake 0439n' not in s
for a, b in [
    ('''    {"BC5_DIRECT_DCC_PRESENT", "2"}, // exp 0439 (dc439, F891)''',
     '''    {"BC5_DIRECT_EAGER_GPU_WRITE", "1"}, // exp 0439, next bake 0439n: a GPU-writable direct view imported whole (mw439; the third title faults at 3 s without it)
    {"BC5_0439_PASS_CONTEXT_CONTROL", "1"}, // exp 0439, next bake 0439n: the title's CONTEXT_CONTROL passes unchanged (pcc439, the border-blocks fix)
''' + ROWS + '''    {"BC5_DIRECT_DCC_PRESENT", "2"}, // exp 0439 (dc439, F891)'''),
    ('''inline constexpr const char* kIgnored[] = {''',
     '''inline constexpr const char* kIgnored[] = {
    "KYTY_BC5_TITLE_DEFAULTS", // exp 0439, next bake 0439n: its table is gone'''),
    ('''	for (const char* const* n = kTitleForced; *n != nullptr; n++) {
		unsetenv(*n);
	}
''', ''),  # kTitleForced (empty since exp 0442) goes with the title table
    ('''	// the title's own rows
	const char* per = std::getenv("KYTY_BC5_TITLE_DEFAULTS");''', '''	// the title's own rows (gone)
	const char* per = std::getenv("KYTY_BC5_TITLE_DEFAULTS");'''),
]:
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)
s = cut(s, "// exp 0442 (tag tg442; D26, F896): the generic rows of", "A table of its own so exp 0439's bake",
        "// exp 0442 (tag tg442; D26, F896): the generic rows of the second title's former title table, for EVERY title, with\n"
        "// their values unchanged. Applied after kSoft with setenv(name, value, 0): a value in the environment wins, NAME=0\n"
        "// turns one off. A table of its own so exp 0439's bake (kSoft's end) and this one apply in either order.\n")
s = cut(s, "// ---- experiment 0419: the defaults of ONE title, by its title id", "\treturn rows;\n}",
        "// exp 0439, next bake 0439n (the maintainer, 11-27 night: no switch keyed on a title): exp 0419's title table, its\n"
        "// struct, ApplyTitle and the title-id detection only it used are gone. Its last three rows (exp 0442 rows 11, 16, 17)\n"
        "// each got one outcome for every title from cknb439.sh onoff: a kSoft row above, or no row (off).\n")
s = cut(s, "\t// the title's own rows (gone)", "rows - took);\n\t}",
        "\t// exp 0439, next bake 0439n: no title's own rows any more\n")
save(SW, s, crlf)

edit(BE, [('''        policy::FilterOptions nested_opt = fopt;
        nested_opt.stat_sample_va = 0;
''', '''        policy::FilterOptions nested_opt = fopt;
        nested_opt.stat_sample_va = 0;
        { // exp 0439, next bake 0439n (pw439 mode 1): the root's offset lists hold ROOT dword offsets; a piece has its own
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

s, crlf = load(SO)
assert 'next bake 0439n' not in s
s = cut(s, "// BC5 (experiment 0179, F237): the steps below were measured on", "ImGui::PopStyleColor();",
        '''		// BC5 (experiment 0179, F237): a step above 1.0 also scales the GPU time the title reads; a title that paces
		// its frames by that time runs slower (one measured title ran at half rate at 1.7).
		// exp 0439, next bake 0439n: the same text for every title (no title id compared, none named).
		{
			const char* warn = "A step above 1.0 also scales the GPU time the game reads. A game that paces its frames by "
			                   "that time runs slower above 1.0 (one measured game ran at half rate at 1.7). Keep 1.0 (the "
			                   "first step) unless you have measured this game.";
			ImGui::PushStyleColor(ImGuiCol_Text, ImVec4(1.0f, 0.75f, 0.3f, 1.0f));
			ImGui::TextWrapped("%s", warn);
			ImGui::PopStyleColor();
''')
save(SO, s, crlf)

# item 6: no quoted title id in code (the part of each line before //), and the keyed pieces gone
ID = re.compile(r'"[A-Z]{4}[0-9]{5}"')
for f in (SW, SO):
    t, _ = load(f)
    for n, line in enumerate(t.split('\n'), 1):
        assert not ID.search(line.split('//', 1)[0]), "%s:%d: a quoted title id in code" % (f, n)
t, _ = load(SW)
for gone in ("struct TitleDefault", "ApplyTitle(", "DetectTitle(", "kTitleDefaults[]", "kTitleForced"):
    assert gone not in t, gone
assert "HostInputTitleId() !=" not in load(SO)[0]
print('mknb439: patched', SW, BE, SO, '; kSoft rows for:', ' '.join(SOFT) or 'none of the three (all off)')
