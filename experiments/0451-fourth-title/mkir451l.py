# BC5 exp 0451 (tags ir451, nc451, sr451, c21): what a soft-CP replay post walks; no replay of chain pieces that have their
# own post; SKIP_EMPTY_REPLAY and MARKS_TRIM through IB targets. Unit (src/libs/bc5LleAgc.cpp) after mkse451k.py.
# usage: python3 -I mkir451l.py <bc5LleAgc.cpp after mkse451k.py> <out>
#
# c20a (MARKS_TRIM on): hib and cc posts were never slow again; every slow second was chain-soft/dcb (5-16 ms a post at
# 113-183 s, 26-72 ms from 219.7 s to the GPU line at 236 s); the slow dcb pieces carry an IB link (op 0x3f).
# The code (checked, c20 unit): each guest IB the title submits is its own soft entry (submit_ib_packet ->
# Direct::chain_soft_push(dcb, size, kind), one per IB), and a chain slot posts every entry (chain_post_soft_locked).
# SoftCp::execute follows IT_INDIRECT_BUFFER(_CNST) through indirect_buffer(): it executes the target and, for a chain
# link (bc5::ib_chain::is_chain), returns true and the caller ends its buffer; the walk continues in the target, up to
# kMaxChainPieces + kMaxCallPieces pieces (t_ib439_budget). So when a piece ends with a chain link to the next submitted
# piece, its post replays the next pieces too, and they are replayed again by their own posts. Whether the dcb pieces
# do end that way is what (a) measures.
#
# (a) ir451, word BC5_0451_REPLAY_WALK=1 (normal only): per replay (SoftCp::submit): packets walked with IB recursion,
#     chain and call links followed, the deepest IB depth, the done-lookup compares (gpu_packet_done's entries
#     scanned), the time inside IB targets and the whole time. A line per second with the sums and the largest replay,
#     and a line at each new maximum of chain links in one replay (from 8, each at least twice the last).
# (b) sr451: SKIP_EMPTY_REPLAY and MARKS_TRIM (mkse451k.py's words, no new word) walk IB targets as the replay does: the
#     buffer and each target it would follow form the replay's ranges; the same exact rule applies to every range (no
#     packet off the GPU, no interrupt EOP, no COND_EXEC), and TRIM carries the marks that overlap any range, in their
#     order. The walk is a superset of the replay's: it does not stop at a chain link (the replay does unless it refuses
#     the link), it follows a link the replay might refuse (ib454/rs454), and it refuses (keeps the post, keeps every
#     mark) when a target is not known GPU-mapped with vb451 off, an IB packet's words differ from the job's copy (the
#     replay may read the copy), a header does not walk, or the piece budget runs out. A superset is safe for both.
# (d) nc451, word BC5_0451_REPLAY_NO_CHAIN=1 (off in code; normal and lean): a chain-soft replay does not follow a chain
#     link whose target is the start of another entry of the same chain_post_soft_locked batch that has its own post
#     (kept by SKIP_EMPTY_REPLAY); the run-time state is that batch. Effect dropped: the extra replay of those pieces
#     inside another piece's post, before their own. A call link, and a chain link to anything else, are followed as
#     before. With SKIP on too, the skip test walks with the batch's entries cut (each skipped one then had nothing to
#     do in its own walk, the kept ones have their posts).
#     Compare (normal only, with REPLAY_WALK=1): per batch, every link cut is matched at the batch's last post with the
#     posts that ran: "covered" when the target's own post ran with at least the link's dwords; "short" (ran with
#     fewer) and "never ran" must be 0 (a short one leaves packets of the cut range unreplayed).
# (c) mc451's counter: a line at each new maximum that is at least twice the last printed one (c20 printed only at an
#     exact power of two and could miss the maximum).
# The done-lookup stays linear: with TRIM (now through IB targets) a post's marks are the few entries of its own ranges;
# an index by address would change nothing a post sees and is left out.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. SoftCp: ir451's thread-locals, before gpu_packet_done; its compare count
old = "static bool gpu_packet_done(const uint32_t* pkt) {\n\tfor (const auto& g: t_gpu_done) {\n"
sub(old,
    "#ifndef BC5_LEAN\n"
    "static thread_local uint64_t t_ir451_pk = 0, t_ir451_chain = 0, t_ir451_call = 0, t_ir451_cmp = 0, t_ir451_ibns = 0; // exp 0451 (tag ir451): see mkir451l.py\n"
    "static thread_local int      t_ir451_depth = 0;\n"
    "#endif\n"
    "static bool gpu_packet_done(const uint32_t* pkt) {\n\tfor (const auto& g: t_gpu_done) {\n"
    "#ifndef BC5_LEAN\n"
    "\t\tt_ir451_cmp++; // exp 0451 (tag ir451)\n"
    "#endif\n")

