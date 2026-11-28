#!/usr/bin/env python3
# BC5 exp 0439 (tag fo439, 11-25 day, the top session's step 1: the noise frame inside the flip, F930 a, Q49). Applied
# after mkfl439.py. The catcher is compiled into the normal build only (lean: empty stubs).
#
# The flip of a DCC display buffer (dc439_flip, called first in SubmitEopFlip on the title's thread): drain() (the
# completion queues empty: every job pushed so far is done), one host-built GFX job decompresses the surface in place,
# drain() again, the surface is marked plain for the present. With BC5_DIRECT_FLIP_DEFER=1 the flip itself is a post
# behind the frame's jobs (VideoOutSubmitFlip), and bc5-flipdone clears the label once the presenter has copied it.
# fl439 showed every flip-label wait honoured in the caught noise frame, so this catcher looks inside the flip.
#   BC5_0439_FO_CATCH=1: for every flip a record (a ring of 256) of
#     - the jobs: completion items and fence items queued at the flip (before the drain); after the first drain and
#       after the decompress's drain whether the job queued last on every ring (GFX and the compute rings) had
#       finished (Device::wait_idle(0)); the device's submit count at the flip, after the first drain, after the
#       decompress's drain, at the post and after the copy (submits by other threads between the two drains run
#       beside the decompress);
#     - the keys the decompress read (0x00, 0xFF, picture data) and the keys not 0xFF after the decompress, at the post
#       and after the presenter's copy (a decompressed surface is all 0xFF; a key that is not was written compressed
#       after the decompress, or the decompress did not finish it);
#     - a sample hash of the surface (8,192 words) after the decompress, at the post and after the copy (a change: a
#       write to the buffer between the decompress and the copy);
#     - GFX jobs drawing into the buffer while its flip was pending (dc439's per-draw tracker; compute writes are not
#       seen by it);
#     - the violet count of the vt439 trigger.
#   A journal line every 10 s with the counts; at the trigger's 100+ (the fl439 dump), the ring's last 64 records are
#   written 8 flips later to <surface dump>.fo439.txt.
#   v3: the CB block each decompress was built from, and decompresses that changed no key (counted; their records written once).
#   v4 (diagnosis, BC5_0439_FO_RETRY=1 with the catcher): such a decompress is submitted once more, the same IB, and the keys
#   read again: a second run that works points at GPU state left from before the job, one that also fails at the surface or
#   the IB. Not a fix (no recovery as a fix): it hides the noise frame it measures.
#   v5: the surface hash after the flip's drain, before the decompress (h_pre); a journal line for each of the first 64
#   decompresses that changed no key, with whether the surface's data changed (h_pre against h_dc).
#   v6: the device's GPU mappings at the decompress: whether the sorted mapping list (Device::sorted_mappings, rebuilt only
#   when a mapping changes) is the same object after the flip's drain and after the decompress's drain, and whether the
#   surface's first and last data byte and its first key byte lie in a mapping at both points (bit 0 data start, 1 data end,
#   2 metadata). A decompress whose pages were remapped under it (an import merge on another thread) writes nowhere.
# Usage: python3 mkfo439.py <d2/new>
import os
import sys

p = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag fl439)' in s and '(tag fo439)' not in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static uint64_t                  g_flip_seq = 0;
} // namespace dc439
''', r'''static uint64_t                  g_flip_seq = 0;
} // namespace dc439

