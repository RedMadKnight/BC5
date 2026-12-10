#!/usr/bin/env python3
# exp 0454 (tag rf454): build d4 = d3 + the replay rule on the unit src/libs/bc5LleAgc.cpp (after mkd454.py: 0e66d16d).
# Exact replacements; each must match once, or nothing is written.
#
# Why (RUNS.md, d3 run L1): 439 of 457 step-backs of the second title's PushBuffer fence were the soft CP's replay
# writing an old value (dword 159 of a dcb), and 967 of 1,625 CPU writes of the fence re-wrote a value the GPU had
# already written: the replay performed RELEASE_MEMs the GPU had run, because their marks said "not run". The PS5 has
# one CP: a command buffer's packet is performed once, by the CP.
#
# rf454, BC5_0454_REPLAY_FILTERED_ONLY=1 (the fix; off in code, on only with "1"; normal and lean): the soft CP's
# execute() keeps every packet that has a mark as it is today (mark 1: the GPU ran it, its memory side is skipped;
# mark 0: BC5's filter took it off the GPU image of that job, the CPU performs it). A packet the replay reaches with
# marks present for its job but NO entry covering the packet's address ("mark missing") is the GPU's: its memory side
# (RELEASE_MEM/EOP data, WRITE_DATA, COPY_DATA, ATOMIC_MEM, waits, MEM_SEMAPHORE, COND_WRITE) is not performed on the
# CPU; its interrupt/EOP host events still fire (release_mem/event_write_eop with write=false), as for a mark 1.
# Exceptions, as today:
#   - a replay with no marks at all (t_gpu_done empty: no GPU submission, or a failed one, tr448f) runs whole;
#   - the target of an INDIRECT_BUFFER packet the filter took off the GPU (mark 0) is the CPU's whole: inside it a
#     packet without an entry is performed (thread-local flag across indirect_buffer()).
# The backend is not changed: the filter's per-job list of NOP-ed packets is exactly "covered by the job's marks and
# marked 0" (survey(): a type-3 packet whose filtered copy is still type 3 and not NOP is marked 1; every other one of
# the job's packets is one the filter NOP-ed), for the main buffer, fl439's flat segments and every copied or in-place
# piece (r.nested). So "listed" = covered and 0, "not listed" = covered and 1, or not covered at all.
#
# Catcher (normal only, compiled out of lean): the first 64 "mark missing" memory packets, then every 4096th, one line
# each, naming why the packet has no mark: the replayed buffer (address, dwords, depth, kind), the packet's offset,
# the marks present (count) and the nearest entries: one of the same length at another address ("a copy: the marks
# are keyed by another address"), one overlapping the buffer only in part ("a piece/segment boundary"), else none.
# lw454 (normal only) now labels each CPU write "ran-on-gpu" / "filter-took-it-off" / "mark-missing" /
# "unmarked-replay", and names the writing thread (cw107's 12-byte buffer made pthread_getname_np fail: ERANGE).
# usage: mkf454.py <bc5LleAgc.cpp after mkd454.py> [--check]
import hashlib
import sys

path = sys.argv[1]
check = "--check" in sys.argv[2:]
src = open(path, "rb").read().decode("utf-8")
md5 = hashlib.md5(src.encode("utf-8")).hexdigest()[:8]
if md5 != "0e66d16d":
    sys.exit("mkf454: unit md5 %s, not 0e66d16d (d3 = bake 0453 + mkd454.py)" % md5)
T = "\t"
R = []

