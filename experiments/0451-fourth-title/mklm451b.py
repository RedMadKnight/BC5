# BC5 exp 0451 (tags mk451, dl451, lm451): u54's backend part, direct.cpp after mkcz451c.py (applied last).
# Host part: mklm451h.py. usage: python3 -I mklm451b.py <direct.cpp after mkcz451c.py> <out>
#
# The top's decisions on u53's census (RUNS.md, u53), each behind its own switch, off in code:
#
# mk451, BC5_0451_MARKER3=1: ix451's classifier accepts the 0xc343 marker in its WR_ONE_ADDR form (WRITE_DATA,
#   DST_SEL 0, dword 1 bit 16, several data words to the one register 0xc342 or 0xc343; u53 printed
#   c0043704 06010000 0000c343 0 n 0). Before, only the form whose registers fit in 0xc342-0xc343 was accepted.
#
# dl451, BC5_0451_DMA_LIVE=1: in a piece that runs in place, DMA_DATA reads its source live, as on the console:
#   a difference in dwords 2-3 only (the source the filter replaced with BC5's submit-time snapshot) does not count
#   as an edit. Copied pieces keep the snapshot, which fixed F172 (exp 0122: the second title's menu text, staging
#   rewritten before BC5's late copy ran).
#
# lm451, BC5_0451_LABEL_MAP=1: before the pieces are checked, every label operand of the job (WRITE_DATA to memory,
#   RELEASE_MEM, EVENT_WRITE_EOP, ATOMIC_MEM, and the target of a memory WAIT_REG_MEM[64]) that the job's mapped test
#   calls unmapped is mapped for the GPU as a userptr: the 64-KiB grain around it, clipped to its VMA (or its 4-KiB
#   page when the grain meets an existing mapping), if the VMA is anonymous and read-write. This is the unified memory
#   model: the console's GPU reaches that memory. The mapping is made under the device mutex the submit already holds
#   (Device::map_userptr's own steps, without its lock) and is named to the host through bc5_lm451_owned(), so the
#   host's anonymous-memory revalidation (which unmaps userptrs outside the guest span) leaves it. The host's mapped
#   test sees it from the next submit on (the BO list is rebuilt: list_gen). Owner record: for each new grain (40
#   printed), the label, the /proc/self/maps line, whether it lies in the guest span (0x40000-0xfbffffffff, the
#   anonymous walk's) and on the submitting thread's stack, the thread's name, the packet and the result.
#   No CPU replay is added: u53's p109 counters show the dropped handshake packets were not replayed on the CPU.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


t = "#include <pthread.h> // exp 0451 (tag lm451)\n" + t

# ---- the switches, ahead of the classifier ----
sub("namespace ix451 { // exp 0451 (tags ix451, cz451): see mkix451b.py\ninline bool census_on() {\n",
    r'''namespace ix451 { // exp 0451 (tags ix451, cz451): see mkix451b.py
inline bool sw451(const char *n, const char *what) { // exp 0451 (tags mk451, dl451, lm451)
    const char *e = std::getenv(n);
    const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
    std::fprintf(stderr, "[bc5] exp 0451 (tag lm451): %s=%d (%s)\n", n, v ? 1 : 0, what);
    return v;
}
inline bool marker3() { static const bool b = sw451("BC5_0451_MARKER3", "the 0xc343 marker's WR_ONE_ADDR form passes in place"); return b; }
inline bool dma_live() { static const bool b = sw451("BC5_0451_DMA_LIVE", "DMA_DATA reads its source live in pieces run in place"); return b; }
inline bool label_map() { static const bool b = sw451("BC5_0451_LABEL_MAP", "unmapped label operands mapped for the GPU"); return b; }
inline bool census_on() {
''')
sub("constexpr std::uint32_t kRewind = 0x10001, kMarkerU = 0x10002, kMarkerW = 0x10003, kRelField = 0x10004;\n"
    "inline bool accepted(std::uint32_t c) { return c >= kRewind && c <= kRelField; }\n",
    "constexpr std::uint32_t kRewind = 0x10001, kMarkerU = 0x10002, kMarkerW = 0x10003, kRelField = 0x10004;\n"
    "constexpr std::uint32_t kDmaLive = 0x10005; // exp 0451 (tag dl451)\n"
    "inline bool accepted(std::uint32_t c) { return c >= kRewind && c <= kDmaLive; }\n")
