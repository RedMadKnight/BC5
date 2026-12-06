# BC5 exp 0451 (tag vf451): each GPU VM fault against the mappings, the submits and the GPU unmaps of the second before
# it (u21, normal only; lean has none of it).
# usage: python3 -I mkvf451.py <src/libs/bc5LleAgc.cpp> <out>
#
# Run u20b (ts451 on) ended in gfxhub page faults (client TCP, vmid 6, IH rings 24 and 40) 11 s before F956's hang.
# BC5_0451_VM_FAULT=1 starts, at the first submit, a thread that follows the kernel log (journalctl -k -f, started with
# posix_spawn: its vfork-like clone copies no page tables, so the pinned guest memory is not copied for the child). For
# each fault block (the "page fault (src_id ring vmid pasid)" line and its "in page starting at address", status,
# client and RW lines) it writes one record to stderr:
# - the fault's page, vmid, IH ring, pasid, client, status, the kernel's time and how late the record is;
# - the GPU mappings just below and just above the page (sorted_mappings: va, size, shared or userptr, readonly) and
#   whether one covers it; the host mapping (/proc/self/maps) that holds it, or the nearest below and above;
# - the submits of the second before the fault (kind, libdrm ring, kernel seq, IB, dwords), the last 48 of them, and a
#   count per ring: the kernel's timeout lines name rings by seq, so the ring of the faulting job can be matched;
# - the GPU unmaps of that second (unmap_shared, unmap_userptr, scratch unmaps, freed BOs) near the page (64 MiB), and
#   their count. The AMM side (maps and unmaps by seq and time) comes from KYTY_BC5_AMM_TRACE=1's lines, whose "mono"
#   time is the same clock as the kernel's: matched after the run.
# Kernel ring timeouts and resets are copied into the log too, so the order against BC5's own lines is kept.
# The first 32 fault pages get a record; later ones are counted.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("""#include "bc5/direct.hpp"
""", """#include "bc5/direct.hpp"
#include <fcntl.h>
#include <poll.h>
#include <spawn.h>
#include <fstream>
#include <mutex>
#include <set>
#include <thread>
extern char** environ;
// exp 0451 (tag vf451): see mkvf451.py; empty in lean. C linkage: defined inside the unit's own namespace further down
extern "C" void bc5_vf451_note_sub(const char* kind, int qring, const uint32_t* ib, uint32_t n, const bc5::direct::SubmitResult* r);
extern "C" void bc5_vf451_note_um(char what, uint64_t va, uint64_t size);
""")

sub("""#ifndef BC5_LEAN // exp 0448 (tag pf448): see mkr448l.py
""", r"""#ifndef BC5_LEAN // exp 0451 (tag vf451): BC5_0451_VM_FAULT=1, see mkvf451.py
namespace vf451 {
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_VM_FAULT");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag vf451): BC5_0451_VM_FAULT=1 (each gfxhub fault in the kernel log against the GPU and host mappings, the submits and the GPU unmaps of the second before it)\n");
		return b;
	}();
	return v;
}
static uint64_t mono_ns() {
	struct timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
}
struct Sub {
	uint64_t    t = 0, ib = 0, seq = 0;
	const char* kind = nullptr;
	uint32_t    n = 0;
	int         qring = 0, ring = 0;
	bool        ok = false;
};
struct Um {
	uint64_t t = 0, va = 0, size = 0;
	char     what = 0;
};
constexpr uint64_t           kN = 8192;
static Sub                   g_sub[kN];
static Um                    g_um[kN];
static std::atomic<uint64_t> g_subn {0}, g_umn {0};
static void                  reader();
static void                  start() {
	static std::once_flag f;
	std::call_once(f, [] { std::thread(reader).detach(); });
}
static void host_maps(uint64_t a) {
	std::ifstream m("/proc/self/maps");
	std::string   line, below, above, in;
	uint64_t      bd = ~0ull, ad = ~0ull;
	while (std::getline(m, line)) {
		uint64_t lo = 0, hi = 0;
		if (std::sscanf(line.c_str(), "%" SCNx64 "-%" SCNx64, &lo, &hi) != 2) continue;
		if (a >= lo && a < hi) in = line;
		else if (hi <= a && a - hi < bd) bd = a - hi, below = line;
		else if (lo > a && lo - a < ad) ad = lo - a, above = line;
	}
	if (!in.empty()) std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   host: IN %s\n", in.c_str());
	else std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   host: no mapping holds it; below (0x%" PRIx64 " under): %s; above (0x%" PRIx64 " over): %s\n", bd, below.empty() ? "none" : below.c_str(), ad,
	                  above.empty() ? "none" : above.c_str());
}
static void gpu_maps(uint64_t a) {
	if (!g_finish_mutex.try_lock_shared()) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   GPU mappings: not read (the device is being replaced)\n");
		return;
	}
	std::shared_ptr<const bc5::direct::MappingIndex> pm = g_dev ? g_dev->sorted_mappings() : nullptr;
	g_finish_mutex.unlock_shared();
	if (!pm) return;
	const auto& v  = *pm;
	size_t      lo = 0, hi = v.size(); // the first mapping above a
	while (lo < hi) {
		const size_t mid = (lo + hi) / 2;
		if (v[mid].va <= a) lo = mid + 1;
		else hi = mid;
	}
	const auto kind = [](const bc5::direct::Mapping& m) { return m.shared ? (m.readonly ? "shared, readonly" : "shared") : (m.readonly ? "userptr, readonly" : "userptr"); };
	if (lo > 0) {
		const auto& m = v[lo - 1];
		std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   GPU mapping below: 0x%" PRIx64 " +0x%" PRIx64 " (%s): %s\n", m.va, m.size, kind(m),
		             a < m.va + m.size ? "COVERS the page now" : "ends before it");
	} else std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   GPU mapping below: none\n");
	if (lo < v.size()) std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   GPU mapping above: 0x%" PRIx64 " +0x%" PRIx64 " (%s), 0x%" PRIx64 " over the page\n", v[lo].va, v[lo].size, kind(v[lo]), v[lo].va - a);
	else std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   GPU mapping above: none\n");
	std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   %zu GPU mappings in all\n", v.size());
}
struct Fault {
	bool        open = false, have_addr = false;
	double      kt   = 0;
	unsigned    ring = 0, vmid = 0, pasid = 0;
	uint64_t    addr = 0;
	uint32_t    status = 0;
	std::string client, rw;
};
static void report(const Fault& f, unsigned* shown, uint64_t* more, std::set<uint64_t>* seen) {
	if (!f.have_addr) return;
	if (*shown >= 32 || !seen->insert(f.addr).second) {
		(*more)++;
		return;
	}
	(*shown)++;
	const uint64_t now = mono_ns();
	const uint64_t ft  = f.kt > 0 ? static_cast<uint64_t>(f.kt * 1e9) : now;
	std::fprintf(stderr, "[bc5] exp 0451 (tag vf451): GPU VM fault %u: page 0x%016" PRIx64 ", vmid %u, IH ring %u, pasid %u, client %s, status 0x%08x%s%s; kernel time %.6f, read %.1f ms later (%" PRIu64 " repeats or later pages counted so far)\n", *shown,
	             f.addr, f.vmid, f.ring, f.pasid, f.client.empty() ? "(not printed)" : f.client.c_str(), f.status, f.rw.empty() ? "" : ", ", f.rw.c_str(), f.kt, (static_cast<double>(now) - static_cast<double>(ft)) / 1e6, *more);
	gpu_maps(f.addr);
	host_maps(f.addr);
	const uint64_t lo = ft > 1000000000ull ? ft - 1000000000ull : 0, hi = ft + 50000000ull;
	const uint64_t ns = g_subn.load(), nu = g_umn.load();
	uint64_t       per[bc5::direct::kComputeRings + 1] = {};
	std::vector<Sub> win;
	for (uint64_t k = ns > kN ? ns - kN : 0; k < ns; k++) {
		const Sub s = g_sub[k % kN];
		if (s.t < lo || s.t > hi) continue;
		win.push_back(s);
		per[s.qring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (s.qring >= 0 && s.qring < bc5::direct::kComputeRings ? s.qring : bc5::direct::kComputeRings)]++;
	}
	std::string pr;
	for (int r = 0; r <= bc5::direct::kComputeRings; r++)
		if (per[r] != 0) pr += (r == bc5::direct::kComputeRings ? std::string(" gfx ") : " c" + std::to_string(r) + " ") + std::to_string(per[r]);
	std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   %zu submits from 1 s before to 50 ms after:%s\n", win.size(), pr.c_str());
	for (size_t i = win.size() > 48 ? win.size() - 48 : 0; i < win.size(); i++) {
		const Sub& s = win[i];
		std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):     %+9.3f ms %-8.8s ring %d (asked %d) seq %" PRIu64 " ib 0x%" PRIx64 " %u dw%s\n", (static_cast<double>(s.t) - static_cast<double>(ft)) / 1e6, s.kind ? s.kind : "?", s.ring,
		             s.qring, s.seq, s.ib, s.n, s.ok ? "" : " NOT OK");
	}
	uint64_t all = 0, near_n = 0;
	for (uint64_t k = nu > kN ? nu - kN : 0; k < nu; k++) {
		const Um u = g_um[k % kN];
		if (u.t < lo || u.t > hi) continue;
		all++;
		const uint64_t e = u.va + u.size;
		const bool near = u.what != 'F' && (f.addr + (64ull << 20) >= u.va) && (u.size == 0 ? u.va : e) + (64ull << 20) >= f.addr;
		if (!near || near_n >= 24) continue;
		near_n++;
		std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):     unmap %c 0x%" PRIx64 " +0x%" PRIx64 " at %+9.3f ms%s\n", u.what, u.va, u.size, (static_cast<double>(u.t) - static_cast<double>(ft)) / 1e6,
		             f.addr >= u.va && f.addr < e ? " (HELD the page)" : "");
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag vf451):   %" PRIu64 " GPU unmaps or frees in that window, %" PRIu64 " of them within 64 MiB of the page\n", all, near_n);
}
static void reader() {
	int fds[2];
	if (pipe2(fds, O_CLOEXEC) != 0) return;
	posix_spawn_file_actions_t fa;
	posix_spawn_file_actions_init(&fa);
	posix_spawn_file_actions_adddup2(&fa, fds[1], 1);
	posix_spawn_file_actions_addopen(&fa, 2, "/dev/null", O_WRONLY, 0);
	char* argv[] = {const_cast<char*>("journalctl"), const_cast<char*>("-k"), const_cast<char*>("-f"), const_cast<char*>("-n"), const_cast<char*>("0"), const_cast<char*>("-o"), const_cast<char*>("short-monotonic"), const_cast<char*>("--no-pager"), nullptr};
	pid_t     pid    = 0;
	const int rc     = posix_spawnp(&pid, "journalctl", &fa, nullptr, argv, environ);
	posix_spawn_file_actions_destroy(&fa);
	::close(fds[1]);
	if (rc != 0) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag vf451): journalctl did not start (%d); no fault records\n", rc);
		::close(fds[0]);
		return;
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag vf451): following the kernel log (journalctl pid %d)\n", static_cast<int>(pid));
	Fault              cur;
	unsigned           shown = 0;
	uint64_t           more  = 0;
	std::set<uint64_t> seen;
	std::string        buf;
	char               chunk[4096];
	const auto close_cur = [&] {
		if (cur.open) report(cur, &shown, &more, &seen);
		cur = Fault {};
	};
	for (;;) {
		struct pollfd p {fds[0], POLLIN, 0};
		const int     pr = ::poll(&p, 1, 100);
		if (pr == 0) { // 100 ms without a line: the block is complete
			close_cur();
			continue;
		}
		if (pr < 0) continue;
		const ssize_t got = ::read(fds[0], chunk, sizeof(chunk));
		if (got <= 0) break;
		buf.append(chunk, static_cast<size_t>(got));
		size_t nl;
		while ((nl = buf.find('\n')) != std::string::npos) {
			const std::string line = buf.substr(0, nl);
			buf.erase(0, nl + 1);
			double kt = 0;
			std::sscanf(line.c_str(), " [ %lf]", &kt);
			if (const char* q = std::strstr(line.c_str(), "page fault (src_id:")) {
				close_cur();
				cur.open = true;
				cur.kt   = kt;
				if (const char* r = std::strstr(q, "ring:")) std::sscanf(r, "ring:%u vmid:%u pasid:%u", &cur.ring, &cur.vmid, &cur.pasid);
			} else if (const char* q = std::strstr(line.c_str(), "in page starting at address 0x")) {
				if (cur.open && !cur.have_addr) cur.addr = std::strtoull(q + std::strlen("in page starting at address "), nullptr, 16), cur.have_addr = true;
			} else if (const char* q = std::strstr(line.c_str(), "PROTECTION_FAULT_STATUS:0x")) {
				if (cur.open) cur.status = static_cast<uint32_t>(std::strtoul(std::strchr(q, ':') + 1, nullptr, 16));
			} else if (const char* q = std::strstr(line.c_str(), "Faulty UTCL2 client ID: ")) {
				if (cur.open) cur.client = std::string(q + std::strlen("Faulty UTCL2 client ID: "));
			} else if (const char* q = std::strstr(line.c_str(), "RW: 0x")) {
				if (cur.open) cur.rw = std::string(q);
			} else if (cur.open && (std::strstr(line.c_str(), "MORE_FAULTS") || std::strstr(line.c_str(), "WALKER_ERROR") || std::strstr(line.c_str(), "PERMISSION_FAULTS") ||
			                        std::strstr(line.c_str(), "MAPPING_ERROR") || std::strstr(line.c_str(), "Process ") || std::strstr(line.c_str(), "process "))) {
				// part of the block
			} else {
				close_cur();
				if (std::strstr(line.c_str(), "timeout") != nullptr || std::strstr(line.c_str(), "reset") != nullptr || std::strstr(line.c_str(), "amdgpu") != nullptr)
					std::fprintf(stderr, "[bc5] exp 0451 (tag vf451): kernel at %.1f ms: %s\n", (static_cast<double>(mono_ns()) / 1e6), line.c_str());
			}
		}
	}
	close_cur();
	::close(fds[0]);
}
extern "C" void bc5_vf451_note_sub(const char* kind, int qring, const uint32_t* ib, uint32_t n, const bc5::direct::SubmitResult* rp) {
	if (!on() || rp == nullptr) return;
	const bc5::direct::SubmitResult& r = *rp;
	start();
	Sub s;
	s.t    = mono_ns();
	s.ib   = reinterpret_cast<uint64_t>(ib);
	s.seq  = r.seq_no;
	s.kind = kind;
	s.n    = n;
	s.qring = qring;
	s.ring  = r.ring;
	s.ok    = r.ok || r.pending;
	g_sub[g_subn.fetch_add(1) % kN] = s;
}
extern "C" void bc5_vf451_note_um(char what, uint64_t va, uint64_t size) {
	if (!on()) return;
	Um u;
	u.t    = mono_ns();
	u.va   = va;
	u.size = size;
	u.what = what;
	g_um[g_umn.fetch_add(1) % kN] = u;
}
} // namespace vf451
#else
extern "C" void bc5_vf451_note_sub(const char*, int, const uint32_t*, uint32_t, const bc5::direct::SubmitResult*) {}
extern "C" void bc5_vf451_note_um(char, uint64_t, uint64_t) {}
#endif
#ifndef BC5_LEAN // exp 0448 (tag pf448): see mkr448l.py
""")

sub("""	mec_back(r.executed_offsets);
	fl_back(r.executed_offsets); // experiment 0404
