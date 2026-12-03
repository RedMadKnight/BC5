#!/usr/bin/env python3
# bake 0448f (r), on the kitRf unit d012eea8 (tag fc448): a catcher, normal build only, at fw448's 1-s line of a
# top-level flip-label wait: what the flip bookkeeping holds when the game's thread stands there.
# Why (kitRf, first title normal x3, za-NW1-122644 / -123024 / -123419): fh448 sent the head (8472 dwords) and finished
# 0 flips with it ("0 flips finished with them"), so the pending flip's marker is not in the head; the wait then held
# for good ("reads 0x1, 1 flips pending, 0 posts queued"). The play.log cannot tell which flip is pending, where its
# marker is, or who wrote the label last. Two readings fit:
#   (a) the pending request's marker is in this buffer's tail (after the wait), matched at the submit's start and due
#       at its end: the buffer waits for a label its own later packet sets (then the label's 1 is an older write);
#   (b) the label was set again after VideoOut's clear of the previous flip of that buffer (a late write), and the
#       pending request is the next one, whose marker is in the tail.
# The lines say which: every open request (buffer, matched, before its call, age), this thread's due list, the early
# markers, each buffer's pending flips, queued posts, marked flips and label value, this buffer's flip markers and
# flip-label waits with their offsets (top level; pieces counted), and the soft CP's last writes into the label array
# (age, label, value, thread). Lean: nothing (the catcher is compiled out). No behaviour changes: the unit is kitRf's
# plus these lines; switches as in kitRf.
#   mkr448g.py <bc5LleAgc.cpp d012eea8> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'd012eea8', 'not the kitRf unit d012eea8'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


# the thread's current buffer and wait offset, and the dump's declaration, beside fh448's
rep('''static void fh448_flips(const uint32_t* head, uint32_t n); // with ef439, below
''', '''static void fh448_flips(const uint32_t* head, uint32_t n); // with ef439, below
#ifndef BC5_LEAN // exp 0448 (tag fc448): see mkr448g.py
static thread_local const uint32_t* t_fc448_ib = nullptr;
static thread_local uint32_t        t_fc448_n = 0, t_fc448_at = 0;
static void                         fc448_dump(uint64_t label, size_t idx); // with ef439, below
#endif
''')
rep('''			             static_cast<uint64_t>(*reinterpret_cast<const volatile uint64_t*>(label & ~7ull)), g_flip_pending[idx].load(), g_ep448_queued[idx].load());
		}
#endif
	}''', '''			             static_cast<uint64_t>(*reinterpret_cast<const volatile uint64_t*>(label & ~7ull)), g_flip_pending[idx].load(), g_ep448_queued[idx].load());
			fc448_dump(label, idx); // exp 0448 (tag fc448)
		}
#endif
	}''')
