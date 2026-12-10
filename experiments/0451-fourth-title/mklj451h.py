# BC5 exp 0451 (tag lj451): u59's flip-label write journal, src/libs/bc5LleAgc.cpp (after mkdq451h.py).
# usage: python3 -I mklj451h.py <bc5LleAgc.cpp> <out>
#
# The top's order (u59): log every write to flip label 0 from the CPU and GPU sides with its source, and who is
# expected to clear it on the console path. A catcher: BC5_0451_LABEL_WRITES=1, normal build only (lean: empty).
#
# Buffers 0 and 1, a ring of 1024 entries each: time, source, the value before and the value written, the thread.
#   BC5's own writes, noted just before the store:
#     R  a soft-CP replay of a flip marker's write (write_timestamp_or_data), S  one skipped as stale (fs448)
#     C  bc5-flipdone's clear after WaitFlipCopied (an EOP flip's deferred post)
#     V  bc5-fliplabel's clear after WaitFlipDone (an undeferred flip)
#     I  the clear at a flip VideoOut refused
#     L  xq451's late clear of a fallback flip's marker
#   Seen by bc5-ef451's 250-us poll (needs BC5_0451_LABEL_COUNT=1, which runs the poll), a change that no BC5 write
#   of the last 5 ms explains:
#     G  the label became nonzero: the GPU's EOP marker (the title's RELEASE_MEM run in place) or the title's store
#     Z  the label became 0: the title's own store
#   A clear whose "before" value the poll never saw shows a GPU write the poll missed.
# The console path: the GPU sets the label at the flip's end-of-pipe marker; VideoOut clears it when that flip is done.
# The dump names, per buffer, who is expected to clear the label now in BC5. It comes at fq451's flip-state dump
# (BC5_0451_FLIP_STATE=1, a request open 2 s) and at an lz451 FAULT; the first dump shows buffer 0's whole ring.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# the ring and the note, in Bc5Gc right after the labels
sub("static constexpr uint64_t kLabelsBytes = 64 * sizeof(uint64_t); // exp 0439 (tag vl439): the labels array size, used where the range is checked\n",
    "static constexpr uint64_t kLabelsBytes = 64 * sizeof(uint64_t); // exp 0439 (tag vl439): the labels array size, used where the range is checked\n"
    "// exp 0451 (tag lj451): the flip-label write journal of buffers 0 and 1 (BC5_0451_LABEL_WRITES=1, normal build only); see mklj451h.py\n"
    "#ifndef BC5_LEAN\n"
    "struct Lj451 {\n"
    "\tuint64_t t = 0, prev = 0, v = 0;\n"
    "\tchar     src = 0;\n"
    "\tchar     thr[16] = {};\n"
    "};\n"
    "static constexpr uint32_t kLj451N = 1024;\n"
    "static Lj451               g_lj451[2][kLj451N];\n"
    "static uint64_t            g_lj451_n[2] = {};\n"
    "static std::mutex         g_lj451_mu;\n"
    "static uint64_t lj451_now() { return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()); }\n"
    "static bool lj451_on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_LABEL_WRITES\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lj451): BC5_0451_LABEL_WRITES=%d (every write to flip labels 0 and 1, with its source, dumped at a stall)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "#endif\n"
    "static inline void lj451_note(int b, char src, uint64_t v) { // just before BC5's store (or for S, instead of it)\n"
    "#ifndef BC5_LEAN\n"
    "\tif (b < 0 || b > 1 || !lj451_on()) return;\n"
    "\tLj451 e;\n"
    "\te.t    = lj451_now();\n"
    "\te.prev = *reinterpret_cast<const volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(b));\n"
    "\te.v    = v;\n"
    "\te.src  = src;\n"
    "\tpthread_getname_np(pthread_self(), e.thr, sizeof e.thr);\n"
    "\tstd::lock_guard lk(g_lj451_mu);\n"
    "\tg_lj451[b][g_lj451_n[b]++ % kLj451N] = e;\n"
    "#else\n"
    "\t(void)b, (void)src, (void)v;\n"
    "#endif\n"
    "}\n")

# R and S: the soft-CP's flip-marker write
sub("\t\t\t(void)n;\n#endif\n\t\t\treturn;\n\t\t}\n\t}\n\tswitch (data_sel) {\n",
    "\t\t\t(void)n;\n#endif\n"
    "\t\t\tlj451_note(static_cast<int>(b), 'S', data_sel == 1 ? static_cast<uint64_t>(lo) : (lo | (static_cast<uint64_t>(hi) << 32u))); // exp 0451 (tag lj451)\n"
    "\t\t\treturn;\n\t\t}\n\t}\n"
    "\tif ((data_sel == 1 || data_sel == 2) && address >= reinterpret_cast<uint64_t>(g_labels) && address < reinterpret_cast<uint64_t>(g_labels) + 16u) { // exp 0451 (tag lj451)\n"
    "\t\tconst int b = static_cast<int>((address - reinterpret_cast<uint64_t>(g_labels)) / sizeof(uint64_t));\n"
    "\t\tconst uint64_t old = *reinterpret_cast<const volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(b));\n"
    "\t\tlj451_note(b, 'R', data_sel == 1 ? ((old & ~0xffffffffull) | lo) : (lo | (static_cast<uint64_t>(hi) << 32u)));\n"
    "\t}\n"
    "\tswitch (data_sel) {\n")

