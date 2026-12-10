# BC5 exp 0451 (tags xc451, dc451, c16): two catchers on sw451's thread, bc5LleAgc.cpp after mkaw451h.py. Normal
# only, each off unless its word is "1", both need BC5_0451_STALL_CATCH=1 (they run in sw451's 250-ms loop).
# usage: python3 -I mkxc451h.py <src/libs/bc5LleAgc.cpp after mkaw451h.py> <out>
#
# xc451 (BC5_0451_XRING_LOG=1): the cross-ring cycle. When a ring's head job (the oldest job not marked done on that
#   ring in pl439's record) has been in flight 500 ms, and again at 4 s, and it stands at a memory wait (pl439_walk,
#   CPU view), one line: the wait (label, function, reference, mask, value now), and hop by hop to 6 hops: the jobs in
#   flight that write the label (job, kind, ring, queue, its place in its ring, how long ago it was submitted), the
#   head of the first writer's ring and the wait that head stands at, and so on. The line ends at a ring already seen
#   (CYCLE), at a ring head with no standing wait found (it runs), or at a label no job in flight writes (MISSING: not
#   yet submitted, held on the host, a CPU write; the queued APR/AMM buffers that write it are named). A label in the
#   submit gate's page is named so. pl439's done marks lag (no reap of the GFX ring), so a gfx "head" may have
#   finished already; the record says what BC5 submitted, not where the CP is.
# dc451 (BC5_0451_DUMP_READ=1): where the CP is. c15pm's only placing record was the devcoredump of the first
#   timeout, read after the run; the process was alive 10 s longer (the gfx timeout came later). Once a second this
#   catcher looks for a new file in ~/bc5-data/captures/devcoredump/ (the udev copy, the user's own, mode 600, newer
#   than the emulator's start, at least 1 s old), at most 4 files, and from its first 256 KiB reads: the timed-out ring,
#   vmid, GRBM_STATUS, CP_STALLED_STAT1, CP_IB1/IB2 base and CMD_BUFSZ, and each compute queue (HQD) of the dump's
#   vmid (its IB base and read pointer). For each of these addresses that BC5's mappings cover, it reads the guest's
#   memory now (process_vm_readv on itself: an unreadable page gives a line, not a fault) from 256 dwords before to
#   the dwords still to fetch plus 16, finds the packet boundaries that reach the address (the earliest start whose
#   packet chain lands on it), and decodes the last 24 packets before it and those after: WAIT_REG_MEM (memory,
#   function, reference, mask, value now, met or not), WAIT_REG_MEM64, RELEASE_MEM, WRITE_DATA, COPY_DATA,
#   INDIRECT_BUFFER (call or chain), REWIND (VALID now), others by opcode. The CP's fetch runs ahead of its execution:
#   the stall is at or before the fetch address. An IB2 with CMD_BUFSZ 0 is named stale (RUNS.md: 0x800100015000 is
#   the compositor's old value in every record since u36). Packet fields: Mesa 0866ae7 src/amd/common/sid.h (as
#   mkpm451b.py); register names as the dump prints them.
# Both read only: no job is released, reset or changed.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: %s (%d)" % (old[:90], t.count(old))
    t = t.replace(old, new)


