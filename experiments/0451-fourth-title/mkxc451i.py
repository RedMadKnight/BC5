# BC5 exp 0451 (tags xc451, dc451, gf451, c17): repairs of c16's catchers and the gfx jobs' kernel state,
# bc5LleAgc.cpp after mkxc451h.py. Normal only; needs the backend's bc5_fs451_fence (mkfs451b.py) in the same build.
# usage: python3 -I mkxc451i.py <src/libs/bc5LleAgc.cpp after mkxc451h.py> <out>
#
# c16t4 showed three flaws and one open question (RUNS.md):
#   - xc451 hopped on the walker's passed equal-wait (fn 3, the value already past the reference): it now stops there
#     ("PASSED"). Each job it names (the head and every writer) gets the kernel's word: [kernel: signaled], [kernel: NOT
#     signaled] or [kernel: ?] (bc5_fs451_fence, timeout 0).
#   - dc451 kept only compute queues with the dump's vmid, which the HQD register does not hold: the filter is gone (a
#     queue with no IB, no read pointer is still skipped). It also prints the gfx ring around its read pointer, when
#     the dump has a gfx ring section: the packets that reach the read pointer and the 16 dwords after it.
#   - gf451 (with BC5_0451_XRING_LOG=1 or BC5_0451_DUMP_READ=1): pl439 never reaps the GFX ring, so its record cannot
#     tell a finished gfx job from a queued one. At sw451's stall, at each dc451 dump and at xc451's 4-s line of a ring
#     head: every gfx job not marked done in the record (the oldest 64): job, kernel seq, how long ago it was
#     submitted, and the kernel's word on it; then the newest signaled and the oldest not signaled. With
#     BC5_0451_FENCE_FILE=<path>, the file's lines are printed too (up to 60) with its age: the top's root-side copy of
#     /sys/kernel/debug/dri/1/amdgpu_fence_info (per ring: last signaled and emitted hardware fence). Those are ring
#     fence numbers, not the CS sequence numbers above.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: %s (%d)" % (old[:90], t.count(old))
    t = t.replace(old, new)


