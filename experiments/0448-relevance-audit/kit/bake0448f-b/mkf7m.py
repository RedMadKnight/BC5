#!/usr/bin/env python3
# bake 0448f (j): a stand-off of ring heads that no job can end is released (tag cy448), a run-time situation handler
# (the maintainer, 12-02: a handler for an observed situation is allowed, never one keyed on a title or program).
# The second title's late hang (zs-NW1-213517 to zs-NW1-222125): the frame's slot-freeing acb, the head of its compute ring,
# stands at its first wait on a slot label that the frame's last dcb frees at its end; that dcb sits behind the GFX head,
# and the GFX head waits on a slot the acb frees later in its stream. The title re-arms the slot (CPU) after each frame's
# dcb; when the GPU finished that dcb before the CPU re-armed it, the frame's 0 is lost and the heads wait on each other.
# The situation, checked when bc5-ring idles (at most every 50 ms): every ring's oldest unfinished job (its kernel fence
# not signalled) stands at a GPU wait (the job record's walk); each such wait's satisfying pending writers (g_plw, the
# kernel's jobs only: an early r438 entry, a writer on a ring with no job in flight, a writer in the waiting job itself
# or two different rings: no proof) lead to one ring's head, either that head itself or a job behind it; following
# those edges returns to the start (a cycle). The release is the wait in the cycle whose writer stands BEHIND another
# head (it cannot run before that head ends): its label is written to the value the wait expects, from the CPU and by a
# GPU WRITE_DATA on a free compute ring (ex113's form, as the exit teardown does). The same (job, label, value) must be
# seen on 4 ticks spanning at least 150 ms, and each (job, label) is released once. A cycle of heads that only wait on
# each other directly is left alone (no head waits on a job behind another). BC5_0448_CYCLE_RELEASE=0 turns it off
# (std::getenv: lean too; on unless "0"). The normal build prints one line per release.
#   mkf7m.py <unit after mkf7l.py (38a51576)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '38a51576', 'not the unit after mkf7l.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('static bool pl448_escape(uint64_t held_ns);                             // exp 0448 (tag pl448e): a queue held 2 s is placed anyway\n',
    'static bool pl448_escape(uint64_t held_ns);                             // exp 0448 (tag pl448e): a queue held 2 s is placed anyway\n'
    'static void cy448_tick();                                               // exp 0448 (tag cy448): a stand-off of ring heads, released\n')
