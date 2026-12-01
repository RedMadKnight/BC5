#!/usr/bin/env python3
# BC5 exp 0448 (tag gw448): the writers census: every packet of a submitted buffer that writes memory in a page that
# holds a waited label, and whether the host registered it. Step 1 of kit/GATE-OPENER.md. Logged only: no behaviour
# changes. Normal build only (every added line is under #ifndef BC5_LEAN), off unless BC5_0448_WRITERS=1, nothing
# keyed to a title.
# Usage: python3 mkgw448.py <dir>      (<dir>/bc5LleAgc.cpp with mkwt448.py and mkwp448.py applied)
# Where it looks: register_label_writes, which the host calls once for each submitted buffer and once for each of its
# chained and called pieces (exp 0439, tag cw439). There the whole buffer is walked, not only the packets the filter
# let through, so a write the filter dropped is seen too.
# Which pages: the page of every label a wait of the submit path was held on (the place the write watch arms; this
# census keeps its own list, so it does not need BC5_0448_WATCH). At most 64 pages.
# Which packets (the address fields as the unit's own readers have them; the two marked TODO(verify) have no reader in
# the unit and follow Mesa's sid.h layout, src/amd/common/sid.h in the box's ~/src/mesa):
#   0x37 WRITE_DATA       address 2/3, sel = DST_SEL         registered when DST_SEL is 1, 2 or 5 and 5 dwords or more
#   0x49 RELEASE_MEM      address 3/4, sel = DATA_SEL        registered when DATA_SEL is 1 or 2 and 8 dwords
#   0x47 EVENT_WRITE_EOP  address 2/3, sel = DATA_SEL        registered when DATA_SEL is 1 or 2 and 6 dwords or more
#   0x1e ATOMIC_MEM       address 2/3, sel = the operation   never registered there
#   0x46 EVENT_WRITE      address 2/3 when 4 dwords or more, sel = the event type      never registered
#   0x48 EVENT_WRITE_EOS  address 2/3, sel = the command     never registered   TODO(verify): layout from sid.h
#   0x40 COPY_DATA        address 4/5 (the destination), sel = DST_SEL                 never registered
#   0x50 DMA_DATA         address 4/5 (the destination), sel = dword 1 bits 21:20      never registered   TODO(verify)
#   0x3c / 0x93 a wait on memory: address 2/3, listed as "wait" so that a buffer's waits and writes read in order
# Lines (where the waits census writes), each starting "[gw448]":
#   page: ...   a page entering the list
#   ev ...      one packet: time (the write watch's clock), the submit's number, the kernel sequence number, ring,
#               completion lane, the submitting thread, dcb or acb, piece (0 the buffer itself, 1.. its pieces in the
#               order they are registered), the buffer's size, the dword, opcode, sel, address, the data for a
#               RELEASE_MEM or EOP (the label's new value), and: executed or NOT EXECUTED (the filter dropped it),
#               registered or not registered. The first 30000 are written as they come; after that they are kept in
#               a ring of 4096 and written at a wait of 5 ms or more and at a fault record.
#   sum ...     every 60 s and at a fault record: one line per distinct (address, opcode, sel, kind, ring, executed,
#               registered) with its count and its first and last time. At most 600 kinds.
import os
import sys

assert len(sys.argv) == 2, 'usage: mkgw448.py <dir>'
D = sys.argv[1]


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    assert 'gw448' not in raw, name + ': already applied'
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf, n0):
    assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1], name + ': the #if / #endif balance changed'
    open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))


def rep(s, a, b, name, count=1):
    assert s.count(a) == count, '%s: anchor %r found %d times, not %d' % (name, a[:70], s.count(a), count)
    return s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


