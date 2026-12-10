# BC5 exp 0451 (c14, tags tl451s, tl451x): the presenter's own-toplevel mode (ot451) under gamescope.
# usage: python3 -I mktl451.py p <wl_presenter.cpp> <out>   (exp 0452's presenter archive, after mkds451p.py)
#        python3 -I mktl451.py w <wl_present.hpp> <out>     (the emulator, after mkdu451w.py)
#
# tl451s (part p), word BC5_0451_OWN_TOPLEVEL=1 (ot451's word; the archive reads it): in own-toplevel mode the size
#   on screen is the buffer's own (viewport destination unset). Before, apply_size took the toplevel's configured size
#   (gamescope without -w/-h: 1280x720). With no viewporter (gamescope 3.17: viewporter 0) that only set the opaque
#   region and the logged size, and the attached 1920x1080 buffer was the surface's real size. With a viewporter it
#   would have scaled the frame down to 1280x720 before gamescope scaled it to the output. Nothing in the presenter
#   knows the output's mode, so the buffer's size is the one that keeps the frame whole.
# The wording in part w: the "presenter up" line names the mode (own fullscreen toplevel or subsurface).
# tl451x (part w), word BC5_0451_WL_EXIT=1, lean too: at process exit (atexit, registered when the presenter is
#   created, so it runs before State's static destructor) the presenter unmaps its surface (attach NULL + commit,
#   WlPresenter::hide) and waits up to 200 ms for the compositor (drain). It is then marked dead and released
#   without its destructor. Before, nothing unmapped it: the process ended with our fullscreen toplevel mapped and
#   its dmabuf attached, or State's destructor destroyed the buffers first while they were still attached. After
#   c13's first title-1 run under the shortcut, gamescope aborted (exit 134) on the emulator's SIGTERM. That this
#   was the cause is unverified; the next run with the word says.
import sys

part, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in " + src)
if "tag tl451" in t:
    sys.exit("tl451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


if part == "p":
    sub("        } else if (cfg.mode == SurfaceMode::OwnToplevel && cfg_w > 0 && cfg_h > 0) {\n",
        "        } else if (cfg.mode == SurfaceMode::OwnToplevel && cfg_w > 0 && cfg_h > 0 && [] {\n"
        "                       // exp 0451 (tag tl451s): with BC5_0451_OWN_TOPLEVEL=1 the buffer's own size, see mktl451.py\n"
        "                       const char* e = std::getenv(\"BC5_0451_OWN_TOPLEVEL\");\n"
        "                       return !(e != nullptr && e[0] == '1' && e[1] == 0);\n"
        "                   }()) {\n")
    if "#include <cstdlib>" not in t:
        t = t.replace("#include", "#include <cstdlib>\n#include", 1)
elif part == "w":
    sub("\t\t\ts.p = bc5::display::WlPresenter::create(c2, cb, &why);\n",
        "\t\t\ts.p = bc5::display::WlPresenter::create(c2, cb, &why);\n"
        "\t\t\tif (s.p) g_tl451_own = true; // exp 0451 (tag tl451s): the log line names the mode\n")
    sub("inline bool ensure_locked(State& s) {\n",
        "inline bool g_tl451_own = false; // exp 0451 (tag tl451s): the presenter is its own toplevel\n"
        "// exp 0451 (tag tl451x): BC5_0451_WL_EXIT=1, see mktl451.py: unmap and let the compositor see it before the exit\n"
        "inline void tl451_exit() {\n"
        "\tState& s = st();\n"
        "\tif (!s.p || s.dead.exchange(true)) return;\n"
        "\ts.p->hide();\n"
        "\tconst bool drained = s.p->drain(200);\n"
        "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag tl451x): the presenter's surface unmapped at exit (%s)\\n\", drained ? \"the compositor answered\" : \"no answer in 200 ms\");\n"
        "\t(void)s.p.release(); // not destroyed: the display may already be gone\n"
        "}\n\n"
        "inline bool ensure_locked(State& s) {\n")
    sub("\tg_du451_created.store(true); // exp 0451 (tag du451)\n",
        "\tg_du451_created.store(true); // exp 0451 (tag du451)\n"
        "\tif (const char* e = std::getenv(\"BC5_0451_WL_EXIT\"); e != nullptr && e[0] == '1' && e[1] == 0) std::atexit(tl451_exit); // exp 0451 (tag tl451x)\n")
    sub("presenter up: subsurface of SDL's window, destination %dx%d;",
        "presenter up: %s %dx%d);")
    sub("\t             ww, wh, c.dmabuf_version,",
        "\t             g_tl451_own ? \"own fullscreen toplevel at the buffer's size (SDL's window\" : \"subsurface of SDL's window, destination (SDL's window\", ww, wh, c.dmabuf_version,")
else:
    sys.exit("part: p or w")
open(out, "wb").write(t.encode())
print(f"tl451 {part}: applied")
