# BC5 exp 0451 (tags ef451, fq451): u57's host part, src/libs/bc5LleAgc.cpp (after mklg451h.py).
# usage: python3 -I mkef451h.py <bc5LleAgc.cpp> <out>
#
# ef439's EOP flips today: the title's flip call opens a request (g_ef_reqs). A submit's scan (ef_scan) matches it
# when that submit carries the marker; matched requests at the front move to a thread-local due list (t_ef_due). The
# flip is done (posted to VideoOut; the label cleared after the copy) only on a game thread: at its next submit
# (ef_run_due), or in a CPU flip-label wait (ec451, el451, fm448). The 1-s fallback (ef_timeouts) also runs only
# there. u55/u56: the title fed its frames through a REWIND chain, and its last flip call had no submit after it. In
# place, the GPU (not the CPU) does the flip-label wait. So nothing completes a flip whose marker the GPU has
# already written, and the title's PFP waits on that label forever (F956).
#
# ef451, BC5_0451_EOP_FLIP_FENCE=1 (off in code; the candidate fix): a thread of its own (bc5-ef451) completes
# the front request when its marker has executed. The marker is a RELEASE_MEM to the buffer's label, and its
# execution shows as the label set (not 0). That counts only while no queued post of that buffer explains the label
# (g_ep448_queued). Call order is kept: only the front request is ever completed. Requests are no longer moved to a
# thread-local list (ef_take_front and ef_timeouts do nothing). The 1-s fallback is kept, in this thread. The marker
# may lie in a submit, an in-place piece or a REWIND continuation: the label is the GPU's own write, wherever it ran.
# The console's display engine completes the flip with no later CPU submit.
#
# fq451, BC5_0451_FLIP_STATE=1 (a catcher, not in lean): the same thread prints the flip state when the front
# request has been open 2 s or more, at most 8 times, 2 s apart. It prints:
#   - the open requests;
#   - each registered thread's due-list size;
#   - per buffer 0-3: the label, pending, queued posts, marked, marker writes, clears and early markers;
#   - the last label writes the soft CP made.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("// under g_ef_mu: the matched requests at the front go to this thread's due list, in call order\nstatic void ef_take_front() {\n",
    "static bool ef451_fix(); // exp 0451 (tag ef451): BC5_0451_EOP_FLIP_FENCE, defined below\n"
    "static void ef451_register(); // exp 0451 (tag fq451): this thread's due list, for the catcher\n"
    "// under g_ef_mu: the matched requests at the front go to this thread's due list, in call order\nstatic void ef_take_front() {\n"
    "\tif (ef451_fix()) return; // exp 0451 (tag ef451): bc5-ef451 completes the front request at its executed marker\n")
sub("static void ef_timeouts() {\n",
    "static void ef_timeouts() {\n"
    "\tif (ef451_fix()) return; // exp 0451 (tag ef451): the 1-s fallback runs in bc5-ef451\n")
sub("static void ef_scan(const uint32_t* ib, uint32_t n) {\n\tif (!ef_on() || !g_dev) return;\n",
    "static void ef_scan(const uint32_t* ib, uint32_t n) {\n\tif (!ef_on() || !g_dev) return;\n\tef451_register(); // exp 0451 (tag fq451)\n")

