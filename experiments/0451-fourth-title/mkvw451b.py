# BC5 exp 0451 (tags vw451, vc451): u29r's backend catchers, after mklt451b.py (direct.cpp, normal and lean; off by default).
# usage: python3 -I mkvw451b.py <direct.cpp after mklt451b.py> <out>
#
# vw451, BC5_0451_LABEL_WINDOW=1 (with BC5_0451_LABEL_TRACE): at a job timeout, the packets the CP runs after the
#   label's value now. The release of that value V and the release of V+1 are found among lt451's sites (each site now
#   keeps where its image lies in GPU-visible memory: the slot for a job, the rc451 pool buffer for a continuation), and
#   every packet from the first to the second is decoded from that memory. Waits (WAIT_REG_MEM: engine ME or PFP,
#   memory or register, address, reference, mask, function, and the address's value now as the CPU reads it after a
#   clflush; rc451 pool words read from the pool), REWINDs (VALID), IBs (target, size, chain), releases. Then, for every
#   rc451 record still held, every PFP-engine WAIT_REG_MEM and every REWIND in its built image.
#   Why (u29q): CP_IB1 at the end of continuation #128, the label stopped at 0x4fef, #128 holds the release of 0x4ff0;
#   the PFP header history ends at a WAIT_REG_MEM after four BC5 NOP fills while the ME's ends at a DISPATCH_DIRECT: the
#   PFP holds a wait itself (a PFP-engine wait, which is what rc451's hook is on gfx).
# vc451, BC5_0451_VIEW_CHECK=1 (with BC5_0451_LABEL_TRACE): is the CPU's view of a GPU-written label stale?
#   - lt451's sampler reads the label twice each time: as before (process_vm_readv, the CPU's cached view) and after a
#     clflush of the line (memory); differences are counted and logged, and the value sequence (steps back, jumps) is
#     kept from the memory read.
#   - At a job timeout gp451's GPU view (COPY_DATA through L2 and from memory, on a spare compute ring) is started on its
#     own thread, so it runs before BC5's record ends the process (in u29q it never ran: its trigger, sw451's 4-s stall,
#     came after the record).
#   Why (u29q): 99 steps back in the CPU's view of a label whose release values each sit in one image only.
#   Not covered: rc451's VALID poller reads words the title's CPU writes (CPU to CPU), not GPU writes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# sites keep where their image lies in GPU-visible memory
sub("struct Site { std::uint64_t t = 0, id = 0; char kind = 0; int nest = 0, slot = -1; std::uint32_t piece = 0, off = 0, op = 0, val = 0, fn = 0; const std::uint32_t *src = nullptr; };",
    "struct Site { std::uint64_t t = 0, id = 0; char kind = 0; int nest = 0, slot = -1; std::uint32_t piece = 0, off = 0, op = 0, val = 0, fn = 0; const std::uint32_t *src = nullptr;\n"
    "              const std::uint32_t *img = nullptr; std::uint32_t img_n = 0, pbase = 0; }; // exp 0451 (tag vw451): the image in GPU-visible memory, the piece's start in it")
sub("inline void scan(const std::uint32_t *d, std::size_t n, char kind, std::uint64_t id, int nest, int slot, std::size_t piece, const std::uint32_t *src) {",
    "inline void scan(const std::uint32_t *d, std::size_t n, char kind, std::uint64_t id, int nest, int slot, std::size_t piece, const std::uint32_t *src,\n"
    "                 const std::uint32_t *img = nullptr, std::size_t img_n = 0, std::size_t pbase = 0) {")
sub("            s.t = tn, s.id = id, s.kind = kind, s.nest = nest, s.slot = slot, s.piece = static_cast<std::uint32_t>(piece), s.off = static_cast<std::uint32_t>(i), s.op = op, s.val = val, s.fn = fn, s.src = src;\n",
    "            s.t = tn, s.id = id, s.kind = kind, s.nest = nest, s.slot = slot, s.piece = static_cast<std::uint32_t>(piece), s.off = static_cast<std::uint32_t>(i), s.op = op, s.val = val, s.fn = fn, s.src = src;\n"
    "            s.img = img, s.img_n = static_cast<std::uint32_t>(img_n), s.pbase = static_cast<std::uint32_t>(pbase); // exp 0451 (tag vw451)\n")
