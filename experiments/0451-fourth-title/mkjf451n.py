# BC5 exp 0451 (tags sp451, jf451, c23): where a replay post's time goes outside the replay; why MARKS_TRIM refuses;
# a chain link followed only into what this job ran. Unit (src/libs/bc5LleAgc.cpp) after mknf451m.py.
# usage: python3 -I mkjf451n.py <bc5LleAgc.cpp after mknf451m.py> <out>
#
# c22a (CHAIN_NOFOLLOW on): ir451 counted 0 chain links and about 7 packets a replay, but at 327.6 s ten dcb posts took
# 1247 ms (the slowest 313 ms) while ir451's replays took about 10-28 ms a second. Each dcb replay of about 6 packets
# made 237,000-268,000 done-lookup compares: about 40,000 marks entries per packet lookup, so these posts carried the
# slot's whole marks (MARKS_TRIM refused them) and the post copies them (t_gpu_done = *k.m) and frees them after the
# replay; neither is inside ir451's timing. The c21/c22 walk refuses a link when the job's copy of the words has a
# different size from the marks (g->words->size() != g->done.size()), but rs454_words reads the guest's words in that
# case, as the walk does: that refusal was too strict. Whether it is the one that fired, (a) counts.
# nf451 (c22) cut 4096 links, all to targets no soft entry was pushed for (ring segments at +0x170, 242-384 dwords,
# 0x20000 apart): the heads the title submits chain into segments it never submits on their own. So "never follow a
# chain" drops what the replay would do in them (their interrupt EOP events). The faithful rule: a chain link is followed
# into a target this job's GPU run covered (a marks entry covers the target's start: set_gpu_executed marks the IB and
# its targets), once per replay; a target no entry covers, or one already walked in this replay, ends the buffer.
#
# (a) sp451, word BC5_0451_POST_SPLIT=1 (normal only): per chain-soft post: the marks entries it carries and the time
#     of the copy into t_gpu_done, of the replay, and of the clear; per MARKS_TRIM walk: trimmed or why refused (no
#     buffer, a packet past the end, a short IB, the copy's words differ, a target not known mapped, the budget, a
#     header that does not walk). A line per second and the slowest post.
# (b) the walk's words check matches rs454_words: the copy is compared only when its size equals the marks' (else the
#     replay reads the guest's words, as the walk does). No word: it makes a refusal a non-refusal only where the replay
#     reads what the walk reads.
# (c) jf451, word BC5_0451_CHAIN_JOB=1 (off in code; normal and lean; CHAIN_NOFOLLOW must be off): jf451_stop() decides
#     for the replay (indirect_buffer, with t_gpu_done and the targets walked) and for the walk (sr451_ranges, with the
#     post's marks and its ranges): with marks (not a failed replay), a chain link to a target no entry covers, or to a
#     target already walked in this replay, is not followed and ends the buffer. Compare (normal, with REPLAY_WALK=1):
#     the links stopped, why, and the interrupt EOPs in the not-covered targets (known mapped) that the replay no
#     longer delivers.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. SoftCp: jf451's rule and compare, after nf451's block (before mkir451l.py's)
old = "// exp 0451 (tags ir451, nc451, c21): see mkir451l.py\nstruct Nc451Batch {\n"
sub(old,
    "// exp 0451 (tag jf451, c23): see mkjf451n.py\n"
    "static bool jf451_on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_CHAIN_JOB\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag jf451): BC5_0451_CHAIN_JOB=%d (a replay follows a chain link only into a target this job ran, once)\\n\", b ? 1 : 0);\n"
    "#endif\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static bool jf451_covered(const std::vector<GpuDone>& m, const uint32_t* a) {\n"
    "\tfor (const auto& g: m)\n"
    "\t\tif (a >= g.buf && a < g.buf + g.done.size()) return true;\n"
    "\treturn false;\n"
    "}\n"
    "// 0: no stop; 1: a target no entry covers; 2: a target already walked (seen holds the walk's starts)\n"
    "template <typename Seen>\n"
    "static int jf451_stop(bool chain, const uint32_t* a, const std::vector<GpuDone>& m, const Seen& seen) {\n"
    "\tif (!chain || !jf451_on() || m.empty()) return 0;\n"
    "\tif (!jf451_covered(m, a)) return 1;\n"
    "\tfor (const auto& s: seen)\n"
    "\t\tif (s == a) return 2;\n"
    "\treturn 0;\n"
    "}\n"
    "static thread_local std::vector<const uint32_t*> t_jf451_seen; // the replay's top buffer and the targets it followed\n"
    "static std::atomic<uint64_t> g_jf451_stop[3] {}, g_jf451_eop {0};\n"
    "static void jf451_cut(int why, const uint32_t* a, uint32_t size) {\n"
    "\tconst uint64_t c = ++g_jf451_stop[why];\n"
    "#ifndef BC5_LEAN\n"
    "\tuint64_t eop = 0;\n"
    "\tif (why == 1 && Direct::ib451_gpu_mapped(reinterpret_cast<uint64_t>(a), static_cast<uint64_t>(size) * 4u)) {\n"
    "\t\tfor (uint32_t i = 0; i < size;) {\n"
    "\t\t\tconst uint32_t h = a[i], ty = h >> 30u;\n"
    "\t\t\tuint32_t       len = 1;\n"
    "\t\t\tif (ty == 3u) {\n"
    "\t\t\t\tconst uint32_t cc = (h >> 16u) & 0x3fffu, op = (h >> 8u) & 0xffu;\n"
    "\t\t\t\tlen = cc == 0x3fffu ? 1 : cc + 2;\n"
    "\t\t\t\tif (i + len > size) break;\n"
    "\t\t\t\tif ((op == IT_RELEASE_MEM && len > 2 && ((a[i + 2] >> 24u) & 7u) != 0) || (op == IT_EVENT_WRITE_EOP && len > 3 && ((a[i + 3] >> 24u) & 7u) != 0)) eop++;\n"
    "\t\t\t} else if (ty == 0u) {\n"
    "\t\t\t\tlen = ((h >> 16u) & 0x3fffu) + 2u;\n"
    "\t\t\t} else if (ty != 2u) {\n"
    "\t\t\t\tbreak;\n"
    "\t\t\t}\n"
    "\t\t\ti += len;\n"
    "\t\t}\n"
    "\t\tg_jf451_eop += eop;\n"
    "\t}\n"
    "\tif ((c & (c - 1)) == 0 || (eop != 0 && g_jf451_eop.load() <= 64))\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag jf451): chain links stopped: not run by the job %\" PRIu64 \", walked already %\" PRIu64 \"; interrupt EOPs in the not-run targets %\" PRIu64 \" (this one %p, %u dwords, %s, %\" PRIu64 \" EOPs)\\n\",\n"
    "\t\t             g_jf451_stop[1].load(), g_jf451_stop[2].load(), g_jf451_eop.load(), static_cast<const void*>(a), size, why == 1 ? \"not run\" : \"walked\", eop);\n"
    "#else\n"
    "\t(void)c, (void)a, (void)size;\n"
    "#endif\n"
    "}\n" + old)

