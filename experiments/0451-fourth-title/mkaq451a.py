# BC5 exp 0451 (tag aq451): c15's libAmpr part 1, libAmpr.cpp after mkaw451a.py.
# usage: python3 -I mkaq451a.py <src/libs/libAmpr.cpp after mkaw451a.py> <out>
#
# aq451, BC5_0451_AMM_PRIO=1 (fix, normal and lean, off in code; std::getenv):
#   - What we know of the console's rule, from our own records only: the APR engine keeps one queue per priority, and a
#     buffer waiting on an address holds only the buffers behind it at its own priority (exp 0037, after KytyPS5
#     c045f08 "ampr: schedule address waits without blocking other priorities", GPL-2.0). Within one priority the
#     order is the submit order.
#   - BC5 today, with c14's words (q451 BC5_0451_AMM_SPLIT_RUN=1 and pq451 BC5_0451_APR_PRIO=1): APR buffers
#     with reads go to their priority's queue. Every AMM-only buffer goes to the one AMM queue whatever its
#     priority, so an AMM buffer at a counter wait holds every later AMM buffer of every priority (c14t4k: AMM queue
#     wait up to 20.8 s).
#   - With the word: AMM-only buffers go to the AMM queue of their own priority: AMM queue = APR_AMM_QUEUE +
#     priority. That is one queue per priority per engine (q451 keeps AMM apart from APR), in submit order within
#     each. TODO(verify): that the console's AMM engine keeps priorities as its APR engine does; no record of ours
#     says either way. Without the word every AMM-only buffer uses APR_AMM_QUEUE as before. The arrays grow from 9
#     queues to 16; the extra queues stay empty.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, count=1):
    global t
    assert t.count(old) == count, "not exactly %d: %s (%d)" % (count, old[:90], t.count(old))
    t = t.replace(old, new)


sub("constexpr size_t                                   APR_QUEUES    = APR_PRIORITIES + 1;\n",
    """constexpr size_t                                   APR_QUEUES    = APR_PRIORITIES * 2; // exp 0451 (tag aq451): one AMM queue per priority (was + 1)
static bool Aq451On() { // exp 0451 (tag aq451): BC5_0451_AMM_PRIO, see mkaq451a.py (off unless "1")
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_AMM_PRIO");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag aq451): BC5_0451_AMM_PRIO=1 (an AMM-only buffer goes to the AMM queue of its own priority; submit order within each)\\n");
		return v;
	}();
	return b;
}
static size_t Aq451AmmQueue(size_t qi) { return Aq451On() && qi < APR_PRIORITIES ? APR_AMM_QUEUE + qi : APR_AMM_QUEUE; } // exp 0451 (tag aq451)
""")

# the AMM queue tests: every AMM queue, not only the first
sub("q, q == APR_AMM_QUEUE ? \" (AMM)\" : \"\", p, d.size(), d[p].next,", "q, q >= APR_AMM_QUEUE ? \" (AMM)\" : \"\", p, d.size(), d[p].next,")
sub("if (qi == APR_AMM_QUEUE && Af451On()) Af451BufferDone(", "if (qi >= APR_AMM_QUEUE && Af451On()) Af451BufferDone(")
sub("q, q + 1 == g_apr_parked.size() ? \" (AMM)\" : \"\", d.size(), g_pq451_held[q].size());", "q, q >= APR_AMM_QUEUE ? \" (AMM)\" : \"\", d.size(), g_pq451_held[q].size());")
# q451's submit: the AMM queue of the buffer's priority
sub("const size_t own = amm_only ? APR_AMM_QUEUE : (Pq451On() ? qi : Q451_APR_QUEUE);",
    "const size_t own = amm_only ? Aq451AmmQueue(qi) : (Pq451On() ? qi : Q451_APR_QUEUE);")
sub("for (size_t k = 0; own != APR_AMM_QUEUE && k < AprReadahead(); k++) { // the AMM queue has no reads",
    "for (size_t k = 0; own < APR_AMM_QUEUE && k < AprReadahead(); k++) { // the AMM queues have no reads (tag aq451)")
# am451's path (q451 off)
sub("const size_t wq = amm_only && AprAmmQueueOn() && AprAsync() ? APR_AMM_QUEUE : qi;",
    "const size_t wq = amm_only && AprAmmQueueOn() && AprAsync() ? Aq451AmmQueue(qi) : qi; // exp 0451 (tag aq451)")
sub("for (size_t k = 0; wq != APR_AMM_QUEUE && k < AprReadahead(); k++) { // the AMM queue has no reads",
    "for (size_t k = 0; wq < APR_AMM_QUEUE && k < AprReadahead(); k++) { // the AMM queues have no reads (tag aq451)")

open(out, "wb").write(t.encode("utf-8"))
print("mkaq451a: ok")
