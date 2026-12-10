# BC5 exp 0451 (tag bk451): u84's block watch, backend part, backend/direct.cpp (after mkck451b.py).
# usage: python3 -I mkbk451b.py <direct.cpp> <out>
#
# The unit's bk451 (mkbk451h.py, BC5_0451_BLOCK_WATCH=1) polls the label pages. The backend gives it three things,
# all through weak functions, so nothing changes when the unit's side is absent or off:
#   - bc5_bk451_marks: the sm451 marks page, which BC5 job's prologue began last on each ring, with its kernel seq;
#   - bc5_bk451_job_end: every job finish (slot, kernel seq, ok), told at once;
#   - bc5_bk451_label: wg451's record asks for the last 16 changes of its first unmet wait's label;
#   - bc5_bk451_pages: the pages a job waits on, those a RELEASE_MEM also writes first (gp451's page map; compute
#     releases are not in it, so a page only waited on counts too).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)\n",
    "    pi451::at_finish(slot, seq_no, r.ok, r.timed_out); // exp 0451 (tag pi451)\n"
    "    if (bc5_bk451_job_end != nullptr) bc5_bk451_job_end(slot, seq_no, r.ok ? 1 : 0); // exp 0451 (u84, tag bk451)\n")
sub("            g::ledger_lines(f, st.fa, 8);\n",
    "            g::ledger_lines(f, st.fa, 8);\n"
    "            if (bc5_bk451_label != nullptr) bc5_bk451_label(f, st.fa); // exp 0451 (u84, tag bk451): the label's last changes\n")
# the weak declarations at file scope, before every use
sub("#include \"bc5/ds0439.hpp\" // exp 0439 (tag ds439)\n",
    "#include \"bc5/ds0439.hpp\" // exp 0439 (tag ds439)\n"
    "#include <cstdio> // exp 0451 (u84, tag bk451)\n#include <cstdint>\n"
    "extern \"C\" __attribute__((weak)) void bc5_bk451_job_end(std::uint32_t slot, std::uint64_t seq, int ok); // exp 0451 (u84, tag bk451): the unit's\n"
    "extern \"C\" __attribute__((weak)) void bc5_bk451_label(FILE *f, std::uint64_t a);                       // exp 0451 (u84, tag bk451): the unit's\n")

t += r'''
// exp 0451 (u84, tag bk451): pages that a job waits on and a RELEASE_MEM writes (gp451's page map), for the block watch
extern "C" int bc5_bk451_pages(std::uint64_t *pg, int max) {
    namespace g = bc5::direct::gp451;
    if (pg == nullptr || !g::g_mu.try_lock()) return -1;
    int n = 0;
    for (const auto &e : g::g_pages) // first the pages waited on and released, then the pages only waited on
        if ((e.second & 3) == 3 && n < max) pg[n++] = e.first;
    for (const auto &e : g::g_pages)
        if ((e.second & 3) == 1 && n < max) pg[n++] = e.first;
    g::g_mu.unlock();
    return n;
}
// exp 0451 (u84, tag bk451): the sm451 marks for the unit's block watch (see mkbk451b.py); n rings filled
extern "C" int bc5_bk451_marks(std::uint64_t *id, int *ring, std::uint64_t *seq, int max) {
    namespace g = bc5::direct::gp451;
    if (g::g_mk_cpu == nullptr || id == nullptr || ring == nullptr || seq == nullptr) return 0;
    int n = 0;
    const bool locked = g::g_mu.try_lock();
    for (int r = -1; r < g::kMk - 1 && n < max; ++r, ++n) {
        const std::uint64_t top = g::g_mk_cpu[g::mk_index(r) * 2];
        id[n] = top, ring[n] = r, seq[n] = 0;
        if (locked && top != 0 && g::g_seen[top % 4096].id == top) seq[n] = g::g_seen[top % 4096].seq;
    }
    if (locked) g::g_mu.unlock();
    return n;
}
'''

open(out, "wb").write(t.encode("utf-8"))
print("bk451b: the marks, the job finishes and wg451's first unmet label for the unit's block watch")
