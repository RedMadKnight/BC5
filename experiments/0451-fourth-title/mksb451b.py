# BC5 exp 0451 (tags sb451, gh451): u38's backend part, direct.cpp after mkvd451b.py (applied last).
# usage: python3 -I mksb451b.py <direct.cpp after mkvd451b.py> <out>
#
# Why (u37, RUNS.md): the gfx label 0x1055c00200 is written back to older values. The older values are the releases of
# continuation #381 (pool buffer 2, nest 1 under #380 in pool buffer 1, job seq 2431 slot 30). cc451's timeline:
# #380/#381 freed at their job's fence at -2077.5 ms; buffer 1 handed to #384 (job seq 2433 slot 0) at -2071.6 ms,
# built at -2069.3 ms; the step backs to #381's values at about -2068 ms; buffer 2 handed to #385 at -2061.8 ms.
# So #381's image ran again after its job's fence, while buffer 1 held #384, and before buffer 2 was reused. A
# reading that fits: job #3819's hook (WAIT_REG_MEM on buffer 1's word == 1, then a chain to its trampoline) passed
# on a word that read 1 before #384 was built (left from #380), and the CP ran buffer 1 while it was being rewritten;
# #380's old lines hold the hook into buffer 2, whose word was still 1 and whose image was still #381's.
# BC5 itself writes no title command memory in u37's build: pk451's write-back (the one writer) is off
# (BC5_0451_PIECE_INPLACE unset) and ip448 ran 0 pieces in place. All gfx jobs run on the one gfx ring gfx_0.0.0
# (the kernel's ring list); BC5's job slots (0-31) are its own scratch areas, not rings.
#
# gh451, BC5_0451_HOOK_GEN=1 (fix candidate; off unless "1"): each pool buffer's hand-out gets its own value (a
#   counter from 2 upwards, never 0 or 1), the hook waits for that value instead of 1, and the build writes it.
#   A word left from an earlier hand-out, or read stale, can no longer open a hook.
# sb451, BC5_0451_STEP_BACK=1 (catcher, normal only, with BC5_0451_LABEL_MULTI and BC5_0451_CONT_LIFE): at the first 8
#   step backs of a listed label by more than 16, for the continuation that released the older value and the one
#   that released the newer: its cc451 events (registered, built, freed, with times against the step back), its
#   REWIND's dword 1 and 4 tail dwords in the title's memory now against when built, its pool buffer's generation
#   and owner now, the buffer's word and trampoline now, the same for its parent; then every pool buffer.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- the switches and the dump's declaration, before ml451 ----
sub("namespace ml451 { // exp 0451 (tag ml451): BC5_0451_LABEL_MULTI, see mkml451b.py\n",
    r"""namespace sb451 { // exp 0451 (tags sb451, gh451): see mksb451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_STEP_BACK");
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag sb451): BC5_0451_STEP_BACK=1 (at a label's step back: the continuations of both values, their REWIND words now and when built, their buffers' generations, words and trampolines)\n");
        return v;
    }();
    return b;
}
inline bool gh() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_HOOK_GEN");
        std::fprintf(stderr, "[bc5] exp 0451 (tag gh451): BC5_0451_HOOK_GEN=%d (1: each pool buffer hand-out has its own hook value)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
} // namespace sb451
static void sb451_dump(std::uint64_t lab, std::uint32_t from, std::uint32_t to, char ko, std::uint64_t io, char kn, std::uint64_t in); // exp 0451 (tag sb451)
namespace ml451 { // exp 0451 (tag ml451): BC5_0451_LABEL_MULTI, see mkml451b.py
""")

# ---- ml451: call it at a step back ----
sub("""                    std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): label 0x%llx went 0x%x -> 0x%x (step back #%llu): 0x%x is released by %s; 0x%x by %s\\n",
                                 static_cast<unsigned long long>(cfg().a[i]), prev[i], v, static_cast<unsigned long long>(c), v, wn.c_str(), prev[i], wo.c_str());
""", """                    std::fprintf(stderr, "[bc5] exp 0451 (tag ml451): label 0x%llx went 0x%x -> 0x%x (step back #%llu): 0x%x is released by %s; 0x%x by %s\\n",
                                 static_cast<unsigned long long>(cfg().a[i]), prev[i], v, static_cast<unsigned long long>(c), v, wn.c_str(), prev[i], wo.c_str());
                    if (sb451::on() && prev[i] - v > 16u) { // exp 0451 (tag sb451)
                        char ko = 0, kn = 0;
                        std::uint64_t io = 0, in = 0;
                        auto ito = g_rel[i].find(v), itn = g_rel[i].find(prev[i]);
                        if (ito != g_rel[i].end() && g_site_n - ito->second <= kSites) ko = g_site[ito->second % kSites].kind, io = g_site[ito->second % kSites].id;
                        if (itn != g_rel[i].end() && g_site_n - itn->second <= kSites) kn = g_site[itn->second % kSites].kind, in = g_site[itn->second % kSites].id;
                        sb451_dump(cfg().a[i], prev[i], v, ko, io, kn, in);
                    }
""")

