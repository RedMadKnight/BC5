# BC5 exp 0451 (tag cx451): u28's backend, applied to direct.cpp after mkrs451b.py.
# usage: python3 -I mkcx451b.py <direct.cpp after mkrs451b.py> <out>
# For the host's wave catcher (mkcx451h.py), at sw451's stall:
#   bc5_cx451_pgm(pc, out, n): the shader program a wave's PC lies in, from BC5's copies the GPU runs now (rc451's
#     built images): the SET_SH_REG (0x76) pair whose address (LO | HI << 32) << 8 is the nearest at or below the PC
#     (within 64 KiB), with its register offset; the host names the stage from that offset.
#   bc5_cx451_range(lo, hi, f): every packet write into [lo, hi) in those images (RELEASE_MEM, WRITE_DATA, COPY_DATA,
#     ATOMIC_MEM, as mkgp451b.py's scan reads them), and the writes wl451's ledger holds for each address in the range.
# Read-only; nothing is changed in what the GPU runs. Packet layouts: Mesa src/amd/common/sid.h (TODO(verify) the commit).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


CX = r"""
// exp 0451 (tag cx451): u28, see mkcx451b.py
namespace cx451 {
struct Img { std::uint64_t id, seq, buf; std::size_t n; };
inline bool images(std::vector<Img> &v) { // the built continuations (their images stay while the job is in flight)
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = rc451::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) return false;
    std::lock_guard<std::mutex> lk(rc451::g_mu, std::adopt_lock);
    for (const auto &p : rc451::g_recs)
        if (p->done && p->img_n > rc451::kD) v.push_back({p->id, p->seq, p->buf, p->img_n});
    return true;
}
// walk one image's dwords [kD, n) of buffer b, calling fn(dword index, packet pointer, len)
template <class F> inline void walk(std::size_t b, std::size_t n, F &&fn) {
    const std::uint32_t *img = rc451::g_pool[b].cpu;
    if (img == nullptr) return;
    for (std::size_t i = rc451::kD; i < n && i < rc451::kBufDw;) {
        const std::size_t len = gp451::plen(img[i]);
        if (i + len > n) break;
        if ((img[i] >> 30) == 3) fn(i, img + i, len);
        i += len;
    }
}
} // namespace cx451
"""
sub("} // namespace rs451\n", "} // namespace rs451\n" + CX)

sub('extern "C" void bc5_rc451_stall(const std::uint64_t *labels, std::size_t nl) {\n',
    r'''// exp 0451 (tag cx451): u28 (see mkcx451b.py)
extern "C" std::size_t bc5_cx451_pgm(std::uint64_t pc, char *out, std::size_t outn) {
    namespace c = bc5::direct::cx451;
    namespace r = bc5::direct::rc451;
    std::vector<c::Img> im;
    if (outn != 0) out[0] = 0;
    if (!c::images(im)) return 0;
    std::uint64_t best = 0;
    std::size_t hits = 0;
    char line[256] = "";
    for (const c::Img &x : im)
        c::walk(static_cast<std::size_t>(x.buf), x.n, [&](std::size_t i, const std::uint32_t *p, std::size_t len) {
            if (((p[0] >> 8) & 0xffu) != 0x76 || len < 4) return; // SET_SH_REG: reg offset, values
            for (std::size_t k = 2; k + 1 < len; ++k) {
                const std::uint64_t a = ((static_cast<std::uint64_t>(p[k + 1]) << 32) | p[k]) << 8;
                if (a == 0 || a > pc || pc - a >= 0x10000) continue;
                hits++;
                if (a < best) continue;
                best = a;
                std::snprintf(line, sizeof line, "program 0x%llx (+0x%llx) set by SET_SH_REG reg 0x%x (SH offset 0x%x) in record #%llu seq %llu at pool 0x%llx",
                              static_cast<unsigned long long>(a), static_cast<unsigned long long>(pc - a), static_cast<unsigned>(0x2c00 + p[1] + (k - 2)),
                              static_cast<unsigned>(p[1] + (k - 2)), static_cast<unsigned long long>(x.id), static_cast<unsigned long long>(x.seq),
                              static_cast<unsigned long long>(r::kPoolVa + x.buf * r::kBufDw * 4 + i * 4));
            }
        });
    std::snprintf(out, outn, "%s (%zu candidate pairs in %zu images)", best != 0 ? line : "no program address found in rc451's images", hits, im.size());
    return best != 0 ? 1 : 0;
}
extern "C" void bc5_cx451_range(std::uint64_t lo, std::uint64_t hi, FILE *f) {
    namespace c = bc5::direct::cx451;
    namespace r = bc5::direct::rc451;
    namespace g = bc5::direct::gp451;
    if (f == nullptr) return;
    std::vector<c::Img> im;
    std::size_t n = 0;
    if (c::images(im))
        for (const c::Img &x : im)
            c::walk(static_cast<std::size_t>(x.buf), x.n, [&](std::size_t i, const std::uint32_t *p, std::size_t len) {
                const std::uint32_t op = (p[0] >> 8) & 0xffu;
                std::uint64_t dst = 0, val = 0;
                if (op == 0x49 && len >= 7 && (p[2] >> 29) >= 1 && (p[2] >> 29) <= 3) dst = g::a64(p[3], p[4]), val = p[5];
                else if (op == 0x37 && len >= 5 && (((p[1] >> 8) & 0xfu) == 1 || ((p[1] >> 8) & 0xfu) == 2 || ((p[1] >> 8) & 0xfu) == 5)) dst = g::a64(p[2], p[3]), val = p[4];
                else if (op == 0x40 && len >= 6 && (((p[1] >> 8) & 0xfu) == 1 || ((p[1] >> 8) & 0xfu) == 2 || ((p[1] >> 8) & 0xfu) == 5)) dst = g::a64(p[4], p[5]), val = p[2];
                else if (op == 0x1e && len >= 6) dst = g::a64(p[2], p[3]), val = p[4];
                if (dst < lo || dst >= hi || n >= 200) return;
                n++;
                std::fprintf(f, "  image write: %s to 0x%llx value 0x%llx, record #%llu seq %llu at pool 0x%llx\n", g::opname(static_cast<std::uint8_t>(op)), static_cast<unsigned long long>(dst),
                             static_cast<unsigned long long>(val), static_cast<unsigned long long>(x.id), static_cast<unsigned long long>(x.seq),
                             static_cast<unsigned long long>(r::kPoolVa + x.buf * r::kBufDw * 4 + i * 4));
            });
    std::fprintf(f, "  %zu packet writes in rc451's %zu images into [0x%llx, 0x%llx)\n", n, im.size(), static_cast<unsigned long long>(lo), static_cast<unsigned long long>(hi));
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = g::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) {
        std::fprintf(f, "  (the ledger's lock not free in 1 s)\n");
        return;
    }
    std::lock_guard<std::mutex> lk(g::g_mu, std::adopt_lock);
    std::vector<std::uint64_t> as;
    for (const auto &[a, h] : g::g_led)
        if (a >= lo && a < hi) as.push_back(a);
    std::sort(as.begin(), as.end());
    std::fprintf(f, "  the ledger (BC5's job copies at submit) holds %zu written addresses in the range\n", as.size());
    for (std::size_t i = 0; i < as.size() && i < 64; ++i) g::ledger_lines(f, as[i], 8);
}
extern "C" void bc5_rc451_stall(const std::uint64_t *labels, std::size_t nl) {
''')
open(out, "wb").write(t.encode("utf-8"))
print("cx451b: program and writes in rc451's images for the wave catcher")
