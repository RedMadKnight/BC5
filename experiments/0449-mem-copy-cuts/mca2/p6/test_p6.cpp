// Kit mca2 (p6): the header (p6.hpp, installed as bc5/acb_once.hpp) against word-for-word copies of the old code,
// over random and hostile buffers. Links the backend's real policy.cpp (compute_ring_refusal).
//   test_p6 on      the cut on: kept answers are used
//   test_p6 check   the cut on with BC5_MCA_CHECK=1: old answers are used, the compare functions must count nothing,
//                   and a buffer changed on purpose must be counted
// Prints "mca2 p6 test: PASS" and exits 0 only with no difference.
#include <cinttypes>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <random>
#include <span>
#include <string>
#include <utility>
#include <vector>

#include "bc5/policy.hpp"
#include "p6.hpp"
#include "p6_gen.hpp"

static uint64_t g_fail = 0;
#define EXPECT(c, ...)                                                                                                  \
	do {                                                                                                                \
		if (!(c)) {                                                                                                     \
			if (g_fail++ < 10) {                                                                                        \
				std::printf("FAIL %s:%d: ", __FILE__, __LINE__);                                                        \
				std::printf(__VA_ARGS__);                                                                               \
				std::printf("\n");                                                                                      \
			}                                                                                                           \
		}                                                                                                               \
	} while (0)

// ---- old code, word for word (unit 6582-6604, 6614-6619), its switch and its counter as parameters -----------------
static std::atomic<uint64_t> g_w428_mec_moved {0};
static bool                  g_mec_ok = true;
static bool                  w428_mec_ok() { return g_mec_ok; }
static const char* w428_mec_refusal(const uint32_t* ib, uint32_t n, const char* why) {
	if (why == nullptr || !w428_mec_ok() || std::strcmp(why, "indirect dispatch (MEC check unverified)") != 0) return why;
	std::vector<uint32_t> c(ib, ib + n);
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = c[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) {
			const uint32_t k = (h >> 16u) & 0x3fffu;
			len              = k == 0x3fffu ? 1 : k + 2;
		}
		if (i + len > n) break;
		if (type == 3 && ((h >> 8u) & 0xffu) == 0x16u) {
			if (len >= 4 && (c[i + 3] & 0x2u) != 0 && (c[i + 3] & 0x20u) == 0) return "PARTIAL_TG_EN dispatch";
			c[i] = 0xC0000000u | (h & 0x3fff0000u) | (0x10u << 8u); // a NOP of the same length
		}
		i += len;
	}
	const char* rest = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(c.data(), c.size()));
	if (rest == nullptr) g_w428_mec_moved++;
	return rest;
}
static const char* old_why(const uint32_t* ib, uint32_t num_dwords) {
	const char* why = bc5::policy::compute_ring_refusal(std::span<const uint32_t>(ib, num_dwords));
	why             = w428_mec_refusal(ib, num_dwords, why); // exp 0428 step 2 (BC5_DIRECT_ACB_MEC_INDIRECT)
	return why;
}

