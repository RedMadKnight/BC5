# BC5 exp 0451 (tags og451, bw451): u46's backend part, direct.cpp after mkjm451b.py (applied last). No host part.
# usage: python3 -I mkog451b.py <direct.cpp after mkjm451b.py> <out>
#
# Why (u45, RUNS.md): with rv451 on, bw451 counted every nested REWIND of a continuation as needing a pool buffer,
# also those whose VALID was already set when the build read them. One continuation (#15535) carried 131-213 of them
# against a 64-buffer pool, so bw451 put its build back thousands of times and the gfx CP waited at its hook for good
# (the u45 stall at 94 s). The 64 is BC5's number, not the console's: a title with deep nesting must not depend on it.
#
# bw451 (changed, same switch BC5_0451_POOL_WAIT=1): a build counts only the nested REWINDs whose VALID is still clear
# (unresolved tails). A nested REWIND whose VALID is set when the build reads it takes a pool buffer only after every
# unresolved one has one; when none is left its tail runs as copied, which is right: the build copied it after VALID.
# Counted ("inline, VALID at the build").
#
# og451, BC5_0451_POOL_GROW=1 (fix, normal and lean; off unless "1"; needs BC5_0451_POOL_WAIT=1): when the unresolved
# nested REWINDs of a build exceed the free pool, or a submit finds no buffer, rc451's pool grows on demand instead of
# the build being put back or the submit waiting. The added buffers are made VM_ALWAYS_VALID (AMDGPU_GEM_CREATE_*),
# so the GPU may use them in a job whose BO list was made before they existed; they are not put on BO lists. The base
# pool (64, on every BO list, made whole by rp451) is unchanged. Cap: kPoolMax 1024 buffers (1 GiB of GTT) in all.
# Lines: each growth (first 16, then powers of two) with the pool's size and its peak; the peak at a job timeout;
# a build still short after growing (at the cap, or an allocation failed) is put back as before and says so.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- the pool: a base of 64 on BO lists, grown buffers always valid ----
sub("constexpr std::size_t kPoolMax = 64;\n",
    "constexpr std::size_t kPoolMax = 1024; // exp 0451 (tag og451): 64 before; the base pool stays kPoolBase\n"
    "constexpr std::size_t kPoolBase = 64;  // exp 0451 (tag og451): buffers on every BO list\n")
sub("struct Buf { amdgpu_bo_handle bo = nullptr; std::uint64_t va = 0; std::uint32_t *cpu = nullptr; bool busy = false; std::uint32_t ref = 1; };",
    "struct Buf { amdgpu_bo_handle bo = nullptr; std::uint64_t va = 0; std::uint32_t *cpu = nullptr; bool busy = false; std::uint32_t ref = 1; bool av = false; }; // av: og451's, VM_ALWAYS_VALID")
sub("inline bool alloc_one(amdgpu_device_handle dev) { // caller holds g_mu\n    if (g_pool_n >= kPoolMax) return false;\n",
    "inline std::size_t g_base_n = 0, g_av_n = 0; // exp 0451 (tag og451): under g_mu\n"
    "inline bool alloc_one(amdgpu_device_handle dev, bool av = false) { // caller holds g_mu\n"
    "    if (g_pool_n >= kPoolMax || (!av && g_base_n >= kPoolBase)) return false; // og451: the base stays 64\n")
sub("    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;\n    if (amdgpu_bo_alloc(dev, &req, &b.bo) != 0) { b.bo = nullptr; return false; }\n    b.va = kPoolVa",
    "    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;\n"
    "    if (av) req.flags = AMDGPU_GEM_CREATE_VM_ALWAYS_VALID; // exp 0451 (tag og451): valid in every job of the VM, on no BO list\n"
    "    if (amdgpu_bo_alloc(dev, &req, &b.bo) != 0) { b.bo = nullptr; return false; }\n    b.va = kPoolVa")
sub("    b.cpu = static_cast<std::uint32_t *>(cpu);\n    b.busy = false;\n    g_pool_n++;\n    return true;\n}\n",
    "    b.cpu = static_cast<std::uint32_t *>(cpu);\n    b.busy = false;\n    b.av = av;\n    (av ? g_av_n : g_base_n)++; // og451\n    g_pool_n++;\n    return true;\n}\n")
