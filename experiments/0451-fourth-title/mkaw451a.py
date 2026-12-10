# BC5 exp 0451 (tag aw451): c14k's libAmpr part, libAmpr.cpp after mksa451.py.
# usage: python3 -I mkaw451a.py <src/libs/libAmpr.cpp after mksa451.py> <out>
#
# aw451 (BC5_0451_AMM_WAITLOG=1, normal only, off in code): c14t4norm's af451 lines showed AMM buffers running up to
# 38 s while their three AMM commands took 3.2 s in all, so the time is in the buffers' waits. This catcher logs:
#   - every APR/AMM buffer wait (WaitOnAddress, or a counter wait) of 100 ms or more, when it is met: the buffer, the
#     command, the address or counter, the reference and compare, how long, whether the buffer holds AMM commands,
#     and the last writer:
#       - a counter: the last APR counter write (which buffer, how long before the pass, that buffer's file reads:
#         count, bytes, wall time, longest, the last file/offset/size);
#       - an address: an APR address write during the wait (which buffer), else the GPU jobs in flight that write the
#         address, asked from the unit at +100 ms and again at the pass (bc5_aw451_gpu_writers, mkaw451h.py: job,
#         ring, queue, how long ago it was submitted), else "none seen" (a CPU write, or a job not yet submitted);
#   - every package read (ReadHostFileToGuest, ReadHostFileToHost): its time;
#   - a summary every 10 s: waits ended, their total and longest, split by the writer kind; the reads' count, MiB,
#     average and longest time, and how many took 20 ms or more.
# Whether a read came from bc5-mount's disk cache or was decoded from the package is the mount's own count:
# BC5_MOUNT_STATS=10 on the mount (its log), not measured here.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, count=1):
    global t
    assert t.count(old) == count, "not exactly %d: %s (%d)" % (count, old[:90], t.count(old))
    t = t.replace(old, new)


