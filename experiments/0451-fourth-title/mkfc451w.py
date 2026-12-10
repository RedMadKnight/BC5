# BC5 exp 0451 (c10, tag fc451c): a direct-display flip whose guest buffer option C's SDMA copy has already copied
# completes to the title at once, in commit order, before the commit waits for its window; src/bc5/wl_present.hpp
# (after mkxg451w.py). Word BC5_0451_COPY_DONE_FLIP=1, off in code, normal and lean (its lines are normal only).
# usage: python3 -I mkfc451w.py <wl_present.hpp> <out>
#
# Why: with c8's words every title showed exactly 2 vblanks per frame (the first title 1,562 of 1,574 frames). Under
# the latch rule (wl452l) flip N completes only when the compositor releases flip N-1's buffer, about one vblank
# after N is shown. With two guest buffers the title can start frame N+2 only after that, so it misses the next
# window. Under option C the guest buffer is no longer read once its SDMA copy into the VRAM pool BO has ended
# (the copied rule, wc452, already frees it there). With the word, the flip completes there too: the title gets
# its flip event, status and buffer back about one vblank sooner. The display side is unchanged: the commit still
# waits for its window and the VRAM BO is still held until the compositor releases it.
# Way A flips (no copy: the compositor reads the guest buffer itself) keep the latch rule.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in wl_present.hpp")
if "tag fc451c" in t:
    sys.exit("fc451c already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


# 1. the word, before commit()
sub("inline bool commit(int buf, uint64_t flip_id) {\n",
    "inline bool fc451c_on() { // exp 0451 (c10, tag fc451c): see mkfc451w.py\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_COPY_DONE_FLIP\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (c10, tag fc451c): BC5_0451_COPY_DONE_FLIP=%d (a flip whose guest buffer the SDMA copy has copied completes at once, not at the previous buffer's release)\\n\", b ? 1 : 0);\n"
    "#endif\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n\n"
    "inline bool commit(int buf, uint64_t flip_id) {\n")
# 2. complete at once after the latch queue entry, before the commit's window wait
sub("\t\ts.lq.emplace_back(flip_id, s.last_buf != buf ? s.last_buf : -1);\n"
    "\t\ts.last_buf = buf;\n"
    "\t}\n",
    "\t\ts.lq.emplace_back(flip_id, s.last_buf != buf ? s.last_buf : -1);\n"
    "\t\ts.last_buf = buf;\n"
    "\t}\n"
    "\tbool fc_early = false; // exp 0451 (c10, tag fc451c)\n"
    "\tif (latch() && copied_now && fc451c_on()) {\n"
    "\t\tstatic std::atomic<uint64_t> n_fc {0};\n"
    "\t\tlatch_complete(s, [flip_id](const std::pair<uint64_t, int64_t>& q) { return q.first == flip_id; }, mono_ns(), true, n_fc);\n"
    "\t\tfc_early = true;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tconst uint64_t k = n_fc.load();\n"
    "\t\tif (k == 1 || k == 60 || k == 600 || (k % 3600) == 0)\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (c10, tag fc451c): %llu flips completed at their SDMA copy\\n\", static_cast<unsigned long long>(k));\n"
    "#endif\n"
    "\t}\n")
# 3. a failed commit of a flip already completed: report it committed (videoOut must not complete it again)
sub("\t\tdrop(r.error.c_str());\n"
    "\t\treturn false;\n",
    "\t\tdrop(r.error.c_str());\n"
    "\t\treturn fc_early; // exp 0451 (c10, tag fc451c): already completed\n")
open(out, "wb").write(t.encode())
print("fc451c: 3 replacements")