// exp 0439 (tag fo439): what ran out of order inside the flip (see mkfo439.py)
#ifndef BC5_LEAN
namespace fo439 {
struct Rec {
	uint64_t seq = 0;
	int      index = -1;
	uint64_t data = 0, meta = 0, meta_reg = 0; // meta: the CB's DCC_BASE when its block is known (else the registered metadata)
	uint32_t w = 0, h = 0;
	double   t_flip = 0, t_drain = -1, t_dc = -1, t_post = -1, t_copy = -1;
	uint32_t cq_items = 0, cq_fences = 0;
	uint64_t sub_flip = 0, sub_drain = 0, sub_dc = 0, sub_post = 0, sub_copy = 0;
	int      idle_drain = -1, idle_dc = -1;
	int64_t  k00 = -1, kff = -1, kcomp = -1, knf_dc = -1, knf_post = -1, knf_copy = -1;
	uint32_t blk[22] = {}; // fo439 v3: the CB block dc439 built the decompress from: c[0..14], base/cmask/fmask/dcc ext, attrib2/3, CB_DCC_CONTROL, mrt
	uint64_t draws = 0;
	int64_t  knf_retry = -1; // v4: keys not 0xFF after the diagnostic second run (-1: none)
	int64_t  c00 = -1, cff = -1, ccomp = -1; // the keys at the CB's DCC_BASE at the flip (k*: at the registered metadata, what dc439's plain test reads)
	uint64_t h_pre = 0, h_dc = 0, h_post = 0, h_copy = 0;
	const void* maps_pre = nullptr; // v6: the sorted mapping list after the flip's drain
	int      cov_pre = -1, cov_dc = -1, maps_changed = -1;
	int      violet = -1, dc = 0; // dc: 0 none, 1 plain (no pass), 2 decompressed, 3 failed
	uint32_t hits = 0;
};
static std::mutex            mu;
static Rec                   ring[256];
static uint64_t              n = 0, cur = 0, dump_at = 0;
static std::deque<uint64_t>  post_q[64], copy_q[64];
static uint64_t              last_seq[64] = {};
static std::string           dump_path;
static bool                  noeffect_dumped = false; // fo439 v3
static decltype(std::declval<bc5::direct::Device&>().sorted_mappings()) g_maps_keep; // v6
static uint64_t              c_flips = 0, c_notidle = 0, c_knf = 0, c_changed = 0, c_hits = 0, c_others = 0, c_plain_cbdata = 0, c_noeffect = 0, noeffect_first = 0, c_retry_ok = 0, c_retry_fail = 0, c_mapchg = 0;
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_FO_CATCH");
		const bool  o = e != nullptr && e[0] == '1' && e[1] == 0;
		if (o) std::fprintf(stderr, "[bc5] exp 0439 (tag fo439): BC5_0439_FO_CATCH=1 (the flip's order catcher)\n");
		return o;
	}();
	return v;
}
static Rec* rec(uint64_t q) { return q != 0 && ring[q % 256].seq == q ? &ring[q % 256] : nullptr; }
static uint64_t hash(uint64_t data, uint32_t w, uint32_t h) {
	if (data == 0 || w == 0 || h == 0) return 0;
	const uint64_t nq = static_cast<uint64_t>(w) * h / 2; // 8-byte words
	const auto*    m  = reinterpret_cast<const volatile uint64_t*>(data);
	uint64_t       x  = 1469598103934665603ull;
	for (uint64_t i = 0; i < 8192; i++) x = (x ^ m[nq * i / 8192]) * 1099511628211ull;
	return x | 1;
}
static int64_t nonff(uint64_t meta, uint32_t w, uint32_t h) {
	if (meta == 0) return -1;
	const uint64_t keys = static_cast<uint64_t>(w) * h * 4u / 256u;
	const auto*    k    = reinterpret_cast<const volatile uint8_t*>(meta);
	int64_t        c    = 0;
	for (uint64_t i = 0; i < keys; i++) c += k[i] != 0xFF;
	return c;
}
static uint64_t submits() { return g_dev ? g_dev->submits() : 0; }
// v6: which of the surface's three addresses lie in a GPU mapping (bit 0 data start, 1 data end, 2 metadata), and the list
template <class P> static int covered(const P& m, uint64_t data, uint64_t meta, uint32_t w, uint32_t h) { // P: the device's sorted mapping list (a MappingIndex: size(), operator[])
	if (!m) return -1;
	auto in = [&m](uint64_t a) {
		if (a == 0) return false;
		size_t lo = 0, hi = m->size(); // the first mapping whose va > a
		while (lo < hi) {
			const size_t mid = (lo + hi) / 2;
			if ((*m)[mid].va <= a) lo = mid + 1;
			else hi = mid;
		}
		if (lo == 0) return false;
		const auto& x = (*m)[lo - 1];
		return a >= x.va && a < x.va + x.size;
	};
	const uint64_t end = data + static_cast<uint64_t>(w) * h * 4u - 1u;
	return (in(data) ? 1 : 0) | (in(end) ? 2 : 0) | (in(meta) ? 4 : 0);
}
static int idle() { return g_dev ? (g_dev->wait_idle(0) ? 1 : 0) : -1; }
static void write_dump() { // under mu
	FILE* f = std::fopen(dump_path.c_str(), "w");
	if (f == nullptr) return;
	std::fprintf(f, "# fo439: the last 64 flips; flips %" PRIu64 ", not every ring idle after the drain %" PRIu64 ", keys left not 0xFF after a decompress %" PRIu64
	                ", buffer changed between the decompress and the copy %" PRIu64 ", GFX jobs drawing into a pending buffer %" PRIu64 ", flips with other submits beside the decompress %" PRIu64 "\n",
	             c_flips, c_notidle, c_knf, c_changed, c_hits, c_others);
	std::fprintf(f, "# seq idx t_flip cq_items cq_fences drain_ms idle_drain dc dc_ms idle_dc subs_flip_to_drain subs_beside_dc subs_dc_to_post subs_post_to_copy k00 kff kcomp knf_dc knf_post knf_copy "
	                "h_post_eq h_copy_eq post_ms copy_ms hits violet c00 cff ccomp meta_cb_minus_reg draws block[22] knf_retry h_pre_eq_dc maps_changed cov_pre cov_dc\n");
	const uint64_t first = n > 64 ? n - 64 : 0;
	for (uint64_t i = first; i < n; i++) {
		const Rec& r = ring[(i + 1) % 256];
		if (r.seq != i + 1) continue;
		auto ms = [&r](double t) { return t < 0 ? -1.0 : (t - r.t_flip) * 1e3; };
		std::fprintf(f, "%" PRIu64 " %d %.4f %u %u %.2f %d %d %.2f %d %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %d %d %.2f %.2f %u %d %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 " %" PRIu64,
		             r.seq, r.index, r.t_flip, r.cq_items, r.cq_fences, ms(r.t_drain), r.idle_drain, r.dc, ms(r.t_dc), r.idle_dc,
		             static_cast<int64_t>(r.sub_drain - r.sub_flip), r.sub_dc != 0 ? static_cast<int64_t>(r.sub_dc - r.sub_drain) - 1 : -1,
		             r.sub_post != 0 && r.sub_dc != 0 ? static_cast<int64_t>(r.sub_post - r.sub_dc) : -1, r.sub_copy != 0 && r.sub_post != 0 ? static_cast<int64_t>(r.sub_copy - r.sub_post) : -1,
		             r.k00, r.kff, r.kcomp, r.knf_dc, r.knf_post, r.knf_copy, r.h_dc == 0 || r.h_post == 0 ? -1 : (r.h_post == r.h_dc ? 1 : 0),
		             r.h_dc == 0 || r.h_copy == 0 ? -1 : (r.h_copy == r.h_dc ? 1 : 0), ms(r.t_post), ms(r.t_copy), r.hits, r.violet, r.c00, r.cff, r.ccomp,
		             r.meta != r.meta_reg ? static_cast<int64_t>(r.meta) - static_cast<int64_t>(r.meta_reg) : 0, r.draws);
		for (int k = 0; k < 22; k++) std::fprintf(f, " %08x", r.blk[k]);
		std::fprintf(f, " %" PRId64 " %d %d %d %d\n", r.knf_retry, r.h_pre == 0 || r.h_dc == 0 ? -1 : (r.h_pre == r.h_dc ? 1 : 0), r.maps_changed, r.cov_pre, r.cov_dc);
	}
	std::fclose(f);
	std::fprintf(stderr, "[bc5] exp 0439 (tag fo439): the flip records written to %s\n", dump_path.c_str());
}
} // namespace fo439
static uint64_t fo439_begin(int index) {
	if (!fo439::on() || index < 0 || index >= 64) return 0;
	const uint64_t sb = fo439::submits();
	std::lock_guard lk(fo439::mu);
	const uint64_t q = ++fo439::n;
	fo439::Rec&    r = fo439::ring[q % 256];
	r                = fo439::Rec();
	r.seq            = q;
	r.index          = index;
	r.t_flip         = timing_now();
	r.cq_items       = g_cq_items.load();
	r.cq_fences      = g_cq_fences.load();
	r.sub_flip       = sb;
	fo439::cur       = q;
	fo439::last_seq[index] = q;
	fo439::post_q[index].push_back(q);
	fo439::c_flips++;
	return q;
}
static void fo439_surface(uint64_t q, uint64_t data, uint64_t meta_reg, uint64_t meta_cb, uint32_t w, uint32_t h, const bc5::dc439::Block& b, uint64_t draws) {
	if (q == 0) return;
	const uint64_t meta = meta_cb != 0 ? meta_cb : meta_reg;
	int64_t        c00 = -1, cff = -1, cc = -1;
	if (meta_cb != 0) {
		const uint64_t keys = static_cast<uint64_t>(w) * h * 4u / 256u;
		const auto*    k    = reinterpret_cast<const volatile uint8_t*>(meta_cb);
		c00 = cff = cc = 0;
		for (uint64_t i = 0; i < keys; i++) {
			const uint8_t v = k[i];
			c00 += v == 0x00, cff += v == 0xFF, cc += !(v == 0x00 || v == 0xFF || v == 0x40 || v == 0x80 || v == 0xC0 || v == 0x20 || v == 0x10);
		}
	}
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(q)) {
		r->data = data, r->meta = meta, r->meta_reg = meta_reg, r->w = w, r->h = h, r->c00 = c00, r->cff = cff, r->ccomp = cc, r->draws = draws;
		for (int i = 0; i < 15; i++) r->blk[i] = b.c[static_cast<size_t>(i)];
		r->blk[15] = b.base_ext, r->blk[16] = b.cmask_ext, r->blk[17] = b.fmask_ext, r->blk[18] = b.dcc_ext, r->blk[19] = b.attrib2, r->blk[20] = b.attrib3;
		r->blk[21] = (b.cb_dcc_control_valid ? b.cb_dcc_control : 0xdeadu) ^ (b.mrt << 24u) ^ (b.valid ? 0u : 0x80000000u);
	}
}
static void fo439_keys(uint64_t q, uint64_t k00, uint64_t kff, uint64_t kcomp) {
	if (q == 0) return;
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(q)) r->k00 = static_cast<int64_t>(k00), r->kff = static_cast<int64_t>(kff), r->kcomp = static_cast<int64_t>(kcomp);
}
static void fo439_drained(uint64_t q) {
	if (q == 0) return;
	uint64_t hp = 0;
	{
		fo439::Rec r0;
		{
			std::lock_guard lk(fo439::mu);
			if (auto* r = fo439::rec(q)) r0 = *r;
		}
		hp = fo439::hash(r0.data, r0.w, r0.h);
		if (g_dev) {
			const auto m = g_dev->sorted_mappings();
			std::lock_guard lk(fo439::mu);
			if (auto* r = fo439::rec(q)) r->maps_pre = m.get(), r->cov_pre = fo439::covered(m, r0.data, r0.meta, r0.w, r0.h);
			fo439::g_maps_keep = m; // keeps the object alive, so a changed list is a different object
		}
	}
	const int      id = fo439::idle();
	const uint64_t sb = fo439::submits();
	const double   t  = timing_now();
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(q)) {
		r->t_drain = t, r->idle_drain = id, r->sub_drain = sb, r->h_pre = hp;
		if (id == 0) fo439::c_notidle++;
	}
}
static void fo439_dc(uint64_t q, int dc) {
	if (q == 0) return;
	fo439::Rec r0;
	{
		std::lock_guard lk(fo439::mu);
		if (auto* r = fo439::rec(q)) r0 = *r;
		else return;
	}
	const int      id = dc == 1 ? -1 : fo439::idle();
	const uint64_t sb = fo439::submits();
	decltype(fo439::g_maps_keep) m6;
	if (g_dev && dc != 1) m6 = g_dev->sorted_mappings(); // v6
	const int      cov6 = m6 ? fo439::covered(m6, r0.data, r0.meta, r0.w, r0.h) : -1;
	const int64_t  kn = fo439::nonff(r0.meta, r0.w, r0.h);
	const uint64_t hh = fo439::hash(r0.data, r0.w, r0.h);
	const double   t  = timing_now();
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(q)) {
		r->dc = dc, r->t_dc = t, r->idle_dc = id, r->sub_dc = sb, r->knf_dc = kn, r->h_dc = hh;
		if (m6) r->cov_dc = cov6, r->maps_changed = r->maps_pre == nullptr ? -1 : (m6.get() != r->maps_pre ? 1 : 0);
		if (m6 && r->maps_changed == 1) fo439::c_mapchg++;
		if (dc == 2 && r->c00 >= 0 && kn > r->c00 + 1024) { // exp 0439 (tag fo439 v3): the decompress left the keys as they were
			fo439::c_noeffect++;
			if (fo439::c_noeffect <= 64)
				journal("fo439: flip %" PRIu64 " (buffer %d): the decompress changed no key (%" PRId64 " not 0xFF, %" PRId64 " picture-data keys at the flip); the surface's data %s; the GPU mapping list %s during the job, coverage %d before / %d after (bit 0 data start, 1 data end, 2 keys)\n", q, r->index, kn, r->ccomp,
				        r->h_pre == 0 ? "not sampled" : (r->h_pre == hh ? "UNCHANGED too" : "changed"), r->maps_changed == 1 ? "CHANGED" : (r->maps_changed == 0 ? "unchanged" : "unknown"), r->cov_pre, r->cov_dc);
			if (fo439::noeffect_first == 0) fo439::noeffect_first = q;
		}
		if (dc == 1 && r->ccomp > 0) fo439::c_plain_cbdata++; // presented as plain while the CB's own keys hold picture data
		if (dc == 2 && kn > 0) fo439::c_knf++;
		if (dc == 2 && r->sub_drain != 0 && sb > r->sub_drain + 1) fo439::c_others++;
	}
}
static bool fo439_retry_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0439_FO_RETRY");
		const bool  o = e != nullptr && e[0] == '1' && e[1] == 0;
		if (o) std::fprintf(stderr, "[bc5] exp 0439 (tag fo439 v4): BC5_0439_FO_RETRY=1 (a decompress that changed no key runs once more, diagnosis)\n");
		return o;
	}();
	return v;
}
static bool fo439_noeffect(uint64_t q) { // v4: the record's decompress left the keys as they were
	if (q == 0 || !fo439_retry_on()) return false;
	std::lock_guard lk(fo439::mu);
	const auto* r = fo439::rec(q);
	return r != nullptr && r->dc == 2 && r->c00 >= 0 && r->knf_dc > r->c00 + 1024;
}
static void fo439_retried(uint64_t q, bool ok) {
	fo439::Rec r0;
	{
		std::lock_guard lk(fo439::mu);
		if (auto* r = fo439::rec(q)) r0 = *r;
		else return;
	}
	const int64_t kn = fo439::nonff(r0.meta, r0.w, r0.h);
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(q)) {
		r->knf_retry = ok ? kn : -2;
		if (ok && kn <= r->c00 + 1024) fo439::c_retry_ok++;
		else fo439::c_retry_fail++;
	}
	journal("fo439: flip %" PRIu64 ": the decompress changed no key (%" PRId64 " not 0xFF); a second run %s, %" PRId64 " not 0xFF after it\n", q, r0.knf_dc, ok ? "completed" : "FAILED", kn);
}
static void fo439_violet(int v) {
	if (!fo439::on()) return;
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(fo439::cur)) r->violet = v;
}
static void fo439_arm(const char* path) {
	if (!fo439::on()) return;
	std::lock_guard lk(fo439::mu);
	if (fo439::dump_at != 0) return;
	fo439::dump_path = std::string(path) + ".fo439.txt";
	fo439::dump_at   = fo439::cur + 8;
}
static void fo439_hit(int index) { // under dc439::g_mu: a GFX job draws into the surface of flip index `index`
	if (!fo439::on() || index < 0 || index >= 64 || Bc5Gc::g_flip_pending[index].load() <= 0) return;
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(fo439::last_seq[index])) r->hits++;
	fo439::c_hits++;
}
static void fo439_post(int index) { // the deferred flip's post, before VideoOutSubmitFlip
	if (!fo439::on() || index < 0 || index >= 64) return;
	fo439::Rec r0;
	uint64_t   q = 0;
	{
		std::lock_guard lk(fo439::mu);
		if (fo439::post_q[index].empty()) return;
		q = fo439::post_q[index].front();
		fo439::post_q[index].pop_front();
		fo439::copy_q[index].push_back(q);
		if (auto* r = fo439::rec(q)) r0 = *r;
		else return;
	}
	const uint64_t sb = fo439::submits();
	const int64_t  kn = r0.dc >= 1 ? fo439::nonff(r0.meta, r0.w, r0.h) : -1;
	const uint64_t hh = r0.dc >= 1 ? fo439::hash(r0.data, r0.w, r0.h) : 0;
	const double   t  = timing_now();
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(q)) r->t_post = t, r->sub_post = sb, r->knf_post = kn, r->h_post = hh;
}
static void fo439_copied(int index) { // bc5-flipdone: the presenter has copied the buffer; its label not yet cleared
	if (!fo439::on() || index < 0 || index >= 64) return;
	fo439::Rec r0;
	uint64_t   q = 0;
	{
		std::lock_guard lk(fo439::mu);
		if (fo439::copy_q[index].empty()) return;
		q = fo439::copy_q[index].front();
		fo439::copy_q[index].pop_front();
		if (auto* r = fo439::rec(q)) r0 = *r;
		else return;
	}
	const uint64_t sb = fo439::submits();
	const int64_t  kn = r0.dc >= 1 ? fo439::nonff(r0.meta, r0.w, r0.h) : -1;
	const uint64_t hh = r0.dc >= 1 ? fo439::hash(r0.data, r0.w, r0.h) : 0;
	const double   t  = timing_now();
	std::lock_guard lk(fo439::mu);
	if (auto* r = fo439::rec(q)) {
		r->t_copy = t, r->sub_copy = sb, r->knf_copy = kn, r->h_copy = hh;
		if (r->h_dc != 0 && (r->h_post != r->h_dc || hh != r->h_dc)) fo439::c_changed++;
	}
	static double last = 0;
	if (t - last >= 10.0) {
		last = t;
		journal("fo439: t %.0f s: flips %" PRIu64 ", not every ring idle after the flip's drain %" PRIu64 ", keys left not 0xFF after a decompress %" PRIu64
		        ", buffer changed between the decompress and the copy %" PRIu64 ", GFX jobs drawing into a pending buffer %" PRIu64 ", flips with other submits beside the decompress %" PRIu64 ", flips taken as plain while the CB's keys hold picture data %" PRIu64 ", decompresses that left the keys compressed %" PRIu64 " (first at flip %" PRIu64 "), a second run fixed %" PRIu64 ", did not %" PRIu64 ", decompresses with the GPU mapping list changed during the job %" PRIu64 "\n",
		        t, fo439::c_flips, fo439::c_notidle, fo439::c_knf, fo439::c_changed, fo439::c_hits, fo439::c_others, fo439::c_plain_cbdata, fo439::c_noeffect, fo439::noeffect_first, fo439::c_retry_ok, fo439::c_retry_fail, fo439::c_mapchg);
	}
	if (fo439::noeffect_first != 0 && !fo439::noeffect_dumped && fo439::dump_at == 0 && fo439::dump_path.empty() && srb439::dir() != nullptr) { // fo439 v3
		fo439::noeffect_dumped = true;
		fo439::dump_path = std::string(srb439::dir()) + "/fo439-noeffect-" + std::to_string(fo439::noeffect_first) + ".txt";
		fo439::dump_at   = fo439::noeffect_first + 8;
	}
	if (fo439::dump_at != 0 && q >= fo439::dump_at && !fo439::dump_path.empty()) {
		fo439::write_dump();
		fo439::dump_path.clear();
		fo439::dump_at = 0;
	}
}
#else
static uint64_t fo439_begin(int) { return 0; }
static void     fo439_surface(uint64_t, uint64_t, uint64_t, uint64_t, uint32_t, uint32_t, const bc5::dc439::Block&, uint64_t) {}
static void     fo439_keys(uint64_t, uint64_t, uint64_t, uint64_t) {}
static void     fo439_drained(uint64_t) {}
static void     fo439_dc(uint64_t, int) {}
static void     fo439_hit(int) {}
static void     fo439_post(int) {}
static void     fo439_copied(int) {}
static void     fo439_violet(int) {}
static bool     fo439_noeffect(uint64_t) { return false; }
static void     fo439_retried(uint64_t, bool) {}
static void     fo439_arm(const char*) {}
#endif
''')

rep('''			s.block = hits[k].block;
			s.draws += hits[k].draws;