sub("static void fh448_flips(const uint32_t* head, uint32_t n) {",
    "// exp 0451 (tags ef451, fq451): see mkef451h.py\n"
    "static bool ef451_fix() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_EOP_FLIP_FENCE\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ef451): BC5_0451_EOP_FLIP_FENCE=%d (an EOP flip completes when the GPU has written its marker, in bc5-ef451; not on the thread's next submit)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "#ifndef BC5_LEAN\n"
    "static bool fq451_on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_FLIP_STATE\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fq451): BC5_0451_FLIP_STATE=%d (the flip state when an EOP flip request has been open 2 s)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "struct Fq451Due { const std::vector<EfReq>* due; char name[16]; };\n"
    "static std::mutex            g_fq451_mu;\n"
    "static std::vector<Fq451Due> g_fq451_dues;\n"
    "#endif\n"
    "static void ef451_register() {\n"
    "#ifndef BC5_LEAN\n"
    "\tstatic thread_local bool reg = false;\n"
    "\tif (reg || !fq451_on()) return;\n"
    "\treg = true;\n"
    "\tFq451Due d {&t_ef_due, {}};\n"
    "\tpthread_getname_np(pthread_self(), d.name, sizeof d.name);\n"
    "\tstd::lock_guard lk(g_fq451_mu);\n"
    "\tg_fq451_dues.push_back(d);\n"
    "#endif\n"
    "}\n"
    "static std::atomic<uint64_t> g_ef451_done {0}, g_ef451_fallback {0};\n"
    "#ifndef BC5_LEAN\n"
    "static void fq451_dump(uint64_t n_dump) {\n"
    "\tconst uint64_t now = SoftCp::now_ns();\n"
    "\tconst uint64_t l0  = reinterpret_cast<uint64_t>(g_labels);\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fq451): flip state #%\" PRIu64 \" (labels at 0x%\" PRIx64 \"; ef451 completed %\" PRIu64 \", by the 1-s fallback %\" PRIu64 \")\\n\", n_dump, l0,\n"
    "\t             g_ef451_done.load(), g_ef451_fallback.load());\n"
    "\t{\n"
    "\t\tstd::lock_guard lk(g_ef_mu);\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fq451):   open requests %zu (call order):\", g_ef_reqs.size());\n"
    "\t\tsize_t k = 0;\n"
    "\t\tfor (const EfReq& r: g_ef_reqs) {\n"
    "\t\t\tif (k++ >= 16) { std::fprintf(stderr, \" ...\"); break; }\n"
    "\t\t\tstd::fprintf(stderr, \" [buffer %d %s%s %.1f ms, label at the call 0x%\" PRIx64 \", pending at the call %d]\", r.i, r.matched ? \"matched\" : \"open\", r.before ? \" before-call\" : \"\",\n"
    "\t\t\t             static_cast<double>(now - r.t_call) / 1e6, r.lv, r.pc);\n"
    "\t\t}\n"
    "\t\tstd::fprintf(stderr, \"\\n[bc5] exp 0451 (tag fq451):   early markers (0-7):\");\n"
    "\t\tfor (int b = 0; b < 8; b++) std::fprintf(stderr, \" %d\", g_ef_early[b]);\n"
    "\t\tstd::fprintf(stderr, \"\\n\");\n"
    "\t}\n"
    "\t{\n"
    "\t\tstd::lock_guard lk(g_fq451_mu);\n"
    "\t\tfor (const Fq451Due& d: g_fq451_dues) std::fprintf(stderr, \"[bc5] exp 0451 (tag fq451):   due list of %s: %zu requests\\n\", d.name, d.due->size());\n"
    "\t}\n"
    "\tfor (int b = 0; b < 4; b++)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fq451):   buffer %d: label 0x%\" PRIx64 \", pending %d, queued posts %d, marked %d, marker writes %\" PRIu64 \", clears %\" PRIu64 \", label proofs %\" PRIu64 \"\\n\", b,\n"
    "\t\t             static_cast<uint64_t>(*reinterpret_cast<const volatile uint64_t*>(l0 + 8u * static_cast<uint64_t>(b))), g_flip_pending[b].load(), g_ep448_queued[b].load(), g_ef_marked[b].load(),\n"
    "\t\t             g_fs448_set[b].load(), g_fs448_clr[b].load(), g_el451_adj[b].load());\n"
    "\t{\n"
    "\t\tconst uint64_t n_w   = SoftCp::g_cw107_n.load();\n"
    "\t\tconst uint64_t first = n_w > 1024 ? n_w - 1024 : 0;\n"
    "\t\tconst uint64_t t_now = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count());\n"
    "\t\tuint32_t       shown = 0;\n"
    "\t\tfor (uint64_t k = n_w; k > first && shown < 8; k--) {\n"
    "\t\t\tconst SoftCp::Cw107& e = SoftCp::g_cw107[(k - 1) & 1023u];\n"
    "\t\t\tif (e.addr < l0 || e.addr >= l0 + kLabelsBytes) continue;\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fq451):   soft-CP label write %.3f ms ago: buffer %d <- 0x%\" PRIx64 \" by %.12s\\n\", static_cast<double>(t_now - e.t) / 1e6, static_cast<int>((e.addr - l0) / 8u), e.value, e.thr);\n"
    "\t\t\tshown++;\n"
    "\t\t}\n"
    "\t\tif (shown == 0) std::fprintf(stderr, \"[bc5] exp 0451 (tag fq451):   no soft-CP label write in the last 1024 writes (the GPU writes the markers in place)\\n\");\n"
    "\t}\n"
    "}\n"
    "#endif\n"
    "static void ef451_loop() {\n"
    "\tpthread_setname_np(pthread_self(), \"bc5-ef451\");\n"
    "#ifndef BC5_LEAN\n"
    "\tuint64_t last_dump = 0, n_dump = 0;\n"
    "#endif\n"
    "\tfor (;;) {\n"
    "\t\tif (g_pl_exit.load()) return;\n"
    "\t\tif (ef451_fix()) {\n"
    "\t\t\tfor (;;) {\n"
    "\t\t\t\tEfReq r;\n"
    "\t\t\t\tbool  go = false, fb = false;\n"
    "\t\t\t\t{\n"
    "\t\t\t\t\tstd::lock_guard lk(g_ef_mu);\n"
    "\t\t\t\t\tif (g_ef_reqs.empty()) break;\n"
    "\t\t\t\t\tr = g_ef_reqs.front();\n"
    "\t\t\t\t\tif (r.i >= 0 && r.i < 64) {\n"
    "\t\t\t\t\t\tconst uint64_t lv = *reinterpret_cast<const volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(r.i));\n"
    "\t\t\t\t\t\tif (lv != 0 && g_ep448_queued[r.i].load() <= 0) go = true; // the marker has executed: the GPU's own write\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t\tif (!go && SoftCp::now_ns() - r.t_call >= 1'000'000'000ull) go = fb = true; // ef439's fallback, kept\n"
    "\t\t\t\t\tif (go) g_ef_reqs.pop_front();\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (!go) break;\n"
    "\t\t\t\tif (!r.before && r.i >= 0 && r.i < 64) g_ef_marked[r.i]++; // exp 0439 (tag ew3439)\n"
    "\t\t\t\tif (fb) g_ef451_fallback++;\n"
    "\t\t\t\tconst uint64_t k = ++g_ef451_done;\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\t{\n"
    "\t\t\t\t\tstd::lock_guard lk(g_ef_mu);\n"
    "\t\t\t\t\tef_hist(r.t_call);\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (k <= 8 || (k & (k - 1)) == 0)\n"
    "\t\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ef451): %\" PRIu64 \" EOP flips completed at their executed marker (this one: buffer %d, %.2f ms after the call%s; by the 1-s fallback %\" PRIu64 \")\\n\", k, r.i,\n"
    "\t\t\t\t\t             static_cast<double>(SoftCp::now_ns() - r.t_call) / 1e6, fb ? \", the fallback\" : \"\", g_ef451_fallback.load());\n"
    "#else\n"
    "\t\t\t\t(void)k;\n"
    "#endif\n"
    "\t\t\t\tt_ef_completing = true;\n"
    "\t\t\t\tif (g_ef_complete != nullptr) g_ef_complete(r.h, r.i, r.m, r.a);\n"
    "\t\t\t\tt_ef_completing = false;\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "#ifndef BC5_LEAN\n"
    "\t\tif (fq451_on() && n_dump < 8) {\n"
    "\t\t\tuint64_t age = 0;\n"
    "\t\t\t{\n"
    "\t\t\t\tstd::lock_guard lk(g_ef_mu);\n"
    "\t\t\t\tif (!g_ef_reqs.empty()) age = SoftCp::now_ns() - g_ef_reqs.front().t_call;\n"
    "\t\t\t}\n"
    "\t\t\tconst uint64_t now = SoftCp::now_ns();\n"
    "\t\t\tif (age >= 2'000'000'000ull && now - last_dump >= 2'000'000'000ull) {\n"
    "\t\t\t\tlast_dump = now;\n"
    "\t\t\t\tfq451_dump(++n_dump);\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "#endif\n"
    "\t\tstd::this_thread::sleep_for(std::chrono::microseconds(250));\n"
    "\t}\n"
    "}\n"
    "static void ef451_start() {\n"
    "\tstatic std::once_flag once;\n"
    "#ifndef BC5_LEAN\n"
    "\tconst bool want = ef451_fix() || fq451_on();\n"
    "#else\n"
    "\tconst bool want = ef451_fix();\n"
    "#endif\n"
    "\tif (want) std::call_once(once, [] { std::thread(ef451_loop).detach(); });\n"
    "}\n"
    "static void fh448_flips(const uint32_t* head, uint32_t n) {")

sub("\tg_ef_complete = complete;\n",
    "\tg_ef_complete = complete;\n\tef451_start(); // exp 0451 (tags ef451, fq451)\n\tef451_register(); // exp 0451 (tag fq451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("ef451h: EOP flips completed at their executed marker (BC5_0451_EOP_FLIP_FENCE=1); fq451 flip state (BC5_0451_FLIP_STATE=1)")
