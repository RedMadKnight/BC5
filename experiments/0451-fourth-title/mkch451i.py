# BC5 exp 0451 (tag ch451, c18): the completion queues' heads at a stall. Unit (src/libs/bc5LleAgc.cpp) after mkrp451i.py.
# usage: python3 -I mkch451i.py <bc5LleAgc.cpp after mkrp451i.py> <out>
# Word BC5_0451_CQ_HEADS=1, off in code; normal only (compiled out of lean).
#
# c17t4: the graphics completion queue stopped retiring gfx jobs the kernel had finished; the record did not say what
# the queue's thread was doing ("slow post" is written only when a post returns). With the word, each completion queue
# (and each post runner of rp451) keeps what it has in hand: a job fence (its job, ring, kernel seq; waiting in
# finish() or retiring after it) or a post (since when; running, or inside cs448_catch_up and on which queue's item);
# a soft-CP wait on that thread publishes its label, function, raw reference words, the buffer kind and size.
# Printed (at most 24 times):
# - at every gf451 list (sw451's stall, each devcoredump read, xc451's 4-s line: these need XRING_LOG or DUMP_READ);
# - once per stall when a submit has waited 1 s for a ring slot (ic448's guard).
# Per queue: items, fences, posts, the front item, the item in hand with its age and stage, the kernel's word on a
# job's fence (fence_signaled), the soft-CP wait with the label's value now, the last retired job and its age.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. SoftCp: the per-thread soft-CP wait record
old = "static thread_local const char*     t_cur_kind = \"?\";\n"
sub(old, old +
    "#ifndef BC5_LEAN // exp 0451 (tag ch451, c18): a completion thread's soft-CP wait in hand, for the stall lines\n"
    "struct Ch451W {\n"
    "\tstd::atomic<uint64_t>    a {0}, w4 {0}, w5 {0}, t0 {0};\n"
    "\tstd::atomic<uint32_t>    fn {0}, is64 {0}, n {0};\n"
    "\tstd::atomic<const char*> kind {nullptr};\n"
    "};\n"
    "static Ch451W           g_ch451w[64];\n"
    "static thread_local int t_ch451 = -1; // the completion queue this thread serves (32 + index: that queue's post runner)\n"
    "#endif\n")

# 2. the soft-CP wait publishes itself (only on a thread with t_ch451 set)
old = "\tconst uint64_t deadline = t0 + (t_wait_bound_ns != 0 ? t_wait_bound_ns : 2'000'000'000ull); // experiment 0343\n"
sub(old,
    "#ifndef BC5_LEAN // exp 0451 (tag ch451, c18)\n"
    "\tstruct Ch451Clr {\n"
    "\t\tint k;\n"
    "\t\t~Ch451Clr() {\n"
    "\t\t\tif (k >= 0) g_ch451w[k].t0.store(0);\n"
    "\t\t}\n"
    "\t} ch451_clr {t_ch451};\n"
    "\tif (t_ch451 >= 0) {\n"
    "\t\tCh451W& w = g_ch451w[t_ch451];\n"
    "\t\tw.a = a, w.w4 = p[4], w.w5 = p[5], w.fn = function, w.is64 = is64 ? 1u : 0u, w.kind = t_cur_kind, w.n = t_cur_n;\n"
    "\t\tw.t0 = t0;\n"
    "\t}\n"
    "#endif\n" + old)