CORE = r'''// exp 0448 (tag gw448): the writers census (mkgw448.py), off unless BC5_0448_WRITERS=1. Every packet of a submitted
// buffer or piece that writes, or waits on, memory in a page holding a waited label; whether the filter let it run and
// whether register_label_writes takes it. Logged only.
namespace gw448 {
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_WRITERS");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
constexpr int    kPages = 64;
constexpr size_t kRing  = 4096;
constexpr size_t kSigs  = 600;
struct Ev {
	double   t;
	uint64_t submit, seq, addr, data;
	uint32_t n, q, piece;
	int      ring, cq, tid;
	uint8_t  op, sel, flags; // flags: 1 executed, 2 registered, 4 a wait
	char     kind;
};
struct Sig {
	uint64_t addr, count;
	double   first, last;
	int      ring;
	uint8_t  op, sel, flags;
	char     kind;
};
static std::atomic<uint64_t>     g_pages[kPages];
static std::atomic<int>          g_n {0};
static std::mutex                g_mu;
static std::vector<Ev>           g_ring;                                              // under g_mu
static std::vector<Sig>          g_sig;                                               // under g_mu
static uint64_t                  g_head = 0, g_written = 0, g_lines = 0, g_sig_lost = 0; // under g_mu
static double                    g_table_t = 0;                                       // under g_mu
static thread_local const char* t_kind   = "?";
static thread_local uint64_t    t_submit = 0;
static thread_local int         t_cq     = -1;
static thread_local uint32_t    t_piece  = 0;
static double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static bool   watched(uint64_t a) {
	const uint64_t page = a & ~0xfffull;
	const int      n    = g_n.load(std::memory_order_acquire);
	for (int i = 0; i < n; i++) {
		if (g_pages[i].load(std::memory_order_relaxed) == page) return true;
	}
	return false;
}
static void page(uint64_t label) {
	if (!on() || label == 0 || watched(label)) return;
	std::lock_guard lk(g_mu);
	if (watched(label)) return;
	const int n = g_n.load();
	if (n >= kPages) return;
	g_pages[n].store(label & ~0xfffull, std::memory_order_relaxed);
	g_n.store(n + 1, std::memory_order_release);
	std::fprintf(wt448_out(), "[gw448] page: t=%.6f 0x%" PRIx64 " (of the waited label 0x%" PRIx64 "), %d in the list\n", now(), label & ~0xfffull, label & ~3ull, n + 1);
}
static void ctx(const char* kind, uint64_t submit, int cq) {
	t_kind   = kind != nullptr ? kind : "?";
	t_submit = submit;
	t_cq     = cq;
	t_piece  = 0;
}
static void print(const Ev& e) {
	std::fprintf(wt448_out(), "[gw448] ev t=%.6f submit #%" PRIu64 " seq 0x%" PRIx64 " ring %d cq %d tid %d %ccb piece %u of %u dwords, dword %u: op 0x%02x sel %u addr 0x%" PRIx64 " data 0x%" PRIx64 "; %s, %s\n",
	             e.t, e.submit, e.seq, e.ring, e.cq, e.tid, e.kind, e.piece, e.n, e.q, static_cast<unsigned>(e.op), static_cast<unsigned>(e.sel), e.addr, e.data,
	             (e.flags & 1u) != 0 ? "executed" : "NOT EXECUTED", (e.flags & 4u) != 0 ? "wait" : ((e.flags & 2u) != 0 ? "registered" : "not registered"));
}
static void table_locked(const char* why) {
	std::fprintf(wt448_out(), "[gw448] table (%s): t=%.6f, %zu kinds, %" PRIu64 " packets beyond the %zu kinds, %" PRIu64 " packets in all, %d pages\n", why, now(), g_sig.size(), g_sig_lost, kSigs, g_head,
	             g_n.load());
	for (const Sig& s: g_sig) {
		std::fprintf(wt448_out(), "[gw448] sum addr 0x%" PRIx64 " op 0x%02x sel %u %ccb ring %d; %s, %s: x%" PRIu64 " first t=%.6f last t=%.6f\n", s.addr, static_cast<unsigned>(s.op), static_cast<unsigned>(s.sel),
		             s.kind, s.ring, (s.flags & 1u) != 0 ? "executed" : "NOT EXECUTED", (s.flags & 4u) != 0 ? "wait" : ((s.flags & 2u) != 0 ? "registered" : "not registered"), s.count, s.first, s.last);
	}
}
static void tail_locked(const char* why) {
	const uint64_t from = g_head - g_written > kRing ? g_head - kRing : g_written;
	if (from == g_head) return;
	std::fprintf(wt448_out(), "[gw448] tail (%s): %" PRIu64 " packets not written yet, the last %" PRIu64 " follow\n", why, g_head - g_written, g_head - from);
	for (uint64_t k = from; k < g_head; k++) print(g_ring[k % kRing]);
	g_written = g_head;
}
static void wait_end(uint64_t dur_ns) { // a wait of the submit path ended
	if (!on() || dur_ns < 5'000'000ull) return;
	std::lock_guard lk(g_mu);
	tail_locked("a wait of the submit path of 5 ms or more ended");
}
static void fault() { // a fault record is being written
	if (!on()) return;
	std::lock_guard lk(g_mu);
	tail_locked("a fault record is being written");
	table_locked("a fault record is being written");
}
static void add_locked(const Ev& e) {
	if (g_ring.empty()) g_ring.resize(kRing);
	g_ring[g_head % kRing] = e;
	g_head++;
	if (g_lines < 30000 && g_written + 1 == g_head) {
		g_lines++;
		g_written = g_head;
		print(e);
	}
	for (Sig& s: g_sig) {
		if (s.addr == e.addr && s.op == e.op && s.sel == e.sel && s.flags == e.flags && s.kind == e.kind && s.ring == e.ring) {
			s.count++;
			s.last = e.t;
			return;
		}
	}
	if (g_sig.size() >= kSigs) {
		g_sig_lost++;
		return;
	}
	g_sig.push_back({e.addr, 1, e.t, e.t, e.ring, e.op, e.sel, e.flags, e.kind});
}
// From register_label_writes: the buffer (or piece) whole, the offsets the filter let through, the job.
static void scan(const uint32_t* ib, uint32_t n, const std::vector<uint32_t>& executed, uint64_t seq, int ring) {
	if (!on()) return;
	const uint32_t piece = t_piece++;
	if (g_n.load(std::memory_order_acquire) == 0 || ib == nullptr) return;
	std::vector<Ev> found;
	for (uint32_t k = 0; k < n;) {
		const uint32_t hk = ib[k], tk = hk >> 30u;
		uint32_t       lk = 1;
		if (tk == 3 || tk == 0) {
			const uint32_t ck = (hk >> 16u) & 0x3fffu;
			lk                = ck == 0x3fffu ? 1 : ck + 2;
		}
		if (k + lk > n) break;
		if (tk == 3) {
			const uint32_t  op = (hk >> 8u) & 0xffu;
			const uint32_t* w  = ib + k;
			auto addr = [w](int lo, int hi) { return (static_cast<uint64_t>(w[lo]) & ~3ull) | (static_cast<uint64_t>(w[hi] & 0xffffu) << 32u); };
			uint64_t a = 0, data = 0;
			uint32_t sel = 0;
			bool     reg = false, is_wait = false;
			if (op == 0x37 && lk >= 4) {
				a   = addr(2, 3);
				sel = (w[1] >> 8u) & 0xfu;
				reg = lk >= 5 && (sel == 1 || sel == 2 || sel == 5);
			} else if (op == 0x49 && lk >= 5) {
				a    = addr(3, 4);
				sel  = w[2] >> 29u;
				reg  = lk >= 8 && (sel == 1 || sel == 2);
				data = lk >= 7 ? (w[5] | (static_cast<uint64_t>(w[6]) << 32u)) : (lk >= 6 ? w[5] : 0);
			} else if (op == 0x47 && lk >= 4) {
				a    = addr(2, 3);
				sel  = w[3] >> 29u;
				reg  = lk >= 6 && (sel == 1 || sel == 2);
				data = lk >= 6 ? (w[4] | (static_cast<uint64_t>(w[5]) << 32u)) : (lk >= 5 ? w[4] : 0);
			} else if (op == 0x1e && lk >= 4) {
				a   = addr(2, 3);
				sel = w[1] & 0x7fu;
			} else if (op == 0x46 && lk >= 4) {
				a   = addr(2, 3);
				sel = w[1] & 0x3fu;
			} else if (op == 0x48 && lk >= 4) {
				a   = addr(2, 3);
				sel = w[3] >> 29u;
			} else if (op == 0x40 && lk >= 6) {
				a   = addr(4, 5);
				sel = (w[1] >> 8u) & 0xfu;
			} else if (op == 0x50 && lk >= 6) {
				a   = addr(4, 5);
				sel = (w[1] >> 20u) & 3u;
			} else if ((op == 0x3c || op == 0x93) && lk >= 4 && ((w[1] >> 4u) & 1u) != 0) {
				a    = addr(2, 3);
				sel     = w[1] & 7u;
				is_wait = true;
			}
			if (a != 0 && watched(a)) {
				const bool ran = std::find(executed.begin(), executed.end(), k) != executed.end();
				Ev         e {};
				e.submit = t_submit;
				e.seq    = seq;
				e.addr   = a;
				e.data   = data;
				e.n      = n;
				e.q      = k;
				e.piece  = piece;
				e.ring   = ring;
				e.cq     = t_cq;
				e.tid    = static_cast<int>(syscall(SYS_gettid));
				e.op     = static_cast<uint8_t>(op);
				e.sel    = static_cast<uint8_t>(sel);
				e.flags  = static_cast<uint8_t>((ran ? 1u : 0u) | (reg && ran && !is_wait ? 2u : 0u) | (is_wait ? 4u : 0u));
				e.kind   = t_kind[0];
				found.push_back(e);
			}
		}
		k += lk;
	}
	std::lock_guard lk(g_mu);
	const double    t = now();
	for (Ev& e: found) {
		e.t = t;
		add_locked(e);
	}
	if (g_table_t == 0) g_table_t = t;
	if (g_head != 0 && t - g_table_t >= 60.0) {
		g_table_t = t;
		table_locked("every 60 s");
	}
}
} // namespace gw448
'''

