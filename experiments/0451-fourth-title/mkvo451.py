# BC5 exp 0451 (tag fq451): a catcher, normal build only: the flip queue when nothing has been presented for 2 s.
# usage: python3 -I mkvo451.py <src/graphics/presentation/videoOut.cpp> <out>
# Found past CONTINUE (runs b4 to f4): VideoOut presents about 2.5 flips a second (presented 151 in 60 s) while 4,944
# of 5,095 flip calls are refused with FLIP_QUEUE_FULL (16 slots, m_requests + m_cpu_requests), and at the stall
# nothing more is presented. The present thread looks only at m_requests' front and presents it once it is Ready.
# BC5_0451_FQ_DUMP=1: at the vblank when presented has not moved for 2 s, every request of the three lists (id, buffer
# index, source 0 cpu / 1 gpu-eop, state 0 reserved / 1 recording / 2 ready / 3 presenting, frame recorded, age from
# its submit in ms); at most 6 dumps. Off unless "1". Lean: compiled out.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""bool FlipQueue::Flip(uint32_t micros) {
	KYTY_PROFILER_BLOCK("FlipQueue::Flip");
#ifndef BC5_LEAN
	vo439::report(); // exp 0439 (tag vo439)
""", """bool FlipQueue::Flip(uint32_t micros) {
	KYTY_PROFILER_BLOCK("FlipQueue::Flip");
#ifndef BC5_LEAN
	vo439::report(); // exp 0439 (tag vo439)
	{ // exp 0451 (tag fq451): BC5_0451_FQ_DUMP=1, the queue when nothing has been presented for 2 s
		static const bool on = [] {
			const char* e = std::getenv("BC5_0451_FQ_DUMP");
			return e != nullptr && e[0] == '1' && e[1] == 0;
		}();
		static uint64_t last_p = ~0ull;
		static int64_t  t_last = 0;
		static int      dumps  = 0;
		if (on && dumps < 6) {
			const uint64_t p   = vo439::presented.load();
			const int64_t  now = Bc5FlipNowNs();
			if (p != last_p) {
				last_p = p;
				t_last = now;
			} else if (now - t_last >= 2000000000) {
				t_last = now;
				dumps++;
				Common::LockGuard lk(m_mutex);
				const uint64_t    ptc = LibKernel::KernelGetProcessTimeCounter();
				const uint64_t    hz  = LibKernel::KernelGetProcessTimeCounterFrequency();
				std::fprintf(stderr, "[bc5] exp 0451 (tag fq451): nothing presented for 2 s (presented %" PRIu64 "): %zu requests, %zu cpu requests, %zu cancelled, processing %d\\n",
				             p, m_requests.size(), m_cpu_requests.size(), m_cancelled_requests.size(), m_processing ? 1 : 0);
				const std::pair<const char*, const std::list<Request>*> lists[] = {{"request", &m_requests}, {"cpu request", &m_cpu_requests}, {"cancelled", &m_cancelled_requests}};
				for (const auto& [name, l]: lists)
					for (const auto& r: *l)
						std::fprintf(stderr, "[bc5] exp 0451 (tag fq451):   %s #%" PRIu64 " index %d source %d state %d frame %d age %.1f ms\\n", name, r.id, r.index,
						             static_cast<int>(r.source), static_cast<int>(r.state), r.frame != nullptr ? 1 : 0,
						             hz != 0 && ptc >= r.submit_ptc ? static_cast<double>(ptc - r.submit_ptc) * 1000.0 / static_cast<double>(hz) : -1.0);
			}
		}
	}
""")
open(out, "wb").write(t.encode("utf-8"))
print("fq451: the flip queue when nothing is presented for 2 s")
