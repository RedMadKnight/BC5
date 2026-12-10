# BC5 exp 0451 (tag hd451, c27): at a ring head's 4-s stall, the head's own words and what BC5 did with its wait.
# Unit (src/libs/bc5LleAgc.cpp) after mkdl451r.py.
# usage: python3 -I mkhd451s.py <unit after mkdl451r.py> <out>
#
# Title 2's in-play stand-off (c26np1, 2026-12-10): the 18-dword ring-1 acb that comp_1.1.0 timed out on has no
# wait the walk can read; the dcb head's root wait (== 1, 32 bits) reads 0x3e126000 in a word inside a guest dcb
# buffer, its only writer the dcb itself. xc451 walks the guest words copied at submission (pl439's ibc), not the
# GPU image, and does not know what the filter or the keep paths did with the wait or its writer.
#
# Word BC5_0451_HEAD_DUMP=1 (normal only; off in code; compiled out of lean):
# (a) every wait kept for the GPU by a keep path records (guest packet address -> path) in a fixed table of 65536
#     slots: 1 acb ring order, 2 XQ root keep, 3 ring order (exp 0055), 11/12/13 w428 how 1/2/3 (writer on a ring /
#     written earlier in this IB / writer on a ring after the chain went), 5 w428 poll found the writer on a ring,
#     6 w428 kept after the head split. Not in the table: the backend filter's own rule (an earlier passing writer in
#     the same IB) or dropped ('w').
# (b) every packet a replay walks: register-space WAIT_REG_MEM[64] (mem_space 0) counted, performed or the GPU's,
#     the first 16 printed with their words; WRITE_DATA with DST_SEL 0 counted: to 0xc342/0xc343 (the thread-trace
#     user-data markers) and to any other register.
# (c) at xc451's 4-s line (step 2), per ring head: its record (dwords, guest address); a job of 64 dwords or less in
#     full, with every wait decoded (space, function, address, reference, mask, mapped or not, value now, the
#     filter's verdict for the packet through the backend's rk451 record, the keep path); for a bigger job with a
#     standing root wait, the copy's words +-32 dwords around it and the guest's live words there (reuse shows as a
#     difference), the wait decoded the same way, and up to 8 writers of its label in the root copy with offset,
#     value and the filter's verdict. Then (b)'s counts and the replay's dispatch count. 48 dumps at most.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# (a)/(b) helpers in SoftCp, before the ledger's clock
old = "static uint64_t dl451_now() {"
sub(old, r'''// exp 0451 (tag hd451, c27): see mkhd451s.py
static bool hd451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_HEAD_DUMP");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): BC5_0451_HEAD_DUMP=%d (a stalled ring head's own words, its waits decoded with the filter's verdict and the keep path; register waits and marker writes counted)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
constexpr size_t kHd451K = 1u << 16u;
static std::atomic<const uint32_t*> g_hd451_kp[kHd451K] {};
static std::atomic<uint32_t>        g_hd451_kc[kHd451K] {};
static std::atomic<uint64_t>        g_hd451_kn[16] {};
static size_t hd451_slot(const uint32_t* p) { return static_cast<size_t>(((reinterpret_cast<uint64_t>(p) >> 2u) * 0x9E3779B97F4A7C15ull) >> 48u); }
static void hd451_keep(const uint32_t* p, int code) {
	if (p == nullptr || !hd451_on()) return;
	const size_t s = hd451_slot(p);
	g_hd451_kp[s].store(p, std::memory_order_relaxed);
	g_hd451_kc[s].store(static_cast<uint32_t>(code), std::memory_order_relaxed);
	g_hd451_kn[static_cast<unsigned>(code) & 15u].fetch_add(1, std::memory_order_relaxed);
}
static int hd451_kept(const uint32_t* p) {
	if (p == nullptr) return 0;
	const size_t s = hd451_slot(p);
	return g_hd451_kp[s].load(std::memory_order_relaxed) == p ? static_cast<int>(g_hd451_kc[s].load(std::memory_order_relaxed)) : 0;
}
static const char* hd451_keep_name(int k) {
	switch (k) {
		case 1: return "kept: acb ring order";
		case 2: return "kept: XQ root";
		case 3: return "kept: ring order (exp 0055)";
		case 5: return "kept: w428 poll, writer on a ring";
		case 6: return "kept: w428 after the head split";
		case 11: return "kept: w428 how 1 (writer on a ring)";
		case 12: return "kept: w428 how 2 (written earlier in this IB)";
		case 13: return "kept: w428 how 3 (writer on a ring after the chain went)";
		default: return "no keep record (the filter's own rule, dropped, or the record overwritten)";
	}
}
static std::atomic<uint64_t> g_hd451_rw[2] {}, g_hd451_rg[2] {}, g_hd451_ro {0};
static std::atomic<uint32_t> g_hd451_rwn {0};
static void hd451_pkt(uint32_t op, const uint32_t* p, uint32_t len, bool done) {
	if (!hd451_on()) return;
	if ((op == 0x3cu || op == 0x93u) && len >= 4 && ((p[1] >> 4u) & 1u) == 0u) {
		g_hd451_rw[done ? 1 : 0].fetch_add(1, std::memory_order_relaxed);
		if (g_hd451_rwn.fetch_add(1, std::memory_order_relaxed) < 16) {
			uint32_t w[8] = {};
			for (uint32_t k = 0; k < 8 && k < len; k++) w[k] = p[k];
			std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): a register-space wait (op 0x%02x) in a %s replay, %s: register 0x%x fn %u [%08x %08x %08x %08x %08x %08x %08x %08x]\n", op,
			             t_cur_kind != nullptr ? t_cur_kind : "?", done ? "the GPU's" : "the soft CP's (it skips register polls)", p[2], p[1] & 7u, w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7]);
		}
	} else if (op == 0x37u && len >= 4 && ((p[1] >> 8u) & 0xfu) == 0u) {
		if (p[2] == 0xc342u || p[2] == 0xc343u) g_hd451_rg[done ? 1 : 0].fetch_add(1, std::memory_order_relaxed);
		else g_hd451_ro.fetch_add(1, std::memory_order_relaxed);
	}
}
static void hd451_summary() {
	std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): replays walked: register-space waits %" PRIu64 " performed by the soft CP, %" PRIu64 " the GPU's; WRITE_DATA to 0xc342/0xc343 %" PRIu64 " performed, %" PRIu64 " the GPU's; to other registers %" PRIu64 "; dispatches walked %" PRIu64 "; keeps by path: acb order %" PRIu64 ", XQ root %" PRIu64 ", ring order %" PRIu64 ", w428 how1 %" PRIu64 " how2 %" PRIu64 " how3 %" PRIu64 ", poll %" PRIu64 ", after split %" PRIu64 "\n",
	             g_hd451_rw[0].load(), g_hd451_rw[1].load(), g_hd451_rg[0].load(), g_hd451_rg[1].load(), g_hd451_ro.load(), g_dispatches.load(), g_hd451_kn[1].load(), g_hd451_kn[2].load(),
	             g_hd451_kn[3].load(), g_hd451_kn[11].load(), g_hd451_kn[12].load(), g_hd451_kn[13].load(), g_hd451_kn[5].load(), g_hd451_kn[6].load());
}
static uint64_t dl451_now() {''')

