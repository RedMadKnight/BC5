# BC5 exp 0451 (tag ev451): ef451 v2, src/libs/bc5LleAgc.cpp (after mklj451h.py).
# usage: python3 -I mkev451h.py <bc5LleAgc.cpp> <out>
#
# Why (u59a, 2026-12-07 17:28): flip label 0 was set by the GPU's EOP marker and then never cleared. Its flip request
# stayed open for 10 s with no post queued. Requests complete only on the title's CPU paths: the CPU flip-label waits
# (ec451, el451), and the 1-s fallback run at a submit's end or at a new flip call. The game thread stopped making
# those calls, because its next gfx job waits for that label on the GPU. dq451 acts only at a completion, so it never
# acted. On the console an EOP flip completes when the GPU reaches its marker, with no CPU call.
# u57's ef451 (BC5_0451_EOP_FLIP_FENCE=1) completed requests in bc5-ef451 at their marker. But its test (label set,
# no post queued) was not exact, and the frames stopped at 41 s, on the ftrace-ring boot.
#
# ev451: with BC5_0451_EOP_FLIP_FENCE=1 and BC5_0451_FLIP_ONE=1, bc5-ef451 completes the front request with xq451's
# exact take: one label set per clear, none while a post is queued or a marker is owed. A request taken this way is
# proven, so with BC5_0451_POST_AT_MARKER=1 (dq451) its post runs at once on bc5-ef451. The 1-s fallback keeps the
# ordered post and owes its marker, as before. No new word: the three existing switches, all off in code.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("\t\t\t\t\t\tif (lv != 0 && g_ep448_queued[r.i].load() <= 0) go = true; // the marker has executed: the GPU's own write\n",
    "\t\t\t\t\t\tif (xq451_on() ? xq451_take(r.i) : (lv != 0 && g_ep448_queued[r.i].load() <= 0)) go = true; // the marker has executed: the GPU's own write (tag ev451: xq451's exact take)\n")

sub("\t\t\t\tt_ef_completing = true;\n\t\t\t\tif (g_ef_complete != nullptr) g_ef_complete(r.h, r.i, r.m, r.a);\n\t\t\t\tt_ef_completing = false;\n",
    "\t\t\t\tt_ef_completing = true;\n"
    "\t\t\t\tt_dq451_proven  = !fb && xq451_on(); // exp 0451 (tag ev451): taken from its executed marker's label\n"
    "\t\t\t\tif (g_ef_complete != nullptr) g_ef_complete(r.h, r.i, r.m, r.a);\n"
    "\t\t\t\tt_dq451_proven  = false;\n"
    "\t\t\t\tt_ef_completing = false;\n")

# the dq451 count line (the top's order after u59a): every 10 s with lz451's summary, normal build only
sub("g_xq451_late_clear.load(), g_xq451_dropped.load());\n",
    "g_xq451_late_clear.load(), g_xq451_dropped.load());\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ev451): flip posts at once (dq451, proven) %\" PRIu64 \", ordered behind the gfx jobs %\" PRIu64 \"\\n\",\n"
    "\t\t\t             g_dq451_inline.load(), g_dq451_ordered.load());\n")

open(out, "wb").write(t.encode("utf-8"))
print("ev451h: bc5-ef451 completes EOP flips with xq451's exact take; a proven one is posted at once (dq451)")
