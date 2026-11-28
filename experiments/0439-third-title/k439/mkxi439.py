#!/usr/bin/env python3
# BC5 exp 0439 (tag xi439, 11-25 night, the top session's order after the the first title reading): xh439's invariant, counted.
# With xh439 on, the first title's normal pair showed 420 "flip label ... still set at the wait: cleared" with no flip pending
# (the label set again after its flip had completed and cleared it), the third title's xh439 rides 1,235-1,563 each in
# the window where xh439 cuts (controls: 0). The invariant the form needs:
#   (I1) at the moment a flip is queued (dc439_flip, before SubmitEopFlip's post), no held or queued part of any dcb
#        submitted before that flip call remains unsubmitted;
#   (I2) the GPU order of parts equals the title's submit order;
# and its consequence: (I3) no flip-label write lands after its flip's clear.
# Counted (normal build only; nothing changes behaviour):
#   - held at a flip's queueing (I1, must be 0);
#   - parts submitted after a later flip was queued (I1/I2, must be 0): each held item carries the flip count at its
#     dcb's submit (fseq);
#   - labels set with no flip pending at the title's wait (I3, must be 0): the "still set at the wait: cleared" branch
#     with g_flip_pending == 0; counted with xh439 on or off (the control's figure);
#   - parts submitted on another thread than their dcb's (g_xh_held is one deque for every thread on_game_thread()
#     admits, t_cq == 0, with no lock), entries while another thread is inside xh439, the distinct threads that submit
#     dcbs and that flip.
# A ring of the last 64 xh439 events (t, thread, kind, dwords, the flip label a part writes): h = a cut's head, w = a
# whole dcb (no cut), t = a held part sent by xh_flush(false), b = by the flip's xh_flush(true), q = a flip queued
# (buffer), p = its post ran (the GPU done), d = the presenter's copy done (the label cleared next), c = a label set with
# no flip pending (buffer). Journalled at the first 8 'c' events and the first 8 parts after a later flip.
# Usage: python3 mkxi439.py <d2/new>   (after mkxh439.py, mkwl439.py and mkxc439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag xi439)' not in s and '(tag xh439)' in s and '(tag wl439)' in s and '(tag xc439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


