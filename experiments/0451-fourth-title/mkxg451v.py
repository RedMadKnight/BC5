# BC5 exp 0451 (tags xg451, fb451, pc451): u67's video-out part, src/graphics/presentation/videoOut.cpp, after
# dd451/apply_wl451.py (exp 0452's way 1, option C, latch and copied rules) and u66's mkcf451v.py.
# usage: python3 -I mkxg451v.py <videoOut.cpp> <out>
#
# (a) xg451, BC5_0451_COPY_OFF_GFX=1 (wl452::xg451(), mkxg451w.py; lean too): a direct-display flip records no Vulkan
#     work, yet KytyPlus still flushes a (empty) command buffer for its preparation to RADV's graphics queue, i.e. to
#     gfx_0.0.0 behind the title's jobs, and calls FlipQueue::Complete only when that fence signals
#     (graphicsRun.cpp CommandProcessor::Flip/PrepareCpuFlip: DeferPriorityOperation after Flush). So under way 1 the
#     commit (Flip takes only a Ready front) and u66's done-time clear (Bc5WaitCompleted waits while Recording) would
#     still wait for the gfx ring: the u66a cycle again. With the word such a flip is Ready at its Prepare; its later
#     Complete is a no-op (the id is kept in m_xg_early until then). Its buffer is still held by wc452 until the end of
#     its SDMA copy, and Bc5WaitCompleted now waits for that hold too (the done-time clear = copy done, off the ring).
# (b) fb451, Bc5VideoOutWaitFlipCompletedFor: the done-time wait with a bound, for the unit's situation handler
#     (BC5_0451_FLIP_CYCLE_BREAK, mkfb451m.py). Same condition as Bc5WaitCompleted.
# (c) pc451 (normal only): bc5_pc451_vo(FILE*), the presenter's copies not yet complete at BC5's record: each request
#     not yet complete (its path: Vulkan copy, direct display, not recorded) with its age since Prepare, each guest
#     buffer still held for an SDMA copy or KWin (wc452), the committed flips waiting for their latch, the early-ready
#     ids. Monotonic times, so they line up with the backend's gfx jobs (bc5_pc451_gfx, mkfb451b.py).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# the request's Prepare time (pc451) and the class's new members
sub("\t\tint                         wl_buf = -1; // exp 0452 (tag wl452): the wl_buffer of a direct-display flip\n",
    "\t\tint                         wl_buf = -1; // exp 0452 (tag wl452): the wl_buffer of a direct-display flip\n"
    "\t\tint64_t                     pc451_ns = 0; // exp 0451 (tag pc451): when Prepare stored its frame (CLOCK_MONOTONIC)\n")
sub("\tvoid Bc5WaitCompleted(VideoOutConfig& cfg, int index); // exp 0451 (tag cf451m): until the copy's GPU work is done (Complete), see mkcf451v.py\n",
    "\tvoid Bc5WaitCompleted(VideoOutConfig& cfg, int index); // exp 0451 (tag cf451m): until the copy's GPU work is done (Complete), see mkcf451v.py\n"
    "\tbool Bc5WaitCompletedFor(VideoOutConfig& cfg, int index, int64_t ns); // exp 0451 (tag fb451): the same, at most ns; true when done\n"
    "\tvoid Bc5Copies451(FILE* f); // exp 0451 (tag pc451): the copies not yet complete, at the record\n")
sub("\tstd::list<WlHeld>    m_wl_held; // exp 0452 (tag wc452): direct-display flips whose guest buffer may still be read\n",
    "\tstd::list<WlHeld>    m_wl_held; // exp 0452 (tag wc452): direct-display flips whose guest buffer may still be read\n"
    "\tstd::vector<uint64_t> m_xg_early; // exp 0451 (tag xg451): direct-display flips made Ready at Prepare, until their Complete comes\n")

# Prepare: the time, and the early-ready rule after wc452's hold
sub("\tprepared->wl_buf = wl452_buf; // exp 0452 (tag wl452)\n",
    "\tprepared->wl_buf = wl452_buf; // exp 0452 (tag wl452)\n"
    "\tprepared->pc451_ns = Bc5FlipNowNs(); // exp 0451 (tag pc451)\n")
sub("\t\tm_wl_held.push_back({prepared->cfg, prepared->index, request_id});\n\t}\n",
    "\t\tm_wl_held.push_back({prepared->cfg, prepared->index, request_id});\n\t}\n"
    "\tif (frame == kWl452Frame && wl452::xg451() && prepared->state == RequestState::Recording && // exp 0451 (tag xg451): Ready now, see mkxg451v.py\n"
    "\t    std::any_of(m_requests.begin(), m_requests.end(), [request_id](const auto& q) { return q.id == request_id; })) {\n"
    "\t\tprepared->state = RequestState::Ready;\n"
    "\t\tm_xg_early.push_back(request_id);\n"
    "\t\tm_submit_cond_var.Signal();\n"
    "\t}\n")

