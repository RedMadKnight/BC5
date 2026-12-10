# BC5 exp 0451 (tags aw451, ed451): c14k's unit part, bc5LleAgc.cpp after c14's list.
# usage: python3 -I mkaw451h.py <src/libs/bc5LleAgc.cpp> <out>
#
# aw451 (normal only): bc5_aw451_gpu_writers(address) for libAmpr's wait log (mkaw451a.py): the GPU jobs in flight
#   (pl439's job record, the jobs not marked done) whose IB or a chained piece writes the address: job, kind, ring,
#   queue, and how long ago it was submitted. pl439's done marks lag (no reap of the GFX ring), so a listed job may
#   have finished already.
# ed451 (BC5_0451_EXIT_DUMP=1, normal only, off in code; needs BC5_0451_STALL_CATCH=1, it runs on sw451's thread):
#   c14t4norm's exit hang (F950) left no record of the heads: sw451 stops at the exit gate. 3 s after the exit gate,
#   once: per ring the oldest job not marked done, the wait it stands at (pl439_walk), the CPU view of the label, the
#   queued APR/AMM buffers that write it, and the GPU jobs in flight that write it; then pl439_heads into
#   ~/bc5-data/captures/faults/exit-<time>-<pid>/heads.txt.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: %s (%d)" % (old[:90], t.count(old))
    t = t.replace(old, new)


AW = r'''
#ifndef BC5_LEAN // exp 0451 (tag aw451): see mkaw451h.py
extern "C" size_t bc5_aw451_gpu_writers(uint64_t address, char* out, size_t out_size) {
	if (out_size != 0) out[0] = 0;
	if (address == 0) return 0;
	const uint64_t        now = SoftCp::now_ns();
	std::vector<Pl439Job> live;
	{
		std::unique_lock lk(g_pl_mu, std::try_to_lock);
		for (int i = 0; i < 50 && !lk.owns_lock(); i++) {
			std::this_thread::sleep_for(std::chrono::milliseconds(1));
			lk.try_lock();
		}
		if (!lk.owns_lock()) {
			if (out_size != 0) std::snprintf(out, out_size, "(the job record's lock stayed held 50 ms: not read)");
			return 1;
		}
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done) live.push_back(j);
	}
	std::sort(live.begin(), live.end(), [](const Pl439Job& a, const Pl439Job& b) { return a.id < b.id; });
	const auto pm   = g_dev ? g_dev->sorted_mappings() : nullptr;
	size_t     n    = 0;
	size_t     used = 0;
	for (const Pl439Job& j: live) {
		bool wr = !j.ibc.empty() && pl439_writes(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), address);
		if (!wr && !j.ibc.empty() && pm != nullptr) {
			const auto cr = c105_collect(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), *pm);
			for (const auto& q: cr.pieces)
				if (q.src != j.ibc.data() && pl439_writes(q.src, q.n, address)) { wr = true; break; }
		}
		if (!wr) continue;
		if (++n <= 6 && out_size != 0 && used + 1 < out_size) {
			const int k = std::snprintf(out + used, out_size - used, "%sjob #%" PRIu64 " %s ring %d queue %d submitted %.1f ms ago", n == 1 ? "" : ", ", j.id, j.kind, j.ring,
			                            j.queue, now > j.t_sub ? static_cast<double>(now - j.t_sub) / 1e6 : 0.0);
			if (k > 0) used = std::min(out_size - 1, used + static_cast<size_t>(k));
		}
	}
	if (n > 6 && out_size != 0 && used + 1 < out_size) std::snprintf(out + used, out_size - used, " (+%zu more)", n - 6);
	return n;
}
#endif
'''

# ---- aw451's query, after pl439_heads (it uses the same job record and walkers)
sub("""		if (writers == 0) std::fprintf(f, "   writer: no job in flight writes it (not yet submitted, held on the host, or a CPU write)\\n");
	}
	std::fclose(f);
}
""", """		if (writers == 0) std::fprintf(f, "   writer: no job in flight writes it (not yet submitted, held on the host, or a CPU write)\\n");
	}
	std::fclose(f);
}
""" + AW)