# 3. the queue records, before rp451's runner
old = "// exp 0451 (tag rp451, c18): a queue's post runner (see mkrp451i.py). The post's body is the completion thread's.\n"
sub(old,
    "#ifndef BC5_LEAN\n"
    "namespace ch451 { // exp 0451 (tag ch451, c18): see mkch451i.py\n"
    "static bool on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_CQ_HEADS\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ch451): BC5_0451_CQ_HEADS=%d (the completion queues' heads at a stall: in hand, stage, the kernel's word, the soft-CP wait)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "// what: 0 idle, 1 a job fence, 2 a post; stage: 1 waiting in finish(), 2 retiring after finish(), 3 running the post,\n"
    "// 4 the post inside cs448_catch_up (cu_*: the queue and item it waits on; ring -3 a post there, -4 a post on its runner)\n"
    "struct Q {\n"
    "\tstd::atomic<uint64_t>    t {0}, n {0}, seq {0}, ret_n {0}, ret_t {0}, posts {0}, cu_seq {0};\n"
    "\tstd::atomic<int>         what {0}, stage {0}, ring {-9}, cu_q {-1}, cu_ring {-9};\n"
    "\tstd::atomic<const char*> kind {nullptr};\n"
    "};\n"
    "static Q g_q[64];\n"
    "static void take(int k, const CqItem& it) {\n"
    "\tQ& q = g_q[k];\n"
    "\tq.t = SoftCp::now_ns();\n"
    "\tif (it.fence) q.n = it.job.n, q.seq = it.job.seq, q.ring = it.job.cs448_ring, q.kind = it.job.kind, q.stage = 1, q.what = 1;\n"
    "\telse q.n = it.ps451_n, q.seq = 0, q.ring = -9, q.kind = nullptr, q.stage = 3, q.what = 2, q.posts++;\n"
    "}\n"
    "static void stage(int k, int s) { g_q[k].stage = s; }\n"
    "static void retired(int k, uint64_t n) {\n"
    "\tg_q[k].ret_n = n, g_q[k].ret_t = SoftCp::now_ns(), g_q[k].what = 0, g_q[k].stage = 0;\n"
    "}\n"
    "static void idle(int k) { g_q[k].what = 0, g_q[k].stage = 0; }\n"
    "} // namespace ch451\n"
    "#endif\n" + old)

# 4. the runner's hooks
old = "\tRp451& rq = g_rp451[index];\n\tfor (;;) {\n"
sub(old, "#ifndef BC5_LEAN\n\tSoftCp::t_ch451 = 32 + index; // exp 0451 (tag ch451)\n#endif\n" + old)
old = "\t\tconst uint64_t t_post = SoftCp::now_ns();\n\t\tSoftCp::t_wait_bound_ns = (index & 1) == 0 ? soft_wait_ns() : 0ull; // as on the queue\n"
sub(old, "#ifndef BC5_LEAN\n\t\tch451::take(32 + index, it); // exp 0451 (tag ch451)\n#endif\n" + old)
old = "\t\tit.post = nullptr; // the post's captures go before the counts drop (drain() may return at once)\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\tch451::idle(32 + index); // exp 0451 (tag ch451)\n#endif\n")

# 5. the completion thread's hooks
old = "\t::Libs::Bc5Gc::SoftCp::cq451::note(index); // exp 0451 (tag cq451)\n"
sub(old, old + "\tSoftCp::t_ch451 = index; // exp 0451 (tag ch451)\n")
old = "\t\t\tcq.work_seq  = it.fence ? it.job.seq : 0;\n\t\t}\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\tch451::take(index, it); // exp 0451 (tag ch451)\n#endif\n")
old = "\t\t\t\tif (g_dev) r = g_dev->finish(j.seq, j.slot, fence_ns);\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\t\t\tch451::stage(index, 2); // exp 0451 (tag ch451)\n#endif\n")
old = "\t\t\tg_ic_ring[ic448_idx(j.cs448_ring)]--; // exp 0448 (tag ic448)\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\t\tch451::retired(index, j.n); // exp 0451 (tag ch451)\n#endif\n")
old = "\t\t\t\tcontinue; // g_cq_items drops on the runner\n"
sub(old, "#ifndef BC5_LEAN\n\t\t\t\tch451::idle(index); // exp 0451 (tag ch451)\n#endif\n" + old)
old = "\t\t\tcq.work_ring = -2; // exp 0448 (tag cs448b)\n\t\t}\n\t\tg_cq_items--;\n"
sub(old, "\t\t\tcq.work_ring = -2; // exp 0448 (tag cs448b)\n\t\t}\n#ifndef BC5_LEAN\n\t\tch451::idle(index); // exp 0451 (tag ch451)\n#endif\n\t\tg_cq_items--;\n")