# Complete: the deferred call of an early-ready flip is a no-op
sub("\tm_mutex.Lock();\n"
    "\tauto request = std::find_if(m_requests.begin(), m_requests.end(),\n"
    "\t                            [request_id](const auto& r) { return r.id == request_id; });\n"
    "\tif (request != m_requests.end()) {\n"
    "\t\tif (request->state != RequestState::Recording || request->frame == nullptr) {\n",
    "\tm_mutex.Lock();\n"
    "\tif (const auto xg = std::find(m_xg_early.begin(), m_xg_early.end(), request_id); xg != m_xg_early.end()) { // exp 0451 (tag xg451)\n"
    "\t\tm_xg_early.erase(xg); // made Ready at its Prepare: its Vulkan fence is not its completion\n"
    "\t\tm_mutex.Unlock();\n"
    "\t\treturn;\n"
    "\t}\n"
    "\tauto request = std::find_if(m_requests.begin(), m_requests.end(),\n"
    "\t                            [request_id](const auto& r) { return r.id == request_id; });\n"
    "\tif (request != m_requests.end()) {\n"
    "\t\tif (request->state != RequestState::Recording || request->frame == nullptr) {\n")

# Bc5WaitCompleted (u66): the done-time clear also waits for wc452's hold (the SDMA copy's end)
sub("\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) || std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches);\n"
    "\t};\n#ifndef BC5_LEAN\n\tstatic std::atomic<uint64_t> long_n {0};\n",
    "\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) || std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches) ||\n"
    "\t\t       std::any_of(m_wl_held.begin(), m_wl_held.end(), [&cfg, index](const auto& h) { return h.cfg == &cfg && h.index == index; }); // exp 0451 (tag xg451): wc452's hold\n"
    "\t};\n#ifndef BC5_LEAN\n\tstatic std::atomic<uint64_t> long_n {0};\n")

# the bounded wait (fb451)
sub("void FlipQueue::Bc5WaitCompleted(VideoOutConfig& cfg, int index) { // exp 0451 (tag cf451m)\n",
    "bool FlipQueue::Bc5WaitCompletedFor(VideoOutConfig& cfg, int index, int64_t ns) { // exp 0451 (tag fb451): see mkxg451v.py\n"
    "\tCommon::LockGuard lock(m_mutex);\n"
    "\tauto open = [this, &cfg, index] {\n"
    "\t\tauto matches = [&cfg, index](const auto& r) {\n"
    "\t\t\treturn r.cfg == &cfg && r.index == index && (r.state == RequestState::Reserved || r.state == RequestState::Recording);\n"
    "\t\t};\n"
    "\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) || std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches) ||\n"
    "\t\t       std::any_of(m_wl_held.begin(), m_wl_held.end(), [&cfg, index](const auto& h) { return h.cfg == &cfg && h.index == index; });\n"
    "\t};\n"
    "\tconst int64_t until = Bc5FlipNowNs() + ns;\n"
    "\twhile (open()) {\n"
    "\t\tconst int64_t left = until - Bc5FlipNowNs();\n"
    "\t\tif (left <= 0) return false;\n"
    "\t\tm_done_cond_var.WaitFor(&m_mutex, static_cast<uint32_t>(std::max<int64_t>(1, std::min<int64_t>(left / 1000, 1000000))));\n"
    "\t}\n"
    "\treturn true;\n"
    "}\n"
    "\n"
    "void FlipQueue::Bc5WaitCompleted(VideoOutConfig& cfg, int index) { // exp 0451 (tag cf451m)\n")
sub("void Bc5VideoOutWaitFlipCompleted(int handle, int index) { // exp 0451 (tag cf451m)\n",
    "bool Bc5VideoOutWaitFlipCompletedFor(int handle, int index, int64_t ns) { // exp 0451 (tag fb451): true when done (or nothing to wait for)\n"
    "\tif (g_video_out_driver != nullptr && IsValidBufferIndex(index) && !IsSpecialBufferIndex(index)) {\n"
    "\t\tif (auto* ctx = DriverState().Get(handle); ctx != nullptr) return DriverState().GetFlipQueue().Bc5WaitCompletedFor(*ctx, index, ns);\n"
    "\t}\n"
    "\treturn true;\n"
    "}\n"
    "\n"
    "void Bc5VideoOutWaitFlipCompleted(int handle, int index) { // exp 0451 (tag cf451m)\n")

