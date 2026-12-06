# BC5 exp 0451 (tags cx451, qm451): u28's host part, bc5LleAgc.cpp after mkwv451h.py. Normal only.
# usage: python3 -I mkcx451h.py <src/libs/bc5LleAgc.cpp after mkwv451h.py> <out>
#   wv451 now runs umr's decoded form, "sudo -n /usr/bin/umr -O halt_waves bits -wa gfx_0.0.0" (in the box's sudoers
#     list for sessions; still halting, no non-halting form is listed).
#   cx451 (with BC5_0451_WAVES=1): the emulator then reads umr's file: each wave's PC and its SGPRs. Into
#     ~/bc5-data/captures/faults/cx451-<time>-<pid>-<n>.txt (private: it holds the title's shader code and data):
#     - each distinct PC (by wave count, at most 12): the program it lies in and the register that set it
#       (bc5_cx451_pgm, BC5's copies) with the stage that register names, and the code from 0x400 bytes before the PC
#       to 0x200 after, read from the guest (the same address);
#     - each 64-bit SGPR pair that points into the title's direct memory (high word 0x10..0x1f; at most 16, by count):
#       the 0x200 bytes around it, read now, and every write into that span that BC5 knows of (bc5_cx451_range: rc451's
#       images and the ledger of BC5's job copies).
#   qm451 (with BC5_0451_WAVES=1): the queue-to-ring map: every guest queue way 2 has seen (w428: count, ring, busy),
#     the placements pl439 reserved, and every job in flight by ring with its guest queue, kind, kseq, age and whether it
#     carries a memory wait; acbs on the gfx ring are named.
# Stage names by SH register offset from 0x2c00 (Mesa src/amd/common/sid.h, gfx10 SPI_SHADER_PGM_LO_* and
# COMPUTE_PGM_LO; TODO(verify) the commit and the gfx10 GS/HS merge): 0x8 PS, 0x48 VS, 0x88 GS, 0xc8 ES (GS on gfx10),
# 0x108 HS, 0x148 LS (HS on gfx10), 0x20c CS.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub('extern "C" void   bc5_rc451_stall(const uint64_t* labels, size_t nl); // exp 0451 (tag rl451)\n',
    'extern "C" void   bc5_rc451_stall(const uint64_t* labels, size_t nl); // exp 0451 (tag rl451)\n'
    'extern "C" size_t bc5_cx451_pgm(uint64_t pc, char* out, size_t outn); // exp 0451 (tag cx451): the backend (mkcx451b.py)\n'
    'extern "C" void   bc5_cx451_range(uint64_t lo, uint64_t hi, FILE* f);\n')
sub("static void u26_stall(uint64_t label); // exp 0451 (tags mo451, hp451, rl451): defined after the chain slots\n",
    "static void u26_stall(uint64_t label); // exp 0451 (tags mo451, hp451, rl451): defined after the chain slots\n"
    "static void cx451_after_waves(const char* wpath, int k); // exp 0451 (tags cx451, qm451): defined after u26_stall\n")
sub('"; sudo -n /usr/bin/umr -O halt_waves -wa gfx_0.0.0 >> "', '"; sudo -n /usr/bin/umr -O halt_waves bits -wa gfx_0.0.0 >> "')

CX = r"""			std::fprintf(stderr, "[bc5] exp 0451 (tag wv451): stall #%d: waves to %s (spawner rc %d, %.1f s)\n", k, path, rc, timing_now() - t0);
			cx451_after_waves(path, k); // exp 0451 (tags cx451, qm451): u28
"""
sub('			std::fprintf(stderr, "[bc5] exp 0451 (tag wv451): stall #%d: waves to %s (spawner rc %d, %.1f s)\\n", k, path, rc, timing_now() - t0);\n', CX)

