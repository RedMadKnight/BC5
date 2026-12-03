#!/usr/bin/env python3
# bake 0448f (r), the next step on the swap form 530aaee6 (tag eo448, v2): an end-of-pipe interrupt is delivered in its
# own stream's raise order, and held only when the replay that raises it did not write its data and the GPU may not have
# written it yet.
# Why: eo110's eo113 lines (ic-20261203-094255, r-20261203-084450) said "EOP event ... fired 119.9 ms before its release
# data landed": the soft CP's replay calls release_mem / event_write_eop with write = !done and fires the interrupt at
# replay time in every case. The PS5's CP raises it at the RELEASE_MEM itself, after the stream's preceding packets and
# with the write.
# v1 (one global FIFO, held until the value read back equal) starved the first title: "an EOP interrupt held 1 s for its
# data: 0x300930308 wants 0x16b (64 bits), reads 0x17f; 19643 queued behind it". The counter had already moved past the
# wanted value (the data came and was overwritten by later writes), and one held event blocked every other stream.
# v2:
# - one FIFO per stream (the replayed queue's slot, t_ae439_slot; 0 = graphics), as each CP queue keeps only its own
#   order; a held event never blocks another stream;
# - (a) the replay wrote the data itself (write, and not an ro112 skip): it is there; fire in the stream's order;
# - (b) the packet ran on the GPU (write = false: done): its job's fence signalled before this replay; fire, no hold;
# - (c) held only when write = true but ro112 skipped the guest write (a no-marks dcb replay: the GPU writes it, maybe
#   later). Landed when the value reads the wanted one, or differs from the value read at the raise, or has moved past
#   the wanted one as a counter (32 or 64 bits, serial-number order within half the range). No timeout.
# Timestamps (DATA_SEL 3, 4), releases without data and events of an empty stream go at once, as before. The replay, the
# completion queues and the submit path never wait. The AGC ident (ae439) goes with a queued event (its slot captured).
# BC5_0448_EOP_ORDER=0 (std::getenv: lean too) delivers at once as before (the A/B).
# Normal only: one line per queued event for the first 32 and at powers of two after (with its case), one line when a
# held event has waited 1 s (address, wanted, read, the value at the raise, its stream, the queue behind it), and one
# line per landed (c) event for the first 32 and at powers of two after (how it landed and after how long): whether any
# event is really early.
#   mkr448c.py <bc5LleAgc.cpp 530aaee6> <out>
import hashlib, sys



def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


