# BC5 exp 0451 (tags fb451, pc451): u67's backend part, backend src/direct.cpp (u66.be order: before mkrk451x.py).
# usage: python3 -I mkfb451b.py <direct.cpp> <out>
#
# bc5_fb451_held(label, min_age_ns, why, n), for the unit's situation handler BC5_0451_FLIP_CYCLE_BREAK (mkfb451m.py):
#   is a gfx job in flight, older than min_age_ns, held at a memory wait on `label` right now? Read from the GPU's own
#   progress marks (pm451, BC5_0451_PIECE_MARK=1 with BC5_0451_REWIND_CONT=1): of the job's marks the newest one the GPU
#   wrote names the piece the CP is in (as in the u58-u66a records, where lp451 decoded it by hand). If that piece holds a
#   WAIT_REG_MEM (0x3c) or WAIT_REG_MEM64 (0x93) on memory at `label` whose test fails on the label's present value,
#   the job is held there. Returns 1 (held; `why` says where), 0 (no such job), -1 (no marks: cannot tell),
#   -3 (pm451's lock busy: ask again). Run-time state only, never a title id.
#   Packet layout: Mesa src/amd/common/sid.h PKT3_WAIT_REG_MEM (0x3c: dw1 function bits 2:0, MEM_SPACE bit 4, dw2/3
#   address, dw4 reference, dw5 mask), as pm451's walk reads it; 0x93's reference and mask at dw4/dw6 (low halves) as
#   wl451's scan reads it, TODO(verify) as there.
# bc5_pc451_gfx(f) (catcher pc451, normal build, at wg451's record): BC5's last gfx jobs (pm451's roots): job, seq,
#   ring, submit time (CLOCK_MONOTONIC) and age, marks run of all, the newest mark's piece, beside videoOut's list of
#   the presenter's flips not yet complete (bc5_pc451_vo, mkxg451v.py).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