FN = r"""#ifndef BC5_LEAN // exp 0451 (tags cx451, qm451): u28, see mkcx451h.py
static const char* cx451_stage(unsigned sh) {
	switch (sh) {
	case 0x8: return "PS";
	case 0x48: return "VS";
	case 0x88: return "GS";
	case 0xc8: return "ES (GS on gfx10)";
	case 0x108: return "HS";
	case 0x148: return "LS (HS on gfx10)";
	case 0x20c: return "CS";
	default: return "?";
	}
}
static void cx451_hex(FILE* f, uint64_t a, size_t n) { // the guest's words now; unreadable lines say so
	std::vector<uint32_t> v(n / 4);
	iovec                 lv {v.data(), n}, rv {reinterpret_cast<void*>(a), n};
	if (process_vm_readv(getpid(), &lv, 1, &rv, 1, 0) != static_cast<ssize_t>(n)) {
		std::fprintf(f, "  0x%" PRIx64 " +0x%zx: unreadable\n", a, n);
		return;
	}
	for (size_t i = 0; i < v.size(); i += 8) {
		std::fprintf(f, "  %" PRIx64 ":", a + i * 4);
		for (size_t j = i; j < i + 8 && j < v.size(); j++) std::fprintf(f, " %08x", v[j]);
		std::fputc('\n', f);
	}
}
static void qm451_map(FILE* f) {
	std::fprintf(f, "=== queue-to-ring map (qm451)\n");
	{
		std::unique_lock lk(g_w428_mu, std::try_to_lock);
		std::fprintf(f, "w428 (way 2, %d rings)%s: guest queue -> ring index, acbs, busy\n", w428_rings(), lk.owns_lock() ? "" : " (read without its lock)");
		for (const auto& [q, e]: g_w428_qring) std::fprintf(f, "  queue %d -> ring %d, %" PRIu64 " acbs%s\n", q, e.ring, e.n, e.busy ? ", busy (moved)" : "");
	}
	std::unique_lock lk(g_pl_mu, std::try_to_lock);
	for (int i = 0; i < 1000 && !lk.owns_lock(); i++) {
		std::this_thread::sleep_for(std::chrono::milliseconds(1));
		lk.try_lock();
	}
	if (!lk.owns_lock()) {
		std::fprintf(f, "pl439: its lock not free in 1 s\n");
		return;
	}
	std::fprintf(f, "pl439 placements reserved (queue -> ring, carries a wait):");
	for (const auto& [q, rc]: g_pl_reserved) std::fprintf(f, " %d->%d%s", q, rc.first, rc.second ? "w" : "");
	std::fputc('\n', f);
	std::vector<const Pl439Job*> js;
	for (const Pl439Job& j: g_pl_jobs)
		if (j.id != 0 && !j.done) js.push_back(&j);
	std::sort(js.begin(), js.end(), [](const Pl439Job* a, const Pl439Job* b) { return a->ring != b->ring ? a->ring < b->ring : a->id < b->id; });
	const uint64_t now = SoftCp::now_ns();
	std::fprintf(f, "jobs in flight by ring (pl439's record):\n");
	for (const Pl439Job* j: js)
		std::fprintf(f, "  ring %d: job #%" PRIu64 " %s guest queue %d kseq %" PRIu64 " age %.3f s%s%s\n", j->ring, j->id, j->kind, j->queue, j->kseq,
		             static_cast<double>(now - j->t_sub) / 1e9, j->xqw ? ", carries a memory wait" : "",
		             (j->ring == bc5::direct::kGfxRing && std::strcmp(j->kind, "acb") == 0) ? ", AN ACB ON THE GFX RING" : "");
	std::map<int, std::set<int>> qs;
	for (const Pl439Job* j: js) qs[j->ring].insert(j->queue);
	for (const auto& [r, s]: qs)
		if (s.size() > 1) {
			std::fprintf(f, "  ring %d holds jobs of %zu guest queues:", r, s.size());
			for (int q: s) std::fprintf(f, " %d", q);
			std::fputc('\n', f);
		}
}
static void cx451_after_waves(const char* wpath, int k) {
	FILE* w = std::fopen(wpath, "r");
	if (w == nullptr) return;
	std::map<uint64_t, int> pcs, ptrs;
	uint64_t                lo = 0;
	bool                    have_lo = false;
	char                    line[4096];
	int                     waves = 0;
	while (std::fgets(line, sizeof line, w) != nullptr) {
		if (const char* p = std::strstr(line, "SQ_WAVE_PC_LO:"); p != nullptr) lo = std::strtoull(p + 14, nullptr, 16), have_lo = true;
		if (const char* p = std::strstr(line, "SQ_WAVE_PC_HI:"); p != nullptr && have_lo) {
			pcs[(std::strtoull(p + 14, nullptr, 16) << 32) | lo]++;
			have_lo = false;
			waves++;
		}
		if (std::strncmp(line, ">SGPRS[", 7) == 0) {
			const char* b = std::strchr(line, '{');
			uint32_t    v[4] = {};
			if (b != nullptr && std::sscanf(b, "{ %x, %x, %x, %x }", &v[0], &v[1], &v[2], &v[3]) == 4)
				for (int i = 0; i < 3; i++) {
					const uint32_t h = v[i + 1] & 0xffffu;
					if (h >= 0x10 && h <= 0x1f) ptrs[(static_cast<uint64_t>(h) << 32) | v[i]]++;
				}
		}
	}
	std::fclose(w);
	const char* home = std::getenv("HOME");
	if (home == nullptr) return;
	char              path[256];
	const std::time_t tt = std::time(nullptr);
	std::tm           tmv {};
	localtime_r(&tt, &tmv);
	std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/cx451-%04d%02d%02d-%02d%02d%02d-%d-%d.txt", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday, tmv.tm_hour, tmv.tm_min,
	              tmv.tm_sec, static_cast<int>(getpid()), k);
	FILE* f = std::fopen(path, "w");
	if (f == nullptr) return;
	std::vector<std::pair<int, uint64_t>> pv, qv;
	for (const auto& [a, n]: pcs) pv.push_back({n, a});
	for (const auto& [a, n]: ptrs) qv.push_back({n, a});
	std::sort(pv.rbegin(), pv.rend());
	std::sort(qv.rbegin(), qv.rend());
	std::fprintf(f, "cx451 stall #%d: %d waves, %zu distinct PCs, %zu distinct SGPR pointers into 0x10..0x1f'xxxxxxxx\n", k, waves, pv.size(), qv.size());
	std::string sum;
	for (size_t i = 0; i < pv.size() && i < 12; i++) {
		char pg[512];
		bc5_cx451_pgm(pv[i].second, pg, sizeof pg);
		unsigned sh = 0;
		if (const char* p = std::strstr(pg, "SH offset 0x"); p != nullptr) sh = static_cast<unsigned>(std::strtoul(p + 12, nullptr, 16));
		std::fprintf(f, "=== PC 0x%" PRIx64 " (%d waves): %s; stage %s\n", pv[i].second, pv[i].first, pg, cx451_stage(sh));
		if (i < 4) {
			char s[200];
			std::snprintf(s, sizeof s, " 0x%" PRIx64 "(%d, %s)", pv[i].second, pv[i].first, cx451_stage(sh));
			sum += s;
		}
		cx451_hex(f, (pv[i].second & ~0xfull) - 0x400, 0x600);
	}
	for (size_t i = 0; i < qv.size() && i < 16; i++) {
		const uint64_t a = qv[i].second & ~0x3ull;
		std::fprintf(f, "=== SGPR pointer 0x%" PRIx64 " (in %d SGPR rows)\n", qv[i].second, qv[i].first);
		cx451_hex(f, (a & ~0xfull) - 0x100, 0x200);
		bc5_cx451_range((a & ~0xfull) - 0x100, (a & ~0xfull) + 0x100, f);
	}
	qm451_map(f);
	std::fclose(f);
	std::fprintf(stderr, "[bc5] exp 0451 (tag cx451): stall #%d: %d waves, top PCs%s; code, pointers and the queue map in %s\n", k, waves, sum.c_str(), path);
	std::fflush(stderr);
}
#endif
ChainSlot::~ChainSlot() {
"""
sub("#endif\nChainSlot::~ChainSlot() {\n", "#endif\n" + FN)
open(out, "wb").write(t.encode("utf-8"))
print("cx451h: wave PCs' code, SGPR pointers, programs and the queue map after the wave dump")
