# BC5 exp 0451 (tag fr451): a deferred EOP flip that VideoOut refuses with FLIP_QUEUE_FULL waits for room and is
# submitted again, in order; it is never dropped.
# usage: python3 -I mkr451q.py <src/libs/bc5LleAgc.cpp of kit u1 (mkr451j/k may come first)> <out>; with mkvo451b.py
# Found past CONTINUE (runs h4-m4): on the ten-ring module every title's EOP flips go through the deferred post
# (tr448f sets BC5_DIRECT_FLIP_DEFER=1 there for BC5_0439_EOP_FLIP). The post ignored VideoOut's refusal. About 92 % of
# the fourth title's flips were refused (queue full) and dropped. Their labels were still cleared, so the title went on
# as if they had been shown. Only 5-11 frames a second were presented, and the intro video shook (the maintainer's
# eyes), as the second title did with the deferral of bake 0448c (F939-F941; BAKE-0448F.md: FLIP_DEFER made the
# second title shake).
# On the PS5 an EOP flip goes into the VideoOut flip queue at the GPU's end-of-pipe event. A full queue holds the title
# back through its own flip-pending waits; no flip is dropped.
# BC5_0451_FLIP_ROOM (std::getenv: lean too; on unless "0"): the post waits for a free slot (Bc5VideoOutWaitFlipRoom,
# 2 ms at a time, woken by each presentation) and submits again, until it is accepted or the exit has begun. Only
# FLIP_QUEUE_FULL waits; other refusals stay as they were. The label is cleared only after the flip has been accepted
# and copied (bc5-flipdone, unchanged). Normal build: a line at power-of-two counts with the longest wait.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""#include "graphics/presentation/videoOut.h"
""", """#include "graphics/presentation/videoOut.h"
namespace Libs::VideoOut {
void Bc5VideoOutWaitFlipRoom(); // exp 0451 (tag fr451): defined in videoOut.cpp (mkvo451b.py)
} // namespace Libs::VideoOut
""")
sub("""			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
			Bc5Gc::Direct::t_fm448_mark = -2;
""", """			int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
			{ // exp 0451 (tag fr451): BC5_0451_FLIP_ROOM, a full queue is waited for, never a dropped flip
				static const bool room = [] {
					const char* e = std::getenv("BC5_0451_FLIP_ROOM");
					const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
					std::fprintf(stderr, "[bc5] exp 0451 (tag fr451): BC5_0451_FLIP_ROOM=%d (%s)\\n", b ? 1 : 0,
					             b ? "a deferred flip waits for room in the flip queue" : "off: a deferred flip refused with a full queue is dropped");
					return b;
				}();
				if (room && vo_rc == VideoOut::VIDEO_OUT_ERROR_FLIP_QUEUE_FULL) {
					const uint64_t t0 = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count());
					while (vo_rc == VideoOut::VIDEO_OUT_ERROR_FLIP_QUEUE_FULL && !Bc5Gc::Direct::g_pl_exit.load()) {
						VideoOut::Bc5VideoOutWaitFlipRoom();
						vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
					}
#ifndef BC5_LEAN // exp 0451 (tag fr451): a diagnostic line
					static std::atomic<uint64_t> n_wait {0}, worst {0};
					const uint64_t               ns = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count()) - t0;
					uint64_t                     w  = worst.load();
					while (ns > w && !worst.compare_exchange_weak(w, ns)) {}
					const uint64_t k = ++n_wait;
					if ((k & (k - 1)) == 0)
						std::fprintf(stderr, "[bc5] exp 0451 (tag fr451): %" PRIu64 " deferred flips waited for room in the flip queue (this one %.1f ms, the longest %.1f ms, rc 0x%x)\\n", k,
						             static_cast<double>(ns) / 1e6, static_cast<double>(worst.load()) / 1e6, static_cast<unsigned>(vo_rc));
#endif
				}
			}
			Bc5Gc::Direct::t_fm448_mark = -2;
""")
open(out, "wb").write(t.encode("utf-8"))
print("fr451: a deferred flip waits for room in the flip queue")
