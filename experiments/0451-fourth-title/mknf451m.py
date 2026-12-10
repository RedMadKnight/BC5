# BC5 exp 0451 (tag nf451, c22): one rule for "this IB link is followed", used by the soft-CP replay and by the walk of
# SKIP_EMPTY_REPLAY / MARKS_TRIM; a chain link is not followed by a replay (its piece has its own post).
# Unit (src/libs/bc5LleAgc.cpp) after mkir451l.py.
# usage: python3 -I mknf451m.py <bc5LleAgc.cpp after mkir451l.py> <out>
#
# c21a: a dcb post of 28 top dwords followed up to 4160 chain links = kMaxChainPieces 4096 + kMaxCallPieces 64
# (src/bc5/ib_chain.hpp), the replay's whole budget; 11.7 of 12.4 s of replay time was inside IB targets.
# c21b: nc451 (REPLAY_NO_CHAIN) never cut a link. Its state was the chain_post_soft_locked batch (mc451: up to 5 entries),
# but a piece's chain link leads to pieces the title submits later (posted in later batches) and around the chain, so a
# target was never in the batch. Its skip-test half used the same batch ("starts", which also held entries SKIP then
# dropped) while the replay used the posted ones only: the walk cut links the replay followed, so SKIP passed 16 posts
# whose replay did work in the uncovered pieces (COMPARE lines; 3 CPU packets or EOP events each).
# Every guest IB the title submits is its own soft-CP entry with its own replay: submit_ib_packet and submit_raw push it
# (chain_soft_push, t_soft_pending) or replay it directly. So the replay of one piece need not go into the next.
#
# word BC5_0451_CHAIN_NOFOLLOW=1 (off in code; normal and lean): nf451_link() decides every IB link: not followed and the
# buffer goes on (no address, no size, a call past depth 4, under the mapped floor), not followed and the buffer ends
# (a chain link with this word on; a chain link vb451 refuses), or followed. The replay (indirect_buffer) and the walk
# (sr451_ranges) both call it; the walk refuses (keeps the post, every mark) where it cannot read a followed target.
# Effect dropped: the replay of later pieces inside an earlier piece's post (up to 4160 pieces, each also replayed by its
# own post, the later ones possibly rewritten by then). mkir451l.py's batch cut (REPLAY_NO_CHAIN) is no longer used by the
# walk; leave that word unset.
# word BC5_0451_CHAIN_NOFOLLOW_COMPARE=1 (normal only): the soft entries pushed are recorded (start -> dwords); each chain
# link not followed is checked against them at the replay: "own" when the target was pushed with at least the link's
# dwords, "short" when with fewer, "none" when never pushed (then the target's packets with an off-GPU mark in the
# replay's marks are counted, if the target is known mapped). short and none must be 0. Lines: the first 16 and each
# power of two of short/none, and a summary at each power of two of cuts.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. SoftCp: the rule, the record, the compare; before mkir451l.py's block (after vb451_on)
old = "// exp 0451 (tags ir451, nc451, c21): see mkir451l.py\nstruct Nc451Batch {\n"
sub(old,
    "// exp 0451 (tag nf451, c22): see mknf451m.py\n"
    "static bool nf451_word(const char* name, const char* line) {\n"
    "\tconst char* e = std::getenv(name);\n"
    "\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag nf451): %s=%d (%s)\\n\", name, b ? 1 : 0, line);\n"
    "#else\n"
    "\t(void)line;\n"
    "#endif\n"
    "\treturn b;\n"
    "}\n"
    "static bool nf451_on() {\n"
    "\tstatic const bool v = nf451_word(\"BC5_0451_CHAIN_NOFOLLOW\", \"a soft-CP replay does not follow a chain link: every submitted piece has its own replay\");\n"
    "\treturn v;\n"
    "}\n"
    "// 0: not followed, the buffer goes on; 1: not followed, the buffer ends; 2: followed. The replay's and the walk's rule.\n"
    "static int nf451_link(uint64_t a, uint32_t size, bool chain, int depth) {\n"
    "\tif (a == 0 || size == 0 || (depth >= 4 && !chain) || a < kIb454Floor) return 0;\n"
    "\tif (chain && nf451_on()) return 1;\n"
    "\tif (vb451_on() && !Direct::ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) return chain ? 1 : 0;\n"
    "\treturn 2;\n"
    "}\n"
    "#ifndef BC5_LEAN\n"
    "static bool nf451_cmp() {\n"
    "\tstatic const bool v = nf451_word(\"BC5_0451_CHAIN_NOFOLLOW_COMPARE\", \"each chain link not followed is checked against the soft entries pushed: short and none must be 0\");\n"
    "\treturn v;\n"
    "}\n"
    "static std::mutex                                     g_nf451_mu;\n"
    "static std::unordered_map<const uint32_t*, uint32_t> g_nf451_pushed; // a soft entry's start -> its dwords (the last push)\n"
    "static std::atomic<uint64_t>                          g_nf451_cut {0}, g_nf451_own {0}, g_nf451_short {0}, g_nf451_none {0}, g_nf451_offgpu {0};\n"
    "static void nf451_pushed(const uint32_t* p, uint32_t n) {\n"
    "\tif (!nf451_on() || !nf451_cmp() || p == nullptr) return;\n"
    "\tstd::lock_guard lk(g_nf451_mu);\n"
    "\tif (g_nf451_pushed.size() >= (1u << 18)) g_nf451_pushed.clear(); // bounded; a cut after a clear may read \"none\" once\n"
    "\tg_nf451_pushed[p] = n;\n"
    "}\n"
    "static void nf451_cut(const uint32_t* tgt, uint32_t size) {\n"
    "\tconst uint64_t c = ++g_nf451_cut;\n"
    "\tif (!nf451_cmp()) return;\n"
    "\tuint32_t n     = 0;\n"
    "\tbool     found = false;\n"
    "\t{\n"
    "\t\tstd::lock_guard lk(g_nf451_mu);\n"
    "\t\tif (auto it = g_nf451_pushed.find(tgt); it != g_nf451_pushed.end()) found = true, n = it->second;\n"
    "\t}\n"
    "\tuint64_t off = 0;\n"
    "\tif (!found && Direct::ib451_gpu_mapped(reinterpret_cast<uint64_t>(tgt), static_cast<uint64_t>(size) * 4u)) {\n"
    "\t\tfor (uint32_t i = 0; i < size;) {\n"
    "\t\t\tconst uint32_t h = tgt[i], ty = h >> 30u;\n"
    "\t\t\tuint32_t       len = 1;\n"
    "\t\t\tif (ty == 3u) {\n"
    "\t\t\t\tconst uint32_t cc = (h >> 16u) & 0x3fffu;\n"
    "\t\t\t\tlen = cc == 0x3fffu ? 1 : cc + 2;\n"
    "\t\t\t\tfor (const auto& g: t_gpu_done)\n"
    "\t\t\t\t\tif (tgt + i >= g.buf && tgt + i < g.buf + g.done.size()) {\n"
    "\t\t\t\t\t\tif (g.done[static_cast<size_t>(tgt + i - g.buf)] >= 2) off++;\n"
    "\t\t\t\t\t\tbreak;\n"
    "\t\t\t\t\t}\n"
    "\t\t\t} else if (ty == 0u) {\n"
    "\t\t\t\tlen = ((h >> 16u) & 0x3fffu) + 2u;\n"
    "\t\t\t} else if (ty != 2u) {\n"
    "\t\t\t\tbreak;\n"
    "\t\t\t}\n"
    "\t\t\ti += len;\n"
    "\t\t}\n"
    "\t\tg_nf451_offgpu += off;\n"
    "\t}\n"
    "\tstd::atomic<uint64_t>& k = !found ? g_nf451_none : n < size ? g_nf451_short : g_nf451_own;\n"
    "\tconst uint64_t         m = ++k;\n"
    "\tif (&k != &g_nf451_own && (m <= 16 || (m & (m - 1)) == 0))\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag nf451): COMPARE: a chain link not followed to %p (%u dwords): %s (#%\" PRIu64 \"); off-GPU packets in it %\" PRIu64 \"\\n\",\n"
    "\t\t             static_cast<const void*>(tgt), size, !found ? \"no soft entry was pushed there\" : \"its soft entry is shorter\", m, off);\n"
    "\tif ((c & (c - 1)) == 0)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag nf451): %\" PRIu64 \" chain links not followed: own post %\" PRIu64 \", short %\" PRIu64 \", none %\" PRIu64 \" (off-GPU packets in those %\" PRIu64 \")\\n\",\n"
    "\t\t             c, g_nf451_own.load(), g_nf451_short.load(), g_nf451_none.load(), g_nf451_offgpu.load());\n"
    "}\n"
    "#else\n"
    "static inline void nf451_pushed(const uint32_t*, uint32_t) {}\n"
    "static inline void nf451_cut(const uint32_t*, uint32_t) { }\n"
    "#endif\n" + old)

