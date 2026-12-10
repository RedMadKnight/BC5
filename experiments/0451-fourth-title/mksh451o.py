# BC5 exp 0451 (tags sh451, mx451, c24): a chain-soft replay post reads its batch's marks through a pointer (no copy, no
# free per post), with an index for the lookup; a count of how many of a batch's marks earlier batches already had.
# Unit (src/libs/bc5LleAgc.cpp) after mkjf451n.py.
# usage: python3 -I mksh451o.py <bc5LleAgc.cpp after mkjf451n.py> <out>
#
# c23a: a post carried up to 119,887 marks entries; the worst second spent 790 ms copying them into t_gpu_done and
# 201 ms freeing them, against 71 ms of replay. MARKS_TRIM still refused some posts (copy differs 696, past the end 346),
# and those carry the slot's whole list.
# Why one slot holds so many: chain_post_soft_locked clears s.marks only when the slot is not inside a submit call
# (`if (!s.in_submit) s.marks.clear()`), and each submission inside the call appends its marks (the tail of
# Direct::submit and ~ChainInSubmit). So while a title call runs, every batch posted carries the marks of every job of
# the call so far, including jobs whose own entries an earlier batch already posted. Dropping those at the source is
# not simple: a held chain is submitted (and its marks appended) after its entries were pushed, so which marks belong
# to which entry is not known at the push. (c) counts how many entries a batch carries that an earlier batch of the same
# call already had.
#
# (a) sh451, word BC5_0451_MARKS_SHARED=1 (off in code; normal and lean): the replay reads the marks through gd(), a
#     pointer to the post's const vector (t_gd) when set, else t_gpu_done as before. Every chain-soft post of a batch
#     holds the same shared_ptr to the batch's list (or its trimmed one); nothing is copied or freed per post; the list
#     goes with the last post that holds it. A failed job reads an empty list as today. Every read of t_gpu_done between
#     oa451_allowed and the end of SoftCp::submit reads gd(); the writers (set_gpu_executed, alias_gpu_executed,
#     oa451_mark) are submit-time code and keep t_gpu_done. A submission made from inside a replay would put its marks
#     in t_gpu_done, which gd() does not read while t_gd is set (before c24 the replay saw them appended after its own);
#     none is known, named here.
# (b) mx451, word BC5_0451_MARKS_INDEX=1 (off in code; normal and lean; with (a)): a batch's whole list of 32 entries or
#     more gets an index once, at the push: the address boundaries of every entry, sorted, and for each elementary
#     interval the lowest position in the list of an entry that covers it (a sweep with the covering entries in a set
#     ordered by position). A lookup is a binary search and returns the entry the linear scan's first match returns
#     (the lowest position that covers the address), for gpu_packet_done, rs454_words and oa451_allowed.
#     BC5_0451_MARKS_INDEX_COMPARE=1 (normal only): every indexed lookup also runs the linear scan; differences are
#     counted (must be 0), lines at the first 16 and each power of two.
# (c) with POST_SPLIT=1 (normal only): per batch, the marks entries and how many of them an earlier batch of the same
#     submit call already carried; a line at each new maximum (at least twice the last).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. SoftCp: gd(), the index, the first-match lookup
old = "static thread_local std::vector<GpuDone> t_gpu_done; // the IB and its INDIRECT_BUFFER targets\n"
sub(old, old +
    "// exp 0451 (tags sh451, mx451, c24): see mksh451o.py\n"
    "static thread_local const std::vector<GpuDone>* t_gd = nullptr; // a post's shared marks, read in place of t_gpu_done\n"
    "static inline const std::vector<GpuDone>& gd() { return t_gd != nullptr ? *t_gd : t_gpu_done; }\n"
    "struct GdIndex {\n"
    "\tconst std::vector<GpuDone>* m = nullptr;\n"
    "\tstd::vector<const uint32_t*> b; // elementary interval starts, sorted\n"
    "\tstd::vector<int32_t>         w; // the lowest position covering [b[i], b[i + 1]), -1: none\n"
    "\tvoid build(const std::vector<GpuDone>& v) {\n"
    "\t\tm = &v;\n"
    "\t\tstd::vector<std::pair<const uint32_t*, int32_t>> ev; // (address, position + 1 at a start, -(position + 1) at an end)\n"
    "\t\tev.reserve(v.size() * 2);\n"
    "\t\tfor (size_t i = 0; i < v.size(); i++) {\n"
    "\t\t\tif (v[i].buf == nullptr || v[i].done.empty()) continue;\n"
    "\t\t\tev.push_back({v[i].buf, static_cast<int32_t>(i) + 1});\n"
    "\t\t\tev.push_back({v[i].buf + v[i].done.size(), -(static_cast<int32_t>(i) + 1)});\n"
    "\t\t}\n"
    "\t\tstd::sort(ev.begin(), ev.end(), [](const auto& x, const auto& y) { return std::less<const uint32_t*>()(x.first, y.first) || (x.first == y.first && x.second < y.second); }); // ends first\n"
    "\t\tstd::set<int32_t> on;\n"
    "\t\tfor (size_t k = 0; k < ev.size();) {\n"
    "\t\t\tconst uint32_t* a = ev[k].first;\n"
    "\t\t\tfor (; k < ev.size() && ev[k].first == a; k++) {\n"
    "\t\t\t\tif (ev[k].second < 0) on.erase(-ev[k].second - 1);\n"
    "\t\t\t\telse on.insert(ev[k].second - 1);\n"
    "\t\t\t}\n"
    "\t\t\tb.push_back(a);\n"
    "\t\t\tw.push_back(on.empty() ? -1 : *on.begin());\n"
    "\t\t}\n"
    "\t}\n"
    "\tconst GpuDone* find(const uint32_t* p) const {\n"
    "\t\tconst auto it = std::upper_bound(b.begin(), b.end(), p, std::less<const uint32_t*>());\n"
    "\t\tif (it == b.begin()) return nullptr;\n"
    "\t\tconst int32_t k = w[static_cast<size_t>(it - b.begin()) - 1];\n"
    "\t\treturn k < 0 ? nullptr : &(*m)[static_cast<size_t>(k)];\n"
    "\t}\n"
    "};\n"
    "static thread_local const GdIndex* t_gdi = nullptr; // the index of *t_gd, when it has one\n"
    "#ifndef BC5_LEAN\n"
    "static bool mx451_cmp() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_MARKS_INDEX_COMPARE\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag mx451): BC5_0451_MARKS_INDEX_COMPARE=%d (every indexed marks lookup also scans the list; differences must be 0)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static std::atomic<uint64_t> g_mx451_n {0}, g_mx451_diff {0};\n"
    "#endif\n"
    "static const GpuDone* gd_scan(const uint32_t* pkt) {\n"
    "\tfor (const auto& g: gd()) {\n"
    "#ifndef BC5_LEAN\n"
    "\t\tt_ir451_cmp++; // exp 0451 (tag ir451)\n"
    "#endif\n"
    "\t\tif (pkt >= g.buf && pkt < g.buf + g.done.size()) return &g;\n"
    "\t}\n"
    "\treturn nullptr;\n"
    "}\n"
    "// the first entry (lowest position) that covers pkt: by the index when the post has one, else by the scan\n"
    "static const GpuDone* gd_first(const uint32_t* pkt) {\n"
    "\tif (t_gdi == nullptr || t_gd == nullptr || t_gdi->m != t_gd) return gd_scan(pkt);\n"
    "\tconst GpuDone* g = t_gdi->find(pkt);\n"
    "#ifndef BC5_LEAN\n"
    "\tt_ir451_cmp++;\n"
    "\tif (mx451_cmp()) {\n"
    "\t\tg_mx451_n++;\n"
    "\t\tif (gd_scan(pkt) != g) {\n"
    "\t\t\tconst uint64_t k = ++g_mx451_diff;\n"
    "\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag mx451): COMPARE: the index and the scan differ at %p (#%\" PRIu64 \" of %\" PRIu64 \" lookups)\\n\", static_cast<const void*>(pkt), k, g_mx451_n.load());\n"
    "\t\t}\n"
    "\t}\n"
    "#endif\n"
    "\treturn g;\n"
    "}\n")
