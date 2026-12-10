# BC5 exp 0451 (tags uc451, sc451, nc451): u75's catchers, backend/direct.cpp (after mkos451b.py). Read-only: nothing
# the GPU or the soft CP runs is changed. Normal build only in effect (each prints; the lean build has no ml451/os451).
# usage: python3 -I mkuc451b.py <direct.cpp> <out>
#
# uc451 (BC5_0451_U_DROPS=1, catcher): every packet the filter took off the GPU for an unmapped operand (os451's
#   reason 'u') is printed, up to 512, with its op, its first eight words and the first operand address the GPU map
#   does not hold. os451 prints only write ops, and only the first 16 and then powers of two, so u73a/c/d's 5-9 'u'
#   drops were never named.
# sc451 (with ml451, no word of its own): at a step back, when the older value comes from a continuation image, the
#   continuation's own release is read again in the title's memory (the guest address it was copied from): "its source
#   word now 0x.. (the same as built / REWRITTEN since the build)", with the build age ml451 already prints. The guest
#   address is kept only when the copied header equals the source header at the build (the copy is 1:1 in offsets).
# nc451 (with rn451): every 10 s of submits, one line with rn451's counts: REWINDs chained in place at submits and in
#   images, fallbacks to rc451's hook (unmapped, no room), host replay skips. rn451's own lines are throttled.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# --- sc451: the guest address of a continuation's release
sub("struct Site { std::uint64_t t = 0, id = 0, seq = 0; char kind = 0; int ring = 0; bool comp = false; std::uint32_t piece = 0, off = 0, op = 0, val = 0, fn = 0; int lab = 0; };\n",
    "struct Site { std::uint64_t t = 0, id = 0, seq = 0; char kind = 0; int ring = 0; bool comp = false; std::uint32_t piece = 0, off = 0, op = 0, val = 0, fn = 0; int lab = 0;\n"
    "              const volatile std::uint32_t *gv = nullptr; }; // exp 0451 (tag sc451): a continuation's release value in the title's memory\n")
sub("                s.t = tn, s.id = id, s.seq = 0, s.kind = kind, s.ring = ring, s.comp = comp, s.piece = static_cast<std::uint32_t>(piece), s.off = static_cast<std::uint32_t>(i), s.op = op, s.val = val, s.fn = fn, s.lab = lab;\n",
    "                s.t = tn, s.id = id, s.seq = 0, s.kind = kind, s.ring = ring, s.comp = comp, s.piece = static_cast<std::uint32_t>(piece), s.off = static_cast<std::uint32_t>(i), s.op = op, s.val = val, s.fn = fn, s.lab = lab;\n"
    "                s.gv = nullptr; // exp 0451 (tag sc451)\n"
    "                if (kind == 'c' && src != nullptr && i + len <= src_n && src[i] == h && op != 0x3c)\n"
    "                    s.gv = reinterpret_cast<const volatile std::uint32_t *>(src + i + (op == 0x49 ? 5 : 4));\n")
sub("                    if (sb451::on() && prev[i] - v > 16u) { // exp 0451 (tag sb451)\n",
    "                    { // exp 0451 (tag sc451): the older value's continuation, against the title's memory now\n"
    "                        auto its = g_rel[i].find(v);\n"
    "                        if (its != g_rel[i].end() && g_site_n - its->second <= kSites) {\n"
    "                            const Site &so = g_site[its->second % kSites];\n"
    "                            if (so.kind == 'c' && so.gv != nullptr) {\n"
    "                                const std::uint32_t now_w = *so.gv;\n"
    "                                std::fprintf(stderr, \"[bc5] exp 0451 (tag sc451): step back #%llu on 0x%llx: continuation #%llu released 0x%x, built -%.3f ms; its source word now 0x%x (%s)\\n\",\n"
    "                                             static_cast<unsigned long long>(c), static_cast<unsigned long long>(cfg().a[i]), static_cast<unsigned long long>(so.id), v,\n"
    "                                             static_cast<double>(lt451::now() - so.t) / 1e6, now_w, now_w == so.val ? \"the same as built\" : \"REWRITTEN since the build\");\n"
    "                            }\n"
    "                        }\n"
    "                    }\n"
    "                    if (sb451::on() && prev[i] - v > 16u) { // exp 0451 (tag sb451)\n")