FB = r'''} // namespace pm451
// exp 0451 (tags fb451, pc451): see mkfb451b.py
namespace fb451 {
struct J { std::uint64_t jid = 0, seq = 0, t_ns = 0; int ring = -1; std::size_t total = 0, ran = 0; pm451::M last{}; std::uint64_t last_ts = 0; };
// the last gfx roots with a seq, older than min_age_ns, and their marks (run count, the newest run one); false: lock busy
inline bool jobs(std::uint64_t min_age_ns, std::vector<J> &out, bool wait) {
    std::unique_lock<std::mutex> lk(pm451::g_mu, std::defer_lock);
    if (wait) {
        for (int i = 0; i < 200 && !lk.try_lock(); ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        if (!lk.owns_lock()) return false;
    } else if (!lk.try_lock()) {
        return false;
    }
    const std::uint64_t now = pi451::now_ns();
    for (std::uint64_t k = pm451::g_root_n, m = 0; k > 0 && m < 16; --k, ++m) {
        const pm451::Root &r = pm451::g_root[(k - 1) % 16];
        if (r.seq == 0 || now - r.t_ns < min_age_ns) continue;
        J j;
        j.jid = r.jid, j.seq = r.seq, j.t_ns = r.t_ns, j.ring = r.ring;
        out.push_back(j);
    }
    if (out.empty()) return true;
    for (std::size_t e = 0; e < pm451::kN; ++e) {
        const pm451::M &m = pm451::g_m[e];
        if (m.id == 0 || m.comp) continue;
        for (J &j : out) {
            if (m.ring != j.ring || m.seq != j.seq) continue;
            j.total++;
            const std::uint64_t ts = pm451::ts(m.id);
            if (ts != 0) {
                j.ran++;
                if (ts > j.last_ts) j.last_ts = ts, j.last = m;
            }
        }
    }
    return true;
}
} // namespace fb451
extern "C" int bc5_fb451_held(std::uint64_t label, std::uint64_t min_age_ns, char *why, std::size_t whyn) {
    if (why != nullptr && whyn != 0) why[0] = 0;
    if (!pm451::ready()) return -1;
    std::vector<fb451::J> js;
    if (!fb451::jobs(min_age_ns, js, false)) return -3;
    const std::uint64_t now = pi451::now_ns();
    for (const fb451::J &j : js) {
        if (j.ran == 0 || j.ran >= j.total || j.last.src == nullptr || j.last.n == 0) continue; // not begun, or every piece entered
        const std::uint32_t n = std::min<std::uint32_t>(j.last.n, 4096);
        std::vector<std::uint32_t> w(n);
        if (!lp451::rd(reinterpret_cast<std::uint64_t>(j.last.src), w.data(), n)) continue;
        std::uint64_t lv = 0;
        if (!lp451::rd(label & ~7ull, reinterpret_cast<std::uint32_t *>(&lv), 2)) return 0;
        for (std::uint32_t i = 0; i < n;) {
            const std::uint32_t h = w[i];
            std::uint32_t len = 1;
            if ((h >> 30) == 3 || (h >> 30) == 0) {
                const std::uint32_t c = (h >> 16) & 0x3fffu;
                len = c == 0x3fffu ? 1 : c + 2;
            }
            if (i + len > n) break;
            const std::uint32_t op = (h >> 8) & 0xffu;
            if ((h >> 30) == 3 && ((op == 0x3c && len >= 7) || (op == 0x93 && len >= 9)) && ((w[i + 1] >> 4) & 1u) != 0) {
                const std::uint64_t a = (static_cast<std::uint64_t>(w[i + 2]) & ~3ull) | (static_cast<std::uint64_t>(w[i + 3] & 0xffffu) << 32);
                const std::uint32_t fn = w[i + 1] & 7u, ref = w[i + 4], mask = op == 0x3c ? w[i + 5] : w[i + 6];
                const std::uint32_t now_v = static_cast<std::uint32_t>(a == label ? lv : lv >> 32);
                if ((a == label || a == label + 4) && !pm451::met(fn, now_v, ref, mask)) {
                    if (why != nullptr && whyn != 0)
                        std::snprintf(why, whyn, "gfx job %llu (seq %llu, ring %d, %.1f ms since its submit; %zu of %zu marks run) is at piece %u (guest %p, %u dwords) +%u: %s on 0x%llx fn %u ref 0x%x, the label is 0x%llx",
                                      static_cast<unsigned long long>(j.jid), static_cast<unsigned long long>(j.seq), j.ring, static_cast<double>(now - j.t_ns) / 1e6, j.ran, j.total, j.last.piece,
                                      static_cast<const void *>(j.last.src), j.last.n, i, op == 0x93 ? "WAIT_REG_MEM64" : "WAIT_REG_MEM", static_cast<unsigned long long>(a), fn, ref,
                                      static_cast<unsigned long long>(lv));
                    return 1;
                }
            }
            i += len;
        }
    }
    return 0;
}
extern "C" void bc5_pc451_gfx(FILE *f) {
    if (f == nullptr) return;
    if (!pm451::ready()) {
        std::fprintf(f, "pc451: no pm451 marks (BC5_0451_PIECE_MARK, BC5_0451_REWIND_CONT): no gfx job list\n");
        return;
    }
    std::vector<fb451::J> js;
    if (!fb451::jobs(0, js, true)) {
        std::fprintf(f, "pc451: pm451's lock not free in 200 ms: no gfx job list\n");
        return;
    }
    const std::uint64_t now = pi451::now_ns();
    std::fprintf(f, "pc451: BC5's last %zu gfx jobs (newest first; monotonic now %llu ns):\n", js.size(), static_cast<unsigned long long>(now));
    for (const fb451::J &j : js)
        std::fprintf(f, "pc451:   gfx job %llu seq %llu ring %d: submitted at %llu (%.1f ms ago); %zu of %zu marks run%s; newest mark: piece %u, guest %p, %u dwords\n",
                     static_cast<unsigned long long>(j.jid), static_cast<unsigned long long>(j.seq), j.ring, static_cast<unsigned long long>(j.t_ns), static_cast<double>(now - j.t_ns) / 1e6, j.ran,
                     j.total, j.ran == 0 ? " (not begun)" : j.ran >= j.total ? " (every piece entered)" : " (held or running)", j.last.piece, static_cast<const void *>(j.last.src), j.last.n);
}
// exp 0451 (tag gr451): the age in ms of the oldest rc451 record still waiting for the title's VALID (0: none)
'''

sub("} // namespace pm451\n// exp 0451 (tag gr451): the age in ms of the oldest rc451 record still waiting for the title's VALID (0: none)\n", FB)
if "#include <thread>" not in t:
    sub("#include <functional> // exp 0451 (tags gp451, wl451)\n", "#include <functional> // exp 0451 (tags gp451, wl451)\n#include <thread> // exp 0451 (tag fb451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("fb451b: bc5_fb451_held (a gfx job held at a label wait, from pm451's marks) and bc5_pc451_gfx (the record's gfx job list)")
