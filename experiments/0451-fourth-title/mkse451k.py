# BC5 exp 0451 (tags se451, co451, c20): fewer soft-CP replay posts. Unit (src/libs/bc5LleAgc.cpp) after mkpc451j.py.
# usage: python3 -I mkse451k.py <bc5LleAgc.cpp after mkpc451j.py> <out>
#
# c18n: the graphics completion queue held 2038 posts behind 11 gfx jobs (about 185 per job), run in order on one thread
# busy ~970 ms a second; the fences behind them waited, the 32 gfx slots filled and the title's next gfx submit waited.
# The posts that repeat inside a job are the soft-CP replays: one per chain-slot soft entry (chain_post_soft_locked),
# one per pending soft buffer (soft_posts_end), one per submitted buffer (submit_raw). On the console the CP runs these
# packets in-stream; there is no host work at all. With oa451 (BC5_0451_REPLAY_ONLY_OFFGPU=1) a replay performs only
# what BC5's filter took off the GPU (marks 2 and 3); every other packet is "done" (the GPU's).
#
# (1) se451, word BC5_0451_SKIP_EMPTY_REPLAY=1 (off in code; normal and lean): no post at all for a guest buffer whose
#     replay would do nothing. "Nothing" is decided at the post site from the post's own marks and the buffer's words:
#     - oa451 is on, the marks are not empty, the buffer is the guest's (no host-made copy, no exp 0417 number);
#     - every packet header walks inside the buffer (types 0, 2, 3; a type-1 header keeps the post);
#     - no packet has mark 2 or 3 (taken off the GPU: oa451 would perform it on the CPU) -> no CPU write, copy,
#       atomic, semaphore, conditional write, and no soft-CP wait (a WAIT_REG_MEM with mark 0/1 is "done": the replay
#       does not poll it);
#     - no RELEASE_MEM / EVENT_WRITE_EOP with interrupt bits (INT_SEL, dword 2 / dword 3 bits 26:24): the replay
#       delivers that EOP event to the title (eo448_deliver) also when the GPU ran the packet: kept;
#     - no INDIRECT_BUFFER / INDIRECT_BUFFER_CNST (the replay follows a link even when done: its target is not walked
#       here: kept) and no COND_EXEC (changes the walk: kept).
#     Effects of a dropped post, each not needed: SoftCp::submit's counters (g_submits, g_packets, g_skipped), the
#     p109/lb451/mg451/oa451/c109 census lines (diagnostics); t_cur_buf/n/kind (names for wait lines: no wait runs);
#     t_sh (SET_SH_REG state read only by record_dispatch's dumps, BC5_DIRECT dump dir); record_dispatch (the same
#     dumps); bk451::release (a diagnostic's candidate pages); r3gpu's REWIND catch (a diagnostic word); the frame
#     profile's post count. Not covered: a submission that later fails (the replay "in full after a failed
#     submission"): a failed job ends the run through the fault record (ex448b) or a ring reset; named, not handled.
#     Opcodes and bits: the unit's IT_* constants (Mesa src/amd/common/sid.h PKT3_*, as cited where they are defined);
#     INT_SEL bits 26:24 as release_mem()/event_write_eop() read them (exp 0439 tag ae439).
# (2) co451, word BC5_0451_CHAIN_ONE_POST=1 (off in code; normal and lean): a chain slot's soft entries go in one post
#     that replays them in the same order (instead of one post each). With (1) on too, the skipped entries are left out.
# (3) compare, word BC5_0451_SKIP_COMPARE=1 (normal only, with (1)): a buffer (1) would skip is still posted, as a shadow;
#     its replay counts every packet it performs on the CPU (not done, not NOP/SET_SH/DISPATCH/REWIND) and every EOP
#     event it delivers; any shadow with a count above 0 is a line ("would have done work"): must be 0. The behaviour with
#     compare on equals (1) off.
# (4) mt451, word BC5_0451_MARKS_TRIM=1 (off in code; normal and lean), added after c19t4: a chain replay post carries
#     only the marks entries that overlap its own buffer, in their order (gpu_packet_done's first match for a packet in
#     the buffer is among them, so the replay sees the same marks); a buffer with an IB (the replay follows the link) or
#     with no overlapping entry, and a host-made buffer, still get every mark. Why: c19t4 at 125 s, after a burst of
#     2740 graphics-class posts in one second, every chain-soft post cost about 50 ms whatever its content (3-dword
#     posts with no packet too), against 0.1-0.3 ms before; ring-pass posts on the compute queues stayed fast. Each post
#     copies the slot's whole marks vector (chain_post_soft_locked; the marks are not cleared while a submit call is
#     open, so they grow with the call's pieces): a cost per post that grows with the marks. A hypothesis; (5) measures it.
# (5) mc451, word BC5_0451_MARKS_COUNT=1 (normal only): a line at each new power-of-two maximum of a chain slot's marks
#     entries at its posts (entries, KiB, soft entries, inside a submit call).
# Lines (normal): se451 decisions at the 1st, 2nd, 4th, ... skip: skipped, kept by reason, compare shadows and bad ones.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. SoftCp: the shadow's effect count
old = "static thread_local int t_ch451 = -1; // the completion queue this thread serves (32 + index: that queue's post runner)\n"
sub(old, old + "static thread_local uint32_t t_se451_eff = 0; // exp 0451 (tag se451, c20): packets a replay performed on the CPU and EOP events it delivered\n")
old = "\t\t\tif (!done) c109_note(op, p, len); // exp 0439 (tag p109): the census of packets executed on the CPU\n"
sub(old, old + "\t\t\tif (!done && op != IT_NOP && op != IT_SET_SH_REG && op != IT_SET_SH_REG_INDEX && op != IT_DISPATCH_DIRECT && op != IT_DISPATCH_INDIRECT && op != IT_REWIND) t_se451_eff++; // exp 0451 (tag se451): NOP, SET_SH_REG(_INDEX), DISPATCH_*, REWIND are state or nothing\n")
old = "\teo451_count(t_compute_ring); // exp 0451 (u85, tag eo451): every release-driven EOP, both delivery paths\n"
sub(old, old + "#ifndef BC5_LEAN\n\tt_se451_eff++; // exp 0451 (tag se451): an EOP event delivered\n#endif\n")