# 2. SoftCp: nc451's batch and words, ir451's sums, before indirect_buffer
old = "static thread_local const uint32_t* t_vb451_parent = nullptr;"
sub(old,
    "// exp 0451 (tags ir451, nc451, c21): see mkir451l.py\n"
    "struct Nc451Batch {\n"
    "\tstd::vector<const uint32_t*> own; // the starts of the batch's entries that have their own post\n"
    "\tstd::mutex mu;\n"
    "\tstd::vector<std::pair<const uint32_t*, uint32_t>> cut, ran; // links not followed (target, dwords); posts run (start, dwords)\n"
    "\tuint32_t left = 0; // posts not yet run\n"
    "};\n"
    "static thread_local Nc451Batch* t_nc451_b = nullptr;\n"
    "static std::atomic<uint64_t> g_nc451_cut {0}, g_nc451_ok {0}, g_nc451_short {0}, g_nc451_never {0};\n"
    "static bool nc451_on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_REPLAY_NO_CHAIN\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag nc451): BC5_0451_REPLAY_NO_CHAIN=%d (a chain-soft replay does not follow a chain link into a piece of its batch that has its own post)\\n\", b ? 1 : 0);\n"
    "#endif\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "#ifndef BC5_LEAN\n"
    "static bool ir451_on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_REPLAY_WALK\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ir451): BC5_0451_REPLAY_WALK=%d (per replay: packets walked with IB recursion, links followed, IB depth, done-lookup compares, time in IB targets; a line per second)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "// at a batch's last post: each cut link against the posts that ran\n"
    "static void nc451_close(Nc451Batch& b) {\n"
    "\tfor (const auto& [a, n]: b.cut) {\n"
    "\t\tuint32_t best = 0;\n"
    "\t\tbool     seen = false;\n"
    "\t\tfor (const auto& [r, rn]: b.ran)\n"
    "\t\t\tif (r == a) seen = true, best = std::max(best, rn);\n"
    "\t\tstd::atomic<uint64_t>& c = !seen ? g_nc451_never : best < n ? g_nc451_short : g_nc451_ok;\n"
    "\t\tconst uint64_t k = ++c;\n"
    "\t\tif (&c != &g_nc451_ok && (k <= 16 || (k & (k - 1)) == 0))\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag nc451): COMPARE: a chain link not followed to %p (%u dwords): its own post %s (#%\" PRIu64 \"; covered %\" PRIu64 \" of %\" PRIu64 \" cut)\\n\",\n"
    "\t\t\t             static_cast<const void*>(a), n, !seen ? \"never ran\" : \"ran shorter\", k, g_nc451_ok.load(), g_nc451_cut.load());\n"
    "\t}\n"
    "}\n"
    "static std::mutex g_ir451_mu;\n"
    "struct Ir451 {\n"
    "\tuint64_t    t0 = 0, n = 0, dw = 0, pk = 0, chain = 0, call = 0, cmp = 0, ibns = 0, ns = 0, max_pk = 0, max_chain = 0, max_cmp = 0, max_ns = 0;\n"
    "\tint         depth = 0;\n"
    "\tconst char* max_kind = nullptr;\n"
    "\tuint32_t    max_dw   = 0;\n"
    "};\n"
    "static Ir451    g_ir451;\n"
    "static uint64_t g_ir451_top_chain = 4;\n"
    "static void ir451_end(const char* kind, uint32_t dw, uint64_t ns) {\n"
    "\tconst uint64_t now = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());\n"
    "\tstd::lock_guard lk(g_ir451_mu);\n"
    "\tIr451& s = g_ir451;\n"
    "\tif (s.t0 == 0) s.t0 = now;\n"
    "\ts.n++, s.dw += dw, s.pk += t_ir451_pk, s.chain += t_ir451_chain, s.call += t_ir451_call, s.cmp += t_ir451_cmp, s.ibns += t_ir451_ibns, s.ns += ns;\n"
    "\ts.depth = std::max(s.depth, t_ir451_depth);\n"
    "\tif (ns > s.max_ns) s.max_pk = t_ir451_pk, s.max_chain = t_ir451_chain, s.max_cmp = t_ir451_cmp, s.max_ns = ns, s.max_kind = kind, s.max_dw = dw;\n"
    "\tif (t_ir451_chain >= 8 && t_ir451_chain >= 2 * g_ir451_top_chain) {\n"
    "\t\tg_ir451_top_chain = t_ir451_chain;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ir451): a %s replay of %u dwords followed %\" PRIu64 \" chain links and %\" PRIu64 \" call links (depth %d), walked %\" PRIu64 \" packets, %\" PRIu64 \" done-lookup compares, %.3f ms (%.3f in IB targets): a new maximum of chain links\\n\",\n"
    "\t\t             kind != nullptr ? kind : \"?\", dw, t_ir451_chain, t_ir451_call, t_ir451_depth, t_ir451_pk, t_ir451_cmp, static_cast<double>(ns) / 1e6, static_cast<double>(t_ir451_ibns) / 1e6);\n"
    "\t}\n"
    "\tif (now - s.t0 < 1000000000ull) return;\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag ir451): %.2f s: %\" PRIu64 \" replays, %\" PRIu64 \" top dwords, %\" PRIu64 \" packets walked, %\" PRIu64 \" chain and %\" PRIu64 \" call links followed (depth up to %d), %\" PRIu64 \" done-lookup compares, %.1f ms (%.1f in IB targets); the slowest: %s %u dwords, %\" PRIu64 \" packets, %\" PRIu64 \" chain links, %\" PRIu64 \" compares, %.3f ms; nc451 cut %\" PRIu64 \", covered %\" PRIu64 \", short %\" PRIu64 \", never ran %\" PRIu64 \"\\n\",\n"
    "\t             static_cast<double>(now - s.t0) / 1e9, s.n, s.dw, s.pk, s.chain, s.call, s.depth, s.cmp, static_cast<double>(s.ns) / 1e6, static_cast<double>(s.ibns) / 1e6, s.max_kind != nullptr ? s.max_kind : \"-\", s.max_dw,\n"
    "\t             s.max_pk, s.max_chain, s.max_cmp, static_cast<double>(s.max_ns) / 1e6, g_nc451_cut.load(), g_nc451_ok.load(), g_nc451_short.load(), g_nc451_never.load());\n"
    "\ts = Ir451 {};\n"
    "\ts.t0 = now;\n"
    "}\n"
    "#endif\n" + old)