# 6. cs448_catch_up: where a post waits
old = "\tif (!cs448_on() || !g_dev) return;\n\tfor (int src = 0; src < 2; src++)\n"
sub(old,
    "\tif (!cs448_on() || !g_dev) return;\n"
    "#ifndef BC5_LEAN // exp 0451 (tag ch451)\n"
    "\tconst int ch_me = SoftCp::t_ch451;\n"
    "\tstruct ChBack {\n"
    "\t\tint k;\n"
    "\t\t~ChBack() {\n"
    "\t\t\tif (k >= 0 && ch451::g_q[k].what.load() == 2) ch451::g_q[k].stage = 3;\n"
    "\t\t}\n"
    "\t} ch_back {ch_me};\n"
    "#endif\n"
    "\tfor (int src = 0; src < 2; src++)\n")
old = "\t\t\t\tif (g_rp451_pending[src + 2 * c].load() > 0) { // exp 0451 (tag rp451): a post on this queue's runner: in hand\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\t\t\t\tif (ch_me >= 0) ch451::g_q[ch_me].stage = 4, ch451::g_q[ch_me].cu_q = src + 2 * c, ch451::g_q[ch_me].cu_ring = -4, ch451::g_q[ch_me].cu_seq = 0; // exp 0451 (tag ch451)\n#endif\n")
old = "\t\t\t\tif (ring >= 0 && !g_dev->fence_signaled(ring, seq)) break; // not finished on the GPU: not this frame's writer\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\t\t\tif (ch_me >= 0) ch451::g_q[ch_me].stage = 4, ch451::g_q[ch_me].cu_q = src + 2 * c, ch451::g_q[ch_me].cu_ring = ring, ch451::g_q[ch_me].cu_seq = seq; // exp 0451 (tag ch451)\n#endif\n")

