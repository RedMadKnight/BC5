#!/usr/bin/env python3
# exp 0454: the bake proposal's change to the shared unit src/libs/bc5LleAgc.cpp of bake 0453 (unit 81e2e825).
# Exact replacements; each must match once, or nothing is written.
#   rs454 (the fix, both builds): the soft CP replays a job from the guest words its marks were made from, taken when
#     the marks are made (set_gpu_executed / alias_gpu_executed), not from the guest's memory as it is at the replay.
#     ON by default; BC5_0454_REPLAY_SUBMITTED_WORDS=0 turns it off (std::getenv, lean too). Verdict series
#     Yb1-Yb8 on the 12-02 module: 8/8 clean, 0 CPU fence writes, 0 step-backs to a lower sequence number; the
#     control without it froze (Yc). Catcher line (changed words, powers of two) normal only, and the cost line
#     (job copies, bytes, ns; at powers of two from 1024 and every 65536 copies) normal only.
#   lw454 (diagnostic, normal only, no word: on with lp439's BC5_0439_LABEL_POLL): each soft-CP CPU write into a
#     watched label gets a "cpu" line (value, site, thread with a 16-byte name buffer, replayed buffer, dword, mark,
#     and whether the guest's words had changed since the submit).
#   Not carried: rf454 (never acted), wt454/ga454/rp454 (d's catchers and candidate).
# usage: mkb454.py <bc5LleAgc.cpp of bake 0453> [--check]
import hashlib
import sys

path = sys.argv[1]
check = "--check" in sys.argv[2:]
src = open(path, "rb").read().decode("utf-8")
md5 = hashlib.md5(src.encode("utf-8")).hexdigest()[:8]
if md5 != "81e2e825":
    sys.exit("mkb454: unit md5 %s, not 81e2e825 (bake 0453)" % md5)
T = "\t"
R = []

# lw454: globals (normal only)
R.append(("#include <sys/eventfd.h> // exp 0439 (tag pl439)\n",
          "#include <sys/eventfd.h> // exp 0439 (tag pl439)\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454): the soft CP's CPU writes into lp439's labels\n"
          "inline void (*g_lw454_hook)(uint64_t, uint64_t, uint32_t, const char*) = nullptr;\n"
          "inline thread_local const uint32_t* t_lw454_pkt  = nullptr; // the packet execute() is at\n"
          "inline thread_local const uint32_t* t_lw454_buf  = nullptr; // the buffer the soft CP replays\n"
          "inline thread_local uint32_t        t_lw454_n    = 0;\n"
          "inline thread_local int             t_lw454_gpu  = 2;       // 1 marked GPU-run, 0 mark 0, 2 no marks\n"
          "inline thread_local uint64_t        t_lw454_sub  = 0;\n"
          "inline thread_local const char*     t_lw454_kind = nullptr;\n"
          "inline thread_local bool            t_lw454_chg  = false;   // exp 0454 (tag rs454): the packet's guest words differ from the job's\n"
          "#endif\n", 1))
R.append((T + "pthread_getname_np(pthread_self(), e.thr, sizeof(e.thr));\n}\n",
          T + "pthread_getname_np(pthread_self(), e.thr, sizeof(e.thr));\n"
          + T + "if (g_lw454_hook != nullptr) { char tn[16] = {}; pthread_getname_np(pthread_self(), tn, sizeof tn); g_lw454_hook(addr, value, site, tn); } // exp 0454 (tag lw454)\n}\n", 1))

