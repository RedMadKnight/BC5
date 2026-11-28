#!/usr/bin/env python3
# BC5 exp 0439 (tag pl439d, 11-27, the top session's ask after k10): exit drain v2, a ladder instead of head releases.
# k10 (priv102 normal, 0008 at 3): the exit drain released 74 waits in 5 s and three jobs still stood; the xq439 watchdog's
# record found every memory wait of the three met or "above its reference" from the CPU's view ("it stands elsewhere").
# q24's job waits == 1 on six labels and then == 2 on the same six, which read 2: the drain walks each head from the stream
# start with the CPU's view, so after writing 1 it read "met" on its next pass (20 ms later) and wrote 2; a CP that had not
# yet seen the 1 now stands at == 1 forever. In play the title's GPU jobs write the values in order; only the drain's CPU
# writes can skip one.
# v2 (both builds, the exit path only): every 20 ms, from ALL jobs in flight (root and chained pieces, not only the heads),
# each label's set of values still needed by an unmet ==, >= or > memory wait (exact compare on the CPU's view: an ==
# wait above its reference counts as unmet); each label is written with the next value of its set in ascending order,
# cycling, at most once per 100 ms, so every value stays in memory for 100 ms before the next. <, <= and != are never
# written. The final line counts the writes (as "waits released") and the labels laddered.
# Usage (pl439_release stays for nothing now: marked [[maybe_unused]]): python3 mkpl439d.py <d2/new>   (after mkpl439c.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pl439d)' not in s and '(tag pl439c)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


