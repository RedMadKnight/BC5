#!/usr/bin/env python3
# BC5 exp 0439 (tag sh439, 11-26 after pin boot 4, the top session's order): "who was supposed to write it", in one boot.
# Normal build only; BC5_0439_SH=<dir> turns the records on; the drain change is on with it too.
#   (a) a stall with live waves: after the watchdog's helper call (umr_on_timeout), its wave file is parsed in-process:
#       the PCs by count; for the three commonest, the shader's code from PC-0x200 to PC+0x100 (process_vm_readv at the
#       guest VA, which is the host VA); for the first wave at the commonest PC, every SGPR quad read as a buffer
#       descriptor (base dw0 | (dw1 & 0xffff) << 32) and every SGPR pair as a pointer (dw0 | (dw1 & 0xffff) << 32), each
#       non-zero address read (64 bytes) and classed: a BC5 host label (g_labels), GPU-mapped memory, or unreadable.
#       File <dir>/sh439-waves-<k>.txt.
#   (b) every record: for each head standing at a wait, every packet before the wait in the same buffer whose memory
#       operand (bc5::policy::memory_operands) covers the label, and the 8 dwords before the wait (journal lines
#       "sh439 writer").
#   (c) the drain: after a head's standing wait is released, the head's next waits on labels inside its own command
#       memory (within 1 MiB of the buffer the wait sits in) are released in the same pass (PQ4's 12th stall: one per
#       50-ms pass, past the kernel's 10-s lockup). The helper: one call per run (BC5_0439_UMR_MAX, default 1).
#   (d) every submit: the first time a (queue, kind, dwords) shape appears, a journal line "sh439 shape" (what changes
#       when the free phase ends at ~23.5 s).
# Usage: python3 mksh439.py <d2/new>   (after mkpq439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag sh439)' not in s and '(tag pq439)' in s and '(tag xw439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


