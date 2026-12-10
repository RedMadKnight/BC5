# BC5 exp 0451 (tag ws451): u41's catcher, direct.cpp after mkut451b.py (applied last; normal only).
# usage: python3 -I mkws451b.py <direct.cpp after mkut451b.py> <out>
#
# Why (u37-u40, RUNS.md): the gfx label steps back to an older value 0.3-11 ms after the older value's continuation
# was freed at its job's kernel fence, with no BC5 write into the title's commands, consistent DST_SEL MEM in every
# image (offline check of u37), no stale hook word (gh451) and no IB into the title's memory (ut451). The open
# question: does the CP run the older value's image again after its fence, and by which way in?
#
# ws451, BC5_0451_WITNESS=1 (catcher, rides on pm451's GPU marks: needs BC5_0451_PIECE_MARK=1, and sb451):
#   - pm451 already puts a GPU-clock mark (COPY_DATA of the GPU timestamp into a BC5 buffer, one entry per mark id)
#     before every copied piece of every job and every continuation image; the trampoline of a hook enters a
#     continuation at its piece 0 mark. So each piece's entry holds the GPU time of the LAST time the CP entered it.
#   - ws451 keeps each continuation's mark ids, and when the record is freed at its job's fence it keeps the ids and
#     the entries' values then (the last 512 freed records).
#   - At a step back (sb451, first 8): for the older and the newer value's image (continuation or job), every mark:
#     piece, GPU time now, GPU time at the record's fence. A mark whose time moved after the fence = the CP entered
#     that piece again after its job had finished: "RE-ENTERED". Piece 0 moved = entered through its trampoline (a
#     hook into this buffer); only a later piece moved = an IB into the middle of the image. The older's latest mark
#     against the newer's latest says which ran last. Then, over every record freed in the last second, how many
#     have a mark that moved after their fence.
# A mark entry is reused after pm451::kN later marks; an entry whose id no longer matches is skipped ("reused").
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- Rec: the mark ids of its pieces ----
sub("snaps; // src, (n, hash) of the deferred copy\n};",
    "snaps; // src, (n, hash) of the deferred copy\n"
    "    std::vector<std::uint64_t> ws_ids; // exp 0451 (tag ws451): pm451 mark ids of its pieces, under g_mu\n};")

# ---- the switch and the freed ring, between pm451 and rc451 ----
sub("} // namespace pm451\nnamespace rc451 {", r"""} // namespace pm451
namespace ws451 { // exp 0451 (tag ws451): see mkws451b.py
inline bool on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_WITNESS") && pm451::on();
        if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag ws451): BC5_0451_WITNESS=1 (each continuation's pm451 marks kept at its fence; at a step back: did the CP enter the older value's image again after its fence, and where)\n");
        return v;
    }();
    return b;
}
struct Fr { std::uint64_t id = 0, t_free = 0; std::size_t buf = 0; std::vector<std::uint64_t> ids, ts; };
inline std::deque<Fr> g_fr; // under rc451::g_mu
// the mark's GPU time when its entry is still this mark's, else false
inline bool mark_ts(std::uint64_t id, std::uint64_t &v, std::uint32_t &piece) {
    const pm451::M &m = pm451::g_m[id % pm451::kN];
    if (m.id != id) return false;
    piece = m.piece;
    v = pm451::ts(id);
    return true;
}
} // namespace ws451
namespace rc451 {""")

# ---- build: keep the mark ids ----
sub("""            pm451::emit(img.data() + (off[j] - kD - pm451::kGap),
                        pm451::assign(0, rec.seq_set ? rec.seq : 0, rec.id, cr.pieces[j].src, cr.pieces[j].n, j, rec.ring, rec.comp), rec.comp);
""", """            { // exp 0451 (tag ws451): the id kept on the record
                const std::uint64_t ws_id = pm451::assign(0, rec.seq_set ? rec.seq : 0, rec.id, cr.pieces[j].src, cr.pieces[j].n, j, rec.ring, rec.comp);
                pm451::emit(img.data() + (off[j] - kD - pm451::kGap), ws_id, rec.comp);
                if (ws451::on()) { std::lock_guard<std::mutex> lk(g_mu); rec.ws_ids.push_back(ws_id); }
            }
""")

# ---- free: the marks' values at the fence ----
sub("    ev(r.buf, 'F', r.id, r.seq); // exp 0451 (tag rl451)\n", """    ev(r.buf, 'F', r.id, r.seq); // exp 0451 (tag rl451)
    if (ws451::on() && !r.ws_ids.empty()) { // exp 0451 (tag ws451): its marks at its fence
        ws451::Fr f;
        f.id = r.id, f.t_free = pi451::now_ns(), f.buf = r.buf, f.ids = r.ws_ids;
        f.ts.resize(f.ids.size(), 0);
        for (std::size_t k = 0; k < f.ids.size(); ++k) { std::uint32_t pc = 0; if (!ws451::mark_ts(f.ids[k], f.ts[k], pc)) f.ts[k] = ~0ull; }
        if (ws451::g_fr.size() >= 512) ws451::g_fr.pop_front();
        ws451::g_fr.push_back(std::move(f));
    }
""")

