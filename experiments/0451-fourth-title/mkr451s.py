# BC5 exp 0451 (tag fl451): a buffer's flip label is cleared at the copy of its last queued flip, not at every copy.
# usage: python3 -I mkr451s.py <src/libs/bc5LleAgc.cpp after mkr451r.py> <out>
# Found in the maintainer's run of 2026-12-05 11:12 (normal t4z, unit bc5-0451-play-111246): after the menu, the
# loading screen presented a steady 30 fps. The title's watchdog (thread 18) ended it at about 357 s (exit 65). The
# fw448 lines show the deferred flips piling up behind bc5-flipdone: 96, 543, 1172, 1734, then 7357 posts queued
# for buffer 1. VideoOut took every flip (queue full 0) but presented about 28 a second, while the title asked for
# about 49 a second. By the end a flip was shown minutes after the title asked for it.
# Cause: bc5-flipdone wrote 0 to a buffer's label at every copy of that buffer, even with newer flips of the same
# buffer still queued. The label the title waits on (before it draws into the buffer again) was cleared by the copy
# of a flip queued long before. So the title was never held back to the display rate, and the queue grew without
# bound. Before fr451 v2 the backlog did not grow, because VideoOut refused the extra flips and they were dropped.
# On the PS5 a buffer's label tells the title that the buffer is free: no flip of it waits to be shown.
# TODO(verify): no public source states how VideoOut clears the label with two flips of one buffer queued.
# BC5_0451_FLIP_LAST (std::getenv: lean too; on unless "0"): the copy clears the label only when no other post of the
# buffer is queued (g_ep448_queued counts this one until just after). A queued post goes on without the title
# (post_on(0), then bc5-flipdone), so a title waiting on the label cannot wait on itself. The clear counter
# (g_fs448_clr) still counts every copy, so fs448's stale-write test and el451 are unchanged. "0": every copy clears.
# Normal build: power-of-two lines counting the copies that left the label set.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""							Bc5Gc::g_labels[it.second] = 0;
							Bc5Gc::g_flip_pending[it.second]--;
""", """							{ // exp 0451 (tag fl451): BC5_0451_FLIP_LAST, the label cleared at the copy of the buffer's last queued flip
								static const bool last_only = [] {
									const char* e = std::getenv("BC5_0451_FLIP_LAST");
									const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
									std::fprintf(stderr, "[bc5] exp 0451 (tag fl451): BC5_0451_FLIP_LAST=%d (%s)\\n", b ? 1 : 0,
									             b ? "a buffer's flip label is cleared at the copy of its last queued flip" : "off: every copy clears the label");
									return b;
								}();
								if (!last_only || Bc5Gc::Direct::g_ep448_queued[it.second].load() <= 1) {
									Bc5Gc::g_labels[it.second] = 0;
								}
#ifndef BC5_LEAN // exp 0451 (tag fl451): a diagnostic line
								else {
									static uint64_t n_kept = 0;
									const uint64_t  k = ++n_kept;
									if ((k & (k - 1)) == 0)
										std::fprintf(stderr, "[bc5] exp 0451 (tag fl451): %" PRIu64 " copies left the label set for a newer queued flip (this one buffer %d, %d posts queued)\\n", k, it.second,
										             Bc5Gc::Direct::g_ep448_queued[it.second].load());
								}
#endif
							}
							Bc5Gc::g_flip_pending[it.second]--;
""")
open(out, "wb").write(t.encode("utf-8"))
print("fl451: a buffer's flip label is cleared at the copy of its last queued flip")
