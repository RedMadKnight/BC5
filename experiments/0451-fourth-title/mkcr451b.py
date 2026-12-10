# BC5 exp 0451 (tag cr451): u62's catcher, backend/direct.cpp (after mklp451b.py). BC5_0451_CROSS_PRODUCERS=1.
# usage: python3 -I mkcr451b.py <direct.cpp> <out>
#
# Why (u61a, 2026-12-07 19:04): with cf451 the flip labels were no longer held, yet the stop came at the same time.
# At the stall:
#   - all 13 compute jobs in flight, on rings 0-6, wait >= 0x900..0x903 on the per-frame label family
#     0x10042787xx..0x1004278exx (gp451), whose values read 0x8ff..0x900;
#   - the gfx job's releases write those labels (pm451's walk: a RELEASE_MEM of 0x901 to 0x1004278ba0);
#   - the gfx job's own PFP waits on the same family (>= 0x901) are listed as "its writer is on another queue";
#   - the gfx pipe held 149 waves of one shader inside a loop, at memory waits (u58R-u60a: 0 waves, because the CP
#     held earlier, at the flip-label wait).
# Is it a gfx-compute cycle? pm451 walks only gfx jobs and keeps no compute root, so no record pairs a compute job's
# unmet wait with the gfx piece that would release it, or the other way round.
#
# cr451 (catcher; normal and lean builds alike, like pm451; off unless set; needs BC5_0451_PIECE_MARK=1):
#   - keeps the last 32 compute roots, as pm451 keeps gfx roots;
#   - at pm451's timeout record it walks, quietly, every kept gfx root and compute root of the last 10 s;
#   - for each compute job: its unmet waits (address, function, reference, value now), each with the gfx and
#     compute releases to that address in the jobs walked (job, segment, value, gfx mark ran or not);
#   - for each gfx job: its unmet waits whose address a compute job releases, with those releases.
#   A pair that each waits for the other's later release is the cycle. Up to 240 lines.
#   The top's addition (a): each producing release says where it sits in the guest's order (its job's title-order
#   segment and guest address) against where BC5 put it (the job or continuation piece holding its copy, mark ran or
#   not), its ring, and how long ago its job was submitted. A wait with no producer in the jobs walked says so.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# the compute roots and the switch, beside pm451's gfx roots
sub("inline std::uint64_t g_root_n = 0;\n",
    "inline std::uint64_t g_root_n = 0;\n"
    "inline Root g_croot[32];           // exp 0451 (tag cr451): the last compute roots, under g_mu\n"
    "inline std::uint64_t g_croot_n = 0;\n"
    "inline bool cr451_on() { // exp 0451 (tag cr451): see mkcr451b.py\n"
    "    static const bool v = [] {\n"
    "        const char *e = std::getenv(\"BC5_0451_CROSS_PRODUCERS\");\n"
    "        const bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag cr451): BC5_0451_CROSS_PRODUCERS=%d (at a job timeout: each in-flight compute job's unmet waits with the gfx and compute releases to them, and each gfx job's unmet waits a compute job releases)\\n\", b ? 1 : 0);\n"
    "        return b;\n"
    "    }();\n"
    "    return v;\n"
    "}\n")

# keep a compute root where pm451 keeps a gfx one (the jobs with pm451 marks)
sub("        if (!comp) pm451::keep_root(jid, static_cast<int>(ring), ib.data(), ib.size());\n",
    "        if (!comp) pm451::keep_root(jid, static_cast<int>(ring), ib.data(), ib.size());\n"
    "        else if (pm451::cr451_on()) { // exp 0451 (tag cr451)\n"
    "            std::lock_guard<std::mutex> lk(pm451::g_mu);\n"
    "            pm451::Root &cr = pm451::g_croot[pm451::g_croot_n % 32];\n"
    "            cr.jid = jid, cr.seq = 0, cr.ring = static_cast<int>(ring), cr.src = ib.data(), cr.t_ns = pi451::now_ns();\n"
    "            cr.copy.assign(ib.data(), ib.data() + ib.size());\n"
    "            pm451::g_croot_n++;\n"
    "        }\n")

# a quiet walk
sub("    bool capped = false;\n", "    bool capped = false;\n    bool quiet = false; // exp 0451 (tag cr451): collect only, print nothing\n")
sub("    if (c.lines++ >= 3000) return;\n", "    if (c.quiet || c.lines++ >= 3000) return;\n")

# at the end of at_timeout
old_end = ("                         static_cast<unsigned long long>(w.a), w.fn, w.ref, w.now, nw, nw == 0 ? \" (its writer is on another queue)\" : \": \", ws.c_str());\n"
           "        }\n"
           "    }\n"
           "}\n"
           "} // namespace pm451\n")
