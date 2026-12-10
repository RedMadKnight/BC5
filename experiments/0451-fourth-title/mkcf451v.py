# BC5 exp 0451 (tag cf451m): u66's video-out part, src/graphics/presentation/videoOut.cpp (after mkwc451v.py).
# usage: python3 -I mkcf451v.py <videoOut.cpp> <out>
#
# FlipQueue::Bc5WaitCompleted(cfg, index) and Bc5VideoOutWaitFlipCompleted(handle, index): return once no request of
# that buffer is Reserved or Recording, i.e. once FlipQueue::Complete has run for each of them. Complete is called by
# VideoOutDriver::CompleteFlip when the presenter's copy of the flip (the GPU work recorded in Prepare) has finished:
# the request is then Ready, waiting only for its vblank. WaitCopied (exp 0070) returns earlier, as soon as the copy
# is recorded (the frame made), before the GPU has done it. Declared inside videoOut.cpp (FlipQueue is this file's
# class), so videoOut.h is unchanged; the unit declares the free function itself (mkcf451m.py).
# Normal build: a wait of 500 ms or more gets one line (counted, every power of two), for the cycle risk of u58-u60.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("\tvoid WaitCopied(VideoOutConfig& cfg, int index);\n",
    "\tvoid WaitCopied(VideoOutConfig& cfg, int index);\n"
    "\tvoid Bc5WaitCompleted(VideoOutConfig& cfg, int index); // exp 0451 (tag cf451m): until the copy's GPU work is done (Complete), see mkcf451v.py\n")

sub("bool FlipQueue::Flip(uint32_t micros) {\n",
    "void FlipQueue::Bc5WaitCompleted(VideoOutConfig& cfg, int index) { // exp 0451 (tag cf451m)\n"
    "\tCommon::LockGuard lock(m_mutex);\n"
    "\tauto open = [this, &cfg, index] {\n"
    "\t\tauto matches = [&cfg, index](const auto& r) {\n"
    "\t\t\treturn r.cfg == &cfg && r.index == index && (r.state == RequestState::Reserved || r.state == RequestState::Recording);\n"
    "\t\t};\n"
    "\t\treturn std::any_of(m_requests.begin(), m_requests.end(), matches) || std::any_of(m_cpu_requests.begin(), m_cpu_requests.end(), matches);\n"
    "\t};\n"
    "#ifndef BC5_LEAN\n"
    "\tstatic std::atomic<uint64_t> long_n {0};\n"
    "\tconst int64_t t0   = wi451::now_ns();\n"
    "\tbool          told = false;\n"
    "\twhile (open()) {\n"
    "\t\tm_done_cond_var.WaitFor(&m_mutex, 100000);\n"
    "\t\tif (told || wi451::now_ns() - t0 < 500'000'000 || !open()) continue;\n"
    "\t\ttold            = true;\n"
    "\t\tconst uint64_t k = ++long_n;\n"
    "\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag cf451m): the done-time clear of buffer %d waits 500 ms or more for the presenter's copy to complete (#%\" PRIu64 \"); %zu GPU-EOP and %zu CPU requests queued\\n\", index, k,\n"
    "\t\t\t             m_requests.size(), m_cpu_requests.size());\n"
    "\t}\n"
    "#else\n"
    "\twhile (open()) {\n"
    "\t\tm_done_cond_var.Wait(&m_mutex);\n"
    "\t}\n"
    "#endif\n"
    "}\n"
    "\n"
    "bool FlipQueue::Flip(uint32_t micros) {\n")

sub("void Bc5VideoOutWaitFlipDone(int handle, int index) {\n",
    "void Bc5VideoOutWaitFlipCompleted(int handle, int index) { // exp 0451 (tag cf451m)\n"
    "\tif (g_video_out_driver != nullptr && IsValidBufferIndex(index) && !IsSpecialBufferIndex(index)) {\n"
    "\t\tif (auto* ctx = DriverState().Get(handle); ctx != nullptr) DriverState().GetFlipQueue().Bc5WaitCompleted(*ctx, index);\n"
    "\t}\n"
    "}\n"
    "\n"
    "void Bc5VideoOutWaitFlipDone(int handle, int index) {\n")

open(out, "wb").write(t.encode("utf-8"))
print("cf451v: FlipQueue::Bc5WaitCompleted and Bc5VideoOutWaitFlipCompleted (the copy's completion)")
