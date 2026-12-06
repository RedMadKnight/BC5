# BC5 exp 0451 (tag fr451 v2): a deferred EOP flip refused with FLIP_QUEUE_FULL is never dropped; it is submitted by
# bc5-flipdone, in order, which waits for room.
# usage: python3 -I mkr451r.py <src/libs/bc5LleAgc.cpp of kit u1 (mkr451k.py may come first)> <out>; with mkvo451b.py
# (replaces mkr451q.py, fr451 v1)
# Found past CONTINUE (runs h4-o4): on the ten-ring module every title's EOP flips go through the deferred post
# (tr448f sets BC5_DIRECT_FLIP_DEFER=1 there for BC5_0439_EOP_FLIP). The post ignored VideoOut's refusal: about 92 %
# of the fourth title's flips were refused (queue full) and dropped while their labels were cleared. The intro video
# shook (the maintainer's eyes), as the second title did with bake 0448c's deferral (F939-F941). fr451 v1
# (mkr451q.py) waited for room on the completion thread, post_on(0): about 33 ms a flip at the title's 30-Hz flip
# rate. That held the completion thread, so the title's jobs stood and its watchdog ended it at about 37 s (run n4).
# BC5_0451_FLIP_ROOM (std::getenv: lean too; on unless "0"): the post only queues the flip, with its fm448 mark taken
# on the completion thread, to bc5-flipdone. That thread submits the flips in order with the mark set, waits for room
# while VideoOut answers FLIP_QUEUE_FULL (Bc5VideoOutWaitFlipRoom, 2 ms at a time, until accepted or the exit has
# begun), then waits for the copy and clears the label as before. "0": the old post (submit on the completion thread,
# a refusal dropped).
# fs451 (BC5_0451_FLIP_SHOWN: the label cleared once the flip was shown, not copied) was in build t4z, off by default.
# It is taken out after run q4 hung the gfx ring with it on (F955): a word that hangs the GPU does not ship, even off.
# Normal build: power-of-two lines with the count and the longest wait for room.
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

