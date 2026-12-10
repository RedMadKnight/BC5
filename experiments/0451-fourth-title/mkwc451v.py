# BC5 exp 0451 (tag wc451): u61's video-out catcher, src/graphics/presentation/videoOut.cpp (after the u57 scripts).
# usage: python3 -I mkwc451v.py <videoOut.cpp> <out>
#
# Why (u60a): bc5-flipdone sat in a futex wait at the stall, most likely in WaitFlipCopied, while flip label 0 stayed
# set and the gfx job waited for it. WaitCopied returns once no request of that buffer is Reserved, or Recording
# with no frame yet. A request leaves those states on the renderer thread: FlipQueue::Prepare reads the guest buffer
# and records the copy in m_presenter.PrepareFrame. If PrepareFrame waits on a Vulkan fence of work queued on the
# gfx ring behind BC5's waiting job, the copy never gets its frame.
#
# wc451, BC5_0451_COPY_WAIT=1 (normal build only; off unless set): WaitCopied waits in 100-ms steps; a wait of 500 ms
#   or more gets one line per call with the buffer, the wait, where the renderer thread is in Prepare (idle,
#   before PrepareFrame, inside PrepareFrame, frame recorded) with its request id and age, m_processing, and every
#   queued request (id, buffer, state, frame made or not); a line when the wait ends. Counted every power of two.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("} // namespace wi451\n#endif\n",
    "} // namespace wi451\n#endif\n"
    "#ifndef BC5_LEAN\n"
    "namespace wc451 { // exp 0451 (tag wc451): see mkwc451v.py\n"
    "static bool on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_COPY_WAIT\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag wc451): BC5_0451_COPY_WAIT=%d (a WaitFlipCopied of 500 ms or more, and where the renderer thread is in Prepare)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "// the renderer thread in FlipQueue::Prepare: 0 not in it, 1 before PrepareFrame, 2 inside PrepareFrame, 3 recorded, not yet stored\n"
    "static std::atomic<int>      stage {0};\n"
    "static std::atomic<uint64_t> stage_id {0}, long_n {0};\n"
    "static std::atomic<int64_t>  stage_ns {0};\n"
    "static void                  set(int s, uint64_t id) { stage_id.store(id), stage_ns.store(wi451::now_ns()), stage.store(s); }\n"
    "} // namespace wc451\n"
    "#endif\n")

# Prepare: the renderer thread's stages
sub("\t\trequest->state = RequestState::Recording;\n\t\tcfg            = request->cfg;\n",
    "\t\trequest->state = RequestState::Recording;\n"
    "#ifndef BC5_LEAN\n"
    "\t\twc451::set(1, request_id); // exp 0451 (tag wc451)\n"
    "#endif\n"
    "\t\tcfg            = request->cfg;\n")
sub("\t\tframe = &m_presenter.PrepareFrame(buffer, source_info);\n",
    "#ifndef BC5_LEAN\n"
    "\t\twc451::set(2, request_id); // exp 0451 (tag wc451)\n"
    "#endif\n"
    "\t\tframe = &m_presenter.PrepareFrame(buffer, source_info);\n"
    "#ifndef BC5_LEAN\n"
    "\t\twc451::set(3, request_id); // exp 0451 (tag wc451)\n"
    "#endif\n")
sub("\tprepared->frame = frame;\n\tm_done_cond_var.SignalAll(); // BC5 (experiment 0070): WaitCopied\n",
    "\tprepared->frame = frame;\n"
    "#ifndef BC5_LEAN\n"
    "\twc451::set(0, request_id); // exp 0451 (tag wc451)\n"
    "#endif\n"
    "\tm_done_cond_var.SignalAll(); // BC5 (experiment 0070): WaitCopied\n")

# WaitCopied
sub("\twhile (uncopied()) {\n\t\tm_done_cond_var.Wait(&m_mutex);\n\t}\n",
    "#ifndef BC5_LEAN // exp 0451 (tag wc451)\n"
    "\tif (wc451::on()) {\n"
    "\t\tconst int64_t t0   = wi451::now_ns();\n"
    "\t\tbool          told = false;\n"
    "\t\tuint64_t      k    = 0;\n"
    "\t\tstatic const char* const kSt[] = {\"reserved (not recorded)\", \"recording\", \"ready\", \"presenting\"};\n"
    "\t\tstatic const char* const kStage[] = {\"not in Prepare\", \"in Prepare, before PrepareFrame\", \"inside PrepareFrame (the copy's recording)\", \"PrepareFrame returned, frame not yet stored\"};\n"
    "\t\twhile (uncopied()) {\n"
    "\t\t\tm_done_cond_var.WaitFor(&m_mutex, 100000);\n"
    "\t\t\tconst int64_t now = wi451::now_ns();\n"
    "\t\t\tif (told || now - t0 < 500'000'000 || !uncopied()) continue;\n"
    "\t\t\ttold = true;\n"
    "\t\t\tk    = ++wc451::long_n;\n"
    "\t\t\tif (k > 16 && (k & (k - 1)) != 0) continue;\n"
    "\t\t\tconst int s = wc451::stage.load();\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag wc451): WaitFlipCopied #%\" PRIu64 \" of buffer %d waits %.1f ms; the renderer thread: %s (request %\" PRIu64 \", %.1f ms ago); processing %d; %zu GPU-EOP and %zu CPU requests:\", k,\n"
    "\t\t\t             index, static_cast<double>(now - t0) / 1e6, s >= 0 && s < 4 ? kStage[s] : \"?\", wc451::stage_id.load(), static_cast<double>(now - wc451::stage_ns.load()) / 1e6, m_processing ? 1 : 0,\n"
    "\t\t\t             m_requests.size(), m_cpu_requests.size());\n"
    "\t\t\tfor (const auto* q: {&m_requests, &m_cpu_requests})\n"
    "\t\t\t\tfor (const auto& r: *q) {\n"
    "\t\t\t\t\tconst unsigned st = static_cast<unsigned>(r.state);\n"
    "\t\t\t\t\tstd::fprintf(stderr, \" [%s %llu buffer %d %s, frame %s]\", q == &m_requests ? \"GPU\" : \"CPU\", static_cast<unsigned long long>(r.id), r.index, st < 4 ? kSt[st] : \"?\", r.frame != nullptr ? \"made\" : \"none\");\n"
    "\t\t\t\t}\n"
    "\t\t\tstd::fprintf(stderr, \"\\n\");\n"
    "\t\t}\n"
    "\t\tif (told && (k <= 16 || (k & (k - 1)) == 0))\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag wc451): WaitFlipCopied #%\" PRIu64 \" of buffer %d returned after %.1f ms\\n\", k, index, static_cast<double>(wi451::now_ns() - t0) / 1e6);\n"
    "\t\treturn;\n"
    "\t}\n"
    "#endif\n"
    "\twhile (uncopied()) {\n\t\tm_done_cond_var.Wait(&m_mutex);\n\t}\n")

open(out, "wb").write(t.encode("utf-8"))
print("wc451v: WaitFlipCopied's long waits and the renderer thread's place in Prepare (BC5_0451_COPY_WAIT)")