DELIVERER = r'''// exp 0448 (tag eo448, v2): see mkr448c.py. BC5_0448_EOP_ORDER (std::getenv: lean too; on unless "0").
static bool eo448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_EOP_ORDER");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
struct Eo448 {
	uint64_t              a = 0, want = 0, before = 0, t = 0;
	uint32_t              stream = 0;
	bool                  is32 = false, hold = false, said = false;
	std::function<void()> fire;
};
static std::mutex                            g_eo448_mu;
static std::condition_variable               g_eo448_cv;
static std::map<uint32_t, std::deque<Eo448>> g_eo448_q; // one FIFO per stream (the replayed queue's slot, 0 = graphics)
static uint64_t eo448_read(uint64_t a, bool is32) {
	return is32 ? static_cast<uint64_t>(*reinterpret_cast<const volatile uint32_t*>(a)) : *reinterpret_cast<const volatile uint64_t*>(a);
}
// 0: not yet; 1: no hold, or the wanted value; 2: changed since the raise; 3: moved past the wanted value (a counter)
static int eo448_landed(const Eo448& e) {
	if (!e.hold) return 1;
	const uint64_t v = eo448_read(e.a, e.is32);
	if (v == e.want) return 1;
	if (v != e.before) return 2;
	const bool past = e.is32 ? static_cast<int32_t>(static_cast<uint32_t>(v) - static_cast<uint32_t>(e.want)) > 0 : static_cast<int64_t>(v - e.want) > 0;
	return past ? 3 : 0;
}
static void eo448_thread() {
	pthread_setname_np(pthread_self(), "bc5-eopdeliver");
	for (;;) {
		uint32_t              stream = 0;
		std::function<void()> fire;
		bool                  found = false;
#ifndef BC5_LEAN // exp 0448 (tag eo448): a diagnostic line
		Eo448 landed_e;
		int   how = 0;
#endif
		{
			std::unique_lock lk(g_eo448_mu);
			g_eo448_cv.wait(lk, [] { return !g_eo448_q.empty(); });
			for (auto& [k, q] : g_eo448_q) {
				Eo448&    e = q.front(); // stays queued until fired: a later event of its stream keeps its place behind it
				const int l = eo448_landed(e);
				if (l != 0) {
					stream = k;
					fire   = e.fire;
					found  = true;
#ifndef BC5_LEAN
					if (e.hold) {
						landed_e = e;
						how      = l;
					}
#endif
					break;
				}
#ifndef BC5_LEAN // exp 0448 (tag eo448): a diagnostic line
				if (!e.said && now_ns() - e.t >= 1'000'000'000ull) {
					e.said = true;
					std::fprintf(stderr, "[bc5] exp 0448 (tag eo448): an EOP interrupt held 1 s for its data: 0x%" PRIx64 " wants 0x%" PRIx64 " (%u bits), reads 0x%" PRIx64 ", read 0x%" PRIx64 " at the raise; stream %u, %zu queued behind it\n",
					             e.a, e.want, e.is32 ? 32u : 64u, eo448_read(e.a, e.is32), e.before, k, q.size() - 1);
				}
#endif
			}
		}
		if (!found) {
			std::this_thread::sleep_for(std::chrono::microseconds(50));
			continue;
		}
#ifndef BC5_LEAN // exp 0448 (tag eo448): a diagnostic line: how a held event landed and after how long
		if (how != 0) {
			static uint64_t n_landed = 0;
			const uint64_t  k        = ++n_landed;
			if (k <= 32 || (k & (k - 1)) == 0)
				std::fprintf(stderr, "[bc5] exp 0448 (tag eo448): %" PRIu64 " held EOP interrupts landed (this one: 0x%" PRIx64 " wants 0x%" PRIx64 ", read 0x%" PRIx64 " at the raise, landed %s after %.3f ms, stream %u)\n", k,
				             landed_e.a, landed_e.want, landed_e.before, how == 1 ? "equal" : how == 2 ? "changed" : "past (a counter)", static_cast<double>(now_ns() - landed_e.t) / 1e6, stream);
		}
#endif
		fire();
		std::lock_guard lk(g_eo448_mu);
		auto it = g_eo448_q.find(stream);
		it->second.pop_front();
		if (it->second.empty()) g_eo448_q.erase(it);
	}
}
// (a) the replay wrote the data, (b) the packet ran on the GPU (write = false), or no data: fire in the stream's order;
// (c) write = true but ro112 skipped the guest write: held until it lands
static void eo448_deliver(bool write, uint32_t data_sel, uint64_t a, uint32_t lo, uint32_t hi, std::function<void()> fire) {
	if (!eo448_on()) {
		fire();
		return;
	}
	Eo448 e;
	e.stream = t_ae439_slot;
	if (write && a != 0 && (data_sel == 1 || data_sel == 2) && t_ro112 && a < kRo112GuestTop) { // ro112_skip's test, without its counts
		e.hold   = true;
		e.a      = a;
		e.is32   = data_sel == 1;
		e.want   = data_sel == 1 ? lo : (lo | (static_cast<uint64_t>(hi) << 32u));
		e.before = eo448_read(a, e.is32);
	}
	{
		std::lock_guard lk(g_eo448_mu);
		auto            it = g_eo448_q.find(e.stream);
		if (it == g_eo448_q.end() && eo448_landed(e) != 0) {
			// its stream has nothing queued and its data is there: at once, as before (outside the lock below)
		} else {
			e.t                = now_ns();
			e.fire             = std::move(fire);
			auto& q = g_eo448_q[e.stream];
			q.push_back(std::move(e));
			static std::once_flag started;
			std::call_once(started, [] { std::thread(eo448_thread).detach(); });
			g_eo448_cv.notify_one();
#ifndef BC5_LEAN // exp 0448 (tag eo448): a diagnostic line
			static uint64_t n_q = 0;
			const uint64_t  k   = ++n_q;
			if (k <= 32 || (k & (k - 1)) == 0)
				std::fprintf(stderr, "[bc5] exp 0448 (tag eo448): %" PRIu64 " EOP interrupts queued (this one: 0x%" PRIx64 " DATA_SEL %u, %s, stream %u, %zu queued in it)\n", k, a, data_sel,
				             q.back().hold ? "held for its data" : "behind its stream's held one", q.back().stream, q.size());
#endif
			return;
		}
	}
	fire();
}
'''
if len(sys.argv) == 2 and sys.argv[1] == '--print-deliverer':
    sys.stdout.write(DELIVERER)
    sys.exit(0)
