#!/usr/bin/env python3
# exp 0454 (tags wt454, ga454): the private build d's change to the unit src/libs/bc5LleAgc.cpp of bake 0453
# (unit 81e2e825). Exact replacements; each must match once, or nothing is written.
#   wt454 (catcher, normal only, off unless BC5_0454_WAIT_TS=1): the a109 table keeps the last 64 acbs per guest queue
#     (was 8) with each job's GPU start/end timestamps (from BC5_DIRECT_JOB_TS=1, read at the fence); with the word on,
#     the fault record's acbs.txt lists all of them with absolute steady-clock times (ns), and zw448's dump prints its
#     own "now" in the same clock, so the slot trace, rr439 and a109 line up. With the word off, acbs.txt is as before.
#   ga454 (candidate fix (a), both builds, off unless BC5_0454_GATE_ACB=0): F951's submit gate no longer puts its
#     prologue wait on acbs, only on dcbs. Reason (exp 0454 RUNS.md, D2): a gated job waits on the CP for its call's
#     remaining host time; on one in-order compute ring that latency adds up ahead of a slot wait, while the acb-side
#     slot word (+0x038) is armed by the title before the acb's submit (D2's trace), so the gate's order is not needed
#     for it. TODO(verify) with the catcher before it is used as a fix.
# usage: mkd454.py <bc5LleAgc.cpp> [--check]   (--check: report only, write nothing)
import hashlib
import sys

path = sys.argv[1]
check = "--check" in sys.argv[2:]
src = open(path, "rb").read().decode("utf-8")
md5 = hashlib.md5(src.encode("utf-8")).hexdigest()[:8]
if md5 != "81e2e825":
    sys.exit("mkd454: unit md5 %s, not 81e2e825 (bake 0453)" % md5)

R = []  # (old, new, count expected)

# wt454: the table, 64 per queue, and the GPU timestamps
R.append(("""	uint64_t        id = 0, t_door = 0, t_sub = 0, t_fence = 0, kseq = 0;
	const uint32_t* ib = nullptr;""",
"""	uint64_t        id = 0, t_door = 0, t_sub = 0, t_fence = 0, kseq = 0;
	uint64_t        gs = 0, ge = 0; // exp 0454 (tag wt454): the job's GPU start / end timestamps (BC5_DIRECT_JOB_TS=1)
	const uint32_t* ib = nullptr;""", 1))
R.append(("static A109                       g_a109[64][8];",
          "static A109                       g_a109[64][64]; // exp 0454 (tag wt454): 64 per queue (was 8)", 1))
R.append(("	A109&          e  = g_a109[q][id & 7u];", "	A109&          e  = g_a109[q][id & 63u]; // exp 0454 (tag wt454)", 1))
R.append(("""static void a109_fence(uint64_t key) {
	if (key == 0) return;
	const int      q  = static_cast<int>(key >> 56);
	const uint64_t id = key & ((1ull << 56) - 1);
	std::lock_guard lk(g_a109_mu);
	A109& e = g_a109[q & 63][id & 7u];
	if (e.id == id) e.t_fence = a109_now();
}""",
"""static void a109_fence(uint64_t key, uint64_t gs = 0, uint64_t ge = 0) { // exp 0454 (tag wt454): gs, ge
	if (key == 0) return;
	const int      q  = static_cast<int>(key >> 56);
	const uint64_t id = key & ((1ull << 56) - 1);
	std::lock_guard lk(g_a109_mu);
	A109& e = g_a109[q & 63][id & 63u];
	if (e.id == id) e.t_fence = a109_now(), e.gs = gs, e.ge = ge;
}
static bool wt454_on() { // exp 0454 (tag wt454): BC5_0454_WAIT_TS=1 (normal only; off unless "1")
	static const bool b = [] {
		const char* e = std::getenv("BC5_0454_WAIT_TS");
		const bool  on = e != nullptr && e[0] == '1' && e[1] == 0;
		if (on) std::fprintf(stderr, "[bc5] exp 0454 (tag wt454): BC5_0454_WAIT_TS=1 (acbs.txt: 64 acbs per queue, absolute times, GPU timestamps)\\n");
		return on;
	}();
	return b;
}""", 1))
R.append(("""	std::fprintf(f, "BC5 exp 0439 (tag a109): the last 8 acbs per guest compute queue (ms before this record; - = not yet)\\n");""",
"""	if (wt454_on()) // exp 0454 (tag wt454)
		std::fprintf(f, "BC5 exp 0454 (tag wt454): the last 64 acbs per guest compute queue; now_ns %" PRIu64 " (steady clock); per job: ms before this record, abs ns, GPU start/end (0: none)\\n", now);
	else
		std::fprintf(f, "BC5 exp 0439 (tag a109): the last 8 acbs per guest compute queue (ms before this record; - = not yet)\\n");""", 1))
R.append(("""		std::sort(v.begin(), v.end(), [](const A109* a, const A109* b) { return a->id < b->id; });
		std::fprintf(f, "queue %d:\\n", q);""",
"""		std::sort(v.begin(), v.end(), [](const A109* a, const A109* b) { return a->id < b->id; });
		if (!wt454_on() && v.size() > 8) v.erase(v.begin(), v.end() - 8); // exp 0454 (tag wt454): the old record without the word
		std::fprintf(f, "queue %d:\\n", q);""", 1))