LAD = r'''// tag pl439d: the exit drain's ladder (both builds; see mkpl439d.py)
struct Pl439Lad {
	uint64_t cpu = 0, mask = 0, last = 0, t_last = 0;
	bool     is64 = false, written = false;
};
static uint64_t pl439d_cpu_of(uint64_t label, const bc5::direct::MappingIndex* pm) {
	if (pm != nullptr && covered_sorted(*pm, label & ~7ull, 8)) return label;
	if (g_dev && g_dev->code_area() != nullptr && label >= bc5::direct::Device::kCodeVa && label < bc5::direct::Device::kCodeVa + (8ull << 20))
		return reinterpret_cast<uint64_t>(g_dev->code_area()) + (label - bc5::direct::Device::kCodeVa);
	return 0;
}
static void pl439d_need(const uint32_t* b, uint32_t n, const bc5::direct::MappingIndex* pm, std::map<uint64_t, std::pair<Pl439Lad, std::vector<uint64_t>>>& need) {
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = b[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (i + len > n) break;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = b + i;
		i += len;
		if (!(type == 3 && ((op == 0x3c && len >= 6) || (op == 0x93 && len >= 9)) && ((p[1] >> 4u) & 1u) != 0)) continue;
		const uint32_t fn = p[1] & 7u;
		if (fn != 3 && fn != 5 && fn != 6) continue;
		const bool     is64  = op == 0x93;
		const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
		const uint64_t cpu   = pl439d_cpu_of(label, pm);
		if (cpu == 0) continue;
		const uint64_t cur  = is64 ? *reinterpret_cast<const volatile uint64_t*>(cpu) : *reinterpret_cast<const volatile uint32_t*>(cpu);
		const uint64_t ref  = is64 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
		const uint64_t mask = is64 ? (p[6] | (static_cast<uint64_t>(p[7]) << 32u)) : p[5];
		const uint64_t cv = cur & mask, rv = ref & mask;
		const bool     met = fn == 3 ? cv == rv : (fn == 5 ? cv >= rv : cv > rv);
		if (met) continue;
		if (fn == 3 && cv > rv && cv - rv >= 0x1000u) continue; // far above: the word holds other data now (memory reused after the wait passed); never written
		auto& e = need[label];
		if (e.second.empty()) { e.first.cpu = cpu; e.first.mask = mask; e.first.is64 = is64; }
		const uint64_t v = (fn == 6 ? rv + 1 : rv) & e.first.mask;
		if (std::find(e.second.begin(), e.second.end(), v) == e.second.end()) e.second.push_back(v);
	}
}
// one pass over the jobs' buffers; returns the label writes made; *labels: labels with a value still needed
static size_t pl439d_ladder(const std::vector<const std::vector<uint32_t>*>& bufs, std::map<uint64_t, Pl439Lad>& st, size_t* labels) {
	const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
	std::map<uint64_t, std::pair<Pl439Lad, std::vector<uint64_t>>> need;
	for (const std::vector<uint32_t>* v: bufs) {
		if (v == nullptr || v->empty()) continue;
		pl439d_need(v->data(), static_cast<uint32_t>(v->size()), pm.get(), need);
		if (pm != nullptr) {
			const auto cr = bc5::ib_chain::collect(v->data(), static_cast<uint32_t>(v->size()), [&pm](uint64_t a, uint64_t b) { return covered_sorted(*pm, a, b); }, true);
			for (const auto& q: cr.pieces)
				if (q.src != v->data()) pl439d_need(q.src, q.n, pm.get(), need);
		}
	}
	*labels = need.size();
	const uint64_t now = SoftCp::now_ns();
	size_t         w   = 0;
	for (auto& [label, e]: need) {
		Pl439Lad& L = st[label];
		if (L.written && now - L.t_last < 100'000'000ull) continue;
		std::vector<uint64_t> vals = e.second;
		std::sort(vals.begin(), vals.end());
		uint64_t v = vals.front();
		if (L.written)
			for (const uint64_t x: vals)
				if (x > L.last) { v = x; break; }
		const uint64_t cpu = e.first.cpu, mask = e.first.mask;
		if (e.first.is64) {
			volatile uint64_t* a = reinterpret_cast<volatile uint64_t*>(cpu);
			*a                   = (*a & ~mask) | (v & mask);
		} else {
			volatile uint32_t* a = reinterpret_cast<volatile uint32_t*>(cpu);
			*a                   = static_cast<uint32_t>((*a & ~mask) | (v & mask));
		}
		L.last    = v;
		L.t_last  = now;
		L.written = true;
		w++;
	}
	return w;
}
'''
rep('''#ifdef BC5_LEAN
struct Pl439Job {''', LAD + '''#ifdef BC5_LEAN
struct Pl439Job {''')
# lean drain on the ladder
rep('''static void pl439_drain_jobs(size_t* released, size_t* left) {
	const uint64_t t0 = SoftCp::now_ns();
	while (SoftCp::now_ns() - t0 < 5'000'000'000ull) {
		std::vector<Pl439Job> hd(bc5::direct::kComputeRings + 1);
		size_t                live = 0;
		{
			std::lock_guard lk(g_pl_mu);
			for (const Pl439Job& j: g_pl_jobs) {
				if (j.id == 0 || j.done) continue;
				live++;
				const int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
				if (slot >= 0 && (hd[slot].id == 0 || j.id < hd[slot].id)) hd[slot] = j;
			}
		}
		*left = live;
		if (live == 0) return;
		const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
		for (const Pl439Job& h: hd) {
			if (h.id == 0 || h.ibc.empty()) continue;
			Pl439Wait w;
			uint32_t  budget = 1u << 22;
			if (pl439_walk(h.ibc.data(), static_cast<uint32_t>(h.ibc.size()), pm.get(), 0, budget, w) == 1 && pl439_release(w)) (*released)++;
		}
		std::this_thread::sleep_for(std::chrono::milliseconds(20));
	}
}''', '''static void pl439_drain_jobs(size_t* released, size_t* left) {
	const uint64_t                  t0 = SoftCp::now_ns();
	std::map<uint64_t, Pl439Lad>    st; // tag pl439d
	while (SoftCp::now_ns() - t0 < 5'000'000'000ull) {
		std::vector<std::vector<uint32_t>> bufs;
		{
			std::lock_guard lk(g_pl_mu);
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id != 0 && !j.done) bufs.push_back(j.ibc);
		}
		*left = bufs.size();
		if (bufs.empty()) return;
		std::vector<const std::vector<uint32_t>*> ptr;
		for (const auto& b: bufs) ptr.push_back(&b);
		size_t labels = 0;
		*released += pl439d_ladder(ptr, st, &labels); // tag pl439d
		std::this_thread::sleep_for(std::chrono::milliseconds(20));
	}
}''')
# normal drain on the ladder
rep('''static void pl439_drain_rr(size_t* released, size_t* left) { // exp 0439 (tag pl439): the exit drain, normal build
	const uint64_t t0 = SoftCp::now_ns();
	while (SoftCp::now_ns() - t0 < 5'000'000'000ull) {
		std::vector<Rr439Job> hd(bc5::direct::kComputeRings + 1);
		size_t                live = 0;
		{
			std::lock_guard lk(g_rr_mu);
			for (const Rr439Job& j: g_rr_jobs) {
				if (j.id == 0 || j.done) continue;
				live++;
				const int slot = j.ring == bc5::direct::kGfxRing ? bc5::direct::kComputeRings : (j.ring >= 0 && j.ring < bc5::direct::kComputeRings ? j.ring : -1);
				if (slot >= 0 && (hd[slot].id == 0 || j.id < hd[slot].id)) hd[slot] = j;
			}
		}
		*left = live;
		if (live == 0) return;
		const auto pm = g_dev ? g_dev->sorted_mappings() : nullptr;
		for (const Rr439Job& h: hd) {
			if (h.id == 0) continue;
			XwWait w;
			if (xw_head_wait(h, pm.get(), w) && xw_release(w)) (*released)++;
		}
		std::this_thread::sleep_for(std::chrono::milliseconds(20));
	}
}''', '''static void pl439_drain_rr(size_t* released, size_t* left) { // exp 0439 (tag pl439; pl439d: the ladder): the exit drain, normal build
	const uint64_t               t0 = SoftCp::now_ns();
	std::map<uint64_t, Pl439Lad> st;
	while (SoftCp::now_ns() - t0 < 5'000'000'000ull) {
		std::vector<std::vector<uint32_t>> bufs;
		{
			std::lock_guard lk(g_rr_mu);
			for (const Rr439Job& j: g_rr_jobs)
				if (j.id != 0 && !j.done) bufs.push_back(j.ibc);
		}
		*left = bufs.size();
		if (bufs.empty()) return;
		std::vector<const std::vector<uint32_t>*> ptr;
		for (const auto& b: bufs) ptr.push_back(&b);
		size_t labels = 0;
		*released += pl439d_ladder(ptr, st, &labels);
		std::this_thread::sleep_for(std::chrono::milliseconds(20));
	}
}''')
rep('''	std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): exit drain: %d submit(s) in progress at the flag, %d after %.3f s; %zu waits released, %zu job(s) still in flight, %.3f s\\n", sub0, sub_left,''',
    '''	std::fprintf(stderr, "[bc5] exp 0439 (tag pl439): exit drain: %d submit(s) in progress at the flag, %d after %.3f s; %zu label writes (ladder, tag pl439d), %zu job(s) still in flight, %.3f s\\n", sub0, sub_left,''')
rep('''static bool pl439_release(const Pl439Wait& w) {''', '''[[maybe_unused]] static bool pl439_release(const Pl439Wait& w) { // tag pl439d: the ladder writes instead''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpl439d: patched', U)
