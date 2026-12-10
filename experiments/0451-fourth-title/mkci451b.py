# BC5 exp 0451 (tag ci451): u65's additions to co451, backend/direct.cpp after mkco451b.py (and mkrf451b.py).
# usage: python3 -I mkci451b.py <direct.cpp> <out>
#
# Why (u64a, 2026-12-08 09:18): the gfx CP held with IB1 in the title's memory, in-place piece 252 of job #3018, fully
# fetched; co451 said "the IB1 is in no region BC5 knows the length of", since it knew the pool and slot IBs only.
# CP_COHER_CNTL read 0x04000000 (DB_ACTION_ENA alone) over a full range, with COHER_CNT_NEQ_ZERO.
#   1. (under BC5_0451_COHER_DECODE=1, co451's word) the region may also be a piece of a kept slot that BC5 ran in
#      place: wg451's slot pieces (guest source, dwords, in-place flag). The held piece is then that piece.
#   2. (BC5_0451_COHER_LAST=1, new word) at the record, over the region up to the fetch point: the last 12 packets of
#      ACQUIRE_MEM, SURFACE_SYNC, EVENT_WRITE and the cache/flush RELEASE_MEMs the CP took, each with its
#      CP_COHER_CNTL bits (SURFACE_SYNC) or GCR_CNTL bits (ACQUIRE_MEM) named, and the last DB-flush event
#      (EVENT_WRITE or RELEASE_MEM of type DB_CACHE_FLUSH_AND_INV 0x2a, FLUSH_AND_INV_DB_DATA_TS 0x2b,
#      FLUSH_AND_INV_DB_META 0x2c) with how far before the fetch point it lies.
# Packet numbers and fields: Mesa src/amd/common/sid.h (PKT3_SURFACE_SYNC 0x43, V_028A90_* event types; TODO(verify)
# the commit); CP_COHER_CNTL bit names from umr's /usr/share/umr/database/ip/gc_10_1_0.reg on the box.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# SURFACE_SYNC named and decoded
sub('    case 0x40: return "COPY_DATA";\n    case 0x42: return "PFP_SYNC_ME";\n', '    case 0x40: return "COPY_DATA";\n    case 0x42: return "PFP_SYNC_ME";\n    case 0x43: return "SURFACE_SYNC"; // exp 0451 (tag ci451)\n')
sub("    } else if (op == 0x46 && len >= 2) {\n        std::fprintf(f, \" | event type 0x%x index %u\", p[1] & 0x3fu, (p[1] >> 8) & 0xfu);\n",
    "    } else if (op == 0x43 && len >= 5) { // exp 0451 (tag ci451)\n"
    "        std::fprintf(f, \" | CP_COHER_CNTL 0x%08x SIZE 0x%x BASE 0x%x POLL 0x%x\", p[1], p[2], p[3], p[4]);\n"
    "        coher(f, p[1]);\n"
    "    } else if (op == 0x46 && len >= 2) {\n        std::fprintf(f, \" | event type 0x%x index %u\", p[1] & 0x3fu, (p[1] >> 8) & 0xfu);\n")
# CP_COHER_CNTL bit names (umr gc_10_1_0.reg), before line()
sub("struct Mk { std::size_t at = 0;",
    "inline void coher(FILE *f, std::uint32_t c) { // exp 0451 (tag ci451): CP_COHER_CNTL, umr's gc_10_1_0.reg\n"
    "    static const struct { int b; const char *n; } k[] = {{3, \"TC_NC_ACTION_ENA\"}, {4, \"TC_WC_ACTION_ENA\"}, {5, \"TC_INV_METADATA_ACTION_ENA\"}, {15, \"TCL1_VOL_ACTION_ENA\"},\n"
    "                                                         {18, \"TC_WB_ACTION_ENA\"}, {22, \"TCL1_ACTION_ENA\"}, {23, \"TC_ACTION_ENA\"}, {25, \"CB_ACTION_ENA\"}, {26, \"DB_ACTION_ENA\"},\n"
    "                                                         {27, \"SH_KCACHE_ACTION_ENA\"}, {28, \"SH_KCACHE_VOL_ACTION_ENA\"}, {29, \"SH_ICACHE_ACTION_ENA\"}, {30, \"SH_KCACHE_WB_ACTION_ENA\"}};\n"
    "    std::fprintf(f, \" [\");\n"
    "    for (const auto &e : k) if (((c >> e.b) & 1u) != 0) std::fprintf(f, \" %s\", e.n);\n"
    "    std::fprintf(f, \" ]\");\n"
    "}\n"
    "inline bool db_flush(std::uint32_t ev) { ev &= 0x3fu; return ev == 0x2a || ev == 0x2b || ev == 0x2c; }\n"
    "struct Mk { std::size_t at = 0;")