OLD = """			Bc5Gc::Direct::cs448_catch_up(); // exp 0448 (tag cs448b): the compute jobs the GPU has finished are processed first
			Bc5Gc::Direct::t_fm448_mark = fm448b_seq != 0 ? Bc5Gc::Direct::fm448b_get(fm448b_seq) : -2; // exp 0448 (tag fm448b)
			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
			Bc5Gc::Direct::t_fm448_mark = -2;
#ifndef BC5_LEAN
			if (vo_rc != 0) { // exp 0439 (tag vo439): the deferred flip refused by VideoOut (its result was ignored)
				static std::atomic<uint64_t> n_ref {0};
				const uint64_t               k = ++n_ref;
				if (k <= 8 || (k & 0x3ffu) == 0) Bc5Gc::Direct::journal("vo439: a deferred flip refused by VideoOut: rc 0x%x, buffer %d (%" PRIu64 " so far)\\n", static_cast<unsigned>(vo_rc), index, k);
			}
#else
			(void)vo_rc;
#endif
			if (index >= 0 && index < 64) {
"""
NEW = """			Bc5Gc::Direct::cs448_catch_up(); // exp 0448 (tag cs448b): the compute jobs the GPU has finished are processed first
			const int fm_mark = fm448b_seq != 0 ? Bc5Gc::Direct::fm448b_get(fm448b_seq) : -2; // exp 0448 (tag fm448b); tag fr451: taken here
			static const bool room = [] { // exp 0451 (tag fr451 v2): BC5_0451_FLIP_ROOM, on unless "0"
				const char* e = std::getenv("BC5_0451_FLIP_ROOM");
				const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
				std::fprintf(stderr, "[bc5] exp 0451 (tag fr451): BC5_0451_FLIP_ROOM=%d (%s)\\n", b ? 1 : 0,
				             b ? "bc5-flipdone submits the deferred flips in order and waits for room in the flip queue" : "off: a deferred flip refused with a full queue is dropped");
				return b;
			}();
			const bool by_flipdone = room && index >= 0 && index < 64; // tag fr451: bc5-flipdone submits it
			if (!by_flipdone) {
				Bc5Gc::Direct::t_fm448_mark = fm_mark;
				const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
				Bc5Gc::Direct::t_fm448_mark = -2;
#ifndef BC5_LEAN
				if (vo_rc != 0) { // exp 0439 (tag vo439): the deferred flip refused by VideoOut (its result was ignored)
					static std::atomic<uint64_t> n_ref {0};
					const uint64_t               k = ++n_ref;
					if (k <= 8 || (k & 0x3ffu) == 0) Bc5Gc::Direct::journal("vo439: a deferred flip refused by VideoOut: rc 0x%x, buffer %d (%" PRIu64 " so far)\\n", static_cast<unsigned>(vo_rc), index, k);
				}
#else
				(void)vo_rc;
#endif
			}
			if (index >= 0 && index < 64) {
				struct FlipItem { // exp 0451 (tag fr451): the flip, submitted by bc5-flipdone when post is set
					int     h = 0, i = 0, m = 0, mark = -2;
					int64_t a = 0;
					bool    post = false;
				};
"""
sub(OLD, NEW)
sub("""				static std::deque<std::pair<int, int>>      q;
""", """				static std::deque<FlipItem>                 q;
""")
sub("""							std::pair<int, int> it;
							{
								std::unique_lock lk(m);
								cv.wait(lk, [] { return !q.empty(); });
								it = q.front();
								q.pop_front();
							}
							VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);
""", """							FlipItem f;
							{
								std::unique_lock lk(m);
								cv.wait(lk, [] { return !q.empty(); });
								f = q.front();
								q.pop_front();
							}
							const std::pair<int, int> it {f.h, f.i};
							if (f.post) { // exp 0451 (tag fr451 v2): the deferred flip, submitted here in order; a full queue is waited for
								Bc5Gc::Direct::t_fm448_mark = f.mark;
								int            vo_rc = VideoOut::VideoOutSubmitFlip(f.h, f.i, f.m, f.a);
								const uint64_t t0    = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count());
								bool           waited = false;
								while (vo_rc == VideoOut::VIDEO_OUT_ERROR_FLIP_QUEUE_FULL && !Bc5Gc::Direct::g_pl_exit.load()) {
									waited = true;
									VideoOut::Bc5VideoOutWaitFlipRoom();
									vo_rc = VideoOut::VideoOutSubmitFlip(f.h, f.i, f.m, f.a);
								}
								Bc5Gc::Direct::t_fm448_mark = -2;
#ifndef BC5_LEAN // exp 0451 (tag fr451): diagnostic lines
								static uint64_t n_wait = 0, n_ref = 0, worst = 0;
								if (waited) {
									const uint64_t ns = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count()) - t0;
									worst             = std::max(worst, ns);
									const uint64_t k  = ++n_wait;
									if ((k & (k - 1)) == 0)
										std::fprintf(stderr, "[bc5] exp 0451 (tag fr451): %" PRIu64 " deferred flips waited for room in the flip queue (this one %.1f ms, the longest %.1f ms)\\n", k,
										             static_cast<double>(ns) / 1e6, static_cast<double>(worst) / 1e6);
								}
								if (vo_rc != 0) {
									const uint64_t k = ++n_ref;
									if ((k & (k - 1)) == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag fr451): %" PRIu64 " deferred flips refused by VideoOut (this one rc 0x%x, buffer %d)\\n", k, static_cast<unsigned>(vo_rc), f.i);
								}
#else
								(void)t0, (void)waited;
#endif
							}
							VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);
""")
sub("""				{
					std::lock_guard lk(m);
					q.emplace_back(handle, index);
				}
				cv.notify_one();
""", """				{
					std::lock_guard lk(m);
					FlipItem f;
					f.h = handle, f.i = index, f.m = flip_mode, f.a = flip_arg, f.mark = fm_mark, f.post = by_flipdone;
					q.push_back(f);
				}
				cv.notify_one();
""")
open(out, "wb").write(t.encode("utf-8"))
print("fr451 v2: bc5-flipdone submits the deferred flips in order and waits for room in the flip queue")