sub("            lt451::scan(img.data() + (off[j] - kD), (room[j] + 7) & ~std::size_t{7}, 'c', rec.id, rec.nest, rec.slot, j, cr.pieces[j].src);\n",
    "            lt451::scan(img.data() + (off[j] - kD), (room[j] + 7) & ~std::size_t{7}, 'c', rec.id, rec.nest, rec.slot, j, cr.pieces[j].src, B.cpu + kD, img.size(), off[j] - kD); // vw451: where the CP reads it\n")
sub("            lt451::scan(dst + pieces[k].off, k == 0 ? main_n : pieces[k].padded, 'j', jid, 0, static_cast<int>(impl_->cur), k, k == 0 ? nullptr : pieces[k].src);\n",
    "            lt451::scan(dst + pieces[k].off, k == 0 ? main_n : pieces[k].padded, 'j', jid, 0, static_cast<int>(impl_->cur), k, k == 0 ? nullptr : pieces[k].src,\n"
    "                        dst, pieces.back().off + pieces.back().padded, pieces[k].off); // vw451: the slot\n")

# vc451: the sampler reads the CPU's view and memory
sub("""    for (;;) {
        std::uint32_t v = 0;
        if (!rd(addr(), v)) { std::this_thread::sleep_for(std::chrono::milliseconds(1)); continue; }
        if (have && v == prev) continue;
""", """    static const bool vc = [] { // exp 0451 (tag vc451): BC5_0451_VIEW_CHECK, see mkvw451b.py
        const bool b = pi451::env1("BC5_0451_VIEW_CHECK");
        if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag vc451): BC5_0451_VIEW_CHECK=1 (the label read as cached and after a clflush; the GPU's view started at a job timeout)\\n");
        return b;
    }();
    for (;;) {
        std::uint32_t v = 0;
        if (!rd(addr(), v)) { std::this_thread::sleep_for(std::chrono::milliseconds(1)); continue; }
        if (vc) { // exp 0451 (tag vc451): the same line after a clflush, from memory
            const volatile std::uint32_t *p = reinterpret_cast<const volatile std::uint32_t *>(addr());
            __builtin_ia32_mfence();
            __builtin_ia32_clflush(const_cast<const void *>(static_cast<const volatile void *>(p)));
            __builtin_ia32_mfence();
            const std::uint32_t m = *p;
            if (m != v) {
                const std::uint64_t c = ++g_vc_diff;
                if (c <= 32 || (c & (c - 1)) == 0)
                    std::fprintf(stderr, "[bc5] exp 0451 (tag vc451): the CPU's view 0x%x, memory after a clflush 0x%x (#%llu; a GPU write between the two reads also shows here)\\n", v, m, static_cast<unsigned long long>(c));
                v = m;
            }
        }
        if (have && v == prev) continue;
""")
sub("inline std::atomic<std::uint64_t> g_torn{0}, g_twice{0}, g_back{0}, g_jump{0};",
    "inline std::atomic<std::uint64_t> g_torn{0}, g_twice{0}, g_back{0}, g_jump{0}, g_vc_diff{0}; // vc451: the CPU's view differs from memory")