# (b) every packet a replay walks
old = "\t\t\tif (!done) dl451_write(op, p, len); // exp 0451 (tag dl451)\n"
sub(old, old + "\t\t\thd451_pkt(op, p, len, done); // exp 0451 (tag hd451)\n")

# (a) the keep paths, in the unit's order
codes = [1, 2, 3, None, 5, 6]
site = "t_keep_waits.push_back(p);"
assert t.count(site) == 6, t.count(site)
parts = t.split(site)
t = parts[0]
for k, rest in enumerate(parts[1:]):
    code = "10 + how" if codes[k] is None else str(codes[k])
    if codes[k] is None:
        assert "g_w428_late[how]++" in t[-300:], "site 4 is not w428's how keep"
    t += site + "\n#ifndef BC5_LEAN\nSoftCp::hd451_keep(p, " + code + "); // exp 0451 (tag hd451)\n#endif\n" + rest

# the job record keeps its guest address
old = "\tstd::vector<uint32_t> ibc;\n};\n"
sub(old, "#ifndef BC5_LEAN\n\tconst uint32_t*       src = nullptr; // exp 0451 (tag hd451): the guest IB recorded\n#endif\n" + old)
old = "\tj.t_sub = SoftCp::now_ns(); // tag pl439c\n"
sub(old, old + "\tj.src = ib; // exp 0451 (tag hd451)\n")