# 2. indirect_buffer: the rule, after nf451's case
old = ("\tif (chain && nf451_on()) { // exp 0451 (tag nf451): nf451_link's case 1; the piece has its own replay\n"
       "\t\tnf451_cut(reinterpret_cast<const uint32_t*>(a), size);\n"
       "\t\treturn true;\n"
       "\t}\n")
sub(old, old +
    "\tif (const int jf = jf451_stop(chain, reinterpret_cast<const uint32_t*>(a), t_gpu_done, t_jf451_seen); jf != 0) { // exp 0451 (tag jf451)\n"
    "\t\tjf451_cut(jf, reinterpret_cast<const uint32_t*>(a), size);\n"
    "\t\treturn true;\n"
    "\t}\n")
old = "\tdump_cb(depth == 0 ? \"ib1\" : \"ib2\", reinterpret_cast<const uint32_t*>(a), size);\n"
sub(old, "\tif (jf451_on()) t_jf451_seen.push_back(reinterpret_cast<const uint32_t*>(a)); // exp 0451 (tag jf451): followed (the walk's ranges)\n" + old)

# 3. submit: the replay's walked set starts with its top buffer
old = "\texecute(buf, num_dwords, 0);\n#ifndef BC5_LEAN\n\tif (ir451_on())"
sub(old, "\tif (jf451_on()) t_jf451_seen.assign(1, buf); // exp 0451 (tag jf451)\n" + old)

# 4. the walk: why it refuses (sp451), the words check as rs454_words reads (b), jf451's rule (c)
old = "static bool sr451_ranges(const uint32_t* buf, uint32_t n, int depth,"
sub(old,
    "// exp 0451 (tag sp451): why the last walk refused: 1 no buffer, 2 past the end, 3 short IB, 4 copy differs, 5 not mapped,\n"
    "// 6 budget, 7 a header that does not walk\n"
    "static thread_local int t_sp451_no = 0;\n"
    "static bool sp451_no(int k) {\n"
    "\tt_sp451_no = k;\n"
    "\treturn false;\n"
    "}\n" + old)