# 2. the decision, before chain_post_soft_locked
old = "static void chain_post_soft_locked(ChainSlot& s) {\n"
sub(old,
    "// exp 0451 (tags se451, co451, c20): see mkse451k.py\n"
    "static bool se451_word(const char* name, const char* line) {\n"
    "\tconst char* e = std::getenv(name);\n"
    "\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag se451): %s=%d (%s)\\n\", name, b ? 1 : 0, line);\n"
    "#else\n"
    "\t(void)line;\n"
    "#endif\n"
    "\treturn b;\n"
    "}\n"
    "static bool se451_on() {\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_SKIP_EMPTY_REPLAY\", \"no post for a guest buffer whose soft-CP replay would perform nothing: no off-GPU packet, no interrupt EOP, no IB or COND_EXEC\");\n"
    "\treturn v;\n"
    "}\n"
    "static bool co451_on() {\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_CHAIN_ONE_POST\", \"a chain slot's soft entries replayed in one post, in order\");\n"
    "\treturn v;\n"
    "}\n"
    "#ifndef BC5_LEAN\n"
    "static bool se451_cmp() {\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_SKIP_COMPARE\", \"what SKIP_EMPTY_REPLAY would skip is posted as a shadow and its CPU work counted: must be 0\");\n"
    "\treturn v;\n"
    "}\n"
    "static std::atomic<uint64_t> g_se451_skip {0}, g_se451_keep[6] {}, g_se451_shadow {0}, g_se451_bad {0};\n"
    "static void se451_shadow_done(const char* kind, const uint32_t* dwords, uint32_t n) {\n"
    "\tg_se451_shadow++;\n"
    "\tif (SoftCp::t_se451_eff == 0) return;\n"
    "\tconst uint64_t k = ++g_se451_bad;\n"
    "\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag se451): COMPARE: a replay SKIP_EMPTY_REPLAY would have dropped did work: %s %u dwords at %p, %u packets or events (#%\" PRIu64 \" of %\" PRIu64 \" shadows)\\n\",\n"
    "\t\t             kind != nullptr ? kind : \"?\", n, static_cast<const void*>(dwords), SoftCp::t_se451_eff, k, g_se451_shadow.load());\n"
    "}\n"
    "#endif\n"
    "#ifndef BC5_LEAN\n"
    "static bool mc451_on() {\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_MARKS_COUNT\", \"the size of a chain slot's GPU-done marks at its replay posts: entries and bytes, a line at each new power-of-two maximum\");\n"
    "\treturn v;\n"
    "}\n"
    "#endif\n"
    "static bool mt451_on() {\n"
    "\tstatic const bool v = se451_word(\"BC5_0451_MARKS_TRIM\", \"a chain replay post carries only the marks of its own buffer (every mark when it has an IB or no covering mark)\");\n"
    "\treturn v;\n"
    "}\n"
    "// the marks entries that overlap [buf, buf + n), in their order: gpu_packet_done's first match for a packet in the\n"
    "// buffer is the first of these, so a lookup or a replay that uses only these sees the same marks\n"
    "static void se451_overlap(const std::vector<SoftCp::GpuDone>& m, const uint32_t* buf, uint32_t n, std::vector<const SoftCp::GpuDone*>& o) {\n"
    "\to.clear();\n"
    "\tfor (const auto& g: m)\n"
    "\t\tif (g.buf < buf + n && buf < g.buf + g.done.size()) o.push_back(&g);\n"
    "}\n"
    "static uint8_t se451_mark(const std::vector<const SoftCp::GpuDone*>& o, const uint32_t* pkt) {\n"
    "\tfor (const auto* g: o)\n"
    "\t\tif (pkt >= g->buf && pkt < g->buf + g->done.size()) return g->done[static_cast<size_t>(pkt - g->buf)];\n"
    "\treturn 0;\n"
    "}\n"
    "// true: the buffer has a link the replay follows (IB, IB_CNST) or a header that does not walk\n"
    "static bool se451_links(const uint32_t* buf, uint32_t n) {\n"
    "\tfor (uint32_t i = 0; i < n;) {\n"
    "\t\tconst uint32_t h = buf[i], ty = h >> 30u;\n"
    "\t\tuint32_t       len = 1;\n"
    "\t\tif (ty == 3u) {\n"
    "\t\t\tconst uint32_t c  = (h >> 16u) & 0x3fffu;\n"
    "\t\t\tconst uint32_t op = (h >> 8u) & 0xffu;\n"
    "\t\t\tlen = c == 0x3fffu ? 1 : c + 2;\n"
    "\t\t\tif (i + len > n || op == SoftCp::IT_INDIRECT_BUFFER || op == SoftCp::IT_INDIRECT_BUFFER_CNST) return true;\n"
    "\t\t} else if (ty == 0u) {\n"
    "\t\t\tlen = ((h >> 16u) & 0x3fffu) + 2u;\n"
    "\t\t} else if (ty != 2u) {\n"
    "\t\t\treturn true;\n"
    "\t\t}\n"
    "\t\ti += len;\n"
    "\t}\n"
    "\treturn false;\n"
    "}\n"
    "// 0: the replay would perform nothing; else why it is kept: 1 a packet off the GPU, 2 an interrupt EOP, 3 IB or COND_EXEC,\n"
    "// 4 a header that does not walk, 5 not applicable (oa451 off, no covering marks, a host-made buffer)\n"
    "static int se451_why(const uint32_t* buf, uint32_t n, const std::vector<const SoftCp::GpuDone*>& o, bool host) {\n"
    "\tif (!SoftCp::oa451_on() || o.empty() || host || buf == nullptr || n == 0) return 5;\n"
    "\tfor (uint32_t i = 0; i < n;) {\n"
    "\t\tconst uint32_t h = buf[i], ty = h >> 30u;\n"
    "\t\tuint32_t       len = 1;\n"
    "\t\tif (ty == 3u) {\n"
    "\t\t\tconst uint32_t c  = (h >> 16u) & 0x3fffu;\n"
    "\t\t\tconst uint32_t op = (h >> 8u) & 0xffu;\n"
    "\t\t\tlen = c == 0x3fffu ? 1 : c + 2;\n"
    "\t\t\tif (i + len > n) return 4;\n"
    "\t\t\tif (se451_mark(o, buf + i) >= 2) return 1;\n"
    "\t\t\tif (op == SoftCp::IT_RELEASE_MEM && len > 2 && ((buf[i + 2] >> 24u) & 7u) != 0) return 2;\n"
    "\t\t\tif (op == SoftCp::IT_EVENT_WRITE_EOP && len > 3 && ((buf[i + 3] >> 24u) & 7u) != 0) return 2;\n"
    "\t\t\tif (op == SoftCp::IT_INDIRECT_BUFFER || op == SoftCp::IT_INDIRECT_BUFFER_CNST || op == SoftCp::IT_COND_EXEC) return 3;\n"
    "\t\t} else if (ty == 0u) {\n"
    "\t\t\tlen = ((h >> 16u) & 0x3fffu) + 2u;\n"
    "\t\t} else if (ty != 2u) {\n"
    "\t\t\treturn 4;\n"
    "\t\t}\n"
    "\t\ti += len;\n"
    "\t}\n"
    "\treturn 0;\n"
    "}\n"
    "// 0 post as before, 1 no post, 2 post as a compare shadow (normal only)\n"
    "static int se451_decide(const uint32_t* buf, uint32_t n, const std::vector<SoftCp::GpuDone>& m, bool host) {\n"
    "\tif (!se451_on()) return 0;\n"
    "\tstatic thread_local std::vector<const SoftCp::GpuDone*> o;\n"
    "\tse451_overlap(m, buf, n, o);\n"
    "\tconst int w = se451_why(buf, n, o, host);\n"
    "#ifndef BC5_LEAN\n"
    "\tif (w != 0) {\n"
    "\t\tg_se451_keep[w]++;\n"
    "\t\treturn 0;\n"
    "\t}\n"
    "\tconst uint64_t k = ++g_se451_skip;\n"
    "\tif ((k & (k - 1)) == 0)\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag se451): %\" PRIu64 \" replays with nothing to do%s; kept: off-GPU packet %\" PRIu64 \", interrupt EOP %\" PRIu64 \", IB or COND_EXEC %\" PRIu64 \", unwalkable %\" PRIu64 \", not applicable %\" PRIu64 \"; compare shadows %\" PRIu64 \", with work %\" PRIu64 \"\\n\",\n"
    "\t\t             k, se451_cmp() ? \" (posted as compare shadows)\" : \" (not posted)\", g_se451_keep[1].load(), g_se451_keep[2].load(), g_se451_keep[3].load(), g_se451_keep[4].load(), g_se451_keep[5].load(),\n"
    "\t\t             g_se451_shadow.load(), g_se451_bad.load());\n"
    "\treturn se451_cmp() ? 2 : 1;\n"
    "#else\n"
    "\treturn w == 0 ? 1 : 0;\n"
    "#endif\n"
    "}\n" + old)