# ---- gh451: a value per hand-out ----
sub("struct Buf { amdgpu_bo_handle bo = nullptr; std::uint64_t va = 0; std::uint32_t *cpu = nullptr; bool busy = false; };",
    "struct Buf { amdgpu_bo_handle bo = nullptr; std::uint64_t va = 0; std::uint32_t *cpu = nullptr; bool busy = false; std::uint32_t ref = 1; }; // ref: gh451's hook value\n"
    "inline std::uint32_t g_gh_next = 2; // exp 0451 (tag gh451): under g_mu")
sub("            g_pool[i].busy = true;\n            g_gen[i]++; // exp 0451 (tag cc451)\n",
    "            g_pool[i].busy = true;\n            g_gen[i]++; // exp 0451 (tag cc451)\n"
    "            if (sb451::gh()) { g_pool[i].ref = g_gh_next++; if (g_gh_next < 2) g_gh_next = 2; } // exp 0451 (tag gh451)\n")
sub("    d[4] = 1u, d[5] = 0xffffffffu, d[6] = 4u;\n", "    d[4] = b.ref, d[5] = 0xffffffffu, d[6] = 4u; // gh451: 1 unless BC5_0451_HOOK_GEN\n")
sub("    reinterpret_cast<volatile std::uint32_t *>(B.cpu)[0] = 1u;\n", "    reinterpret_cast<volatile std::uint32_t *>(B.cpu)[0] = B.ref; // gh451: 1 unless BC5_0451_HOOK_GEN\n")