HELP = r'''#ifndef BC5_LEAN
// exp 0439 (tag sh439): see mksh439.py
static const char* sh439_dir() {
	static const char* d = std::getenv("BC5_0439_SH");
	return d != nullptr && *d != 0 ? d : nullptr;
}
static bool sh439_read(uint64_t va, void* out, size_t n) {
	struct iovec l {out, n}, r {reinterpret_cast<void*>(va), n};
	return va != 0 && process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(n);
}
static const char* sh439_class(uint64_t a) {
	const uint64_t l0 = reinterpret_cast<uint64_t>(g_labels);
	if (a >= l0 && a < l0 + kLabelsBytes) return "BC5 host label (g_labels)";
	if (g_dev) {
		const auto pm = g_dev->sorted_mappings();
		if (pm != nullptr && covered_sorted(*pm, a & ~7ull, 8)) return "GPU-mapped";
	}
	uint32_t v = 0;
	return sh439_read(a, &v, 4) ? "CPU-readable, not GPU-mapped" : "unreadable";
}
static void sh439_dump(FILE* f, uint64_t va, size_t n) {
	std::vector<uint32_t> w(n / 4);
	if (!sh439_read(va, w.data(), n)) { std::fprintf(f, "  0x%" PRIx64 ": unreadable\n", va); return; }
	for (size_t i = 0; i < w.size(); i += 8) {
		std::fprintf(f, "  0x%" PRIx64 ":", va + i * 4);
		for (size_t j = i; j < i + 8 && j < w.size(); j++) std::fprintf(f, " %08x", w[j]);
		std::fprintf(f, "\n");
	}
}
// (a) the helper's wave file, parsed
static void sh439_waves(const std::string& wave_file, int k) {
	const char* dir = sh439_dir();
	if (dir == nullptr) return;
	FILE* in = std::fopen(wave_file.c_str(), "r");
	if (in == nullptr) return;
	std::map<uint64_t, uint32_t> pcs;
	std::vector<std::pair<uint64_t, std::vector<uint32_t>>> first_sgprs; // the SGPRs of each wave, by its PC
	uint64_t cur_pc = 0;
	std::vector<uint32_t> cur_s;
	char line[1024];
	auto flush = [&]() {
		if (cur_pc != 0) { pcs[cur_pc]++; if (first_sgprs.size() < 4096) first_sgprs.push_back({cur_pc, cur_s}); }
		cur_pc = 0;
		cur_s.clear();
	};
	while (std::fgets(line, sizeof line, in) != nullptr) {
		if (std::strncmp(line, "se", 2) == 0 && std::strstr(line, ".wave") != nullptr) flush();
		if (const char* p = std::strstr(line, "ixSQ_WAVE_PC_LO: ")) {
			const uint64_t lo = std::strtoull(p + 17, nullptr, 16);
			const char*    q  = std::strstr(line, "ixSQ_WAVE_PC_HI: ");
			const uint64_t hi = q != nullptr ? std::strtoull(q + 17, nullptr, 16) : 0;
			cur_pc = (hi << 32u) | lo;
		}
		if (std::strncmp(line, ">SGPRS[", 7) == 0) {
			const char* b = std::strchr(line, '{');
			while (b != nullptr && *b != 0 && *b != '}') {
				char* e = nullptr;
				const unsigned long v = std::strtoul(b + 1, &e, 16);
				if (e == b + 1) break;
				cur_s.push_back(static_cast<uint32_t>(v));
				b = std::strchr(e, ',');
				if (b == nullptr) break;
			}
		}
	}
	flush();
	std::fclose(in);
	const std::string out = std::string(dir) + "/sh439-waves-" + std::to_string(k) + ".txt";
	FILE* f = std::fopen(out.c_str(), "w");
	if (f == nullptr) return;
	std::vector<std::pair<uint32_t, uint64_t>> top;
	for (const auto& [pc, c]: pcs) top.push_back({c, pc});
	std::sort(top.rbegin(), top.rend());
	std::fprintf(f, "# exp 0439 sh439: %zu waves, %zu PCs (from %s)\n", first_sgprs.size(), pcs.size(), wave_file.c_str());
	for (size_t i = 0; i < top.size() && i < 16; i++) std::fprintf(f, "pc 0x%" PRIx64 " waves %u\n", top[i].second, top[i].first);
	for (size_t i = 0; i < top.size() && i < 3; i++) {
		std::fprintf(f, "## code around 0x%" PRIx64 " (from -0x200 to +0x100), %s\n", top[i].second, sh439_class(top[i].second));
		sh439_dump(f, (top[i].second & ~3ull) - 0x200, 0x300);
	}
	if (!top.empty()) {
		for (const auto& [pc, sg]: first_sgprs) {
			if (pc != top[0].second) continue;
			std::fprintf(f, "## the first wave at 0x%" PRIx64 ": %zu SGPRs\n", pc, sg.size());
			std::map<uint64_t, std::string> seen;
			for (size_t q = 0; q + 1 < sg.size(); q++) {
				const uint64_t a = sg[q] | (static_cast<uint64_t>(sg[q + 1] & 0xffffu) << 32u);
				if (a < 0x10000ull || (a >> 40u) != 0) continue;
				seen.emplace(a, "s" + std::to_string(q));
			}
			for (const auto& [a, who]: seen) {
				std::fprintf(f, "## %s -> 0x%" PRIx64 ": %s\n", who.c_str(), a, sh439_class(a));
				if (std::strcmp(sh439_class(a), "unreadable") != 0) sh439_dump(f, a & ~3ull, 64);
			}
			break;
		}
	}
	std::fclose(f);
	journal("sh439: wave file %s parsed: %zu waves, %zu PCs, top 0x%" PRIx64 " (%u); written to %s\n", wave_file.c_str(), first_sgprs.size(), pcs.size(), top.empty() ? 0 : top[0].second,
	        top.empty() ? 0u : top[0].first, out.c_str());
}
static void umr_on_timeout(); // exp 0439 (tag sh439): the helper's call, defined below
// (e) 11-26 after PQ5 (the top session's word): the helper is called from the watchdog's record, before any release, at
// the k-th stall (BC5_0439_SH_DUMP_AT, default 1); with BC5_0439_SH set, no other path calls it (PQ5's one call came
// from the host's fence-timeout probe after the drain had begun, on an idle ring)
static std::atomic<bool> g_sh439_owner {false};
static void sh439_record_dump() {
	if (sh439_dir() == nullptr) return;
	static const int at = [] { const char* e = std::getenv("BC5_0439_SH_DUMP_AT"); return e != nullptr && *e != 0 ? std::atoi(e) : 1; }();
	static int stall = 0;
	if (++stall != at) { journal("sh439: stall %d (the helper fires at stall %d)\n", stall, at); return; }
	journal("sh439: stall %d: the helper from the watchdog's record, before any release, at %.3f s\n", stall, timing_now());
	g_sh439_owner.store(true);
	umr_on_timeout();
	g_sh439_owner.store(false);
}
// (d) a new (queue, kind, dwords) shape; BC5_0439_SH_TEST=<s>: one helper call at s seconds on a healthy run (the stock
// proof of (a)'s parse; the helper halts the waves and resumes them)
static void sh439_shape(const char* kind, uint32_t n) {
	if (sh439_dir() == nullptr || kind == nullptr) return;
	{
		static const double test_s = [] { const char* e = std::getenv("BC5_0439_SH_TEST"); return e != nullptr && *e != 0 ? std::atof(e) : -1.0; }();
		static std::atomic<bool> fired {false};
		if (test_s > 0 && timing_now() >= test_s && !fired.exchange(true)) {
			journal("sh439: test call of the helper at %.3f s (BC5_0439_SH_TEST)\n", timing_now());
			std::thread([] { g_sh439_owner.store(true); umr_on_timeout(); g_sh439_owner.store(false); }).detach();
		}
	}
	static std::mutex mu;
	static std::set<std::tuple<int, std::string, uint32_t>> seen;
	std::lock_guard lk(mu);
	if (seen.size() > 4000) return;
	if (seen.emplace(t_queue_idx, std::string(kind), n).second) journal("sh439 shape: t %.3f s queue %d %s %u dwords (new)\n", timing_now(), t_queue_idx, kind, n);
}
// (f) 11-26 after PQ6: while the xq watchdog owns a stall (record, helper, drain), the completion thread's fence timeout
// waits again instead of probing; PQ6: the helper's 3 s inside the record let the 2-s fence timeout reach the fault
// record (exit 86) before the drain
static std::atomic<bool> g_sh439_wd_busy {false};
static bool sh439_wd_busy() { return sh439_dir() != nullptr && g_sh439_wd_busy.load(); }
#endif
'''
rep("static int w428_rings() {\n", HELP + "static int w428_rings() {\n")
# (f) the busy flag: set when the watchdog takes a stall, cleared at its CONTINUE
rep("\t\tg_xq_drain.store(true);\n\t\txq_request_stop(", "\t\tg_xq_drain.store(true);\n\t\tg_sh439_wd_busy.store(true); // exp 0439 (tag sh439)\n\t\txq_request_stop(")
rep("\t\t\t\tg_xq_drain.store(false);\n\t\t\t\tcontinue;\n", "\t\t\t\tg_xq_drain.store(false);\n\t\t\t\tg_sh439_wd_busy.store(false); // exp 0439 (tag sh439)\n\t\t\t\tcontinue;\n")
# (f) the completion thread: a fence timeout while the watchdog owns the stall waits again (up to 40 x 0.5 s)
rep("\t\t\t\tif (g_dev) r = g_dev->finish(j.seq, j.slot, fence_ns);\n",
    "\t\t\t\tif (g_dev) r = g_dev->finish(j.seq, j.slot, fence_ns);\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\tfor (int shk = 0; g_dev && r.timed_out && shk < 40 && sh439_wd_busy(); shk++) { // exp 0439 (tag sh439): the watchdog owns the stall\n"
    "\t\t\t\t\tif (shk == 0) journal(\"sh439: a fence timeout at %.3f s while the watchdog owns the stall: waiting again\\n\", timing_now());\n"
    "\t\t\t\t\tr = g_dev->finish(j.seq, j.slot, 500'000'000ull);\n"
    "\t\t\t\t}\n"
    "#endif\n")
