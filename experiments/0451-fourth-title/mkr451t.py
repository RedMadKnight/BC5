# BC5 exp 0451 (tags fg451, nm451): the flip gate, and a catcher for the EOP flips that come with no marker.
# usage: python3 -I mkr451t.py <src/libs/bc5LleAgc.cpp after mkr451k.py and mkr451r.py> <out>   (not with mkr451s.py)
# Found in the maintainer's run of 2026-12-05 11:12 and in run s4 (RUNS.md). The title asked for more EOP flips than the
# display shows: about 348 at once near its start, while only 3 markers per buffer had run, and about 49 a second
# against 28 presented after the menu. The extra flips queued behind bc5-flipdone without bound. Each time the
# title's watchdog ended the run (exit 65, thread 18).
#
# fg451, BC5_0451_FLIP_GATE (std::getenv: lean too; on unless "0"). The title's SubmitEopFlip call (ef_request) waits
# while the flips in flight reach the flip queue's depth. In flight means asked for and not yet copied: the sum of
# g_flip_pending over the 64 buffers, which already counts every open request, due flip, queued post and VideoOut
# entry. The depth is 16, VideoOut's own queue: VIDEO_OUT_FLIP_QUEUE_CAPACITY in KytyPlus
# src/graphics/presentation/videoOut.cpp line 61 (commit f266548), the queue that refuses a 17th flip with
# FLIP_QUEUE_FULL. TODO(verify): KytyPlus's 16 is not sourced as the PS5's depth, and no public source says the console
# blocks the call. It may instead return FLIP_QUEUE_FULL. While it waits, the call does the work that lets older
# flips finish without the title: ec451's executed-marker claims, then the front's matches and the 1-s fallback
# (ef_take_front and ef_timeouts under g_ef_mu), then ef_run_due. A copy needs only bc5-flipdone and the presentation,
# so the wait cannot wait on itself. It ends at the exit flag too. "0": no gate.
# Normal build: power-of-two lines with the count and the longest wait.
#
# nm451, BC5_0451_NM_CATCH=1 (normal only; off by default, as the cg448 catchers are). Item 2 of the top's order:
# for each EOP flip that went to the 1-s fallback (no marker), log its buffer, its label address, the label's value
# when the title made the call, and the label's value now, with that buffer's pending count at the call. The first
# 64, then every power of two. Also the first 64 calls of all, for comparison. The top's reading to test: the title
# saw its buffer free too early (the label 0 at the call).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# the label's value at the call, kept with the request (normal only)
sub("""	bool     matched = false, before = false;
};
static std::mutex          g_ef_mu;
""", """	bool     matched = false, before = false;
#ifndef BC5_LEAN
	uint64_t lv = 0;  // exp 0451 (tag nm451): the label's value at the call
	int      pc = 0;  // exp 0451 (tag nm451): the buffer's pending count at the call (this one included)
#endif
};
static std::mutex          g_ef_mu;
""")

sub("""		t_ef_due.push_back(r);
		g_ef_reqs.pop_front();
		ef_take_front();
	}
}
""", """#ifndef BC5_LEAN // exp 0451 (tag nm451): the catcher's line for a flip with no marker
		{
			static const bool nm = [] {
				const char* e = std::getenv("BC5_0451_NM_CATCH");
				return e != nullptr && e[0] == '1' && e[1] == 0;
			}();
			static uint64_t n_nm = 0;
			if (nm) {
				const uint64_t k = ++n_nm;
				if (k <= 64 || (k & (k - 1)) == 0)
					std::fprintf(stderr, "[bc5] exp 0451 (tag nm451): no marker #%" PRIu64 ": buffer %d, label 0x%" PRIx64 ", value at the call 0x%" PRIx64 ", now 0x%" PRIx64 ", pending at the call %d, %.0f ms after the call, flip arg 0x%" PRIx64 "\\n",
					             k, r.i, reinterpret_cast<uint64_t>(&g_labels[r.i]), r.lv, g_labels[r.i], r.pc, static_cast<double>(SoftCp::now_ns() - r.t_call) / 1e6, static_cast<uint64_t>(r.a));
			}
		}
#endif
		t_ef_due.push_back(r);
		g_ef_reqs.pop_front();
		ef_take_front();
	}
}
""")

