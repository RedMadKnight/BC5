# BC5 exp 0451 (tag ce451): a buffer that chains at its top level closes the submission chain (F954).
# usage: python3 -I mkr451g.py <src/libs/bc5LleAgc.cpp in> <out>   (after mkr451a/d/e/f.py)
#
# ADR 0010's chain lays the buffers of a game thread's submit calls end to end in one scratch IB (held across its
# ioctls for up to 2 ms, BC5_DIRECT_CHAIN=2). An INDIRECT_BUFFER with the chain bit replaces the rest of the current
# buffer: the CP does not come back to what follows it (AMD PAL c5e8000 gfx9_plus_merged_f32_pfp_pm4_packets.h:2580;
# Mesa 0866ae7085c1 radv_amdgpu_cs.c:439/:589; the rule as F877 states it). So when a buffer whose top level holds a
# chain packet is followed in the same chain by the next submitted buffer, that next buffer never runs: the fourth
# title's dcbs each chain to their frame pieces, two of them submitted within 2 ms were merged, and the second one's
# work (with the label write its render thread waits for) was dropped without a line (exp 0451, catcher lw451). On the
# console every submitted buffer is its own IB from the ring, so a chain ends only that buffer.
# The fix: a chain whose last buffer chains at its top level takes no further buffer: the next append submits it first
# (as at a ring or class change) and opens a new one; alone it goes at the hold bound as before. Decided at run time
# from the buffer's packets. (A first form submitted the chain inside the append, right after the chained buffer; the
# title then stopped at its first flip, 4 of 4, its next buffers only replayed on the CPU: not kept.)
# Switch: BC5_0451_CHAIN_END (on unless "0"; lean too). Normal build: a count line at the first and every 4096th.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


BS = chr(92)
NL = BS + "n"
helper = """// exp 0451 (tag ce451): a buffer whose top level holds an INDIRECT_BUFFER with the chain bit ends where it chains:
// the CP does not return to what follows it in the same IB (F877's rule), so it closes the submission chain.
// BC5_0451_CHAIN_END: on unless "0".
static bool ce451_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_CHAIN_END");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool ce451_top_chain(const uint32_t* ib, uint32_t n) {
	for (uint32_t i = 0; i < n;) {
		const uint32_t h = ib[i], type = h >> 30u;
		uint32_t       len = 1;
		if (type == 3 || type == 0) {
			const uint32_t c = (h >> 16u) & 0x3fffu;
			len              = c == 0x3fffu ? 1 : c + 2;
		}
		if (i + len > n) break;
		const uint32_t op = (h >> 8u) & 0xffu;
		if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4 && bc5::ib_chain::is_chain(ib[i + 3])) return true;
		i += len;
	}
	return false;
}
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_ce451_n {0};
#endif
"""
sub("""static void chain_append(const uint32_t* pre, uint32_t pre_n, const uint32_t* ib, uint32_t n, const char* kind, bool host_built) {
	ChainSlot& s       = g_chain_tl;""", helper + """static void chain_append(const uint32_t* pre, uint32_t pre_n, const uint32_t* ib, uint32_t n, const char* kind, bool host_built) {
	ChainSlot& s       = g_chain_tl;""")
sub("""	const bool cond_past = ib_cond_past_end(ib, n, &any_cond);
	if (any_cond) g_chain_cond_segs++;
	bool opened = false;""", """	const bool cond_past = ib_cond_past_end(ib, n, &any_cond);
	if (any_cond) g_chain_cond_segs++;
	const bool chains_on = ce451_on() && ce451_top_chain(ib, n); // exp 0451 (tag ce451)
	bool opened = false;""")
sub("""			if (!c.segs.empty() && (c.compute != compute || c.ring != ring)) why = 2;
""", """			if (!c.segs.empty() && (c.compute != compute || c.ring != ring)) why = 2;
			else if (!c.segs.empty() && c.ce451_tail) { // exp 0451 (tag ce451): the chain's last buffer chains; what follows it would never run
#ifndef BC5_LEAN
				const uint64_t k = ++g_ce451_n;
				if (k == 1 || (k & 0xfffu) == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag ce451): %" PRIu64 " chains submitted before the next buffer, their last buffer chains at its top level (next: %s of %u dwords)@NL@", k, kind, n);
#endif
				why = 12;
			}
""".replace("@NL@", NL))
sub("""				c.segs.push_back(std::move(seg));
""", """				c.segs.push_back(std::move(seg));
				c.ce451_tail = chains_on; // exp 0451 (tag ce451)
""")
sub("""	bool                  compute = false; // acb class
};""", """	bool                  compute = false; // acb class
	bool                  ce451_tail = false; // exp 0451 (tag ce451): the last buffer appended chains at its top level
};""")
open(out, "wb").write(t.encode("utf-8"))
print("ce451: a buffer that chains at its top level closes the submission chain")
