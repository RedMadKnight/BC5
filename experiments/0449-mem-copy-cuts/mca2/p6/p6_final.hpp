// SPDX-License-Identifier: GPL-2.0-only
// Kit mca2 (p6), the form after acceptance (no word, no compare word, no old walk): a compute command buffer that
// waits in its guest queue is asked for its ring reason and walked for its waits ONCE; the answer is kept until the
// buffer leaves its queue. Kept per pending buffer:
//   - the reason bc5::policy::compute_ring_refusal and w428_mec_refusal give (or none), with whether the second one
//     counted the buffer as moved;
//   - its waits that no earlier packet of it writes (offset, label address), in order;
//   - its label writes by the rule of acb_ready's g_unready_writes list (offset, label address), in order.
// The waits themselves are evaluated on every poll by the unit (label values, pending writes, the ring: read fresh).
// NOT kept: the ring index. w428_queue_ring() counts its calls and moves a busy queue at the 256th.
// One thread only (the ring thread): the kept answers are thread_local, there is no lock and no global table.
// Installed as src/bc5/acb_once.hpp by mkp6_final.py.
#pragma once

#include <algorithm>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace bc5::p6 {

struct Wait {
	uint32_t off;   // the WAIT_REG_MEM[64] packet's offset in the buffer
	uint64_t label; // its label address
};
struct Write {
	uint32_t off;
	uint64_t label;
};
struct Parsed {
	std::vector<Wait>  waits;  // memory waits whose label no earlier packet of the buffer writes
	std::vector<Write> writes; // every label write (WRITE_DATA with any destination)
};

// One walk of the buffer. A packet running past the end stops it. WRITE_DATA counts as an own write in front of a
// wait only with destination 1, 2 or 5; for the list of writes behind a wait every WRITE_DATA counts.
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
				if (op != 0x37 || dst_sel == 1 || dst_sel == 2 || dst_sel == 5) written.push_back(label);
			} else if ((op == 0x3c || op == 0x93) && len >= 4 && ((p[1] >> 4u) & 1u) != 0) {
				const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
				if (std::find(written.begin(), written.end(), label) == written.end()) out.waits.push_back({i, label});
			}
		}
		i += len;
	}
}

// Identity of a pending acb: the guest queue, the entry's absolute dword position in that queue (never repeated), the
// address of its INDIRECT_BUFFER packet in the guest ring, the buffer's address and its dword count.
struct Entry {
	int             queue = -1;
	uint64_t        abs   = 0;
	const uint32_t* pkt   = nullptr;
	const uint32_t* ib    = nullptr;
	uint32_t        n     = 0;
	bool            why_known = false, mec_moved = false;
	const char*     why   = nullptr;
	Parsed          p;
};
struct Cache {
	std::vector<Entry> v;
	int                queue  = -1;
	uint64_t           served = 0, abs = 0;
	const uint32_t*    pkt    = nullptr;
	int                armed  = 0;  // 0: no identity given; 1: from the poll (an entry is made); 2: from the submit (looked up only)
	int                cur    = -1; // the entry the last question resolved
	Entry              loose;       // for a question with no identity
};
inline Cache& cache() {
	static thread_local Cache c;
	return c;
}

// Once per queue and poll, before the pending slice is asked about: entries of this queue in front of `served` (the
// dwords the queue has served so far) have left it. What stays lies in the pending slice, where no two packets
// share an address.
inline void poll(int queue, uint64_t served) {
	Cache& c = cache();
	c.queue  = queue;
	c.served = served;
	c.armed  = 0;
	c.cur    = -1;
	std::erase_if(c.v, [&](const Entry& e) { return e.queue == queue && e.abs < served; });
}
// Before acb_ready is asked about the packet at `pkt`, `k` dwords into the pending slice.
inline void at(const uint32_t* pkt, uint32_t k) {
	Cache& c = cache();
	c.pkt    = pkt;
	c.abs    = c.served + k;
	c.armed  = 1;
	c.cur    = -1;
}
// Before the submit path asks for the ring of the packet at `pkt`.
inline void at_submit(int queue, const uint32_t* pkt) {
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
			return &e;
		}
		c.v.erase(c.v.begin() + static_cast<std::ptrdiff_t>(k)); // the ring slot names another buffer now
		break;
	}
	if (armed != 1) return nullptr;
	c.v.emplace_back();
	Entry& e = c.v.back();
	e.queue  = c.queue;
	e.abs    = c.abs;
	e.pkt    = c.pkt;
	e.ib     = ib;
	e.n      = n;
	parse(ib, n, e.p);
	c.cur = static_cast<int>(c.v.size() - 1);
	return &e;
}

// acb_ring's refusal, asked once per pending acb. `ask` is the two refusal lines; `moved` is the counter the second
// one bumps when it lets a buffer go to a compute ring (null in lean, which has no such counter). An acb the poll
// never asked about (the 10-s release takes what stands behind the unready one) has no entry and is asked directly.
template <class Ask>
inline const char* why(const uint32_t* ib, uint32_t n, Ask ask, std::atomic<uint64_t>* moved) {
	Entry* e = take(ib, n);
	if (e == nullptr) return ask();
	if (!e->why_known) {
		const uint64_t before = moved != nullptr ? moved->load() : 0;
		e->why                = ask();
		e->mec_moved          = moved != nullptr && moved->load() != before;
		e->why_known          = true;
	} else if (e->mec_moved) {
		moved->fetch_add(1); // counted per question, as before
	}
	return e->why;
}

// acb_ready, right after its acb_ring call: this pending acb's lists.
inline const Entry& pending(const uint32_t* ib, uint32_t n) {
	Cache& c = cache();
	if (c.armed != 0) take(ib, n); // acb_ring returned before its refusal (no compute rings)
	const int k = c.cur;
	c.cur       = -1;
	if (k >= 0 && static_cast<size_t>(k) < c.v.size() && c.v[static_cast<size_t>(k)].ib == ib && c.v[static_cast<size_t>(k)].n == n) return c.v[static_cast<size_t>(k)];
	c.loose.ib = ib;
	c.loose.n  = n;
	parse(ib, n, c.loose.p);
	return c.loose;
}
// The submit path, right after its acb_ring call: the acb leaves its queue.
inline void leave(const uint32_t* ib, uint32_t n) {
	Cache&    c = cache();
	const int k = c.cur;
	c.cur       = -1;
	c.armed     = 0;
	if (k >= 0 && static_cast<size_t>(k) < c.v.size() && c.v[static_cast<size_t>(k)].ib == ib && c.v[static_cast<size_t>(k)].n == n) c.v.erase(c.v.begin() + k);
}

// acb_ready's loop: the next listed wait, or false when there is none (the buffer is ready).
inline bool next_wait(const Entry& e, size_t& w, uint32_t& i) {
	if (w >= e.p.waits.size()) return false;
	i = e.p.waits[w++].off;
	return true;
}
// The labels the buffer writes behind its wait at `i`.
inline std::vector<uint64_t> after_writes(const Entry& e, uint32_t i) {
	std::vector<uint64_t> out;
	for (const Write& x: e.p.writes)
		if (x.off > i) out.push_back(x.label);
	return out;
}

} // namespace bc5::p6
