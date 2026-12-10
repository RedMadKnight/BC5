#!/usr/bin/env python3
# exp 0454 (tag rs454): build d5 = d4 + the replay reads the job's own words, on the unit src/libs/bc5LleAgc.cpp
# (after mkd454.py and mkf454.py: 8528c1bf). Exact replacements; each must match once, or nothing is written.
#
# Why (RUNS.md, series F4 run X1): every CPU write of the second title's PushBuffer fence came from the soft CP's
# replay of dword 159 of a dcb of 1842, 199 or 186 dwords, marked 0 ("taken off the GPU"). rf454 had nothing to act
# on. At submit time these dcbs never carry a GPU release of the fence (lp439 "rel": 0 registrations in dcbs of those
# sizes; the GPU's end-marker releases sit at dword 410 or n-56 of dcbs of 466 dwords and more). And policy::filter
# has no rule that NOPs such a release (the table rewrites 0x49, it is not graphics-only, the label is mapped).
# survey() marks only packet starts, so mark 0 also means "not a packet start of the words the job was built from".
# The fourth title showed the same thing (exp 0451 u72a/u73): the title reuses its command memory, and the replay
# runs after the job's fence and reads the guest buffer as it is then. If the title has already written its next
# command buffer there, the replay walks the new words, under marks that were made for the old ones. The CPU then
# performs a newer job's release that the GPU had already run, late, after the GPU has written newer values: a
# step-back, and a freeze when it lands last.
#
# rs454, BC5_0454_REPLAY_SUBMITTED_WORDS=1 (the fix; off in code, on only with "1"; normal and lean):
# - Every marks entry (set_gpu_executed: the IB, each chain segment, fl439 segment, piece and nested IB target;
#   alias_gpu_executed: a piece's copy carried back to the guest address) keeps a copy of the guest words it was made
#   from, taken when the marks are made, right after the job's submission.
#   The CP has read the job by then; the title rewrites a command buffer only after its job is done.
# - execute() reads each packet from that copy wherever an entry covers the packet. These are the words the GPU image
#   and the marks were built from, so the packet boundaries, the marks and the packets agree.
#   - With no copy (no marks, a failed submission, the word off), or a packet running past its entry, the replay
#     reads the guest's words as before.
#   - Unchanged words give exactly today's replay. The host events (EOP interrupts, flips) fire for the job's own
#     packets.
# - One rule for both titles: the replay performs the packets of the job it replays, by the words that job was
#   submitted with. Whatever step put a packet on the GPU, its mark (1) belongs to those same words. The rule does not
#   depend on a new list of filter steps (os451 compares a hash per allow-listed packet; this replays the whole job
#   from the submitted words).
# Catcher (normal; the counts also in lean, without the line): the first 16 packets whose guest words differ from
#   the job's copy, then powers of two, one line each: the entry offset and size, the kind, the job's header against
#   the guest's header now, the mark.
#   lw454's cpu line gets " words-changed-since-submit" when the written packet's guest words differ from the job's.
#   With the word on, such a write comes from the job's words, not the guest's.
# usage: mkr454.py <bc5LleAgc.cpp after mkd454.py + mkf454.py> [--check]
import hashlib
import sys

path = sys.argv[1]
check = "--check" in sys.argv[2:]
src = open(path, "rb").read().decode("utf-8")
md5 = hashlib.md5(src.encode("utf-8")).hexdigest()[:8]
if md5 != "8528c1bf":
    sys.exit("mkr454: unit md5 %s, not 8528c1bf (d4 = bake 0453 + mkd454.py + mkf454.py)" % md5)
T = "\t"
R = []

# 1. lw454: the flag for the cpu line (file top, global, normal only)
R.append(("inline thread_local const char*     t_lw454_kind = nullptr;\n",
          "inline thread_local const char*     t_lw454_kind = nullptr;\n"
          "inline thread_local bool            t_lw454_chg  = false;   // exp 0454 (tag rs454): the packet's guest words differ from the job's\n", 1))