# 1. the switch, the mark lookup with "no entry", the flag, the counts and the catcher, beside gpu_packet_done
R.append(("static bool gpu_packet_done(const uint32_t* pkt) {\n",
"""// exp 0454 (tag rf454): see mkf454.py. BC5_0454_REPLAY_FILTERED_ONLY (std::getenv; off unless "1"; lean too)
static bool rf454_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0454_REPLAY_FILTERED_ONLY");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0454 (tag rf454): BC5_0454_REPLAY_FILTERED_ONLY=%d (1: the soft CP performs a packet's memory side only where the job's marks say the filter took it off the GPU)\\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static thread_local bool         t_rf454_cpu_ib = false; // inside the target of an INDIRECT_BUFFER the filter took off the GPU
static std::atomic<uint64_t>     g_rf454_left {0}, g_rf454_kept_ib {0};
// -1: no entry covers the packet (mark missing), 0: the filter took it off the GPU, 1: the GPU ran it
static int gpu_packet_mark(const uint32_t* pkt) {
	for (const auto& g: t_gpu_done) {
		if (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0 ? 1 : 0;
	}
	return -1;
}
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_rf454_missing {0};
static void rf454_catch(const uint32_t* buf, uint32_t n, uint32_t i, int depth, uint32_t op, bool left) {
	const uint64_t k = g_rf454_missing.fetch_add(1, std::memory_order_relaxed);
	if (k >= 64 && (k & 4095u) != 0) return;
	const GpuDone* same = nullptr; const GpuDone* part = nullptr;
	for (const auto& g: t_gpu_done) {
		if (same == nullptr && g.done.size() == n && g.buf != buf) same = &g;
		if (part == nullptr && g.buf < buf + n && buf < g.buf + g.done.size()) part = &g;
	}
	const char* why = same != nullptr ? "an entry of the same length at another address: a copy, the marks are keyed by another address"
	                : part != nullptr ? "an entry overlaps the buffer only in part: a piece or segment boundary"
	                                  : "no entry of this buffer at all";
	std::fprintf(stderr, "[bc5] exp 0454 (tag rf454): mark missing #%llu: op 0x%02x at %u of buffer %p (%u dwords, depth %d, top %p %u dwords, kind %s, replay of submit %llu), %zu entries; %s%s; %s\\n",
	             static_cast<unsigned long long>(k), op, i, static_cast<const void*>(buf), n, depth, static_cast<const void*>(t_cur_buf), t_cur_n,
	             t_cur_kind != nullptr ? t_cur_kind : "?", static_cast<unsigned long long>(g_submits.load()), t_gpu_done.size(), why,
	             same != nullptr ? [&] { static thread_local char b[64]; std::snprintf(b, sizeof b, " (%p)", static_cast<const void*>(same->buf)); return b; }()
	                             : part != nullptr ? [&] { static thread_local char b[80]; std::snprintf(b, sizeof b, " (%p, %zu dwords)", static_cast<const void*>(part->buf), part->done.size()); return b; }() : "",
	             left ? "left to the GPU (rf454 on)" : "performed on the CPU (rf454 off)");
}
#endif
static bool gpu_packet_done(const uint32_t* pkt) {
""", 1))

# 2. execute(): the class of each packet; rf454 leaves a mark-missing packet's memory side to the GPU
R.append((T + T + "const bool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454)\n"
          + T + T + "t_lw454_pkt = buf + i;\n"
          + T + T + "t_lw454_gpu = t_gpu_done.empty() ? 2 : (done ? 1 : 0);\n"
          "#endif\n",
          T + T + "const int mk = t_gpu_done.empty() ? 2 : gpu_packet_mark(buf + i); // exp 0454 (tag rf454): 1 ran, 0 taken off, -1 no entry, 2 no marks\n"
          + T + T + "bool done = mk == 1; // this packet ran on the real GPU\n"
          + T + T + "if (mk == -1 && !t_rf454_cpu_ib) { // exp 0454 (tag rf454): a mark missing\n"
          + T + T + T + "const uint32_t h3 = buf[i];\n"
          + T + T + T + "const uint32_t o3 = (h3 >> 8u) & 0xffu;\n"
          + T + T + T + "const bool mem = (h3 >> 30u) == 3 && (o3 == 0x49u || o3 == 0x47u || o3 == 0x37u || o3 == 0x40u || o3 == 0x1eu || o3 == 0x3cu || o3 == 0x93u || o3 == 0x39u || o3 == 0x45u);\n"
          + T + T + T + "if (mem && rf454_on() && !t_replay_failed) { done = true; g_rf454_left.fetch_add(1, std::memory_order_relaxed); }\n"
          "#ifndef BC5_LEAN\n"
          + T + T + T + "if (mem) rf454_catch(buf, num_dwords, i, depth, o3, done);\n"
          + T + T + T + "if (mem && done) { const uint64_t c = g_rf454_left.load(std::memory_order_relaxed); if ((c & (c - 1)) == 0) std::fprintf(stderr, \"[bc5] exp 0454 (tag rf454): %llu mark-missing memory packets left to the GPU; %llu INDIRECT_BUFFERs the filter took off replayed whole\\n\", static_cast<unsigned long long>(c), static_cast<unsigned long long>(g_rf454_kept_ib.load())); }\n"
          "#endif\n"
          + T + T + "}\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454)\n"
          + T + T + "t_lw454_pkt = buf + i;\n"
          + T + T + "t_lw454_gpu = mk == 2 ? 2 : (mk == 1 ? 1 : (mk == 0 ? 0 : (t_rf454_cpu_ib ? 4 : 3)));\n"
          "#endif\n", 1))