CODE = r'''#ifndef BC5_LEAN // exp 0451 (tags xc451, dc451, c16): see mkxc451h.py; both run on sw451's thread
#include <cerrno>
#include <cstdarg>
#include <cstring>
#include <dirent.h>
#include <sys/uio.h>
#include <set>
namespace c16_451 {
static bool env1(const char* n) {
	const char* e = std::getenv(n);
	return e != nullptr && e[0] == '1' && e[1] == 0;
}
// a guest read that cannot fault: process_vm_readv on this process
static bool rd(uint64_t cpu, void* dst, size_t bytes) {
	if (cpu == 0) return false;
	struct iovec l {dst, bytes}, r {reinterpret_cast<void*>(cpu), bytes};
	return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(bytes);
}
static bool now32(uint64_t gpu, const bc5::direct::MappingIndex* pm, uint32_t& v) {
	return rd(pl439_cpu_of(gpu & ~3ull, pm), &v, 4);
}
static bool met(uint32_t fn, uint64_t v, uint64_t ref, uint64_t mask) { // WAIT_REG_MEM functions: Mesa 0866ae7 src/amd/common/sid.h:91-93
	const uint64_t x = v & mask;
	switch (fn) {
		case 0: return true;
		case 1: return x < ref;
		case 2: return x <= ref;
		case 3: return x == ref;
		case 4: return x != ref;
		case 5: return x >= ref;
		case 6: return x > ref;
		default: return false;
	}
}
static const char* gate(uint64_t label) {
	const uint64_t g = reinterpret_cast<uint64_t>(const_cast<const uint64_t*>(&g_sg448_gate[0]));
	return label >= g && label < g + 4096 ? " (the submit gate's page)" : "";
}

// ---------------- xc451
static bool xc_on() {
	static const bool b = [] {
		const bool v = env1("BC5_0451_XRING_LOG");
		if (v)
			std::fprintf(stderr, "[bc5] exp 0451 (tag xc451): BC5_0451_XRING_LOG=1 (a ring head in flight 500 ms and 4 s at a memory wait: the label's writers, their place in their "
			                     "rings and their rings' heads' waits, hop by hop to a cycle or a missing writer)\n");
		return v;
	}();
	return b;
}
static int slot_of(int ring) {
	return ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (ring >= 0 && ring < bc5::direct::kComputeRings ? ring : -1);
}
static void xc_scan() {
	if (!xc_on()) return;
	static std::map<uint64_t, int> said; // head job -> 1 logged at 500 ms, 2 at 4 s
	static uint64_t                lines = 0;
	if (lines >= 2000) return;
	const uint64_t        now = SoftCp::now_ns();
	const int             NS  = bc5::direct::kComputeRings + 1;
	std::vector<Pl439Job> live;
	{
		std::unique_lock lk(g_pl_mu, std::try_to_lock);
		if (!lk.owns_lock()) return;
		std::vector<const Pl439Job*> hd(NS, nullptr);
		for (const Pl439Job& j: g_pl_jobs) {
			if (j.id == 0 || j.done) continue;
			const int s = slot_of(j.ring);
			if (s >= 0 && (hd[s] == nullptr || j.id < hd[s]->id)) hd[s] = &j;
		}
		bool want = false;
		for (const Pl439Job* h: hd) {
			if (h == nullptr || now <= h->t_sub) continue;
			const uint64_t age  = now - h->t_sub;
			const int      step = age >= 4'000'000'000ull ? 2 : age >= 500'000'000ull ? 1 : 0;
			const auto     it   = said.find(h->id);
			if (step > (it == said.end() ? 0 : it->second)) want = true;
		}
		if (!want) return;
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && !j.done) live.push_back(j);
	}
	std::sort(live.begin(), live.end(), [](const Pl439Job& a, const Pl439Job& b) { return a.id < b.id; });
	const auto       pmh = g_dev ? g_dev->sorted_mappings() : nullptr;
	const auto*      pm  = pmh.get();
	std::vector<int> head(NS, -1);
	for (size_t i = 0; i < live.size(); i++) {
		const int s = slot_of(live[i].ring);
		if (s >= 0 && head[s] < 0) head[s] = static_cast<int>(i);
	}
	struct W {
		bool      done = false;
		int       r    = 0;
		Pl439Wait w;
	};
	std::vector<W> hw(NS);
	auto           walk = [&](int s) -> W& {
        W& x = hw[s];
        if (!x.done && head[s] >= 0) {
            x.done            = true;
            const Pl439Job& j = live[static_cast<size_t>(head[s])];
            uint32_t        budget = 1u << 22;
            x.r                    = j.ibc.empty() ? 0 : pl439_walk(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), pm, 0, budget, x.w);
        }
        return x;
	};
	auto writes = [&](const Pl439Job& j, uint64_t label) {
		if (j.ibc.empty()) return false;
		if (pl439_writes(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), label)) return true;
		if (pm == nullptr) return false;
		const auto cr = c105_collect(j.ibc.data(), static_cast<uint32_t>(j.ibc.size()), *pm);
		for (const auto& q: cr.pieces)
			if (q.src != j.ibc.data() && pl439_writes(q.src, q.n, label)) return true;
		return false;
	};
	auto place = [&](size_t i) {
		size_t k = 0;
		for (size_t x = 0; x < i; x++) k += live[x].ring == live[i].ring ? 1 : 0;
		return k;
	};
	char b[768];
	for (int s = 0; s < NS; s++) {
		if (head[s] < 0) continue;
		const Pl439Job& h = live[static_cast<size_t>(head[s])];
		if (now <= h.t_sub) continue;
		const uint64_t age  = now - h.t_sub;
		const int      step = age >= 4'000'000'000ull ? 2 : age >= 500'000'000ull ? 1 : 0;
		int&           st   = said[h.id];
		if (step <= st) continue;
		st = step;
		if (said.size() > 4096) said.clear();
		W& w0 = walk(s);
		std::string o;
		std::snprintf(b, sizeof b, "ring %d head job #%" PRIu64 " %s queue %d kseq %" PRIu64 " in flight %.0f ms", h.ring, h.id, h.kind, h.queue, h.kseq, static_cast<double>(age) / 1e6);
		o += b;
		if (w0.r != 1) {
			std::snprintf(b, sizeof b, ": no standing wait found (walk %d: it runs, its wait is in a piece the walk does not read, or the record lags)", w0.r);
			o += b;
		} else {
			std::vector<bool> seen(NS, false);
			seen[s] = true;
			int cur = s;
			for (int hop = 0; hop < 6; hop++) {
				const W& c = walk(cur);
				std::snprintf(b, sizeof b, "%s waits on 0x%" PRIx64 "%s fn %u ref 0x%" PRIx64 " mask 0x%" PRIx64 " now 0x%" PRIx64 " (%s+%u)", hop == 0 ? ":" : ";", c.w.label, gate(c.w.label), c.w.fn,
				              c.w.ref, c.w.mask, c.w.cur, c.w.buf == live[static_cast<size_t>(head[cur])].ibc.data() ? "root" : "a piece", c.w.off);
				o += b;
				std::vector<size_t> wr;
				for (size_t i = 0; i < live.size() && wr.size() < 8; i++)
					if (writes(live[i], c.w.label)) wr.push_back(i);
				if (wr.empty()) {
					char         apr[1024] = "";
					const size_t na        = bc5_apr_writers0451(c.w.label, apr, sizeof apr);
					std::snprintf(b, sizeof b, " <- MISSING: no job in flight writes it (not yet submitted, held on the host, or a CPU write); queued APR/AMM buffers that write it: %zu%s", na, apr);
					o += b;
					break;
				}
				o += " <- written by";
				for (size_t k = 0; k < wr.size() && k < 4; k++) {
					const Pl439Job& x = live[wr[k]];
					std::snprintf(b, sizeof b, "%s job #%" PRIu64 " %s ring %d queue %d kseq %" PRIu64 ", #%zu in its ring, submitted %.0f ms ago%s", k == 0 ? "" : ",", x.id, x.kind, x.ring, x.queue, x.kseq,
					              place(wr[k]), now > x.t_sub ? static_cast<double>(now - x.t_sub) / 1e6 : 0.0, static_cast<int>(wr[k]) == head[s] ? " (the waiting head itself)" : "");
					o += b;
				}
				if (wr.size() > 4) o += " (+more)";
				const int ns = slot_of(live[wr[0]].ring);
				if (ns < 0) break;
				if (head[ns] != static_cast<int>(wr[0])) {
					std::snprintf(b, sizeof b, "; that ring's head is job #%" PRIu64, live[static_cast<size_t>(head[ns])].id);
					o += b;
				}
				if (seen[ns]) {
					std::snprintf(b, sizeof b, " => CYCLE: back to ring %d's head", live[static_cast<size_t>(head[ns])].ring);
					o += b;
					break;
				}
				seen[ns]    = true;
				const W& nx = walk(ns);
				if (nx.r != 1) {
					std::snprintf(b, sizeof b, "; ring %d's head #%" PRIu64 " has no standing wait found (walk %d: it runs)", live[static_cast<size_t>(head[ns])].ring, live[static_cast<size_t>(head[ns])].id, nx.r);
					o += b;
					break;
				}
				std::snprintf(b, sizeof b, "; ring %d's head #%" PRIu64, live[static_cast<size_t>(head[ns])].ring, live[static_cast<size_t>(head[ns])].id);
				o += b;
				cur = ns;
			}
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag xc451): %s\n", o.c_str());
		if (++lines == 2000) std::fprintf(stderr, "[bc5] exp 0451 (tag xc451): 2000 lines: no more\n");
	}
}

// ---------------- dc451
static bool dc_on() {
	static const bool b = [] {
		const bool v = env1("BC5_0451_DUMP_READ");
		if (v)
			std::fprintf(stderr, "[bc5] exp 0451 (tag dc451): BC5_0451_DUMP_READ=1 (a new devcoredump copy: the CP's IB addresses read from it and the guest's packets there decoded "
			                     "while the process lives)\n");
		return v;
	}();
	return b;
}
static void dc_line(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
static void dc_line(const char* fmt, ...) {
	char    b[640];
	va_list ap;
	va_start(ap, fmt);
	std::vsnprintf(b, sizeof b, fmt, ap);
	va_end(ap);
	std::fprintf(stderr, "[bc5] exp 0451 (tag dc451): %s\n", b);
}
static size_t pk_len(uint32_t h) {
	const uint32_t type = h >> 30;
	if (type == 2) return 1;
	if (type == 3 || type == 0) {
		const uint32_t k = (h >> 16) & 0x3fff;
		return k == 0x3fff ? 0 : k + 2;
	}
	return 0;
}
static void decode(const char* who, uint64_t a, uint32_t left, const bc5::direct::MappingIndex* pm) {
	uint32_t before = 256;
	uint32_t after  = std::min<uint32_t>(left + 16, 2048);
	if (a < before * 4ull || pl439_cpu_of(a - before * 4ull, pm) == 0) before = 0;
	std::vector<uint32_t> d(before + after, 0);
	bool                  ok = false;
	for (int tr = 0; tr < 2 && !ok; tr++) {
		const uint64_t c0 = pl439_cpu_of(a - before * 4ull, pm);
		ok                = c0 != 0 && rd(c0, d.data(), d.size() * 4);
		if (!ok && before != 0) before = 0, d.assign(after, 0);
	}
	if (!ok) {
		dc_line("%s 0x%" PRIx64 ": not readable through BC5's mappings now (not the guest's, or unmapped)", who, a);
		return;
	}
	size_t start = before; // the earliest start whose packet chain lands on index 'before'
	for (size_t k = 0; k < before; k++) {
		size_t i = k;
		while (i < before) {
			const size_t l = pk_len(d[i]);
			if (l == 0) break;
			i += l;
		}
		if (i == before) {
			start = k;
			break;
		}
	}
	std::vector<size_t> at;
	for (size_t i = start; i < d.size();) {
		const size_t l = pk_len(d[i]);
		if (l == 0 || i + l > d.size()) break;
		at.push_back(i);
		i += l;
	}
	size_t first = 0;
	size_t nb    = 0;
	for (size_t x = 0; x < at.size(); x++) nb += at[x] < before ? 1 : 0;
	if (nb > 24) first = nb - 24;
	dc_line("%s 0x%" PRIx64 " (fetch address; %u dwords left to fetch): packets readable from %s%zu dwords before it, %zu before it, %zu from it", who, a, left, start == before ? "" : "-",
	        before - start, nb, at.size() - nb);
	size_t shown = 0;
	for (size_t x = first; x < at.size() && shown < 96; x++, shown++) {
		const size_t    i  = at[x];
		const uint32_t* p  = d.data() + i;
		const size_t    l  = pk_len(p[0]);
		const long      rel = static_cast<long>(i) - static_cast<long>(before);
		const uint32_t  type = p[0] >> 30, op = type == 3 ? (p[0] >> 8) & 0xff : 0x100;
		char            e[400];
		if (op == 0x3c && l >= 7) {
			const uint64_t m  = (static_cast<uint64_t>(p[2]) & ~3ull) | (static_cast<uint64_t>(p[3] & 0xffff) << 32);
			uint32_t       v  = 0;
			const bool     mm = (p[1] & 0x10) != 0;
			const bool     rv = mm && now32(m, pm, v);
			std::snprintf(e, sizeof e, "WAIT_REG_MEM %s %s 0x%" PRIx64 "%s fn %u ref 0x%x mask 0x%x; now %s0x%x: %s", (p[1] & 0x100) != 0 ? "PFP" : "ME", mm ? "mem" : "reg", mm ? m : p[2], mm ? gate(m) : "",
			              p[1] & 7u, p[4], p[5], rv ? "" : "(unread) ", v, !rv ? "?" : met(p[1] & 7u, v, p[4], p[5]) ? "met" : "NOT met");
		} else if (op == 0x93 && l >= 9) { // WAIT_REG_MEM64: Mesa 0866ae7 sid.h PKT3_WAIT_REG_MEM64; TODO(verify): dwords 4-7 = ref lo/hi, mask lo/hi
			const uint64_t m = (static_cast<uint64_t>(p[2]) & ~7ull) | (static_cast<uint64_t>(p[3] & 0xffff) << 32);
			uint32_t       lo = 0, hi = 0;
			const bool     rv = now32(m, pm, lo) && now32(m + 4, pm, hi);
			const uint64_t v = (static_cast<uint64_t>(hi) << 32) | lo, ref = (static_cast<uint64_t>(p[5]) << 32) | p[4], mask = (static_cast<uint64_t>(p[7]) << 32) | p[6];
			std::snprintf(e, sizeof e, "WAIT_REG_MEM64 0x%" PRIx64 "%s fn %u ref 0x%" PRIx64 " mask 0x%" PRIx64 "; now %s0x%" PRIx64 ": %s", m, gate(m), p[1] & 7u, ref, mask, rv ? "" : "(unread) ", v,
			              !rv ? "?" : met(p[1] & 7u, v, ref, mask) ? "met" : "NOT met");
		} else if (op == 0x49 && l >= 8) {
			const uint64_t m = (static_cast<uint64_t>(p[3]) & ~3ull) | (static_cast<uint64_t>(p[4] & 0xffff) << 32);
			std::snprintf(e, sizeof e, "RELEASE_MEM event 0x%x to 0x%" PRIx64 " data 0x%x (dword 2 0x%08x)", p[1] & 0x3f, m, p[5], p[2]);
		} else if (op == 0x37 && l >= 5) {
			std::snprintf(e, sizeof e, "WRITE_DATA to 0x%" PRIx64 " data 0x%x (%zu dwords, dword 1 0x%08x)", static_cast<uint64_t>(p[2]) | (static_cast<uint64_t>(p[3]) << 32), p[4], l - 4, p[1]);
		} else if (op == 0x40 && l >= 6) {
			std::snprintf(e, sizeof e, "COPY_DATA dword 1 0x%08x src 0x%08x%08x dst 0x%08x%08x", p[1], p[3], p[2], p[5], p[4]);
		} else if ((op == 0x3f || op == 0x33) && l >= 4) {
			const uint64_t m = (static_cast<uint64_t>(p[1]) & ~3ull) | (static_cast<uint64_t>(p[2] & 0xffff) << 32);
			std::snprintf(e, sizeof e, "%s %s to 0x%" PRIx64 ", %u dwords", op == 0x33 ? "INDIRECT_BUFFER_CNST" : "INDIRECT_BUFFER", (p[3] & (1u << 20)) != 0 ? "chain" : "call", m, p[3] & 0xfffffu);
		} else if (op == 0x59 && l >= 2) {
			uint32_t   v  = 0;
			const bool rv = rd(pl439_cpu_of(a - before * 4ull + (i + 1) * 4ull, pm), &v, 4);
			std::snprintf(e, sizeof e, "REWIND (VALID %s as read, %s now)", (p[1] & 0x80000000u) != 0 ? "set" : "clear", !rv ? "unreadable" : (v & 0x80000000u) != 0 ? "set" : "clear");
		} else if (type == 2) {
			std::snprintf(e, sizeof e, "type-2 filler");
		} else {
			std::snprintf(e, sizeof e, "op 0x%02x, %zu dwords (header 0x%08x)", op, l, p[0]);
		}
		dc_line("  %s %+ld: %s", who, rel, e);
	}
}
static void dc_one(const std::string& path) {
	FILE* f = std::fopen(path.c_str(), "r");
	if (f == nullptr) {
		dc_line("%s: not opened (%d)", path.c_str(), errno);
		return;
	}
	struct Hqd {
		int      mec = -1, pipe = -1, queue = -1;
		uint64_t vmid = ~0ull, ib_lo = 0, ib_hi = 0, ib_rptr = 0, pq_rptr = 0, active = ~0ull;
	};
	std::vector<Hqd>                   hq;
	std::map<std::string, uint64_t>    reg;
	std::string                        ring;
	uint64_t                           vmid = ~0ull;
	char                               ln[512];
	size_t                             got = 0;
	while (got < (256u << 10) && std::fgets(ln, sizeof ln, f) != nullptr) {
		got += std::strlen(ln);
		char     name[128];
		uint64_t v = 0;
		int      a = 0, b = 0, c = 0;
		if (std::sscanf(ln, "IP Type: %*d Ring Name: %127s", name) == 1) ring = name;
		else if (std::sscanf(ln, "vmid: %" SCNu64, &v) == 1) vmid = v;
		else if (std::sscanf(ln, "mec %d, pipe %d, queue %d", &a, &b, &c) == 3) hq.push_back(Hqd {a, b, c});
		else if (std::sscanf(ln, "%127s %" SCNx64, name, &v) == 2 && std::strncmp(name, "mm", 2) == 0) {
			const std::string n = name;
			if (!hq.empty() && n.rfind("mmCP_HQD_", 0) == 0) {
				Hqd& h = hq.back();
				if (n == "mmCP_HQD_VMID") h.vmid = v;
				else if (n == "mmCP_HQD_IB_BASE_ADDR") h.ib_lo = v;
				else if (n == "mmCP_HQD_IB_BASE_ADDR_HI") h.ib_hi = v;
				else if (n == "mmCP_HQD_IB_RPTR") h.ib_rptr = v;
				else if (n == "mmCP_HQD_PQ_RPTR") h.pq_rptr = v;
				else if (n == "mmCP_HQD_ACTIVE") h.active = v;
			} else if (hq.empty() && reg.find(n) == reg.end()) reg[n] = v;
		}
	}
	std::fclose(f);
	auto R = [&](const char* n) { const auto it = reg.find(n); return it == reg.end() ? ~0ull : it->second; };
	dc_line("%s: ring %s timed out, vmid %" PRIu64 "; GRBM_STATUS 0x%" PRIx64 " CP_STALLED_STAT1 0x%" PRIx64 " STAT2 0x%" PRIx64 "; GRBM_STATUS_SE0..3 0x%" PRIx64 " 0x%" PRIx64 " 0x%" PRIx64 " 0x%" PRIx64,
	        path.c_str(), ring.c_str(), vmid, R("mmGRBM_STATUS"), R("mmCP_STALLED_STAT1"), R("mmCP_STALLED_STAT2"), R("mmGRBM_STATUS_SE0"), R("mmGRBM_STATUS_SE1"), R("mmGRBM_STATUS_SE2"),
	        R("mmGRBM_STATUS_SE3"));
	const auto     pmh = g_dev ? g_dev->sorted_mappings() : nullptr;
	const uint64_t ib1 = (R("mmCP_IB1_BASE_LO") & 0xfffffffcull) | ((R("mmCP_IB1_BASE_HI") & 0xffffull) << 32);
	const uint64_t ib2 = (R("mmCP_IB2_BASE_LO") & 0xfffffffcull) | ((R("mmCP_IB2_BASE_HI") & 0xffffull) << 32);
	const uint64_t l1 = R("mmCP_IB1_CMD_BUFSZ"), l2 = R("mmCP_IB2_CMD_BUFSZ");
	dc_line("gfx CP: IB1 0x%" PRIx64 " CMD_BUFSZ 0x%" PRIx64 " BUFSZ 0x%" PRIx64 "; IB2 0x%" PRIx64 " CMD_BUFSZ 0x%" PRIx64 " BUFSZ 0x%" PRIx64 "%s", ib1, l1, R("mmCP_IB1_BUFSZ"), ib2, l2, R("mmCP_IB2_BUFSZ"),
	        ib2 == 0x800100015000ull ? " (IB2: the compositor's stale value of every record since u36)" : "");
	if (ib1 != 0) decode("gfx IB1", ib1, static_cast<uint32_t>(std::min<uint64_t>(l1, 4096)), pmh.get());
	if (ib2 != 0 && ib2 != 0x800100015000ull) decode("gfx IB2", ib2, static_cast<uint32_t>(std::min<uint64_t>(l2, 4096)), pmh.get());
	for (const Hqd& h: hq) {
		if (h.vmid != vmid) continue;
		const uint64_t ib = (h.ib_lo & 0xfffffffcull) | ((h.ib_hi & 0xffffull) << 32);
		dc_line("compute mec %d pipe %d queue %d (vmid %" PRIu64 ", active 0x%" PRIx64 "): IB 0x%" PRIx64 " IB_RPTR 0x%" PRIx64 " PQ_RPTR 0x%" PRIx64, h.mec, h.pipe, h.queue, h.vmid, h.active, ib, h.ib_rptr,
		        h.pq_rptr);
		if (ib != 0) {
			char who[48];
			std::snprintf(who, sizeof who, "mec%d.%d.%d IB", h.mec, h.pipe, h.queue);
			decode(who, ib, 64, pmh.get());
		}
	}
	std::fflush(stderr);
}
static void dc_poll() {
	if (!dc_on()) return;
	static const time_t      t_start = std::time(nullptr);
	static std::set<std::string> seen;
	static int               n    = 0;
	static uint64_t          last = 0;
	const uint64_t           now  = SoftCp::now_ns();
	if (n >= 4 || now - last < 1'000'000'000ull) return;
	last             = now;
	const char* home = std::getenv("HOME");
	if (home == nullptr) return;
	const std::string dir = std::string(home) + "/bc5-data/captures/devcoredump";
	DIR*              dd  = opendir(dir.c_str());
	if (dd == nullptr) return;
	std::vector<std::string> fresh;
	while (const dirent* e = readdir(dd)) {
		const std::string nm = e->d_name;
		if (nm.find("devcd") == std::string::npos || seen.count(nm) != 0) continue;
		const std::string p = dir + "/" + nm;
		struct stat       st {};
		if (stat(p.c_str(), &st) != 0 || st.st_mtime < t_start || std::time(nullptr) - st.st_mtime < 1) continue;
		fresh.push_back(p);
		seen.insert(nm);
	}
	closedir(dd);
	std::sort(fresh.begin(), fresh.end());
	for (const std::string& p: fresh)
		if (n++ < 4) dc_one(p);
}
} // namespace c16_451
#endif
'''

# ---- the code, before sw451_start (after ed451_exit, mkaw451h.py)
sub("static void sw451_start() {\n", CODE + "static void sw451_start() {\n")

# ---- both in sw451's loop, also after the exit gate is not wanted: before the gate check
sub("""				if (g_pl_exit.load()) {
#ifndef BC5_LEAN
					ed451_exit(); // exp 0451 (tag ed451)
#endif
					continue;
				}
""", """#ifndef BC5_LEAN
				c16_451::dc_poll(); // exp 0451 (tag dc451, c16): BC5_0451_DUMP_READ=1
#endif
				if (g_pl_exit.load()) {
#ifndef BC5_LEAN
					ed451_exit(); // exp 0451 (tag ed451)
#endif
					continue;
				}
#ifndef BC5_LEAN
				c16_451::xc_scan(); // exp 0451 (tag xc451, c16): BC5_0451_XRING_LOG=1
#endif
""")

open(out, "wb").write(t.encode("utf-8"))
print("mkxc451h: ok")
