# BC5 exp 0451 (tag rp451, c18): a completion queue's posts run on a runner thread of their own, so that the fences queued
# behind a post are retired when the kernel has finished their jobs. Unit (src/libs/bc5LleAgc.cpp) after mkxc451i.py.
# usage: python3 -I mkrp451i.py <bc5LleAgc.cpp after mkxc451i.py> <out>
# Word BC5_0451_POST_RUNNER=1, off in code; normal and lean (a fix; its start line is normal only).
#
# Why (c17t4): the kernel had finished all 32 gfx jobs in flight (gf451, amdgpu_fence_info: gfx signaled = emitted), but
# the graphics completion queue had retired none of them since #8322: an item ahead of #8322 on that queue did not
# return. The backend frees a ring slot only in finish() on that queue (slot_seq = 0), so the ring's 32 slots stayed
# held, the title's next gfx submit waited in ic448's slot guard (from about 153.7 s), and the frame label the compute
# heads waited for (0xc5e, by the next frame's gfx job) was never written: compute timeout at 164 s.
# Items on a queue run in order on one thread; a post (a replay with soft-CP waits, a flip post whose cs448_catch_up
# waits for the compute queues' posts, ...) can hold that thread for long, and every fence behind it waits.
# On the console a job's completion never waits for host work queued ahead of it, and the title's next submit never
# depends on a host callback. With the word each queue hands its posts, in order, to its runner (bc5-rpN) and goes on:
# - a post still starts only after every fence queued ahead of it was retired (the queue hands it over in order);
# - posts keep their order and their `failed` word (the queue's, at the hand-over);
# - drain() still waits for them (g_cq_items drops when the post has run);
# - a post on a runner counts as a post in hand for cs448_catch_up and ex448c_host_work, as before;
# - the soft-CP wait bound is the queue's (8 ms on even queues, the 2-s deadline on odd ones), as before.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. the word and the per-queue count of posts on a runner, next to the queues
old = "static Cq                    g_cqs[2 * kCs448Classes]; // exp 0448 (tag cs448): [source + 2 * class], class 0 graphics, 1 + ring a compute ring\n"
sub(old, old +
    "static std::atomic<int>      g_rp451_pending[2 * kCs448Classes] = {}; // exp 0451 (tag rp451, c18): posts handed to a queue's runner, not yet run\n"
    "static bool rp451_on() { // exp 0451 (tag rp451, c18): see mkrp451i.py\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_POST_RUNNER\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag rp451): BC5_0451_POST_RUNNER=%d (each completion queue runs its posts on a runner thread, in order; the fences behind a post are retired when the kernel finished them)\\n\", b ? 1 : 0);\n"
    "#endif\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n")

# 2. ex448c: a post on a runner is host work that can still run
old = "static bool ex448c_host_work() {\n"
sub(old, old + "\tfor (const auto& p: g_rp451_pending) // exp 0451 (tag rp451): a post on a runner\n\t\tif (p.load() > 0) return true;\n")

# 3. cs448_catch_up: a post on the queue's runner is a post in hand (waited for, as before)
old = "\t\t\t\tif (g_pl_exit.load() || !g_dev || g_dev->wedged()) return;\n"
sub(old, old +
    "\t\t\t\tif (g_rp451_pending[src + 2 * c].load() > 0) { // exp 0451 (tag rp451): a post on this queue's runner: in hand\n"
    "\t\t\t\t\tstd::this_thread::sleep_for(std::chrono::microseconds(50));\n"
    "\t\t\t\t\tcontinue;\n"
    "\t\t\t\t}\n")

