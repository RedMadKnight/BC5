# BC5 exp 0451 (tag sw451): a catcher for a stalled GPU job (normal only, off unless BC5_0451_STALL_CATCH=1).
# usage: python3 -I mkr451w.py <src/libs/bc5LleAgc.cpp after mkr451k.py, mkr451r.py and mkr451t.py> <out>
# Needs libAmpr.cpp after mkam451.py (bc5_apr_writers0451) in the same build.
# Found in run u6a (RUNS.md): the gfx ring timed out at about 340 s of the fourth title's loading (thread bc5-chainwd).
# The first ring reset "succeeded", so the emulator wrote no fault record, and gpu-watch took the box down 11 s later.
# The top's order of 2026-12-05: a catcher that names the label or address the stalled GPU wait polls, and, if an APR
# or AMM buffer writes it, which buffer.
# A thread (bc5-sw451) looks every 250 ms at the job record (g_pl_jobs, under a try-lock). When the oldest job in
# flight has been in flight 4 s (amdgpu's lockup timeout on the box is 10 s), once per job, it:
#   - walks that job's command buffer to its standing wait (pl439_walk, as heads.txt does);
#   - logs the job, the wait's address, function, reference, mask and the value now (CPU view);
#   - asks libAmpr (bc5_apr_writers0451) for every queued APR or AMM buffer with an address write or a counter-to-
#     address write to that address: queue:position, the buffer, the command it is at, and the value it would write;
#   - writes heads.txt (pl439_heads: each ring's head, its wait, the jobs that write it) into
#     ~/bc5-data/captures/faults/stall-<date>-<time>-<pid>/.
# It reads only. It does not release, reset or change any job.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""		if (writers == 0) std::fprintf(f, "   writer: no job in flight writes it (not yet submitted, held on the host, or a CPU write)\\n");
	}
	std::fclose(f);
}
#endif
""", """		if (writers == 0) std::fprintf(f, "   writer: no job in flight writes it (not yet submitted, held on the host, or a CPU write)\\n");
	}
	std::fclose(f);
}
// exp 0451 (tag sw451): BC5_0451_STALL_CATCH=1, a stalled GPU job's wait and its writers (see mkr451w.py)
extern "C" size_t bc5_apr_writers0451(uint64_t address, char* out, size_t out_size); // libAmpr.cpp (tag sw451)
static void sw451_start() {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_STALL_CATCH");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag sw451): BC5_0451_STALL_CATCH=1 (a GPU job in flight 4 s: its wait, its writers, heads.txt)\\n");
		return b;
	}();
	if (!on) return;
	static std::once_flag once;
	std::call_once(once, [] {
		std::thread([] {
			pthread_setname_np(pthread_self(), "bc5-sw451");
			uint64_t said = 0;
			for (;;) {
				std::this_thread::sleep_for(std::chrono::milliseconds(250));
				if (g_pl_exit.load()) continue;
				const uint64_t now = SoftCp::now_ns();
				Pl439Job       old;
				bool           have = false;
				{
					std::unique_lock lk(g_pl_mu, std::try_to_lock);
					if (!lk.owns_lock()) continue;
					for (const Pl439Job& j: g_pl_jobs)
						if (j.id != 0 && !j.done && now > j.t_sub && now - j.t_sub >= 4'000'000'000ull && (!have || j.id < old.id)) old = j, have = true;
				}
				if (!have || old.id == said) continue;
				said = old.id;
				const auto pm     = g_dev ? g_dev->sorted_mappings() : nullptr;
				Pl439Wait  w;
				uint32_t   budget = 1u << 22;
				const int  r      = old.ibc.empty() ? 0 : pl439_walk(old.ibc.data(), static_cast<uint32_t>(old.ibc.size()), pm.get(), 0, budget, w);
				char       apr[2048] = "";
				size_t     na        = 0;
				if (r == 1) na = bc5_apr_writers0451(w.label, apr, sizeof apr);
				if (r == 1)
					std::fprintf(stderr, "[bc5] exp 0451 (tag sw451): job #%" PRIu64 " %s ring %d queue %d in flight %.1f s, stands at a wait on 0x%" PRIx64 " fn %u ref 0x%" PRIx64 " mask 0x%" PRIx64
					             " value now 0x%" PRIx64 " (CPU view); queued APR/AMM buffers that write it: %zu%s\\n",
					             old.id, old.kind, old.ring, old.queue, static_cast<double>(now - old.t_sub) / 1e9, w.label, w.fn, w.ref, w.mask, w.cur, na, apr);
				else
					std::fprintf(stderr, "[bc5] exp 0451 (tag sw451): job #%" PRIu64 " %s ring %d queue %d in flight %.1f s, no standing wait found (walk %d)\\n", old.id, old.kind, old.ring,
					             old.queue, static_cast<double>(now - old.t_sub) / 1e9, r);
				const char* home = std::getenv("HOME");
				if (home != nullptr) {
					char              d[256];
					const std::time_t tt = std::time(nullptr);
					std::tm           tmv {};
					localtime_r(&tt, &tmv);
					std::snprintf(d, sizeof d, "%s/bc5-data/captures/faults/stall-%04d%02d%02d-%02d%02d%02d-%d", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour,
					              tmv.tm_min, tmv.tm_sec, static_cast<int>(getpid()));
					if (mkdir(d, 0700) == 0) {
						pl439_heads(std::string(d) + "/heads.txt");
						std::fprintf(stderr, "[bc5] exp 0451 (tag sw451): %s/heads.txt\\n", d);
					}
				}
				std::fflush(stderr);
			}
		}).detach();
	});
}
#endif
""")
sub("""	g_ef_complete = complete;
	{ // exp 0451 (tag fg451)""", """	g_ef_complete = complete;
#ifndef BC5_LEAN
	sw451_start(); // exp 0451 (tag sw451): off unless BC5_0451_STALL_CATCH=1
#endif
	{ // exp 0451 (tag fg451)""")
open(out, "wb").write(t.encode("utf-8"))
print("sw451: the stalled GPU job's wait and its writers")