for a, b in [
    ("\tif (buf == nullptr || n == 0) return false;\n\tr.push_back({buf, n});\n", "\tif (buf == nullptr || n == 0) return sp451_no(1);\n\tr.push_back({buf, n});\n"),
    ("\t\t\tif (i + len > n) return false;\n\t\t\tif (op == SoftCp::IT_INDIRECT_BUFFER || op == SoftCp::IT_INDIRECT_BUFFER_CNST) {\n\t\t\t\tconst uint32_t* p = buf + i;\n\t\t\t\tif (len < 4) return false;\n",
     "\t\t\tif (i + len > n) return sp451_no(2);\n\t\t\tif (op == SoftCp::IT_INDIRECT_BUFFER || op == SoftCp::IT_INDIRECT_BUFFER_CNST) {\n\t\t\t\tconst uint32_t* p = buf + i;\n\t\t\t\tif (len < 4) return sp451_no(3);\n"),
    ("\t\t\t\t\tif (g->words->size() != g->done.size() || o + 4 > g->words->size() || std::memcmp(g->words->data() + o, p, 16) != 0) return false;\n",
     "\t\t\t\t\tif (g->words->size() == g->done.size() && (o + 4 > g->words->size() || std::memcmp(g->words->data() + o, p, 16) != 0)) return sp451_no(4); // (b): as rs454_words\n"),
    ("\t\t\t\tconst bool     follow = SoftCp::nf451_link(a, size, chain, depth) == 2; // exp 0451 (tag nf451): the replay's rule\n",
     "\t\t\t\tconst int      jf     = SoftCp::jf451_stop(chain, reinterpret_cast<const uint32_t*>(a), m, sr451_starts(r)); // exp 0451 (tag jf451)\n"
     "\t\t\t\tconst bool     follow = jf == 0 && SoftCp::nf451_link(a, size, chain, depth) == 2; // exp 0451 (tag nf451): the replay's rule\n"),
    ("if (follow && !ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) return false; // the replay reads it",
     "if (follow && !ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) return sp451_no(5); // the replay reads it"),
    ("\t\t\t\t\tif (budget == 0) return false;\n", "\t\t\t\t\tif (budget == 0) return sp451_no(6);\n"),
]:
    sub(a, b)
old = ("\t\t} else if (ty == 0u) {\n\t\t\tlen = ((h >> 16u) & 0x3fffu) + 2u;\n\t\t} else if (ty != 2u) {\n\t\t\treturn false;\n\t\t}\n\t\ti += len;\n\t}\n\treturn true;\n}\n"
       "static bool sr451_walk(")
sub(old, old.replace("\t\t\treturn false;\n", "\t\t\treturn sp451_no(7);\n"))
# the walk's starts in order, as the replay's seen list: the top buffer, then each followed target
old = "using Sr451Ranges = std::vector<std::pair<const uint32_t*, uint32_t>>;\n"
sub(old, old +
    "struct Sr451Starts { // exp 0451 (tag jf451): iterates the starts of the ranges walked so far\n"
    "\tconst Sr451Ranges& r;\n"
    "\tstruct It {\n"
    "\t\tSr451Ranges::const_iterator i;\n"
    "\t\tconst uint32_t* operator*() const { return i->first; }\n"
    "\t\tIt& operator++() { ++i; return *this; }\n"
    "\t\tbool operator!=(const It& o) const { return i != o.i; }\n"
    "\t};\n"
    "\tIt begin() const { return {r.begin()}; }\n"
    "\tIt end() const { return {r.end()}; }\n"
    "};\n"
    "static Sr451Starts sr451_starts(const Sr451Ranges& r) { return {r}; }\n")

# 5. chain_post_soft_locked: TRIM's outcome, and the post's split
old = "\t\tif (mt451_on() && !host && sr451_walk(e.dwords, e.n, s.marks, nullptr, r)) { // exp 0451 (tags mt451, sr451): the marks of the replay's ranges\n"
sub(old,
    "#ifndef BC5_LEAN\n"
    "\t\tt_sp451_no = 0;\n"
    "#endif\n"
    "\t\tconst bool walked = mt451_on() && !host && sr451_walk(e.dwords, e.n, s.marks, nullptr, r);\n"
    "#ifndef BC5_LEAN\n"
    "\t\tif (mt451_on() && !host) sp451_trim(walked ? 0 : t_sp451_no == 0 ? 8 : t_sp451_no); // exp 0451 (tag sp451)\n"
    "#endif\n"
    "\t\tif (walked) { // exp 0451 (tags mt451, sr451): the marks of the replay's ranges\n")