HELP = r'''extern "C" int bc5_fs451_fence(const void* dev, int ring, uint64_t seq) __attribute__((weak)); // direct.cpp (mkfs451b.py)
static int fs(int ring, uint64_t seq) { // c17: 1 signaled, 0 not, -1 unknown
	if (bc5_fs451_fence == nullptr || !g_dev) return -1;
	return bc5_fs451_fence(static_cast<const void*>(g_dev.get()), ring, seq);
}
static const char* fs_txt(int ring, uint64_t seq) {
	const int r = fs(ring, seq);
	return r == 1 ? " [kernel: signaled]" : r == 0 ? " [kernel: NOT signaled]" : " [kernel: ?]";
}
// gf451: the gfx jobs not marked done, with the kernel's word on each
static void gf_list(const char* why) {
	static int n = 0;
	if (n++ >= 64) return;
	std::vector<Pl439Job> g;
	{
		std::unique_lock lk(g_pl_mu, std::try_to_lock);
		for (int i = 0; i < 50 && !lk.owns_lock(); i++) {
			std::this_thread::sleep_for(std::chrono::milliseconds(1));
			lk.try_lock();
		}
		if (!lk.owns_lock()) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag gf451): %s: the job record's lock stayed held 50 ms\n", why);
			return;
		}
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done && j.ring == bc5::direct::kGfxRing) {
				Pl439Job c;
				c.id = j.id, c.kseq = j.kseq, c.t_sub = j.t_sub, c.ring = j.ring, c.queue = j.queue;
				std::memcpy(c.kind, j.kind, sizeof c.kind);
				g.push_back(std::move(c));
			}
	}
	std::sort(g.begin(), g.end(), [](const Pl439Job& a, const Pl439Job& b) { return a.id < b.id; });
	const uint64_t now = SoftCp::now_ns();
	uint64_t       last_sig = 0, first_not = 0;
	size_t         ns = 0, nn = 0, nu = 0;
	std::string    o;
	char           b[160];
	for (size_t i = 0; i < g.size(); i++) {
		const int r = fs(g[i].ring, g[i].kseq);
		if (r == 1) ns++, last_sig = std::max(last_sig, g[i].kseq);
		else if (r == 0) {
			nn++;
			if (first_not == 0 || g[i].kseq < first_not) first_not = g[i].kseq;
		} else nu++;
		if (i < 64) {
			std::snprintf(b, sizeof b, "%s#%" PRIu64 " kseq %" PRIu64 " %.0f ms %s", i == 0 ? "" : ", ", g[i].id, g[i].kseq, now > g[i].t_sub ? static_cast<double>(now - g[i].t_sub) / 1e6 : 0.0,
			              r == 1 ? "signaled" : r == 0 ? "NOT" : "?");
			o += b;
		}
	}
	std::fprintf(stderr,
	             "[bc5] exp 0451 (tag gf451): %s: %zu gfx jobs not marked done in the record; the kernel: %zu signaled (newest kseq %" PRIu64 "), %zu not signaled (oldest kseq %" PRIu64 "), %zu unknown: %s\n",
	             why, g.size(), ns, last_sig, nn, first_not, nu, o.c_str());
	if (const char* ff = std::getenv("BC5_0451_FENCE_FILE"); ff != nullptr && ff[0] != 0) {
		struct stat st {};
		FILE*       f = stat(ff, &st) == 0 ? std::fopen(ff, "r") : nullptr;
		if (f == nullptr) std::fprintf(stderr, "[bc5] exp 0451 (tag gf451):   fence file %s: not readable\n", ff);
		else {
			std::fprintf(stderr, "[bc5] exp 0451 (tag gf451):   fence file %s, %ld s old:\n", ff, static_cast<long>(std::time(nullptr) - st.st_mtime));
			char ln[256];
			int  k = 0;
			while (k < 60 && std::fgets(ln, sizeof ln, f) != nullptr) {
				ln[std::strcspn(ln, "\n")] = 0;
				std::fprintf(stderr, "[bc5] exp 0451 (tag gf451):     %s\n", ln);
				k++;
			}
			std::fclose(f);
		}
	}
	std::fflush(stderr);
}
// dc451: the gfx ring around its read pointer, from the dump
static void dc_ring(const std::string& path) {
	FILE* f = std::fopen(path.c_str(), "r");
	if (f == nullptr) return;
	char                  ln[512];
	bool                  in = false, any = false;
	unsigned long         rp = 0, wp = 0, mask = 0;
	std::vector<uint32_t> d;
	while (std::fgets(ln, sizeof ln, f) != nullptr) {
		if (!in) {
			if (std::strncmp(ln, "ring name: gfx", 14) == 0) in = true, any = true;
			continue;
		}
		if (std::sscanf(ln, "Rptr: %lx Wptr: %lx RB mask: %lx", &rp, &wp, &mask) == 3) continue;
		unsigned long off = 0, v = 0;
		if (std::sscanf(ln, "%lx %lx", &off, &v) == 2 && std::strncmp(ln, "0x", 2) == 0) {
			if (off / 4 >= d.size()) d.resize(off / 4 + 1, 0);
			d[off / 4] = static_cast<uint32_t>(v);
			continue;
		}
		if (std::strncmp(ln, "ring name:", 10) == 0) break;
	}
	std::fclose(f);
	if (!any || d.empty() || mask == 0) {
		dc_line("gfx ring: not in this dump");
		return;
	}
	const size_t n = d.size();
	const size_t r = rp & mask;
	dc_line("gfx ring: Rptr 0x%lx Wptr 0x%lx mask 0x%lx (%zu dwords); the packets that reach the read pointer, then 16 dwords after it:", rp, wp, mask, n);
	size_t start = r; // the earliest start up to 256 dwords back whose packet chain lands on r
	for (size_t k = 256; k > 0; k--) {
		size_t i = (r + n - k) % n, walked = 0;
		while (walked < k) {
			const size_t l = pk_len(d[i]);
			if (l == 0) break;
			i = (i + l) % n, walked += l;
		}
		if (walked == k) {
			start = (r + n - k) % n;
			break;
		}
	}
	size_t i = start, shown = 0;
	while (i != r && shown < 48) {
		const size_t   l  = std::max<size_t>(pk_len(d[i]), 1);
		const uint32_t h  = d[i], op = (h >> 30) == 3 ? (h >> 8) & 0xff : 0x100;
		auto           at = [&](size_t k) { return d[(i + k) % n]; };
		if (op == 0x3c && l >= 7)
			dc_line("  ring 0x%zx: WAIT_REG_MEM %s 0x%" PRIx64 " fn %u ref 0x%x mask 0x%x", i, (at(1) & 0x10) != 0 ? "mem" : "reg", (static_cast<uint64_t>(at(2)) & ~3ull) | (static_cast<uint64_t>(at(3) & 0xffff) << 32),
			        at(1) & 7u, at(4), at(5));
		else if (op == 0x49 && l >= 8)
			dc_line("  ring 0x%zx: RELEASE_MEM to 0x%" PRIx64 " data 0x%x", i, (static_cast<uint64_t>(at(3)) & ~3ull) | (static_cast<uint64_t>(at(4) & 0xffff) << 32), at(5));
		else if ((op == 0x3f || op == 0x33) && l >= 4)
			dc_line("  ring 0x%zx: INDIRECT_BUFFER%s to 0x%" PRIx64 ", %u dwords (dword 3 0x%08x)", i, op == 0x33 ? "_CNST" : "", (static_cast<uint64_t>(at(1)) & ~3ull) | (static_cast<uint64_t>(at(2) & 0xffff) << 32),
			        at(3) & 0xfffffu, at(3));
		else dc_line("  ring 0x%zx: header 0x%08x (%zu dwords)", i, h, l);
		i = (i + l) % n, shown++;
	}
	std::string o;
	char        b[16];
	for (size_t k = 0; k < 16; k++) {
		std::snprintf(b, sizeof b, " %08x", d[(r + k) % n]);
		o += b;
	}
	dc_line("  ring at Rptr 0x%zx:%s", r, o.c_str());
}
static void dc_one(const std::string& path) {'''
sub("static void dc_one(const std::string& path) {", HELP)