# L: xq451's late clear
sub("\t\t\t\tg_fs448_clr[b]++;\n\t\t\t\t*reinterpret_cast<volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(b)) = 0;\n",
    "\t\t\t\tg_fs448_clr[b]++;\n\t\t\t\tlj451_note(b, 'L', 0); // exp 0451 (tag lj451)\n"
    "\t\t\t\t*reinterpret_cast<volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(b)) = 0;\n")

# C: bc5-flipdone's clear
sub("Bc5Gc::g_fs448_clr[it.second]++; // exp 0448 (tags fs448, fm448): before the clear, so a racing stale write sees it\n",
    "Bc5Gc::g_fs448_clr[it.second]++; // exp 0448 (tags fs448, fm448): before the clear, so a racing stale write sees it\n"
    "\t\t\t\t\t\t\tBc5Gc::lj451_note(it.second, 'C', 0); // exp 0451 (tag lj451)\n")

# V: bc5-fliplabel's clear
sub("\t\t\t\t\t\tVideoOut::Bc5VideoOutWaitFlipDone(it.first, it.second);\n\t\t\t\t\t\tBc5Gc::g_labels[it.second] = 0;\n",
    "\t\t\t\t\t\tVideoOut::Bc5VideoOutWaitFlipDone(it.first, it.second);\n"
    "\t\t\t\t\t\tBc5Gc::lj451_note(it.second, 'V', 0); // exp 0451 (tag lj451)\n"
    "\t\t\t\t\t\tBc5Gc::g_labels[it.second] = 0;\n")

# I: the clear at a refused flip
sub("\t\t\tBc5Gc::g_labels[index] = 0;\n\t\t} else {\n",
    "\t\t\tBc5Gc::lj451_note(index, 'I', 0); // exp 0451 (tag lj451)\n"
    "\t\t\tBc5Gc::g_labels[index] = 0;\n\t\t} else {\n")