# 3. chain_post_soft_locked: the decision per entry, the marks each post carries, one post per slot with co451
old = ("\tauto marks = std::make_shared<std::vector<SoftCp::GpuDone>>(s.marks);\n"
       "\tfor (const ChainSoft& e: s.soft) {\n"
       "\t\tPC451_TAG(\"chain-soft\", e.kind, e.dwords, e.n);\n"
       "\t\tpost([e, marks](bool failed) {\n"
       "\t\t\tif (failed) journal(\"soft-cp: %s %u dwords at %p replayed in full after a failed submission\\n\", e.kind, e.n, static_cast<const void*>(e.dwords));\n"
       "\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n"
       "\t\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
       "\t\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417\n"
       "\t\t\tSoftCp::submit(e.dwords, e.n, e.kind);\n"
       "\t\t\tSoftCp::t_gpu_done.clear();\n"
       "\t\t});\n"
       "\t}\n")
sub(old,
    "\tusing Marks = std::shared_ptr<const std::vector<SoftCp::GpuDone>>;\n"
    "\tMarks all; // every mark of the slot, copied once, when a post needs it (as before c20: always)\n"
    "\tauto full = [&]() -> Marks {\n"
    "\t\tif (!all) all = std::make_shared<const std::vector<SoftCp::GpuDone>>(s.marks);\n"
    "\t\treturn all;\n"
    "\t};\n"
    "#ifndef BC5_LEAN\n"
    "\tif (mc451_on()) { // exp 0451 (tag mc451)\n"
    "\t\tstatic std::atomic<size_t> top {0};\n"
    "\t\tsize_t bytes = 0;\n"
    "\t\tfor (const auto& g: s.marks) bytes += g.done.size() + (g.words ? g.words->size() * 4 : 0) + g.os.size() * 16;\n"
    "\t\tsize_t t0 = top.load();\n"
    "\t\tif (s.marks.size() > t0 && s.marks.size() >= 8 && (s.marks.size() & (s.marks.size() - 1)) == 0 && top.compare_exchange_strong(t0, s.marks.size()))\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag mc451): a chain slot posts %zu soft entries with %zu marks entries (%zu KiB; in a submit call %d); each post copied them all before c20\\n\",\n"
    "\t\t\t             s.soft.size(), s.marks.size(), bytes / 1024, s.in_submit ? 1 : 0);\n"
    "\t}\n"
    "#endif\n"
    "\tstruct Kept {\n"
    "\t\tChainSoft e;\n"
    "\t\tint       d;\n"
    "\t\tMarks     m;\n"
    "\t};\n"
    "\tstd::vector<Kept> keep; // exp 0451 (tags se451, co451, mt451): the entries posted, each with its decision and its marks\n"
    "\tkeep.reserve(s.soft.size());\n"
    "\tstd::vector<const SoftCp::GpuDone*> o;\n"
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
    "\t}\n"
    "\tauto one = [](const Kept& k, bool failed) {\n"
    "\t\tconst ChainSoft& e = k.e;\n"
    "\t\tif (failed) journal(\"soft-cp: %s %u dwords at %p replayed in full after a failed submission\\n\", e.kind, e.n, static_cast<const void*>(e.dwords));\n"
    "\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *k.m;\n"
    "\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
    "\t\tif (e.pub != 0) eop_stat_callback(e.pub); // exp 0417\n"
    "#ifndef BC5_LEAN\n"
    "\t\tSoftCp::t_se451_eff = 0;\n"
    "#endif\n"
    "\t\tSoftCp::submit(e.dwords, e.n, e.kind);\n"
    "#ifndef BC5_LEAN\n"
    "\t\tif (k.d == 2) se451_shadow_done(e.kind, e.dwords, e.n); // exp 0451 (tag se451)\n"
    "#endif\n"
    "\t\tSoftCp::t_gpu_done.clear();\n"
    "\t};\n"
    "\tif (co451_on() && keep.size() > 1) { // exp 0451 (tag co451): one post for the slot's entries, in order\n"
    "\t\tauto ks = std::make_shared<const std::vector<Kept>>(std::move(keep));\n"
    "\t\tPC451_TAG(\"chain-soft-one\", ks->front().e.kind, ks->front().e.dwords, ks->front().e.n);\n"
    "\t\tpost([ks, one](bool failed) {\n"
    "\t\t\tfor (const Kept& k: *ks) one(k, failed);\n"
    "\t\t});\n"
    "\t} else {\n"
    "\t\tfor (Kept& k: keep) {\n"
    "\t\t\tPC451_TAG(\"chain-soft\", k.e.kind, k.e.dwords, k.e.n);\n"
    "\t\t\tpost([k = std::move(k), one](bool failed) { one(k, failed); });\n"
    "\t\t}\n"
    "\t}\n")

