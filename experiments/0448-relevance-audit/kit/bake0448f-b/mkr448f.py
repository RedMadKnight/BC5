#!/usr/bin/env python3
# bake 0448f (r), on the eo448 v2 + fw448 + nb448 unit 390eed7c (tag fh448): at a flip-label wait the buffer's head goes
# to the GPU first, then the flips whose markers that head carries are finished, and only then the wait (with no bound).
# Why (kitRd and kitRe records 20261203-110509, -115318, -115521, -115734; the same in all four): the GFX ring idle, the
# acb of guest queue 32 standing for 9-16 s at its wait (root+1347) on a slot label (0x400202380 / 0x400202f80) == 1 that
# no job in flight writes, and the game's thread in fw448's wait on a flip label (WAIT_REG_MEM64 at dword 8472) that
# reads 1, "1 flips pending, 0 posts queued", ef439 counting every request as matched by its marker while VideoOut got one
# flip fewer. The soft CP walks the dcb on the submitting thread: the head's RELEASE_MEM (the flip marker) sets the label
# and matches the request, but ef439 finishes a matched flip (its post to VideoOut) only when the submit returns
# (ef_run_due in ~EfAtEnd), while the same submit stands at the wait for that flip's label to clear; the whole buffer is
# held on the CPU, so the part that writes the slot label never reaches the GPU, the acb's GPU-side wait never ends, and
# the kernel's 10-s timeout ends the run. The old 100-ms bound and forced clear broke that cycle by going on without the
# flip; the PS5 has no such cycle: its CP queues the flip when it reaches the marker, and the GPU runs the head before it
# stands at the wait.
# Now (BC5_0448_FLIP_HEAD, std::getenv: lean too; on unless "0"), at a top-level flip-label wait in a dcb on the game's
# thread that does not hold: the register state up to the wait is tracked (as the other CPU-served waits do), the head
# is submitted (its chain flushed), the matched flips at the front of this thread's due list whose markers are in the
# head (its IB targets included) are finished in call order, behind the head on the graphics pipe, and then fw448 waits
# for the label (no bound). Flips whose markers come after the wait finish at the submit's end, as before. Where the
# buffer cannot be split (no tracked state, not the game's thread), fw448 waits as in kitRe. BC5_0448_FLIP_HEAD=0 gives
# kitRe's behaviour. Normal only: a count at powers of two of the heads sent and the flips finished with them, and one
# line per wait that could not be split (first 16).
#   mkr448f.py <bc5LleAgc.cpp 390eed7c> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '390eed7c', 'not the (r)+eo448 v2+fw448+nb448 unit 390eed7c'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# the word and the forward declaration, beside fw448's
rep('''// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear
''', r'''// exp 0448 (tag fh448): see mkr448f.py. BC5_0448_FLIP_HEAD (std::getenv: lean too; on unless "0").
static bool fh448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_FLIP_HEAD");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static void fh448_flips(const uint32_t* head, uint32_t n); // with ef439, below
// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear
''')
# the top-level flip-label wait: head first, then the flips it carries, then the wait
rep('''						if (fw448_on() && label >= l0 && label < l0 + kLabelsBytes) fw448_wait(p, op == 0x93, label, static_cast<size_t>((label - l0) / sizeof(uint64_t))); // exp 0448 (tag fw448)
''', r'''						if (fw448_on() && label >= l0 && label < l0 + kLabelsBytes) { // exp 0448 (tag fw448)
							if (fh448_on() && !wait_satisfied(p, op == 0x93)) { // exp 0448 (tag fh448): the head first, then the flips it carries
								if (t_fs_valid && i > start && std::strcmp(kind, "dcb") == 0 && on_game_thread() && g_dev && !g_dev->wedged()) {
									std::shared_ptr<const bc5::direct::MappingIndex> maps_p = g_dev->sorted_mappings();
									const bc5::full_state::Tracker::Reader read = [&maps_p](uint64_t a, uint64_t bytes) -> const uint32_t* {
										return covered_sorted(*maps_p, a, bytes) ? reinterpret_cast<const uint32_t*>(a) : nullptr;
									};
									if (!dry) {
										dry.emplace(t_fs_before);
										g_dry_bufs++;
									}
									bc5::full_state::Stats dst;
									dry->apply(std::span<const uint32_t>(ib + dry_at, i - dry_at), read, dst);
									dry_at = i;
									const uint32_t head_from = start;
									if ((start > 0 || prefix_all() || cs_used) && !full_prefix.empty()) submit_prefixed(full_prefix, ib + start, i - start);
									else submit_one(ib + start, i - start, kind);
									chain_flush(1); // ADR 0010: the head is its own job, before the flips behind it
									full_prefix = prefix_of(*dry);
									start       = i;
									full_used   = true;
									g_full_pieces++;
									fh448_flips(ib + head_from, i - head_from);
								} else {
#ifndef BC5_LEAN // exp 0448 (tag fh448): a diagnostic line
									static std::atomic<uint32_t> n_ns {0};
									if (n_ns++ < 16)
										std::fprintf(stderr, "[bc5] exp 0448 (tag fh448): a flip-label wait at %u of a %s of %u dwords could not send its head first (state %s, game thread %s)\n", i, kind, num_dwords,
										             t_fs_valid ? "tracked" : "not tracked", on_game_thread() ? "yes" : "no");
#endif
								}
							}
							fw448_wait(p, op == 0x93, label, static_cast<size_t>((label - l0) / sizeof(uint64_t)));
						}
''')
# the flips whose markers the head carries, finished now (before EfAtEnd, which finishes the rest at the submit's end)
rep('''struct EfAtEnd { // Direct::submit: runs ef_run_due when the submit returns (declared first: destroyed last)
''', r'''// exp 0448 (tag fh448): a head sent ahead of a flip-label wait: the matched flips at the front of this thread's due list
// whose markers it carries (its IB targets included) are finished now, in call order, as ef_run_due does
static void fh448_flips(const uint32_t* head, uint32_t n) {
	if (!ef_on() || t_ef_completing || !on_game_thread() || !g_dev || head == nullptr || n == 0) return;
	const auto       pm = g_dev->sorted_mappings();
	const uint64_t   l0 = reinterpret_cast<uint64_t>(g_labels);
	std::vector<int> marks; // the buffers whose flip markers the head carries, in stream order
	auto one = [&](const uint32_t* src, uint32_t len) {
		for (uint32_t i = 0; i < len;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			if (type == 3 && ((h >> 8u) & 0xffu) == 0x49 && l >= 7 && ((src[i + 2] >> 24u) & 7u) == 2) {
				const uint64_t a = (src[i + 3] & ~3u) | (static_cast<uint64_t>(src[i + 4]) << 32u);
				if (a >= l0 && a < l0 + kLabelsBytes) marks.push_back(static_cast<int>((a - l0) / sizeof(uint64_t)));
			}
			i += l;
		}
	};
	one(head, n);
	if (pm != nullptr) {
		const auto cr = c105_collect(head, n, *pm);
		for (const auto& q: cr.pieces)
			if (q.src != head) one(q.src, static_cast<uint32_t>(q.n));
	}
	uint32_t done = 0;
	while (!t_ef_due.empty()) {
		const EfReq r = t_ef_due.front();
		const auto  m = std::find(marks.begin(), marks.end(), r.i);
		if (!r.before && m == marks.end()) break; // its marker comes after the wait: at the submit's end, as before
		if (m != marks.end()) marks.erase(m);
		t_ef_due.erase(t_ef_due.begin());
		if (!r.before && r.i >= 0 && r.i < 64) g_ef_marked[r.i]++; // exp 0439 (tag ew3439): the marker's submit has gone
#ifndef BC5_LEAN
		{
			std::lock_guard lk(g_ef_mu);
			ef_hist(r.t_call);
		}
#endif
		t_ef_completing = true;
		if (g_ef_complete != nullptr) g_ef_complete(r.h, r.i, r.m, r.a);
		t_ef_completing = false;
		done++;
	}
#ifndef BC5_LEAN // exp 0448 (tag fh448): a diagnostic line
	static std::atomic<uint64_t> n_heads {0}, n_flips {0};
	n_flips += done;
	const uint64_t k = ++n_heads;
	if ((k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0448 (tag fh448): %" PRIu64 " heads sent ahead of a flip-label wait, %" PRIu64 " flips finished with them (this one: %u dwords, %u flips)\n", k, n_flips.load(), n, done);
#else
	(void)done;
#endif
}
struct EfAtEnd { // Direct::submit: runs ef_run_due when the submit returns (declared first: destroyed last)
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
