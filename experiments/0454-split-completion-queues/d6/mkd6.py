#!/usr/bin/env python3
# exp 0454 d6 (2026-12-09): the cheap form of rs454, on bake 0454's unit src/libs/bc5LleAgc.cpp (9038a1ee).
# Exact replacements; each must match once, or nothing is written.
#   rs454 today copies every marked buffer's words (one vector per buffer) and replays every packet from the copy.
#   d6 keeps, per marked buffer, ONE allocation (an arena) made from the job's own linear walk at the same moment:
#     - the table of packet starts: offset and header of every packet (8 bytes a packet), so the replay walks the job's
#       own boundaries and decodes each packet by the job's header even where the guest has rewritten the memory;
#     - the words (header and body) only of the packets whose body the replay reads to act or to fire: the a109 set
#       (0x3c 0x93 0x37 0x1e 0x40, and 0x49 0x47) with mark 0, and 0x47 0x49 (events), 0x3f 0x33 (INDIRECT_BUFFER),
#       0x22 (COND_EXEC) with any mark. NOP bodies and every other body are not copied: they are read from guest
#       memory, as before rs454 (SET_SH_REG and DISPATCH tracking of GPU-run packets, the r3gpu catchers).
#   A packet start the table does not hold (a COND_EXEC skip that lands inside a packet, a buffer without an arena)
#   falls back to the guest's words, as rs454 falls back today. Same word BC5_0454_REPLAY_SUBMITTED_WORDS (on unless
#   "0", lean too). The changed-packet line keeps its format (rs454list.py reads it); for a packet that is not copied
#   only its header is compared. The cost line keeps its format: "job copies" are arenas, "bytes" the arenas' bytes.
# usage: mkd6.py <bc5LleAgc.cpp of bake 0454> [--check]
import hashlib
import sys

path = sys.argv[1]
check = "--check" in sys.argv[2:]
src = open(path, "rb").read().decode("utf-8")
md5 = hashlib.md5(src.encode("utf-8")).hexdigest()[:8]
if md5 != "9038a1ee":
    sys.exit("mkd6: unit md5 %s, not 9038a1ee (bake 0454)" % md5)