# the poll and the dump, before bc5-ef451's step (everything they read is declared by then)
sub("// bc5-ef451's 250-us step: the owed markers (xq451) and the label count (lz451)\n",
    "#ifndef BC5_LEAN // exp 0451 (tag lj451): see mklj451h.py\n"
    "static void lj451_poll(int b) { // bc5-ef451's thread only\n"
    "\tstatic uint64_t last[2] = {};\n"
    "\tif (b < 0 || b > 1 || !lj451_on()) return;\n"
    "\tconst uint64_t v = xq451_label(b);\n"
    "\tif (v == last[b]) return;\n"
    "\tconst uint64_t now = lj451_now();\n"
    "\tstd::lock_guard lk(g_lj451_mu);\n"
    "\tbool known = false;\n"
    "\tfor (uint64_t k = g_lj451_n[b], i = 0; k > 0 && i < 8; k--, i++) {\n"
    "\t\tconst Lj451& e = g_lj451[b][(k - 1) % kLj451N];\n"
    "\t\tif (now - e.t > 5'000'000ull) break;\n"
    "\t\tif (e.src != 'S' && e.v == v) { known = true; break; }\n"
    "\t}\n"
    "\tif (!known) {\n"
    "\t\tLj451 e;\n"
    "\t\te.t = now, e.prev = last[b], e.v = v, e.src = v != 0 ? 'G' : 'Z';\n"
    "\t\tstd::snprintf(e.thr, sizeof e.thr, \"(poll)\");\n"
    "\t\tg_lj451[b][g_lj451_n[b]++ % kLj451N] = e;\n"
    "\t}\n"
    "\tlast[b] = v;\n"
    "}\n"
    "static void lj451_dump(const char* why) {\n"
    "\tif (!lj451_on()) return;\n"
    "\tstatic std::atomic<int> n_d {0};\n"
    "\tconst int nd = ++n_d;\n"
    "\tif (nd > 8) return;\n"
    "\tconst uint64_t now = lj451_now();\n"
    "\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lj451): flip-label writes, dump #%d (%s). Console path: the GPU sets a buffer's label at its flip's EOP marker (the title's RELEASE_MEM), VideoOut clears it when that flip is done. \"\n"
    "\t             \"Sources: C bc5-flipdone after WaitFlipCopied (an EOP flip's post), V bc5-fliplabel after WaitFlipDone, I a refused flip, L xq451's late clear, R a soft-CP replay write, S one skipped as stale, \"\n"
    "\t             \"G/Z a change no BC5 write explains, seen by the 250-us poll (G set: the GPU's marker or the title; Z cleared: the title)\\n\", nd, why);\n"
    "\tfor (int b = 0; b < 2; b++) {\n"
    "\t\tconst uint64_t lv = xq451_label(b);\n"
    "\t\tconst int      pend = g_flip_pending[b].load(), qd = g_ep448_queued[b].load(), owed = g_xq451_owed[b].load();\n"
    "\t\tbool           open = false;\n"
    "\t\t{\n"
    "\t\t\tstd::lock_guard lk(g_ef_mu);\n"
    "\t\t\tfor (const EfReq& q: g_ef_reqs)\n"
    "\t\t\t\tif (q.i == b) { open = true; break; }\n"
    "\t\t}\n"
    "\t\tconst char* who = lv == 0 ? \"the label is 0: nothing to clear\"\n"
    "\t\t                : qd > 0 ? \"the queued flip post's clear (C, bc5-flipdone, once the post has run: behind the gfx jobs submitted before it, unless dq451 ran it at once)\"\n"
    "\t\t                : pend > 0 ? \"the pending flip's clear (C or V, when VideoOut has the frame)\"\n"
    "\t\t                : open ? \"the open EOP flip request: completed at its marker (ec451/el451/xq451), then its post clears it (C)\"\n"
    "\t\t                : owed > 0 ? \"xq451's late clear (L) of a fallback flip's marker\"\n"
    "\t\t                           : \"nobody: no flip, post or request behind it (an orphan; on the console VideoOut clears only the flip it was set for)\";\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lj451):   buffer %d: label 0x%\" PRIx64 \", pending %d, queued posts %d, request open %d, owed %d, sets %\" PRIu64 \", clears %\" PRIu64 \"; expected to clear it: %s\\n\", b, lv, pend, qd,\n"
    "\t\t             open ? 1 : 0, owed, g_fs448_set[b].load(), g_fs448_clr[b].load(), who);\n"
    "\t\tstd::vector<Lj451> es;\n"
    "\t\t{\n"
    "\t\t\tstd::lock_guard lk(g_lj451_mu);\n"
    "\t\t\tconst uint64_t   n    = g_lj451_n[b];\n"
    "\t\t\tconst uint64_t   want = (nd == 1 && b == 0) ? kLj451N : 64;\n"
    "\t\t\tfor (uint64_t k = n > want ? n - want : 0; k < n; k++) es.push_back(g_lj451[b][k % kLj451N]);\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lj451):   buffer %d: %\" PRIu64 \" entries in all, the last %zu:\\n\", b, n, es.size());\n"
    "\t\t}\n"
    "\t\tfor (const Lj451& e: es)\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lj451):     b%d %c %10.3f ms ago: 0x%\" PRIx64 \" -> 0x%\" PRIx64 \" by %s\\n\", b, e.src, static_cast<double>(now - e.t) / 1e6, e.prev, e.v, e.thr);\n"
    "\t}\n"
    "}\n"
    "#endif\n"
    "// bc5-ef451's 250-us step: the owed markers (xq451) and the label count (lz451)\n")

sub("\t\tfor (int b = 0; b < 8; b++) {\n\t\t\tlz451_see(b);\n\t\t\tconst bool lone",
    "\t\tfor (int b = 0; b < 8; b++) {\n\t\t\tlz451_see(b);\n\t\t\tlj451_poll(b); // exp 0451 (tag lj451)\n\t\t\tconst bool lone")

sub("\t\t\tstd::lock_guard lk(g_lz451_mu);\n\t\t\tfor (uint32_t i = 0; i < 4; i++) {\n",
    "\t\t\tlj451_dump(\"an lz451 fault\"); // exp 0451 (tag lj451)\n"
    "\t\t\tstd::lock_guard lk(g_lz451_mu);\n\t\t\tfor (uint32_t i = 0; i < 4; i++) {\n")

sub("\t\tif (shown == 0) std::fprintf(stderr, \"[bc5] exp 0451 (tag fq451):   no soft-CP label write in the last 1024 writes (the GPU writes the markers in place)\\n\");\n\t}\n",
    "\t\tif (shown == 0) std::fprintf(stderr, \"[bc5] exp 0451 (tag fq451):   no soft-CP label write in the last 1024 writes (the GPU writes the markers in place)\\n\");\n\t}\n"
    "\tlj451_dump(\"fq451's flip state: a request open 2 s\"); // exp 0451 (tag lj451)\n")

open(out, "wb").write(t.encode("utf-8"))
print("lj451h: flip labels 0 and 1, every write with its source (BC5_0451_LABEL_WRITES), dumped at a stall with the expected clearer")
