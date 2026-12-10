# BC5 exp 0451 (tag dq451): u59's host part, src/libs/bc5LleAgc.cpp (after mkxq451h.py).
# usage: python3 -I mkdq451h.py <bc5LleAgc.cpp> <out>
#
# Why (u58, offline): the gfx job held at the title's WAIT_REG_MEM64 on flip label 0 for 0 (the GPU's own marks), and
# buffer 1 showed "1 posts queued" with every presenter thread idle. A deferred EOP flip's work goes through
# post_on(0, ...): "on the completion thread, in submission order, after the buffer's jobs have finished", i.e.
# behind EVERY gfx job submitted before the request completed. With xq451, ec451 and el451 complete a request in a CPU
# flip-label wait, often after the title has submitted its next dcb, which waits on that very label. The post then
# waits for that dcb, and the dcb waits for the label the post would clear: a cycle that BC5 made. On the console an
# EOP flip happens when the GPU reaches the flip's marker; later submissions do not hold it.
#
# dq451, BC5_0451_POST_AT_MARKER=1 (the fix; lean too; off in code): a request whose executed marker is proven (taken by
#   xq451 from its set label: matched, in ef_run_due, with BC5_0451_FLIP_ONE) runs its flip's post at once on the
#   completing thread, not behind the jobs submitted since. The 1-s fallback (no marker) keeps the ordered post.
#   The post's own work is unchanged: the compute queues' catch-up, then bc5-flipdone submits it in order and clears
#   the label once VideoOut has recorded the frame.
# dq451's catcher, BC5_0451_POST_TRACE=1 (normal build only): a deferred post that starts 250 ms or more after it was
#   queued gets a line (buffer, wait, inline or ordered); a count every power of two.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("static thread_local bool     t_ef_completing = false; // the flip's work runs for a request (no pending mark, no flush)\n",
    "static thread_local bool     t_ef_completing = false; // the flip's work runs for a request (no pending mark, no flush)\n"
    "static thread_local bool     t_dq451_proven  = false; // exp 0451 (tag dq451): this completion's marker is proven executed\n"
    "static bool dq451_on() { // exp 0451 (tag dq451): BC5_0451_POST_AT_MARKER, see mkdq451h.py\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_POST_AT_MARKER\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag dq451): BC5_0451_POST_AT_MARKER=%d (an EOP flip whose executed marker is proven is posted at once, not behind the jobs submitted since)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static bool dq451_trace() {\n"
    "#ifndef BC5_LEAN\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_POST_TRACE\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag dq451): BC5_0451_POST_TRACE=%d (a deferred flip post that starts 250 ms or more after it was queued)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "#else\n"
    "\treturn false;\n"
    "#endif\n"
    "}\n"
    "static std::atomic<uint64_t> g_dq451_inline {0}, g_dq451_ordered {0};\n"
    "#ifndef BC5_LEAN\n"
    "static std::atomic<uint64_t> g_dq451_late {0};\n"
    "#endif\n")

# ef_run_due: a matched request under xq451 was taken from its set label (the scan does not match with xq451)
sub("\t\tif (!r.before && r.i >= 0 && r.i < 64) g_ef_marked[r.i]++; // exp 0439 (tag ew3439): the marker's submit has finished\n",
    "\t\tif (!r.before && r.i >= 0 && r.i < 64) g_ef_marked[r.i]++; // exp 0439 (tag ew3439): the marker's submit has finished\n"
    "\t\tt_dq451_proven = r.matched && xq451_on(); // exp 0451 (tag dq451): taken from its executed marker's label\n")

# SubmitEopFlip's deferred post
old_post = "\t\tBc5Gc::Direct::post_on(0, [handle, index, flip_mode, flip_arg, fm448b_seq](bool) { // exp 0448 (tag cs448): behind the graphics pipe only\n"
sub(old_post,
    "\t\tconst bool     dq_inline = Bc5Gc::Direct::dq451_on() && Bc5Gc::Direct::t_ef_completing && Bc5Gc::Direct::t_dq451_proven; // exp 0451 (tag dq451)\n"
    "\t\tconst uint64_t dq_t      = Bc5Gc::Direct::dq451_trace() ? Bc5Gc::SoftCp::now_ns() : 0;                             // exp 0451 (tag dq451)\n"
    "\t\tBc5Gc::Direct::t_dq451_proven = false;\n"
    "\t\tif (dq_inline) Bc5Gc::Direct::g_dq451_inline++;\n"
    "\t\telse Bc5Gc::Direct::g_dq451_ordered++;\n"
    "\t\tauto dq_post = [](int cls, bool now, std::function<void(bool)> fn) { if (now) fn(false); else Bc5Gc::Direct::post_on(cls, std::move(fn)); }; // exp 0451 (tag dq451)\n"
    "\t\tdq_post(0, dq_inline, [handle, index, flip_mode, flip_arg, fm448b_seq, dq_t, dq_inline](bool) { // exp 0448 (tag cs448): behind the graphics pipe only; tag dq451: or at once\n"
    "#ifndef BC5_LEAN // exp 0451 (tag dq451): a late post\n"
    "\t\t\tif (dq_t != 0) {\n"
    "\t\t\t\tconst uint64_t w = Bc5Gc::SoftCp::now_ns() - dq_t;\n"
    "\t\t\t\tif (w >= 250'000'000ull) {\n"
    "\t\t\t\t\tconst uint64_t k = ++Bc5Gc::Direct::g_dq451_late;\n"
    "\t\t\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag dq451): late post #%\" PRIu64 \": buffer %d's flip post started %.1f ms after it was queued (%s; inline %\" PRIu64 \", ordered %\" PRIu64 \")\\n\", k, index,\n"
    "\t\t\t\t\t\t             static_cast<double>(w) / 1e6, dq_inline ? \"inline\" : \"ordered behind the gfx jobs\", Bc5Gc::Direct::g_dq451_inline.load(), Bc5Gc::Direct::g_dq451_ordered.load());\n"
    "\t\t\t\t}\n"
    "\t\t\t}\n"
    "#else\n"
    "\t\t\t(void)dq_t, (void)dq_inline;\n"
    "#endif\n")

open(out, "wb").write(t.encode("utf-8"))
print("dq451h: a proven EOP flip posted at once (BC5_0451_POST_AT_MARKER); late posts traced (BC5_0451_POST_TRACE)")