# (g) the proof label: when the title's flexible page is not GPU-mapped, a word in BC5's own GPU-mapped code area (its last
# page; the watchdog's release reaches it through xw_cpu_of's code-area translation), so XQ_PROOF fires on the stock boot
rep("\t\t\tconst uint64_t va = reinterpret_cast<uint64_t>(page) + 0x100;\n\t\t\tconst auto     pm = g_dev->sorted_mappings();\n\t\t\tif (pm == nullptr || !covered_sorted(*pm, va, 8)) {",
    "\t\t\tuint64_t va = reinterpret_cast<uint64_t>(page) + 0x100;\n\t\t\tconst auto     pm = g_dev->sorted_mappings();\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\tif ((pm == nullptr || !covered_sorted(*pm, va, 8)) && sh439_dir() != nullptr && g_dev->code_area() != nullptr) { // exp 0439 (tag sh439)\n"
    "\t\t\t\tva = bc5::direct::Device::kCodeVa + (8ull << 20) - 0x1000 + 0x100;\n"
    "\t\t\t\t*reinterpret_cast<volatile uint64_t*>(static_cast<uint8_t*>(g_dev->code_area()) + (va - bc5::direct::Device::kCodeVa)) = 0;\n"
    "\t\t\t\tjournal(\"sh439: the proof label in BC5's code area at 0x%\" PRIx64 \" (the title's page is not GPU-mapped)\\n\", va);\n"
    "\t\t\t} else\n"
    "#endif\n"
    "\t\t\tif (pm == nullptr || !covered_sorted(*pm, va, 8)) {")