sub("        if (((s[1] >> 8) & 0xfu) == 0 && s[2] >= 0xc342 && s[2] + (len - 4) - 1 <= 0xc343) return kMarkerW;\n",
    "        if (((s[1] >> 8) & 0xfu) == 0 && s[2] >= 0xc342 && s[2] + (len - 4) - 1 <= 0xc343) return kMarkerW;\n"
    "        if (marker3() && ((s[1] >> 8) & 0xfu) == 0 && ((s[1] >> 16) & 1u) != 0 && s[2] >= 0xc342 && s[2] <= 0xc343) return kMarkerW; // exp 0451 (tag mk451): WR_ONE_ADDR\n")
sub("        return kRelField;\n    }\n    return blocking();\n}\n",
    "        return kRelField;\n    }\n"
    "    if (op == 0x50 && len >= 7 && dma_live()) { // exp 0451 (tag dl451): only the source (dwords 2-3) differs\n"
    "        for (std::size_t j = 0; j < len; ++j)\n"
    "            if (s[j] != d[j] && j != 2 && j != 3) return blocking();\n"
    "        return kDmaLive;\n"
    "    }\n"
    "    return blocking();\n}\n")
sub('    if (c == kRelField) return "RELEASE_MEM/EOP INT_SEL/DST_SEL (passed)";\n',
    '    if (c == kRelField) return "RELEASE_MEM/EOP INT_SEL/DST_SEL (passed)";\n'
    '    if (c == kDmaLive) return "DMA_DATA source live (passed)";\n')

# ---- lm451's record and the host's question ----
sub("SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,\n",
    r'''namespace lm451 { // exp 0451 (tag lm451): the label grains mapped for the GPU
inline std::mutex mu;
inline std::vector<std::pair<std::uint64_t, std::uint64_t>> maps; // under mu
inline std::atomic<std::uint64_t> g_seen{0}, g_mapped{0}, g_failed{0}, g_skipped{0};
} // namespace lm451
extern "C" bool bc5_lm451_owned(std::uint64_t va) { // the host's revalidation leaves these mapped
    std::lock_guard<std::mutex> lk(lm451::mu);
    for (const auto &[a, n] : lm451::maps)
        if (va == a) return true;
    return false;
}
SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,
''')