# rs454: the switch and the copy in every marks entry
R.append(("struct GpuDone {\n" + T + "const uint32_t*      buf;\n" + T + "std::vector<uint8_t> done;\n};\n",
          "// exp 0454 (tag rs454): see experiments/0454-split-completion-queues. BC5_0454_REPLAY_SUBMITTED_WORDS (std::getenv;\n"
          "// on unless \"0\"; lean too): the soft CP replays a job from the guest words its marks were made from.\n"
          "static bool rs454_on() {\n"
          + T + "static const bool v = [] {\n"
          + T + T + "const char* e = std::getenv(\"BC5_0454_REPLAY_SUBMITTED_WORDS\");\n"
          + T + T + "return !(e != nullptr && e[0] == '0' && e[1] == 0);\n"
          + T + "}();\n"
          + T + "return v;\n"
          "}\n"
          "struct GpuDone {\n" + T + "const uint32_t*      buf;\n" + T + "std::vector<uint8_t> done;\n"
          + T + "std::shared_ptr<const std::vector<uint32_t>> words; // exp 0454 (tag rs454): the guest's words when the marks were made\n};\n"
          "// exp 0454 (tag rs454): the copy of a job's words; the normal build counts copies, bytes and the time they take.\n"
          "#ifndef BC5_LEAN\n"
          "static std::atomic<uint64_t> g_rs454_copies {0}, g_rs454_bytes {0}, g_rs454_ns {0};\n"
          "#endif\n"
          "static std::shared_ptr<const std::vector<uint32_t>> rs454_copy(const uint32_t* b, size_t n) {\n"
          "#ifdef BC5_LEAN\n"
          + T + "return std::make_shared<const std::vector<uint32_t>>(b, b + n);\n"
          "#else\n"
          + T + "const auto t0 = std::chrono::steady_clock::now();\n"
          + T + "auto       w  = std::make_shared<const std::vector<uint32_t>>(b, b + n);\n"
          + T + "const auto ns = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count());\n"
          + T + "const uint64_t k  = g_rs454_copies.fetch_add(1, std::memory_order_relaxed) + 1;\n"
          + T + "const uint64_t by = g_rs454_bytes.fetch_add(n * sizeof(uint32_t), std::memory_order_relaxed) + n * sizeof(uint32_t);\n"
          + T + "const uint64_t tn = g_rs454_ns.fetch_add(ns, std::memory_order_relaxed) + ns;\n"
          + T + "if ((k >= 1024 && (k & (k - 1)) == 0) || (k % 65536) == 0)\n"
          + T + T + "std::fprintf(stderr, \"[bc5] exp 0454 (tag rs454): cost: %llu job copies, %llu bytes, %llu ns (%.1f ns per KiB) by t %.1f s\\n\", static_cast<unsigned long long>(k),\n"
          + T + T + "             static_cast<unsigned long long>(by), static_cast<unsigned long long>(tn), by != 0 ? static_cast<double>(tn) * 1024.0 / static_cast<double>(by) : 0.0, Direct::timing_now());\n"
          + T + "return w;\n"
          "#endif\n"
          "}\n", 1))
R.append((T + "t_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {",
          T + "if (rs454_on() && buf != nullptr && num_dwords != 0) g.words = rs454_copy(buf, num_dwords); // exp 0454 (tag rs454)\n"
          + T + "t_gpu_done.push_back(std::move(g));\n}\nstatic void clear_gpu_executed() {", 1))
R.append((T + T + "t_gpu_done.erase(it);\n" + T + T + "t_gpu_done.push_back(std::move(h));\n",
          T + T + "if (rs454_on() && orig != nullptr && n != 0) h.words = rs454_copy(orig, n); // exp 0454 (tag rs454)\n"
          + T + T + "t_gpu_done.erase(it);\n" + T + T + "t_gpu_done.push_back(std::move(h));\n", 1))