# rp451's "whole pool" is the base
sub("rc451's pool made whole, %zu buffers, at the first REWIND: a nested REWIND always finds one)\\n\", kPoolMax);",
    "rc451's pool made whole, %zu buffers, at the first REWIND: a nested REWIND always finds one)\\n\", kPoolBase); // og451: the base")
sub("        if (need != 0 && rc451::pool_full_on() && rc451::g_pool_n < rc451::kPoolMax) { // exp 0451 (tag rp451)\n",
    "        if (need != 0 && rc451::pool_full_on() && rc451::g_base_n < rc451::kPoolBase) { // exp 0451 (tag rp451; og451: the base)\n")
sub("                         rc451::g_pool_n < rc451::kPoolMax ? \" (an allocation failed: short of the whole pool)\" : \"\");\n",
    "                         rc451::g_base_n < rc451::kPoolBase ? \" (an allocation failed: short of the whole pool)\" : \"\"); // og451\n")
# take: a grown buffer whatever the job's BO list
sub("    for (std::size_t i = 0; i < lim && i < g_pool_n; ++i)\n        if (!g_pool[i].busy) {\n            g_pool[i].busy = true;\n",
    "    for (std::size_t i = 0; i < g_pool_n; ++i) // og451: below lim, or a grown (always valid) buffer\n"
    "        if ((i < lim || g_pool[i].av) && !g_pool[i].busy) {\n            g_pool[i].busy = true;\n")
# BO lists: the base only
sub("        for (std::size_t i = 0; i < rc451::g_pool_n; ++i) bos.push_back(rc451::g_pool[i].bo);\n",
    "        for (std::size_t i = 0; i < rc451::g_pool_n; ++i)\n"
    "            if (!rc451::g_pool[i].av) bos.push_back(rc451::g_pool[i].bo); // exp 0451 (tag og451): a grown buffer is always valid, on no list\n")

# ---- og451's switch and growth, next to bw451's ----
sub("inline bool say(std::uint64_t k) { return k <= 16 || (k & (k - 1)) == 0; }\n} // namespace bw451\n",
    "inline bool say(std::uint64_t k) { return k <= 16 || (k & (k - 1)) == 0; }\n"
    "inline std::atomic<std::uint64_t> g_inline{0}, g_still_short{0}; // u46: VALID nested tails run as copied; builds short after growing\n"
    "} // namespace bw451\n"
    "namespace og451 { // exp 0451 (tag og451): see mkog451b.py\n"
    "inline bool on() {\n"
    "    static const bool b = [] {\n"
    "        const bool v = pi451::env1(\"BC5_0451_POOL_GROW\") && bw451::on();\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag og451): BC5_0451_POOL_GROW=%d (1: rc451's pool grows on demand with always-valid buffers, up to 1024; needs BC5_0451_POOL_WAIT=1)\\n\", v ? 1 : 0);\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n"
    "inline amdgpu_device_handle g_dev = nullptr; // set at the first submit with a REWIND\n"
    "inline std::atomic<std::uint64_t> g_grows{0}, g_fail{0};\n"
    "inline std::size_t g_peak = 0; // under rc451::g_mu: the pool's largest size\n"
    "} // namespace og451\n")


