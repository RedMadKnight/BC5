# BC5 exp 0451 (c11, tag cm451): exp 0452's presenter commits at once instead of sleeping to its planned window;
# backend/src/display/wl_presenter.cpp of exp 0452's kit (the presenter archive libbc5_display_wl.a).
# Word BC5_0451_COMMIT_NOW=1, off in code (the archive is the same for normal and lean).
# usage: python3 -I mkcm451w.py <wl_presenter.cpp> <out>
#
# Why: with c8's words the direct display showed exactly 2 vblanks per frame. Before each commit the presenter plans
# a target max(first reachable vblank, last target + 1) and sleeps on the flipping thread until that target's
# window opens (the previous vblank), re-planning if it overslept. With the word the commit goes out at once with
# the same target for the frame log. The fifo-v1 barrier (wait_barrier + set_barrier) stays, so the compositor
# still applies one commit per latch and shows the frames in order; the flipping thread no longer waits for the
# window itself. The first part of the c10 pair is mkfc451w.py (flip completion at the SDMA copy).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in wl_presenter.cpp")
if "tag cm451" in t:
    sys.exit("cm451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


sub("CommitResult WlPresenter::commit(std::uint32_t buffer, const SyncPoints* sync,\n",
    "// exp 0451 (c11, tag cm451): see mkcm451w.py\n"
    "static bool cm451_on() {\n"
    "    static const bool v = [] {\n"
    "        const char* e = std::getenv(\"BC5_0451_COMMIT_NOW\");\n"
    "        const bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (c11, tag cm451): BC5_0451_COMMIT_NOW=%d (a direct-display commit goes out at once; the fifo barrier keeps one per latch)\\n\", b ? 1 : 0);\n"
    "        return b;\n"
    "    }();\n"
    "    return v;\n"
    "}\n\n"
    "CommitResult WlPresenter::commit(std::uint32_t buffer, const SyncPoints* sync,\n")
sub("        if (p.commit_at_ns > now_ns()) {\n"
    "            sleep_until(p.commit_at_ns);\n"
    "        }\n"
    "        if (p.target == kNoTarget || now_ns() <= close_ns) {\n",
    "        if (!cm451_on() && p.commit_at_ns > now_ns()) { // exp 0451 (c11, tag cm451)\n"
    "            sleep_until(p.commit_at_ns);\n"
    "        }\n"
    "        if (cm451_on() || p.target == kNoTarget || now_ns() <= close_ns) {\n")
for h in ("<cstdlib>", "<cstdio>"):  # before the file's first include
    if "#include " + h not in t:
        t = t.replace("#include", "#include " + h + "\n#include", 1)
open(out, "wb").write(t.encode())
print("cm451: applied")