# ---- sb451's dump, after rc451 ----
SB = r"""// exp 0451 (tag sb451): see mksb451b.py
static void sb451_rec(const char *role, std::uint64_t id, std::uint64_t now) { // caller holds rc451::g_mu
    using namespace rc451;
    const CEv *b = nullptr;
    for (std::uint64_t k = g_cev_n, m = 0; k > 0 && m < kCEv; --k, ++m) {
        const CEv &e = g_cev[(k - 1) % kCEv];
        if (e.rec != id) continue;
        std::fprintf(stderr, "[bc5] exp 0451 (tag sb451):   %s #%llu: %c at -%.3f ms, buf %u gen %llu nest %d parent #%llu, ring %d slot %d seq %llu\n", role, static_cast<unsigned long long>(id), e.what,
                     static_cast<double>(now - e.t) / 1e6, e.buf, static_cast<unsigned long long>(e.gen), e.nest, static_cast<unsigned long long>(e.parent), e.ring, e.slot,
                     static_cast<unsigned long long>(e.seq));
        if (e.what == 'B' && b == nullptr) b = &e;
    }
    if (b == nullptr) { std::fprintf(stderr, "[bc5] exp 0451 (tag sb451):   %s #%llu: no build event kept\n", role, static_cast<unsigned long long>(id)); return; }
    std::uint32_t w[5] = {};
    const bool ok = b->rw != nullptr && pi451::read_safe(b->rw + 1, 5, w);
    const bool same = ok && w[0] == b->w1 && w[1] == b->tl[0] && w[2] == b->tl[1] && w[3] == b->tl[2] && w[4] == b->tl[3];
    std::fprintf(stderr, "[bc5] exp 0451 (tag sb451):   %s #%llu: REWIND %p in the title's memory: built dword 1 0x%08x tail %08x %08x %08x %08x; now %s0x%08x tail %08x %08x %08x %08x (%s)\n", role,
                 static_cast<unsigned long long>(id), static_cast<const void *>(b->rw), b->w1, b->tl[0], b->tl[1], b->tl[2], b->tl[3], ok ? "" : "(unreadable) ", w[0], w[1], w[2], w[3], w[4],
                 !ok ? "unreadable" : same ? "the same" : "CHANGED since the build");
    if (b->buf < g_pool_n) {
        const Buf &B = g_pool[b->buf];
        const volatile std::uint32_t *c = reinterpret_cast<const volatile std::uint32_t *>(B.cpu);
        long owner = -1;
        for (const auto &q : g_recs)
            if (q->buf == b->buf) owner = static_cast<long>(q->id);
        const std::uint64_t img = B.va + kD * 4, tr = (static_cast<std::uint64_t>(c[kC + 1]) & ~3ull) | (static_cast<std::uint64_t>(c[kC + 2] & 0xffffu) << 32);
        std::fprintf(stderr, "[bc5] exp 0451 (tag sb451):   %s #%llu: its buffer %u (GPU 0x%llx) now: gen %llu (built at gen %llu), %s, owner #%ld, word 0x%x (ref %u), trampoline %08x %08x %08x %08x (to %s)\n", role,
                     static_cast<unsigned long long>(id), b->buf, static_cast<unsigned long long>(B.va), static_cast<unsigned long long>(g_gen[b->buf]), static_cast<unsigned long long>(b->gen),
                     B.busy ? "busy" : "free", owner, c[0], B.ref, c[kC], c[kC + 1], c[kC + 2], c[kC + 3], tr == img ? "the image start" : "elsewhere");
    }
}
static void sb451_dump(std::uint64_t lab, std::uint32_t from, std::uint32_t to, char ko, std::uint64_t io, char kn, std::uint64_t in) {
    static std::atomic<int> said{0};
    if (said.fetch_add(1) >= 8 || !rc451::cc_on()) return;
    bool locked = false;
    for (int i = 0; i < 200 && !locked; ++i) {
        locked = rc451::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) { std::fprintf(stderr, "[bc5] exp 0451 (tag sb451): label 0x%llx 0x%x -> 0x%x: rc451's lock not free in 200 ms\n", static_cast<unsigned long long>(lab), from, to); return; }
    const std::uint64_t now = pi451::now_ns();
    std::fprintf(stderr, "[bc5] exp 0451 (tag sb451): label 0x%llx went 0x%x -> 0x%x: the older value from %s #%llu, the newer from %s #%llu; BC5's write-back into the title's pieces (pk451) %s; gh451 %s\n",
                 static_cast<unsigned long long>(lab), from, to, ko == 'j' ? "job" : ko == 'c' ? "continuation" : ko == 'i' ? "in-place piece of job" : "(none kept)", static_cast<unsigned long long>(io),
                 kn == 'j' ? "job" : kn == 'c' ? "continuation" : kn == 'i' ? "in-place piece of job" : "(none kept)", static_cast<unsigned long long>(in), pi451::inplace_on() ? "ON" : "off",
                 sb451::gh() ? "on" : "off");
    std::uint64_t par = 0;
    if (ko == 'c') {
        sb451_rec("older", io, now);
        for (std::uint64_t k = rc451::g_cev_n, m = 0; k > 0 && m < rc451::kCEv && par == 0; --k, ++m)
            if (rc451::g_cev[(k - 1) % rc451::kCEv].rec == io) par = rc451::g_cev[(k - 1) % rc451::kCEv].parent;
        if (par != 0) sb451_rec("older's parent", par, now);
    }
    if (kn == 'c') sb451_rec("newer", in, now);
    for (std::size_t i = 0; i < rc451::g_pool_n; ++i) {
        long owner = -1;
        for (const auto &q : rc451::g_recs)
            if (q->buf == i) owner = static_cast<long>(q->id);
        std::fprintf(stderr, "[bc5] exp 0451 (tag sb451):   buffer %zu: gen %llu, %s, owner #%ld, word 0x%x, ref %u\n", i, static_cast<unsigned long long>(rc451::g_gen[i]),
                     rc451::g_pool[i].busy ? "busy" : "free", owner, reinterpret_cast<const volatile std::uint32_t *>(rc451::g_pool[i].cpu)[0], rc451::g_pool[i].ref);
    }
    rc451::g_mu.unlock();
}
"""
sub("// exp 0451 (tags vw451, vc451): see mkvw451b.py\n", SB + "// exp 0451 (tags vw451, vc451): see mkvw451b.py\n")
open(out, "wb").write(t.encode("utf-8"))
print("sb451b/gh451b: the step-back dump (BC5_0451_STEP_BACK=1) and a hook value per hand-out (BC5_0451_HOOK_GEN=1)")
