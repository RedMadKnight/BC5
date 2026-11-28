#!/usr/bin/env python3
# BC5 exp 0439 (tag vo439, 11-25 night, the top session's OK): where the flip chain stops between the title's flip and the
# screen. Normal build only (every counter under #ifndef BC5_LEAN); nothing changes behaviour.
# KytyPlus VideoOut (videoOut.cpp), cumulative, printed to stderr (the play log) every 10 s by the presenter's Flip():
#   - VideoOutSubmitFlip calls, refused (any error) and refused because the 16-slot queue was full;
#   - FlipQueue::Prepare (the presenter's copy recorded) and Complete (the copy done);
#   - Flip(): not due yet (IsFlipDueLocked false), presented (flip_status.count++ and the flip event, one point), with the
#     last count and flipArg;
#   - VideoOutGetFlipStatus calls.
# BC5 (bc5LleAgc.cpp): FLIP_DEFER's post ignored VideoOutSubmitFlip's result; a refused deferred flip is now journalled
# (the first 8, then every 1,024th), with its buffer and code.
# Usage: python3 mkvo439.py <d2/new>   (videoOut.cpp and bc5LleAgc.cpp in it)
import os
import sys

D = sys.argv[1]


def load(name):
    p = os.path.join(D, name)
    s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    assert '(tag vo439)' not in s, name
    return p, s.replace('\r\n', '\n'), '\r\n' in s


def save(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))


def rep(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a))
    return s.replace(a, b)


p, s, crlf = load('videoOut.cpp')
BLOCK = r'''#ifndef BC5_LEAN
namespace vo439 { // exp 0439 (tag vo439): the flip chain's stages, counted (see k439/mkvo439.py)
static std::atomic<uint64_t> submit {0}, refused {0}, refused_full {0}, prepared {0}, completed {0}, presented {0}, not_due {0}, status_calls {0};
static std::atomic<int64_t>  last_arg {0};
static std::atomic<int>      last_count {0};
static void report() {
	static std::atomic<int64_t> last {0};
	const int64_t now = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
	int64_t       l   = last.load();
	if (now - l < 10000 || !last.compare_exchange_strong(l, now)) return;
	std::fprintf(stderr,
	             "[bc5] exp 0439 (tag vo439): flip calls %" PRIu64 " (refused %" PRIu64 ", queue full %" PRIu64 "), prepared %" PRIu64 ", completed %" PRIu64 ", presented %" PRIu64
	             " (not due yet %" PRIu64 "; flip status count %d, flipArg 0x%" PRIx64 "), GetFlipStatus calls %" PRIu64 "\n",
	             submit.load(), refused.load(), refused_full.load(), prepared.load(), completed.load(), presented.load(), not_due.load(), last_count.load(),
	             static_cast<uint64_t>(last_arg.load()), status_calls.load());
}
} // namespace vo439
#endif
'''
s = rep(s, "bool FlipQueue::Reserve(VideoOutConfig& cfg, int index, int64_t flip_arg, FlipRequestSource source,\n",
        BLOCK + "bool FlipQueue::Reserve(VideoOutConfig& cfg, int index, int64_t flip_arg, FlipRequestSource source,\n")
s = rep(s, "void FlipQueue::Prepare(uint64_t request_id, Graphics::CommandBuffer& buffer) {\n",
        "void FlipQueue::Prepare(uint64_t request_id, Graphics::CommandBuffer& buffer) {\n#ifndef BC5_LEAN\n\tvo439::prepared++; // exp 0439 (tag vo439)\n#endif\n")
s = rep(s, "void FlipQueue::Complete(uint64_t request_id) {\n",
        "void FlipQueue::Complete(uint64_t request_id) {\n#ifndef BC5_LEAN\n\tvo439::completed++; // exp 0439 (tag vo439)\n#endif\n")
s = rep(s, "\tKYTY_PROFILER_BLOCK(\"FlipQueue::Flip\");\n",
        "\tKYTY_PROFILER_BLOCK(\"FlipQueue::Flip\");\n#ifndef BC5_LEAN\n\tvo439::report(); // exp 0439 (tag vo439)\n#endif\n")
s = rep(s, "\tif (!IsFlipDueLocked(*r.cfg, r.generation)) {\n",
        "\tif (!IsFlipDueLocked(*r.cfg, r.generation)) {\n#ifndef BC5_LEAN\n\t\tvo439::not_due++; // exp 0439 (tag vo439)\n#endif\n")
s = rep(s, "\tTriggerVideoOutEvents(*r.cfg, VideoOutEventKind::Flip, reinterpret_cast<void*>(r.flip_arg));\n",
        "#ifndef BC5_LEAN\n\tvo439::presented++, vo439::last_count = r.cfg->flip_status.count, vo439::last_arg = r.flip_arg; // exp 0439 (tag vo439)\n#endif\n"
        "\tTriggerVideoOutEvents(*r.cfg, VideoOutEventKind::Flip, reinterpret_cast<void*>(r.flip_arg));\n")
s = rep(s, "void FlipQueue::GetFlipStatus(VideoOutConfig& cfg, VideoOutFlipStatus& out) {\n",
        "void FlipQueue::GetFlipStatus(VideoOutConfig& cfg, VideoOutFlipStatus& out) {\n#ifndef BC5_LEAN\n\tvo439::status_calls++; // exp 0439 (tag vo439)\n#endif\n")
s = rep(s, "\tconst int result     = ReserveFlipRequest(DriverState(), handle, index, flip_mode, flip_arg,\n\t                                          FlipRequestSource::Cpu, request_id);\n",
        "\tconst int result     = ReserveFlipRequest(DriverState(), handle, index, flip_mode, flip_arg,\n\t                                          FlipRequestSource::Cpu, request_id);\n"
        "#ifndef BC5_LEAN\n\tvo439::submit++; // exp 0439 (tag vo439)\n\tif (result != OK) vo439::refused++;\n\tif (result == VIDEO_OUT_ERROR_FLIP_QUEUE_FULL) vo439::refused_full++;\n#endif\n")
save(p, s, crlf)

p, s, crlf = load('bc5LleAgc.cpp')
s = rep(s, "\t\t\tVideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);\n\t\t\tif (index >= 0 && index < 64) {\n",
        "\t\t\tconst int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);\n"
        "#ifndef BC5_LEAN\n"
        "\t\t\tif (vo_rc != 0) { // exp 0439 (tag vo439): the deferred flip refused by VideoOut (its result was ignored)\n"
        "\t\t\t\tstatic std::atomic<uint64_t> n_ref {0};\n"
        "\t\t\t\tconst uint64_t               k = ++n_ref;\n"
        "\t\t\t\tif (k <= 8 || (k & 0x3ffu) == 0) Bc5Gc::Direct::journal(\"vo439: a deferred flip refused by VideoOut: rc 0x%x, buffer %d (%\" PRIu64 \" so far)\\n\", static_cast<unsigned>(vo_rc), index, k);\n"
        "\t\t\t}\n"
        "#else\n"
        "\t\t\t(void)vo_rc;\n"
        "#endif\n"
        "\t\t\tif (index >= 0 && index < 64) {\n")
save(p, s, crlf)
print('mkvo439: patched videoOut.cpp and bc5LleAgc.cpp in', D)
