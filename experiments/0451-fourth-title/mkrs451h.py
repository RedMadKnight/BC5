# BC5 exp 0451 (tag rs454 port): u78's unit part, src/libs/bc5LleAgc.cpp, after mksd451h.py.
# usage: python3 -I mkrs451h.py <bc5LleAgc.cpp> <out>
#
# The port of exp 0454's rs454 (wt0454 experiments/0454-split-completion-queues/d/mkr454.py, build d5), with the same
# word, so one word serves both experiments: BC5_0454_REPLAY_SUBMITTED_WORDS=1 (fix, off in code, normal and lean).
# Every marks entry (set_gpu_executed, alias_gpu_executed) keeps a copy of the guest words it was made from, and the
# soft CP's execute() reads each packet from that copy, not from guest memory the title may have rewritten since.
# Catcher (normal; the counts in lean too): the first 16 packets whose guest words differ from the job's copy, then
# powers of two. lw454 is not ported: its lines come with exp 0454's mkd454.py/mkf454.py, which this chain lacks.
#
# Differences from mkr454.py, for this chain (oa451, os451, on451, rn451, nr451/ns451 in-place pieces):
# - mkr454's `mk != 2` (rf454's "mark missing" state) does not exist here; the condition is the rest of it.
# - The copy is NOT used where the GPU read guest memory after the submit, and the replay must follow what the GPU
#   followed: inside an rn451 native REWIND range (t_rn451_nest > 0), for a packet in a piece run in place
#   (nr451/ns451), and for every REWIND (0x59) and INDIRECT_BUFFER/CHAIN (0x3f) packet (the title sets VALID and
#   writes the CHAIN about 6 ms after the submit, u76a). There the replay reads the guest's words as before.
#   oa451/on451 decide from the packet's address (marks, os451's table), so they are unchanged; os451's same-words
#   check is off in the u78 words (BC5_0451_REPLAY_SAME_WORDS=0).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
T = "\t"


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# 1. the switch, and the copy in every marks entry
OS = T + "std::map<uint32_t, std::pair<uint32_t, uint8_t>> os; // exp 0451 (tag os451): offset -> (words' hash, reason) at filter time\n"
sub("struct GpuDone {\n" + T + "const uint32_t*      buf;\n" + T + "std::vector<uint8_t> done;\n" + OS,
    "// exp 0454 (tag rs454, ported by exp 0451's mkrs451h.py). BC5_0454_REPLAY_SUBMITTED_WORDS (off unless \"1\"; lean too)\n"
    "static bool rs454_on() {\n"
    + T + "static const bool v = [] {\n"
    + T + T + "const char* e = std::getenv(\"BC5_0454_REPLAY_SUBMITTED_WORDS\");\n"
    + T + T + "const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    + T + T + "std::fprintf(stderr, \"[bc5] exp 0454 (tag rs454): BC5_0454_REPLAY_SUBMITTED_WORDS=%d (1: the soft CP replays a job from the words it was submitted with, not from the guest's memory as it is at the replay; exp 0451's port: not in native REWIND ranges, in-place pieces, REWIND or CHAIN packets)\\n\", b ? 1 : 0);\n"
    + T + T + "return b;\n"
    + T + "}();\n"
    + T + "return v;\n"
    "}\n"
    "struct GpuDone {\n" + T + "const uint32_t*      buf;\n" + T + "std::vector<uint8_t> done;\n" + OS
    + T + "std::shared_ptr<const std::vector<uint32_t>> words; // exp 0454 (tag rs454): the guest's words when the marks were made\n")
sub(T + "t_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {",
    T + "if (rs454_on() && buf != nullptr && num_dwords != 0) g.words = std::make_shared<const std::vector<uint32_t>>(buf, buf + num_dwords); // exp 0454 (tag rs454)\n"
    + T + "t_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {")
sub(T + T + "t_gpu_done.erase(it);\n" + T + T + "t_gpu_done.push_back(std::move(h));\n",
    T + T + "if (rs454_on() && orig != nullptr && n != 0) h.words = std::make_shared<const std::vector<uint32_t>>(orig, orig + n); // exp 0454 (tag rs454): the guest's words of the piece\n"
    + T + T + "t_gpu_done.erase(it);\n" + T + T + "t_gpu_done.push_back(std::move(h));\n")

# every GpuDone initializer names the new member (no missing-field warning)
sub("GpuDone g {buf, std::vector<uint8_t>(num_dwords, 0), {}};", "GpuDone g {buf, std::vector<uint8_t>(num_dwords, 0), {}, {}};")
sub("GpuDone h {orig, std::vector<uint8_t>(n, 0), {}};", "GpuDone h {orig, std::vector<uint8_t>(n, 0), {}, {}};")
sub("GpuDone {buf, std::vector<uint8_t>(n, 0), {}}", "GpuDone {buf, std::vector<uint8_t>(n, 0), {}, {}}")

# 2. the lookup
sub("static bool gpu_packet_done(const uint32_t* pkt) {\n"
    + T + "for (const auto& g: t_gpu_done) {\n"
    + T + T + "if (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0;\n"
    + T + "}\n" + T + "return false;\n}\n",
    "static bool gpu_packet_done(const uint32_t* pkt) {\n"
    + T + "for (const auto& g: t_gpu_done) {\n"
    + T + T + "if (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0;\n"
    + T + "}\n" + T + "return false;\n}\n"
    "// exp 0454 (tag rs454): the words the job was submitted with at `pkt`, or `pkt` (no entry, no copy, the packet runs\n"
    "// past its entry). u79: control-flow packets are chosen by the copied header only (rs454_live).\n"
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
    "}\n"
    "// exp 0451 (u79, tag rs454): a REWIND or INDIRECT_BUFFER/CHAIN whose COPIED header says so is read live, once, into\n"
    "// t_rs454_live (the title writes VALID and the CHAIN after the submit; the CP followed the live words). Taken only\n"
    "// if the guest's header at that place is still the copied one; otherwise the copy's words are used.\n"
    "static thread_local uint32_t t_rs454_live[8];\n"
    "static std::atomic<uint64_t> g_rs454_live {0}, g_rs454_live_other {0}, g_rs454_link_bad {0};\n"
    "static const uint32_t* rs454_live(const uint32_t* w, const uint32_t* pkt) {\n"
    + T + "if (w == pkt) return w;\n"
    + T + "const uint32_t h = w[0];\n"
    + T + "if ((h >> 30u) != 3) return w;\n"
    + T + "const uint32_t op = (h >> 8u) & 0xffu;\n"
    + T + "if (op != 0x59u && op != 0x3fu && op != 0x33u) return w;\n"
    + T + "const uint32_t c = (h >> 16u) & 0x3fffu, len = c == 0x3fffu ? 1 : c + 2;\n"
    + T + "if (len > 8) return w;\n"
    + T + "for (uint32_t k = 0; k < len; k++) t_rs454_live[k] = reinterpret_cast<const volatile uint32_t*>(pkt)[k];\n"
    + T + "if (t_rs454_live[0] != h) {\n"
    + T + T + "g_rs454_live_other.fetch_add(1, std::memory_order_relaxed);\n"
    + T + T + "return w;\n"
    + T + "}\n"
    + T + "g_rs454_live.fetch_add(1, std::memory_order_relaxed);\n"
    + T + "return t_rs454_live;\n"
    "}\n"
    "// exp 0451 (u79, tag rs454): with rs454 on, an INDIRECT_BUFFER/CHAIN is followed only if it is a written link: its\n"
    "// target mapped for the GPU (Direct::lw448_gpu_mapped). Address 0 or size 0 stays indirect_buffer's own rule (not\n"
    "// followed, the walk goes on), as before rs454.\n"
    "static bool rs454_link_ok(const uint32_t* p) {\n"
    + T + "const uint64_t a    = addr64(p[1], p[2], 0xffu);\n"
    + T + "const uint32_t size = p[3] & 0xfffffu;\n"
    + T + "if (a == 0 || size == 0) return true;\n"
    + T + "if (Direct::lw448_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) return true;\n"
    + T + "const uint64_t k = g_rs454_link_bad.fetch_add(1, std::memory_order_relaxed) + 1;\n"
    "#ifndef BC5_LEAN\n"
    + T + "if (k <= 16 || (k & (k - 1)) == 0)\n"
    + T + T + "std::fprintf(stderr, \"[bc5] exp 0451 (tag rs454): %llu links not followed in the replay: target 0x%llx, %u dwords, not mapped for the GPU (live reads %llu, guest header changed %llu)\\n\",\n"
    + T + T + "             static_cast<unsigned long long>(k), static_cast<unsigned long long>(a), size, static_cast<unsigned long long>(g_rs454_live.load()), static_cast<unsigned long long>(g_rs454_live_other.load()));\n"
    "#else\n"
    + T + "(void)k;\n"
    "#endif\n"
    + T + "return false;\n"
    "}\n")

# 3. execute(): read the packet from the job's words, except where the GPU read the guest's memory after the submit
sub(T + T + "const uint32_t header = buf[i];\n"
    + T + T + "const uint32_t type   = header >> 30u;\n"
    + T + T + "uint32_t       len    = 1;\n"
    + T + T + "if (type == 3) {\n"
    + T + T + T + "const uint32_t count = (header >> 16u) & 0x3fffu;\n"
    + T + T + T + "len                  = count == 0x3fffu ? 1 : count + 2;\n"
    + T + T + T + "const uint32_t op    = (header >> 8u) & 0xffu;\n"
    + T + T + T + "const uint32_t* p    = buf + i;\n",
    T + T + "const bool rs_guest = !rs454_on() || t_replay_failed || t_rn451_nest > 0 || (bc5_nr451_inplace != nullptr && bc5_nr451_inplace(buf + i) != 0) ||\n"
    + T + T + "                      (bc5_ns451_inplace != nullptr && bc5_ns451_inplace(buf + i) != 0); // exp 0451: rs454 not where the GPU read the guest's memory\n"
    + T + T + "const uint32_t* const at = rs_guest ? buf + i : rs454_live(rs454_words(buf + i), buf + i); // exp 0454 (tag rs454): the job's words; u79: control-flow packets live, by the copied header\n"
    + T + T + "const uint32_t header = at[0];\n"
    + T + T + "const uint32_t type   = header >> 30u;\n"
    + T + T + "uint32_t       len    = 1;\n"
    + T + T + "if (type == 3) {\n"
    + T + T + T + "const uint32_t count = (header >> 16u) & 0x3fffu;\n"
    + T + T + T + "len                  = count == 0x3fffu ? 1 : count + 2;\n"
    + T + T + T + "const uint32_t op    = (header >> 8u) & 0xffu;\n"
    + T + T + T + "const uint32_t* p    = at;\n")

sub("\t\t\t\t\tif (indirect_buffer(p, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n",
    "\t\t\t\t\tif (rs454_on() && !rs454_link_ok(p)) break; // exp 0451 (u79, tag rs454): not a mapped link\n"
    "\t\t\t\t\tif (indirect_buffer(p, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n")

open(out, "wb").write(t.encode("utf-8"))
print("rs451h: rs454 ported (BC5_0454_REPLAY_SUBMITTED_WORDS): the replay reads the job's submitted words, not in native or in-place ranges, REWIND or CHAIN")