R.append(("""			             e->id, e->ring, e->kseq, e->n, ms(e->t_door), ms(e->t_sub), e->t_fence == 0 ? "-" : std::to_string(ms(e->t_fence)).c_str(), e->replays, e->cpu_ops);""",
"""			             e->id, e->ring, e->kseq, e->n, ms(e->t_door), ms(e->t_sub), e->t_fence == 0 ? "-" : std::to_string(ms(e->t_fence)).c_str(), e->replays, e->cpu_ops);
			if (wt454_on()) // exp 0454 (tag wt454)
				std::fprintf(f, "    wt454: abs ns hand-over %" PRIu64 " submit %" PRIu64 " fence %" PRIu64 "; GPU start %" PRIu64 " end %" PRIu64 "\\n", e->t_door, e->t_sub, e->t_fence, e->gs, e->ge);""", 1))
R.append(("			a109_fence(j.a109); // exp 0439 (tag a109)",
          "			a109_fence(j.a109, r.ok ? r.gpu_start : 0, r.ok ? r.gpu_end : 0); // exp 0439 (tag a109); exp 0454 (tag wt454): the GPU timestamps", 1))
R.append(("""	const uint64_t now   = SoftCp::now_ns();
	journal("zw448 (exp 0448): the last %" PRIu64 " zeroing events""",
"""	const uint64_t now   = SoftCp::now_ns();
	if (wt454_on()) journal("wt454: zw448's now_ns %" PRIu64 " (steady clock, as acbs.txt)\\n", now); // exp 0454 (tag wt454)
	journal("zw448 (exp 0448): the last %" PRIu64 " zeroing events""", 1))

# ga454: candidate (a), the gate on dcbs only
R.append(("	sg448_prologue(opt); // exp 0448 (tag sg448): the submit gate",
"""	{ // exp 0454 (tag ga454): BC5_0454_GATE_ACB=0 keeps the submit gate's prologue off acbs (dcbs only); on unless "0"
		static const bool gate_acb = [] {
			const char* e = std::getenv("BC5_0454_GATE_ACB");
			const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
			if (!b) std::fprintf(stderr, "[bc5] exp 0454 (tag ga454): BC5_0454_GATE_ACB=0 (the submit gate on dcbs only)\\n");
			return b;
		}();
		if (gate_acb || kind == nullptr || std::strncmp(kind, "acb", 3) != 0) sg448_prologue(opt); // exp 0448 (tag sg448): the submit gate
	}""", 1))

# rp454 (2026-12-08): rr439_dump printed dwords 4 and 5 as "reference" and "mask" for WAIT_REG_MEM64 too, where they are
# the reference's low and high halves (E1's "mask 0x0"); print the 64-bit reference and mask from dwords 4-7. Diagnostic
# only, no word.
R.append(("""			journal("rr439:   wait on 0x%" PRIx64 " function %u reference 0x%x mask 0x%x\\n", (j.w[k][2] & ~3u) | (static_cast<uint64_t>(j.w[k][3] & 0xffffu) << 32u), j.w[k][1] & 7u, j.w[k][4], j.w[k][5]);""",
"""		{ // exp 0454 (tag rp454): op 0x93 carries a 64-bit reference (dw 4-5) and mask (dw 6-7)
			const bool     w64 = ((j.w[k][0] >> 8u) & 0xffu) == 0x93;
			const uint64_t ref = w64 ? j.w[k][4] | (static_cast<uint64_t>(j.w[k][5]) << 32u) : j.w[k][4];
			const uint64_t msk = w64 ? j.w[k][6] | (static_cast<uint64_t>(j.w[k][7]) << 32u) : j.w[k][5];
			journal("rr439:   wait on 0x%" PRIx64 " function %u reference 0x%" PRIx64 " mask 0x%" PRIx64 "%s\\n", (j.w[k][2] & ~3u) | (static_cast<uint64_t>(j.w[k][3] & 0xffffu) << 32u), j.w[k][1] & 7u, ref, msk, w64 ? " (64-bit)" : "");
		}""", 1))

# lw454 (2026-12-08, build d3): every soft-CP CPU write into a label lp439 watches gets a "cpu" line in lp439's file:
# value, site (1 release/eop, 2 write_data, 3 copy_data, 4 cond_write), the writing thread, the replayed buffer (the
# soft CP's submission number, kind, size, the packet's dword or -1 inside an IB target) and whether that packet ran on
# the GPU too (ran-on-gpu), was taken off it by the filter (taken-off-gpu), or the replay had no GPU marks at all
# (unmarked-replay). Normal build only; on only with BC5_0439_LABEL_POLL (no new word).
T = "\t"
R.append(("#include <sys/eventfd.h> // exp 0439 (tag pl439)\n",
          "#include <sys/eventfd.h> // exp 0439 (tag pl439)\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454): the soft CP's CPU writes into lp439's labels\n"
          "inline void (*g_lw454_hook)(uint64_t, uint64_t, uint32_t, const char*) = nullptr;\n"
          "inline thread_local const uint32_t* t_lw454_pkt  = nullptr; // the packet execute() is at\n"
          "inline thread_local const uint32_t* t_lw454_buf  = nullptr; // the buffer the soft CP replays\n"
          "inline thread_local uint32_t        t_lw454_n    = 0;\n"
          "inline thread_local int             t_lw454_gpu  = 2;       // 1 ran on the GPU, 0 taken off it, 2 no marks\n"
          "inline thread_local uint64_t        t_lw454_sub  = 0;\n"
          "inline thread_local const char*     t_lw454_kind = nullptr;\n"
          "#endif\n", 1))