# 3. the target of an INDIRECT_BUFFER the filter took off the GPU is the CPU's whole
R.append((T + T + T + T + "case IT_INDIRECT_BUFFER_CNST:\n"
          + T + T + T + T + T + "if (indirect_buffer(p, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n"
          + T + T + T + T + T + "break;\n",
          T + T + T + T + "case IT_INDIRECT_BUFFER_CNST: {\n"
          + T + T + T + T + T + "const bool rf_save = t_rf454_cpu_ib; // exp 0454 (tag rf454)\n"
          + T + T + T + T + T + "if (mk == 0) { t_rf454_cpu_ib = true; g_rf454_kept_ib.fetch_add(1, std::memory_order_relaxed); }\n"
          + T + T + T + T + T + "const bool chain_end = indirect_buffer(p, depth);\n"
          + T + T + T + T + T + "t_rf454_cpu_ib = rf_save;\n"
          + T + T + T + T + T + "if (chain_end) return; // exp 0439 (tag ib439): a chain ends this buffer\n"
          + T + T + T + T + T + "break;\n"
          + T + T + T + T + "}\n", 1))

# 4. lw454: the thread's name (a 16-byte buffer) and the new labels
R.append((T + "if (g_lw454_hook != nullptr) g_lw454_hook(addr, value, site, e.thr); // exp 0454 (tag lw454)\n",
          T + "if (g_lw454_hook != nullptr) { char tn[16] = {}; pthread_getname_np(pthread_self(), tn, sizeof tn); g_lw454_hook(addr, value, site, tn); } // exp 0454 (tag lw454; rf454: 16 bytes)\n", 1))
R.append(("t_lw454_gpu == 1 ? \"ran-on-gpu\" : (t_lw454_gpu == 0 ? \"taken-off-gpu\" : \"unmarked-replay\"));\n",
          "t_lw454_gpu == 1 ? \"ran-on-gpu\" : t_lw454_gpu == 0 ? \"filter-took-it-off\" : t_lw454_gpu == 3 ? \"mark-missing\" : t_lw454_gpu == 4 ? \"mark-missing-in-cpu-ib\" : \"unmarked-replay\"); // exp 0454 (tag rf454)\n", 1))
R.append(("inline thread_local int             t_lw454_gpu  = 2;       // 1 ran on the GPU, 0 taken off it, 2 no marks\n",
          "inline thread_local int             t_lw454_gpu  = 2;       // 1 ran on the GPU, 0 taken off it, 2 no marks, 3 mark missing, 4 the same inside a CPU IB (rf454)\n", 1))

bad = []
for old, new, k in R:
    c = src.count(old)
    if c != k:
        bad.append((c, old.splitlines()[0][:100]))
if bad:
    for c, o in bad:
        print("mkf454: %d matches (want 1): %s" % (c, o))
    sys.exit(1)
for old, new, k in R:
    src = src.replace(old, new)
print("mkf454: %d replacements ok; new md5 %s" % (len(R), hashlib.md5(src.encode("utf-8")).hexdigest()[:8]))
if not check:
    open(path, "wb").write(src.encode("utf-8"))