# 3. execute: the packet count (the census line's site)
old = "\t\t\tif (!done) c109_note(op, p, len); // exp 0439 (tag p109): the census of packets executed on the CPU\n"
sub(old, old + "\t\t\tt_ir451_pk++; // exp 0451 (tag ir451)\n")

# 4. indirect_buffer: the nc451 cut, the counts, the time inside targets
old = "\tdump_cb(depth == 0 ? \"ib1\" : \"ib2\", reinterpret_cast<const uint32_t*>(a), size);\n"
sub(old,
    "\tif (chain && t_nc451_b != nullptr && std::find(t_nc451_b->own.begin(), t_nc451_b->own.end(), reinterpret_cast<const uint32_t*>(a)) != t_nc451_b->own.end()) { // exp 0451 (tag nc451)\n"
    "\t\tg_nc451_cut.fetch_add(1, std::memory_order_relaxed);\n"
    "#ifndef BC5_LEAN\n"
    "\t\t{\n"
    "\t\t\tstd::lock_guard lk(t_nc451_b->mu);\n"
    "\t\t\tt_nc451_b->cut.push_back({reinterpret_cast<const uint32_t*>(a), size});\n"
    "\t\t}\n"
    "#endif\n"
    "\t\tt_ib439_nest--;\n"
    "\t\treturn chain;\n"
    "\t}\n"
    "#ifndef BC5_LEAN\n"
    "\t(chain ? t_ir451_chain : t_ir451_call)++; // exp 0451 (tag ir451)\n"
    "\tt_ir451_depth = std::max(t_ir451_depth, depth + 1);\n"
    "\tconst bool ir451_top = t_ib439_nest == 1;\n"
    "\tconst auto ir451_t0  = std::chrono::steady_clock::now();\n"
    "#endif\n" + old)