name = 'bc5LleAgc.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
assert 'static FILE* wt448_out()' in s, name + ': mkwt448.py (the form with the file sink) is not applied'
assert 'wp448_arm(label); // exp 0448 (tag wp448)' in s, name + ': mkwp448.py is not applied'
a = 'static void register_label_writes(const uint32_t* ib, uint32_t num_dwords, const std::vector<uint32_t>& executed, uint64_t seq, int ring) {\n'
s = rep(s, a, lean(CORE) + a + lean('\tgw448::scan(ib, num_dwords, executed, seq, ring); // exp 0448 (tag gw448)\n'), name)
a = '\t\tregister_label_writes(ib, num_dwords, r.executed_offsets, r.seq_no, r.ring); // experiment 0055\n'
s = rep(s, a, lean('\t\tgw448::ctx(kind, n, t_cq); // exp 0448 (tag gw448): the buffer itself is piece 0, its pieces follow\n') + a, name)
a = '\t\t\t\t\twp448_arm(label); // exp 0448 (tag wp448): a waited label the buffer does not write itself\n'
s = rep(s, a, a + '\t\t\t\t\tgw448::page(label); // exp 0448 (tag gw448)\n', name)
a = '\t\t\t\t\twp448_wait_end(label, SoftCp::now_ns() - t0, ok ? 0 : (broken ? 2 : 1)); // exp 0448 (tag wp448)\n'
s = rep(s, a, a + '\t\t\t\t\tgw448::wait_end(SoftCp::now_ns() - t0); // exp 0448 (tag gw448)\n', name)
a = '\tif (wp448_on()) bc5_wp448_dump(wt448_out(), "a fault record is being written"); // exp 0448 (tag wp448)\n'
s = rep(s, a, a + '\tgw448::fault(); // exp 0448 (tag gw448)\n', name)
i = s.index('namespace gw448 {')
assert s.index('static FILE* wt448_out()') < i, name + ': the census block is before the waits census sink'
assert s.index('gw448::page(label)') > i and s.index('gw448::wait_end(') > i and s.index('gw448::fault()') > i and s.index('gw448::ctx(') > i, name + ': a call is before the block'
j = s.index('gw448::ctx(kind, n, t_cq)')
assert 0 < s.find('static thread_local int      t_cq = 0;') < j, name + ': t_cq is not declared before the submit'
save(name, s, crlf, n0)
print('mkgw448: bc5LleAgc.cpp: the census block, the scan in register_label_writes, the context at the submit, the page list, the tail at a wait end and at a fault record')
