// SPDX-License-Identifier: GPL-2.0-only
// Kit mca2 (p6), the memory-copy audit's proposal 6 (notes/mem-copy-audit/PLAN.md): a compute command buffer that
// waits in its guest queue is asked the same questions on every poll of the ring thread. What does not depend on
// label values is decided once per pending buffer and kept until the buffer leaves its queue:
//   - the reason bc5::policy::compute_ring_refusal and w428_mec_refusal give (or none), with whether the second one
//     counted the buffer as moved;
//   - the buffer's waits that no earlier packet of it writes (offset, label address), in order;
//   - the buffer's label writes by the tail walk's rule (offset, label address), in order.
// Later polls and the submit read the kept answer; the waits themselves are still evaluated on every poll by the
// unit's own unchanged code (label values, pending writes and the ring are read fresh each time).
// NOT kept: the ring index. acb_ring's w428_queue_ring() counts its calls and moves a busy queue at the 256th, so it
// has to be called exactly as often as today.
// Installed as src/bc5/acb_once.hpp by mkp6.py. Needs no device and no emulator (test_p6.cpp).
//
//   BC5_MCA_ACB_ONCE  the cut: OFF unless exactly "1", read once with std::getenv (lean and normal).
//   BC5_MCA_CHECK     the compare word (exactly "1"): with the cut on, the old questions are asked as well on every
//                     poll, compared with the kept answers, and the OLD answers are used. The buffer is hashed when
//                     its answer is first kept, at every later poll and at its submit: a buffer whose content changed
//                     is counted (the cut's premise is that there is none). Never set it in a measured run.
// One thread only: every function here is called from the ring thread (the unit's queue consumer), the kept answers
// are thread_local, there is no lock and no global table.
#pragma once

#include <algorithm>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