old = ("\texecute(reinterpret_cast<const uint32_t*>(a), size, bc5::ib_chain::child_depth(depth, p[3], rule));\n"
       "\tt_ib439_nest--;\n")
sub(old,
    "\texecute(reinterpret_cast<const uint32_t*>(a), size, bc5::ib_chain::child_depth(depth, p[3], rule));\n"
    "#ifndef BC5_LEAN\n"
    "\tif (ir451_top) t_ir451_ibns += static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - ir451_t0).count()); // exp 0451 (tag ir451)\n"
    "#endif\n"
    "\tt_ib439_nest--;\n")

# 5. submit: per replay
old = "\texecute(buf, num_dwords, 0);\n\tt_ts111_keep = false; // exp 0439 (tag ts111)\n"
sub(old,
    "#ifndef BC5_LEAN\n"
    "\tt_ir451_pk = t_ir451_chain = t_ir451_call = t_ir451_cmp = t_ir451_ibns = 0, t_ir451_depth = 0; // exp 0451 (tag ir451)\n"
    "\tconst auto ir451_t0 = std::chrono::steady_clock::now();\n"
    "#endif\n"
    "\texecute(buf, num_dwords, 0);\n"
    "#ifndef BC5_LEAN\n"
    "\tif (ir451_on()) ir451_end(kind, num_dwords, static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - ir451_t0).count()));\n"
    "#endif\n"
    "\tt_ts111_keep = false; // exp 0439 (tag ts111)\n")

