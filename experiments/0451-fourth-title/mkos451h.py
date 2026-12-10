# BC5 exp 0451 (tag os451): u73's host part, src/libs/bc5LleAgc.cpp (after mkoa451h.py, applied last). See mkos451b.py.
# usage: python3 -I mkos451h.py <bc5LleAgc.cpp> <out>
#
# The job's marks keep, for each allow-listed packet, the hash of its words at filter time and the filter's reason
# (GpuDone.os). At the replay the host hashes the guest's words now:
#   - the same words: this job's packet, performed as in u72 (oa451);
#   - other words: the title has reused its command memory since the filter; with BC5_0451_REPLAY_SAME_WORDS=1
#     (the fix, off in code; normal and lean) it is not performed: it is not a packet of this job.
# Catcher (normal build lines, counts in both): each allow-listed packet the replay meets, with its kind (job copy or
# continuation), reason letter, op and same/changed words.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("struct GpuDone {\n\tconst uint32_t*      buf;\n\tstd::vector<uint8_t> done;\n};\n",
    "struct GpuDone {\n\tconst uint32_t*      buf;\n\tstd::vector<uint8_t> done;\n"
    "\tstd::map<uint32_t, std::pair<uint32_t, uint8_t>> os; // exp 0451 (tag os451): offset -> (words' hash, reason) at filter time\n};\n")
sub("\tGpuDone g {buf, std::vector<uint8_t>(num_dwords, 0)};\n", "\tGpuDone g {buf, std::vector<uint8_t>(num_dwords, 0), {}};\n")
sub("\t\tGpuDone h {orig, std::vector<uint8_t>(n, 0)};\n", "\t\tGpuDone h {orig, std::vector<uint8_t>(n, 0), {}};\n")
sub("\t\tt_gpu_done.push_back(GpuDone {buf, std::vector<uint8_t>(n, 0)});\n", "\t\tt_gpu_done.push_back(GpuDone {buf, std::vector<uint8_t>(n, 0), {}});\n")

sub("static void oa451_mark(const uint32_t* buf, uint32_t n, const uint32_t* offs, size_t no, uint32_t from, uint8_t v) {\n",
    "static void oa451_mark(const uint32_t* buf, uint32_t n, const uint32_t* offs, size_t no, uint32_t from, uint8_t v, const uint32_t* hs = nullptr, const uint8_t* ws = nullptr) {\n")
sub("\t\tif (offs[k] < g->done.size() && g->done[offs[k]] == 0) g->done[offs[k]] = 2, g_oa451_marked++;\n",
    "\t\tif (offs[k] < g->done.size() && g->done[offs[k]] == 0) {\n"
    "\t\t\tg->done[offs[k]] = 2, g_oa451_marked++;\n"
    "\t\t\tif (hs != nullptr && ws != nullptr) g->os[offs[k]] = {hs[k], ws[k]}; // exp 0451 (tag os451)\n"
    "\t\t}\n")