# (c) the dump, in xc451's namespace
old = "static void xc_scan() {\n"
sub(old, r'''#ifndef BC5_LEAN
// exp 0451 (tag hd451, c27): see mkhd451s.py
static const char* hd451_where(const uint32_t* g) {
	if (g == nullptr || SoftCp::bc5_rk451_where == nullptr) return "no verdict";
	const int x = SoftCp::bc5_rk451_where(g);
	return x == 1 ? "the GPU runs it" : x == 0 ? "FILTERED OFF the GPU" : "no filter record";
}
static void hd451_wait(const Pl439Job& h, const uint32_t* c, uint32_t off, const bc5::direct::MappingIndex* pm, const char* where_txt) {
	const uint32_t* p  = c + off;
	const uint32_t  op = (p[0] >> 8u) & 0xffu;
	const bool      mem = ((p[1] >> 4u) & 1u) != 0, is64 = op == 0x93u;
	const uint64_t  a   = mem ? ((p[2] & ~3ull) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u)) : p[2];
	const uint64_t  ref = is64 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
	const uint64_t  msk = is64 ? (p[6] | (static_cast<uint64_t>(p[7]) << 32u)) : p[5];
	const uint64_t  ca  = mem ? pl439_cpu_of(a, pm) : 0;
	uint64_t        v   = 0;
	const bool      got = ca != 0 && rd(ca, &v, is64 ? 8 : 4);
	const uint32_t* g   = h.src != nullptr && c == h.ibc.data() ? h.src + off : nullptr;
	std::fprintf(stderr, "[bc5] exp 0451 (tag hd451):   wait at %s+%u: op 0x%02x %s 0x%" PRIx64 " fn %u ref 0x%" PRIx64 " mask 0x%" PRIx64 "; %s; value now %s0x%" PRIx64 "; filter: %s; %s\n", where_txt, off, op,
	             mem ? "memory" : "REGISTER", a, p[1] & 7u, ref, msk, !mem ? "a register poll" : ca != 0 ? "mapped" : "NOT MAPPED (no mapping covers it)", got ? "" : "(unread) ", v, hd451_where(g),
	             SoftCp::hd451_keep_name(g != nullptr ? SoftCp::hd451_kept(g) : 0));
}
static void hd451_dump(const Pl439Job& h, int wr, const Pl439Wait& w, const bc5::direct::MappingIndex* pm) {
	if (!SoftCp::hd451_on()) return;
	static std::atomic<uint32_t> n_dump {0};
	if (n_dump.fetch_add(1) >= 48) return;
	const uint32_t  N = static_cast<uint32_t>(h.ibc.size());
	const uint32_t* c = h.ibc.data();
	std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): head job #%" PRIu64 " %s ring %d queue %d kseq %" PRIu64 ": %u dwords recorded at submission from guest %p; walk %d\n", h.id, h.kind, h.ring, h.queue, h.kseq, N,
	             static_cast<const void*>(h.src), wr);
	auto words = [&](const char* what, const uint32_t* b, uint32_t from, uint32_t to) {
		for (uint32_t i = from; i < to; i += 8) {
			char ln[160];
			int  k = std::snprintf(ln, sizeof ln, "[bc5] exp 0451 (tag hd451):   %s +%u:", what, i);
			for (uint32_t j = i; j < to && j < i + 8 && k > 0 && k < static_cast<int>(sizeof ln) - 10; j++) k += std::snprintf(ln + k, sizeof ln - static_cast<size_t>(k), " %08x", b[j - from]);
			std::fprintf(stderr, "%s\n", ln);
		}
	};
	auto each_wait = [&](uint32_t from, uint32_t to) {
		for (uint32_t i = 0; i < N;) {
			const uint32_t hd = c[i], ty = hd >> 30u;
			uint32_t       len = 1;
			if (ty == 3 || ty == 0) { const uint32_t cn = (hd >> 16u) & 0x3fffu; len = cn == 0x3fffu ? 1 : cn + 2; }
			else if (ty != 2) break;
			if (i + len > N) break;
			const uint32_t op = (hd >> 8u) & 0xffu;
			if (ty == 3 && (op == 0x3cu || op == 0x93u) && len >= 7 && i + len > from && i < to) hd451_wait(h, c, i, pm, "root");
			i += len;
		}
	};
	if (N != 0 && N <= 64) {
		words("job copy", c, 0, N);
		each_wait(0, N);
	} else if (wr == 1 && w.buf == c && w.off < N) {
		const uint32_t from = w.off > 32 ? w.off - 32 : 0, to = std::min<uint32_t>(N, w.off + 32);
		words("job copy", c + from, from, to);
		if (h.src != nullptr) {
			std::vector<uint32_t> live(to - from);
			if (rd(reinterpret_cast<uint64_t>(h.src + from), live.data(), live.size() * 4)) {
				uint32_t diff = 0;
				for (uint32_t k = 0; k < live.size(); k++) diff += live[k] != c[from + k] ? 1 : 0;
				std::fprintf(stderr, "[bc5] exp 0451 (tag hd451):   the guest's words there now: %u of %zu differ from the copy\n", diff, live.size());
				if (diff != 0) words("guest now", live.data(), from, to);
			} else {
				std::fprintf(stderr, "[bc5] exp 0451 (tag hd451):   the guest's words there cannot be read now\n");
			}
		}
		each_wait(w.off, w.off + 1);
		uint32_t found = 0;
		const uint64_t key = w.label & ~3ull;
		for (uint32_t i = 0; i < N && found < 8;) {
			const uint32_t hd = c[i], ty = hd >> 30u;
			uint32_t       len = 1;
			if (ty == 3 || ty == 0) { const uint32_t cn = (hd >> 16u) & 0x3fffu; len = cn == 0x3fffu ? 1 : cn + 2; }
			else if (ty != 2) break;
			if (i + len > N) break;
			const uint32_t  op = (hd >> 8u) & 0xffu;
			const uint32_t* p  = c + i;
			uint64_t        a = 0, v = 0;
			bool            is_w = false;
			if (ty == 3 && op == 0x37u && len >= 5 && ((p[1] >> 8u) & 0xfu) != 0u) a = (p[2] & ~3ull) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u), v = p[4], is_w = true;
			else if (ty == 3 && op == 0x49u && len >= 7 && (p[2] >> 29u) != 0u) a = (p[3] & ~3ull) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u), v = p[5], is_w = true;
			else if (ty == 3 && op == 0x47u && len >= 6 && (p[3] >> 29u) != 0u) a = (p[2] & ~3ull) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u), v = p[4], is_w = true;
			else if (ty == 3 && op == 0x1eu && len >= 5) a = (p[2] & ~3ull) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u), v = p[4], is_w = true;
			if (is_w && a == key) {
				found++;
				std::fprintf(stderr, "[bc5] exp 0451 (tag hd451):   a writer of 0x%" PRIx64 " at root+%u (%s the wait): op 0x%02x value 0x%" PRIx64 " control 0x%08x; filter: %s\n", w.label, i, i < w.off ? "before" : "after", op, v, p[1],
				             hd451_where(h.src != nullptr ? h.src + i : nullptr));
			}
			i += len;
		}
		if (found == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag hd451):   no writer of 0x%" PRIx64 " in the root copy\n", w.label);
	} else if (wr == 1) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag hd451):   its wait is in a piece at %p+%u (not the root)\n", static_cast<const void*>(w.buf), w.off);
	}
	SoftCp::hd451_summary();
}
#endif
static void xc_scan() {
''')

# call it at xc451's 4-s line, for every head (after the ledger's report)
old = "\t\tif (step == 2 && w0.r == 1) SoftCp::dl451_report(w0.w.label); // exp 0451 (tag dl451)\n"
sub(old, old + "\t\tif (step == 2) hd451_dump(h, w0.r, w0.w, pm); // exp 0451 (tag hd451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("mkhd451s: ok")