# 7. the dump, after cs448_catch_up
old = "#ifndef BC5_LEAN\n// exp 0451 (tag wi451): the flips and the completion queues at the record (see mkwi451h.py)\n"
sub(old,
    "#ifndef BC5_LEAN\n"
    "// exp 0451 (tag ch451, c18): the completion queues' heads (see mkch451i.py)\n"
    "static const char* ch451_kw(int ring, uint64_t seq) {\n"
    "\tif (!g_dev || ring < -1 || seq == 0) return \"\";\n"
    "\treturn g_dev->fence_signaled(ring, seq) ? \" [kernel: signaled]\" : \" [kernel: NOT signaled]\";\n"
    "}\n"
    "static void ch451_one(std::string& s, int k, uint64_t now) {\n"
    "\tconst ch451::Q& r = ch451::g_q[k];\n"
    "\tchar           b[640];\n"
    "\tconst int      what = r.what.load();\n"
    "\tconst double   age  = r.t.load() != 0 ? static_cast<double>(now - r.t.load()) / 1e6 : 0.0;\n"
    "\tif (what == 1) {\n"
    "\t\tconst char* kd = r.kind.load();\n"
    "\t\tstd::snprintf(b, sizeof b, \"; in hand: job #%\" PRIu64 \" %s ring %d seq %\" PRIu64 \"%s for %.1f ms, %s\", r.n.load(), kd != nullptr ? kd : \"?\", r.ring.load(), r.seq.load(),\n"
    "\t\t              ch451_kw(r.ring.load(), r.seq.load()), age, r.stage.load() == 1 ? \"waiting in finish()\" : \"retiring after finish()\");\n"
    "\t\ts += b;\n"
    "\t} else if (what == 2) {\n"
    "\t\tstd::snprintf(b, sizeof b, \"; in hand: a post (its job #%\" PRIu64 \") for %.1f ms\", r.n.load(), age);\n"
    "\t\ts += b;\n"
    "\t\tif (r.stage.load() == 4) {\n"
    "\t\t\tconst int cr = r.cu_ring.load();\n"
    "\t\t\tif (cr == -4) std::snprintf(b, sizeof b, \", inside cs448_catch_up: cq%d has a post on its runner\", r.cu_q.load());\n"
    "\t\t\telse if (cr == -3) std::snprintf(b, sizeof b, \", inside cs448_catch_up: cq%d has a post in hand or at its front\", r.cu_q.load());\n"
    "\t\t\telse std::snprintf(b, sizeof b, \", inside cs448_catch_up: cq%d's item ring %d seq %\" PRIu64 \"%s not yet processed\", r.cu_q.load(), cr, r.cu_seq.load(), ch451_kw(cr, r.cu_seq.load()));\n"
    "\t\t\ts += b;\n"
    "\t\t} else s += \", running\";\n"
    "\t} else s += \"; in hand: nothing\";\n"
    "\tconst SoftCp::Ch451W& w = SoftCp::g_ch451w[k];\n"
    "\tconst uint64_t       t0 = w.t0.load();\n"
    "\tif (t0 != 0) {\n"
    "\t\tconst uint64_t a  = w.a.load();\n"
    "\t\tuint64_t       v  = 0;\n"
    "\t\tconst bool     ok = c16_451::rd(a, &v, w.is64.load() != 0 ? 8 : 4);\n"
    "\t\tconst char*    kd = w.kind.load();\n"
    "\t\tstd::snprintf(b, sizeof b, \"; a soft-CP wait for %.1f ms: label 0x%\" PRIx64 \" fn %u%s p4 0x%\" PRIx64 \" p5 0x%\" PRIx64 \" now %s0x%\" PRIx64 \" (in %s %u dwords)\", static_cast<double>(now - t0) / 1e6, a, w.fn.load(),\n"
    "\t\t              w.is64.load() != 0 ? \" (64-bit)\" : \"\", w.w4.load(), w.w5.load(), ok ? \"\" : \"unreadable \", v, kd != nullptr ? kd : \"?\", w.n.load());\n"
    "\t\ts += b;\n"
    "\t}\n"
    "\tif (r.ret_t.load() != 0) {\n"
    "\t\tstd::snprintf(b, sizeof b, \"; the last retired job #%\" PRIu64 \", %.1f ms ago\", r.ret_n.load(), static_cast<double>(now - r.ret_t.load()) / 1e6);\n"
    "\t\ts += b;\n"
    "\t}\n"
    "\tstd::snprintf(b, sizeof b, \"; posts taken %\" PRIu64, r.posts.load());\n"
    "\ts += b;\n"
    "}\n"
    "static void ch451_dump(const char* why) {\n"
    "\tif (!ch451::on()) return;\n"
    "\tstatic std::atomic<int> nd {0};\n"
    "\tif (nd++ >= 24) return;\n"
    "\tconst uint64_t now = SoftCp::now_ns();\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ch451): %s: completion queues (items in all %u; gfx slots in use %u of %u; BC5_0451_POST_RUNNER %d)\\n\", why, g_cq_items.load(), g_ic_ring[0].load(), ic448_pool(-1), rp451_on() ? 1 : 0);\n"
    "\tfor (int k = 0; k < 2 * kCs448Classes; k++) {\n"
    "\t\tCq&      q      = g_cqs[k];\n"
    "\t\tsize_t   items = 0, fences = 0, posts = 0;\n"
    "\t\tint      wr = -2, fr = -9;\n"
    "\t\tuint64_t fs = 0, fn = 0;\n"
    "\t\tbool     fpost = false, locked = false;\n"
    "\t\t{\n"
    "\t\t\tstd::unique_lock lk(q.mutex, std::defer_lock);\n"
    "\t\t\tfor (int i = 0; i < 100 && !lk.try_lock(); i++) std::this_thread::sleep_for(std::chrono::milliseconds(1));\n"
    "\t\t\tif (lk.owns_lock()) {\n"
    "\t\t\t\tlocked = true;\n"
    "\t\t\t\titems  = q.items.size();\n"
    "\t\t\t\tfor (const CqItem& it: q.items) (it.fence ? fences : posts)++;\n"
    "\t\t\t\twr = q.work_ring;\n"
    "\t\t\t\tif (!q.items.empty()) {\n"
    "\t\t\t\t\tconst CqItem& h = q.items.front();\n"
    "\t\t\t\t\tif (h.fence) fr = h.job.cs448_ring, fs = h.job.seq, fn = h.job.n;\n"
    "\t\t\t\t\telse fpost = true;\n"
    "\t\t\t\t}\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\tconst int pend = g_rp451_pending[k].load();\n"
    "\t\tif (locked && items == 0 && wr == -2 && ch451::g_q[k].what.load() == 0 && pend == 0 && ch451::g_q[32 + k].what.load() == 0) continue;\n"
    "\t\tchar        b[320];\n"
    "\t\tstd::string s;\n"
    "\t\tstd::snprintf(b, sizeof b, \"[bc5] exp 0451 (tag ch451):   cq%d (source %d, class %d%s): %s%zu items (%zu job fences, %zu posts)\", k, k % 2, k / 2, k / 2 == 0 ? \", graphics\" : \"\",\n"
    "\t\t              locked ? \"\" : \"(its lock held 100 ms) \", items, fences, posts);\n"
    "\t\ts += b;\n"
    "\t\tif (fpost) s += \"; the front: a post\";\n"
    "\t\telse if (fs != 0) {\n"
    "\t\t\tstd::snprintf(b, sizeof b, \"; the front: job #%\" PRIu64 \" ring %d seq %\" PRIu64 \"%s\", fn, fr, fs, ch451_kw(fr, fs));\n"
    "\t\t\ts += b;\n"
    "\t\t}\n"
    "\t\tch451_one(s, k, now);\n"
    "\t\tstd::fprintf(stderr, \"%s\\n\", s.c_str());\n"
    "\t\tif (pend > 0 || ch451::g_q[32 + k].what.load() != 0) {\n"
    "\t\t\tstd::string s2;\n"
    "\t\t\tstd::snprintf(b, sizeof b, \"[bc5] exp 0451 (tag ch451):     rp%d (cq%d's post runner): %d posts not yet run\", k, k, pend);\n"
    "\t\t\ts2 += b;\n"
    "\t\t\tch451_one(s2, 32 + k, now);\n"
    "\t\t\tstd::fprintf(stderr, \"%s\\n\", s2.c_str());\n"
    "\t\t}\n"
    "\t}\n"
    "\tstd::fflush(stderr);\n"
    "}\n"
    "#endif\n" + old)