# rc451's namespace comes after bw451's: grow() lives in rc451, after alloc_one
sub("inline bool pool_full_on() { // exp 0451 (tag rp451): BC5_0451_RC_POOL_FULL, see mkrp451b.py\n",
    "// exp 0451 (tag og451): n more always-valid buffers; caller holds g_mu; how many were made\n"
    "inline std::size_t grow(std::size_t n, const char *why, std::uint64_t id) {\n"
    "    if (og451::g_dev == nullptr) return 0;\n"
    "    std::size_t made = 0;\n"
    "    while (made < n && alloc_one(og451::g_dev, true)) made++;\n"
    "    if (g_pool_n > og451::g_peak) og451::g_peak = g_pool_n;\n"
    "    if (made < n) og451::g_fail++;\n"
    "    const std::uint64_t k = ++og451::g_grows;\n"
    "    if (bw451::say(k) || made < n)\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag og451): %s #%llu: the pool grew by %zu of %zu asked: %zu buffers (%zu base, %zu always valid), peak %zu%s (#%llu)\\n\", why,\n"
    "                     static_cast<unsigned long long>(id), made, n, g_pool_n, g_base_n, g_av_n, og451::g_peak, made < n ? \"; SHORT (at the cap or an allocation failed)\" : \"\",\n"
    "                     static_cast<unsigned long long>(k));\n"
    "    return made;\n"
    "}\n"
    "inline bool pool_full_on() { // exp 0451 (tag rp451): BC5_0451_RC_POOL_FULL, see mkrp451b.py\n")

# ---- the build's count: unresolved only; growth before a put-back ----
sub("""        std::size_t need = 0, free_n = 0;
        for (std::size_t j = 0; j < np; ++j) need += rwo[j] != ~std::size_t{0} ? 1 : 0;
        if (need != 0) {
            std::lock_guard<std::mutex> lk(g_mu);
            for (std::size_t i = 0; i < rec.pool_lim && i < g_pool_n; ++i) free_n += g_pool[i].busy ? 0 : 1;
            if (free_n < need) {
                const std::uint64_t k = ++bw451::g_put_back;
                if (bw451::say(k))
                    std::fprintf(stderr, "[bc5] exp 0451 (tag bw451): continuation #%llu needs %zu pool buffers for its nested REWINDs, %zu free: not built now, tried again (#%llu)\\n",
                                 static_cast<unsigned long long>(rec.id), need, free_n, static_cast<unsigned long long>(k));
""", """        std::size_t need = 0, free_n = 0, valid_n = 0;
        for (std::size_t j = 0; j < np; ++j) // u46: only a REWIND whose VALID is still clear needs a buffer
            if (rwo[j] != ~std::size_t{0}) {
                if ((reinterpret_cast<const volatile std::uint32_t *>(cr.pieces[j].src)[rwo[j] + 1] & 0x80000000u) != 0) valid_n++;
                else need++;
            }
        if (need != 0) {
            std::lock_guard<std::mutex> lk(g_mu);
            for (std::size_t i = 0; i < g_pool_n; ++i) free_n += (i < rec.pool_lim || g_pool[i].av) && !g_pool[i].busy ? 1 : 0;
            if (free_n < need && og451::on()) free_n += grow(need - free_n + 4, "continuation", rec.id); // exp 0451 (tag og451)
            if (free_n < need) {
                const std::uint64_t k = ++bw451::g_put_back;
                if (og451::on()) bw451::g_still_short++;
                if (bw451::say(k))
                    std::fprintf(stderr, "[bc5] exp 0451 (tag bw451): continuation #%llu needs %zu pool buffers for its unresolved nested REWINDs (%zu more VALID), %zu free%s: not built now, tried again (#%llu)\\n",
                                 static_cast<unsigned long long>(rec.id), need, valid_n, free_n, og451::on() ? " EVEN AFTER GROWING" : "", static_cast<unsigned long long>(k));
""")