# 4. soft_posts_end
old = ("\t\tif (s.post) {\n"
       "\t\t\tPC451_TAG(\"soft-pending\", s.kind, s.dwords, s.n);\n"
       "\t\t\tDirect::post([s, marks](bool failed) {\n"
       "\t\t\t\tif (failed) Direct::journal(\"soft-cp: %s %u dwords at %p replayed in full after a failed submission\\n\", s.kind, s.n, static_cast<const void*>(s.dwords));\n"
       "\t\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n"
       "\t\t\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
       "\t\t\t\tSoftCp::submit(s.dwords, s.n, s.kind);\n"
       "\t\t\t\tSoftCp::t_gpu_done.clear();\n"
       "\t\t\t});\n")
sub(old,
    "\t\tif (s.post) {\n"
    "\t\t\tconst int d = Direct::se451_decide(s.dwords, s.n, *marks, false); // exp 0451 (tag se451)\n"
    "\t\t\tif (d == 1) continue;\n"
    "\t\t\tPC451_TAG(\"soft-pending\", s.kind, s.dwords, s.n);\n"
    "\t\t\tDirect::post([s, marks, d](bool failed) {\n"
    "\t\t\t\tif (failed) Direct::journal(\"soft-cp: %s %u dwords at %p replayed in full after a failed submission\\n\", s.kind, s.n, static_cast<const void*>(s.dwords));\n"
    "\t\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;\n"
    "\t\t\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\tSoftCp::t_se451_eff = 0;\n"
    "#endif\n"
    "\t\t\t\tSoftCp::submit(s.dwords, s.n, s.kind);\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\t\tif (d == 2) Direct::se451_shadow_done(s.kind, s.dwords, s.n); // exp 0451 (tag se451)\n"
    "#else\n"
    "\t\t\t\t(void)d;\n"
    "#endif\n"
    "\t\t\t\tSoftCp::t_gpu_done.clear();\n"
    "\t\t\t});\n")