// ---- acb_ready (unit 6803-6898), word for word; what it does to the rest of the program is recorded ----------------
struct Result {
	bool                                       ready = true;
	std::vector<std::pair<uint32_t, uint64_t>> asked; // acb_wait_unready calls: offset, label
	uint32_t                                   pos = 0, function = 0;
	uint64_t                                   label = 0, reference = 0;
	std::vector<uint64_t>                      after;
	bool operator==(const Result&) const = default;
};
static uint64_t g_oracle = 0;
static bool     oracle(uint32_t off, uint64_t label) { // the labels' state: a fixed function for one comparison
	uint64_t x = (off * 0x9e3779b97f4a7c15ull) ^ (label * 0xc2b2ae3d27d4eb4full) ^ g_oracle;
	x ^= x >> 29u;
	return (x & 3u) == 0;
}
static bool acb_wait_unready(Result& r, const uint32_t*, bool, uint64_t label, uint32_t off) {
	r.asked.emplace_back(off, label);
	return oracle(off, label);
}
// mode 0: the unit's text. mode 1: the patched unit's text with the list driving (p6_e). mode 2: the patched unit's
// text under the compare word (p6_c).
static Result ready_model(const uint32_t* ib, uint32_t num_dwords, uint32_t done, const bc5::p6::Entry* p6_e, const bc5::p6::Entry* p6_c) {
	Result r;
	size_t p6_w = 0;
	std::vector<uint64_t> written;
	for (uint32_t i = 0; i < num_dwords;) {
		if (p6_e != nullptr && !bc5::p6::next_wait(*p6_e, p6_w, i)) break;
		const uint32_t h = ib[i];
		const uint32_t type = h >> 30u;
		uint32_t len = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
		if (i + len > num_dwords) break;
		const uint32_t  op = (h >> 8u) & 0xffu;
		const uint32_t* p  = ib + i;
		if (type == 3) {
			const uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;
			if (op == 0x37 && len >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
			else if (op == 0x49 && len >= 6) written.push_back((p[3] & ~3u) | (static_cast<uint64_t>(p[4] & 0xffffu) << 32u));
			else if (op == 0x47 && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
			else if (op == 0x1e && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u));
			else if ((op == 0x3c || op == 0x93) && len >= 4 && ((p[1] >> 4u) & 1u) != 0) {
				const uint64_t label = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
				if (p6_c != nullptr) bc5::p6::check_wait(*p6_c, p6_w, i, label, std::find(written.begin(), written.end(), label) != written.end());
				if (i >= done && std::find(written.begin(), written.end(), label) == written.end() && acb_wait_unready(r, p, op == 0x93, label, i)) {
					r.pos       = i;
					r.function  = p[1] & 7u;
					r.label     = label;
					r.reference = op == 0x93 ? (p[4] | (static_cast<uint64_t>(p[5]) << 32u)) : p[4];
					{
						std::vector<uint64_t> after;
						if (p6_e == nullptr) {
						for (uint32_t k = i + len; k < num_dwords;) {
							const uint32_t hk = ib[k];
							const uint32_t tk = hk >> 30u;
							uint32_t lk = 1;
							if (tk == 3 || tk == 0) { const uint32_t ck = (hk >> 16u) & 0x3fffu; lk = ck == 0x3fffu ? 1 : ck + 2; }
							if (k + lk > num_dwords) break;
							if (tk == 3) {
								const uint32_t ok = (hk >> 8u) & 0xffu;
								const uint32_t* q = ib + k;
								if (ok == 0x37 && lk >= 4) after.push_back((q[2] & ~3u) | (static_cast<uint64_t>(q[3] & 0xffffu) << 32u));
								else if (ok == 0x49 && lk >= 6) after.push_back((q[3] & ~3u) | (static_cast<uint64_t>(q[4] & 0xffffu) << 32u));
								else if ((ok == 0x47 || ok == 0x1e) && lk >= 4) after.push_back((q[2] & ~3u) | (static_cast<uint64_t>(q[3] & 0xffffu) << 32u));
							}
							k += lk;
						}
						} else bc5::p6::after_writes(*p6_e, i, after);
						if (p6_c != nullptr) bc5::p6::check_after(*p6_c, i, after);
						r.after = std::move(after);
					}
					r.ready = false;
					return r;
				}
			}
		}
		i += len;
	}
	if (p6_c != nullptr) bc5::p6::check_end(*p6_c, p6_w);
	return r;
}

int main(int argc, char** argv) {
	const std::string mode = argc > 1 ? argv[1] : "on";
#ifdef _WIN32
	_putenv_s("BC5_MCA_ACB_ONCE", "1");
	_putenv_s("BC5_MCA_CHECK", mode == "check" ? "1" : "");
#else
	setenv("BC5_MCA_ACB_ONCE", "1", 1);
	if (mode == "check") setenv("BC5_MCA_CHECK", "1", 1);
	else unsetenv("BC5_MCA_CHECK");
#endif
	EXPECT(bc5::p6::on(), "the word is not on");
	EXPECT(bc5::p6::check() == (mode == "check"), "the compare word");
	std::mt19937_64 rng(0x7036ull);
	const auto      rnd = [&](uint32_t n) { return p6gen::rnd(rng, n); };
	static uint64_t labels[64];
	const uint64_t  L = reinterpret_cast<uint64_t>(&labels[0]);

	// ---- 1. the list against the walk -------------------------------------------------------------------------------
	uint64_t walks = 0, unready = 0, waits = 0, after_labels = 0;
	{
		std::vector<uint32_t> b;
		for (int round = 0; round < 150000; round++) {
			p6gen::buffer(rng, b, L, 1 + rnd(12), 16 + rnd(400), rnd(3));
			const auto     n = static_cast<uint32_t>(b.size());
			bc5::p6::Entry e;
			e.ib = b.data();
			e.n  = n;
			bc5::p6::parse(b.data(), n, e.p);
			waits += e.p.waits.size();
			for (int t = 0; t < 4; t++) {
				g_oracle            = rng();
				uint32_t done       = 0;
				if (t >= 2 && !e.p.waits.empty()) done = e.p.waits[rnd(static_cast<uint32_t>(e.p.waits.size()))].off + rnd(2); // a head went before
				if (t == 3) done = rnd(n + 2);
				const Result o = ready_model(b.data(), n, done, nullptr, nullptr);
				const Result k = ready_model(b.data(), n, done, &e, nullptr);
				const Result c = ready_model(b.data(), n, done, nullptr, &e);
				walks++;
				unready += !o.ready;
				after_labels += o.after.size();
				EXPECT(o == k, "round %d: the list gives another answer than the walk (ready %d/%d, pos %u/%u, asked %zu/%zu, after %zu/%zu)", round, o.ready, k.ready, o.pos, k.pos, o.asked.size(), k.asked.size(), o.after.size(), k.after.size());
				EXPECT(o == c, "round %d: the compared walk gives another answer", round);
			}
		}
		EXPECT(bc5::p6::bad_total() == 0, "the compare functions counted %" PRIu64 " differences on unchanged buffers", bc5::p6::bad_total());
	}

	// ---- 2. the kept ring reason through a model of the queues ------------------------------------------------------
	// Each queue: a ring of 16 packet slots (addresses reused on every round), a pool of 6 buffer addresses reused
	// with new content as soon as their entry has left. Old world: old_why at every question. New world: p6::why.
	uint64_t questions = 0, reasons[4] = {}, moved_old = 0;
	{
		struct Pending {
			const uint32_t* pkt;
			uint32_t        slot;
			uint64_t        abs;
		};
		struct Queue {
			uint32_t                           ring[16 * 4] = {};
			std::vector<uint32_t>              pool[6];
			bool                               used[6] = {};
			std::deque<Pending>                pend;
			uint64_t                           served = 0;
			uint32_t                           wslot  = 0;
		};
		std::vector<Queue>    qs(5);
		std::atomic<uint64_t> moved_new {0};
		for (auto& q: qs)
			for (auto& p: q.pool) p.reserve(600); // the addresses stay
		for (int step = 0; step < 400000; step++) {
			const int qi = static_cast<int>(rnd(5));
			Queue&    q  = qs[static_cast<size_t>(qi)];
			for (uint32_t add = rnd(3); add > 0 && q.pend.size() < 6; add--) { // the guest queues new buffers
				uint32_t s = 0;
				while (s < 6 && q.used[s]) s++;
				if (s == 6) break;
				p6gen::buffer(rng, q.pool[s], L, 1 + rnd(12), 16 + rnd(300), rnd(3));
				q.used[s] = true;
				q.pend.push_back({&q.ring[q.wslot * 4], s, q.served + 4ull * q.pend.size()});
				q.wslot = (q.wslot + 1) % 16;
			}
			if (q.pend.empty()) continue;
			bc5::p6::poll(qi, q.served);
			const auto asked = 1 + rnd(static_cast<uint32_t>(q.pend.size()));
			for (uint32_t k = 0; k < asked; k++) { // the poll's questions
				const Pending&  pe = q.pend[k];
				const uint32_t* ib = q.pool[pe.slot].data();
				const auto      n  = static_cast<uint32_t>(q.pool[pe.slot].size());
				bc5::p6::at(pe.pkt, static_cast<uint32_t>(pe.abs - q.served));
				const uint64_t m0 = g_w428_mec_moved.load();
				const char*    o  = old_why(ib, n);
				moved_old += g_w428_mec_moved.load() - m0;
				const uint64_t m1 = g_w428_mec_moved.load();
				const char*    w  = bc5::p6::why(ib, n, [&] { return old_why(ib, n); }, &g_w428_mec_moved);
				moved_new += g_w428_mec_moved.load() - m1;
				questions++;
				reasons[o == nullptr ? 0 : std::strcmp(o, "graphics-only packet") == 0 ? 1 : std::strcmp(o, "PARTIAL_TG_EN dispatch") == 0 ? 2 : 3]++;
				EXPECT(bc5::p6::same_reason(o, w), "step %d: ring reason \"%s\" against \"%s\"", step, o ? o : "(none)", w ? w : "(none)");
				const bc5::p6::Entry* e = bc5::p6::kept(ib, n);
				EXPECT(e != nullptr, "step %d: no entry for a polled acb", step);
				if (e != nullptr) {
					bc5::p6::Parsed fresh;
					bc5::p6::parse(ib, n, fresh);
					bool same = fresh.waits.size() == e->p.waits.size() && fresh.writes.size() == e->p.writes.size();
					for (size_t x = 0; same && x < fresh.waits.size(); x++) same = fresh.waits[x].off == e->p.waits[x].off && fresh.waits[x].label == e->p.waits[x].label;
					for (size_t x = 0; same && x < fresh.writes.size(); x++) same = fresh.writes[x].off == e->p.writes[x].off && fresh.writes[x].label == e->p.writes[x].label;
					EXPECT(same, "step %d: the entry's lists are not this buffer's (a stale entry)", step);
				}
			}
			const uint32_t how = rnd(4); // 0: nothing is taken; 1, 2: some of the asked are submitted; 3: all pending go, the unasked too (the 10 s release)
			uint32_t       take = how == 0 ? 0 : how == 3 ? static_cast<uint32_t>(q.pend.size()) : 1 + rnd(asked);
			const bool     silent = how == 3 && rnd(3) == 0; // the slice leaves without the submit's question (device gone)
			for (uint32_t k = 0; k < take; k++) {
				const Pending   pe = q.pend.front();
				const uint32_t* ib = q.pool[pe.slot].data();
				const auto      n  = static_cast<uint32_t>(q.pool[pe.slot].size());
				if (!silent) {
					bc5::p6::at_submit(qi, pe.pkt);
					const uint64_t m0 = g_w428_mec_moved.load();
					const char*    o  = old_why(ib, n);
					moved_old += g_w428_mec_moved.load() - m0;
					const uint64_t m1 = g_w428_mec_moved.load();
					const char*    w  = bc5::p6::why(ib, n, [&] { return old_why(ib, n); }, &g_w428_mec_moved);
					moved_new += g_w428_mec_moved.load() - m1;
					questions++;
					EXPECT(bc5::p6::same_reason(o, w), "step %d: ring reason at submit \"%s\" against \"%s\"", step, o ? o : "(none)", w ? w : "(none)");
					bc5::p6::leave(ib, n);
				}
				q.pend.pop_front();
				q.used[pe.slot] = false;
				q.served += 4;
			}
		}
		EXPECT(moved_new.load() == moved_old, "the moved counter: %" PRIu64 " against %" PRIu64, moved_new.load(), moved_old);
		EXPECT(bc5::p6::bad_total() == 0, "differences counted: %" PRIu64, bc5::p6::bad_total());
		EXPECT(bc5::p6::changed_total() == 0, "buffers counted as changed: %" PRIu64, bc5::p6::changed_total());
		EXPECT(bc5::p6::cache().v.size() <= 5 * 6, "entries left: %zu", bc5::p6::cache().v.size());
	}
	const auto& c = bc5::p6::counters();
	if (mode != "check") EXPECT(c.why_kept.load() > questions / 4, "the kept answer was hardly used: %" PRIu64 " of %" PRIu64, c.why_kept.load(), questions);

	// ---- 3. the compare word sees a changed buffer and a wrong list (check mode) ------------------------------------
	uint64_t seen_changed = 0, seen_bad = 0;
	if (mode == "check") {
		std::vector<uint32_t> b = {p6gen::hdr(0x3c, 7), 0x13u, static_cast<uint32_t>(L), static_cast<uint32_t>(L >> 32u) & 0xffffu, 1, 0xffffffffu, 10,
		                           p6gen::hdr(0x16, 4), static_cast<uint32_t>(L), static_cast<uint32_t>(L >> 32u) & 0xffffu, 1};
		const auto            n = static_cast<uint32_t>(b.size());
		uint32_t              ringpkt[4] = {};
		bc5::p6::poll(99, 0);
		bc5::p6::at(ringpkt, 0);
		(void)bc5::p6::why(b.data(), n, [&] { return old_why(b.data(), n); }, &g_w428_mec_moved);
		const bc5::p6::Entry* e = bc5::p6::kept(b.data(), n);
		EXPECT(e != nullptr && e->p.waits.size() == 1, "the planted buffer's entry");
		b[10] = 0x3u;             // the dispatch becomes PARTIAL_TG_EN: another ring reason
		b[0]  = p6gen::hdr(0x10, 7); // the wait becomes a NOP: another wait list
		bc5::p6::poll(99, 0);
		bc5::p6::at(ringpkt, 0);
		(void)bc5::p6::why(b.data(), n, [&] { return old_why(b.data(), n); }, &g_w428_mec_moved);
		e = bc5::p6::kept(b.data(), n);
		if (e != nullptr) (void)ready_model(b.data(), n, 0, nullptr, e);
		seen_changed = bc5::p6::changed_total();
		seen_bad     = bc5::p6::bad_total();
		EXPECT(seen_changed == 1, "a changed buffer was not counted (%" PRIu64 ")", seen_changed);
		EXPECT(c.bad_why.load() == 1 && c.bad_wait.load() == 1, "the planted differences were not counted (reason %" PRIu64 ", wait %" PRIu64 ")", c.bad_why.load(), c.bad_wait.load());
	}

	std::printf("mca2 p6 test (%s): %" PRIu64 " walks compared (%" PRIu64 " not ready, %" PRIu64 " listed waits, %" PRIu64 " tail labels); %" PRIu64 " ring questions (none %" PRIu64 ", graphics-only %" PRIu64 ", PARTIAL_TG_EN %" PRIu64 ", other %" PRIu64 "; moved %" PRIu64 "), from the kept answer %" PRIu64 ", asked and kept %" PRIu64 ", no entry %" PRIu64 "; entries made %" PRIu64 ", left %" PRIu64 ", pruned %" PRIu64 ", replaced %" PRIu64 ", full %" PRIu64 "; planted: changed %" PRIu64 ", differences %" PRIu64 "\n",
	            mode.c_str(), walks, unready, waits, after_labels, questions, reasons[0], reasons[1], reasons[2], reasons[3], moved_old, c.why_kept.load(), c.why_first.load(), c.why_none.load(), c.made.load(), c.left.load(), c.pruned.load(), c.replaced.load(), c.full.load(), seen_changed, seen_bad);
	bc5::p6::summary("at the test's end");
	if (g_fail != 0) {
		std::printf("mca2 p6 test: FAIL (%" PRIu64 ")\n", g_fail);
		return 1;
	}
	std::printf("mca2 p6 test: PASS\n");
	return 0;
}