sub("    std::vector<char> ix_ok(pieces.size(), 0); // exp 0451 (tags ix451, cz451): pieces that will run in place\n",
    r'''    if (ix451::label_map() && opt.mapped) { // exp 0451 (tag lm451): see mklm451b.py; under impl_->mutex
        static std::vector<std::uint64_t> lm_tried; // 64-KiB grains tried
        static std::uint64_t lm_said = 0;
        auto lm_map = [&](std::uint64_t a, std::uint32_t op, std::size_t k) {
            const std::uint64_t g = a & ~0xffffull;
            if (std::find(lm_tried.begin(), lm_tried.end(), g) != lm_tried.end()) return;
            lm_tried.push_back(g);
            lm451::g_seen++;
            std::uint64_t vs = 0, ve = 0;
            char perms[8] = {}, line[512] = "(no VMA)";
            if (FILE *f = std::fopen("/proc/self/maps", "r")) {
                char buf[512];
                while (std::fgets(buf, sizeof buf, f) != nullptr) {
                    unsigned long long s0 = 0, e0 = 0;
                    char pm[8] = {};
                    if (std::sscanf(buf, "%llx-%llx %7s", &s0, &e0, pm) == 3 && a >= s0 && a < e0) {
                        vs = s0; ve = e0;
                        std::memcpy(perms, pm, sizeof perms);
                        std::snprintf(line, sizeof line, "%s", buf);
                        if (char *nl = std::strchr(line, '\n')) *nl = 0;
                        break;
                    }
                }
                std::fclose(f);
            }
            const bool anon = vs != 0 && std::strchr(line, '/') == nullptr && perms[0] == 'r' && perms[1] == 'w';
            bool on_stack = false;
            pthread_attr_t at;
            if (pthread_getattr_np(pthread_self(), &at) == 0) {
                void *sa = nullptr;
                std::size_t ss = 0;
                if (pthread_attr_getstack(&at, &sa, &ss) == 0)
                    on_stack = a >= reinterpret_cast<std::uint64_t>(sa) && a < reinterpret_cast<std::uint64_t>(sa) + ss;
                pthread_attr_destroy(&at);
            }
            char tn[32] = "?";
            pthread_getname_np(pthread_self(), tn, sizeof tn);
            const bool guest = a >= 0x40000ull && a <= 0xfbffffffffull;
            int rc = -1;
            std::uint64_t w0 = 0, w1 = 0;
            if (anon) {
                auto overl = [&](std::uint64_t x0, std::uint64_t x1) {
                    for (const auto &u : impl_->userptrs)
                        if (x0 < u.va + u.size && u.va < x1) return true;
                    return false;
                };
                w0 = std::max<std::uint64_t>(vs, g);
                w1 = std::min<std::uint64_t>(ve, g + 0x10000);
                if (overl(w0, w1)) {
                    w0 = a & ~0xfffull;
                    w1 = (a + 8 + 0xfff) & ~0xfffull;
                    if (overl(w0, w1)) { w0 = w1 = 0; rc = -2; }
                }
                if (w1 > w0) {
                    UserptrBo u;
                    u.va = w0;
                    u.size = w1 - w0;
                    u.readonly = false;
                    rc = amdgpu_create_bo_from_user_mem(impl_->dev, reinterpret_cast<void *>(w0), u.size, &u.bo);
                    if (rc == 0) {
                        rc = impl_->va_map(u.bo, 0, u.size, w0, AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | uc439_flags(w0, u.size));
                        if (rc != 0) amdgpu_bo_free(u.bo);
                    }
                    if (rc == 0) {
                        impl_->userptrs.push_back(u);
                        impl_->a2_insert({u.va, u.size, u.readonly, false}); // exp 0438 (tag a2)
                        impl_->list_gen++;
                        { std::lock_guard<std::mutex> lk(lm451::mu); lm451::maps.emplace_back(u.va, u.size); }
                        lm451::g_mapped++;
                    } else {
                        lm451::g_failed++;
                    }
                }
            } else {
                lm451::g_skipped++;
            }
            if (lm_said++ < 40)
                std::fprintf(stderr, "[bc5] exp 0451 (tag lm451): label 0x%llx (op 0x%02x, piece %zu, ring %d, thread %s): VMA [%s]; in the guest span %d, on this thread's stack %d; %s 0x%llx+0x%llx rc %d (seen %llu, mapped %llu, failed %llu, skipped %llu)\n",
                             static_cast<unsigned long long>(a), op, k, ring, tn, line, guest ? 1 : 0, on_stack ? 1 : 0,
                             anon ? "mapped" : "not anonymous rw, left", static_cast<unsigned long long>(w0), static_cast<unsigned long long>(w1 - w0), rc,
                             static_cast<unsigned long long>(lm451::g_seen.load()), static_cast<unsigned long long>(lm451::g_mapped.load()),
                             static_cast<unsigned long long>(lm451::g_failed.load()), static_cast<unsigned long long>(lm451::g_skipped.load()));
        };
        for (std::size_t k = 0; k < pieces.size(); ++k) {
            const std::uint32_t *ls = pieces[k].src;
            const std::size_t ln = pieces[k].n;
            for (std::size_t i = 0; i < ln;) {
                const std::size_t len = ix451::cz_len(ls, i, ln);
                const std::uint32_t h = ls[i], op = (h >> 8) & 0xffu;
                std::uint64_t a = 0;
                if ((h >> 30) == 3) {
                    a = ix451::cz_label_of(ls + i, len, op);
                    if (a == 0 && (op == 0x3c || op == 0x93) && len >= 4 && ((ls[i + 1] >> 4) & 1u) != 0)
                        a = (static_cast<std::uint64_t>(ls[i + 2]) & ~3ull) | (static_cast<std::uint64_t>(ls[i + 3] & 0xffffu) << 32);
                }
                if (a != 0 && !opt.mapped(a, 8)) lm_map(a, op, k);
                i += len == 0 ? 1 : len;
            }
        }
    }
    std::vector<char> ix_ok(pieces.size(), 0); // exp 0451 (tags ix451, cz451): pieces that will run in place
''')

open(out, "wb").write(t.encode("utf-8"))
print("mk451/dl451/lm451: the marker's WR_ONE_ADDR form, DMA_DATA live in place, unmapped labels mapped for the GPU")