CODE = r'''// ---- exp 0439 (tag xi439): xh439's invariant, counted (see mkxi439.py) ----
#ifndef BC5_LEAN
struct XiEv {
	double   t   = 0;
	uint32_t tid = 0;
	char     k   = 0;
	int      idx = -1; // the flip buffer, or the flip label the part writes (-1 none)
	uint32_t n   = 0;  // the part's dwords
};
static std::mutex         g_xi_mu;
static XiEv               g_xi_ring[64];
static uint64_t           g_xi_pos = 0;
static uint64_t           g_xi_held_at_q = 0, g_xi_after_later = 0, g_xi_set_nopend = 0, g_xi_cross = 0, g_xi_conc = 0, g_xi_qs = 0, g_xi_said = 0;
static std::atomic<uint64_t> g_xi_post_seq {0};
static std::atomic<int>   g_xi_in {0};
static uint64_t           g_xi_dcb_tids[8] = {}, g_xi_flip_tids[8] = {};
static thread_local char     t_xi_kind  = 'w';
static thread_local uint64_t t_xi_fseq  = 0;
static thread_local uint64_t t_xi_owner = 0;
static uint64_t xi_tid() { return static_cast<uint64_t>(std::hash<std::thread::id> {}(std::this_thread::get_id())) | 1u; }
static void xi_tid_note(uint64_t* set) {
	const uint64_t me = xi_tid();
	for (int i = 0; i < 8; i++) {
		if (set[i] == me) return;
		if (set[i] == 0) { set[i] = me; return; }
	}
}
static int xi_tid_count(const uint64_t* set) {
	int k = 0;
	for (int i = 0; i < 8; i++) k += set[i] != 0 ? 1 : 0;
	return k;
}
static void xi_push(char k, int idx, uint32_t n) { // under g_xi_mu
	XiEv& e = g_xi_ring[g_xi_pos++ & 63u];
	e.t = timing_now(), e.tid = static_cast<uint32_t>(xi_tid() & 0xffffu), e.k = k, e.idx = idx, e.n = n;
}
static void xi_dump(const char* why) { // under g_xi_mu
	journal("xi439: %s: the last xh439 events (t s, thread, kind h/w/t/b part, q queued, p posted, d copied, c set with no flip pending; buffer or label written):\n", why);
	const uint64_t from = g_xi_pos > 64 ? g_xi_pos - 64 : 0;
	std::string    line;
	for (uint64_t i = from; i < g_xi_pos; i++) {
		const XiEv& e = g_xi_ring[i & 63u];
		char        b[64];
		std::snprintf(b, sizeof(b), " %.4f %04x %c%d/%u", e.t, e.tid, e.k, e.idx, e.n);
		line += b;
		if (line.size() > 400) { journal("xi439:%s\n", line.c_str()); line.clear(); }
	}
	if (!line.empty()) journal("xi439:%s\n", line.c_str());
}
// the flip label a part writes at its top level (RELEASE_MEM or WRITE_DATA to memory), -1: none
static int xi_label_write(const uint32_t* src, uint32_t n) {
	const uint64_t l0 = reinterpret_cast<uint64_t>(g_labels);
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = src[i], type = h >> 30u;
		uint32_t       l = 1;
		if (type == 3 || type == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; l = c == 0x3fffu ? 1 : c + 2; }
		if (i + l > n) break;
		const uint32_t op = (h >> 8u) & 0xffu;
		uint64_t       a  = 0;
		if (type == 3 && op == 0x49 && l >= 6) a = (src[i + 3] & ~3u) | (static_cast<uint64_t>(src[i + 4]) << 32u);
		else if (type == 3 && op == 0x37 && l >= 4 && (((src[i + 1] >> 8u) & 0xfu) == 2 || ((src[i + 1] >> 8u) & 0xfu) == 5))
			a = (src[i + 2] & ~3u) | (static_cast<uint64_t>(src[i + 3]) << 32u);
		if (a >= l0 && a < l0 + kLabelsBytes) return static_cast<int>((a - l0) / sizeof(uint64_t));
		i += l;
	}
	return -1;
}
// a part goes to the GPU (xh_submit_part)
static void xi_part(const uint32_t* b, uint32_t n) {
	const int lab = xi_label_write(b, n);
	std::lock_guard lk(g_xi_mu);
	xi_push(t_xi_kind, lab, n);
	if (t_xi_owner != 0 && t_xi_owner != xi_tid()) g_xi_cross++;
	if (t_xi_kind != 'h' && t_xi_kind != 'w' && t_xi_fseq < g_xi_post_seq.load()) {
		g_xi_after_later++;
		if (g_xi_said < 8) {
			g_xi_said++;
			xi_dump("a part submitted after a later flip was queued");
		}
	}
}
static void xi_flip_queued(int index) { // dc439_flip, after its flush and before SubmitEopFlip's post
	std::lock_guard lk(g_xi_mu);
	xi_tid_note(g_xi_flip_tids);
	if (!g_xh_held.empty()) g_xi_held_at_q++;
	g_xi_post_seq++;
	g_xi_qs++;
	xi_push('q', index, 0);
}
static void xi_flip_event(char k, int index) { // 'p' the post ran, 'd' the presenter's copy is done
	if (!xh_on()) return;
	std::lock_guard lk(g_xi_mu);
	xi_push(k, index, 0);
}
struct XiInside { // xh_dcb or the flip's flush on this thread; a second thread inside meanwhile is counted
	XiInside() {
		if (g_xi_in.fetch_add(1) > 0) {
			std::lock_guard lk(g_xi_mu);
			g_xi_conc++;
		}
	}
	~XiInside() { g_xi_in.fetch_sub(1); }
};
static void xi_report() {
	std::lock_guard lk(g_xi_mu);
	journal("xi439: flips queued %" PRIu64 "; held at a flip's queueing %" PRIu64 " (must be 0); parts submitted after a later flip was queued %" PRIu64
	        " (must be 0); labels set with no flip pending at the wait %" PRIu64 " (must be 0); parts submitted on another thread than their dcb's %" PRIu64
	        "; entries while another thread was inside %" PRIu64 "; threads submitting dcbs %d, flipping %d\n",
	        g_xi_qs, g_xi_held_at_q, g_xi_after_later, g_xi_set_nopend, g_xi_cross, g_xi_conc, xi_tid_count(g_xi_dcb_tids), xi_tid_count(g_xi_flip_tids));
}
static void xi_cleared(uint64_t label) { // the title's wait found its flip label still set (exp 0069's branch)
	const uint64_t l0 = reinterpret_cast<uint64_t>(g_labels);
	const int      idx = static_cast<int>((label - l0) / sizeof(uint64_t));
	if (idx < 0 || idx >= 64 || g_flip_pending[idx].load() != 0) return;
	std::lock_guard lk(g_xi_mu);
	g_xi_set_nopend++;
	xi_push('c', idx, 0);
	if (g_xi_set_nopend <= 8) xi_dump("a flip label set with no flip pending");
}
#endif
'''