# 6. Direct: the replay's ranges, before se451_decide; the decision through them
old = "// 0 post as before, 1 no post, 2 post as a compare shadow (normal only)\n"
sub(old,
    "// exp 0451 (tag sr451): the ranges a replay of [buf, n) walks, a superset (see mkir451l.py); false: not walkable here\n"
    "using Sr451Ranges = std::vector<std::pair<const uint32_t*, uint32_t>>;\n"
    "static const SoftCp::GpuDone* sr451_entry(const std::vector<SoftCp::GpuDone>& m, const uint32_t* pkt) {\n"
    "\tfor (const auto& g: m)\n"
    "\t\tif (pkt >= g.buf && pkt < g.buf + g.done.size()) return &g;\n"
    "\treturn nullptr;\n"
    "}\n"
    "static bool sr451_ranges(const uint32_t* buf, uint32_t n, int depth, const std::vector<SoftCp::GpuDone>& m, const std::vector<const uint32_t*>* own, Sr451Ranges& r, uint32_t& budget) {\n"
    "\tif (buf == nullptr || n == 0) return false;\n"
    "\tr.push_back({buf, n});\n"
    "\tfor (uint32_t i = 0; i < n;) {\n"
    "\t\tconst uint32_t h = buf[i], ty = h >> 30u;\n"
    "\t\tuint32_t       len = 1;\n"
    "\t\tif (ty == 3u) {\n"
    "\t\t\tconst uint32_t c  = (h >> 16u) & 0x3fffu;\n"
    "\t\t\tconst uint32_t op = (h >> 8u) & 0xffu;\n"
    "\t\t\tlen = c == 0x3fffu ? 1 : c + 2;\n"
    "\t\t\tif (i + len > n) return false;\n"
    "\t\t\tif (op == SoftCp::IT_INDIRECT_BUFFER || op == SoftCp::IT_INDIRECT_BUFFER_CNST) {\n"
    "\t\t\t\tconst uint32_t* p = buf + i;\n"
    "\t\t\t\tif (len < 4) return false;\n"
    "\t\t\t\tif (const SoftCp::GpuDone* g = sr451_entry(m, p); g != nullptr && g->words) { // the replay may read the job's copy of a link\n"
    "\t\t\t\t\tconst size_t o = static_cast<size_t>(p - g->buf);\n"
    "\t\t\t\t\tif (g->words->size() != g->done.size() || o + 4 > g->words->size() || std::memcmp(g->words->data() + o, p, 16) != 0) return false;\n"
    "\t\t\t\t}\n"
    "\t\t\t\tconst uint64_t a     = SoftCp::addr64(p[1], p[2], 0xffu);\n"
    "\t\t\t\tconst uint32_t size  = p[3] & 0xfffffu;\n"
    "\t\t\t\tconst bool     rule  = bc5::ib_chain::enabled();\n"
    "\t\t\t\tconst bool     chain = rule && bc5::ib_chain::is_chain(p[3]);\n"
    "\t\t\t\tbool           follow = !(a == 0 || size == 0 || (depth >= 4 && !chain) || a < SoftCp::kIb454Floor);\n"
    "\t\t\t\tif (follow && chain && own != nullptr && std::find(own->begin(), own->end(), reinterpret_cast<const uint32_t*>(a)) != own->end()) follow = false; // nc451's cut\n"
    "\t\t\t\tif (follow && !ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) {\n"
    "\t\t\t\t\tif (!SoftCp::vb451_on()) return false; // the replay would read it; not known readable here\n"
    "\t\t\t\t\tfollow = false; // vb451 refuses it in the replay too\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (follow) {\n"
    "\t\t\t\t\tif (budget == 0) return false;\n"
    "\t\t\t\t\tbudget--;\n"
    "\t\t\t\t\tif (!sr451_ranges(reinterpret_cast<const uint32_t*>(a), size, bc5::ib_chain::child_depth(depth, p[3], rule), m, own, r, budget)) return false;\n"
    "\t\t\t\t}\n"
    "\t\t\t}\n"
    "\t\t} else if (ty == 0u) {\n"
    "\t\t\tlen = ((h >> 16u) & 0x3fffu) + 2u;\n"
    "\t\t} else if (ty != 2u) {\n"
    "\t\t\treturn false;\n"
    "\t\t}\n"
    "\t\ti += len;\n"
    "\t}\n"
    "\treturn true;\n"
    "}\n"
    "static bool sr451_walk(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, const std::vector<const uint32_t*>* own, Sr451Ranges& r) {\n"
    "\tr.clear();\n"
    "\tuint32_t budget = static_cast<uint32_t>(bc5::ib_chain::kMaxChainPieces + bc5::ib_chain::kMaxCallPieces);\n"
    "\treturn sr451_ranges(buf, n, 0, m, own, r, budget);\n"
    "}\n"
    "static void sr451_overlap(const std::vector<SoftCp::GpuDone>& m, const Sr451Ranges& r, std::vector<const SoftCp::GpuDone*>& o) {\n"
    "\to.clear();\n"
    "\tfor (const auto& g: m)\n"
    "\t\tfor (const auto& [b, n]: r)\n"
    "\t\t\tif (g.buf < b + n && b < g.buf + g.done.size()) {\n"
    "\t\t\t\to.push_back(&g);\n"
    "\t\t\t\tbreak;\n"
    "\t\t\t}\n"
    "}\n"
    "// se451_why over every range, the IB packets themselves allowed (their targets are ranges or not followed)\n"
    "static int sr451_why(const Sr451Ranges& r, const std::vector<const SoftCp::GpuDone*>& o, bool host) {\n"
    "\tif (!SoftCp::oa451_on() || o.empty() || host) return 5;\n"
    "\tfor (const auto& [buf, n]: r) {\n"
    "\t\tfor (uint32_t i = 0; i < n;) {\n"
    "\t\t\tconst uint32_t h = buf[i], ty = h >> 30u;\n"
    "\t\t\tuint32_t       len = 1;\n"
    "\t\t\tif (ty == 3u) {\n"
    "\t\t\t\tconst uint32_t c  = (h >> 16u) & 0x3fffu;\n"
    "\t\t\t\tconst uint32_t op = (h >> 8u) & 0xffu;\n"
    "\t\t\t\tlen = c == 0x3fffu ? 1 : c + 2;\n"
    "\t\t\t\tif (i + len > n) return 4;\n"
    "\t\t\t\tif (se451_mark(o, buf + i) >= 2) return 1;\n"
    "\t\t\t\tif (op == SoftCp::IT_RELEASE_MEM && len > 2 && ((buf[i + 2] >> 24u) & 7u) != 0) return 2;\n"
    "\t\t\t\tif (op == SoftCp::IT_EVENT_WRITE_EOP && len > 3 && ((buf[i + 3] >> 24u) & 7u) != 0) return 2;\n"
    "\t\t\t\tif (op == SoftCp::IT_COND_EXEC) return 3;\n"
    "\t\t\t} else if (ty == 0u) {\n"
    "\t\t\t\tlen = ((h >> 16u) & 0x3fffu) + 2u;\n"
    "\t\t\t} else if (ty != 2u) {\n"
    "\t\t\t\treturn 4;\n"
    "\t\t\t}\n"
    "\t\t\ti += len;\n"
    "\t\t}\n"
    "\t}\n"
    "\treturn 0;\n"
    "}\n" + old)
