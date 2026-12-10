# BC5 exp 0451 (u92, tag sd451e): sd451d's stuck point from the PFP's own position; backend direct.cpp (after mkwa451c.py).
# usage: python3 -I mksd451e.py <direct.cpp after mkwa451c.py> <out>
#
# Why (RUNS.md, "u91: wa451 on the fourth title, two runs"): sd451d took the CP's point in its piece from BUFSZ alone
# (pl - left). In run 2 BUFSZ was 0 (the piece fully fetched), so it walked to the piece's end and named the draw at
# +303, while the PFP stood at +4 (a WAIT_REG_MEM, the piece's second packet).
#
# The change (catcher only, under sd451's word as before):
#   - bc5_sd451_cp hands CP_IB1_OFFSET (read or not) to sd451c::dump, which hands it and CP_IB1_BASE to more().
#   - more(): when CP_IB1_OFFSET was read and CP_IB1_BASE is the start of the CP's piece (a copied piece: the slot
#     image at its offset; a piece run in place: the guest address), the point is that offset: the walk stops before
#     the packet at it. Otherwise BUFSZ's point as before. Both are printed, with the header of the packet at the
#     chosen point, so the line can be held against CP_PFP_HEADER_DUMP in quick.txt. TODO(verify) on the box that
#     CP_IB1_OFFSET counts dwords from the IB1's start to the PFP's packet (the first run with this script).
#   - The stuck draw is the last draw before that point in the job, in any piece (it was the CP's piece only), so a
#     point at the piece's head names the draw before it instead of "no draw".
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in direct.cpp")
if "tag sd451e" in t:
    sys.exit("sd451e already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


# 1. more(): the point
sub("inline void more(FILE *f, const wg451::Slot &S, const std::vector<Pw> &P, std::size_t kc, long start, std::uint32_t left) {\n"
    "    namespace w = wg451;\n"
    "    namespace d = sd451d;\n"
    "    const d::K &k = d::keys();\n"
    "    const std::size_t pl = w::piece_len(S, kc);\n"
    "    const long fetch = left <= pl ? static_cast<long>(pl - left) : -1;\n"
    "    std::fprintf(f, \"=== sd451d (u89): the CP's fetch point in piece %zu: %s%ld (piece length %zu, BUFSZ %u left)\\n\", kc, fetch < 0 ? \"unknown \" : \"+\", fetch, pl, left);\n",
    "inline std::uint32_t g_sd451e_off = 0; // exp 0451 (u92, tag sd451e): CP_IB1_OFFSET at the stop, set by bc5_sd451_cp\n"
    "inline bool g_sd451e_ok = false;\n"
    "inline void more(FILE *f, const wg451::Slot &S, const std::vector<Pw> &P, std::size_t kc, long start, std::uint32_t left, std::uint64_t ib1 = 0, std::uint32_t off_reg = 0, bool off_ok = false) {\n"
    "    namespace w = wg451;\n"
    "    namespace d = sd451d;\n"
    "    const d::K &k = d::keys();\n"
    "    const std::size_t pl = w::piece_len(S, kc);\n"
    "    const long fetch_end = left <= pl ? static_cast<long>(pl - left) : -1;\n"
    "    // exp 0451 (u92, tag sd451e): the PFP's packet, CP_IB1_OFFSET dwords from the IB1's start, when the IB1 starts at the piece\n"
    "    const std::uint64_t pva = kc < S.pcs.size() ? (S.pcs[kc].inplace ? reinterpret_cast<std::uint64_t>(S.pcs[kc].src) : S.va + 4ull * S.pcs[kc].off) : 0;\n"
    "    const bool at_head = ib1 != 0 && ib1 == pva;\n"
    "    const long pfp = off_ok && at_head && off_reg < pl ? static_cast<long>(off_reg) : -1;\n"
    "    const long fetch = pfp >= 0 ? pfp : fetch_end;\n"
    "    std::uint32_t ph = 0;\n"
    "    const bool ph_ok = fetch >= 0 && kc < P.size() && static_cast<std::size_t>(fetch) < P[kc].g.size();\n"
    "    if (ph_ok) ph = P[kc].g[static_cast<std::size_t>(fetch)];\n"
    "    std::fprintf(f, \"=== sd451d (u92, tag sd451e): the CP's point in piece %zu: %s%ld from %s (CP_IB1_OFFSET %s0x%x, the IB1 %s the piece's start; BUFSZ %u left gives %s%ld; piece length %zu); the packet there: %s0x%08x\\n\", kc,\n"
    "                 fetch < 0 ? \"unknown \" : \"+\", fetch, pfp >= 0 ? \"CP_IB1_OFFSET\" : \"BUFSZ\", off_ok ? \"\" : \"(not read) \", off_reg, at_head ? \"at\" : \"not at\", left, fetch_end < 0 ? \"unknown \" : \"+\", fetch_end, pl,\n"
    "                 ph_ok ? \"\" : \"(none) \", ph);\n")
# 2. the stuck draw: the last one before the point, in any piece
sub("                if (is_draw(op) && (j == kc || fetch < 0)) st = s, mst = m, sop = op, sj = static_cast<std::uint32_t>(j), si = static_cast<std::uint32_t>(i), got = true;\n",
    "                if (is_draw(op)) st = s, mst = m, sop = op, sj = static_cast<std::uint32_t>(j), si = static_cast<std::uint32_t>(i), got = true; // u92 (tag sd451e): any piece before the point\n")
# 3. dump() hands the base and the offset on
sub("    more(f, *S, P, kc, start, left); // exp 0451 (u89, tag sd451d)\n",
    "    more(f, *S, P, kc, start, left, ib1, g_sd451e_off, g_sd451e_ok); // exp 0451 (u89, tag sd451d; u92, tag sd451e)\n")
# 4. bc5_sd451_cp sets them
sub("    bc5::direct::sd451c::dump(ib1, left);\n",
    "    bc5::direct::sd451c::g_sd451e_off = off_reg, bc5::direct::sd451c::g_sd451e_ok = off_ok; // exp 0451 (u92, tag sd451e)\n"
    "    bc5::direct::sd451c::dump(ib1, left);\n")
open(out, "wb").write(t.encode())
print("sd451e: 4 replacements")