rep('''			idle_ticks++;
''', '''			idle_ticks++;
			Direct::cy448_tick(); // exp 0448 (tag cy448): only when bc5-ring idles
''')
rep('''static std::vector<PendingLabelWrite>      g_plw;
''', '''static std::vector<PendingLabelWrite>      g_plw;
// exp 0448 (tag cy448): see mkf7m.py. BC5_0448_CYCLE_RELEASE (std::getenv: lean too; on unless "0")
static bool cy448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_CYCLE_RELEASE");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static void cy448_tick() {
	if (!cy448_on() || !pl439_on() || g_pl_exit.load() || !g_dev) return;
	static uint64_t last = 0, seen_n = 0, seen_id = 0, seen_label = 0, seen_cur = 0, seen_t0 = 0;
	static std::deque<std::pair<uint64_t, uint64_t>> released; // (job id, label), each once
	static std::deque<std::vector<uint32_t>>         keep;     // the GPU writes' buffers
	const uint64_t                                    now = SoftCp::now_ns();
	if (now - last < 50'000'000ull) return;
	last = now;
	struct Head {
		uint64_t              id = ~0ull, kseq = 0;
		int                   ring = 0, to = -1;
		bool                  behind = false, standing = false;
		std::vector<uint32_t> ibc;
		Pl439Wait             w;
	};
	std::vector<Head> hs;
	{
		std::lock_guard lk(g_pl_mu);
		for (const Pl439Job& j: g_pl_jobs) {
			if (j.id == 0 || j.done) continue;
			auto it = std::find_if(hs.begin(), hs.end(), [&j](const Head& h) { return h.ring == j.ring; });
			if (it == hs.end()) {
				hs.emplace_back();
				it       = hs.end() - 1;
				it->ring = j.ring;
			}
			if (j.id < it->id) it->id = j.id, it->kseq = j.kseq;
		}
		for (Head& h: hs)
			for (const Pl439Job& j: g_pl_jobs)
				if (j.id == h.id) { h.ibc = j.ibc; break; }
	}
	bool found = false;
	if (hs.size() >= 2) {
		const auto pm   = g_dev->sorted_mappings();
		bool       proof = true;
		for (Head& h: hs) {
			if (h.ibc.empty() || h.kseq == 0 || g_dev->fence_signaled(h.ring, h.kseq)) { proof = false; break; } // a head done or unreadable
			uint32_t budget = 1u << 22;
			h.standing = pl439_walk(h.ibc.data(), static_cast<uint32_t>(h.ibc.size()), pm.get(), 0, budget, h.w) == 1;
		}
		if (proof) {
			std::lock_guard lk(g_plw_mutex);
			for (size_t x = 0; x < hs.size(); x++) {
				Head& h = hs[x];
				if (!h.standing) continue;
				int  target = -1;
				bool ok = true, behind = false;
				for (const PendingLabelWrite& p: g_plw) {
					if ((p.label & ~7ull) != (h.w.label & ~7ull)) continue;
					if ((p.seq & kR438Early) != 0) { ok = false; break; } // a writer not in the kernel yet
					if (h.w.fn == 3 && (p.value & h.w.mask) != (h.w.ref & h.w.mask)) continue; // a write that does not meet it
					int  t = -1;
					bool b = false;
					for (size_t k = 0; k < hs.size(); k++)
						if (hs[k].ring == p.ring) t = static_cast<int>(k), b = p.seq != hs[k].kseq;
					if (t < 0 || t == static_cast<int>(x) || (target >= 0 && target != t)) { ok = false; break; }
					target = t;
					behind = behind || b;
				}
				h.to     = ok ? target : -1;
				h.behind = behind;
			}
		}
		for (size_t st = 0; proof && st < hs.size() && !found; st++) {
			size_t x = st;
			bool   cyc = false;
			for (size_t k = 0; k < hs.size() && hs[x].to >= 0; k++) {
				x = static_cast<size_t>(hs[x].to);
				if (x == st) { cyc = true; break; }
			}
			if (!cyc) continue;
			size_t rel = hs.size();
			x          = st;
			do {
				if (hs[x].behind) { rel = x; break; }
				x = static_cast<size_t>(hs[x].to);
			} while (x != st);
			if (rel == hs.size()) continue; // heads waiting on each other directly: left to the fence timeout's record
			found          = true;
			const Head& r  = hs[rel];
			if (seen_n != 0 && seen_id == r.id && seen_label == r.w.label && seen_cur == r.w.cur) seen_n++;
			else seen_n = 1, seen_id = r.id, seen_label = r.w.label, seen_cur = r.w.cur, seen_t0 = now;
			if (seen_n < 4 || now - seen_t0 < 150'000'000ull) break;
			seen_n = 0;
			const auto key = std::make_pair(r.id, r.w.label);
			if (std::find(released.begin(), released.end(), key) != released.end()) break;
			released.push_back(key);
			if (released.size() > 64) released.pop_front();
			if (!pl439_release(r.w)) break;
			std::vector<uint32_t> gw;
			if (r.w.is64) {
				const uint64_t v = *reinterpret_cast<const volatile uint64_t*>(r.w.cpu);
				gw = {0xC0043700u, (5u << 8u) | (1u << 20u), static_cast<uint32_t>(r.w.label) & ~3u, static_cast<uint32_t>(r.w.label >> 32u) & 0xffffu, static_cast<uint32_t>(v),
				      static_cast<uint32_t>(v >> 32u)}; // PKT3(WRITE_DATA, 4), memory, confirmed, ME
			} else {
				gw = {0xC0033700u, (5u << 8u) | (1u << 20u), static_cast<uint32_t>(r.w.label) & ~3u, static_cast<uint32_t>(r.w.label >> 32u) & 0xffffu,
				      *reinterpret_cast<const volatile uint32_t*>(r.w.cpu)}; // PKT3(WRITE_DATA, 3)
			}
			if (ex113_on()) { // the GPU sees the write as the queue's own writer would
				const int fr = ex113_free_ring();
				if (fr >= 0) {
					keep.push_back(std::move(gw));
					if (keep.size() > 64) keep.pop_front();
					t_ex113_bypass = true;
					submit_now(keep.back().data(), static_cast<uint32_t>(keep.back().size()), "cy448", fr, nullptr);
					t_ex113_bypass = false;
				}
			}
#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean
			std::fprintf(stderr, "[bc5] exp 0448 (tag cy448): a stand-off of %zu ring heads released: job #%" PRIu64 " (ring %d) waited on 0x%" PRIx64 " (now 0x%" PRIx64 ", wants 0x%" PRIx64
			                     ") whose only writer stands behind the head of ring %d\\n",
			             hs.size(), r.id, r.ring, r.w.label, r.w.cur, r.w.ref, hs[static_cast<size_t>(r.to)].ring);
			journal("cy448: job #%" PRIu64 " ring %d: wait on 0x%" PRIx64 " released (was 0x%" PRIx64 ", wants 0x%" PRIx64 "); its writer stands behind the head of ring %d\\n", r.id, r.ring, r.w.label,
			        r.w.cur, r.w.ref, hs[static_cast<size_t>(r.to)].ring);
#endif
		}
	}
	if (!found) seen_n = 0;
}
''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7m: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
