# BC5 exp 0451 (tag xg451): u67's header part, src/bc5/wl_present.hpp (exp 0452's glue, copied into the tree by
# dd451/apply_wl451.py; build451y.sh's "@wl452" step). Needs mkxg451v.py (videoOut.cpp) for the early-ready rule.
# usage: python3 -I mkxg451w.py <wl_present.hpp> <out>
#
# Why (u66a analysis, 2026-12-08): with BC5_0451_CLEAR_AT_FLIP=2 the flip label is cleared once the presenter's copy of
# the flip has completed. That copy is a Vulkan command buffer on RADV's graphics queue, i.e. on the kernel ring
# gfx_0.0.0 that BC5's gfx jobs use, queued behind the title's job that waits for the same label: a cycle.
#
# BC5_0451_COPY_OFF_GFX=1 (lean too; off unless "1") takes the presenter's copy off that ring with exp 0452's direct
# display (ADR 0017 way 1), as it was run on the first and second titles in exp 0452's emu4-emu6 series:
#   - way 1 (KYTY_BC5_WL_PRESENT): the guest's display buffer goes to KWin as a linux-dmabuf wl_buffer; no Vulkan copy;
#   - option C (KYTY_BC5_WL_COPY, vc452): each flip one SDMA copy of the guest buffer into a VRAM BO, on
#     AMDGPU_HW_IP_DMA ring 0 in the presenter's own amdgpu context (bc5::display::VramCopy), never on gfx_0.0.0;
#     the VRAM BO is what KWin scans out (exp 0452 set C: zero_copy 95-100 %);
#   - the latch rule (KYTY_BC5_WL_LATCH, wl452l) and the copied rule (KYTY_BC5_WL_WAITCOPY, wc452): the guest buffer is
#     held from Prepare to the end of its SDMA copy, and then handed back (wc452's Copied callback);
#   - and, new here (xg451, mkxg451v.py): such a flip is Ready at its Prepare, so neither its commit nor the done-time
#     clear waits for the (empty) Vulkan submission that KytyPlus still makes for it on the graphics queue.
# The word turns the four exp 0452 words on as if each were "1"; each exp 0452 word alone still works as in exp 0452.
# What stays on gfx_0.0.0: a flip that falls back to the Vulkan path (a compressed surface, a refused buffer, no
# Wayland), the menu and blank frames; way A's fallback (no free VRAM BO in 20 ms) leaves the buffer to KWin's
# composite. Those are counted by wl452's own lines (fallback, way A) and covered by fb451 (BC5_0451_FLIP_CYCLE_BREAK).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("inline bool on() {\n#if defined(BC5_WL_PRESENT_BUILD)\n",
    "// exp 0451 (tag xg451): BC5_0451_COPY_OFF_GFX=1 turns way 1, option C, the latch rule and the copied rule on (see mkxg451w.py)\n"
    "inline bool xg451_word() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_COPY_OFF_GFX\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#if defined(BC5_WL_PRESENT_BUILD)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag xg451): BC5_0451_COPY_OFF_GFX=%d (the presenter's copy on SDMA through exp 0452's direct display, not on the gfx ring; a direct-display flip is ready at its Prepare)\\n\", b ? 1 : 0);\n"
    "#else\n"
    "\t\tif (b) std::fprintf(stderr, \"[bc5] exp 0451 (tag xg451): BC5_0451_COPY_OFF_GFX=1 but this build has no direct display (BC5_WL_PRESENT_BUILD): the word does nothing\\n\");\n"
    "#endif\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n\n"
    "inline bool on() {\n#if defined(BC5_WL_PRESENT_BUILD)\n")

for w in ("KYTY_BC5_WL_PRESENT", "KYTY_BC5_WL_COPY", "KYTY_BC5_WL_WAITCOPY", "KYTY_BC5_WL_LATCH"):
    sub("\t\tconst char* e = std::getenv(\"%s\");\n\t\treturn e != nullptr && e[0] == '1' && e[1] == 0;\n" % w,
        "\t\tconst char* e = std::getenv(\"%s\");\n\t\treturn (e != nullptr && e[0] == '1' && e[1] == 0) || xg451_word(); // exp 0451 (tag xg451)\n" % w)

# the early-ready rule's switch, read by videoOut.cpp (mkxg451v.py); after usable(), the last function of the namespace
sub("inline bool usable() {\n#if defined(BC5_WL_PRESENT_BUILD)\n\treturn on() && !st().dead.load();\n#else\n\treturn false;\n#endif\n}\n",
    "inline bool usable() {\n#if defined(BC5_WL_PRESENT_BUILD)\n\treturn on() && !st().dead.load();\n#else\n\treturn false;\n#endif\n}\n\n"
    "// exp 0451 (tag xg451): a direct-display flip is Ready at its Prepare (it records no Vulkan work, so the Vulkan\n"
    "// fence of its preparation is not its completion); the copied rule still holds its buffer until the SDMA copy ends.\n"
    "inline bool xg451() {\n#if defined(BC5_WL_PRESENT_BUILD)\n\treturn xg451_word() && waitcopy();\n#else\n\treturn false;\n#endif\n}\n")

open(out, "wb").write(t.encode("utf-8"))
print("xg451w: BC5_0451_COPY_OFF_GFX turns on way 1 + option C + latch + copied rule; wl452::xg451()")