# (d) at every submit, beside lp439 and pq439
rep("\tpq439_note(ib, num_dwords, kind); // exp 0439 (tag pq439): DCB_KEEP\n",
    "\tpq439_note(ib, num_dwords, kind); // exp 0439 (tag pq439): DCB_KEEP\n\tsh439_shape(kind, num_dwords); // exp 0439 (tag sh439)\n")

# (a) after the helper; one call per run
rep("\tif (!on || n.load() >= 2) return;\n", "\tstatic const int umr_max = [] { const char* e = std::getenv(\"BC5_0439_UMR_MAX\"); return e != nullptr && *e != 0 ? std::atoi(e) : 1; }(); // exp 0439 (tag sh439)\n\tif (!on || n.load() >= umr_max) return;\n")
rep("\tif (k >= 2) return;\n", "\tif (k >= umr_max) return;\n")
# (e) only the watchdog's record (or the stock test) calls the helper when BC5_0439_SH is set
rep("\tstatic const int umr_max = [] {", "#ifndef BC5_LEAN\n\tif (sh439_dir() != nullptr && !g_sh439_owner.load()) return; // exp 0439 (tag sh439): only the watchdog's record\n#endif\n\tstatic const int umr_max = [] {")
# (e) the call: in the watchdog's record, before the drain
rep("\t\t\txw_record(heads, pm0.get());\n", "\t\t\txw_record(heads, pm0.get());\n\t\t\tsh439_record_dump(); // exp 0439 (tag sh439): the helper at the stall, before any release\n")
A = '\t\tstd::fprintf(f, "umr: waves dumped to %s/umr-waves-%d.txt (rc %d, the helper took %.3f s)\\n", dir.c_str(), k, rc, t_umr);'
assert s.count(A) == 1
i = s.index(A)
j = s.index('\n\t}\n', i) + 4  # after the journal block's closing line
s = s[:j] + '#ifndef BC5_LEAN\n\tsh439_waves(dir + "/umr-waves-" + std::to_string(k) + ".txt", k); // exp 0439 (tag sh439)\n#endif\n' + s[j:]