# the code, before xh_report (after g_xh, g_xh_held and xh_on)
rep("static void xh_report(bool force = false) {\n", CODE + "static void xh_report(bool force = false) {\n")
# its report beside xh439's
rep("g_xh.calls_kept[2], g_xh.cut_in_call_dcbs);\n", "g_xh.calls_kept[2], g_xh.cut_in_call_dcbs);\n\txi_report(); // exp 0439 (tag xi439)\n")
# forward declaration for the wait branch (earlier in the file)
rep("static void wl_note(int queue, const uint32_t* ib, uint32_t n);               // exp 0439 (tag wl439), after the job record\n",
    "static void wl_note(int queue, const uint32_t* ib, uint32_t n);               // exp 0439 (tag wl439), after the job record\n"
    "static void xi_cleared(uint64_t label);                                       // exp 0439 (tag xi439), with xh439's code (normal build)\n")
# the wait branch: a label set with no flip pending
rep('journal("flip label 0x%" PRIx64 " still set at the wait: cleared\\n", label);\n',
    'journal("flip label 0x%" PRIx64 " still set at the wait: cleared\\n", label);\n'
    '#ifndef BC5_LEAN\n\t\t\t\t\t\t\txi_cleared(label); // exp 0439 (tag xi439): a label set with no flip pending is counted\n#endif\n')
# the item: its flip count and thread
rep("\tint64_t               f_arg = 0;\n};\n", "\tint64_t               f_arg = 0;\n\tuint64_t              fseq = 0, owner = 0; // exp 0439 (tag xi439): flips queued before its dcb's submit; its thread\n};\n")
rep("\t\tit.t0     = SoftCp::now_ns();\n\t\tit.behind = true;\n",
    "\t\tit.t0     = SoftCp::now_ns();\n\t\tit.behind = true;\n#ifndef BC5_LEAN\n\t\tit.fseq = g_xi_post_seq.load(), it.owner = xi_tid(); // exp 0439 (tag xi439)\n#endif\n")
rep("\tit.t0   = SoftCp::now_ns();\n\tit.cuts = 1;\n",
    "\tit.t0   = SoftCp::now_ns();\n\tit.cuts = 1;\n#ifndef BC5_LEAN\n\tit.fseq = g_xi_post_seq.load(), it.owner = xi_tid(); // exp 0439 (tag xi439)\n#endif\n")