HELPERS = r'''#ifndef BC5_LEAN // exp 0451 (tag aw451): BC5_0451_AMM_WAITLOG=1, see mkaw451a.py
extern "C" size_t bc5_aw451_gpu_writers(uint64_t address, char* out, size_t out_size) __attribute__((weak)); // bc5LleAgc.cpp (mkaw451h.py)
namespace aw451 {
static int64_t ns() { return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static const int64_t g_t0 = ns();
static bool on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_AMM_WAITLOG");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		if (v)
			std::fprintf(stderr, "[bc5] exp 0451 (tag aw451): BC5_0451_AMM_WAITLOG=1 (every APR/AMM buffer wait of 100 ms or more: the wait, its time, its last writer; "
			                     "the package reads' times; a summary every 10 s)\n");
		return v;
	}();
	return b;
}
constexpr int64_t kMs = 1'000'000;
struct Reads {
	uint64_t cb = 0, n = 0, bytes = 0;
	int64_t  wall = 0, max = 0;
	uint32_t file = 0;
	uint64_t off = 0, size = 0;
};
static thread_local Reads t_reads; // the file reads of the buffer this thread runs (the reads of a parallel run count as one wall time)
struct CounterWrite {
	int64_t  t  = 0;
	uint64_t cb = 0;
	Reads    r;
};
struct Rec {
	int64_t     t0    = 0;
	bool        asked = false;
	std::string gpu;
};
static std::mutex                                                g_mu;
static CounterWrite                                              g_cw[256]; // under g_mu
static std::unordered_map<uint64_t, std::pair<int64_t, uint64_t>> g_aw;     // under g_mu: address -> (time, buffer) of the last APR address write
static std::map<std::pair<uint64_t, size_t>, Rec>                g_wait;   // under g_mu: (buffer, command) -> its first unmet check
static std::atomic<uint64_t> g_lines {0};
static std::atomic<uint64_t> g_kn[4] {}, g_kms[4] {}; // by the last writer: 0 APR counter write, 1 APR address write, 2 GPU job, 3 none seen
static std::atomic<uint64_t> g_wn {0}, g_wamm {0}, g_wns {0}, g_wmax {0};
static std::atomic<uint64_t> g_rn {0}, g_rbytes {0}, g_rns {0}, g_rmax {0}, g_rslow {0};
static std::atomic<int64_t>  g_last {0};
static void amax(std::atomic<uint64_t>& a, uint64_t v) {
	uint64_t o = a.load();
	while (v > o && !a.compare_exchange_weak(o, v)) {}
}
static void summary(int64_t now) {
	int64_t l = g_last.load();
	if (l == 0) {
		g_last.compare_exchange_strong(l, now);
		return;
	}
	if (now - l < 10'000 * kMs || !g_last.compare_exchange_strong(l, now)) return;
	const uint64_t wn = g_wn.exchange(0), wamm = g_wamm.exchange(0), wns = g_wns.exchange(0), wmax = g_wmax.exchange(0);
	uint64_t       kn[4], kms[4];
	for (int k = 0; k < 4; k++) kn[k] = g_kn[k].exchange(0), kms[k] = g_kms[k].exchange(0);
	const uint64_t rn = g_rn.exchange(0), rb = g_rbytes.exchange(0), rns = g_rns.exchange(0), rmax = g_rmax.exchange(0), rslow = g_rslow.exchange(0);
	std::fprintf(stderr,
	             "[bc5] exp 0451 (tag aw451): %.1f s, the last %.1f s: buffer waits of 100 ms or more ended %" PRIu64 " (%" PRIu64 " in buffers with AMM commands; %.1f ms in all, "
	             "longest %.1f ms); by the last writer: APR counter write %" PRIu64 " (%" PRIu64 " ms), APR address write %" PRIu64 " (%" PRIu64 " ms), GPU job %" PRIu64
	             " (%" PRIu64 " ms), none seen %" PRIu64 " (%" PRIu64 " ms); package reads %" PRIu64 ", %.1f MiB, avg %.2f ms, longest %.1f ms, %" PRIu64 " of 20 ms or more\n",
	             static_cast<double>(now - g_t0) / 1e9, static_cast<double>(now - l) / 1e9, wn, wamm, static_cast<double>(wns) / 1e6, static_cast<double>(wmax) / 1e6,
	             kn[0], kms[0], kn[1], kms[1], kn[2], kms[2], kn[3], kms[3], rn, static_cast<double>(rb) / 1048576.0,
	             rn == 0 ? 0.0 : static_cast<double>(rns) / 1e6 / static_cast<double>(rn), static_cast<double>(rmax) / 1e6, rslow);
}
// one package read (ReadHostFileToGuest, ReadHostFileToHost)
struct ReadTime {
	const int64_t  t0;
	const uint64_t size;
	explicit ReadTime(uint64_t s): t0(on() ? ns() : 0), size(s) {}
	~ReadTime() {
		if (t0 == 0) return;
		const int64_t  now = ns();
		const uint64_t w   = static_cast<uint64_t>(now - t0);
		g_rn++, g_rbytes += size, g_rns += w;
		amax(g_rmax, w);
		if (w >= 20 * kMs) g_rslow++;
		summary(now);
	}
};
// a ReadFile command, or a parallel run of them, in RunOrderedAprCommands: the buffer's reads on this thread
struct ReadRun {
	const uint64_t                     cb;
	const CommandBufferState&          st;
	const std::vector<OrderedCommand>& ord;
	const size_t                       pos0;
	const size_t&                      pos;
	const int64_t                      t0;
	ReadRun(uint64_t c, const CommandBufferState& s, const std::vector<OrderedCommand>& o, const size_t& p): cb(c), st(s), ord(o), pos0(p), pos(p), t0(on() ? ns() : 0) {}
	~ReadRun() {
		if (t0 == 0) return;
		const int64_t w = ns() - t0;
		if (t_reads.cb != cb) t_reads = Reads {}, t_reads.cb = cb;
		for (size_t i = pos0; i <= pos && i < ord.size(); i++) {
			if (ord[i].kind != CommandKind::ReadFile || ord[i].index >= st.read_file_commands.size()) continue;
			const auto& c = st.read_file_commands[ord[i].index];
			t_reads.n++, t_reads.bytes += c.size, t_reads.file = c.file_id, t_reads.off = c.file_offset, t_reads.size = c.size;
		}
		t_reads.wall += w;
		t_reads.max = std::max(t_reads.max, w);
	}
};
static void counter_wrote(uint32_t counter, uint64_t cb) {
	if (!on()) return;
	const int64_t   now = ns();
	std::lock_guard lk(g_mu);
	g_cw[counter & 255u] = {now, cb, t_reads.cb == cb ? t_reads : Reads {}};
}
static void address_wrote(uint64_t address, uint64_t cb) {
	if (!on()) return;
	const int64_t   now = ns();
	std::lock_guard lk(g_mu);
	if (g_aw.size() > 65536) g_aw.clear();
	g_aw[address] = {now, cb};
}
// kind 0: WaitOnAddress (what = the address); kind 1: a counter wait (what = the counter)
static void wait(uint64_t cb, size_t pos, size_t total, int kind, uint64_t what, uint64_t value, unsigned op, bool met, const CommandBufferState& st) {
	if (!on()) return;
	const int64_t    now = ns();
	std::unique_lock lk(g_mu);
	if (!met) {
		if (g_wait.size() > 4096) g_wait.clear();
		auto [it, fresh] = g_wait.try_emplace({cb, pos});
		if (fresh) {
			it->second.t0 = now;
			return;
		}
		if (kind == 0 && !it->second.asked && now - it->second.t0 >= 100 * kMs && bc5_aw451_gpu_writers != nullptr) {
			it->second.asked = true;
			lk.unlock();
			char         buf[768] = "";
			const size_t n        = bc5_aw451_gpu_writers(what, buf, sizeof buf);
			lk.lock();
			const auto j = g_wait.find({cb, pos});
			if (j != g_wait.end() && n != 0) j->second.gpu = buf;
		}
		return;
	}
	const auto it = g_wait.find({cb, pos});
	if (it == g_wait.end()) {
		lk.unlock();
		summary(now);
		return;
	}
	const Rec r = it->second;
	g_wait.erase(it);
	const int64_t dur = now - r.t0;
	if (dur < 100 * kMs) {
		lk.unlock();
		summary(now);
		return;
	}
	int  k        = 3;
	char wr[1400] = "";
	if (kind == 1) {
		const CounterWrite c = g_cw[what & 255u];
		if (c.t != 0 && c.t >= r.t0) {
			k = 0;
			std::snprintf(wr, sizeof wr,
			              "an APR counter write by buffer 0x%016" PRIx64 " %.1f ms before the pass; that buffer's reads on its thread: %" PRIu64 ", %.2f MiB, %.1f ms in all, "
			              "longest %.1f ms, the last file %u +0x%" PRIx64 " size 0x%" PRIx64,
			              c.cb, static_cast<double>(now - c.t) / 1e6, c.r.n, static_cast<double>(c.r.bytes) / 1048576.0, static_cast<double>(c.r.wall) / 1e6,
			              static_cast<double>(c.r.max) / 1e6, c.r.file, c.r.off, c.r.size);
		} else {
			std::snprintf(wr, sizeof wr, "none seen: no APR counter write during the wait (the last one %s%.1f ms before it began)", c.t == 0 ? "never; " : "",
			              c.t == 0 ? 0.0 : static_cast<double>(r.t0 - c.t) / 1e6);
		}
	} else {
		const auto a = g_aw.find(what);
		if (a != g_aw.end() && a->second.first >= r.t0) {
			k = 1;
			std::snprintf(wr, sizeof wr, "an APR address write by buffer 0x%016" PRIx64 " %.1f ms before the pass", a->second.second, static_cast<double>(now - a->second.first) / 1e6);
		} else if (!r.gpu.empty()) {
			k = 2;
		} else {
			std::snprintf(wr, sizeof wr, "none seen: no APR write and %s (a CPU write, or a GPU job not yet submitted)",
			              r.asked ? "no GPU job in flight writing it at +100 ms" : "the unit not asked");
		}
	}
	lk.unlock();
	if (k == 2) {
		char         now_w[768] = "";
		const size_t n          = bc5_aw451_gpu_writers != nullptr ? bc5_aw451_gpu_writers(what, now_w, sizeof now_w) : 0;
		std::snprintf(wr, sizeof wr, "GPU: at +100 ms in flight and writing it: %s; at the pass: %s", r.gpu.c_str(), n == 0 ? "none in flight" : now_w);
	}
	const bool amm = !st.amm_map_commands.empty();
	g_wn++, g_wns += static_cast<uint64_t>(dur), g_kn[k]++, g_kms[k] += static_cast<uint64_t>(dur / kMs);
	if (amm) g_wamm++;
	amax(g_wmax, static_cast<uint64_t>(dur));
	const uint64_t line = ++g_lines;
	if (line <= 3000) {
		uint64_t cur = 0;
		if (kind == 0 && !AprShared::ReadGuest(what, &cur)) cur = ~uint64_t {0};
		if (kind == 0)
			std::fprintf(stderr, "[bc5] exp 0451 (tag aw451): wait #%" PRIu64 " at %.3f s: buffer 0x%016" PRIx64 " command %zu of %zu (%zu AMM commands, %zu reads): address 0x%016" PRIx64
			             " op %u for 0x%" PRIx64 " (now 0x%" PRIx64 "): %.1f ms; last writer: %s\n",
			             line, static_cast<double>(now - g_t0) / 1e9, cb, pos, total, st.amm_map_commands.size(), st.read_file_commands.size(), what, op, value, cur,
			             static_cast<double>(dur) / 1e6, wr);
		else
			std::fprintf(stderr, "[bc5] exp 0451 (tag aw451): wait #%" PRIu64 " at %.3f s: buffer 0x%016" PRIx64 " command %zu of %zu (%zu AMM commands, %zu reads): counter %u compare %u for 0x%" PRIx64
			             ": %.1f ms; last writer: %s\n",
			             line, static_cast<double>(now - g_t0) / 1e9, cb, pos, total, st.amm_map_commands.size(), st.read_file_commands.size(), static_cast<unsigned>(what), op, value,
			             static_cast<double>(dur) / 1e6, wr);
		if (line == 3000) std::fprintf(stderr, "[bc5] exp 0451 (tag aw451): 3000 wait lines: only the 10-s summaries from here\n");
	}
	summary(now);
}
} // namespace aw451
#endif
'''

