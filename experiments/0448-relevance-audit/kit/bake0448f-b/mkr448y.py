#!/usr/bin/env python3
# bake 0448f kitRy (tags sg448, st448), on kitRx's unit 789b13db: F946, the second title's slot handshake
# (side-session-notes/.../f946-slot-handshake-design-20261204.md).
# The frame's last dcb frees a slot at its end; the title re-arms the slot from the CPU after its submit call. On the
# console the call returns long before the GPU can finish that dcb. In BC5 the call is long (chain, filter, replay,
# CPU-served waits) and its work can reach the kernel inside the call (chain_end's flush when an acb waits on the
# chain's writes, the head/tail splits), so the GPU can free the slot before the CPU re-arms it: the 0 is lost and the
# ring heads wait on each other (records 20261203-204612, -210014, -220810, 20261204-010236).
# sg448, BC5_0448_SUBMIT_GATE (std::getenv: lean too; on unless "0"): the work a guest submit call hands to the kernel
# starts on the GPU only once that call has returned.
# - One host page (g_sg448_gate, 512 slots of 64 bits) mapped for the GPU at its own VA at device open, and kept
#   through the anonymous sync's revalidation (as lf448 did for the flip labels).
# - Each game-thread submit ioctl (the four /dev/gc submit cases) takes a ticket in its thread's chain slot (Sg448Call)
#   and, at its return, writes the ticket into the slot's gate word (release order).
# - Every kernel submission of that chain slot while its ticket is open (from the owner or from another thread that
#   flushes the chain) carries a prologue (FilterOptions::prologue, in front of the IB, no offset change):
#   WAIT_REG_MEM64, memory, function >=, reference = the ticket, mask all ones, cache policy 2 as the title's own waits
#   (TODO(verify) gfx10's CACHE_POLICY field, dw1 bits 25-26), on the slot's gate word. The backend puts the gate page
#   on a short BO list (mkbe448y.py).
# - Never a bound, and no deadlock with the call's own waits: the gate opens early, for the rest of the call, at the
#   first point where the calling thread would wait on the CPU (sg448_hold_point): before a CPU-served wait
#   (ho430::at_wait), at fw448's flip-label wait, at a piece's flip-label wait, and before the submit path's
#   back-pressure waits (the in-flight cap, a ring's slot pool). A call that waits is then as today after that point.
# st448, BC5_0448_SLOT_TRACE=1 (std::getenv; normal only; with BC5_0448_ZW_RANGE), extending zw448's ring: every
# 64-bit word of the range that changed value (from, to) before submission N, each submit call's ticket at its start,
# its gate opened at the return or early at a wait, all dumped with the fault record.
#   mkr448y.py <bc5LleAgc.cpp 789b13db> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '789b13db', 'not the kitRx unit 789b13db'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# declarations, before bc5-ring's code
rep('''static bool ex448f_queued_on();                                         // exp 0448 (tag ex448f): BC5_0448_EXIT_QUEUED
''', '''static bool ex448f_queued_on();                                         // exp 0448 (tag ex448f): BC5_0448_EXIT_QUEUED
alignas(4096) static volatile uint64_t g_sg448_gate[512] = {};          // exp 0448 (tag sg448): the submit gate, one word per chain slot
static bool sg448_on();                                                 // exp 0448 (tag sg448): BC5_0448_SUBMIT_GATE
static std::atomic<bool> g_sg448_mapped {false};                        // exp 0448 (tag sg448): the gate page is mapped for the GPU
static void sg448_hold_point();                                         // exp 0448 (tag sg448): the calling thread is about to wait on the CPU
static void sg448_trace(uint8_t what, uint64_t ticket, int idx);        // exp 0448 (tag st448): the catcher's events (normal only)
''')
# the chain slot's gate state
rep('''	uint32_t                     paf448_flight = 0; // exp 0448 (tag paf448): chain submits of this slot between taking the segments and adding the marks (under mu)
''', '''	uint32_t                     paf448_flight = 0; // exp 0448 (tag paf448): chain submits of this slot between taking the segments and adding the marks (under mu)
	std::atomic<uint64_t>        sg448_t {0};    // exp 0448 (tag sg448): the open ticket of the owner's submit call (0: none)
	uint64_t                     sg448_seq = 0;  // exp 0448 (tag sg448): the owner's last ticket
	int                          sg448_idx = -1; // exp 0448 (tag sg448): its word in g_sg448_gate
''')
rep('''static thread_local ChainSlot g_chain_tl;
''', r'''static thread_local ChainSlot g_chain_tl;
// exp 0448 (tag sg448): see mkr448y.py
static bool sg448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_SUBMIT_GATE");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0448 (tag sg448): BC5_0448_SUBMIT_GATE=%d (1: the work of a submit call starts on the GPU once the call has returned)\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
static std::atomic<int>        g_sg448_next {0};
static thread_local ChainSlot* t_sg448_from = nullptr; // exp 0448 (tag sg448): the chain slot whose chain this thread submits now
static void sg448_open(ChainSlot& c, uint8_t why) { // writes the open ticket into the slot's gate word; the call is ungated from here
	const uint64_t t = c.sg448_t.exchange(0);
	if (t == 0 || c.sg448_idx < 0) return;
	__atomic_store_n(&g_sg448_gate[c.sg448_idx], t, __ATOMIC_RELEASE);
	sg448_trace(why, t, c.sg448_idx);
}
static void sg448_hold_point() {
	if (g_chain_tl.sg448_t.load(std::memory_order_relaxed) != 0) sg448_open(g_chain_tl, 5);
}
struct Sg448Call { // exp 0448 (tag sg448): one game-thread submit ioctl, from after chain_begin to its return
	ChainSlot* c = nullptr;
	Sg448Call() {
		if (!sg448_on() || !g_sg448_mapped.load()) return;
		ChainSlot& s = g_chain_tl;
		if (s.sg448_idx < 0) {
			const int i = g_sg448_next.fetch_add(1);
			if (i >= 512) return;
			s.sg448_idx = i;
		}
		c = &s;
		const uint64_t t = ++s.sg448_seq;
		s.sg448_t.store(t);
		sg448_trace(3, t, s.sg448_idx);
	}
	~Sg448Call() {
		if (c != nullptr) sg448_open(*c, 4);
	}
	Sg448Call(const Sg448Call&)            = delete;
	Sg448Call& operator=(const Sg448Call&) = delete;
};
struct Sg448From { // exp 0448 (tag sg448): chain_submit names the slot whose chain goes, for submit_now's prologue
	ChainSlot* prev;
	explicit Sg448From(ChainSlot* s): prev(t_sg448_from) { t_sg448_from = s; }
	~Sg448From() { t_sg448_from = prev; }
	Sg448From(const Sg448From&)            = delete;
	Sg448From& operator=(const Sg448From&) = delete;
};
// the prologue of a kernel submission: wait for the gate when the submitted chain's call is still open
static void sg448_prologue(bc5::policy::FilterOptions& opt) {
	if (!sg448_on() || !g_sg448_mapped.load()) return;
	ChainSlot*     c = t_sg448_from != nullptr ? t_sg448_from : &g_chain_tl;
	const uint64_t t = c->sg448_t.load();
	if (t == 0 || c->sg448_idx < 0) return;
	const uint64_t a = reinterpret_cast<uint64_t>(&g_sg448_gate[c->sg448_idx]);
	// PKT3(WAIT_REG_MEM64, 7): function 5 (>=), memory, cache policy 2; address, reference, mask, poll interval
	opt.prologue.insert(opt.prologue.end(), {0xC0079300u, 0x04000015u, static_cast<uint32_t>(a), static_cast<uint32_t>(a >> 32u), static_cast<uint32_t>(t), static_cast<uint32_t>(t >> 32u),
	                                         0xffffffffu, 0xffffffffu, 0x00000004u});
}
''')
# the chain's flush names its slot
rep('''	std::lock_guard order(s.flush_mu);
''', '''	std::lock_guard order(s.flush_mu);
	const Sg448From sg448_from_(&s); // exp 0448 (tag sg448)
''')
# the prologue, where submit_now builds its options
rep('''	opt.clear_int_sel = true;
''', '''	opt.clear_int_sel = true;
	sg448_prologue(opt); // exp 0448 (tag sg448): the submit gate
''')
# the gate page, at device open
rep('''	g_dev = bc5::direct::Device::open(kRenderNode, oo);
''', '''	g_dev = bc5::direct::Device::open(kRenderNode, oo);
	if (g_dev && sg448_on()) { // exp 0448 (tag sg448): the submit gate's page, mapped for the GPU at its own VA
		const bool ok = g_dev->map_userptr(reinterpret_cast<uint64_t>(&g_sg448_gate[0]), sizeof(g_sg448_gate));
		g_sg448_mapped.store(ok);
		std::fprintf(stderr, "[bc5] exp 0448 (tag sg448): the submit gate at %p mapped for the GPU: %s\\n", static_cast<const void*>(const_cast<const uint64_t*>(&g_sg448_gate[0])), ok ? "yes" : "NO (no gate)");
	}
''')
rep('''		if (m.shared) continue; // an imported direct-memory range: direct_sync's business
''', '''		if (m.shared) continue; // an imported direct-memory range: direct_sync's business
		if (m.va == reinterpret_cast<uint64_t>(&g_sg448_gate[0])) continue; // exp 0448 (tag sg448): the submit gate stays mapped
''')
# the hold points: the calling thread is about to wait on the CPU
rep('''					ho430::at_wait(p, op == 0x93, label, kind, job_ring(kind), ib, num_dwords, i); // exp 0430 (tag ho430): F10, F2 + F4
''', '''					sg448_hold_point(); // exp 0448 (tag sg448): a CPU-served wait: the call's earlier work goes now
					ho430::at_wait(p, op == 0x93, label, kind, job_ring(kind), ib, num_dwords, i); // exp 0430 (tag ho430): F10, F2 + F4
''')
rep('''static void fw448_wait(const uint32_t* p, bool is64, [[maybe_unused]] uint64_t label, [[maybe_unused]] size_t idx) {
''', '''static void fw448_wait(const uint32_t* p, bool is64, [[maybe_unused]] uint64_t label, [[maybe_unused]] size_t idx) {
	sg448_hold_point(); // exp 0448 (tag sg448)
''')
rep('''					bc5::fp439::flip_label_waits(w, n, l0, kLabelsBytes, [&](const uint32_t* p, bool is64, uint64_t label) {
''', '''					bc5::fp439::flip_label_waits(w, n, l0, kLabelsBytes, [&](const uint32_t* p, bool is64, uint64_t label) {
						sg448_hold_point(); // exp 0448 (tag sg448)
''')
rep('''		if (max_in_flight != 0) {
			if (g_cq_fences.load() >= max_in_flight) xw_mark("the in-flight cap"); // exp 0439 (tag xw439)
''', '''		if (max_in_flight != 0) {
			if (g_cq_fences.load() >= max_in_flight) sg448_hold_point(); // exp 0448 (tag sg448)
			if (g_cq_fences.load() >= max_in_flight) xw_mark("the in-flight cap"); // exp 0439 (tag xw439)
''')
rep('''		if (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) {
			xw_mark("a ring's slots");
''', '''		if (g_ic_ring[ic448_idx(ring)].load() >= ic448_pool(ring)) {
			sg448_hold_point(); // exp 0448 (tag sg448)
			xw_mark("a ring's slots");
''')
# the submit calls of the game thread (not bc5-ring's slice)
rep('''			Direct::chain_begin(); // ADR 0010: the header's buffers as one submission
''', '''			Direct::chain_begin(); // ADR 0010: the header's buffers as one submission
			const Direct::Sg448Call sg448_call_; // exp 0448 (tag sg448): this call's work starts on the GPU once it returns
''')
rep('''			Direct::chain_begin(); // ADR 0010
''', '''			Direct::chain_begin(); // ADR 0010
			const Direct::Sg448Call sg448_call_; // exp 0448 (tag sg448)
''', 3)
# st448: zw448's ring with any change and the gate's events
rep('''	uint8_t  src = 0; // 0: a GPU packet writing 0, found at its submission; 1: sampled, went to 0 before that submission
''', '''	uint8_t  src = 0; // 0: a GPU packet writing 0, found at its submission; 1: sampled, went to 0 before that submission
	                  // exp 0448 (tag st448): 2 changed (value -> value2), 3 a submit call's ticket, 4 its gate opened at its return, 5 opened early at a wait
	uint64_t value2 = 0;
''')
rep('''			if (g_zw448_prev[w] != 0 && v == 0) zw448_add(1, a, g_zw448_prev[w], sub, kind, ring, 0);
''', '''			if (g_zw448_prev[w] != 0 && v == 0) zw448_add(1, a, g_zw448_prev[w], sub, kind, ring, 0);
			else if (st448_on() && g_zw448_prev[w] != v) { // exp 0448 (tag st448): any other change
				zw448_add(2, a, g_zw448_prev[w], sub, kind, ring, 0);
				g_zw448[(g_zw448_n.load() - 1) & 511u].value2 = v;
			}
''')
rep('''static void zw448_add(uint8_t src, uint64_t label, uint64_t value, uint64_t sub, const char* kind, int ring, uint32_t off) {
''', '''static bool st448_on() { // exp 0448 (tag st448): BC5_0448_SLOT_TRACE=1 (normal only; with BC5_0448_ZW_RANGE)
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_SLOT_TRACE");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static void zw448_add(uint8_t src, uint64_t label, uint64_t value, uint64_t sub, const char* kind, int ring, uint32_t off) {
''')
rep('''		if (e.src == 1)
			journal("zw448:   %.3f ms ago: 0x%" PRIx64 " went 0x%" PRIx64 " -> 0 before submission %" PRIu64 " (%s, ring %d)\\n", static_cast<double>(now - e.t) / 1e6, e.label, e.value, e.sub, e.kind, e.ring);
		else''', '''		if (e.src == 1)
			journal("zw448:   %.3f ms ago: 0x%" PRIx64 " went 0x%" PRIx64 " -> 0 before submission %" PRIu64 " (%s, ring %d)\\n", static_cast<double>(now - e.t) / 1e6, e.label, e.value, e.sub, e.kind, e.ring);
		else if (e.src == 2) // exp 0448 (tag st448)
			journal("st448:   %.3f ms ago: 0x%" PRIx64 " went 0x%" PRIx64 " -> 0x%" PRIx64 " before submission %" PRIu64 " (%s, ring %d)\\n", static_cast<double>(now - e.t) / 1e6, e.label, e.value, e.value2, e.sub, e.kind, e.ring);
		else if (e.src >= 3) // exp 0448 (tag st448)
			journal("st448:   %.3f ms ago: gate word %d %s ticket %" PRIu64 " (submissions so far %" PRIu64 ")\\n", static_cast<double>(now - e.t) / 1e6, static_cast<int>(e.label),
			        e.src == 3 ? "call began, holds" : (e.src == 4 ? "call returned, opened" : "opened early at a CPU wait,"), e.value, e.sub);
		else''')
rep('''	std::fprintf(stderr, "[bc5] exp 0448 (tag zw448): %" PRIu64 " zeroing events written to the journal at the fault\\n", n - first);
}
#endif
static void submit_now(''', '''	std::fprintf(stderr, "[bc5] exp 0448 (tag zw448): %" PRIu64 " zeroing events written to the journal at the fault\\n", n - first);
}
static void sg448_trace(uint8_t what, uint64_t ticket, int idx) { // exp 0448 (tag st448): the gate's events in zw448's ring
	if (!st448_on() || zw448_range().size == 0) return;
	zw448_add(what, static_cast<uint64_t>(idx), ticket, g_zw448_sub.load(), "gate", -1, 0);
}
#else
static void sg448_trace(uint8_t, uint64_t, int) {}
#endif
static void submit_now(''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