# gd_scan counts with t_ir451_cmp, declared before gpu_packet_done: move that declaration up
old = ("#ifndef BC5_LEAN\n"
       "static thread_local uint64_t t_ir451_pk = 0, t_ir451_chain = 0, t_ir451_call = 0, t_ir451_cmp = 0, t_ir451_ibns = 0; // exp 0451 (tag ir451): see mkir451l.py\n"
       "static thread_local int      t_ir451_depth = 0;\n"
       "#endif\n")
sub(old, "")
sub("// exp 0451 (tags sh451, mx451, c24): see mksh451o.py\n", old + "// exp 0451 (tags sh451, mx451, c24): see mksh451o.py\n")

# 2. the readers between oa451_allowed and the end of SoftCp::submit read gd()
a = t.index("static int oa451_allowed(const uint32_t* pkt) {")
b = t.index("// ---- experiment 0405 (tag gpu): the CPU test's seams")
region = t[a:b].replace("t_gpu_done", "gd()")
for bad in ("gd() =", "gd().push", "gd().clear", "gd().erase", "gd().insert", "gd().emplace", "auto& e: gd()", "auto& g: gd()) {\n\t\tg."):
    assert bad not in region, bad
# the first-match loops go through gd_first (the index or the scan): oa451_allowed, rs454_words, gpu_packet_done
loop = "\tfor (const auto& g: gd()) {\n\t\tif (pkt < g.buf || pkt >= g.buf + g.done.size()) continue;\n"
assert region.count(loop) == 2, region.count(loop)
region = region.replace(loop, "\tif (const GpuDone* gp = gd_first(pkt); gp != nullptr) { // exp 0451 (tag mx451): the first entry that covers pkt\n\t\tconst GpuDone& g = *gp;\n")
t = t[:a] + region + t[b:]
old = ("static bool gpu_packet_done(const uint32_t* pkt) {\n\tfor (const auto& g: gd()) {\n"
       "#ifndef BC5_LEAN\n\t\tt_ir451_cmp++; // exp 0451 (tag ir451)\n#endif\n"
       "\t\tif (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0;\n\t}\n\treturn false;\n}\n")