sub(old_end,
    "                         static_cast<unsigned long long>(w.a), w.fn, w.ref, w.now, nw, nw == 0 ? \" (its writer is on another queue)\" : \": \", ws.c_str());\n"
    "        }\n"
    "    }\n"
    "    if (cr451_on()) { // exp 0451 (tag cr451): the producers across gfx and compute\n"
    "        struct J { bool comp; int ring; std::uint64_t jid; double age; Ctx c; std::vector<const std::uint32_t *> seg_src; };\n"
    "        std::vector<J> js;\n"
    "        std::vector<Root> croots;\n"
    "        {\n"
    "            std::lock_guard<std::mutex> lk(g_mu);\n"
    "            for (std::uint64_t k = g_croot_n, m = 0; k > 0 && m < 32; --k, ++m) croots.push_back(g_croot[(k - 1) % 32]);\n"
    "        }\n"
    "        const std::uint64_t now_ns = pi451::now_ns();\n"
    "        auto add = [&](const Root &r, bool comp) {\n"
    "            const double age = static_cast<double>(now_ns - r.t_ns) / 1e6;\n"
    "            if (r.copy.empty() || age > 10000.0) return;\n"
    "            J j;\n"
    "            j.comp = comp, j.ring = r.ring, j.jid = r.jid, j.age = age;\n"
    "            j.c.quiet = true, j.c.t0 = 0;\n"
    "            if (!comp)\n"
    "                for (std::size_t i = 0; i < ms.size(); ++i)\n"
    "                    if (!ms[i].comp && ms[i].ring == r.ring && ms[i].seq == r.seq && r.seq != 0) j.c.by_src[ms[i].src].push_back(&ms[i]);\n"
    "            walk(j.c, r.src, r.copy.size(), r.copy.data(), 0, \"the root\");\n"
    "            j.seg_src.assign(j.c.segs, nullptr);\n"
    "            for (const auto &[s, v] : j.c.segs_of)\n"
    "                for (const std::size_t g : v)\n"
    "                    if (g < j.seg_src.size()) j.seg_src[g] = s;\n"
    "            js.push_back(std::move(j));\n"
    "        };\n"
    "        for (const Root &r : roots) add(r, false);\n"
    "        for (const Root &r : croots) add(r, true);\n"
    "        auto ran = [&](const J &j, std::size_t seg) -> std::string { // the top's (a): where BC5 put the release, and when its job was submitted\n"
    "            const std::uint32_t *s = seg < j.seg_src.size() ? j.seg_src[seg] : nullptr;\n"
    "            char w[400];\n"
    "            if (j.comp) std::snprintf(w, sizeof w, \"compute, no marks\");\n"
    "            else where(const_cast<Ctx &>(j.c), w, sizeof w, s, 0);\n"
    "            char b[520];\n"
    "            std::snprintf(b, sizeof b, \"guest %p, title order #%zu of its job; BC5: %s; its job submitted %.1f ms ago on %s ring %d\", static_cast<const void *>(s), seg, w, j.age,\n"
    "                          j.comp ? \"compute\" : \"gfx\", j.ring);\n"
    "            return b;\n"
    "        };\n"
    "        std::size_t nl = 0, nc = 0;\n"
    "        for (const J &j : js) nc += j.comp ? 1 : 0;\n"
    "        std::fprintf(stderr, \"[bc5] exp 0451 (tag cr451): %zu gfx and %zu compute jobs of the last 10 s walked; unmet waits and their producers:\\n\", js.size() - nc, nc);\n"
    "        for (const J &j : js) {\n"
    "            for (const Ctx::W &w : j.c.waits) {\n"
    "                if (nl >= 240) break;\n"
    "                if (!w.ok || met(w.fn, w.now, w.ref, w.mask)) continue;\n"
    "                std::string ps;\n"
    "                std::size_t np = 0, nx = 0;\n"
    "                for (const J &k : js)\n"
    "                    for (const Ctx::X &x : k.c.writes) {\n"
    "                        if (x.a != w.a) continue;\n"
    "                        if (k.comp != j.comp) nx++;\n"
    "                        if (np++ >= 8) continue;\n"
    "                        char b[700];\n"
    "                        std::snprintf(b, sizeof b, \"%s%s job %llu ring %d #%zu +%zu %c 0x%x (%s)\", ps.empty() ? \"\" : \"; \", k.comp ? \"compute\" : \"gfx\", static_cast<unsigned long long>(k.jid), k.ring, x.seg,\n"
    "                                      x.off, x.what, x.data, ran(k, x.seg).c_str());\n"
    "                        ps += b;\n"
    "                    }\n"
    "                if (!j.comp && nx == 0) continue; // a gfx wait: only those a compute job releases\n"
    "                nl++;\n"
    "                std::fprintf(stderr, \"[bc5] exp 0451 (tag cr451):   %s job %llu ring %d (%.1f ms ago) #%zu +%zu %s 0x%llx fn %u ref 0x%x now 0x%x: %zu releases in the jobs walked%s%s\\n\", j.comp ? \"compute\" : \"gfx\",\n"
    "                             static_cast<unsigned long long>(j.jid), j.ring, j.age, w.seg, w.off, w.pfp ? \"PFP\" : \"ME\", static_cast<unsigned long long>(w.a), w.fn, w.ref, w.now, np,\n"
    "                             np == 0 ? \" (no producer in the jobs walked: not submitted yet, or in a job older than 10 s)\" : \": \", ps.c_str());\n"
    "            }\n"
    "        }\n"
    "    }\n"
    "}\n"
    "} // namespace pm451\n")

open(out, "wb").write(t.encode("utf-8"))
print("cr451b: at a job timeout, each compute job's unmet waits with their producers, and the gfx waits a compute job releases (BC5_0451_CROSS_PRODUCERS)")
