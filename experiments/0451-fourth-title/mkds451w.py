# BC5 exp 0451 (c13, tag ds451): the direct display's size on screen at run time; src/bc5/wl_present.hpp (after
# mkfc451w.py). Word BC5_0451_DEST_FOLLOW=1 or 2, off in code, normal and lean (its lines are normal only). Needs the
# presenter archive with set_destination (mkds451p.py).
# usage: python3 -I mkds451w.py <wl_present.hpp> <out>
#
# Why: the subsurface's viewport destination is SDL's window pixel size read once, at the first direct flip
# (ensure_locked). A window still at its first size then (a nested compositor such as gamescope configures it later,
# or the window goes fullscreen after the menu) keeps the picture at that first size.
# =1: each commit reads the window's pixel size and hands it on; the presenter changes the viewport only when the
#     size differs (apply_size).
# =2: the subsurface takes the buffer's own size (no viewport scaling), whatever the window's size. Under a nested
#     compositor that configures the window smaller than the output (gamescope without -w/-h: 1280x720), the
#     1920x1080 copy then reaches the compositor whole, and the compositor scales the window tree to its output, as
#     the old Vulkan path's 1920x1080 swapchain image was. Whether gamescope shows a subsurface larger than its parent
#     whole (or crops it to the parent) is not known; one run under his shortcut's line answers it. On Plasma the
#     window is 1920x1080 fullscreen, so =2 is the same as today there.
# Run-time rules with no title or launcher words.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in wl_present.hpp")
if "tag ds451" in t:
    sys.exit("ds451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


sub("\tconst auto r = s.p->commit(static_cast<uint32_t>(buf), nullptr, bc5::display::kNext, flip_id);\n",
    "\tstatic const int ds451 = [] { // exp 0451 (c13, tag ds451): see mkds451w.py\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_DEST_FOLLOW\");\n"
    "\t\tconst int   v = e != nullptr && (e[0] == '1' || e[0] == '2') && e[1] == 0 ? e[0] - '0' : 0;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (c13, tag ds451): BC5_0451_DEST_FOLLOW=%d (1: the direct display's size follows SDL's window at each commit; 2: the buffer's own size)\\n\", v);\n"
    "#endif\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\tif (ds451 == 2) {\n"
    "\t\tstatic bool set = false; // the flipping thread only\n"
    "\t\tif (!set) {\n"
    "\t\t\tset = true;\n"
    "\t\t\ts.p->set_destination(0, 0);\n"
    "\t\t}\n"
    "\t} else if (ds451 == 1) {\n"
    "\t\tif (SDL_Window* w = sdl_window(); w != nullptr) {\n"
    "\t\t\tint ww = 0, wh = 0;\n"
    "\t\t\tSDL_GetWindowSizeInPixels(w, &ww, &wh);\n"
    "\t\t\tstatic int last_w = -1, last_h = -1; // the flipping thread only\n"
    "\t\t\tif (ww > 0 && wh > 0 && (ww != last_w || wh != last_h)) {\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (c13, tag ds451): SDL's window is %dx%d pixels (was %dx%d): the direct display's destination follows\\n\", ww, wh, last_w, last_h);\n"
    "#endif\n"
    "\t\t\t\tlast_w = ww, last_h = wh;\n"
    "\t\t\t\ts.p->set_destination(ww, wh);\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t}\n"
    "\tconst auto r = s.p->commit(static_cast<uint32_t>(buf), nullptr, bc5::display::kNext, flip_id);\n")
open(out, "wb").write(t.encode())
print("ds451w: DEST_FOLLOW 1 (follow the window) and 2 (the buffer's size)")