sub(old,
    "static bool gpu_packet_done(const uint32_t* pkt) {\n"
    "\tconst GpuDone* g = gd_first(pkt); // exp 0451 (tag mx451)\n"
    "\treturn g != nullptr && g->done[static_cast<size_t>(pkt - g->buf)] != 0;\n"
    "}\n")

# 3. Direct: the words, before sp451's normal-only block
old = "#ifndef BC5_LEAN\n// exp 0451 (tag sp451): TRIM outcomes and the post split\n"
sub(old,
    "static bool sh451_on() { // exp 0451 (tag sh451)\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_MARKS_SHARED\", \"a chain-soft post reads its batch's marks through a pointer: no copy and no free per post\");\n"
    "\treturn v;\n"
    "}\n"
    "static bool mx451_on() { // exp 0451 (tag mx451)\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_MARKS_INDEX\", \"a batch's marks list of 32 entries or more is indexed once; lookups by binary search, the scan's first match\");\n"
    "\treturn v;\n"
    "}\n"
    "#ifndef BC5_LEAN\n"
    "static std::atomic<size_t> g_sh451_top {0};\n"
    "#endif\n" + old)

# 4. ChainSlot: where the last batch of the call ended
old = "struct ChainSlot {\n"
sub(old, old + "\tsize_t sh451_seen = 0; // exp 0451 (tag sh451): marks entries an earlier batch of the same submit call carried\n")