ED = r'''#ifndef BC5_LEAN // exp 0451 (tag ed451): BC5_0451_EXIT_DUMP=1, see mkaw451h.py; runs on sw451's thread
static void ed451_exit() {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_EXIT_DUMP");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	static uint64_t t_gate = 0;
	static bool     done   = false;
	if (!on || done) return;
	const uint64_t now = SoftCp::now_ns();
	if (t_gate == 0) {
		t_gate = now;
		std::fprintf(stderr, "[bc5] exp 0451 (tag ed451): the exit gate is seen: the heads are dumped in 3 s if jobs are still in flight\n");
		return;
	}
	if (now - t_gate < 3'000'000'000ull) return;
	done = true;
	std::vector<Pl439Job> live;
	bool                  locked = false;
	{
		std::unique_lock lk(g_pl_mu, std::try_to_lock);
		for (int i = 0; i < 100 && !lk.owns_lock(); i++) {
			std::this_thread::sleep_for(std::chrono::milliseconds(10));
			lk.try_lock();
		}
		locked = lk.owns_lock();
		if (locked)
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done) live.push_back(j);
	}
	if (!locked) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag ed451): exit gate +3 s: the job record's lock stayed held 1 s: no head lines (heads.txt below reads it without the lock)\n");
	} else {
		std::sort(live.begin(), live.end(), [](const Pl439Job& a, const Pl439Job& b) { return a.id < b.id; });
		std::fprintf(stderr, "[bc5] exp 0451 (tag ed451): exit gate +3 s: %zu job(s) not marked done (pl439's marks lag: no reap of the GFX ring)\n", live.size());
		const auto            pm = g_dev ? g_dev->sorted_mappings() : nullptr;
		std::vector<Pl439Job> hd(bc5::direct::kComputeRings + 1);
		for (const Pl439Job& j: live) {
			const int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
			if (slot >= 0 && hd[slot].id == 0) hd[slot] = j;
		}
		for (const Pl439Job& h: hd) {
			if (h.id == 0) continue;
			Pl439Wait w;
			uint32_t  budget = 1u << 22;
			const int r      = h.ibc.empty() ? 0 : pl439_walk(h.ibc.data(), static_cast<uint32_t>(h.ibc.size()), pm.get(), 0, budget, w);
			if (r != 1) {
				std::fprintf(stderr, "[bc5] exp 0451 (tag ed451):   head of ring %d: job #%" PRIu64 " %s queue %d kseq %" PRIu64 " age %.3f s: no standing wait found (walk %d)\n", h.ring, h.id,
				             h.kind, h.queue, h.kseq, now > h.t_sub ? static_cast<double>(now - h.t_sub) / 1e9 : 0.0, r);
				continue;
			}
			char         apr[1024] = "", gpu[768] = "";
			const size_t na        = bc5_apr_writers0451(w.label, apr, sizeof apr);
			const size_t ng        = bc5_aw451_gpu_writers(w.label, gpu, sizeof gpu);
			std::fprintf(stderr,
			             "[bc5] exp 0451 (tag ed451):   head of ring %d: job #%" PRIu64 " %s queue %d kseq %" PRIu64 " age %.3f s stands at a wait on 0x%" PRIx64 " fn %u ref 0x%" PRIx64
			             " mask 0x%" PRIx64 " value now 0x%" PRIx64 " (CPU view, %s+%u, %s); queued APR/AMM buffers that write it: %zu%s; GPU jobs not marked done that write it: %zu%s%s\n",
			             h.ring, h.id, h.kind, h.queue, h.kseq, now > h.t_sub ? static_cast<double>(now - h.t_sub) / 1e9 : 0.0, w.label, w.fn, w.ref, w.mask, w.cur,
			             w.buf == h.ibc.data() ? "its root" : "a piece", w.off, w.is64 ? "64 bits" : "32 bits", na, apr, ng, ng != 0 ? ": " : "", gpu);
		}
	}
	const char* home = std::getenv("HOME");
	if (home != nullptr) {
		char              d[256];
		const std::time_t tt = std::time(nullptr);
		std::tm           tmv {};
		localtime_r(&tt, &tmv);
		std::snprintf(d, sizeof d, "%s/bc5-data/captures/faults/exit-%04d%02d%02d-%02d%02d%02d-%d", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min,
		              tmv.tm_sec, static_cast<int>(getpid()));
		if (mkdir(d, 0700) == 0) {
			pl439_heads(std::string(d) + "/heads.txt");
			std::fprintf(stderr, "[bc5] exp 0451 (tag ed451): %s/heads.txt\n", d);
		}
	}
	std::fflush(stderr);
}
#endif
'''

# ---- ed451, before sw451_start; its call at the exit gate
sub("static void sw451_start() {\n", ED + "static void sw451_start() {\n")
sub("""				if (g_pl_exit.load()) continue;
				const uint64_t now = SoftCp::now_ns();
				Pl439Job       old;""", """				if (g_pl_exit.load()) {
#ifndef BC5_LEAN
					ed451_exit(); // exp 0451 (tag ed451)
#endif
					continue;
				}
				const uint64_t now = SoftCp::now_ns();
				Pl439Job       old;""")

open(out, "wb").write(t.encode("utf-8"))
print("mkaw451h: ok")
