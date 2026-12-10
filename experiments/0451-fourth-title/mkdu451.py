# BC5 exp 0451 (c13, tag du451): the done-time flip-label clear only while the direct presenter is up; three files.
# Word BC5_0451_DIRECT_GATE=1, off in code, normal and lean (the mode line is printed in lean too).
# Part w also carries ot451, word BC5_0451_OWN_TOPLEVEL=1 (off in code, lean too, its line in lean too): when the
# subsurface of SDL's window cannot be made (gamescope 3.17 with --expose-wayland offers no wl_subcompositor), the
# presenter is made again in its own-toplevel mode (xdg_toplevel, set_fullscreen, the configured size through the
# viewport, else the buffer's own). Which toplevel gamescope shows (ours or SDL's) is not known: the first run says.
# usage: python3 -I mkdu451.py w|v|h <in> <out>
#   w: src/bc5/wl_present.hpp (after mkds451w.py): wl452::du451_up(), true once the presenter was created and
#      until it is dropped;
#   v: src/graphics/presentation/videoOut.cpp (after mkxg451v.py): extern "C" int bc5_du451_up(), at file end;
#   h: src/libs/bc5LleAgc.cpp (after mkfp451h.py): the rule in bc5-flipdone's (or bc5-flipclr's) wait.
#
# Why: CLEAR_AT_FLIP=2 (the done-time clear) is safe only with COPY_OFF_GFX's direct display: the presenter's copy is
# off the gfx ring. When the presenter is not up (WlPresenter::create returned null, e.g. a compositor without a
# global it needs, or it was dropped later), the flips take the Vulkan path, whose copy runs on gfx_0.0.0 behind the
# title's jobs. A done-time clear there is u66a's flip cycle (the title waits on the label, the label waits on the
# copy, the copy waits behind the title's job). With the word, the unit decides per flip: presenter up, the
# done-time clear; not up, the old path's clear at copy-done (WaitFlipCopied), as on the shared build. One line is
# printed at each change of mode.
import sys

part, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in " + src)
if "tag du451" in t:
    sys.exit("du451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


if part == "w":
    sub("inline bool ensure_locked(State& s) {\n",
        "inline std::atomic<bool> g_du451_created {false}; // exp 0451 (tag du451): the presenter was created\n"
        "inline bool du451_up() { return g_du451_created.load() && !st().dead.load(); }\n\n"
        "inline bool ensure_locked(State& s) {\n")
    # ot451: no subsurface possible (gamescope 3.17's --expose-wayland has no wl_subcompositor) -> the presenter's own
    # fullscreen toplevel, at the configured size (viewport) or the buffer's own
    sub("\ts.p = bc5::display::WlPresenter::create(cfg, std::move(cb), &why);\n",
        "\ts.p = bc5::display::WlPresenter::create(cfg, cb, &why);\n"
        "\tif (!s.p) { // exp 0451 (tag ot451): BC5_0451_OWN_TOPLEVEL=1, see mkdu451.py\n"
        "\t\tconst char* e = std::getenv(\"BC5_0451_OWN_TOPLEVEL\");\n"
        "\t\tif (e != nullptr && e[0] == '1' && e[1] == 0) {\n"
        "\t\t\tconst std::string why_sub = why;\n"
        "\t\t\twhy.clear();\n"
        "\t\t\tbc5::display::Config c2 = cfg;\n"
        "\t\t\tc2.mode               = bc5::display::SurfaceMode::OwnToplevel;\n"
        "\t\t\tc2.surface            = nullptr;\n"
        "\t\t\tc2.commit_parent_once = false;\n"
        "\t\t\tc2.dest_width         = 0;\n"
        "\t\t\tc2.dest_height        = 0;\n"
        "\t\t\tc2.title              = \"BC5\";\n"
        "\t\t\ts.p = bc5::display::WlPresenter::create(c2, cb, &why);\n"
        "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ot451): the subsurface was refused (%s); the presenter's own fullscreen toplevel: %s%s\\n\", why_sub.c_str(),\n"
        "\t\t\t             s.p ? \"up\" : \"refused too: \", s.p ? \"\" : why.c_str());\n"
        "\t\t}\n"
        "\t}\n")
    sub("\tconst auto c = s.p->capabilities();\n",
        "\tg_du451_created.store(true); // exp 0451 (tag du451)\n"
        "\tconst auto c = s.p->capabilities();\n")
elif part == "v":
    if not t.endswith("} // namespace Libs::VideoOut\n"):
        sys.exit("videoOut.cpp does not end as expected")
    t += ("\n// exp 0451 (tag du451): the direct presenter is up (created and not dropped); read by the unit (mkdu451.py)\n"
          "extern \"C\" int bc5_du451_up() {\n"
          "#if defined(BC5_WL_PRESENT_BUILD)\n"
          "\treturn wl452::du451_up() ? 1 : 0;\n"
          "#else\n"
          "\treturn 0;\n"
          "#endif\n"
          "}\n")
elif part == "h":
    sub("static bool cf451_done() { return cf451_mode() == 2; } // done-time\n",
        "static bool cf451_done() { return cf451_mode() == 2; } // done-time\n"
        "extern \"C\" __attribute__((weak)) int bc5_du451_up(); // exp 0451 (tag du451): videoOut.cpp (mkdu451.py v)\n"
        "// exp 0451 (tag du451): the done-time clear only while the direct presenter is up, else the old path's copy-done\n"
        "static bool du451_done_time() {\n"
        "\tstatic const bool on = [] {\n"
        "\t\tconst char* e = std::getenv(\"BC5_0451_DIRECT_GATE\");\n"
        "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
        "#ifndef BC5_LEAN\n"
        "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag du451): BC5_0451_DIRECT_GATE=%d (the done-time clear only while the direct presenter is up)\\n\", b ? 1 : 0);\n"
        "#endif\n"
        "\t\treturn b;\n"
        "\t}();\n"
        "\tif (!on) return true;\n"
        "\tconst bool              up = bc5_du451_up != nullptr && bc5_du451_up() != 0;\n"
        "\tstatic std::atomic<int> last {-1};\n"
        "\tif (last.exchange(up ? 1 : 0) != (up ? 1 : 0))\n"
        "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag du451): the direct presenter is %s: flip labels are cleared %s\\n\", up ? \"up\" : \"not up\",\n"
        "\t\t             up ? \"at the flip's completion (done-time)\" : \"at copy-done, as on the old path\");\n"
        "\treturn up;\n"
        "}\n")
    sub("if (Bc5Gc::Direct::cf451_done()) { // exp 0451 (tag cf451m): cleared once the copy's GPU work is done\n",
        "if (Bc5Gc::Direct::cf451_done() && Bc5Gc::Direct::du451_done_time()) { // exp 0451 (tags cf451m, du451): cleared once the copy's GPU work is done\n")
    # the old path's copy-done wait also when the gate says "not up" (mode 2 there would skip both branches)
    sub("} else if (!Bc5Gc::Direct::cf451_on()) VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);\n",
        "} else if (!Bc5Gc::Direct::cf451_on()) VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second); // du451: also mode 2 with the presenter not up\n")
else:
    sys.exit("part: w, v or h")
open(out, "wb").write(t.encode())
print(f"du451 {part}: applied")