# 1. in-place pieces of kept slots
sub("""                    std::snprintf(what, sizeof what, "BC5 slot %d's kernel IB at 0x%llx (%u dwords), job gp #%llu", k, static_cast<unsigned long long>(va), dw, static_cast<unsigned long long>(s.gp));
                }
""", """                    std::snprintf(what, sizeof what, "BC5 slot %d's kernel IB at 0x%llx (%u dwords), job gp #%llu", k, static_cast<unsigned long long>(va), dw, static_cast<unsigned long long>(s.gp));
                }
        if (n == 0) // exp 0451 (tag ci451): a piece BC5 ran in place, in the title's memory
            for (const auto &[k, s] : w::g_slot)
                for (std::size_t q = 0; q < s.pcs.size(); ++q) {
                    const std::uint64_t a0 = reinterpret_cast<std::uint64_t>(s.pcs[q].src);
                    if (n == 0 && s.pcs[q].inplace && s.pcs[q].n != 0 && ib1 >= a0 && ib1 < a0 + s.pcs[q].n * 4) {
                        base = a0, n = s.pcs[q].n;
                        std::snprintf(what, sizeof what, "the title's memory: in-place piece %zu of slot %d's job gp #%llu (%zu dwords)", q, k, static_cast<unsigned long long>(s.gp), s.pcs[q].n);
                    }
                }
""")
# 2. the last coherence packets before the fetch point
sub('    std::fprintf(f, "=== co451 end\\n");\n',
    """    if (gp451::env1("BC5_0451_COHER_LAST")) { // exp 0451 (tag ci451)
        const std::size_t end = fetch != static_cast<std::size_t>(-1) ? std::min(fetch, n) : n;
        std::vector<std::size_t> last;
        std::size_t dbf = static_cast<std::size_t>(-1);
        for (std::size_t i = 0; i < end;) {
            const std::uint32_t h = v[i];
            const std::size_t len = gp451::plen(h);
            if (i + len > n) break;
            const std::uint32_t op = (h >> 30) == 3 ? (h >> 8) & 0xffu : 0x100u;
            const bool ev = (op == 0x46 && len >= 2) || (op == 0x49 && len >= 7);
            if (op == 0x58 || op == 0x43 || ev) {
                last.push_back(i);
                if (last.size() > 12) last.erase(last.begin());
            }
            if (ev && c::db_flush(v[i + 1])) dbf = i;
            i += len;
        }
        std::fprintf(f, "--- ci451: the last %zu ACQUIRE_MEM / SURFACE_SYNC / EVENT_WRITE / RELEASE_MEM packets before dword %zu (the fetch point or the region's end)\\n", last.size(), end);
        for (const std::size_t i : last) c::line(f, v.data() + i, gp451::plen(v[i]), i, 0, 0, 0);
        if (dbf != static_cast<std::size_t>(-1)) {
            std::fprintf(f, "--- ci451: the last DB-flush event, %zu dwords before dword %zu:\\n", end - dbf, end);
            c::line(f, v.data() + dbf, gp451::plen(v[dbf]), dbf, 0, 0, 0);
        } else {
            std::fprintf(f, "--- ci451: no DB-flush event (EVENT_WRITE or RELEASE_MEM of type 0x2a, 0x2b, 0x2c) in dwords 0-%zu of the region\\n", end);
        }
    }
    std::fprintf(f, "=== co451 end\\n");
""")
open(out, "wb").write(t.encode("utf-8"))
print("ci451b: co451 decodes in-place pieces; the last coherence packets and DB-flush event before the fetch point (BC5_0451_COHER_LAST=1)")
