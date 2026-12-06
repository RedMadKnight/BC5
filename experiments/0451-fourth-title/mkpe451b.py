# BC5 exp 0451 (tag pe451): pi451's check of a timed-out or stalled job prints a line even when every copied piece is
# still equal to the guest's (backend direct.cpp; with BC5_0451_PIECE_DETECT=1, as pi451).
# usage: python -I mkpe451b.py <backend/src/direct.cpp after mkpi451b.py> <out>
# Why: in run u23b the hung dcb's copies were compared when its 2-s fence wait timed out, and that check printed only
# differences, so "equal" and "not checked" could not be told apart (RUNS.md, u23 findings).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""inline void check_job(int slot, Job &j, const char *when) {
    const std::uint64_t now = now_ns();
    std::vector<std::uint32_t> live;
""", """inline void check_job(int slot, Job &j, const char *when) {
    const std::uint64_t now = now_ns();
    std::vector<std::uint32_t> live;
    const std::uint64_t pe_changed = g_changed.load(), pe_unread = g_unreadable.load(); // exp 0451 (tag pe451); callers hold g_mu
""")

sub("""                         s.copy[first], live[first], op, pkt, first - pkt, ms, s.late ? ", copied again late" : "");
    }
}
""", """                         s.copy[first], live[first], op, pkt, first - pkt, ms, s.late ? ", copied again late" : "");
    }
    if (std::strcmp(when, "job done") != 0) // exp 0451 (tag pe451): the timed-out and stall checks always say what they found
        std::fprintf(stderr, "[bc5] exp 0451 (tag pe451): %s: ring %d seq %llu slot %d: %zu copied pieces compared, %llu changed, %llu unreadable%s\\n", when, j.ring,
                     static_cast<unsigned long long>(j.seq), slot, j.s.size(), static_cast<unsigned long long>(g_changed.load() - pe_changed),
                     static_cast<unsigned long long>(g_unreadable.load() - pe_unread), g_changed.load() == pe_changed && g_unreadable.load() == pe_unread ? " (all equal)" : "");
}
""")

if "#include <cstring>" not in t:
    sub("#include <cstdint>\n", "#include <cstdint>\n#include <cstring>\n")
open(out, "wb").write(t.encode("utf-8"))
print("pe451: pi451's timed-out and stall checks print a line when all equal")