# 4. the runner, before the completion thread
old = "static void completion_thread(int index) {\n"
sub(old,
    "// exp 0451 (tag rp451, c18): a queue's post runner (see mkrp451i.py). The post's body is the completion thread's.\n"
    "struct Rp451 {\n"
    "\tstd::mutex                             mu;\n"
    "\tstd::condition_variable                cv;\n"
    "\tstd::deque<std::pair<CqItem, bool>>    q; // the post and the queue's `failed` at the hand-over\n"
    "\tstd::once_flag                         started;\n"
    "};\n"
    "static Rp451 g_rp451[2 * kCs448Classes];\n"
    "static void rp451_run(int index) {\n"
    "\t{\n"
    "\t\tchar name[16];\n"
    "\t\tstd::snprintf(name, sizeof(name), \"bc5-rp%d\", index);\n"
    "\t\tpthread_setname_np(pthread_self(), name);\n"
    "\t}\n"
    "\tRp451& rq = g_rp451[index];\n"
    "\tfor (;;) {\n"
    "\t\tstd::pair<CqItem, bool> w;\n"
    "\t\t{\n"
    "\t\t\tstd::unique_lock lk(rq.mu);\n"
    "\t\t\trq.cv.wait(lk, [&rq] { return !rq.q.empty(); });\n"
    "\t\t\tw = std::move(rq.q.front());\n"
    "\t\t\trq.q.pop_front();\n"
    "\t\t}\n"
    "\t\tCqItem&    it     = w.first;\n"
    "\t\tconst bool failed = w.second;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tps451::at_post(it, index); // exp 0451 (tag ps451)\n"
    "#endif\n"
    "\t\tconst uint64_t t_post = SoftCp::now_ns();\n"
    "\t\tSoftCp::t_wait_bound_ns = (index & 1) == 0 ? soft_wait_ns() : 0ull; // as on the queue\n"
    "\t\tit.post(failed);\n"
    "\t\tSoftCp::t_wait_bound_ns = 0;\n"
    "\t\tconst double post_ms = static_cast<double>(SoftCp::now_ns() - t_post) / 1e6;\n"
    "\t\tif (index == 0) frame_profile_post(post_ms);\n"
    "\t\tif (post_ms >= 100.0) {\n"
    "\t\t\tstatic std::atomic<uint32_t> n_slow {0};\n"
    "\t\t\tif (n_slow++ < 1000) journal(\"slow post (runner): t %.3f s rp%d %.1f ms; last replayed %s %u dwords at %p; soft-cp polls so far %\" PRIu64 \" (%.1f ms), timed out %\" PRIu64 \"\\n\",\n"
    "\t\t\t                             timing_now(), index, post_ms, SoftCp::t_cur_kind, SoftCp::t_cur_n, static_cast<const void*>(SoftCp::t_cur_buf),\n"
    "\t\t\t                             SoftCp::g_soft_polls.load(), static_cast<double>(SoftCp::g_soft_poll_ns.load()) / 1e6, SoftCp::g_soft_timeouts.load());\n"
    "\t\t}\n"
    "\t\tit.post = nullptr; // the post's captures go before the counts drop (drain() may return at once)\n"
    "\t\tg_rp451_pending[index]--;\n"
    "\t\tg_cq_items--;\n"
    "\t}\n"
    "}\n"
    "static void rp451_hand(int index, CqItem&& it, bool failed) {\n"
    "\tRp451& rq = g_rp451[index];\n"
    "\tstd::call_once(rq.started, [index] { std::thread(rp451_run, index).detach(); });\n"
    "\tg_rp451_pending[index]++; // before the queue lets go of it: cs448_catch_up sees a post in hand all along\n"
    "\t{\n"
    "\t\tstd::lock_guard lk(rq.mu);\n"
    "\t\trq.q.emplace_back(std::move(it), failed);\n"
    "\t}\n"
    "\trq.cv.notify_one();\n"
    "}\n" + old)

# 5. the queue hands its post over and goes on
old = "\t\t} else {\n#ifndef BC5_LEAN\n\t\t\tps451::at_post(it, index); // exp 0451 (tag ps451)\n#endif\n"
sub(old,
    "\t\t} else {\n"
    "\t\t\tif (rp451_on()) { // exp 0451 (tag rp451, c18): the post to the runner; the fences behind it go on\n"
    "\t\t\t\trp451_hand(index, std::move(it), failed);\n"
    "\t\t\t\tfailed = false;\n"
    "\t\t\t\t{\n"
    "\t\t\t\t\tstd::lock_guard lk(cq.mutex);\n"
    "\t\t\t\t\tcq.work_ring = -2;\n"
    "\t\t\t\t}\n"
    "\t\t\t\tcontinue; // g_cq_items drops on the runner\n"
    "\t\t\t}\n"
    "#ifndef BC5_LEAN\n\t\t\tps451::at_post(it, index); // exp 0451 (tag ps451)\n#endif\n")

open(out, "wb").write(t.encode("utf-8"))
print("mkrp451i: ok")