R.append(("static bool gpu_packet_done(const uint32_t* pkt) {\n"
          + T + "for (const auto& g: t_gpu_done) {\n"
          + T + T + "if (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0;\n"
          + T + "}\n" + T + "return false;\n}\n",
          "static bool gpu_packet_done(const uint32_t* pkt) {\n"
          + T + "for (const auto& g: t_gpu_done) {\n"
          + T + T + "if (pkt >= g.buf && pkt < g.buf + g.done.size()) return g.done[static_cast<size_t>(pkt - g.buf)] != 0;\n"
          + T + "}\n" + T + "return false;\n}\n"
          "// exp 0454 (tag rs454): the words the job was submitted with at `pkt`, or `pkt` (no entry, no copy, or the packet\n"
          "// runs past its entry).\n"
          "#ifndef BC5_LEAN\n"
          "static std::atomic<uint64_t> g_rs454_read {0}, g_rs454_changed {0}, g_rs454_cpu {0};\n"
          "#endif\n"
          "static const uint32_t* rs454_words(const uint32_t* pkt) {\n"
          + T + "for (const auto& g: t_gpu_done) {\n"
          + T + T + "if (pkt < g.buf || pkt >= g.buf + g.done.size()) continue;\n"
          + T + T + "if (!g.words || g.words->size() != g.done.size()) return pkt;\n"
          + T + T + "const size_t    off = static_cast<size_t>(pkt - g.buf);\n"
          + T + T + "const uint32_t* w   = g.words->data() + off;\n"
          + T + T + "const uint32_t  h   = w[0];\n"
          + T + T + "size_t          len = 1;\n"
          + T + T + "if ((h >> 30u) == 3 || (h >> 30u) == 0) { const uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }\n"
          + T + T + "if (off + len > g.words->size()) return pkt;\n"
          "#ifndef BC5_LEAN\n"
          + T + T + "g_rs454_read.fetch_add(1, std::memory_order_relaxed);\n"
          + T + T + "if (std::memcmp(w, pkt, len * sizeof(uint32_t)) != 0) {\n"
          + T + T + T + "::t_lw454_chg = true;\n"
          + T + T + T + "const uint32_t  op  = (h >> 8u) & 0xffu; // the packets the soft CP acts on when not GPU-run (exp 0439 a109's set)\n"
          + T + T + T + "const bool      cpu = g.done[off] == 0 && (h >> 30u) == 3 && (op == 0x3c || op == 0x93 || op == 0x37 || op == 0x49 || op == 0x40 || op == 0x1e || op == 0x47);\n"
          + T + T + T + "const uint64_t  c   = cpu ? g_rs454_cpu.fetch_add(1, std::memory_order_relaxed) + 1 : 0;\n"
          + T + T + T + "const uint64_t k = g_rs454_changed.fetch_add(1, std::memory_order_relaxed) + 1;\n"
          + T + T + T + "if (k <= 16 || (k & (k - 1)) == 0 || (cpu && c <= 4096)) // every changed packet the CPU acts on, up to 4096 lines\n"
          + T + T + T + T + "std::fprintf(stderr, \"[bc5] exp 0454 (tag rs454): %llu of %llu replayed packets differ in the guest's memory from the words their job was submitted with; replayed from the job's words (this one: dword %zu of a %zu-dword entry, kind %s, job header 0x%08x, guest header now 0x%08x, mark %d, %s; changed packets the CPU acts on: %llu)\\n\",\n"
          + T + T + T + T + "             static_cast<unsigned long long>(k), static_cast<unsigned long long>(g_rs454_read.load(std::memory_order_relaxed)), off, g.done.size(),\n"
          + T + T + T + T + "             t_cur_kind != nullptr ? t_cur_kind : \"?\", h, pkt[0], g.done[off] != 0 ? 1 : 0,\n"
          + T + T + T + T + "             cpu ? \"the CPU acts on it\" : \"not acted on by the CPU\", static_cast<unsigned long long>(g_rs454_cpu.load(std::memory_order_relaxed)));\n"
          + T + T + "}\n"
          "#endif\n"
          + T + T + "return w;\n"
          + T + "}\n"
          + T + "return pkt;\n"
          "}\n", 1))

# execute(): lw454's marks, then the packet from the job's words
R.append((T + T + "const bool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU\n",
          T + T + "const bool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454)\n"
          + T + T + "t_lw454_pkt = buf + i;\n"
          + T + T + "t_lw454_gpu = t_gpu_done.empty() ? 2 : (done ? 1 : 0);\n"
          + T + T + "t_lw454_chg = false;\n"
          "#endif\n", 1))
R.append((T + T + "const uint32_t header = buf[i];\n"
          + T + T + "const uint32_t type   = header >> 30u;\n"
          + T + T + "uint32_t       len    = 1;\n"
          + T + T + "if (type == 3) {\n"
          + T + T + T + "const uint32_t count = (header >> 16u) & 0x3fffu;\n"
          + T + T + T + "len                  = count == 0x3fffu ? 1 : count + 2;\n"
          + T + T + T + "const uint32_t op    = (header >> 8u) & 0xffu;\n"
          + T + T + T + "const uint32_t* p    = buf + i;\n",
          T + T + "const uint32_t* const at = (!t_gpu_done.empty() && !t_replay_failed && rs454_on()) ? rs454_words(buf + i) : buf + i; // exp 0454 (tag rs454): the job's words\n"
          + T + T + "const uint32_t header = at[0];\n"
          + T + T + "const uint32_t type   = header >> 30u;\n"
          + T + T + "uint32_t       len    = 1;\n"
          + T + T + "if (type == 3) {\n"
          + T + T + T + "const uint32_t count = (header >> 16u) & 0x3fffu;\n"
          + T + T + T + "len                  = count == 0x3fffu ? 1 : count + 2;\n"
          + T + T + T + "const uint32_t op    = (header >> 8u) & 0xffu;\n"
          + T + T + T + "const uint32_t* p    = at;\n", 1))