''', '''			s.block = hits[k].block;
			s.draws += hits[k].draws;
			fo439_hit(s.index); // exp 0439 (tag fo439)
''')
rep('''			if (v > vt_max) vt_max = v;
''', '''			if (v > vt_max) vt_max = v;
			fo439_violet(v); // exp 0439 (tag fo439)
''')
rep('''					fl439_dump(fwp.c_str());
''', '''					fl439_dump(fwp.c_str());
					fo439_arm(path); // exp 0439 (tag fo439): the flip records, 8 flips later
''')
rep('''static void dc439_flip(int index) {
	sr439b_flip(); // exp 0439 (tag sr439b)
''', '''static void dc439_flip(int index) {
	const uint64_t fo_seq = fo439_begin(index); // exp 0439 (tag fo439)
	sr439b_flip(); // exp 0439 (tag sr439b)
''')
rep('''		s            = *it;
	}
''', '''		s            = *it;
	}
	fo439_surface(fo_seq, s.data, s.meta, s.block.valid && s.block.dcc_enable() && s.block.base() == s.data ? s.block.dcc_base() : 0, s.w, s.h, s.block, s.draws); // exp 0439 (tag fo439)
''')
rep('''		bool plain = nff == keys;
''', '''		bool plain = nff == keys;
		fo439_keys(fo_seq, n00, nff, ncomp); // exp 0439 (tag fo439)