# (b) the head's wait: the writers before it in its buffer
B = '''			        sidx == heads_in.size() - 1 ? "gfx" : std::to_string(sidx).c_str(), h.n, h.kind, h.queue, h.kseq, ks ? "SIGNALLED" : "not signalled", w.label, w.fn, w.ref, w.cur, w.mask, static_cast<const void*>(w.buf), w.off, w.depth, w.passed);
'''
rep(B, B + r'''			if (sh439_dir() != nullptr && w.buf != nullptr) { // exp 0439 (tag sh439): who writes the label, earlier in this buffer
				uint32_t nw = 0;
				for (uint32_t i = 0; i < w.off;) {
					const uint32_t hh = w.buf[i], ty = hh >> 30u;
					uint32_t       ln = 1;
					if (ty == 3 || ty == 0) { const uint32_t cn = (hh >> 16u) & 0x3fffu; ln = cn == 0x3fffu ? 1 : cn + 2; }
					if (i + ln > w.off) break;
					if (ty == 3)
						for (const auto& [a, bytes]: bc5::policy::memory_operands(w.buf + i, ln))
							if (w.label >= (a & ~3ull) && w.label < a + (bytes != 0 ? bytes : 8)) {
								if (nw++ < 8) journal("sh439 writer: head #%" PRIu64 " label 0x%" PRIx64 ": op 0x%02x at dword %u (%u dwords): %08x %08x %08x %08x %08x %08x\n", h.n, w.label, (hh >> 8u) & 0xffu, i, ln,
								                      w.buf[i], ln > 1 ? w.buf[i + 1] : 0, ln > 2 ? w.buf[i + 2] : 0, ln > 3 ? w.buf[i + 3] : 0, ln > 4 ? w.buf[i + 4] : 0, ln > 5 ? w.buf[i + 5] : 0);
							}
					i += ln;
				}
				const uint32_t b0 = w.off >= 8 ? w.off - 8 : 0;
				journal("sh439 writer: head #%" PRIu64 " label 0x%" PRIx64 ": %u packets before the wait name it; the 8 dwords before the wait: %08x %08x %08x %08x %08x %08x %08x %08x; label %s\n", h.n, w.label, nw,
				        w.buf[b0], w.buf[b0 + 1], w.buf[b0 + 2], w.buf[b0 + 3], w.buf[b0 + 4], w.buf[b0 + 5], w.buf[b0 + 6], w.buf[b0 + 7], sh439_class(w.label));
			}
''')

# (c) the drain: a head's self-waits in one pass
C = "\t\t\t\tconst bool ok = xw_release(w);\n\t\t\t\tif (ok) released++;\n"
rep(C, C + r'''				if (ok && sh439_dir() != nullptr) // exp 0439 (tag sh439): its next waits on labels in its own command memory, now
					for (int sw = 0; sw < 512; sw++) {
						XwWait w2;
						if (!xw_head_wait(hd[sidx], pm.get(), w2)) break;
						const uint64_t b0 = reinterpret_cast<uint64_t>(w2.buf);
						if (!(w2.label + (1ull << 20) >= b0 && w2.label < b0 + (1ull << 20))) break;
						if (!xw_release(w2)) break;
						released++;
						if (sw < 4 || sw % 64 == 0) journal("xw439 drain: pass %zu: self-wait %d of head #%" PRIu64 " on 0x%" PRIx64 " (buffer %p+%u) released in the same pass\n", passes, sw + 1, hd[sidx].n, w2.label, static_cast<const void*>(w2.buf), w2.off);
					}
''')
if '#include <set>' not in s:
    rep('#include <deque> // exp 0439 (tag pq439)\n', '#include <deque> // exp 0439 (tag pq439)\n#include <set> // exp 0439 (tag sh439)\n#include <tuple>\n')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mksh439: patched', U)
