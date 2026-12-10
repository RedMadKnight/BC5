# BC5 exp 0451 (tag aw451, c16): what stood ahead of a counter writer, libAmpr.cpp after mkaw451b.py (normal only,
# under BC5_0451_AMM_WAITLOG=1 like the rest of aw451).
# usage: python3 -I mkaw451c.py <src/libs/libAmpr.cpp after mkaw451b.py> <out>
#
# c15 and c15pm: the writer of a long counter wait sat in APR queue 1 behind 10-15 buffers and first ran 5-13 s after
# its submit. Whether those buffers were slow reads or stood at waits of their own was not logged. Now:
#   - at a counter writer's submit, the first 16 buffers ahead of it in its queue are kept (buffer, the command it is
#     at, its commands, reads and waits);
#   - every buffer's run is kept (first run, its reads: count, bytes, wall time, longest; its waits that were not met
#     at the first check: count, time, the longest and what it waited on; the last activity);
#   - a long counter wait's line gets a second line: the writer and each buffer ahead of it, with that record, and for
#     a buffer still at a wait at the pass, which command and how long. The waiting buffer itself is marked if it is
#     among them.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, count=1):
    global t
    assert t.count(old) == count, "not exactly %d: %s (%d)" % (count, old[:90], t.count(old))
    t = t.replace(old, new)


# ---- the ahead record in Sub
sub("struct Sub { // c15: a buffer with a counter write, at its submit\n"
    "\tint64_t t = 0, t_run = 0;\n"
    "\tsize_t  q = SIZE_MAX, ahead = 0;\n"
    "};\n",
    r'''struct Ahead { // c16: a buffer ahead of a counter writer in its queue, at the writer's submit
	uint64_t cb = 0;
	uint32_t next = 0, total = 0, reads = 0, waits = 0;
};
struct Sub { // c15: a buffer with a counter write, at its submit
	int64_t            t = 0, t_run = 0;
	size_t             q = SIZE_MAX, ahead = 0;
	std::vector<Ahead> a; // c16: the first 16 ahead of it
};
''')

# ---- every buffer's run record, next to g_sub
sub("static std::unordered_map<uint64_t, Sub> g_sub; // under g_mu, c15: buffer -> its submit\n",
    r'''static std::unordered_map<uint64_t, Sub> g_sub; // under g_mu, c15: buffer -> its submit
struct Life { // c16: one buffer's run, under g_mu
	int64_t  t_run = 0, t_last = 0;
	uint64_t rn = 0, rbytes = 0, wn = 0;
	int64_t  rwall = 0, rmax = 0, wns = 0, wmax = 0;
	int      wkind = -1;
	uint64_t wwhat = 0;
	size_t   wpos  = 0;
};
static std::unordered_map<uint64_t, Life> g_life; // under g_mu
static Life& life(uint64_t cb) { // under g_mu
	if (g_life.size() > 65536) g_life.clear();
	return g_life[cb];
}
''')

# ---- submitted(): keep the buffers ahead
sub("static void submitted(uint64_t cb, size_t q, size_t ahead, const CommandBufferState& st) {\n"
    "\tif (!on()) return;\n",
    "template <class Q>\n"
    "static void submitted(uint64_t cb, size_t q, const Q& oq, const CommandBufferState& st) { // c16: the queue itself\n"
    "\tif (!on()) return;\n"
    "\tconst size_t ahead = oq.size();\n")
sub("\tg_sub[cb] = {now, 0, q, ahead};\n",
    r'''	Sub s {now, 0, q, ahead, {}};
	for (const auto& p: oq) { // c16: under the queue's lock, as the caller holds it
		if (s.a.size() >= 16) break;
		Ahead x;
		x.cb    = p.command_buffer;
		x.next  = static_cast<uint32_t>(p.next);
		x.total = static_cast<uint32_t>(p.ordered.size());
		x.reads = static_cast<uint32_t>(p.state.read_file_commands.size());
		x.waits = static_cast<uint32_t>(p.state.wait_address_commands.size());
		for (const auto& c: p.state.bc5_counter_commands)
			if (c.kind == 1) x.waits++;
		s.a.push_back(x);
	}
	g_sub[cb] = std::move(s);
''')
sub("\t\taw451::submitted(command_buffer, own, oq.size(), state); // exp 0451 (tag aw451, c15)\n",
    "\t\taw451::submitted(command_buffer, own, oq, state); // exp 0451 (tag aw451, c15, c16)\n")

# ---- run_start(): every buffer's first run
sub("\tif (auto it = g_sub.find(cb); it != g_sub.end() && it->second.t_run == 0) it->second.t_run = now;\n}\n",
    "\tif (auto it = g_sub.find(cb); it != g_sub.end() && it->second.t_run == 0) it->second.t_run = now;\n"
    "\tLife& l = life(cb); // c16\n"
    "\tif (l.t_run == 0) l.t_run = now;\n"
    "\tl.t_last = now;\n"
    "}\n")