# 2. indirect_buffer: the rule's chain case, before vb451's (the earlier cases are the replay's own, as in the rule)
old = "\tif (vb451_on() && !Direct::ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) { // exp 0451 (u94, tag vb451)\n"
sub(old,
    "\tif (chain && nf451_on()) { // exp 0451 (tag nf451): nf451_link's case 1; the piece has its own replay\n"
    "\t\tnf451_cut(reinterpret_cast<const uint32_t*>(a), size);\n"
    "\t\treturn true;\n"
    "\t}\n" + old)

# 3. the walk: the same rule; the batch cut of mkir451l.py out of the walk
old = ("\t\t\t\tbool           follow = !(a == 0 || size == 0 || (depth >= 4 && !chain) || a < SoftCp::kIb454Floor);\n"
       "\t\t\t\tif (follow && chain && own != nullptr && std::find(own->begin(), own->end(), reinterpret_cast<const uint32_t*>(a)) != own->end()) follow = false; // nc451's cut\n"
       "\t\t\t\tif (follow && !ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) {\n"
       "\t\t\t\t\tif (!SoftCp::vb451_on()) return false; // the replay would read it; not known readable here\n"
       "\t\t\t\t\tfollow = false; // vb451 refuses it in the replay too\n"
       "\t\t\t\t}\n")