R.append((T + "pthread_getname_np(pthread_self(), e.thr, sizeof(e.thr));\n}\n",
          T + "pthread_getname_np(pthread_self(), e.thr, sizeof(e.thr));\n"
          + T + "if (g_lw454_hook != nullptr) g_lw454_hook(addr, value, site, e.thr); // exp 0454 (tag lw454)\n}\n", 1))
R.append((T + T + "const bool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU\n",
          T + T + "const bool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454)\n"
          + T + T + "t_lw454_pkt = buf + i;\n"
          + T + T + "t_lw454_gpu = t_gpu_done.empty() ? 2 : (done ? 1 : 0);\n"
          "#endif\n", 1))
R.append((T + "const uint64_t n = g_submits.fetch_add(1);\n" + T + "t_cur_buf  = buf; // experiment 0343: for the soft-cp wait lines\n",
          T + "const uint64_t n = g_submits.fetch_add(1);\n" + T + "t_cur_buf  = buf; // experiment 0343: for the soft-cp wait lines\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454)\n"
          + T + "t_lw454_buf = buf; t_lw454_n = num_dwords; t_lw454_sub = n; t_lw454_kind = kind;\n"
          "#endif\n", 1))
R.append(("static Lp439* lp439() {\n",
          "#ifndef BC5_LEAN\nstatic void lw454_cpu(uint64_t addr, uint64_t value, uint32_t site, const char* thr); // exp 0454 (tag lw454)\n#endif\n"
          "static Lp439* lp439() {\n", 1))
R.append((T + T + "std::fprintf(stderr, \"[bc5] exp 0439 (tag lp439): polling %zu labels into %s\\n\", q->a.size(), o);\n",
          T + T + "std::fprintf(stderr, \"[bc5] exp 0439 (tag lp439): polling %zu labels into %s\\n\", q->a.size(), o);\n"
          "#ifndef BC5_LEAN\n" + T + T + "::g_lw454_hook = &lw454_cpu; // exp 0454 (tag lw454)\n#endif\n", 1))
R.append(("static void lp439_scan(const uint32_t* ib, uint32_t n, int ring, const char* kind) {\n",
          "#ifndef BC5_LEAN\n"
          "static void lw454_cpu(uint64_t addr, uint64_t value, uint32_t site, const char* thr) { // exp 0454 (tag lw454)\n"
          + T + "Lp439* q = lp439();\n"
          + T + "if (q == nullptr) return;\n"
          + T + "bool hit = false;\n"
          + T + "for (const uint64_t w: q->a) hit = hit || (w >= (addr & ~3ull) && w < addr + 8);\n"
          + T + "if (!hit) return;\n"
          + T + "const uint32_t* b   = t_lw454_buf;\n"
          + T + "const long      off = (b != nullptr && t_lw454_pkt >= b && t_lw454_pkt < b + t_lw454_n) ? static_cast<long>(t_lw454_pkt - b) : -1L;\n"
          + T + "std::lock_guard lk(q->mu);\n"
          + T + "if (q->lines++ < 4000000) {\n"
          + T + T + "std::fprintf(q->f, \"%.6f cpu 0x%\" PRIx64 \" 0x%\" PRIx64 \" site %u thread %s replay %\" PRIu64 \" %s %u dwords at %ld packet %s\\n\", timing_now(), addr, value, site,\n"
          + T + T + "             thr, t_lw454_sub, t_lw454_kind != nullptr ? t_lw454_kind : \"?\", t_lw454_n, off,\n"
          + T + T + "             t_lw454_gpu == 1 ? \"ran-on-gpu\" : (t_lw454_gpu == 0 ? \"taken-off-gpu\" : \"unmarked-replay\"));\n"
          + T + T + "std::fflush(q->f);\n"
          + T + "}\n"
          "}\n"
          "#endif\n"
          "static void lp439_scan(const uint32_t* ib, uint32_t n, int ring, const char* kind) {\n", 1))

bad = []
for old, new, k in R:
    c = src.count(old)
    if c != k:
        bad.append((c, old.splitlines()[0][:100]))
if bad:
    for c, o in bad:
        print("mkd454: %d matches (want 1): %s" % (c, o))
    sys.exit(1)
for old, new, k in R:
    src = src.replace(old, new)
print("mkd454: %d replacements ok; new md5 %s" % (len(R), hashlib.md5(src.encode("utf-8")).hexdigest()[:8]))
if not check:
    open(path, "wb").write(src.encode("utf-8"))