# forward declarations for xc451, which comes first
sub("// ---------------- xc451\n", "// ---------------- xc451\nstatic void        gf_list(const char* why);       // c17\nstatic const char* fs_txt(int ring, uint64_t seq); // c17\n")

# dc451: no vmid filter; the ring and the gfx jobs after the registers
sub("\t\tif (h.vmid != vmid) continue;\n", "\t\tif (h.ib_lo == 0 && h.ib_hi == 0 && h.pq_rptr == 0) continue; // c17: no vmid filter (the HQD register is not the process's vmid)\n")
sub("""	std::fflush(stderr);
}
static void dc_poll() {""", """	dc_ring(path);      // c17
	gf_list("at a dump"); // c17
	std::fflush(stderr);
}
static void dc_poll() {""")

# xc451: the kernel's word on the head and on each writer; stop at a passed equal-wait
sub("""static_cast<double>(age) / 1e6);
		o += b;
""", """static_cast<double>(age) / 1e6);
		o += b;
		o += fs_txt(h.ring, h.kseq); // c17
""")
sub("\t\t\t\tstd::vector<size_t> wr;\n", """				if (c.w.fn == 3 && (c.w.cur & c.w.mask) > (c.w.ref & c.w.mask)) { // c17: the walker's passed equal-wait (tag wi451)
					o += " => PASSED: an equal-wait whose counter is already past its reference (the CP went by it; the walk's artifact): the real wait is not known from the record";
					break;
				}
				std::vector<size_t> wr;
""")
sub("""					o += b;
				}
				if (wr.size() > 4) o += " (+more)";
""", """					o += b;
					o += fs_txt(x.ring, x.kseq); // c17
				}
				if (wr.size() > 4) o += " (+more)";
""")
sub("""		std::fprintf(stderr, "[bc5] exp 0451 (tag xc451): %s\\n", o.c_str());
""", """		std::fprintf(stderr, "[bc5] exp 0451 (tag xc451): %s\\n", o.c_str());
		if (step == 2) gf_list("xc451, a ring head in flight 4 s"); // c17
""")

# sw451's stall: the gfx jobs (with either word)
sub('\t\t\t\t\t\tstd::fprintf(stderr, "[bc5] exp 0451 (tag sw451): %s/heads.txt\\n", d);\n',
    '\t\t\t\t\t\tstd::fprintf(stderr, "[bc5] exp 0451 (tag sw451): %s/heads.txt\\n", d);\n'
    '\t\t\t\t\t\tif (c16_451::xc_on() || c16_451::dc_on()) c16_451::gf_list("at sw451\'s stall"); // exp 0451 (tag gf451, c17)\n')

open(out, "wb").write(t.encode("utf-8"))
print("mkxc451i: ok")