# ---- the build's takes: unresolved first; a VALID one without a buffer runs as copied ----
sub("""    for (std::size_t j = 0; j < np; ++j) { // a REWIND without VALID in the new pieces: another buffer of this job
        if (rwo[j] == ~std::size_t{0}) continue;
        std::uint32_t *d = img.data() + (off[j] - kD);
        std::lock_guard<std::mutex> lk(g_mu);
        const long b2 = take(rec.pool_lim);
        if (b2 < 0) {
""", """    std::vector<std::size_t> ord; // u46 (bw451): the unresolved REWINDs take buffers first, those VALID at the build after
    std::vector<std::uint8_t> vb(np, 0);
    for (std::size_t j = 0; j < np; ++j)
        if (rwo[j] != ~std::size_t{0}) {
            vb[j] = (reinterpret_cast<const volatile std::uint32_t *>(cr.pieces[j].src)[rwo[j] + 1] & 0x80000000u) != 0 ? 1 : 0;
            if (!bw451::on() || vb[j] == 0) ord.push_back(j);
        }
    if (bw451::on())
        for (std::size_t j = 0; j < np; ++j)
            if (rwo[j] != ~std::size_t{0} && vb[j] != 0) ord.push_back(j);
    for (const std::size_t j : ord) { // a REWIND without VALID in the new pieces: another buffer of this job
        if (rwo[j] == ~std::size_t{0}) continue;
        std::uint32_t *d = img.data() + (off[j] - kD);
        std::lock_guard<std::mutex> lk(g_mu);
        long b2 = take(rec.pool_lim);
        if (b2 < 0 && og451::on() && vb[j] == 0 && grow(1, "continuation (at its take)", rec.id) != 0) b2 = take(rec.pool_lim); // og451
        if (b2 < 0 && bw451::on() && vb[j] != 0) { // u46: VALID when the build read it: the copied tail is resolved
            const std::uint64_t k = ++bw451::g_inline;
            if (bw451::say(k))
                std::fprintf(stderr, "[bc5] exp 0451 (tag bw451): continuation #%llu: a REWIND VALID at the build at %p +%zu, no buffer left after the unresolved ones: its tail runs as copied (#%llu)\\n",
                             static_cast<unsigned long long>(rec.id), static_cast<const void *>(cr.pieces[j].src), rwo[j], static_cast<unsigned long long>(k));
            continue;
        }
        if (b2 < 0) {
""")

# ---- the submit: grow before waiting ----
sub("            long b = rc451::take(rc451::g_pool_n);\n            if (b < 0 && bw451::on()) { // exp 0451 (tag bw451): wait for a buffer freed at a job's fence\n",
    "            long b = rc451::take(rc451::g_pool_n);\n"
    "            if (b < 0 && og451::on() && rc451::grow(4, \"submit\", 0) != 0) b = rc451::take(rc451::g_pool_n); // exp 0451 (tag og451)\n"
    "            if (b < 0 && bw451::on()) { // exp 0451 (tag bw451): wait for a buffer freed at a job's fence\n")
sub("    if (!rc_r.empty()) { // exp 0451 (tag rc451)\n        std::unique_lock<std::mutex> lk(rc451::g_mu); // exp 0451 (tag bw451): let go while waiting for a buffer\n",
    "    if (!rc_r.empty()) { // exp 0451 (tag rc451)\n        std::unique_lock<std::mutex> lk(rc451::g_mu); // exp 0451 (tag bw451): let go while waiting for a buffer\n"
    "        if (og451::on() && og451::g_dev == nullptr) og451::g_dev = impl_->dev; // exp 0451 (tag og451)\n")

# ---- at a job timeout ----
sub("                     static_cast<double>(bw451::g_sub_ns.load()) / 1e6, static_cast<unsigned long long>(rc451::g_np_pool.load())); // exp 0451 (tag bw451)\n",
    "                     static_cast<double>(bw451::g_sub_ns.load()) / 1e6, static_cast<unsigned long long>(rc451::g_np_pool.load())); // exp 0451 (tag bw451)\n"
    "    if (r.timed_out && bw451::on()) {\n"
    "        std::lock_guard<std::mutex> lk(rc451::g_mu);\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tags bw451, og451): at the timeout: %llu VALID nested tails ran as copied, %llu builds short after growing; pool %zu (%zu base, %zu always valid), peak %zu, %llu growths, %llu short\\n\",\n"
    "                     static_cast<unsigned long long>(bw451::g_inline.load()), static_cast<unsigned long long>(bw451::g_still_short.load()), rc451::g_pool_n, rc451::g_base_n, rc451::g_av_n,\n"
    "                     og451::g_peak, static_cast<unsigned long long>(og451::g_grows.load()), static_cast<unsigned long long>(og451::g_fail.load()));\n"
    "    }\n")
open(out, "wb").write(t.encode("utf-8"))
print("og451b: bw451 counts unresolved nested REWINDs only; rc451's pool grows on demand (BC5_0451_POOL_GROW=1)")