src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '530aaee6', 'not the (r) swap-form unit 530aaee6'
s = raw.decode('utf-8', 'surrogateescape')
rep('''static void release_mem(const uint32_t* p, uint32_t payload, bool write) {
''', DELIVERER + '''static void release_mem(const uint32_t* p, uint32_t payload, bool write) {
''')
rep('''	if (ae439_on()) { // exp 0439 (tag ae439): INT_SEL read as 3 bits (bits 26:24), the context id in dword 7
		if (((data_cntl >> 24u) & 7u) != 0) ae439_fire(payload >= 7 ? p[7] : 0u);
		return;
	}
	if (int_sel != 0) {
		fire_eop(lo | (static_cast<uint64_t>(hi) << 32u));
	}
}
''', '''	if (ae439_on()) { // exp 0439 (tag ae439): INT_SEL read as 3 bits (bits 26:24), the context id in dword 7
		if (((data_cntl >> 24u) & 7u) != 0) {
			const uint32_t ctx = payload >= 7 ? p[7] : 0u, slot = t_ae439_slot; // exp 0448 (tag eo448): the slot goes with the event
			eo448_deliver(write, data_sel, a, lo, hi, [ctx, slot] { const uint32_t s0 = t_ae439_slot; t_ae439_slot = slot; ae439_fire(ctx); t_ae439_slot = s0; });
		}
		return;
	}
	if (int_sel != 0) {
		const uint64_t v = lo | (static_cast<uint64_t>(hi) << 32u);
		eo448_deliver(write, data_sel, a, lo, hi, [v] { fire_eop(v); }); // exp 0448 (tag eo448)
	}
}
''')
rep('''	if (ae439_on()) { // exp 0439 (tag ae439): EVENT_WRITE_EOP carries no context id: 0
		if (int_sel != 0) ae439_fire(0u);
		return;
	}
	if (int_sel != 0) {
		fire_eop(p[4] | (static_cast<uint64_t>(p[5]) << 32u));
	}
}
''', '''	if (ae439_on()) { // exp 0439 (tag ae439): EVENT_WRITE_EOP carries no context id: 0
		if (int_sel != 0) {
			const uint32_t slot = t_ae439_slot; // exp 0448 (tag eo448)
			eo448_deliver(write, data_sel, a, p[4], p[5], [slot] { const uint32_t s0 = t_ae439_slot; t_ae439_slot = slot; ae439_fire(0u); t_ae439_slot = s0; });
		}
		return;
	}
	if (int_sel != 0) {
		const uint64_t v = p[4] | (static_cast<uint64_t>(p[5]) << 32u);
		eo448_deliver(write, data_sel, a, p[4], p[5], [v] { fire_eop(v); }); // exp 0448 (tag eo448)
	}
}
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