# 2. the switch, and the copy in every marks entry
R.append(("struct GpuDone {\n" + T + "const uint32_t*      buf;\n" + T + "std::vector<uint8_t> done;\n};\n",
          "// exp 0454 (tag rs454): see mkr454.py. BC5_0454_REPLAY_SUBMITTED_WORDS (std::getenv; off unless \"1\"; lean too)\n"
          "static bool rs454_on() {\n"
          + T + "static const bool v = [] {\n"
          + T + T + "const char* e = std::getenv(\"BC5_0454_REPLAY_SUBMITTED_WORDS\");\n"
          + T + T + "const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
          + T + T + "std::fprintf(stderr, \"[bc5] exp 0454 (tag rs454): BC5_0454_REPLAY_SUBMITTED_WORDS=%d (1: the soft CP replays a job from the words it was submitted with, not from the guest's memory as it is at the replay)\\n\", b ? 1 : 0);\n"
          + T + T + "return b;\n"
          + T + "}();\n"
          + T + "return v;\n"
          "}\n"
          "struct GpuDone {\n" + T + "const uint32_t*      buf;\n" + T + "std::vector<uint8_t> done;\n"
          + T + "std::shared_ptr<const std::vector<uint32_t>> words; // exp 0454 (tag rs454): the guest's words when the marks were made\n};\n", 1))
R.append((T + "t_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {",
          T + "if (rs454_on() && buf != nullptr && num_dwords != 0) g.words = std::make_shared<const std::vector<uint32_t>>(buf, buf + num_dwords); // exp 0454 (tag rs454)\n"
          + T + "t_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {", 1))
R.append((T + T + "t_gpu_done.erase(it);\n" + T + T + "t_gpu_done.push_back(std::move(h));\n",
          T + T + "if (rs454_on() && orig != nullptr && n != 0) h.words = std::make_shared<const std::vector<uint32_t>>(orig, orig + n); // exp 0454 (tag rs454): the guest's words of the piece\n"
          + T + T + "t_gpu_done.erase(it);\n" + T + T + "t_gpu_done.push_back(std::move(h));\n", 1))

# 3. the lookup: the job's words of the packet (the first entry covering it, as gpu_packet_done)
R.append(("static bool gpu_packet_done(const uint32_t* pkt) {\n"
          + T + "for (const auto& g: t_gpu_done) {\n"
          + T + T + "if (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0;\n"
          + T + "}\n" + T + "return false;\n}\n",
          "static bool gpu_packet_done(const uint32_t* pkt) {\n"
          + T + "for (const auto& g: t_gpu_done) {\n"
          + T + T + "if (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0;\n"
          + T + "}\n" + T + "return false;\n}\n"
          "// exp 0454 (tag rs454): the words the job was submitted with at `pkt`, or `pkt` (no entry, no copy, or the packet\n"
          "// runs past its entry). Counts the packets read from a copy and those whose guest words changed since.\n"
          "static std::atomic<uint64_t> g_rs454_read {0}, g_rs454_changed {0};\n"
          "static const uint32_t* rs454_words(const uint32_t* pkt) {\n"
          + T + "for (const auto& g: t_gpu_done) {\n"
          + T + T + "if (pkt < g.buf || pkt >= g.buf + g.done.size()) continue;\n"
          + T + T + "if (!g.words || g.words->size() != g.done.size()) return pkt;\n"
          + T + T + "const size_t    off = static_cast<size_t>(pkt - g.buf);\n"
          + T + T + "const uint32_t* w   = g.words->data() + off;\n"
          + T + T + "const uint32_t  h   = w[0];\n"
          + T + T + "size_t          len = 1;\n"
          + T + T + "if ((h >> 30u) == 3 || (h >> 30u) == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }\n"
          + T + T + "if (off + len > g.words->size()) return pkt;\n"
          + T + T + "g_rs454_read.fetch_add(1, std::memory_order_relaxed);\n"
          + T + T + "if (std::memcmp(w, pkt, len * sizeof(uint32_t)) != 0) {\n"
          + T + T + T + "const uint64_t k = g_rs454_changed.fetch_add(1, std::memory_order_relaxed) + 1;\n"
          "#ifndef BC5_LEAN\n"
          + T + T + T + "::t_lw454_chg = true;\n"
          + T + T + T + "if (k <= 16 || (k & (k - 1)) == 0)\n"
          + T + T + T + T + "std::fprintf(stderr, \"[bc5] exp 0454 (tag rs454): %llu of %llu replayed packets differ in the guest's memory from the words their job was submitted with; replayed from the job's words (this one: dword %zu of a %zu-dword entry, kind %s, job header 0x%08x, guest header now 0x%08x, mark %d)\\n\",\n"
          + T + T + T + T + "             static_cast<unsigned long long>(k), static_cast<unsigned long long>(g_rs454_read.load(std::memory_order_relaxed)), off, g.done.size(),\n"
          + T + T + T + T + "             t_cur_kind != nullptr ? t_cur_kind : \"?\", h, pkt[0], g.done[off] != 0 ? 1 : 0);\n"
          "#else\n"
          + T + T + T + "(void)k;\n"
          "#endif\n"
          + T + T + "}\n"
          + T + T + "return w;\n"
          + T + "}\n"
          + T + "return pkt;\n"
          "}\n", 1))