sub("static int se451_decide(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, bool host) {\n"
    "\tif (!se451_on()) return 0;\n"
    "\tstatic thread_local std::vector<const SoftCp::GpuDone*> o;\n"
    "\tse451_overlap(m, buf, n, o);\n"
    "\tconst int w = se451_why(buf, n, o, host);\n",
    "static int se451_decide(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, bool host, const std::vector<const uint32_t*>* own = nullptr) {\n"
    "\tif (!se451_on()) return 0;\n"
    "\tstatic thread_local std::vector<const SoftCp::GpuDone*> o;\n"
    "\tstatic thread_local Sr451Ranges r;\n"
    "\tconst int w = host || buf == nullptr || n == 0 ? 5 : !sr451_walk(buf, n, m, own, r) ? 4 : (sr451_overlap(m, r, o), sr451_why(r, o, host)); // exp 0451 (tag sr451)\n")

# 7. chain_post_soft_locked: decisions with the batch cut, then the posted set, then TRIM through the ranges
old = ("\t\tMarks     m;\n\t};\n")
sub(old, "\t\tMarks     m;\n\t\tstd::shared_ptr<SoftCp::Nc451Batch> nb; // exp 0451 (tag nc451)\n\t};\n")
old = ("\tstd::vector<const SoftCp::GpuDone*> o;\n"
       "\tfor (const ChainSoft& e: s.soft) {\n"
       "\t\tconst bool host = e.owned != nullptr || e.pub != 0;\n"
       "\t\tconst int  d    = se451_decide(e.dwords, e.n, s.marks, host);\n"
       "\t\tif (d == 1) continue;\n"
       "\t\tMarks m;\n"
       "\t\tif (mt451_on() && !host && e.dwords != nullptr && e.n != 0 && !se451_links(e.dwords, e.n)) { // exp 0451 (tag mt451)\n"
       "\t\t\tse451_overlap(s.marks, e.dwords, e.n, o);\n"
       "\t\t\tif (!o.empty()) {\n"
       "\t\t\t\tauto v = std::make_shared<std::vector<SoftCp::GpuDone>>();\n"
       "\t\t\t\tv->reserve(o.size());\n"
       "\t\t\t\tfor (const auto* g: o) v->push_back(*g);\n"
       "\t\t\t\tm = std::move(v);\n"
       "\t\t\t}\n"
       "\t\t}\n"
       "\t\tkeep.push_back({e, d, m ? m : full()});\n"
       "\t}\n")
