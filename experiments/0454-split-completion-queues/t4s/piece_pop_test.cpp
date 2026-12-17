// the real Device::submit on the recording GPU: the context registers a draw sees behind a push/pop bracket in a piece
#include "bc5/direct.hpp"
#include "bc5/ib_chain.hpp"
#include <amdgpu.h>
#include <windows.h>
#include <cstdio>
#include <map>
#include <string>
#include <vector>
using u32 = uint32_t; using u64 = uint64_t;
extern std::vector<amdgpu_cs_ib_info> g_ibs; const u32 *fake_va(u64);
static int bad = 0;
struct Seen { std::map<u32, u32> r; bool guest; };
static std::vector<Seen> gpu(u64 lo, u64 hi) { // the registers at each NOP mark 0xd0d0
    std::vector<Seen> out; std::map<u32, u32> r;
    for (const auto &ib : g_ibs) {
        u64 a = ib.ib_mc_address; u32 n = ib.size;
        for (int hop = 0; hop < 50; ++hop) {
            const u32 *d = fake_va(a); if (!d) { std::printf("GPU fault %llx\n", (unsigned long long)a); ++bad; return out; }
            u64 na = 0; u32 nn = 0;
            for (u32 i = 0; i < n;) {
                const u32 h = d[i], c = (h >> 16) & 0x3fff, len = (h >> 30) == 3 && c != 0x3fff ? c + 2 : 1, op = (h >> 8) & 0xff;
                if ((h >> 30) == 3) {
                    if (op == 0x3f && (d[i + 3] & (1u << 20))) { na = d[i + 1] | (u64(d[i + 2]) << 32); nn = d[i + 3] & 0xfffff; break; }
                    if (op == 0x69) for (u32 k = 2; k < len; ++k) r[d[i + 1] + k - 2] = d[i + k];
                    if (op == 0x9f) { const u32 *t = reinterpret_cast<const u32 *>(d[i + 1] | (u64(d[i + 2]) << 32)); for (u32 k = 0; k < d[i + 4]; ++k) r[t[2 * k]] = t[2 * k + 1]; }
                    if (op == 0x12) { if (d[i + 1] != 0) { std::printf("cmd %u reached the GPU\n", d[i + 1]); ++bad; } r.clear(); }
                    if (op == 0x2f) out.push_back({r, a >= lo && a < hi});
                }
                i += len;
            }
            if (!nn) break; a = na, n = nn;
        }
    }
    return out;
}
int main(int argc, char **argv) {
    _putenv("BC5_DIRECT_IB_CHAIN=1"); const int want = argc > 1 ? atoi(argv[1]) : 1; if (argc > 2) _putenv(argv[2]);
    auto dev = bc5::direct::Device::open("NUL"); if (!dev) return 2;
    dev->set_state_stack(true);
    u32 *mem = static_cast<u32 *>(VirtualAlloc(reinterpret_cast<void *>(0x1000000000ull), 0x10000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE));
    if (!mem || !dev->map_userptr(reinterpret_cast<u64>(mem), 0x10000)) return 2;
    bc5::policy::FilterOptions opt; opt.mapped = [](u64 a, u64 n) { return a >= 0x1000000000ull && a + n <= 0x1000010000ull; };
    u32 *A = mem, *T = mem + 64, *B = mem + 256, *C = mem + 1024, *R = mem + 2048;
    auto link = [](u32 *p, u32 &q, const u32 *to, u32 n) { const u64 a = reinterpret_cast<u64>(to); p[q++] = 0xc0023f00u, p[q++] = u32(a), p[q++] = u32(a >> 32), p[q++] = (1u << 20) | n; };
    auto set = [](u32 *p, u32 &q, u32 r, u32 v) { p[q++] = 0xc0016900u, p[q++] = r, p[q++] = v; };
    auto draw = [](u32 *p, u32 &q) { p[q++] = 0xc0002f00u, p[q++] = 1; };
    T[0] = 0x311, T[1] = 0x1fd2002, T[2] = 0x312, T[3] = 0x3ff0080;
    u32 nc = 0; set(C, nc, 0x2d5, 5); draw(C, nc); C[nc++] = 0xc0001200u, C[nc++] = 1; draw(C, nc); C[nc++] = 0xc0001200u, C[nc++] = 2; draw(C, nc); // copied: it has a bracket of its own
    u32 nb = 0; for (int k = 0; k < 4; ++k) { B[nb++] = 0xc0001200u, B[nb++] = 1; set(B, nb, 0x314, 7); draw(B, nb); B[nb++] = 0xc0001200u, B[nb++] = 2; } draw(B, nb); link(B, nb, C, nc);
    u32 na = 0; A[na++] = 0xc0039f00u, A[na++] = u32(reinterpret_cast<u64>(T)), A[na++] = u32(reinterpret_cast<u64>(T) >> 32), A[na++] = 0x80000000u, A[na++] = 2; draw(A, na); link(A, na, B, nb); // in a piece, a table
    u32 nr = 0; set(R, nr, 0x314, 0x202); link(R, nr, A, na);
    auto job = [&](const u32 *p, u32 n) { g_ibs.clear(); auto r = dev->submit({p, n}, opt, 1000000000ull); if (!r.ok) { std::printf("rc %d\n", r.rc); ++bad; } return gpu(reinterpret_cast<u64>(mem), reinterpret_cast<u64>(mem) + 0x10000); };
    auto v = job(R, nr);
    const u32 exp[9][3] = {{0x202, 0x1fd2002, 0}, {7, 0, 0}, {7, 0, 0}, {7, 0, 0}, {7, 0, 0}, {0x202, 0x1fd2002, 0}, {0x202, 0x1fd2002, 5}, {0, 0, 0}, {0x202, 0x1fd2002, 5}};
    int wrong = v.size() != 9; for (size_t k = 0; k < v.size(); ++k) {
        auto g = [&](u32 r) { return v[k].r.count(r) ? v[k].r[r] : 0u; };
        std::printf("draw %zu (%s): 314=%x 311=%x 2d5=%x\n", k, v[k].guest ? "guest memory" : "copy", g(0x314), g(0x311), g(0x2d5));
        if (k < 9) wrong += g(0x314) != exp[k][0] || g(0x311) != exp[k][1] || g(0x2d5) != exp[k][2];
        if (k > 0 && v[k].guest) ++wrong; // a piece the filter changed must run as the copy
    }
    u32 n2 = 0; u32 *S = mem + 3000; set(S, n2, 0x314, 0x202); link(S, n2, T + 16, 2); T[16] = 0xc0002f00u, T[17] = 1; // no pop: the piece stays in place
    auto v2 = job(S, n2); if (v2.size() != 1 || !v2[0].guest || v2[0].r[0x314] != 0x202) std::printf("plain job changed\n"), ++bad;
    std::printf("%s: %d wrong (expected %s), %d bad\n", (wrong == 0) == (want == 1) && bad == 0 ? "PASS" : "FAIL", wrong, want ? "none" : "some", bad); std::fflush(stdout);
    std::_Exit(!((wrong == 0) == (want == 1) && bad == 0));
}