# ---- the helpers, before the first user (RunAprReadsInParallel precedes RunOrderedAprCommands)
sub("// Runs ordered[begin, end) (all ReadFile) on AprParallelReads() threads.",
    HELPERS + "// Runs ordered[begin, end) (all ReadFile) on AprParallelReads() threads.")

# ---- WaitOnAddress in RunOrderedAprCommands
sub("""				const auto& command = state.wait_address_commands[entry.index];
				if (!AprWaitSatisfied(command)) {""",
    """				const auto& command = state.wait_address_commands[entry.index];
				const bool  aw451_met = AprWaitSatisfied(command); // exp 0451 (tag aw451): one check, as before
#ifndef BC5_LEAN
				aw451::wait(command_buffer, pos, ordered.size(), 0, command.address, command.value, static_cast<unsigned>(command.op), aw451_met, state); // exp 0451 (tag aw451)
#endif
				if (!aw451_met) {""")

# ---- the counter commands
sub("""				const int   run     = Bc5RunCounterCommand0401(command);
""", """				const int   run     = Bc5RunCounterCommand0401(command);
#ifndef BC5_LEAN // exp 0451 (tag aw451)
				if (command.kind == 1) aw451::wait(command_buffer, pos, ordered.size(), 1, command.counter, command.value, static_cast<unsigned>(command.compare), run != 1, state);
				else if (command.kind == 0 && run == 0) aw451::counter_wrote(command.counter, command_buffer);
				else if (run == 0) aw451::address_wrote(command.address, command_buffer);
#endif
""")

# ---- APR address writes
sub("""				const bool  written = AprShared::WriteGuest(command.address, command.value);
""", """				const bool  written = AprShared::WriteGuest(command.address, command.value);
#ifndef BC5_LEAN
				if (written) aw451::address_wrote(command.address, command_buffer); // exp 0451 (tag aw451)
#endif
""")

# ---- the buffer's reads (a single read or a parallel run)
sub("""			case CommandKind::ReadFile: {
#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ls451): a file read for the loading-stall catcher
""", """			case CommandKind::ReadFile: {
#ifndef BC5_LEAN
				aw451::ReadRun aw451_rr(command_buffer, state, ordered, pos); // exp 0451 (tag aw451)
#endif
#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ls451): a file read for the loading-stall catcher
""")

# ---- every package read
sub("""	bc5::load_stat::Scope ls_scope(bc5::load_stat::kAprRead); // experiment 0415 (ls415)
""", """	bc5::load_stat::Scope ls_scope(bc5::load_stat::kAprRead); // experiment 0415 (ls415)
#ifndef BC5_LEAN
	aw451::ReadTime aw451_rt(size); // exp 0451 (tag aw451)
#endif
""", count=2)

open(out, "wb").write(t.encode("utf-8"))
print("mkaw451a: ok")