sub(old,
    "\tstd::vector<const SoftCp::GpuDone*> o;\n"
    "\tconst bool nc = SoftCp::nc451_on(); // exp 0451 (tag nc451)\n"
    "\tstd::vector<const uint32_t*> starts; // every guest entry's start in the batch (the skip test's cut)\n"
    "\tif (nc)\n"
    "\t\tfor (const ChainSoft& e: s.soft)\n"
    "\t\t\tif (e.owned == nullptr && e.dwords != nullptr) starts.push_back(e.dwords);\n"
    "\tstd::vector<int> ds;\n"
    "\tds.reserve(s.soft.size());\n"
    "\tfor (const ChainSoft& e: s.soft) ds.push_back(se451_decide(e.dwords, e.n, s.marks, e.owned != nullptr || e.pub != 0, nc ? &starts : nullptr));\n"
    "\tstd::shared_ptr<SoftCp::Nc451Batch> nb; // the replay's cut: the entries that have their own post\n"
    "\tif (nc) {\n"
    "\t\tnb = std::make_shared<SoftCp::Nc451Batch>();\n"
    "\t\tfor (size_t i = 0; i < s.soft.size(); i++)\n"
    "\t\t\tif (ds[i] != 1 && s.soft[i].owned == nullptr && s.soft[i].dwords != nullptr) nb->own.push_back(s.soft[i].dwords);\n"
    "\t}\n"
    "\tSr451Ranges r;\n"
    "\tfor (size_t i = 0; i < s.soft.size(); i++) {\n"
    "\t\tconst ChainSoft& e    = s.soft[i];\n"
    "\t\tconst bool       host = e.owned != nullptr || e.pub != 0;\n"
    "\t\tconst int        d    = ds[i];\n"
    "\t\tif (d == 1) continue;\n"
    "\t\tMarks m;\n"
    "\t\tif (mt451_on() && !host && sr451_walk(e.dwords, e.n, s.marks, nb ? &nb->own : nullptr, r)) { // exp 0451 (tags mt451, sr451): the marks of the replay's ranges\n"
    "\t\t\tsr451_overlap(s.marks, r, o);\n"
    "\t\t\tif (!o.empty()) {\n"
    "\t\t\t\tauto v = std::make_shared<std::vector<SoftCp::GpuDone>>();\n"
    "\t\t\t\tv->reserve(o.size());\n"
    "\t\t\t\tfor (const auto* g: o) v->push_back(*g);\n"
    "\t\t\t\tm = std::move(v);\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\tkeep.push_back({e, d, m ? m : full(), nb});\n"
    "\t}\n"
    "\tif (nb) nb->left = static_cast<uint32_t>(keep.size());\n")
old = ("\t\tSoftCp::submit(e.dwords, e.n, e.kind);\n"
       "#ifndef BC5_LEAN\n"
       "\t\tif (k.d == 2) se451_shadow_done(e.kind, e.dwords, e.n); // exp 0451 (tag se451)\n"
       "#endif\n")
sub(old,
    "\t\tSoftCp::t_nc451_b = k.nb.get(); // exp 0451 (tag nc451)\n"
    "\t\tSoftCp::submit(e.dwords, e.n, e.kind);\n"
    "\t\tSoftCp::t_nc451_b = nullptr;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tif (k.d == 2) se451_shadow_done(e.kind, e.dwords, e.n); // exp 0451 (tag se451)\n"
    "\t\tif (k.nb) { // exp 0451 (tag nc451): the compare\n"
    "\t\t\tstd::lock_guard lk(k.nb->mu);\n"
    "\t\t\tk.nb->ran.push_back({e.dwords, e.n});\n"
    "\t\t\tif (--k.nb->left == 0 && SoftCp::ir451_on()) SoftCp::nc451_close(*k.nb);\n"
    "\t\t}\n"
    "#endif\n")

# 8. mc451: a line at each new maximum at least twice the last printed one
old = "\t\tif (s.marks.size() > t0 && s.marks.size() >= 8 && (s.marks.size() & (s.marks.size() - 1)) == 0 && top.compare_exchange_strong(t0, s.marks.size()))\n"
sub(old, "\t\tif (s.marks.size() >= 8 && s.marks.size() >= 2 * t0 && top.compare_exchange_strong(t0, s.marks.size()))\n")

# 9. helpers of c20 the ranges replace: kept for the c20 words' history, marked unused
for f in ("static int se451_why(", "static bool se451_links(", "static void se451_overlap("):
    sub(f, "[[maybe_unused]] " + f)

if "#include <cstring>" not in t:
    t = t.replace("#include <algorithm>\n", "#include <algorithm>\n#include <cstring>\n", 1)

open(out, "wb").write(t.encode("utf-8"))
print("mkir451l: ok")