# vw451: the window and the held records, after rc451
VW = r"""} // namespace rc451
// exp 0451 (tags vw451, vc451): see mkvw451b.py
extern "C" void bc5_gp451_stall();
namespace vw451 {
inline bool window_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_LABEL_WINDOW") && lt451::on();
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): BC5_0451_LABEL_WINDOW=1 (at a job timeout: the packets from the label's value now to its next release; the PFP waits and REWINDs of rc451's held images)\n");
        return v;
    }();
    return b;
}
inline bool view_on() { return pi451::env1("BC5_0451_VIEW_CHECK") && lt451::on(); }
// a word's value now: rc451's pool from the pool, else the CPU after a clflush (0xdead0000 + reason when unreadable)
inline std::uint32_t now_at(std::uint64_t a, bool &ok) {
    ok = false;
    if (a >= rc451::kPoolVa && a < rc451::kPoolVa + rc451::kPoolMax * rc451::kBufDw * 4) {
        const std::size_t b = static_cast<std::size_t>((a - rc451::kPoolVa) / (rc451::kBufDw * 4)), o = static_cast<std::size_t>((a - rc451::kPoolVa) % (rc451::kBufDw * 4)) / 4;
        if (b < rc451::g_pool_n && rc451::g_pool[b].cpu != nullptr) { ok = true; return reinterpret_cast<const volatile std::uint32_t *>(rc451::g_pool[b].cpu)[o]; }
        return 0;
    }
    std::uint32_t v = 0;
    if (!pi451::read_safe(reinterpret_cast<const std::uint32_t *>(a), 1, &v)) return 0;
    const volatile std::uint32_t *p = reinterpret_cast<const volatile std::uint32_t *>(a);
    __builtin_ia32_mfence();
    __builtin_ia32_clflush(const_cast<const void *>(static_cast<const volatile void *>(p)));
    __builtin_ia32_mfence();
    ok = true;
    return *p;
}
inline void packet(const char *pre, const std::uint32_t *d, std::size_t i, std::size_t len, std::size_t base) {
    const std::uint32_t h = d[i], op = (h >> 8) & 0xff;
    char s[320];
    bool ok = false;
    if (op == 0x3c && len >= 7) {
        const bool mem = (d[i + 1] & 0x10u) != 0;
        const std::uint64_t a = mem ? ((static_cast<std::uint64_t>(d[i + 2]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 3] & 0xffffu) << 32)) : d[i + 2];
        const std::uint32_t v = mem ? now_at(a, ok) : 0;
        std::snprintf(s, sizeof s, "WAIT_REG_MEM engine %s, %s 0x%llx fn %u ref 0x%x mask 0x%x; now %s0x%x", (d[i + 1] & 0x100u) != 0 ? "PFP" : "ME", mem ? "memory" : "register",
                      static_cast<unsigned long long>(a), d[i + 1] & 7u, d[i + 4], d[i + 5], !mem ? "(a register) " : ok ? "" : "(unreadable) ", v);
    } else if (op == 0x59 && len >= 2) {
        std::snprintf(s, sizeof s, "REWIND dword 0x%08x (VALID %s)", d[i + 1], (d[i + 1] & 0x80000000u) != 0 ? "set" : "CLEAR");
    } else if ((op == 0x3f || op == 0x33) && len >= 4) {
        std::snprintf(s, sizeof s, "%s to 0x%llx, %u dwords, %s", op == 0x33 ? "INDIRECT_BUFFER_CNST" : "INDIRECT_BUFFER",
                      static_cast<unsigned long long>((static_cast<std::uint64_t>(d[i + 1]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 2] & 0xffffu) << 32)), d[i + 3] & 0xfffffu,
                      (d[i + 3] & (1u << 20)) != 0 ? "chain" : "call");
    } else if (op == 0x49 && len >= 8) {
        std::snprintf(s, sizeof s, "RELEASE_MEM event 0x%x to 0x%llx data 0x%x (dword 2 0x%08x)", d[i + 1] & 0x3fu,
                      static_cast<unsigned long long>((static_cast<std::uint64_t>(d[i + 3]) & ~3ull) | (static_cast<std::uint64_t>(d[i + 4] & 0xffffu) << 32)), d[i + 5], d[i + 2]);
    } else {
        std::snprintf(s, sizeof s, "op 0x%02x, %zu dwords%s", op, len, len >= 2 ? "" : "");
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): %s +%zu: %s\n", pre, base + i, s);
}
// decode d[from, to); NOP runs collapsed; at most `cap` packets; only waits and REWINDs when `only` is set
inline void walk(const char *pre, const std::uint32_t *d, std::size_t n, std::size_t from, std::size_t to, std::size_t cap, bool only, bool pfp_only = false) {
    std::size_t shown = 0, nops = 0;
    for (std::size_t i = 0; i < n && i < to && shown < cap;) {
        const std::uint32_t h = d[i], type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16) & 0x3fff; len = c == 0x3fff ? 1 : c + 2; }
        if (i + len > n) break;
        const std::uint32_t op = type == 3 ? (h >> 8) & 0xff : 0x100u;
        if (i >= from) {
            if (op == 0x10 || type == 2) nops++;
            else {
                const bool want = !only || op == 0x59 || (op == 0x3c && len >= 7 && (!pfp_only || (d[i + 1] & 0x100u) != 0));
                if (want) {
                    if (nops != 0 && !only) std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): %s     (%zu NOP packets)\n", pre, nops);
                    nops = 0;
                    packet(pre, d, i, len, 0);
                    shown++;
                }
            }
        }
        i += len;
    }
    if (nops != 0 && !only) std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): %s     (%zu NOP packets)\n", pre, nops);
}
inline void at_timeout() {
    if (view_on()) { // vc451: the GPU's own view of the waited pages, before BC5's record ends the process
        static std::atomic<bool> once{false};
        if (!once.exchange(true)) {
            std::fprintf(stderr, "[bc5] exp 0451 (tag vc451): a job timed out: gp451's GPU view started now\n");
            std::thread([] { bc5_gp451_stall(); }).detach();
        }
    }
    if (!window_on()) return;
    static std::atomic<int> said{0};
    if (said.fetch_add(1) >= 2) return;
    bool ok = false;
    const std::uint32_t V = now_at(lt451::addr(), ok);
    lt451::Site a{}, b{};
    bool fa = false, fb = false;
    {
        std::lock_guard<std::mutex> lk(lt451::g_mu);
        for (std::uint64_t k = lt451::g_site_n, m = 0; k > 0 && m < lt451::kSites; --k, ++m) {
            const lt451::Site &s = lt451::g_site[(k - 1) % lt451::kSites];
            if (s.op == 0x3c) continue;
            if (!fa && s.val == V) a = s, fa = true;
            if (!fb && s.val == V + 1) b = s, fb = true;
            if (fa && fb) break;
        }
    }
    std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): the label 0x%llx = %s0x%x (memory); its release: %s; the next (0x%x): %s\n", static_cast<unsigned long long>(lt451::addr()),
                 ok ? "" : "(unreadable) ", V, fa ? (a.kind == 'j' ? "in a job image" : "in a continuation image") : "not among the sites kept", V + 1,
                 fb ? (b.kind == 'j' ? "in a job image" : "in a continuation image") : "not among the sites kept");
    char pre[96];
    if (fa && a.img != nullptr) {
        std::snprintf(pre, sizeof pre, "%s #%llu (nest %d, slot %d)", a.kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(a.id), a.nest, a.slot);
        const std::size_t from = a.pbase + a.off;
        const bool same = fb && b.img == a.img && b.pbase + b.off > from;
        std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): from the release of 0x%x (piece %u +%u) %s:\n", V, a.piece, a.off,
                     same ? "to the release of the next value, in layout order" : "to the image's end (the next release is elsewhere)");
        walk(pre, a.img, a.img_n, from, same ? b.pbase + b.off + 8 : a.img_n, 400, false);
    }
    if (fb && b.img != nullptr && (!fa || b.img != a.img)) {
        std::snprintf(pre, sizeof pre, "%s #%llu (nest %d, slot %d)", b.kind == 'j' ? "job" : "continuation", static_cast<unsigned long long>(b.id), b.nest, b.slot);
        std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): the image of the next release (0x%x, piece %u +%u), from its start:\n", V + 1, b.piece, b.off);
        walk(pre, b.img, b.img_n, 0, b.pbase + b.off + 8, 400, false);
    }
    std::lock_guard<std::mutex> lk(rc451::g_mu); // the held records: PFP waits and REWINDs in their images
    for (const auto &p : rc451::g_recs) {
        if (p->img_n <= rc451::kD || p->buf >= rc451::g_pool_n) continue;
        std::snprintf(pre, sizeof pre, "continuation #%llu (nest %d, pool buffer %zu, %s)", static_cast<unsigned long long>(p->id), p->nest, p->buf, p->done ? "built" : "not built");
        std::fprintf(stderr, "[bc5] exp 0451 (tag vw451): %s: its PFP-engine waits and REWINDs, and its last packets:\n", pre);
        const std::uint32_t *d = rc451::g_pool[p->buf].cpu + rc451::kD;
        const std::size_t n = p->img_n - rc451::kD;
        walk(pre, d, n, 0, n, 64, true, true);
        walk(pre, d, n, n > 48 ? n - 48 : 0, n, 24, false);
    }
}
} // namespace vw451
"""
sub("} // namespace rc451\n", VW)
sub("    if (r.timed_out) lt451::dump(\"job timed out\"); // exp 0451 (tag lt451)\n",
    "    if (r.timed_out) lt451::dump(\"job timed out\"); // exp 0451 (tag lt451)\n"
    "    if (r.timed_out) vw451::at_timeout(); // exp 0451 (tags vw451, vc451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("vw451b/vc451b: the label's window at a timeout (BC5_0451_LABEL_WINDOW=1); the CPU's view against memory and the GPU's (BC5_0451_VIEW_CHECK=1)")