# 5. submit_raw
old = ("\t\tauto marks = std::move(SoftCp::t_gpu_done);\n"
       "\t\tSoftCp::t_gpu_done.clear();\n"
       "\t\tPC451_TAG(\"submit-raw\", kind, dwords, num);\n"
       "\t\tDirect::post([dwords, num, kind, marks = std::move(marks)](bool failed) mutable {\n"
       "\t\t\tif (failed) Direct::journal(\"soft-cp: %s %u dwords at %p replayed in full after a failed submission\\n\", kind, num, static_cast<const void*>(dwords));\n"
       "\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);\n"
       "\t\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
       "\t\t\tSoftCp::submit(dwords, num, kind);\n"
       "\t\t\tSoftCp::t_gpu_done.clear();\n"
       "\t\t});\n")
sub(old,
    "\t\tauto marks = std::move(SoftCp::t_gpu_done);\n"
    "\t\tSoftCp::t_gpu_done.clear();\n"
    "\t\tconst int d = Direct::se451_decide(dwords, num, marks, false); // exp 0451 (tag se451)\n"
    "\t\tif (d == 1) return;\n"
    "\t\tPC451_TAG(\"submit-raw\", kind, dwords, num);\n"
    "\t\tDirect::post([dwords, num, kind, d, marks = std::move(marks)](bool failed) mutable {\n"
    "\t\t\tif (failed) Direct::journal(\"soft-cp: %s %u dwords at %p replayed in full after a failed submission\\n\", kind, num, static_cast<const void*>(dwords));\n"
    "\t\t\tSoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);\n"
    "\t\t\tSoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\tSoftCp::t_se451_eff = 0;\n"
    "#endif\n"
    "\t\t\tSoftCp::submit(dwords, num, kind);\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\tif (d == 2) Direct::se451_shadow_done(kind, dwords, num); // exp 0451 (tag se451)\n"
    "#else\n"
    "\t\t\t(void)d;\n"
    "#endif\n"
    "\t\t\tSoftCp::t_gpu_done.clear();\n"
    "\t\t});\n")

open(out, "wb").write(t.encode("utf-8"))
print("mkse451k: ok")