old = "static int sr451_why(const Sr451Ranges& r,"
sub(old,
    "#ifndef BC5_LEAN\n"
    "// exp 0451 (tag sp451): TRIM outcomes and the post split\n"
    "static bool sp451_on() {\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_POST_SPLIT\", \"a chain-soft post's time split: marks copy, replay, clear; MARKS_TRIM's outcomes\");\n"
    "\treturn v;\n"
    "}\n"
    "static std::mutex g_sp451_mu;\n"
    "struct Sp451 {\n"
    "\tuint64_t t0 = 0, n = 0, ent = 0, cp = 0, rp = 0, cl = 0, max_ns = 0, max_ent = 0, max_cp = 0, max_rp = 0, max_cl = 0;\n"
    "\tuint64_t trim[9] = {};\n"
    "};\n"
    "static Sp451 g_sp451;\n"
    "static void sp451_trim(int k) {\n"
    "\tif (!sp451_on()) return;\n"
    "\tstd::lock_guard lk(g_sp451_mu);\n"
    "\tg_sp451.trim[k]++;\n"
    "}\n"
    "static void sp451_post(uint64_t ent, uint64_t cp, uint64_t rp, uint64_t cl) {\n"
    "\tconst uint64_t now = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());\n"
    "\tstd::lock_guard lk(g_sp451_mu);\n"
    "\tSp451& s = g_sp451;\n"
    "\tif (s.t0 == 0) s.t0 = now;\n"
    "\ts.n++, s.ent += ent, s.cp += cp, s.rp += rp, s.cl += cl;\n"
    "\tif (cp + rp + cl > s.max_ns) s.max_ns = cp + rp + cl, s.max_ent = ent, s.max_cp = cp, s.max_rp = rp, s.max_cl = cl;\n"
    "\tif (now - s.t0 < 1000000000ull) return;\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag sp451): %.2f s: %\" PRIu64 \" chain-soft posts, marks entries %\" PRIu64 \" (mean %.0f), copy %.1f ms, replay %.1f ms, clear %.1f ms; the slowest: %\" PRIu64 \" entries, copy %.3f, replay %.3f, clear %.3f ms;\"\n"
    "\t             \" TRIM trimmed %\" PRIu64 \", refused: no buffer %\" PRIu64 \", past the end %\" PRIu64 \", short IB %\" PRIu64 \", copy differs %\" PRIu64 \", not mapped %\" PRIu64 \", budget %\" PRIu64 \", header %\" PRIu64 \", inner %\" PRIu64 \"\\n\",\n"
    "\t             static_cast<double>(now - s.t0) / 1e9, s.n, s.ent, s.n != 0 ? static_cast<double>(s.ent) / static_cast<double>(s.n) : 0.0, static_cast<double>(s.cp) / 1e6, static_cast<double>(s.rp) / 1e6, static_cast<double>(s.cl) / 1e6,\n"
    "\t             s.max_ent, static_cast<double>(s.max_cp) / 1e6, static_cast<double>(s.max_rp) / 1e6, static_cast<double>(s.max_cl) / 1e6, s.trim[0], s.trim[1], s.trim[2], s.trim[3], s.trim[4], s.trim[5], s.trim[6], s.trim[7], s.trim[8]);\n"
    "\ts = Sp451 {};\n"
    "\ts.t0 = now;\n"
    "}\n"
    "#endif\n" + old)
old = ("\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *k.m;\n"
       "\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
       "\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417\n")
sub(old,
    "#ifndef BC5_LEAN\n"
    "\t\tconst auto sp_t0 = std::chrono::steady_clock::now(); // exp 0451 (tag sp451)\n"
    "#endif\n"
    "\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *k.m;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tconst auto sp_t1 = std::chrono::steady_clock::now();\n"
    "#endif\n"
    "\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
    "\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417\n")
old = ("\t\t\tif (--k.nb->left == 0 && SoftCp::ir451_on()) SoftCp::nc451_close(*k.nb);\n"
       "\t\t}\n"
       "#endif\n"
       "\t\tSoftCp::t_gpu_done.clear();\n"
       "\t};\n")
sub(old,
    "\t\t\tif (--k.nb->left == 0 && SoftCp::ir451_on()) SoftCp::nc451_close(*k.nb);\n"
    "\t\t}\n"
    "\t\tconst auto sp_t2 = std::chrono::steady_clock::now(); // exp 0451 (tag sp451)\n"
    "\t\tconst size_t sp_ent = SoftCp::t_gpu_done.size();\n"
    "#endif\n"
    "\t\tSoftCp::t_gpu_done.clear();\n"
    "#ifndef BC5_LEAN\n"
    "\t\tif (sp451_on()) {\n"
    "\t\t\tconst auto ns = [](auto d) { return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(d).count()); };\n"
    "\t\t\tsp451_post(sp_ent, ns(sp_t1 - sp_t0), ns(sp_t2 - sp_t1), ns(std::chrono::steady_clock::now() - sp_t2));\n"
    "\t\t}\n"
    "#endif\n"
    "\t};\n")

open(out, "wb").write(t.encode("utf-8"))
print("mkjf451n: ok")