R.append((T + "const uint64_t n = g_submits.fetch_add(1);\n" + T + "t_cur_buf  = buf; // experiment 0343: for the soft-cp wait lines\n",
          T + "const uint64_t n = g_submits.fetch_add(1);\n" + T + "t_cur_buf  = buf; // experiment 0343: for the soft-cp wait lines\n"
          "#ifndef BC5_LEAN // exp 0454 (tag lw454)\n"
          + T + "t_lw454_buf = buf; t_lw454_n = num_dwords; t_lw454_sub = n; t_lw454_kind = kind;\n"
          "#endif\n", 1))

# lw454: the hook's owner (lp439) and the line
R.append(("static Lp439* lp439() {\n",
          "#ifndef BC5_LEAN\nstatic void lw454_cpu(uint64_t addr, uint64_t value, uint32_t site, const char* thr); // exp 0454 (tag lw454)\n#endif\n"
          "static Lp439* lp439() {\n", 1))
R.append((T + T + "std::fprintf(stderr, \"[bc5] exp 0439 (tag lp439): polling %zu labels into %s\\n\", q->a.size(), o);\n",
          T + T + "std::fprintf(stderr, \"[bc5] exp 0439 (tag lp439): polling %zu labels into %s\\n\", q->a.size(), o);\n"
          "#ifndef BC5_LEAN\n" + T + T + "::g_lw454_hook = &lw454_cpu; // exp 0454 (tag lw454)\n#endif\n", 1))
R.append(("static void lp439_scan(const uint32_t* ib, uint32_t n, int ring, const char* kind) {\n",
          "#ifndef BC5_LEAN\n"
          "static void lw454_cpu(uint64_t addr, uint64_t value, uint32_t site, const char* thr) { // exp 0454 (tag lw454)\n"
          + T + "Lp439* q = lp439();\n"
          + T + "if (q == nullptr) return;\n"
          + T + "bool hit = false;\n"
          + T + "for (const uint64_t w: q->a) hit = hit || (w >= (addr & ~3ull) && w < addr + 8);\n"
          + T + "if (!hit) return;\n"
          + T + "const uint32_t* b   = t_lw454_buf;\n"
          + T + "const long      off = (b != nullptr && t_lw454_pkt >= b && t_lw454_pkt < b + t_lw454_n) ? static_cast<long>(t_lw454_pkt - b) : -1L;\n"
          + T + "std::lock_guard lk(q->mu);\n"
          + T + "if (q->lines++ < 4000000) {\n"
          + T + T + "std::fprintf(q->f, \"%.6f cpu 0x%\" PRIx64 \" 0x%\" PRIx64 \" site %u thread %s replay %\" PRIu64 \" %s %u dwords at %ld packet %s%s\\n\", timing_now(), addr, value, site,\n"
          + T + T + "             thr, t_lw454_sub, t_lw454_kind != nullptr ? t_lw454_kind : \"?\", t_lw454_n, off,\n"
          + T + T + "             t_lw454_gpu == 1 ? \"ran-on-gpu\" : (t_lw454_gpu == 0 ? \"mark-0\" : \"unmarked-replay\"), t_lw454_chg ? \" words-changed-since-submit\" : \"\");\n"
          + T + T + "std::fflush(q->f);\n"
          + T + "}\n"
          "}\n"
          "#endif\n"
          "static void lp439_scan(const uint32_t* ib, uint32_t n, int ring, const char* kind) {\n", 1))

bad = []
for old, new, k in R:
    c = src.count(old)
    if c != k:
        bad.append((c, old.splitlines()[0][:100]))
if bad:
    for c, o in bad:
        print("mkb454: %d matches (want 1): %s" % (c, o))
    sys.exit(1)
for old, new, k in R:
    src = src.replace(old, new)
print("mkb454: %d replacements ok; new md5 %s" % (len(R), hashlib.md5(src.encode("utf-8")).hexdigest()[:8]))
if not check:
    open(path, "wb").write(src.encode("utf-8"))
