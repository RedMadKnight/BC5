#!/usr/bin/env python3
# BC5 exp 0448 (tag bt448): a count of the shader type (bit 1 of the packet header) of SET_BASE index 1 against the
# type of the indirect draws and dispatches that use it. It reads only; it changes no packet and no stream.
# Why (kit/STALL-CATCHER-PLAN.md, "The full prefix and the base registers"): the tracker stores a SET_BASE by its
# base index alone and the prefix writes it back as a graphics-type packet; a title that keeps one base 1 per
# shader type (F417) would then get the compute value in the graphics base. No count says whether that case occurs.
# The census, normal build only, BC5_0448_BASETYPE=1 (off unless exactly "1"), in the walk that feeds the shared
# tracker (the title's buffers before the host edits them, nested buffers followed as far as they are readable).
# Once a second a line "[bt448] sum":
#   - drawing-queue buffers walked; those entered while the stream's last SET_BASE 1 was compute-type (what the
#     prefix would write back as graphics-type); those holding a packet without a SET_BASE 1 of its own type earlier
#     in the buffer while the buffer was entered behind a base of the OTHER type (the mixed case);
#   - SET_BASE 1 packets of each type;
#   - for indirect dispatches (DISPATCH_INDIRECT) and indirect draws (DRAW_INDIRECT, DRAW_INDEX_INDIRECT and their
#     MULTI forms; opcodes as Mesa's sid.h names them), per packet type: where the last SET_BASE 1 before the packet
#     was (none / this buffer / an earlier buffer) and which type it had; how often the packet directly in front
#     (NOPs skipped) was a SET_BASE 1, per type; packets with no SET_BASE 1 of their own type earlier in the buffer,
#     and of those the mixed ones.
# Usage: python3 mkbt448.py <dir with bc5LleAgc.cpp, the census patchers, mkcb448.py, mkui448.py, mkfw448.py applied>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkbt448.py <dir>'
D = sys.argv[1]
name = 'bc5LleAgc.cpp'
raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
assert 'bt448' not in raw, name + ': already applied'
assert 'fw448' in raw, name + ': mkfw448.py is not applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))