def tabs(s):
    # the blocks below are written with 4-space indents; the unit uses tabs
    out = []
    for line in s.split("\n"):
        n = len(line) - len(line.lstrip(" "))
        out.append("\t" * (n // 4) + " " * (n % 4) + line.lstrip(" "))
    return "\n".join(out)


def between(start, end):
    i = src.index(start)
    j = src.index(end, i) + len(end)
    assert src.count(start) == 1, start
    return src[i:j]


R = []

# 1. the entry keeps an arena instead of a vector of the buffer's words
R.append(("\tstd::shared_ptr<const std::vector<uint32_t>> words; // exp 0454 (tag rs454): the guest's words when the marks were made\n",
          "\tstd::shared_ptr<uint32_t[]> rs; // exp 0454 (tag rs454, d6): the job's packet table and the replayed packets' words, one allocation\n"))

# 2. rs454_copy -> rs454_make (the arena)
old_copy = between("// exp 0454 (tag rs454): the copy of a job's words; the normal build counts copies, bytes and the time they take.\n",
                   "\treturn w;\n#endif\n}\n")
new_copy = tabs("""// exp 0454 (tag rs454, d6): the arena of a job's buffer, made from the job's own linear walk when its marks are made.
// Layout (uint32): [0] packets np, [1] copied packets nc, [2] words in the arena; then off[np], hdr[np] (every packet
// start and its header), cpo[nc] (the copied packets' offsets, ascending), cpa[nc] (their place in the words), words.
// Copied: the packets whose body the replay reads to act or to fire (see rs454_copied); NOP bodies never.
static uint32_t rs454_len(uint32_t h) { // the replay's own length rule (execute()); 0 = a type-1 packet ends the walk
    const uint32_t t = h >> 30u, c = (h >> 16u) & 0x3fffu;
    if (t == 3) return c == 0x3fffu ? 1 : c + 2;
    if (t == 0) return c + 2;
    if (t == 2) return 1;
    return 0;
}
static bool rs454_copied(uint32_t h, bool mark0) {
    if ((h >> 30u) != 3) return false;
    const uint32_t op = (h >> 8u) & 0xffu;
    if (op == 0x47 || op == 0x49 || op == 0x3f || op == 0x33 || op == 0x22) return true; // events, IB, COND_EXEC: any mark
    return mark0 && (op == 0x3c || op == 0x93 || op == 0x37 || op == 0x1e || op == 0x40); // what the CPU performs (a109)
}
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_rs454_copies {0}, g_rs454_bytes {0}, g_rs454_ns {0};
#endif
static std::shared_ptr<uint32_t[]> rs454_make(const uint32_t* b, size_t n, const std::vector<uint8_t>& done) {
#ifndef BC5_LEAN
    const auto t0 = std::chrono::steady_clock::now();
#endif
    size_t np = 0, nc = 0, nw = 0;
    for (size_t i = 0; i < n;) {
        const uint32_t len = rs454_len(b[i]);
        if (len == 0) break;
        np++;
        if (i + len <= n && rs454_copied(b[i], i < done.size() && done[i] == 0)) { nc++; nw += len; }
        i += len;
    }
    const size_t total = 3 + 2 * np + 2 * nc + nw;
    auto a = std::make_shared<uint32_t[]>(total);
    uint32_t* const o   = a.get() + 3;
    uint32_t* const hd  = o + np;
    uint32_t* const co  = hd + np;
    uint32_t* const ca  = co + nc;
    uint32_t* const w   = ca + nc;
    size_t          k = 0, c = 0, at = 0;
    for (size_t i = 0; i < n && k < np;) {
        const uint32_t h = b[i], len = rs454_len(h);
        o[k] = static_cast<uint32_t>(i); hd[k] = h; k++;
        if (i + len <= n && rs454_copied(h, i < done.size() && done[i] == 0) && c < nc) {
            co[c] = static_cast<uint32_t>(i); ca[c] = static_cast<uint32_t>(at); c++;
            std::memcpy(w + at, b + i, len * sizeof(uint32_t)); at += len;
        }
        i += len;
    }
    a[0] = static_cast<uint32_t>(np); a[1] = static_cast<uint32_t>(c); a[2] = static_cast<uint32_t>(at);
#ifndef BC5_LEAN
    const auto ns = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count());
    const uint64_t kk = g_rs454_copies.fetch_add(1, std::memory_order_relaxed) + 1;
    const uint64_t by = g_rs454_bytes.fetch_add(total * sizeof(uint32_t), std::memory_order_relaxed) + total * sizeof(uint32_t);
    const uint64_t tn = g_rs454_ns.fetch_add(ns, std::memory_order_relaxed) + ns;
    if ((kk >= 1024 && (kk & (kk - 1)) == 0) || (kk % 65536) == 0)
        std::fprintf(stderr, "[bc5] exp 0454 (tag rs454): cost: %llu job copies, %llu bytes, %llu ns (%.1f ns per KiB) by t %.1f s\\n", static_cast<unsigned long long>(kk),
                     static_cast<unsigned long long>(by), static_cast<unsigned long long>(tn), by != 0 ? static_cast<double>(tn) * 1024.0 / static_cast<double>(by) : 0.0, Direct::timing_now());
#endif
    return a;
}
""")
R.append((old_copy, new_copy))

# 3./4. the arenas are made where the copies were
R.append(("\tif (rs454_on() && buf != nullptr && num_dwords != 0) g.words = rs454_copy(buf, num_dwords); // exp 0454 (tag rs454)\n",
          "\tif (rs454_on() && buf != nullptr && num_dwords != 0) g.rs = rs454_make(buf, num_dwords, g.done); // exp 0454 (tag rs454, d6)\n"))
R.append(("\t\tif (rs454_on() && orig != nullptr && n != 0) h.words = rs454_copy(orig, n); // exp 0454 (tag rs454)\n",
          "\t\tif (rs454_on() && orig != nullptr && n != 0) h.rs = rs454_make(orig, n, h.done); // exp 0454 (tag rs454, d6)\n"))

# 5. the lookup: the job's header always, the job's words for a copied packet
old_words = between("// exp 0454 (tag rs454): the words the job was submitted with at `pkt`, or `pkt` (no entry, no copy, or the packet\n",
                    "\t\treturn w;\n\t}\n\treturn pkt;\n}\n")
new_words = tabs("""// exp 0454 (tag rs454, d6): at `pkt`, the job's header in *hdr and the job's words for a copied packet; `pkt` (and the
// guest's header) when the buffer has no arena or the table holds no packet start there.
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_rs454_read {0}, g_rs454_changed {0}, g_rs454_cpu {0};
#endif
static const uint32_t* rs454_words(const uint32_t* pkt, uint32_t* hdr) {
    *hdr = pkt[0];
    for (const auto& g: t_gpu_done) {
        if (pkt < g.buf || pkt >= g.buf + g.done.size()) continue;
        if (!g.rs) return pkt;
        const uint32_t* const a   = g.rs.get();
        const size_t          np  = a[0], nc = a[1];
        const uint32_t        off = static_cast<uint32_t>(pkt - g.buf);
        const uint32_t* const o   = a + 3;
        const uint32_t* const ok  = std::lower_bound(o, o + np, off);
        if (ok == o + np || *ok != off) return pkt;
        const uint32_t        h   = o[np + static_cast<size_t>(ok - o)];
        const uint32_t* const co  = o + 2 * np;
        const uint32_t* const cc  = std::lower_bound(co, co + nc, off);
        const uint32_t*       w   = pkt;
        if (cc != co + nc && *cc == off) w = co + 2 * nc + co[nc + static_cast<size_t>(cc - co)];
        *hdr = h;
#ifndef BC5_LEAN
        g_rs454_read.fetch_add(1, std::memory_order_relaxed);
        const uint32_t len = rs454_len(h);
        if (h != pkt[0] || (w != pkt && std::memcmp(w, pkt, len * sizeof(uint32_t)) != 0)) {
            ::t_lw454_chg = true;
            const uint32_t  op  = (h >> 8u) & 0xffu; // the packets the soft CP acts on when not GPU-run (exp 0439 a109's set)
            const bool      cpu = g.done[off] == 0 && (h >> 30u) == 3 && (op == 0x3c || op == 0x93 || op == 0x37 || op == 0x49 || op == 0x40 || op == 0x1e || op == 0x47);
            const uint64_t  c   = cpu ? g_rs454_cpu.fetch_add(1, std::memory_order_relaxed) + 1 : 0;
            const uint64_t k = g_rs454_changed.fetch_add(1, std::memory_order_relaxed) + 1;
            if (k <= 16 || (k & (k - 1)) == 0 || (cpu && c <= 4096)) // every changed packet the CPU acts on, up to 4096 lines
                std::fprintf(stderr, "[bc5] exp 0454 (tag rs454): %llu of %llu replayed packets differ in the guest's memory from the words their job was submitted with; replayed from the job's words (this one: dword %u of a %zu-dword entry, kind %s, job header 0x%08x, guest header now 0x%08x, mark %d, %s; changed packets the CPU acts on: %llu)\\n",
                             static_cast<unsigned long long>(k), static_cast<unsigned long long>(g_rs454_read.load(std::memory_order_relaxed)), off, g.done.size(),
                             t_cur_kind != nullptr ? t_cur_kind : "?", h, pkt[0], g.done[off] != 0 ? 1 : 0,
                             cpu ? "the CPU acts on it" : "not acted on by the CPU", static_cast<unsigned long long>(g_rs454_cpu.load(std::memory_order_relaxed)));
        }
#endif
        return w;
    }
    return pkt;
}
""")
R.append((old_words, new_words))

# 6. execute(): the job's header decides the packet; its words where copied
R.append(("\t\tconst uint32_t* const at = (!t_gpu_done.empty() && !t_replay_failed && rs454_on()) ? rs454_words(buf + i) : buf + i; // exp 0454 (tag rs454): the job's words\n"
          "\t\tconst uint32_t header = at[0];\n",
          "\t\tuint32_t              hdr6 = buf[i]; // exp 0454 (tag rs454, d6): the job's header\n"
          "\t\tconst uint32_t* const at   = (!t_gpu_done.empty() && !t_replay_failed && rs454_on()) ? rs454_words(buf + i, &hdr6) : buf + i; // the job's words where copied\n"
          "\t\tconst uint32_t header = hdr6;\n"))

bad = [(src.count(o), o.splitlines()[0][:100]) for o, n in R if src.count(o) != 1]
if bad:
    for c, o in bad:
        print("mkd6: %d matches (want 1): %s" % (c, o))
    sys.exit(1)
for o, n in R:
    src = src.replace(o, n)
print("mkd6: %d replacements ok; new md5 %s" % (len(R), hashlib.md5(src.encode("utf-8")).hexdigest()[:8]))
if not check:
    open(path, "wb").write(src.encode("utf-8"))
