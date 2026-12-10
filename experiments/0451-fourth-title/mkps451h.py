# BC5 exp 0451 (tag ps451): u66's post-gap catcher, src/libs/bc5LleAgc.cpp (after mkcf451m.py). Normal build only.
# usage: python3 -I mkps451h.py <bc5LleAgc.cpp> <out>
#
# Why (the top, u66 item 3): if cs451 shows the title rewriting command memory while its job is in flight, the
# title was told too early that the job was done. BC5 tells it through posts (EOP events, label writes) run by the
# completion threads. With the split queues (BC5_0448_CQ_ONE=0) a post goes to the queue of its class or of its
# thread's last fence, so a post can run in another queue than its job's fence, and so before that fence is waited.
#
# ps451, BC5_0451_POST_GAP=1 (off unless set): every fence pushed gets an id; a post takes the id and queue of its
#   thread's last pushed fence (its job). When the post runs, the gap is its time minus the time that fence was
#   retired by its completion thread; a post that runs before its job's fence is retired is EARLY. Counted per
#   queue in buckets (early, same queue / other queue; under 0.1 ms, 1 ms, 10 ms, 10 ms or more; job too old to
#   tell); one line for each of the first 16 early posts and then every power of two (queue, job, how far its own
#   queue is behind); the buckets every 10 s with lz451's summary.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("struct CqItem {\n"
    "\tbool                      fence = false;\n"
    "\tPendingJob                job;\n"
    "\tstd::function<void(bool)> post;\n"
    "};\n",
    "struct CqItem {\n"
    "\tbool                      fence = false;\n"
    "\tPendingJob                job;\n"
    "\tstd::function<void(bool)> post;\n"
    "\tuint64_t                  ps451_id = 0; // exp 0451 (tag ps451): a fence's id, or a post's job's fence id (0 none)\n"
    "\tint                       ps451_q  = -1; // a post: the queue its job's fence went to\n"
    "\tuint64_t                  ps451_n  = 0;  // a post: that job's submit number\n"
    "};\n"
    "#ifndef BC5_LEAN\n"
    "namespace ps451 { // exp 0451 (tag ps451): see mkps451h.py\n"
    "static bool on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_POST_GAP\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ps451): BC5_0451_POST_GAP=%d (each post's gap to its job's fence retirement; posts that run before it counted as early)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static constexpr uint64_t     kRing = 8192;\n"
    "static std::atomic<uint64_t>  g_id {0};\n"
    "static std::atomic<uint64_t>  g_ring_id[kRing], g_ring_t[kRing]; // a fence's id and its retirement time (0 not yet)\n"
    "static thread_local uint64_t  t_id = 0, t_n = 0;\n"
    "static thread_local int       t_q  = -1;\n"
    "static constexpr int          kQ   = 32;\n"
    "// buckets: 0 early same queue, 1 early other queue, 2 <0.1 ms, 3 <1 ms, 4 <10 ms, 5 >=10 ms, 6 job too old, 7 no job\n"
    "static std::atomic<uint64_t>  g_b[kQ][8];\n"
    "static std::atomic<uint64_t>  g_early {0};\n"
    "static std::atomic<uint64_t>  g_retired_n[kQ]; // per queue: the last retired job's submit number\n"
    "static void at_push(CqItem& it, int index) {\n"
    "\tif (!on()) return;\n"
    "\tif (it.fence) {\n"
    "\t\tconst uint64_t id = ++g_id;\n"
    "\t\tg_ring_t[id % kRing].store(0);\n"
    "\t\tg_ring_id[id % kRing].store(id);\n"
    "\t\tit.ps451_id = id, t_id = id, t_q = index, t_n = it.job.n;\n"
    "\t} else\n"
    "\t\tit.ps451_id = t_id, it.ps451_q = t_q, it.ps451_n = t_n;\n"
    "}\n"
    "static void at_retire(const CqItem& it, int index) {\n"
    "\tif (!on() || it.ps451_id == 0) return;\n"
    "\tconst uint64_t s = it.ps451_id % kRing;\n"
    "\tif (g_ring_id[s].load() == it.ps451_id) g_ring_t[s].store(SoftCp::now_ns());\n"
    "\tif (index >= 0 && index < kQ) g_retired_n[index].store(it.job.n);\n"
    "}\n"
    "static void at_post(const CqItem& it, int index) {\n"
    "\tif (!on() || index < 0 || index >= kQ) return;\n"
    "\tint b = 7;\n"
    "\tif (it.ps451_id != 0) {\n"
    "\t\tconst uint64_t s = it.ps451_id % kRing;\n"
    "\t\tconst uint64_t tr = g_ring_t[s].load();\n"
    "\t\tif (g_ring_id[s].load() != it.ps451_id) b = 6;\n"
    "\t\telse if (tr == 0) b = it.ps451_q == index ? 0 : 1;\n"
    "\t\telse {\n"
    "\t\t\tconst uint64_t now = SoftCp::now_ns(), g = now > tr ? now - tr : 0;\n"
    "\t\t\tb = g < 100'000ull ? 2 : g < 1'000'000ull ? 3 : g < 10'000'000ull ? 4 : 5;\n"
    "\t\t}\n"
    "\t}\n"
    "\tg_b[index][b]++;\n"
    "\tif (b > 1) return;\n"
    "\tconst uint64_t k = ++g_early;\n"
    "\tif (k <= 16 || (k & (k - 1)) == 0) {\n"
    "\t\tconst int q = it.ps451_q;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ps451): EARLY post #%\" PRIu64 \" on cq%d: its job #%\" PRIu64 \"'s fence went to cq%d and is not retired yet (cq%d's last retired job #%\" PRIu64 \")\\n\", k, index, it.ps451_n, q, q,\n"
    "\t\t             q >= 0 && q < kQ ? g_retired_n[q].load() : static_cast<uint64_t>(0));\n"
    "\t}\n"
    "}\n"
    "static void summary() {\n"
    "\tif (!on()) return;\n"
    "\tfor (int q = 0; q < kQ; q++) {\n"
    "\t\tuint64_t all = 0;\n"
    "\t\tfor (int b = 0; b < 8; b++) all += g_b[q][b].load();\n"
    "\t\tif (all == 0) continue;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ps451): cq%d posts %\" PRIu64 \": early (its fence on this queue) %\" PRIu64 \", early (on another queue) %\" PRIu64 \"; after the fence <0.1 ms %\" PRIu64 \", <1 ms %\" PRIu64 \", <10 ms %\" PRIu64 \", >=10 ms %\" PRIu64 \"; job too old %\" PRIu64 \", no job %\" PRIu64 \"\\n\",\n"
    "\t\t             q, all, g_b[q][0].load(), g_b[q][1].load(), g_b[q][2].load(), g_b[q][3].load(), g_b[q][4].load(), g_b[q][5].load(), g_b[q][6].load(), g_b[q][7].load());\n"
    "\t}\n"
    "}\n"
    "} // namespace ps451\n"
    "#endif\n")