# the part's kind before each submit
rep("\txh_submit_part(ib, num_dwords, false); // guest memory, as without the switch\n",
    "#ifndef BC5_LEAN\n\tt_xi_kind = 'w', t_xi_fseq = g_xi_post_seq.load(), t_xi_owner = 0; // exp 0439 (tag xi439)\n#endif\n"
    "\txh_submit_part(ib, num_dwords, false); // guest memory, as without the switch\n")
rep("\txh_submit_part(b, static_cast<uint32_t>(c)); // the head\n",
    "#ifndef BC5_LEAN\n\tt_xi_kind = 'h', t_xi_fseq = g_xi_post_seq.load(), t_xi_owner = 0; // exp 0439 (tag xi439)\n#endif\n"
    "\txh_submit_part(b, static_cast<uint32_t>(c)); // the head\n")
rep("\t\tXhItem& it = g_xh_held.front();\n\t\tconst uint32_t n = static_cast<uint32_t>(it.buf.size());\n",
    "\t\tXhItem& it = g_xh_held.front();\n\t\tconst uint32_t n = static_cast<uint32_t>(it.buf.size());\n"
    "#ifndef BC5_LEAN\n\t\tt_xi_kind = block ? 'b' : 't', t_xi_fseq = it.fseq, t_xi_owner = it.owner; // exp 0439 (tag xi439)\n#endif\n")
rep("\tpiece_check(b, n, \"dcb\");\n\tsubmit_split(b, n, \"dcb\");\n\tchain_flush(1);",
    "#ifndef BC5_LEAN\n\txi_part(b, n); // exp 0439 (tag xi439)\n#endif\n\tpiece_check(b, n, \"dcb\");\n\tsubmit_split(b, n, \"dcb\");\n\tchain_flush(1);")
# entries: xh_dcb and the flip's flush
rep("static void xh_dcb(const uint32_t* ib, uint32_t num_dwords) {\n#ifndef BC5_LEAN\n\tg_xh.dcbs++;\n#endif\n",
    "static void xh_dcb(const uint32_t* ib, uint32_t num_dwords) {\n#ifndef BC5_LEAN\n\tg_xh.dcbs++;\n\tconst XiInside xi_in; // exp 0439 (tag xi439)\n"
    "\t{\n\t\tstd::lock_guard lk(g_xi_mu);\n\t\txi_tid_note(g_xi_dcb_tids);\n\t}\n#endif\n")
rep("\tif (xh_on() && !g_xh_held.empty()) { // exp 0439 (tag xh439): the held dcb parts before the flip, in order\n\t\tconst ChainInSubmit in_submit(chain_cross());\n\t\txh_flush(true);\n\t}\n",
    "\tif (xh_on() && !g_xh_held.empty()) { // exp 0439 (tag xh439): the held dcb parts before the flip, in order\n"
    "#ifndef BC5_LEAN\n\t\tconst XiInside xi_in; // exp 0439 (tag xi439)\n#endif\n"
    "\t\tconst ChainInSubmit in_submit(chain_cross());\n\t\txh_flush(true);\n\t}\n"
    "#ifndef BC5_LEAN\n\tif (xh_on()) xi_flip_queued(index); // exp 0439 (tag xi439): I1 at the flip's queueing\n#endif\n")
# the post ran / the copy is done
rep("static void fo439_post(int index) { // the deferred flip's post, before VideoOutSubmitFlip\n",
    "static void fo439_post(int index) { // the deferred flip's post, before VideoOutSubmitFlip\n#ifndef BC5_LEAN\n\txi_flip_event('p', index); // exp 0439 (tag xi439)\n#endif\n")
rep("static void fo439_copied(int index) { // bc5-flipdone: the presenter has copied the buffer; its label not yet cleared\n",
    "static void fo439_copied(int index) { // bc5-flipdone: the presenter has copied the buffer; its label not yet cleared\n#ifndef BC5_LEAN\n\txi_flip_event('d', index); // exp 0439 (tag xi439)\n#endif\n")
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkxi439: patched', U)