sub("""static bool ef_request(int h, int i, int m, int64_t a, void (*complete)(int, int, int, int64_t)) {
	if (!ef_on() || t_ef_completing || i < 0 || i >= 64) return false;
	g_ef_complete = complete;
	g_flip_pending[i]++; // experiment 0069: the buffer's flip is pending from the call, as today
""", """static void ef_run_due(); // exp 0451 (tag fg451): defined above or below
static bool ef_request(int h, int i, int m, int64_t a, void (*complete)(int, int, int, int64_t)) {
	if (!ef_on() || t_ef_completing || i < 0 || i >= 64) return false;
	g_ef_complete = complete;
	{ // exp 0451 (tag fg451): BC5_0451_FLIP_GATE, the call waits while the flips in flight fill the flip queue's depth
		static const bool gate = [] {
			const char* e = std::getenv("BC5_0451_FLIP_GATE");
			const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
			std::fprintf(stderr, "[bc5] exp 0451 (tag fg451): BC5_0451_FLIP_GATE=%d (%s)\\n", b ? 1 : 0,
			             b ? "an EOP flip call waits while 16 flips are in flight (VideoOut's queue depth)" : "off: no gate");
			return b;
		}();
		constexpr int kDepth = 16; // KytyPlus videoOut.cpp:61 VIDEO_OUT_FLIP_QUEUE_CAPACITY (f266548); TODO(verify) the PS5's
		auto in_flight = [] {
			int s = 0;
			for (int b = 0; b < 64; b++) s += std::max(0, g_flip_pending[b].load());
			return s;
		};
		if (gate && in_flight() >= kDepth) {
			const uint64_t t0 = SoftCp::now_ns();
			while (in_flight() >= kDepth && !g_pl_exit.load()) {
				ec451_claim();
				{
					std::lock_guard lk(g_ef_mu);
					ef_take_front();
					ef_timeouts();
				}
				ef_run_due();
				std::this_thread::sleep_for(std::chrono::microseconds(200));
			}
#ifndef BC5_LEAN // exp 0451 (tag fg451): a diagnostic line
			static std::atomic<uint64_t> n_g {0}, worst {0};
			const uint64_t               ns = SoftCp::now_ns() - t0;
			uint64_t                     w  = worst.load();
			while (ns > w && !worst.compare_exchange_weak(w, ns)) {}
			const uint64_t k = ++n_g;
			if ((k & (k - 1)) == 0)
				std::fprintf(stderr, "[bc5] exp 0451 (tag fg451): %" PRIu64 " EOP flip calls waited at the gate (this one %.1f ms, the longest %.1f ms, buffer %d)\\n", k,
				             static_cast<double>(ns) / 1e6, static_cast<double>(worst.load()) / 1e6, i);
#endif
		}
	}
	g_flip_pending[i]++; // experiment 0069: the buffer's flip is pending from the call, as today
""")

sub("""		r.h = h, r.i = i, r.m = m, r.a = a, r.t_call = SoftCp::now_ns();
#ifndef BC5_LEAN
		g_ef_n++;
#endif
""", """		r.h = h, r.i = i, r.m = m, r.a = a, r.t_call = SoftCp::now_ns();
#ifndef BC5_LEAN
		g_ef_n++;
		r.lv = g_labels[i], r.pc = g_flip_pending[i].load(); // exp 0451 (tag nm451)
		{
			static const bool nm = [] {
				const char* e = std::getenv("BC5_0451_NM_CATCH");
				return e != nullptr && e[0] == '1' && e[1] == 0;
			}();
			if (nm && g_ef_n <= 64)
				std::fprintf(stderr, "[bc5] exp 0451 (tag nm451): call #%" PRIu64 ": buffer %d, label 0x%" PRIx64 " reads 0x%" PRIx64 ", pending %d, early markers %d, open requests %zu, flip arg 0x%" PRIx64 "\\n",
				             g_ef_n, i, reinterpret_cast<uint64_t>(&g_labels[i]), r.lv, r.pc, g_ef_early[i], g_ef_reqs.size(), static_cast<uint64_t>(a));
		}
#endif
""")
open(out, "wb").write(t.encode("utf-8"))
print("fg451 + nm451: the flip gate at the queue's depth, and the no-marker catcher")