''')
rep('''		if (plain) {
			std::lock_guard lk(dc439::g_mu);
''', '''		if (plain) {
			fo439_dc(fo_seq, 1); // exp 0439 (tag fo439)
			std::lock_guard lk(dc439::g_mu);
''')
rep('''	drain(); // the frame's jobs on every ring are done: the surface holds the title's last write
''', '''	drain(); // the frame's jobs on every ring are done: the surface holds the title's last write
	fo439_drained(fo_seq); // exp 0439 (tag fo439)
''')
rep('''	const bool ok = g_dev && !g_dev->wedged() && g_ok.load() > ok_before;
''', '''	const bool ok = g_dev && !g_dev->wedged() && g_ok.load() > ok_before;
	fo439_dc(fo_seq, ok ? 2 : 3); // exp 0439 (tag fo439)
	if (ok && fo439_noeffect(fo_seq)) { // exp 0439 (tag fo439 v4, diagnosis): the same IB once more
		const uint64_t ok2_before = g_ok.load();
		submit_now(ib.data(), static_cast<uint32_t>(ib.size()), "dc439", bc5::direct::kGfxRing, nullptr);
		drain();
		fo439_retried(fo_seq, g_dev && !g_dev->wedged() && g_ok.load() > ok2_before);
	}
''')
rep('''static void dc439_flip(int) {}
''', '''static void dc439_flip(int) {}
static void fo439_post(int) {}   // exp 0439 (tag fo439)
static void fo439_copied(int) {} // exp 0439 (tag fo439)
''')
rep('''			VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
''', '''			Bc5Gc::Direct::fo439_post(index); // exp 0439 (tag fo439)
			VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
''')
rep('''							VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);
							Bc5Gc::g_labels[it.second] = 0;
''', '''							VideoOut::Bc5VideoOutWaitFlipCopied(it.first, it.second);
							Bc5Gc::Direct::fo439_copied(it.second); // exp 0439 (tag fo439)
							Bc5Gc::g_labels[it.second] = 0;
''')
if crlf:
    s = s.replace('\n', '\r\n')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkfo439: patched', p)
