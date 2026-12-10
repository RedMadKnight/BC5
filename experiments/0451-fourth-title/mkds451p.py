# BC5 exp 0451 (c13, tag ds451): the presenter's destination size can change after creation; exp 0452's presenter
# (backend include/bc5/display/wl_presenter.hpp and src/display/wl_presenter.cpp, after mkcm451w.py).
# No word here: the new call does nothing until the emulator uses it (mkds451w.py, word BC5_0451_DEST_FOLLOW).
# usage: python3 -I mkds451p.py <wl_presenter.hpp> <wl_presenter.cpp> <out.hpp> <out.cpp>
#
# Why: the emulator makes the presenter a subsurface of SDL's window, with its viewport destination set once to
# that window's pixel size at the first direct flip (Config::dest_width/height). When the window is resized or
# made fullscreen later (or a nested compositor configures it after the first flip), the picture stays at the
# first size. set_destination stores a new size; apply_size applies it at the next commit (viewport destination
# and opaque region), as it does today for the first one.
import sys

hpp, cpp, oh, oc = sys.argv[1:5]
h = open(hpp, "rb").read().decode()
c = open(cpp, "rb").read().decode()
if "\r" in h or "\r" in c:
    sys.exit("CR in the presenter source")
if "set_destination(" in h:
    sys.exit("ds451 already in")


def sub(t, old, new):
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    return t.replace(old, new)


h = sub(h, "    void hide();\n",
        "    void hide();\n"
        "    // exp 0451 (tag ds451): a new size on screen (surface coordinates), applied at the next commit; 0x0: the\n"
        "    // buffer's own size (no scaling); a negative or half-zero size: ignored\n"
        "    void set_destination(std::int32_t w, std::int32_t h);\n")
c = sub(c, "Grid WlPresenter::grid() const {\n",
        "void WlPresenter::set_destination(std::int32_t w, std::int32_t h) { // exp 0451 (tag ds451)\n"
        "    if (w < 0 || h < 0 || (w == 0) != (h == 0)) {\n"
        "        return;\n"
        "    }\n"
        "    std::lock_guard lk(impl_->m);\n"
        "    impl_->cfg.dest_width = w;\n"
        "    impl_->cfg.dest_height = h;\n"
        "}\n\n"
        "Grid WlPresenter::grid() const {\n")
open(oh, "wb").write(h.encode())
open(oc, "wb").write(c.encode())
print("ds451p: set_destination added")