#ifndef BC5_LEAN
	if (w428_rings() > 0) {""", """	mec_back(r.executed_offsets);
	fl_back(r.executed_offsets); // experiment 0404
	bc5_vf451_note_sub(kind, qring, ib, num_dwords, &r); // exp 0451 (tag vf451)
#ifndef BC5_LEAN
	if (w428_rings() > 0) {""")
sub("g_dev->unmap_shared(m.va);", "g_dev->unmap_shared(m.va), bc5_vf451_note_um('S', m.va, m.size); // exp 0451 (tag vf451)", 2)
sub("const bool ok = g_dev->unmap_userptr(m.va);", "const bool ok = g_dev->unmap_userptr(m.va);\n\t\tbc5_vf451_note_um('U', m.va, m.size); // exp 0451 (tag vf451)")
sub("			g_dev->unmap_shared(va);\n", "			g_dev->unmap_shared(va), bc5_vf451_note_um('C', va, n); // exp 0451 (tag vf451)\n")
sub("for (const uint32_t id: retired) g_dev->free_shared(id);", "for (const uint32_t id: retired) g_dev->free_shared(id), bc5_vf451_note_um('F', id, 0); // exp 0451 (tag vf451)")
open(out, "wb").write(t.encode("utf-8"))
print("vf451: GPU VM faults against the mappings, submits and GPU unmaps of the second before")