# 8. the forward declaration for c16_451, and the call at every gf451 list
old = "namespace c16_451 {\n"
sub(old, "static void ch451_dump(const char* why); // exp 0451 (tag ch451, c18): below, after cs448_catch_up\n" + old)
old = "static void gf_list(const char* why) {\n"
sub(old, old + "\tch451_dump(why); // exp 0451 (tag ch451, c18)\n")

# 9. once per stall: a submit that has waited 1 s for a ring slot
old = "\t\t\twhile (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) std::this_thread::sleep_for(std::chrono::microseconds(50));\n"
sub(old,
    "#ifndef BC5_LEAN // exp 0451 (tag ch451, c18): the completion queues once this submit has waited 1 s for a slot\n"
    "\t\t\t{\n"
    "\t\t\t\tconst uint64_t t_ch = SoftCp::now_ns();\n"
    "\t\t\t\tbool           said = false;\n"
    "\t\t\t\twhile (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) {\n"
    "\t\t\t\t\tstd::this_thread::sleep_for(std::chrono::microseconds(50));\n"
    "\t\t\t\t\tif (!said && SoftCp::now_ns() - t_ch >= 1'000'000'000ull) {\n"
    "\t\t\t\t\t\tsaid = true;\n"
    "\t\t\t\t\t\tchar w[96];\n"
    "\t\t\t\t\t\tstd::snprintf(w, sizeof w, \"a submit has waited 1 s for a slot of ring %d\", ring);\n"
    "\t\t\t\t\t\tch451_dump(w);\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t}\n"
    "\t\t\t}\n"
    "#else\n" + old + "#endif\n")

open(out, "wb").write(t.encode("utf-8"))
print("mkch451i: ok")