# 5. chain_post_soft_locked: the batch's list and index, shared by its posts
old = "\tstruct Kept {\n\t\tChainSoft e;\n\t\tint       d;\n\t\tMarks     m;\n"
sub(old, "\tstruct Kept {\n\t\tChainSoft e;\n\t\tint       d;\n\t\tMarks     m;\n\t\tstd::shared_ptr<const SoftCp::GdIndex> ix; // exp 0451 (tag mx451): the index of m, when m is the batch's whole list\n")
old = "\t\tkeep.push_back({e, d, m ? m : full(), nb});\n"
sub(old,
    "\t\tif (m) keep.push_back({e, d, m, nullptr, nb});\n"
    "\t\telse keep.push_back({e, d, full(), all_ix(), nb});\n")
old = "\tauto full = [&]() -> Marks {\n"
sub(old,
    "\tstd::shared_ptr<const SoftCp::GdIndex> ix_all; // exp 0451 (tag mx451): built once, with the first post that carries the whole list\n"
    "\tbool ix_done = false;\n"
    "\tauto all_ix = [&]() -> std::shared_ptr<const SoftCp::GdIndex> {\n"
    "\t\tif (!ix_done) {\n"
    "\t\t\tix_done = true;\n"
    "\t\t\tif (sh451_on() && mx451_on() && all && all->size() >= 32) {\n"
    "\t\t\t\tauto x = std::make_shared<SoftCp::GdIndex>();\n"
    "\t\t\t\tx->build(*all);\n"
    "\t\t\t\tix_all = std::move(x);\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\treturn ix_all;\n"
    "\t};\n"
    "#ifndef BC5_LEAN\n"
    "\tif (sp451_on()) { // exp 0451 (tag sh451): (c) the marks an earlier batch of this submit call already carried\n"
    "\t\tconst size_t seen = std::min(s.sh451_seen, s.marks.size());\n"
    "\t\tsize_t       t0   = g_sh451_top.load();\n"
    "\t\tif (s.marks.size() >= 64 && s.marks.size() >= 2 * t0 && g_sh451_top.compare_exchange_strong(t0, s.marks.size()))\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag sh451): a batch of %zu soft entries carries %zu marks entries, %zu of them carried by an earlier batch of the same submit call (in a call now %d)\\n\",\n"
    "\t\t\t             s.soft.size(), s.marks.size(), seen, s.in_submit ? 1 : 0);\n"
    "\t}\n"
    "\ts.sh451_seen = s.in_submit ? s.marks.size() : 0;\n"
    "#endif\n" + old)
# the post: a pointer, or the copy as before
old = ("\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *k.m;\n")
sub(old,
    "\t\tstatic const std::vector<SoftCp::GpuDone> none;\n"
    "\t\tif (sh451_on()) { // exp 0451 (tag sh451): read in place\n"
    "\t\t\tSoftCp::t_gd  = failed ? &none : k.m.get();\n"
    "\t\t\tSoftCp::t_gdi = failed ? nullptr : k.ix.get();\n"
    "\t\t} else {\n"
    "\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *k.m;\n"
    "\t\t}\n")
old = ("\t\tconst size_t sp_ent = SoftCp::t_gpu_done.size();\n"
       "#endif\n"
       "\t\tSoftCp::t_gpu_done.clear();\n")
sub(old,
    "\t\tconst size_t sp_ent = SoftCp::gd().size();\n"
    "#endif\n"
    "\t\tSoftCp::t_gd  = nullptr; // exp 0451 (tag sh451)\n"
    "\t\tSoftCp::t_gdi = nullptr;\n"
    "\t\tSoftCp::t_gpu_done.clear();\n")

open(out, "wb").write(t.encode("utf-8"))
print("mksh451o: ok")
