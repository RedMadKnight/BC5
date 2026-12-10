# BC5 exp 0451 (tag oa451): u72's host part, src/libs/bc5LleAgc.cpp (after mkns451h.py, applied last).
# usage: python3 -I mkoa451h.py <bc5LleAgc.cpp> <out>
#
# The fix (BC5_0451_REPLAY_ONLY_OFFGPU=1, off in code; normal and lean). The soft CP's replay on bc5-cq0 performs a
# guest-memory write or a wait (RELEASE_MEM/EOP data, WRITE_DATA, COPY_DATA, ATOMIC_MEM, WAIT_REG_MEM[64]) ONLY for a
# packet that BC5's filter positively took off the GPU image of that job (mkoa451b.py builds the list at filter
# time). Every other packet is the GPU's and is not performed on the CPU, whatever the marks or the registries
# (rk451, nr451, ns451) say. Interrupts/EOP events of GPU-run packets still fire on the host as before
# (release_mem/event_write_eop with write=false). Not after a failed submission (t_replay_failed): then the CPU
# replay is the only execution and runs whole, as before.
# The list travels with the job's marks: GpuDone.done gets 2 (the job copy's filter took it off) or 3 (a tail after
# a REWIND hooked to a continuation: that continuation's filter decides, bc5_oa451_cont). Both are set only with the
# word on and only where the marks said 0, so with the word off nothing changes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# SoftCp: the switch, the marks, the lookup, the counts
sub("static bool gpu_packet_done(const uint32_t* pkt) {\n",
    "// exp 0451 (tag oa451): see mkoa451h.py\n"
    "static bool oa451_on() {\n"
    "	static const bool v = [] {\n"
    "		const char* e = std::getenv(\"BC5_0451_REPLAY_ONLY_OFFGPU\");\n"
    "		const bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "		std::fprintf(stderr, \"[bc5] exp 0451 (tag oa451): BC5_0451_REPLAY_ONLY_OFFGPU=%d (1: the soft CP's replay performs only what BC5's filter took off the GPU; every other packet is the GPU's)\\n\", b ? 1 : 0);\n"
    "		return b;\n"
    "	}();\n"
    "	return v;\n"
    "}\n"
    "extern \"C\" __attribute__((weak)) int bc5_oa451_cont(const uint32_t* p); // exp 0451 (tag oa451): the backend's, see mkoa451b.py\n"
    "static std::atomic<uint64_t> g_oa451_job {0}, g_oa451_cont {0}, g_oa451_gpu {0}, g_oa451_nomarks {0}, g_oa451_unmatched {0}, g_oa451_marked {0};\n"
    "static void oa451_mark(const uint32_t* buf, uint32_t n, const uint32_t* offs, size_t no, uint32_t from, uint8_t v) {\n"
    "	if (buf == nullptr || n == 0) return;\n"
    "	GpuDone* g = nullptr;\n"
    "	for (auto& e: t_gpu_done)\n"
    "		if (e.buf == buf && e.done.size() == n) { g = &e; break; }\n"
    "	if (g == nullptr)\n"
    "		for (auto& e: t_gpu_done)\n"
    "			if (e.buf == buf) { g = &e; break; }\n"
    "	if (g == nullptr) {\n"
    "		g_oa451_unmatched++;\n"
    "		t_gpu_done.push_back(GpuDone {buf, std::vector<uint8_t>(n, 0)});\n"
    "		g = &t_gpu_done.back();\n"
    "	}\n"
    "	if (v == 3) {\n"
    "		for (size_t o = from; o < g->done.size(); o++) g->done[o] = 3;\n"
    "		return;\n"
    "	}\n"
    "	for (size_t k = 0; k < no; k++)\n"
    "		if (offs[k] < g->done.size() && g->done[offs[k]] == 0) g->done[offs[k]] = 2, g_oa451_marked++;\n"
    "}\n"
    "// 0: the GPU's; 1: the job copy's filter took it off the GPU; 2: the continuation's filter did\n"
    "static int oa451_allowed(const uint32_t* pkt) {\n"
    "	for (const auto& g: t_gpu_done) {\n"
    "		if (pkt < g.buf || pkt >= g.buf + g.done.size()) continue;\n"
    "		const uint8_t v = g.done[static_cast<size_t>(pkt - g.buf)];\n"
    "		if (v == 2) return 1;\n"
    "		if (v == 3) return bc5_oa451_cont != nullptr && bc5_oa451_cont(pkt) == 1 ? 2 : 0;\n"
    "		return 0;\n"
    "	}\n"
    "	return 0;\n"
    "}\n"
    "static void oa451_count(const uint32_t* p, int oa) {\n"
    "	const uint32_t h = *p;\n"
    "	if ((h >> 30u) != 3u) return;\n"
    "	const uint32_t op = (h >> 8u) & 0xffu;\n"
    "	if (op != 0x49 && op != 0x47 && op != 0x37 && op != 0x40 && op != 0x1e && op != 0x3c && op != 0x93) return;\n"
    "	if (oa == 0) {\n"
    "		g_oa451_gpu++;\n"
    "		return;\n"
    "	}\n"
    "	const uint64_t k = oa == 1 ? ++g_oa451_job : ++g_oa451_cont;\n"
    "#ifndef BC5_LEAN\n"
    "	if (k <= 8 || (k & (k - 1)) == 0)\n"
    "		std::fprintf(stderr, \"[bc5] exp 0451 (tag oa451): a %s replay performs op 0x%x at %p on the CPU: BC5's filter took it off the GPU in the %s (performed: job copy %\" PRIu64 \", continuation %\" PRIu64 \"; left to the GPU %\" PRIu64 \"; replays without marks %\" PRIu64 \"; marks %\" PRIu64 \", unmatched buffers %\" PRIu64 \")\\n\",\n"
    "		             t_cur_kind != nullptr ? t_cur_kind : \"?\", op, static_cast<const void*>(p), oa == 1 ? \"job copy\" : \"continuation\", g_oa451_job.load(), g_oa451_cont.load(),\n"
    "		             g_oa451_gpu.load(), g_oa451_nomarks.load(), g_oa451_marked.load(), g_oa451_unmatched.load());\n"
    "#else\n"
    "	(void)k;\n"
    "#endif\n"
    "}\n"
    "static bool gpu_packet_done(const uint32_t* pkt) {\n")

# execute(): the rule, last, over every earlier exclusion
sub("\t\tif (t_rn451_nest > 0) done = true; // exp 0451 (tag rn451): the GPU runs it from the title's memory\n",
    "\t\tif (t_rn451_nest > 0) done = true; // exp 0451 (tag rn451): the GPU runs it from the title's memory\n"
    "\t\tif (oa451_on() && !t_replay_failed) { // exp 0451 (tag oa451): only what BC5's filter took off the GPU is performed on the CPU\n"
    "\t\t\tconst int oa = oa451_allowed(buf + i);\n"
    "\t\t\tdone = oa == 0;\n"
    "\t\t\toa451_count(buf + i, oa);\n"
    "\t\t}\n")

# submit(): a replay without marks after a submission that did not fail performs nothing (counted, named)
sub("\tt_cur_kind = kind;\n#ifndef BC5_LEAN\n\tc109_replay(kind, t_gpu_done.empty()); // exp 0439 (tag p109)\n",
    "\tt_cur_kind = kind;\n"
    "\tif (oa451_on() && !t_replay_failed && t_gpu_done.empty()) { // exp 0451 (tag oa451)\n"
    "\t\tconst uint64_t k = ++g_oa451_nomarks;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tif (k <= 8 || (k & (k - 1)) == 0)\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag oa451): a %s replay of %u dwords at %p has no marks after a submission that did not fail: nothing of it is performed on the CPU (#%\" PRIu64 \")\\n\", kind != nullptr ? kind : \"?\",\n"
    "\t\t\t             num_dwords, static_cast<const void*>(buf), k);\n"
    "#else\n"
    "\t\t(void)k;\n"
    "#endif\n"
    "\t}\n"
    "#ifndef BC5_LEAN\n\tc109_replay(kind, t_gpu_done.empty()); // exp 0439 (tag p109)\n")

# Direct: the list taken from the backend and applied to the job's marks
sub("static bool chain_given_up_at(const Chain* chain, uint32_t q) {\n",
    "// exp 0451 (tag oa451): see mkoa451h.py; the backend's allow-list of this submit\n"
    "extern \"C\" __attribute__((weak)) void bc5_oa451_take(void (*cb)(void*, int, const uint32_t*, uint32_t, const uint32_t*, size_t, uint32_t), void* ctx);\n"
    "struct Oa451Rec {\n"
    "	int                   kind = 0; // 0 the IB's own offsets, 1 a guest piece's, 2 a piece's tail from `from` on (a continuation's)\n"
    "	const uint32_t*       src  = nullptr;\n"
    "	uint32_t              n    = 0;\n"
    "	std::vector<uint32_t> offs;\n"
    "	uint32_t              from = 0;\n"
    "};\n"
    "template <class MB, class FB>\n"
    "static void oa451_take(std::vector<Oa451Rec>& recs, MB& mec_back, FB& fl_back) { // on the submitting thread, right after the submit\n"
    "	recs.clear();\n"
    "	if (!SoftCp::oa451_on() || bc5_oa451_take == nullptr) return;\n"
    "	bc5_oa451_take(\n"
    "	    [](void* vp, int kind, const uint32_t* src, uint32_t n, const uint32_t* offs, size_t no, uint32_t from) {\n"
    "		    Oa451Rec r;\n"
    "		    r.kind = kind, r.src = src, r.n = n, r.offs.assign(offs, offs + no), r.from = from;\n"
    "		    static_cast<std::vector<Oa451Rec>*>(vp)->push_back(std::move(r));\n"
    "	    },\n"
    "	    &recs);\n"
    "	for (auto& r: recs)\n"
    "		if (r.kind == 0) { // the IB's own offsets go back to the buffer's own, as r.executed_offsets do\n"
    "			mec_back(r.offs);\n"
    "			fl_back(r.offs);\n"
    "		}\n"
    "}\n"
    "static void oa451_apply(const Chain* chain, const uint32_t* ib, uint32_t num_dwords, const std::vector<Oa451Rec>& recs) { // after the job's marks\n"
    "	for (const auto& r: recs) {\n"
    "		if (r.kind == 1) {\n"
    "			SoftCp::oa451_mark(r.src, r.n, r.offs.data(), r.offs.size(), 0, 2);\n"
    "		} else if (r.kind == 2) {\n"
    "			SoftCp::oa451_mark(r.src, r.n, nullptr, 0, r.from, 3);\n"
    "		} else if (chain == nullptr) { // split as chain_mark_executed splits the marks\n"
    "			SoftCp::oa451_mark(ib, num_dwords, r.offs.data(), r.offs.size(), 0, 2);\n"
    "		} else {\n"
    "			std::vector<uint32_t> local;\n"
    "			for (const ChainSeg& s: chain->segs) {\n"
    "				if (s.src == nullptr) continue;\n"
    "				const uint32_t lo = s.off + s.prefix, hi = lo + s.n;\n"
    "				local.clear();\n"
    "				for (const uint32_t o: r.offs)\n"
    "					if (o >= lo && o < hi) local.push_back(o - lo);\n"
    "				if (!local.empty()) SoftCp::oa451_mark(s.src, s.n, local.data(), local.size(), 0, 2);\n"
    "			}\n"
    "		}\n"
    "	}\n"
    "}\n"
    "static bool chain_given_up_at(const Chain* chain, uint32_t q) {\n")

sub("\tmec_back(r.executed_offsets);\n\tfl_back(r.executed_offsets); // experiment 0404\n\tbc5_vf451_note_sub",
    "\tmec_back(r.executed_offsets);\n\tfl_back(r.executed_offsets); // experiment 0404\n"
    "\tstd::vector<Oa451Rec> oa_recs; // exp 0451 (tag oa451)\n"
    "\toa451_take(oa_recs, mec_back, fl_back);\n"
    "\tbc5_vf451_note_sub")

sub("\t\tmec_back(r.executed_offsets);\n\t\tfl_back(r.executed_offsets); // experiment 0404\n\t}\n",
    "\t\tmec_back(r.executed_offsets);\n\t\tfl_back(r.executed_offsets); // experiment 0404\n"
    "\t\toa451_take(oa_recs, mec_back, fl_back); // exp 0451 (tag oa451): the retry's list\n\t}\n")

sub("\t\tchain_mark_executed(chain, ib, num_dwords, r.executed_offsets);\n\t\tfor (const auto& nb: r.nested) {\n\t\t\tSoftCp::set_gpu_executed(reinterpret_cast<const uint32_t*>(nb.cpu_addr), nb.num_dwords, nb.executed_offsets);\n\t\t}\n",
    "\t\tchain_mark_executed(chain, ib, num_dwords, r.executed_offsets);\n\t\tfor (const auto& nb: r.nested) {\n\t\t\tSoftCp::set_gpu_executed(reinterpret_cast<const uint32_t*>(nb.cpu_addr), nb.num_dwords, nb.executed_offsets);\n\t\t}\n"
    "\t\toa451_apply(chain, ib, num_dwords, oa_recs); // exp 0451 (tag oa451)\n", 2)

open(out, "wb").write(t.encode("utf-8"))
print("oa451h: the replay performs only what BC5's filter took off the GPU")