# ---- the report at a step back (sb451_dump holds rc451::g_mu) ----
sub("    if (kn == 'c') sb451_rec(\"newer\", in, now);\n", r"""    if (kn == 'c') sb451_rec("newer", in, now);
    if (ws451::on()) { // exp 0451 (tag ws451)
        auto report = [&](const char *who, char k, std::uint64_t id) -> std::uint64_t {
            std::vector<std::uint64_t> ids, at_fence;
            const char *where = "no marks kept";
            std::uint64_t t_free = 0;
            if (k == 'c') {
                for (const auto &q : rc451::g_recs)
                    if (q->id == id) ids = q->ws_ids, where = "held (its job's fence not passed)";
                if (ids.empty())
                    for (auto it = ws451::g_fr.rbegin(); it != ws451::g_fr.rend(); ++it)
                        if (it->id == id) { ids = it->ids, at_fence = it->ts, t_free = it->t_free, where = "freed at its fence"; break; }
            } else if (k == 'j' || k == 'i') {
                for (std::size_t e = 0; e < pm451::kN && ids.size() < 4000; ++e)
                    if (pm451::g_m[e].id != 0 && pm451::g_m[e].cont == 0 && pm451::g_m[e].jid == id) ids.push_back(pm451::g_m[e].id);
                std::sort(ids.begin(), ids.end());
                where = "a job's copied pieces (no fence value kept)";
            }
            std::uint64_t last = 0, last_id = 0;
            std::size_t moved = 0, reused = 0, never = 0;
            bool p0 = false, later = false;
            for (std::size_t m = 0; m < ids.size(); ++m) {
                std::uint64_t v = 0; std::uint32_t pc = 0;
                if (!ws451::mark_ts(ids[m], v, pc)) { reused++; continue; }
                if (v == 0) never++;
                if (v > last) last = v, last_id = ids[m];
                if (m < at_fence.size() && at_fence[m] != ~0ull && v != at_fence[m]) {
                    moved++;
                    (pc == 0 ? p0 : later) = true;
                    if (moved <= 16)
                        std::fprintf(stderr, "[bc5] exp 0451 (tag ws451):   %s %s #%llu: mark %llu (piece %u) RE-ENTERED after its fence: GPU time 0x%llx at the fence, 0x%llx now (+%lld ticks)\n", who,
                                     k == 'c' ? "continuation" : "job", static_cast<unsigned long long>(id), static_cast<unsigned long long>(ids[m]), pc,
                                     static_cast<unsigned long long>(at_fence[m]), static_cast<unsigned long long>(v), static_cast<long long>(v - at_fence[m]));
                }
            }
            std::fprintf(stderr, "[bc5] exp 0451 (tag ws451): %s: %s #%llu, %s: %zu marks (%zu reused, %zu never ran), latest GPU time 0x%llx (mark %llu); %zu moved after the fence%s\n", who,
                         k == 'c' ? "continuation" : k == 'j' ? "job" : k == 'i' ? "in-place piece of job" : k == 'u' ? "title memory" : "(none)", static_cast<unsigned long long>(id), where, ids.size(), reused, never, static_cast<unsigned long long>(last), static_cast<unsigned long long>(last_id), moved,
                         moved == 0 ? "" : p0 && later ? ": through its trampoline (piece 0) and IBs into later pieces" : p0 ? ": through its trampoline (piece 0, a hook into its buffer)" : ": only later pieces (an IB into the middle of the image)");
            if (t_free != 0)
                std::fprintf(stderr, "[bc5] exp 0451 (tag ws451): %s: freed %.3f ms ago\n", who, static_cast<double>(now - t_free) / 1e6);
            return last;
        };
        bool pl = false;
        for (int i = 0; i < 200 && !pl; ++i) {
            pl = pm451::g_mu.try_lock();
            if (!pl) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        if (!pl) std::fprintf(stderr, "[bc5] exp 0451 (tag ws451): pm451's lock not free in 200 ms: no witness\n");
        else {
            const std::uint64_t lo = report("older", ko, io), ln = report("newer", kn, in);
            if (lo != 0 && ln != 0)
                std::fprintf(stderr, "[bc5] exp 0451 (tag ws451): the older value's image last entered %s the newer's (%+lld ticks)\n", lo > ln ? "AFTER" : "before",
                             static_cast<long long>(lo - ln));
            std::size_t recent = 0, re = 0;
            for (const ws451::Fr &f : ws451::g_fr) {
                if (now - f.t_free > 1'000'000'000ull) continue;
                recent++;
                for (std::size_t m = 0; m < f.ids.size(); ++m) {
                    std::uint64_t v = 0; std::uint32_t pc = 0;
                    if (f.ts[m] != ~0ull && ws451::mark_ts(f.ids[m], v, pc) && v != f.ts[m]) { re++; break; }
                }
            }
            std::fprintf(stderr, "[bc5] exp 0451 (tag ws451): of %zu continuations freed in the last second, %zu have a mark that moved after their fence\n", recent, re);
            pm451::g_mu.unlock();
        }
    }
""")
open(out, "wb").write(t.encode("utf-8"))
print("ws451b: pm451 marks kept per continuation and at its fence; at a step back: re-entered after the fence or not, and where (BC5_0451_WITNESS=1)")