# ---- the reads of a run
sub("\t\tt_reads.max = std::max(t_reads.max, w);\n\t}\n};\n",
    r'''		t_reads.max = std::max(t_reads.max, w);
		uint64_t n = 0, b = 0; // c16: this run's reads in the buffer's record
		for (size_t i = pos0; i <= pos && i < ord.size(); i++)
			if (ord[i].kind == CommandKind::ReadFile && ord[i].index < st.read_file_commands.size()) n++, b += st.read_file_commands[ord[i].index].size;
		std::lock_guard lk(g_mu);
		Life&           l = life(cb);
		l.rn += n, l.rbytes += b, l.rwall += w, l.rmax = std::max(l.rmax, w), l.t_last = ns();
	}
};
''')

# ---- the waits of a buffer (those not met at the first check), in wait() under g_mu
sub("\tconst Rec r = it->second;\n\tg_wait.erase(it);\n\tconst int64_t dur = now - r.t0;\n",
    r'''	const Rec r = it->second;
	g_wait.erase(it);
	const int64_t dur = now - r.t0;
	{ // c16: the buffer's record
		Life& l = life(cb);
		l.wn++, l.wns += dur, l.t_last = now;
		if (dur > l.wmax) l.wmax = dur, l.wkind = kind, l.wwhat = what, l.wpos = pos;
	}
''')

# ---- the text: the writer and the buffers ahead of it (under g_mu)
AHEAD = r'''static std::string ahead_text(const CounterWrite& c, uint64_t waiter, int64_t now) { // c16, under g_mu
	if (c.s.t == 0) return {};
	std::string o;
	char        b[512];
	auto        one = [&](const char* who, uint64_t cb, const Ahead* x) {
        std::snprintf(b, sizeof b, "%s0x%016" PRIx64 "%s", who, cb, cb == waiter ? " (the waiting buffer)" : "");
        o += b;
        if (x != nullptr) {
            std::snprintf(b, sizeof b, " (at command %u of %u, %u reads, %u waits at the writer's submit)", x->next, x->total, x->reads, x->waits);
            o += b;
        }
        const auto it = g_life.find(cb);
        if (it == g_life.end() || it->second.t_run == 0) {
            o += ": not run (or its record cleared)";
            return;
        }
        const Life& l = it->second;
        std::snprintf(b, sizeof b, ": first run %+.1f ms from the writer's submit; reads %" PRIu64 " (%.2f MiB, %.1f ms, longest %.1f ms); waits not met at once %" PRIu64 " (%.1f ms",
                      static_cast<double>(l.t_run - c.s.t) / 1e6, l.rn, static_cast<double>(l.rbytes) / 1048576.0, static_cast<double>(l.rwall) / 1e6, static_cast<double>(l.rmax) / 1e6, l.wn,
                      static_cast<double>(l.wns) / 1e6);
        o += b;
        if (l.wn != 0) {
            if (l.wkind == 1) std::snprintf(b, sizeof b, ", longest %.1f ms at command %zu on counter %u", static_cast<double>(l.wmax) / 1e6, l.wpos, static_cast<unsigned>(l.wwhat));
            else std::snprintf(b, sizeof b, ", longest %.1f ms at command %zu on address 0x%" PRIx64, static_cast<double>(l.wmax) / 1e6, l.wpos, l.wwhat);
            o += b;
        }
        o += ")";
        const auto w = g_wait.lower_bound({cb, size_t {0}});
        if (w != g_wait.end() && w->first.first == cb) std::snprintf(b, sizeof b, "; at a wait now: command %zu for %.1f ms", w->first.second, static_cast<double>(now - w->second.t0) / 1e6);
        else std::snprintf(b, sizeof b, "; last active %.1f ms before the pass", static_cast<double>(now - l.t_last) / 1e6);
        o += b;
	};
	std::snprintf(b, sizeof b, "the writer and the buffers ahead of it in queue %zu at its submit (%zu, the first %zu): ", c.s.q, c.s.ahead, c.s.a.size());
	o += b;
	one("writer ", c.cb, nullptr);
	for (const Ahead& x: c.s.a) {
		o += " | ";
		one("", x.cb, &x);
	}
	return o;
}
// kind 0: WaitOnAddress (what = the address); kind 1: a counter wait (what = the counter)
'''
sub("// kind 0: WaitOnAddress (what = the address); kind 1: a counter wait (what = the counter)\n", AHEAD)
sub('\tchar wr[1400] = "";\n', '\tchar        wr[1400] = "";\n\tstd::string ahead_s; // c16\n')
sub("\t\t\t\t              return static_cast<const char*>(b);\n\t\t\t              }());\n",
    "\t\t\t\t              return static_cast<const char*>(b);\n\t\t\t              }());\n"
    "\t\t\tahead_s = ahead_text(c, cb, now); // c16\n")
sub('\t\tif (line == 3000) std::fprintf(stderr, "[bc5] exp 0451 (tag aw451): 3000 wait lines: only the 10-s summaries from here\\n");\n',
    '\t\tif (!ahead_s.empty()) std::fprintf(stderr, "[bc5] exp 0451 (tag aw451c): wait #%" PRIu64 ": %s\\n", line, ahead_s.c_str()); // c16\n'
    '\t\tif (line == 3000) std::fprintf(stderr, "[bc5] exp 0451 (tag aw451): 3000 wait lines: only the 10-s summaries from here\\n");\n')

open(out, "wb").write(t.encode("utf-8"))
print("mkaw451c: ok")
