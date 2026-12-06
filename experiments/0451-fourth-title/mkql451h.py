# BC5 exp 0451 (tag ql451): u29u's bc5LleAgc part, after mkeb451h.py (normal and lean; off by default).
# usage: python3 -I mkql451h.py <src/libs/bc5LleAgc.cpp after mkeb451h.py> <out>
# BC5_0451_QUEUE_LOG=1: one line per hardware-style queue the title's driver registers (ioctl 0xc0408121), with its
# index (BC5's guest queue number) and the four words a, b, c, d (exp 0012: engine, pipe, queue, slot, a working
# hypothesis). Why (u29t): the two compute writers of one label ran at once as guest queues 32 and 40; if those are
# one hardware queue on the console (in order there) and BC5 puts them on two rings, that is the difference.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""				g_queues.push_back({a->a, a->b, a->c, a->d, a->ring_base, a->ring_end, a->doorbell_page,
				                    a->doorbell_slot, a->rptr_addr});
""", """				g_queues.push_back({a->a, a->b, a->c, a->d, a->ring_base, a->ring_end, a->doorbell_page,
				                    a->doorbell_slot, a->rptr_addr});
				{ // exp 0451 (tag ql451): BC5_0451_QUEUE_LOG, see mkql451h.py (off unless "1")
					const char* e = std::getenv("BC5_0451_QUEUE_LOG");
					if (e != nullptr && e[0] == '1' && e[1] == 0)
						std::fprintf(stderr, "[bc5] exp 0451 (tag ql451): guest queue %zu registered: a %u b %u c %u d 0x%x, ring 0x%" PRIx64 "-0x%" PRIx64 ", doorbell slot 0x%" PRIx64 "\\n",
						             g_queues.size() - 1, a->a, a->b, a->c, a->d, a->ring_base, a->ring_end, a->doorbell_slot);
				}
""")
open(out, "wb").write(t.encode("utf-8"))
print("ql451h: each registered queue logged with its index and words (BC5_0451_QUEUE_LOG=1)")