sub(old,
    "\t\t\t\tconst bool     follow = SoftCp::nf451_link(a, size, chain, depth) == 2; // exp 0451 (tag nf451): the replay's rule\n"
    "\t\t\t\t(void)own;\n"
    "\t\t\t\tif (follow && !ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) return false; // the replay reads it (vb451 off); not known readable here\n")
sub("se451_decide(e.dwords, e.n, s.marks, e.owned != nullptr || e.pub != 0, nc ? &starts : nullptr));",
    "se451_decide(e.dwords, e.n, s.marks, e.owned != nullptr || e.pub != 0, nullptr)); // exp 0451 (tag nf451): no batch cut\n\t(void)starts;")
sub("sr451_walk(e.dwords, e.n, s.marks, nb ? &nb->own : nullptr, r)", "sr451_walk(e.dwords, e.n, s.marks, nullptr, r)")

# 4. the record of pushed soft entries (compare only)
old = "\tauto* dcb = reinterpret_cast<uint32_t*>(addr);\n"
sub(old, old + "\tSoftCp::nf451_pushed(dcb, size); // exp 0451 (tag nf451)\n")
old = "\tdump_cb(kind, dwords, num);\n\tDirect::submit(dwords, num, kind);\n"
sub(old, "\tdump_cb(kind, dwords, num);\n\tSoftCp::nf451_pushed(dwords, num); // exp 0451 (tag nf451)\n\tDirect::submit(dwords, num, kind);\n")

if "#include <unordered_map>" not in t:
    t = t.replace("#include <algorithm>\n", "#include <algorithm>\n#include <unordered_map>\n", 1)

open(out, "wb").write(t.encode("utf-8"))
print("mknf451m: ok")