sub("// 0: the GPU's; 1: the job copy's filter took it off the GPU; 2: the continuation's filter did\n"
    "static int oa451_allowed(const uint32_t* pkt) {\n"
    "	for (const auto& g: t_gpu_done) {\n"
    "		if (pkt < g.buf || pkt >= g.buf + g.done.size()) continue;\n"
    "		const uint8_t v = g.done[static_cast<size_t>(pkt - g.buf)];\n"
    "		if (v == 2) return 1;\n"
    "		if (v == 3) return bc5_oa451_cont != nullptr && bc5_oa451_cont(pkt) == 1 ? 2 : 0;\n"
    "		return 0;\n"
    "	}\n"
    "	return 0;\n"
    "}\n",
    "// exp 0451 (tag os451): see mkos451h.py\n"
    "extern \"C\" __attribute__((weak)) int bc5_os451_cont(const uint32_t* p, uint32_t* hash, uint8_t* why);\n"
    "static bool os451_fix_on() {\n"
    "	static const bool v = [] {\n"
    "		const char* e = std::getenv(\"BC5_0451_REPLAY_SAME_WORDS\");\n"
    "		const bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "		std::fprintf(stderr, \"[bc5] exp 0451 (tag os451): BC5_0451_REPLAY_SAME_WORDS=%d (1: an allow-listed packet whose words changed since the filter is not performed: the title reused that memory)\\n\", b ? 1 : 0);\n"
    "		return b;\n"
    "	}();\n"
    "	return v;\n"
    "}\n"
    "static std::atomic<uint64_t> g_os451_same {0}, g_os451_changed {0}, g_os451_nohash {0}, g_os451_why[128];\n"
    "static int os451_check(const uint32_t* pkt, int kind, uint32_t hash, uint8_t why, bool have) { // kind 1 job copy, 2 continuation; returns kind or 0\n"
    "	const uint32_t h0 = *pkt, ty = h0 >> 30u;\n"
    "	uint32_t len = 1;\n"
    "	if (ty == 3 || ty == 0) { const uint32_t c = (h0 >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }\n"
    "	uint32_t x = 2166136261u;\n"
    "	for (uint32_t k = 0; k < len; k++) x = (x ^ pkt[k]) * 16777619u;\n"
    "	const bool same = have && x == hash;\n"
    "	const uint64_t c = !have ? ++g_os451_nohash : same ? ++g_os451_same : ++g_os451_changed;\n"
    "	g_os451_why[why & 0x7fu]++;\n"
    "	const uint32_t op = (h0 >> 8u) & 0xffu;\n"
    "	const bool wr = ty == 3 && (op == 0x49 || op == 0x47 || op == 0x37 || op == 0x40 || op == 0x1e || op == 0x3c || op == 0x93);\n"
    "	const bool skip = have && !same && os451_fix_on();\n"
    "#ifndef BC5_LEAN\n"
    "	if (wr && (c <= 16 || (c & (c - 1)) == 0)) {\n"
    "		std::string r;\n"
    "		for (int q = 0; q < 128; q++)\n"
    "			if (g_os451_why[q].load() != 0) { char b[32]; std::snprintf(b, sizeof b, \" %c:%\" PRIu64, q, g_os451_why[q].load()); r += b; }\n"
    "		std::fprintf(stderr, \"[bc5] exp 0451 (tag os451): an allow-listed packet (%s, reason '%c') op 0x%x at %p [%08x %08x %08x %08x]: words %s since the filter%s (same %\" PRIu64 \", changed %\" PRIu64 \", no hash %\" PRIu64 \"; reasons:%s)\\n\",\n"
    "		             kind == 1 ? \"job copy\" : \"continuation\", why != 0 ? why : '?', op, static_cast<const void*>(pkt), pkt[0], len > 1 ? pkt[1] : 0u, len > 2 ? pkt[2] : 0u, len > 3 ? pkt[3] : 0u,\n"
    "		             !have ? \"unknown\" : same ? \"the same\" : \"CHANGED\", skip ? \": not performed\" : \"\", g_os451_same.load(), g_os451_changed.load(), g_os451_nohash.load(), r.c_str());\n"
    "	}\n"
    "#else\n"
    "	(void)c;\n"
    "	(void)wr;\n"
    "#endif\n"
    "	return skip ? 0 : kind;\n"
    "}\n"
    "// 0: the GPU's; 1: the job copy's filter took it off the GPU; 2: the continuation's filter did\n"
    "static int oa451_allowed(const uint32_t* pkt) {\n"
    "	for (const auto& g: t_gpu_done) {\n"
    "		if (pkt < g.buf || pkt >= g.buf + g.done.size()) continue;\n"
    "		const size_t  o = static_cast<size_t>(pkt - g.buf);\n"
    "		const uint8_t v = g.done[o];\n"
    "		if (v == 2) {\n"
    "			const auto it = g.os.find(static_cast<uint32_t>(o)); // exp 0451 (tag os451)\n"
    "			return it == g.os.end() ? os451_check(pkt, 1, 0, '?', false) : os451_check(pkt, 1, it->second.first, it->second.second, true);\n"
    "		}\n"
    "		if (v == 3) {\n"
    "			if (bc5_os451_cont != nullptr) {\n"
    "				uint32_t h = 0;\n"
    "				uint8_t  w = 0;\n"
    "				return bc5_os451_cont(pkt, &h, &w) == 1 ? os451_check(pkt, 2, h, w, true) : 0;\n"
    "			}\n"
    "			return bc5_oa451_cont != nullptr && bc5_oa451_cont(pkt) == 1 ? 2 : 0;\n"
    "		}\n"
    "		return 0;\n"
    "	}\n"
    "	return 0;\n"
    "}\n")

# the host side of the take: hashes and reasons per record, kept aligned through the IB's offset mapping
sub("	std::vector<uint32_t> offs;\n	uint32_t              from = 0;\n};\n",
    "	std::vector<uint32_t> offs;\n	uint32_t              from = 0;\n"
    "	std::vector<uint32_t> hash; // exp 0451 (tag os451): per offset\n	std::vector<uint8_t>  why;\n};\n"
    "extern \"C\" __attribute__((weak)) void bc5_os451_take(void (*cb)(void*, size_t, const uint32_t*, const uint8_t*, size_t), void* ctx); // exp 0451 (tag os451)\n")
sub("	    &recs);\n"
    "	for (auto& r: recs)\n"
    "		if (r.kind == 0) { // the IB's own offsets go back to the buffer's own, as r.executed_offsets do\n"
    "			mec_back(r.offs);\n"
    "			fl_back(r.offs);\n"
    "		}\n",
    "	    &recs);\n"
    "	if (bc5_os451_take != nullptr) // exp 0451 (tag os451)\n"
    "		bc5_os451_take(\n"
    "		    [](void* vp, size_t q, const uint32_t* hs, const uint8_t* ws, size_t no) {\n"
    "			    auto& rs = *static_cast<std::vector<Oa451Rec>*>(vp);\n"
    "			    if (q >= rs.size() || no != rs[q].offs.size()) return;\n"
    "			    rs[q].hash.assign(hs, hs + no), rs[q].why.assign(ws, ws + no);\n"
    "		    },\n"
    "		    &recs);\n"
    "	for (auto& r: recs)\n"
    "		if (r.kind == 0) { // the IB's own offsets go back to the buffer's own, as r.executed_offsets do (one by one: os451 keeps its words aligned)\n"
    "			const bool os = r.hash.size() == r.offs.size() && r.why.size() == r.offs.size();\n"
    "			std::vector<uint32_t> o2, h2;\n"
    "			std::vector<uint8_t>  w2;\n"
    "			for (size_t k = 0; k < r.offs.size(); k++) {\n"
    "				std::vector<uint32_t> one {r.offs[k]};\n"
    "				mec_back(one);\n"
    "				fl_back(one);\n"
    "				if (one.empty()) continue;\n"
    "				o2.push_back(one[0]);\n"
    "				if (os) h2.push_back(r.hash[k]), w2.push_back(r.why[k]);\n"
    "			}\n"
    "			r.offs.swap(o2), r.hash.swap(h2), r.why.swap(w2);\n"
    "		}\n")
sub("		if (r.kind == 1) {\n"
    "			SoftCp::oa451_mark(r.src, r.n, r.offs.data(), r.offs.size(), 0, 2);\n",
    "		const bool os = r.hash.size() == r.offs.size() && r.why.size() == r.offs.size(); // exp 0451 (tag os451)\n"
    "		if (r.kind == 1) {\n"
    "			SoftCp::oa451_mark(r.src, r.n, r.offs.data(), r.offs.size(), 0, 2, os ? r.hash.data() : nullptr, os ? r.why.data() : nullptr);\n")
sub("			SoftCp::oa451_mark(ib, num_dwords, r.offs.data(), r.offs.size(), 0, 2);\n",
    "			SoftCp::oa451_mark(ib, num_dwords, r.offs.data(), r.offs.size(), 0, 2, os ? r.hash.data() : nullptr, os ? r.why.data() : nullptr);\n")
sub("			std::vector<uint32_t> local;\n"
    "			for (const ChainSeg& s: chain->segs) {\n"
    "				if (s.src == nullptr) continue;\n"
    "				const uint32_t lo = s.off + s.prefix, hi = lo + s.n;\n"
    "				local.clear();\n"
    "				for (const uint32_t o: r.offs)\n"
    "					if (o >= lo && o < hi) local.push_back(o - lo);\n"
    "				if (!local.empty()) SoftCp::oa451_mark(s.src, s.n, local.data(), local.size(), 0, 2);\n",
    "			std::vector<uint32_t> local, lh;\n"
    "			std::vector<uint8_t>  lw;\n"
    "			for (const ChainSeg& s: chain->segs) {\n"
    "				if (s.src == nullptr) continue;\n"
    "				const uint32_t lo = s.off + s.prefix, hi = lo + s.n;\n"
    "				local.clear(), lh.clear(), lw.clear();\n"
    "				for (size_t k = 0; k < r.offs.size(); k++) {\n"
    "					const uint32_t o = r.offs[k];\n"
    "					if (o < lo || o >= hi) continue;\n"
    "					local.push_back(o - lo);\n"
    "					if (os) lh.push_back(r.hash[k]), lw.push_back(r.why[k]);\n"
    "				}\n"
    "				if (!local.empty()) SoftCp::oa451_mark(s.src, s.n, local.data(), local.size(), 0, 2, os ? lh.data() : nullptr, os ? lw.data() : nullptr);\n")

open(out, "wb").write(t.encode("utf-8"))
print("os451h: allow-listed packets checked against their words at filter time")