# the post: before it runs
sub("\t\t\tconst uint64_t t_post = SoftCp::now_ns();\n"
    "\t\t\tSoftCp::t_wait_bound_ns = (index & 1) == 0 ? soft_wait_ns() : 0ull; // experiment 0343; exp 0448 (tag cs448): the game thread's queues\n",
    "#ifndef BC5_LEAN\n"
    "\t\t\tps451::at_post(it, index); // exp 0451 (tag ps451)\n"
    "#endif\n"
    "\t\t\tconst uint64_t t_post = SoftCp::now_ns();\n"
    "\t\t\tSoftCp::t_wait_bound_ns = (index & 1) == 0 ? soft_wait_ns() : 0ull; // experiment 0343; exp 0448 (tag cs448): the game thread's queues\n")

# the fence: retired once its job is done with (also a failed or timed-out one)
sub("\t\t\tg_cq_fences--;\n"
    "\t\t\tg_ic_ring[ic448_idx(j.cs448_ring)]--; // exp 0448 (tag ic448)\n",
    "#ifndef BC5_LEAN\n"
    "\t\t\tps451::at_retire(it, index); // exp 0451 (tag ps451)\n"
    "#endif\n"
    "\t\t\tg_cq_fences--;\n"
    "\t\t\tg_ic_ring[ic448_idx(j.cs448_ring)]--; // exp 0448 (tag ic448)\n")

# the push
sub("\tCq&       cq    = g_cqs[index];\n"
    "\tstd::call_once(cq.started, [index] { std::thread(completion_thread, index).detach(); });\n",
    "\tCq&       cq    = g_cqs[index];\n"
    "#ifndef BC5_LEAN\n"
    "\tps451::at_push(it, index); // exp 0451 (tag ps451)\n"
    "#endif\n"
    "\tstd::call_once(cq.started, [index] { std::thread(completion_thread, index).detach(); });\n")

# a forward declaration for the 10-s line, which comes earlier in the file than CqItem
sub("static std::atomic<uint64_t> g_cf451_n {0}, g_cf451_done_n {0};\n",
    "static std::atomic<uint64_t> g_cf451_n {0}, g_cf451_done_n {0};\n"
    "#ifndef BC5_LEAN\n"
    "namespace ps451 { static void summary(); } // exp 0451 (tag ps451): defined after CqItem\n"
    "#endif\n")

# the 10-s line
sub("\t\t\tif (cf451_done()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451m): labels cleared once the presenter's copy completed (done-time): %\" PRIu64 \"\\n\", g_cf451_done_n.load());\n",
    "\t\t\tif (cf451_done()) std::fprintf(stderr, \"[bc5] exp 0451 (tag cf451m): labels cleared once the presenter's copy completed (done-time): %\" PRIu64 \"\\n\", g_cf451_done_n.load());\n"
    "\t\t\tps451::summary(); // exp 0451 (tag ps451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("ps451h: per post, the gap to its job's fence retirement (BC5_0451_POST_GAP)")