# pc451: the copies not yet complete, at the record (normal only, next to wi451's queue dump)
sub("extern \"C\" void bc5_wi451_vo(FILE* f) { // exp 0451 (tag wi451)\n"
    "\tif (f == nullptr || g_video_out_driver == nullptr) return;\n"
    "\tDriverState().GetFlipQueue().Bc5Dump451(f);\n"
    "}\n",
    "extern \"C\" void bc5_wi451_vo(FILE* f) { // exp 0451 (tag wi451)\n"
    "\tif (f == nullptr || g_video_out_driver == nullptr) return;\n"
    "\tDriverState().GetFlipQueue().Bc5Dump451(f);\n"
    "}\n"
    "void FlipQueue::Bc5Copies451(FILE* f) { // exp 0451 (tag pc451): see mkxg451v.py\n"
    "\tconst int64_t now = Bc5FlipNowNs();\n"
    "\tbool          locked = false;\n"
    "\tfor (int i = 0; i < 1000 && !locked; i++) {\n"
    "\t\tlocked = m_mutex.TryLock();\n"
    "\t\tif (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));\n"
    "\t}\n"
    "\tstd::fprintf(f, \"=== pc451: the presenter's flips not yet complete at the record (monotonic now %lld ns; BC5's gfx jobs follow, same clock)\\n\", static_cast<long long>(now));\n"
    "\tif (!locked) {\n"
    "\t\tstd::fprintf(f, \"pc451: the flip queue's lock not free in 1 s: not read\\n\");\n"
    "\t\treturn;\n"
    "\t}\n"
    "\tstatic const char* const kSt[] = {\"reserved (not recorded)\", \"recording (its Vulkan fence not signalled: Complete not run)\", \"ready (complete, not yet committed or presented)\", \"presenting\"};\n"
    "\tsize_t open_n = 0;\n"
    "\tfor (const auto* q: {&m_requests, &m_cpu_requests, &m_cancelled_requests})\n"
    "\t\tfor (const auto& r: *q) {\n"
    "\t\t\tconst unsigned s    = static_cast<unsigned>(r.state);\n"
    "\t\t\tconst char*    path = r.frame == nullptr ? \"no frame yet\" : r.frame == kWl452Frame ? \"direct display (no Vulkan work)\" : \"Vulkan copy on the graphics queue\";\n"
    "\t\t\tif (r.state == RequestState::Reserved || r.state == RequestState::Recording) open_n++;\n"
    "\t\t\tstd::fprintf(f, \"pc451: %s request %llu buffer %d: %s; %s; prepared %s%.1f ms ago (at %lld)%s\\n\", q == &m_requests ? \"GPU-EOP\" : q == &m_cpu_requests ? \"CPU\" : \"cancelled\",\n"
    "\t\t\t             static_cast<unsigned long long>(r.id), r.index, s < 4 ? kSt[s] : \"?\", path, r.pc451_ns == 0 ? \"(not yet) \" : \"\",\n"
    "\t\t\t             r.pc451_ns == 0 ? 0.0 : static_cast<double>(now - r.pc451_ns) / 1e6, static_cast<long long>(r.pc451_ns),\n"
    "\t\t\t             std::find(m_xg_early.begin(), m_xg_early.end(), r.id) != m_xg_early.end() ? \"; ready at Prepare (xg451), its Vulkan fence still due\" : \"\");\n"
    "\t\t}\n"
    "\tfor (const auto& h: m_wl_held)\n"
    "\t\tstd::fprintf(f, \"pc451: held guest buffer %d for flip %llu: its SDMA copy has not ended, or KWin has not released it (wc452)\\n\", h.index, static_cast<unsigned long long>(h.id));\n"
    "\tstd::fprintf(f, \"pc451: %zu requests not complete; %zu guest buffers held (wc452); %zu committed flips waiting for their latch (wl452l); %zu early-ready flips whose Vulkan fence is still due (xg451)\\n\",\n"
    "\t             open_n, m_wl_held.size(), m_wl_inflight.size(), m_xg_early.size());\n"
    "\tm_mutex.Unlock();\n"
    "}\n"
    "extern \"C\" void bc5_pc451_vo(FILE* f) { // exp 0451 (tag pc451)\n"
    "\tif (f == nullptr || g_video_out_driver == nullptr) return;\n"
    "\tDriverState().GetFlipQueue().Bc5Copies451(f);\n"
    "}\n")

open(out, "wb").write(t.encode("utf-8"))
print("xg451v: early-ready direct-display flips (xg451), Bc5WaitCompleted waits for wc452's hold, the bounded wait (fb451), the copies at the record (pc451)")