# --- uc451: every 'u' drop
sub("        const bool wr = off < n && (s[off] >> 30) == 3 && (op == 0x49 || op == 0x47 || op == 0x37 || op == 0x40 || op == 0x1e);\n        if (!wr) continue;\n",
    "        const bool wr = off < n && (s[off] >> 30) == 3 && (op == 0x49 || op == 0x47 || op == 0x37 || op == 0x40 || op == 0x1e);\n"
    "        if (w == 'u' && off < n && uc_on()) { // exp 0451 (tag uc451)\n"
    "            static std::atomic<std::uint64_t> uc_n{0};\n"
    "            const std::uint64_t k = ++uc_n;\n"
    "            if (k <= 512) {\n"
    "                std::uint64_t ua = 0, ub = 0;\n"
    "                if (o.mapped)\n"
    "                    for (const auto &[a, bytes] : policy::memory_operands(&s[off], len))\n"
    "                        if (!o.mapped(a, bytes == 0 ? 4 : bytes)) { ua = a, ub = bytes; break; }\n"
    "                std::uint32_t wv[8] = {};\n"
    "                for (std::uint32_t q = 0; q < 8 && off + q < n && q < len; ++q) wv[q] = s[off + q];\n"
    "                std::fprintf(stderr, \"[bc5] exp 0451 (tag uc451): 'u' drop #%llu: op 0x%02x (%u dwords) at +%u of %p (kind %d), operand 0x%llx (%llu bytes) not in the GPU map; words [%08x %08x %08x %08x %08x %08x %08x %08x]\\n\",\n"
    "                             static_cast<unsigned long long>(k), op, len, off, static_cast<const void *>(s), r.kind, static_cast<unsigned long long>(ua), static_cast<unsigned long long>(ub),\n"
    "                             wv[0], wv[1], wv[2], wv[3], wv[4], wv[5], wv[6], wv[7]);\n"
    "            }\n"
    "        }\n"
    "        if (!wr) continue;\n")
sub("inline void fill(Rec &r, const std::uint32_t *s, std::size_t n, const policy::FilterOptions &o) { // s: the words the filter read\n",
    "inline bool uc_on() { // exp 0451 (tag uc451): see mkuc451b.py\n"
    "    static const bool b = [] {\n"
    "        const char *e = std::getenv(\"BC5_0451_U_DROPS\"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag uc451): BC5_0451_U_DROPS=%d (1: every filter drop for an unmapped operand printed, up to 512)\\n\", v ? 1 : 0);\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n"
    "inline void fill(Rec &r, const std::uint32_t *s, std::size_t n, const policy::FilterOptions &o) { // s: the words the filter read\n")

# --- nc451: rn451's counts every 10 s of submits
sub("} // namespace rn451\n",
    "inline void tick() { // exp 0451 (tag nc451)\n"
    "    if (!on()) return;\n"
    "    static std::atomic<std::uint64_t> last{0};\n"
    "    const std::uint64_t now = static_cast<std::uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());\n"
    "    std::uint64_t l = last.load();\n"
    "    if (l != 0 && now - l < 10'000'000'000ull) return;\n"
    "    if (!last.compare_exchange_strong(l, now)) return;\n"
    "    std::fprintf(stderr, \"[bc5] exp 0451 (tag nc451): rn451 so far: %llu REWINDs chained in place at submits, %llu in images; fallbacks to rc451's hook: %llu unmapped, %llu no room; host replay skips %llu\\n\",\n"
    "                 static_cast<unsigned long long>(g_native.load()), static_cast<unsigned long long>(g_nested.load()), static_cast<unsigned long long>(g_fb_unmapped.load()),\n"
    "                 static_cast<unsigned long long>(g_fb_room.load()), static_cast<unsigned long long>(g_host.load()));\n"
    "}\n"
    "} // namespace rn451\n")
sub("    rc451::rq_tick_submit(); // exp 0451 (tag rq451)\n",
    "    rc451::rq_tick_submit(); // exp 0451 (tag rq451)\n    rn451::tick(); // exp 0451 (tag nc451)\n", 2)

open(out, "wb").write(t.encode("utf-8"))
print("uc451b: 'u' drops named (BC5_0451_U_DROPS), a stale continuation's source word at a step back, rn451 counts every 10 s")