# 4. execute(): reset the lw454 flag, then read the packet from the job's words
R.append(("#ifndef BC5_LEAN // exp 0454 (tag lw454)\n" + T + T + "t_lw454_pkt = buf + i;\n",
          "#ifndef BC5_LEAN // exp 0454 (tag lw454)\n" + T + T + "t_lw454_chg = false; // exp 0454 (tag rs454)\n" + T + T + "t_lw454_pkt = buf + i;\n", 1))
R.append((T + T + "const uint32_t header = buf[i];\n"
          + T + T + "const uint32_t type   = header >> 30u;\n"
          + T + T + "uint32_t       len    = 1;\n"
          + T + T + "if (type == 3) {\n"
          + T + T + T + "const uint32_t count = (header >> 16u) & 0x3fffu;\n"
          + T + T + T + "len                  = count == 0x3fffu ? 1 : count + 2;\n"
          + T + T + T + "const uint32_t op    = (header >> 8u) & 0xffu;\n"
          + T + T + T + "const uint32_t* p    = buf + i;\n",
          T + T + "const uint32_t* const at = (mk != 2 && !t_replay_failed && rs454_on()) ? rs454_words(buf + i) : buf + i; // exp 0454 (tag rs454): the job's words\n"
          + T + T + "const uint32_t header = at[0];\n"
          + T + T + "const uint32_t type   = header >> 30u;\n"
          + T + T + "uint32_t       len    = 1;\n"
          + T + T + "if (type == 3) {\n"
          + T + T + T + "const uint32_t count = (header >> 16u) & 0x3fffu;\n"
          + T + T + T + "len                  = count == 0x3fffu ? 1 : count + 2;\n"
          + T + T + T + "const uint32_t op    = (header >> 8u) & 0xffu;\n"
          + T + T + T + "const uint32_t* p    = at;\n", 1))

# 5. lw454's cpu line names a write from changed guest words
R.append(("t_lw454_gpu == 4 ? \"mark-missing-in-cpu-ib\" : \"unmarked-replay\"); // exp 0454 (tag rf454)\n",
          "t_lw454_gpu == 4 ? \"mark-missing-in-cpu-ib\" : \"unmarked-replay\", t_lw454_chg ? \" words-changed-since-submit\" : \"\"); // exp 0454 (tags rf454, rs454)\n", 1))
R.append(("dwords at %ld packet %s\\n\", timing_now(), addr, value, site,\n",
          "dwords at %ld packet %s%s\\n\", timing_now(), addr, value, site,\n", 1))

bad = []
for old, new, k in R:
    c = src.count(old)
    if c != k:
        bad.append((c, old.splitlines()[0][:100]))
if bad:
    for c, o in bad:
        print("mkr454: %d matches (want 1): %s" % (c, o))
    sys.exit(1)
for old, new, k in R:
    src = src.replace(old, new)
print("mkr454: %d replacements ok; new md5 %s" % (len(R), hashlib.md5(src.encode("utf-8")).hexdigest()[:8]))
if not check:
    open(path, "wb").write(src.encode("utf-8"))