namespace bc5::p6 {

inline bool word(const char* name) {
	const char* e = std::getenv(name);
	return e != nullptr && e[0] == '1' && e[1] == 0;
}
inline bool on() {
	static const bool v = word("BC5_MCA_ACB_ONCE");
	return v;
}
inline bool check() {
	static const bool v = on() && word("BC5_MCA_CHECK");
	return v;
}

// ---- what one walk of the buffer gives ----------------------------------------------------------------------------
struct Wait {
	uint32_t off;   // the WAIT_REG_MEM[64] packet's offset in the buffer
	uint64_t label; // its label address
};
struct Write {
	uint32_t off;
	uint64_t label;
};
struct Parsed {
	std::vector<Wait>  waits;  // acb_ready's rule: memory waits whose label no earlier packet of the buffer writes
	std::vector<Write> writes; // the tail walk's rule: every label write (WRITE_DATA with any destination)
};

// acb_ready's walk, once: the same packet lengths, the same end (a packet running past the end stops it), the same
// opcodes and length tests. The tail walk of acb_ready starts at a packet boundary of this walk and uses the same
// length rule, so its writes are exactly the entries of `writes` behind the wait.
inline void parse(const uint32_t* ib, uint32_t n, Parsed& out) {
	out.waits.clear();
	out.writes.clear();
	std::vector<uint64_t> written;
	for (uint32_t i = 0; i < n;) {
		const uint32_t h    = ib[i];
		const uint32_t type = h >> 30u;
		uint32_t       len  = 1;
		if (type == 3 || type == 0) {
			const uint32_t c = (h >> 16u) & 0x3fffu;
			len              = c == 0x3fffu ? 1 : c + 2;
		}
		if (i + len > n) break;
		if (type == 3) {
			const uint32_t  op = (h >> 8u) & 0xffu;
			const uint32_t* p  = ib + i;
			const bool      w2 = (op == 0x37 || op == 0x47 || op == 0x1e) && len >= 4;
			const bool      w3 = op == 0x49 && len >= 6;
			if (w2 || w3) {
				const uint64_t label = w3 ? ((p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u)) : ((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
				out.writes.push_back({i, label});
				const uint32_t dst_sel = (p[1] >> 8u) & 0xfu;
				if (op != 0x37 || dst_sel == 1 || dst_sel == 2 || dst_sel == 5) written.push_back(label); // acb_ready's own list
			} else if ((op == 0x3c || op == 0x93) && len >= 4 && ((p[1] >> 4u) & 1u) != 0) {
				const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
				if (std::find(written.begin(), written.end(), label) == written.end()) out.waits.push_back({i, label});
			}
		}
		i += len;
	}
}

inline uint64_t hash(const uint32_t* ib, uint32_t n) {
	uint64_t h = 0xcbf29ce484222325ull;
	for (uint32_t i = 0; i < n; i++) {
		h ^= ib[i];
		h *= 0x100000001b3ull;
	}
	return h;
}

// ---- counters and the summary ---------------------------------------------------------------------------------------
struct Counters {
	std::atomic<uint64_t> uses {0};                                  // ring questions asked with the cut on
	std::atomic<uint64_t> why_kept {0}, why_first {0}, why_none {0}; // answered from the kept answer / asked and kept / no entry: asked the old way
	std::atomic<uint64_t> ready_kept {0}, ready_old {0};             // acb_ready driven by the list / walked the old way
	std::atomic<uint64_t> made {0}, left {0}, pruned {0}, replaced {0}, full {0};
	std::atomic<uint64_t> hashed {0}, changed {0};                   // CHECK: hashes compared, buffers whose content changed
	std::atomic<uint64_t> bad_why {0}, bad_wait {0}, bad_after {0};
	std::atomic<uint64_t> lines {0};
};
inline Counters& counters() {
	static Counters c;
	return c;
}
inline bool counting() {
#ifdef BC5_LEAN
	return check();
#else
	return true;
#endif
}
inline void note(std::atomic<uint64_t>& a) {
	if (counting()) a.fetch_add(1, std::memory_order_relaxed);
}
inline uint64_t bad_total() {
	const Counters& c = counters();
	return c.bad_why.load() + c.bad_wait.load() + c.bad_after.load();
}
inline uint64_t changed_total() { return counters().changed.load(); }
// One line per difference, the first 16 only (normal build).
inline bool may_print() {
#ifdef BC5_LEAN
	return false;
#else
	return counters().lines.fetch_add(1) < 16;
#endif
}
inline void summary(const char* when) {
#ifndef BC5_LEAN
	if (!on()) return;
	const Counters& c = counters();
	std::fprintf(stderr,
	             "bc5-direct: mca2 p6 %s: words ACB_ONCE 1 CHECK %d; ring questions %llu: from the kept answer %llu, asked and kept %llu, no entry (old way) %llu; "
	             "ready walks: from the list %llu, old walk %llu; entries made %llu, left at submit %llu, pruned %llu, replaced %llu, table full %llu; "
	             "hashes compared %llu, BUFFERS CHANGED %llu; DIFFERENCES %llu (ring reason %llu, wait list %llu, tail writes %llu)\n",
	             when, check() ? 1 : 0, static_cast<unsigned long long>(c.uses.load()), static_cast<unsigned long long>(c.why_kept.load()),
	             static_cast<unsigned long long>(c.why_first.load()), static_cast<unsigned long long>(c.why_none.load()),
	             static_cast<unsigned long long>(c.ready_kept.load()), static_cast<unsigned long long>(c.ready_old.load()),
	             static_cast<unsigned long long>(c.made.load()), static_cast<unsigned long long>(c.left.load()),
	             static_cast<unsigned long long>(c.pruned.load()), static_cast<unsigned long long>(c.replaced.load()),
	             static_cast<unsigned long long>(c.full.load()), static_cast<unsigned long long>(c.hashed.load()),
	             static_cast<unsigned long long>(c.changed.load()), static_cast<unsigned long long>(bad_total()),
	             static_cast<unsigned long long>(c.bad_why.load()), static_cast<unsigned long long>(c.bad_wait.load()),
	             static_cast<unsigned long long>(c.bad_after.load()));
#else
	(void)when;
#endif
}

// ---- the kept answers: one entry per pending acb, the ring thread's own ------------------------------------------
// Identity: the guest queue, the entry's absolute dword position in that queue (the dwords the queue has served so
// far plus the offset in the pending slice: never repeated), the address of its INDIRECT_BUFFER packet in the guest
// ring, the buffer's address and its dword count.
struct Entry {
	int             queue = -1;
	uint64_t        abs   = 0;
	const uint32_t* pkt   = nullptr;
	const uint32_t* ib    = nullptr;
	uint32_t        n     = 0;
	bool            why_known = false, mec_moved = false, changed = false;
	const char*     why   = nullptr;
	uint64_t        h     = 0; // CHECK: the content's hash when the entry was made
	Parsed          p;
};
struct Cache {
	std::vector<Entry> v;
	int                queue  = -1;
	uint64_t           served = 0, abs = 0;
	const uint32_t*    pkt    = nullptr;
	int                armed  = 0;  // 0: no identity given; 1: from the poll (an entry may be made); 2: from the submit (looked up only)
	int                cur    = -1; // the entry the last question resolved
};
inline Cache& cache() {
	static thread_local Cache c;
	return c;
}
constexpr size_t kMaxEntries = 64;

// The ring thread, once per queue and poll, before it asks about the pending slice: `served` is the dword count the
// queue has served so far. Entries of this queue in front of it have left the queue and are dropped, so every entry
// that stays lies inside the pending slice, where no two packets share an address.
inline void poll(int queue, uint64_t served) {
	if (!on()) return;
	Cache& c = cache();
	c.queue  = queue;
	c.served = served;
	c.armed  = 0;
	c.cur    = -1;
	for (size_t k = 0; k < c.v.size();) {
		if (c.v[k].queue == queue && c.v[k].abs < served) {
			c.v.erase(c.v.begin() + static_cast<std::ptrdiff_t>(k));
			note(counters().pruned);
		} else {
			k++;
		}
	}
}
// Before acb_ready is asked about the packet at `pkt`, `k` dwords into the pending slice.
inline void at(const uint32_t* pkt, uint32_t k) {
	if (!on()) return;
	Cache& c = cache();
	c.pkt    = pkt;
	c.abs    = c.served + k;
	c.armed  = 1;
	c.cur    = -1;
}
// Before the submit path asks for the ring of the packet at `pkt`.
inline void at_submit(int queue, const uint32_t* pkt) {
	if (!on()) return;
	Cache& c = cache();
	c.queue  = queue;
	c.pkt    = pkt;
	c.armed  = 2;
	c.cur    = -1;
}
inline Entry* take(const uint32_t* ib, uint32_t n) {
	Cache&    c     = cache();
	const int armed = c.armed;
	c.armed         = 0;
	c.cur           = -1;
	if (armed == 0) return nullptr;
	for (size_t k = 0; k < c.v.size(); k++) {
		Entry& e = c.v[k];
		if (e.queue != c.queue || e.pkt != c.pkt) continue;
		if (e.ib == ib && e.n == n && (armed == 2 || e.abs == c.abs)) {
			c.cur = static_cast<int>(k);
			if (check()) {
				note(counters().hashed);
				if (hash(ib, n) != e.h && !e.changed) {
					e.changed = true;
					counters().changed++;
					if (may_print()) std::fprintf(stderr, "bc5-direct: mca2 p6: CHANGED: the acb of %u dwords at %p (queue %d) has other content than when its answer was kept\n", n, static_cast<const void*>(ib), e.queue);
				}
			}
			return &e;
		}
		// the ring slot names another buffer, or it is another round of the ring: the kept answer is not this acb's
		c.v.erase(c.v.begin() + static_cast<std::ptrdiff_t>(k));
		note(counters().replaced);
		break;
	}
	if (armed != 1) return nullptr;
	if (c.v.size() >= kMaxEntries) {
		note(counters().full);
		return nullptr;
	}
	c.v.emplace_back();
	Entry& e = c.v.back();
	e.queue  = c.queue;
	e.abs    = c.abs;
	e.pkt    = c.pkt;
	e.ib     = ib;
	e.n      = n;
	parse(ib, n, e.p);
	if (check()) e.h = hash(ib, n);
	note(counters().made);
	c.cur = static_cast<int>(c.v.size() - 1);
	return &e;
}

inline bool same_reason(const char* a, const char* b) {
	return (a == nullptr) == (b == nullptr) && (a == nullptr || std::strcmp(a, b) == 0);
}

// acb_ring's two refusal lines, through the kept answer. `old` is those two lines as a function; `moved` is the
// counter the second line bumps when it lets a buffer go to a compute ring (null in lean, which has no such counter).
template <class Old>
inline const char* why(const uint32_t* ib, uint32_t n, Old old, std::atomic<uint64_t>* moved) {
	if (!on()) return old();
	Entry* e = take(ib, n);
	if (counting() && (counters().uses.fetch_add(1, std::memory_order_relaxed) & 0xfffu) == 0xfffu) summary("periodic");
	if (e == nullptr) {
		note(counters().why_none);
		return old();
	}
	if (!e->why_known) {
		const uint64_t before = moved != nullptr ? moved->load() : 0;
		e->why                = old();
		e->mec_moved          = moved != nullptr && moved->load() != before;
		e->why_known          = true;
		note(counters().why_first);
		return e->why;
	}
	note(counters().why_kept);
	if (check()) {
		const char* o = old();
		if (!same_reason(o, e->why)) {
			counters().bad_why++;
			if (may_print()) std::fprintf(stderr, "bc5-direct: mca2 p6: DIFFERENCE: ring reason of the acb of %u dwords at %p: old \"%s\", kept \"%s\"\n", n, static_cast<const void*>(ib), o != nullptr ? o : "(none)", e->why != nullptr ? e->why : "(none)");
		}
		return o;
	}
	if (e->mec_moved) moved->fetch_add(1); // what the second line would have counted
	return e->why;
}

// acb_ready, right after its acb_ring call: this pending acb's entry, or null (word off, or no entry: the old walk).
inline const Entry* kept(const uint32_t* ib, uint32_t n) {
	if (!on()) return nullptr;
	Cache& c = cache();
	if (c.armed != 0) take(ib, n); // acb_ring returned before its refusal lines (no compute rings)
	const int k = c.cur;
	c.cur       = -1;
	const Entry* e = k >= 0 && static_cast<size_t>(k) < c.v.size() && c.v[static_cast<size_t>(k)].ib == ib && c.v[static_cast<size_t>(k)].n == n ? &c.v[static_cast<size_t>(k)] : nullptr;
	note(e != nullptr && !check() ? counters().ready_kept : counters().ready_old);
	return e;
}
// The submit path, right after its acb_ring call: the acb leaves its queue.
inline void leave(const uint32_t* ib, uint32_t n) {
	if (!on()) return;
	Cache&    c = cache();
	const int k = c.cur;
	c.cur       = -1;
	c.armed     = 0;
	if (k < 0 || static_cast<size_t>(k) >= c.v.size() || c.v[static_cast<size_t>(k)].ib != ib || c.v[static_cast<size_t>(k)].n != n) return;
	c.v.erase(c.v.begin() + k);
	note(counters().left);
}

// acb_ready's loop with the cut on: the next listed wait, or false when there is none (the buffer is ready).
inline bool next_wait(const Entry& e, size_t& w, uint32_t& i) {
	if (w >= e.p.waits.size()) return false;
	i = e.p.waits[w++].off;
	return true;
}
// The labels written behind the wait at `i`, as the tail walk collects them.
inline void after_writes(const Entry& e, uint32_t i, std::vector<uint64_t>& out) {
	out.clear();
	for (const Write& x: e.p.writes)
		if (x.off > i) out.push_back(x.label);
}

// ---- the compare word's tests (the old walk runs; these only compare) --------------------------------------------
// At every memory wait the old walk meets: `self` is whether an earlier packet of the buffer writes its label.
inline void check_wait(const Entry& e, size_t& w, uint32_t i, uint64_t label, bool self) {
	const auto& ws = e.p.waits;
	while (w < ws.size() && ws[w].off < i) { // a listed wait the old walk did not meet
		w++;
		counters().bad_wait++;
		if (may_print()) std::fprintf(stderr, "bc5-direct: mca2 p6: DIFFERENCE: wait list of the acb at %p: the list has a wait at %u the old walk does not meet\n", static_cast<const void*>(e.ib), ws[w - 1].off);
	}
	const bool listed = w < ws.size() && ws[w].off == i;
	if (listed != !self || (listed && ws[w].label != label)) {
		counters().bad_wait++;
		if (may_print()) std::fprintf(stderr, "bc5-direct: mca2 p6: DIFFERENCE: wait list of the acb at %p: the wait at %u (label 0x%llx, own write before it %d) is %s\n", static_cast<const void*>(e.ib), i, static_cast<unsigned long long>(label), self ? 1 : 0, listed ? "listed with another label or should not be listed" : "not listed");
	}
	if (listed) w++;
}
// When the old walk reaches the buffer's end: every listed wait must have been met.
inline void check_end(const Entry& e, size_t w) {
	if (w == e.p.waits.size()) return;
	counters().bad_wait++;
	if (may_print()) std::fprintf(stderr, "bc5-direct: mca2 p6: DIFFERENCE: wait list of the acb at %p: %zu listed waits, the old walk met %zu\n", static_cast<const void*>(e.ib), e.p.waits.size(), w);
}
// The tail walk's list against the kept one.
inline void check_after(const Entry& e, uint32_t i, const std::vector<uint64_t>& old_after) {
	std::vector<uint64_t> mine;
	after_writes(e, i, mine);
	if (mine == old_after) return;
	counters().bad_after++;
	if (may_print()) std::fprintf(stderr, "bc5-direct: mca2 p6: DIFFERENCE: writes behind the wait at %u of the acb at %p: old %zu labels, kept %zu\n", i, static_cast<const void*>(e.ib), old_after.size(), mine.size());
}

} // namespace bc5::p6