CORE = r'''#ifndef BC5_LEAN
// exp 0448 (tag bt448): the shader type of SET_BASE index 1 against the type of the indirect packets that use it
// (mkbt448.py). BC5_0448_BASETYPE=1, off unless "1". A count only: no packet is changed.
struct Bt448 {
	int      last1    = -1;    // type of the stream's last SET_BASE 1 (-1: none yet)
	bool     last_own = false; // that packet was in the buffer being walked
	int      entry    = -1;    // last1 when the buffer was entered
	bool     own[2]   = {false, false}; // the buffer has written a SET_BASE 1 of that type
	int      front    = -1;    // type of the SET_BASE 1 that is the packet directly in front (-1: another packet)
	bool     mixed    = false; // the buffer held a mixed packet
	uint32_t budget   = 0;     // nested buffers still followed in this buffer
	uint64_t bufs = 0, bufs_entry1 = 0, bufs_mixed = 0, base1[2] = {0, 0};
	uint64_t n[2][2][5]     = {}; // [dispatch, draw][packet type][none, this buffer t0, this buffer t1, earlier t0, earlier t1]
	uint64_t fr[2][2][2]    = {}; // [dispatch, draw][packet type][type of the SET_BASE 1 directly in front]
	uint64_t unb[2][2]      = {}; // no SET_BASE 1 of the packet's own type earlier in the buffer
	uint64_t unb_mixed[2][2] = {}; // of those: the buffer was entered behind a base of the other type
};
static void bt448_level(Bt448& c, const uint32_t* ib, uint32_t num, const bc5::full_state::Tracker::Reader& read, int depth, bool dcb) {
	for (uint32_t i = 0; i < num;) {
		const uint32_t h = ib[i], type = h >> 30u, cnt = (h >> 16u) & 0x3fffu;
		uint32_t       len = 1;
		if (type == 3 || type == 0) len = cnt == 0x3fffu ? 1 : cnt + 2;
		if (i + len > num) break;
		if (type != 3 || cnt == 0x3fffu) { i += len; continue; }
		const uint32_t op = (h >> 8u) & 0xffu;
		const int      ty = static_cast<int>((h >> 1u) & 1u); // the shader type: 0 graphics, 1 compute (Mesa sid.h PKT3_SHADER_TYPE_S)
		if (op == 0x10) { i += len; continue; }               // NOP
		if (op == 0x11 && len >= 2 && (ib[i + 1] & 0xfu) == 1) { // SET_BASE, base index 1
			c.last1 = ty; c.last_own = true; c.own[ty] = true; c.front = ty; c.base1[ty]++;
			i += len;
			continue;
		}
		const int cls = op == 0x16 ? 0 : (op == 0x24 || op == 0x25 || op == 0x2c || op == 0x38) ? 1 : -1;
		if (cls >= 0 && dcb) {
			c.n[cls][ty][c.last1 < 0 ? 0 : (c.last_own ? 1 : 3) + c.last1]++;
			if (c.front >= 0) c.fr[cls][ty][c.front]++;
			if (!c.own[ty]) {
				c.unb[cls][ty]++;
				if (c.entry >= 0 && c.entry != ty) { c.unb_mixed[cls][ty]++; c.mixed = true; }
			}
		}
		if (op == 0x3f && len >= 4 && depth < 4 && c.budget > 0) { // INDIRECT_BUFFER: address lo, hi, size in bits 19:0
			const uint32_t  nn = ib[i + 3] & 0xfffffu;
			const uint64_t  a  = static_cast<uint64_t>(ib[i + 1]) | (static_cast<uint64_t>(ib[i + 2] & 0xffffu) << 32u);
			const uint32_t* t  = nn != 0 && read ? read(a, nn * 4ull) : nullptr;
			if (t != nullptr) {
				c.budget--;
				bt448_level(c, t, nn, read, depth + 1, dcb);
			}
		}
		c.front = -1;
		i += len;
	}
}
// Called with the shared tracker's mutex held, once a buffer, before the tracker reads it.
static void bt448_note(const uint32_t* ib, uint32_t num, const bc5::full_state::Tracker::Reader& read, bool dcb) {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0448_BASETYPE");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	if (!on) return;
	static Bt448   c;
	static int64_t last_sum = 0;
	c.last_own = false; c.entry = c.last1; c.own[0] = c.own[1] = false; c.front = -1; c.mixed = false; c.budget = 64;
	if (dcb) {
		c.bufs++;
		if (c.entry == 1) c.bufs_entry1++;
	}
	bt448_level(c, ib, num, read, 0, dcb);
	if (dcb && c.mixed) c.bufs_mixed++;
	const double  now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
	const int64_t sec = static_cast<int64_t>(now);
	if (sec <= last_sum) return;
	last_sum = sec;
	char   line[2400];
	size_t at = 0;
	const auto add = [&](const char* f, auto... v) {
		if (at < sizeof(line)) at += static_cast<size_t>(std::max(0, std::snprintf(line + at, sizeof(line) - at, f, v...)));
		if (at > sizeof(line) - 1) at = sizeof(line) - 1;
	};
	add("[bt448] sum: t=%.3f drawing buffers %" PRIu64 ", entered behind a compute-type SET_BASE 1 %" PRIu64 ", holding a mixed packet %" PRIu64 "; SET_BASE 1 graphics-type %" PRIu64 " compute-type %" PRIu64,
	    now, c.bufs, c.bufs_entry1, c.bufs_mixed, c.base1[0], c.base1[1]);
	for (int cls = 0; cls < 2; cls++)
		for (int ty = 0; ty < 2; ty++)
			add("; %s %s-type: last base none %" PRIu64 " here-g %" PRIu64 " here-c %" PRIu64 " earlier-g %" PRIu64 " earlier-c %" PRIu64 ", base directly in front g %" PRIu64 " c %" PRIu64 ", no own-type base in the buffer %" PRIu64 " of them mixed %" PRIu64,
			    cls == 0 ? "indirect dispatches" : "indirect draws", ty == 0 ? "graphics" : "compute", c.n[cls][ty][0], c.n[cls][ty][1], c.n[cls][ty][2], c.n[cls][ty][3],
			    c.n[cls][ty][4], c.fr[cls][ty][0], c.fr[cls][ty][1], c.unb[cls][ty], c.unb_mixed[cls][ty]);
	std::fprintf(DE448_OUT, "%s\n", line);
}
#endif
'''


def rep(a, b):
    global s
    assert s.count(a) == 1, 'anchor %r found %d times, not 1' % (a[:70], s.count(a))
    s = s.replace(a, b)


rep('static void piece_check(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n',
    CORE + 'static void piece_check(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n')
rep('\ttracker.apply(span, read, st);\n',
    '#ifndef BC5_LEAN\n\tbt448_note(ib, num_dwords, read, std::strcmp(kind, "dcb") == 0); // exp 0448 (tag bt448): a count only\n#endif\n'
    '\ttracker.apply(span, read, st);\n')
assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1] == 2, name + ': the #if / #endif balance changed'
open(os.path.join(D, name), 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkbt448: bc5LleAgc.cpp: the base-type census and its call')
