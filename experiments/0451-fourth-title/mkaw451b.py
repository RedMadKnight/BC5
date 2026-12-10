# BC5 exp 0451 (tag aw451, c15): the writer catcher, libAmpr.cpp after mkaq451a.py (normal only, under
# BC5_0451_AMM_WAITLOG=1 like the rest of aw451).
# usage: python3 -I mkaw451b.py <src/libs/libAmpr.cpp after mkaq451a.py> <out>
#
# c14t4k: almost every long AMM wait was a counter wait that ended 0.0-0.1 ms after an APR counter write by a
# counter-only buffer. Whether that buffer came late from the title or sat in our queue was not logged. Now, for
# every buffer with a counter write submitted through q451's path, the catcher keeps: its submit time, the queue it
# went to and the buffers ahead of it there, and its first run. A counter wait's line then gives, for the writer:
# submitted N ms before the pass to queue Q with A buffers ahead, first run R ms after its submit.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, count=1):
    global t
    assert t.count(old) == count, "not exactly %d: %s (%d)" % (count, old[:90], t.count(old))
    t = t.replace(old, new)


sub("""struct CounterWrite {
	int64_t  t  = 0;
	uint64_t cb = 0;
	Reads    r;
};""", """struct Sub { // c15: a buffer with a counter write, at its submit
	int64_t t = 0, t_run = 0;
	size_t  q = SIZE_MAX, ahead = 0;
};
struct CounterWrite {
	int64_t  t  = 0;
	uint64_t cb = 0;
	Reads    r;
	Sub      s; // c15
};""")

sub("""static std::atomic<uint64_t> g_lines {0};
""", """static std::atomic<uint64_t> g_lines {0};
static std::unordered_map<uint64_t, Sub> g_sub; // under g_mu, c15: buffer -> its submit
static void submitted(uint64_t cb, size_t q, size_t ahead, const CommandBufferState& st) {
	if (!on()) return;
	bool writes = false;
	for (const auto& c: st.bc5_counter_commands)
		if (c.kind == 0) {
			writes = true;
			break;
		}
	if (!writes) return;
	const int64_t   now = ns();
	std::lock_guard lk(g_mu);
	if (g_sub.size() > 16384) g_sub.clear();
	g_sub[cb] = {now, 0, q, ahead};
}
static void run_start(uint64_t cb) {
	if (!on()) return;
	const int64_t   now = ns();
	std::lock_guard lk(g_mu);
	if (auto it = g_sub.find(cb); it != g_sub.end() && it->second.t_run == 0) it->second.t_run = now;
}
""")

sub("""	g_cw[counter & 255u] = {now, cb, t_reads.cb == cb ? t_reads : Reads {}};""",
    """	Sub s {};
	if (auto it = g_sub.find(cb); it != g_sub.end()) s = it->second, g_sub.erase(it); // c15
	g_cw[counter & 255u] = {now, cb, t_reads.cb == cb ? t_reads : Reads {}, s};""")

sub("""			              "longest %.1f ms, the last file %u +0x%" PRIx64 " size 0x%" PRIx64,
			              c.cb, static_cast<double>(now - c.t) / 1e6, c.r.n, static_cast<double>(c.r.bytes) / 1048576.0, static_cast<double>(c.r.wall) / 1e6,
			              static_cast<double>(c.r.max) / 1e6, c.r.file, c.r.off, c.r.size);""",
    """			              "longest %.1f ms, the last file %u +0x%" PRIx64 " size 0x%" PRIx64 "; %s",
			              c.cb, static_cast<double>(now - c.t) / 1e6, c.r.n, static_cast<double>(c.r.bytes) / 1048576.0, static_cast<double>(c.r.wall) / 1e6,
			              static_cast<double>(c.r.max) / 1e6, c.r.file, c.r.off, c.r.size, [&c, &r, now] {
				              static thread_local char b[256];
				              if (c.s.t == 0) std::snprintf(b, sizeof b, "its submit not seen (not through q451's path)");
				              else
					              std::snprintf(b, sizeof b, "submitted %.1f ms before the pass (%s the wait began) to queue %zu%s with %zu buffers ahead; first run %.1f ms after its submit",
					                            static_cast<double>(now - c.s.t) / 1e6, c.s.t >= r.t0 ? "after" : "before", c.s.q, c.s.q >= APR_AMM_QUEUE ? " (AMM)" : "", c.s.ahead,
					                            c.s.t_run == 0 ? -1.0 : static_cast<double>(c.s.t_run - c.s.t) / 1e6);
				              return static_cast<const char*>(b);
			              }());""")

# the hooks: q451's submit and the first run of a buffer
sub("""		auto&        oq  = g_apr_parked[own];
""", """		auto&        oq  = g_apr_parked[own];
#ifndef BC5_LEAN
		aw451::submitted(command_buffer, own, oq.size(), state); // exp 0451 (tag aw451, c15)
#endif
""")
sub("""	(void)command_buffer;
	// exp 0451 (tag ar451): AR451_STOP below logs where a buffer stops
""", """	(void)command_buffer;
#ifndef BC5_LEAN
	if (*next == 0) aw451::run_start(command_buffer); // exp 0451 (tag aw451, c15)
#endif
	// exp 0451 (tag ar451): AR451_STOP below logs where a buffer stops
""")

open(out, "wb").write(t.encode("utf-8"))
print("mkaw451b: ok")