rep('''							fw448_wait(p, op == 0x93, label, static_cast<size_t>((label - l0) / sizeof(uint64_t)));
''', '''#ifndef BC5_LEAN // exp 0448 (tag fc448)
							t_fc448_ib = ib, t_fc448_n = num_dwords, t_fc448_at = i;
#endif
							fw448_wait(p, op == 0x93, label, static_cast<size_t>((label - l0) / sizeof(uint64_t)));
#ifndef BC5_LEAN // exp 0448 (tag fc448)
							t_fc448_ib = nullptr;
#endif
''')
rep('''static void fh448_flips(const uint32_t* head, uint32_t n) {
''', r'''#ifndef BC5_LEAN // exp 0448 (tag fc448): see mkr448g.py
static void fc448_dump(uint64_t label, size_t idx) {
	const uint64_t now = SoftCp::now_ns();
	const uint64_t l0  = reinterpret_cast<uint64_t>(g_labels);
	std::fprintf(stderr, "[bc5] exp 0448 (tag fc448): flip state at the held wait on 0x%" PRIx64 " (buffer %zu), at %u of a buffer of %u dwords at %p\n", label, idx, t_fc448_at, t_fc448_n,
	             static_cast<const void*>(t_fc448_ib));
	{
		std::lock_guard lk(g_ef_mu);
		std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   open requests %zu (call order):", g_ef_reqs.size());
		for (const EfReq& r: g_ef_reqs)
			std::fprintf(stderr, " [buffer %d %s%s %.1f ms]", r.i, r.matched ? "matched" : "open", r.before ? " before-call" : "", static_cast<double>(now - r.t_call) / 1e6);
		std::fprintf(stderr, "\n[bc5] exp 0448 (tag fc448):   this thread's due list %zu:", t_ef_due.size());
		for (const EfReq& r: t_ef_due)
			std::fprintf(stderr, " [buffer %d%s %.1f ms]", r.i, r.before ? " before-call" : "", static_cast<double>(now - r.t_call) / 1e6);
		std::fprintf(stderr, "\n[bc5] exp 0448 (tag fc448):   early markers:");
		for (int b = 0; b < 8; b++) std::fprintf(stderr, " %d", g_ef_early[b]);
		std::fprintf(stderr, "\n");
	}
	for (int b = 0; b < 4; b++)
		std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   buffer %d: label 0x%" PRIx64 ", pending %d, queued posts %d, marked %d\n", b,
		             static_cast<uint64_t>(*reinterpret_cast<const volatile uint64_t*>(l0 + 8u * static_cast<uint64_t>(b))), g_flip_pending[b].load(), g_ep448_queued[b].load(), g_ef_marked[b].load());
	if (t_fc448_ib != nullptr) {
		const uint32_t* src = t_fc448_ib;
		const uint32_t  len = t_fc448_n;
		uint32_t        shown = 0;
		for (uint32_t i = 0; i < len && shown < 32;) {
			const uint32_t h = src[i], type = h >> 30u;
			uint32_t       l = 1;
			if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
			if (i + l > len) break;
			const uint32_t op = (h >> 8u) & 0xffu;
			if (type == 3 && op == 0x49 && l >= 7) {
				const uint64_t a = (src[i + 3] & ~3u) | (static_cast<uint64_t>(src[i + 4]) << 32u);
				if (a >= l0 && a < l0 + kLabelsBytes) {
					std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   at %u: RELEASE_MEM to buffer %d's label, INT_SEL %u, value 0x%" PRIx64 "%s\n", i, static_cast<int>((a - l0) / 8u), (src[i + 2] >> 24u) & 7u,
					             src[i + 5] | (static_cast<uint64_t>(src[i + 6]) << 32u), i < t_fc448_at ? " (head)" : (i == t_fc448_at ? "" : " (tail)"));
					shown++;
				}
			} else if (type == 3 && (op == 0x3c || op == 0x93) && l >= 4 && ((src[i + 1] >> 4u) & 1u) != 0) {
				const uint64_t a = (src[i + 2] & ~3u) | (static_cast<uint64_t>(src[i + 3] & 0xffffu) << 32u);
				if (a >= l0 && a < l0 + kLabelsBytes) {
					std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   at %u: wait on buffer %d's label%s\n", i, static_cast<int>((a - l0) / 8u), i == t_fc448_at ? " (this one)" : (i < t_fc448_at ? " (head)" : " (tail)"));
					shown++;
				}
			}
			i += l;
		}
		if (g_dev) {
			const auto pm = g_dev->sorted_mappings();
			if (pm != nullptr) {
				const auto cr = c105_collect(src, len, *pm);
				std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   the buffer reaches %zu pieces (IB targets) beside its top level\n", cr.pieces.empty() ? static_cast<size_t>(0) : cr.pieces.size() - 1);
			}
		}
	}
	{
		const uint64_t n_w   = SoftCp::g_cw107_n.load();
		const uint64_t first = n_w > 1024 ? n_w - 1024 : 0;
		const uint64_t t_now = static_cast<uint64_t>(std::chrono::steady_clock::now().time_since_epoch().count());
		uint32_t       shown = 0;
		for (uint64_t k = n_w; k > first && shown < 12; k--) {
			const SoftCp::Cw107& e = SoftCp::g_cw107[(k - 1) & 1023u];
			if (e.addr < l0 || e.addr >= l0 + kLabelsBytes) continue;
			std::fprintf(stderr, "[bc5] exp 0448 (tag fc448):   label write %.3f ms ago: buffer %d <- 0x%" PRIx64 " by %.12s\n", static_cast<double>(t_now - e.t) / 1e6, static_cast<int>((e.addr - l0) / 8u), e.value, e.thr);
			shown++;
		}
	}
}
#endif
static void fh448_flips(const uint32_t* head, uint32_t n) {
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
