# BC5 exp 0451 (tags xq451, lz451): u58's host part, src/libs/bc5LleAgc.cpp (after mkef451h.py).
# usage: python3 -I mkxq451h.py <bc5LleAgc.cpp> <out>
#
# Why (u57b): with ef451 off, the frames stopped at 39.5 s with buffer 1's flip label set, no flip pending and no post
# queued (u54 and u57 the same). The soft CP wrote no flip marker (no ec451 line), so the GPU wrote that 1 after its
# flip had been completed and cleared. ef439's own counters (direct.log, "ef439: t 32 s"): of 833 EOP flip requests
# 1 was matched by its marker in the submit's scan, 2 by the 1-s fallback, and the rest by ec451/el451 in a CPU
# flip-label wait, on the label's value. Those take "label set, no queued post of it, no due request of it on THIS
# thread" as the request's own marker. A set label already used by an earlier request (its completion on another
# game thread not yet posted: t_ef_due is thread-local), or a fallback flip whose marker lands after its clear, then
# completes the next request of that buffer before its marker. That request's flip is cleared, and its marker sets
# the label later with no request behind it: the title waits on 0 for ever.
#
# xq451, BC5_0451_FLIP_ONE=1 (the fix; lean too; off in code): one executed marker completes one request.
#   - Per buffer, a set label is "taken" by the one request it completes: g_xq451_used[b] = clears + 1. A label
#     completes a request only if it is set, no post of that buffer is queued, and it was not taken since the
#     buffer's last clear (the clear count read before and after the label: equal).
#   - ec451 and el451 take the label of each request they complete (el451's earlier requests of other buffers too,
#     in call order; the first that cannot is where it stops).
#   - The submit's marker scan (ef_scan) no longer matches: it reads tails past REWINDs the title may not have armed
#     yet, and a request matched there would leave its marker's 1 untaken.
#   - A request the 1-s fallback completes owes its marker: if that marker is set at its flip's clear, the clear
#     consumes it; if it lands after the clear (no request of that buffer open, no post queued), bc5-ef451 clears it
#     as the flip's clear would have. An owed marker not seen in 2 s is dropped (a line).
# lz451, BC5_0451_LABEL_COUNT=1 (the catcher; normal build only): label writes per flip request.
#   - bc5-ef451 (every 250 us) and each completion see each label's 0 -> 1 transitions (only BC5 clears a label,
#     so a set stays until its flip's clear: none is missed).
#   - At each completion: the sets of that buffer since its previous completion. 1 is exact; 0 is a request completed
#     without its marker; 2 or more, a marker more than requests. Kinds: m scan, f fallback, c ec451, l el451, o el451
#     for an earlier request of another buffer, e ef451.
#   - A set label with no flip pending and no post queued for 50 ms is the fault ("no request behind it"): one line
#     each time, with the buffer's last 4 completions.
#   - A summary every 10 s.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# ---- forward declarations, before ef_take_front ----
sub("static bool ef451_fix(); // exp 0451 (tag ef451): BC5_0451_EOP_FLIP_FENCE, defined below\n",
    "static bool ef451_fix(); // exp 0451 (tag ef451): BC5_0451_EOP_FLIP_FENCE, defined below\n"
    "static bool xq451_on();                  // exp 0451 (tag xq451): BC5_0451_FLIP_ONE, defined below\n"
    "static bool lz451_on();                  // exp 0451 (tag lz451): BC5_0451_LABEL_COUNT, defined below\n"
    "static void lz451_done(int b, char kind); // exp 0451 (tag lz451): a request of buffer b completed\n"
    "static void xq451_owe(int b);            // exp 0451 (tag xq451): a request of b completed without its marker\n")

# ---- definitions, before ec451 ----
sub("// exp 0451 (tag ec451): see mkr451e.py. BC5_0451_EF_CLAIM (std::getenv: lean too; on unless \"0\").\n",
    "// exp 0451 (tags xq451, lz451): see mkxq451h.py\n"
    "static bool xq451_on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_FLIP_ONE\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag xq451): BC5_0451_FLIP_ONE=%d (one executed marker completes one EOP flip request: a set label is taken once per clear)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "static bool lz451_on() {\n"
    "#ifndef BC5_LEAN\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_LABEL_COUNT\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lz451): BC5_0451_LABEL_COUNT=%d (flip-label sets per EOP flip request; a set with no request behind it)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "#else\n"
    "\treturn false;\n"
    "#endif\n"
    "}\n"
    "static std::atomic<uint64_t> g_xq451_used[64] = {};   // clears + 1 when the label was last taken (0: never)\n"
    "static std::atomic<int>      g_xq451_owed[64] = {};   // fallback flips whose marker has not been seen\n"
    "static std::atomic<uint64_t> g_xq451_owed_t[64] = {}; // when the last one was owed\n"
    "static std::atomic<uint64_t> g_xq451_refused {0}, g_xq451_taken {0}, g_xq451_owed_n {0}, g_xq451_at_clear {0}, g_xq451_late_clear {0}, g_xq451_dropped {0};\n"
    "static uint64_t xq451_label(int b) { return *reinterpret_cast<const volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(b)); }\n"
    "// under g_ef_mu: buffer b's set label is the executed marker of the request being completed; false: not now\n"
    "static bool xq451_take(int b) {\n"
    "\tif (b < 0 || b >= 64) return false;\n"
    "\tif (g_xq451_owed[b].load() > 0 || g_ep448_queued[b].load() > 0) { g_xq451_refused++; return false; } // a late marker is due, or a post explains the label\n"
    "\tconst uint64_t c0 = g_fs448_clr[b].load();\n"
    "\tconst uint64_t lv = xq451_label(b);\n"
    "\tconst uint64_t c1 = g_fs448_clr[b].load();\n"
    "\tif (lv == 0 || c0 != c1) return false;\n"
    "\tif (g_xq451_used[b].load() == c0 + 1) { g_xq451_refused++; return false; } // taken since the last clear\n"
    "\tg_xq451_used[b].store(c0 + 1);\n"
    "\tg_xq451_taken++;\n"
    "\treturn true;\n"
    "}\n"
    "static void xq451_owe(int b) {\n"
    "\tif (!xq451_on() || b < 0 || b >= 64) return;\n"
    "\tg_xq451_owed[b]++;\n"
    "\tg_xq451_owed_t[b].store(SoftCp::now_ns());\n"
    "\tg_xq451_owed_n++;\n"
    "}\n"
    "// VideoOut's clear of buffer b (before its count and the store): a set label there is the owed marker of a fallback flip\n"
    "static void xq451_at_clear(int b) {\n"
    "\tif (!xq451_on() || b < 0 || b >= 64) return;\n"
    "\tint o = g_xq451_owed[b].load();\n"
    "\tif (o > 0 && xq451_label(b) != 0 && g_xq451_owed[b].compare_exchange_strong(o, o - 1)) g_xq451_at_clear++;\n"
    "}\n"
    "#ifndef BC5_LEAN\n"
    "static std::atomic<uint64_t> g_lz451_prev[8] = {}, g_lz451_sets[8] = {}, g_lz451_at_done[8] = {};\n"
    "static std::atomic<uint64_t> g_lz451_hist[3] = {}, g_lz451_kinds[8] = {}, g_lz451_odd {0}, g_lz451_orphans {0};\n"
    "struct Lz451Done { char k = 0; uint64_t t = 0, n = 0, sets = 0; };\n"
    "static std::mutex g_lz451_mu;\n"
    "static Lz451Done  g_lz451_ring[8][4];\n"
    "static uint32_t   g_lz451_pos[8] = {};\n"
    "static int lz451_kind(char k) { return k == 'm' ? 0 : k == 'f' ? 1 : k == 'c' ? 2 : k == 'l' ? 3 : k == 'o' ? 4 : k == 'e' ? 5 : 6; }\n"
    "static void lz451_see(int b) { // a 0 -> 1 transition of buffer b's label, counted once\n"
    "\tconst uint64_t now1 = xq451_label(b) != 0 ? 1 : 0;\n"
    "\tuint64_t       p    = g_lz451_prev[b].load();\n"
    "\tif (p == now1) return;\n"
    "\tif (g_lz451_prev[b].compare_exchange_strong(p, now1) && now1 != 0) g_lz451_sets[b]++;\n"
    "}\n"
    "#endif\n"
    "static void lz451_done(int b, char kind) {\n"
    "#ifndef BC5_LEAN\n"
    "\tif (!lz451_on() || b < 0 || b >= 8) return;\n"
    "\tlz451_see(b);\n"
    "\tconst uint64_t s = g_lz451_sets[b].load();\n"
    "\tconst uint64_t n = s - g_lz451_at_done[b].exchange(s);\n"
    "\tg_lz451_hist[n >= 2 ? 2 : n]++;\n"
    "\tg_lz451_kinds[lz451_kind(kind)]++;\n"
    "\t{\n"
    "\t\tstd::lock_guard lk(g_lz451_mu);\n"
    "\t\tg_lz451_ring[b][g_lz451_pos[b]++ & 3u] = {kind, SoftCp::now_ns(), n, s};\n"
    "\t}\n"
    "\tif (n != 1) {\n"
    "\t\tconst uint64_t k = ++g_lz451_odd;\n"
    "\t\tif (k <= 32 || (k & (k - 1)) == 0)\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lz451): odd #%\" PRIu64 \": a flip of buffer %d completed (%c) with %\" PRIu64 \" label sets since its previous completion (%s); clears %\" PRIu64 \", queued %d, pending %d\\n\", k, b, kind, n,\n"
    "\t\t\t             n == 0 ? \"without its own marker\" : \"a marker more than requests\", g_fs448_clr[b].load(), g_ep448_queued[b].load(), g_flip_pending[b].load());\n"
    "\t}\n"
    "#else\n"
    "\t(void)b, (void)kind;\n"
    "#endif\n"
    "}\n"
    "// bc5-ef451's 250-us step: the owed markers (xq451) and the label count (lz451)\n"
    "static void xq451_lz451_poll() {\n"
    "\tconst uint64_t now = SoftCp::now_ns();\n"
    "\tif (xq451_on()) {\n"
    "\t\tfor (int b = 0; b < 8; b++) {\n"
    "\t\t\tif (g_xq451_owed[b].load() <= 0) continue;\n"
    "\t\t\tstd::lock_guard lk(g_ef_mu);\n"
    "\t\t\tif (g_xq451_owed[b].load() <= 0) continue;\n"
    "\t\t\tbool open = false;\n"
    "\t\t\tfor (const EfReq& q: g_ef_reqs)\n"
    "\t\t\t\tif (q.i == b) { open = true; break; }\n"
    "\t\t\tconst uint64_t c0 = g_fs448_clr[b].load();\n"
    "\t\t\tconst uint64_t lv = xq451_label(b);\n"
    "\t\t\tconst uint64_t c1 = g_fs448_clr[b].load();\n"
    "\t\t\tif (!open && lv != 0 && c0 == c1 && g_ep448_queued[b].load() <= 0 && g_xq451_used[b].load() != c0 + 1) {\n"
    "\t\t\t\t// the late marker of a flip the fallback completed: cleared as that flip's clear would have\n"
    "\t\t\t\tg_fs448_clr[b]++;\n"
    "\t\t\t\t*reinterpret_cast<volatile uint64_t*>(reinterpret_cast<uint64_t>(g_labels) + 8u * static_cast<uint64_t>(b)) = 0;\n"
    "\t\t\t\tg_xq451_owed[b]--;\n"
    "\t\t\t\tconst uint64_t k = ++g_xq451_late_clear;\n"
    "\t\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag xq451): %\" PRIu64 \" late markers of fallback flips cleared (this one: buffer %d, %.1f ms after its flip was owed)\\n\", k, b,\n"
    "\t\t\t\t\t             static_cast<double>(now - g_xq451_owed_t[b].load()) / 1e6);\n"
    "\t\t\t} else if (now - g_xq451_owed_t[b].load() >= 2'000'000'000ull) {\n"
    "\t\t\t\tg_xq451_owed[b]--;\n"
    "\t\t\t\tconst uint64_t k = ++g_xq451_dropped;\n"
    "\t\t\t\tif (k <= 16 || (k & (k - 1)) == 0)\n"
    "\t\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag xq451): %\" PRIu64 \" owed markers not seen in 2 s, dropped (this one: buffer %d, label 0x%\" PRIx64 \", a request open %d)\\n\", k, b, lv, open ? 1 : 0);\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t}\n"
    "#ifndef BC5_LEAN\n"
    "\tif (lz451_on()) {\n"
    "\t\tstatic uint64_t since[8] = {}, last_sum = 0;\n"
    "\t\tstatic bool     said[8] = {};\n"
    "\t\tfor (int b = 0; b < 8; b++) {\n"
    "\t\t\tlz451_see(b);\n"
    "\t\t\tconst bool lone = xq451_label(b) != 0 && g_flip_pending[b].load() <= 0 && g_ep448_queued[b].load() <= 0;\n"
    "\t\t\tif (!lone) { since[b] = 0; said[b] = false; continue; }\n"
    "\t\t\tif (since[b] == 0) since[b] = now;\n"
    "\t\t\tif (said[b] || now - since[b] < 50'000'000ull) continue;\n"
    "\t\t\tsaid[b] = true;\n"
    "\t\t\tconst uint64_t k = ++g_lz451_orphans;\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lz451): FAULT #%\" PRIu64 \": buffer %d's label is set with no request behind it (no flip pending, no post queued) for 50 ms; sets %\" PRIu64 \", clears %\" PRIu64 \", owed %d\\n\", k, b,\n"
    "\t\t\t             g_lz451_sets[b].load(), g_fs448_clr[b].load(), g_xq451_owed[b].load());\n"
    "\t\t\tstd::lock_guard lk(g_lz451_mu);\n"
    "\t\t\tfor (uint32_t i = 0; i < 4; i++) {\n"
    "\t\t\t\tconst Lz451Done& d = g_lz451_ring[b][(g_lz451_pos[b] - 1 - i) & 3u];\n"
    "\t\t\t\tif (d.k == 0) break;\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lz451):   completion %.1f ms ago: kind %c, label sets since the one before %\" PRIu64 \", sets then %\" PRIu64 \"\\n\", static_cast<double>(now - d.t) / 1e6, d.k, d.n, d.sets);\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\tif (now - last_sum >= 10'000'000'000ull) {\n"
    "\t\t\tlast_sum = now;\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lz451): completions by label sets since the one before: 0 %\" PRIu64 \", 1 %\" PRIu64 \", 2+ %\" PRIu64 \"; kinds m %\" PRIu64 \" f %\" PRIu64 \" c %\" PRIu64 \" l %\" PRIu64 \" o %\" PRIu64 \" e %\" PRIu64 \"; faults %\" PRIu64 \"; xq451 taken %\" PRIu64 \", refused %\" PRIu64 \", owed %\" PRIu64 \", at a clear %\" PRIu64 \", cleared late %\" PRIu64 \", dropped %\" PRIu64 \"\\n\",\n"
    "\t\t\t             g_lz451_hist[0].load(), g_lz451_hist[1].load(), g_lz451_hist[2].load(), g_lz451_kinds[0].load(), g_lz451_kinds[1].load(), g_lz451_kinds[2].load(), g_lz451_kinds[3].load(),\n"
    "\t\t\t             g_lz451_kinds[4].load(), g_lz451_kinds[5].load(), g_lz451_orphans.load(), g_xq451_taken.load(), g_xq451_refused.load(), g_xq451_owed_n.load(), g_xq451_at_clear.load(),\n"
    "\t\t\t             g_xq451_late_clear.load(), g_xq451_dropped.load());\n"
    "\t\t}\n"
    "\t}\n"
    "#endif\n"
    "}\n"
    "// exp 0451 (tag ec451): see mkr451e.py. BC5_0451_EF_CLAIM (std::getenv: lean too; on unless \"0\").\n")

# ---- ec451: take the label ----
sub("\t\t\tif (set <= clr + posted + due) break; // its marker has not executed yet\n",
    "\t\t\tif (xq451_on()) { // exp 0451 (tag xq451): its own set label, not yet taken\n"
    "\t\t\t\tif (!xq451_take(r.i)) break;\n"
    "\t\t\t} else if (set <= clr + posted + due) break; // its marker has not executed yet\n")
sub("\t\t\tq.matched = true;\n\t\t\tt_ef_due.push_back(q);\n\t\t\tef_take_front();\n\t\t\tn++;\n",
    "\t\t\tq.matched = true;\n\t\t\tlz451_done(q.i, 'c'); // exp 0451 (tag lz451)\n\t\t\tt_ef_due.push_back(q);\n\t\t\tef_take_front();\n\t\t\tn++;\n")

# ---- el451: take each label in call order ----
sub("\t\tfor (size_t k = 0; k <= j; k++) { // call order: the requests before X's were executed before its marker\n"
    "\t\t\tEfReq q = g_ef_reqs.front();\n"
    "\t\t\tg_ef_reqs.pop_front();\n"
    "\t\t\tq.matched = true;\n",
    "\t\tfor (size_t k = 0; k <= j; k++) { // call order: the requests before X's were executed before its marker\n"
    "\t\t\tif (xq451_on() && !g_ef_reqs.front().matched && !xq451_take(g_ef_reqs.front().i)) break; // exp 0451 (tag xq451): its own label, or not now\n"
    "\t\t\tEfReq q = g_ef_reqs.front();\n"
    "\t\t\tg_ef_reqs.pop_front();\n"
    "\t\t\tlz451_done(q.i, k == j ? 'l' : 'o'); // exp 0451 (tag lz451)\n"
    "\t\t\tq.matched = true;\n")

# ---- ef_scan: no match from the submit's scan with xq451 ----
sub("\tif (found.empty()) return;\n\tstd::lock_guard lk(g_ef_mu);\n\tfor (const M& f: found) {\n",
    "\tif (found.empty() || xq451_on()) return; // exp 0451 (tag xq451): the executed marker's label completes the request\n\tstd::lock_guard lk(g_ef_mu);\n\tfor (const M& f: found) {\n")
sub("\t\tr->matched = true; // exp 0439 (tag ew3439): counted as in the stream at its completion's start, not here\n",
    "\t\tr->matched = true; // exp 0439 (tag ew3439): counted as in the stream at its completion's start, not here\n"
    "\t\tlz451_done(r->i, 'm'); // exp 0451 (tag lz451)\n")

# ---- the 1-s fallback (ef439's and ef451's) ----
sub("\t\tt_ef_due.push_back(r);\n\t\tg_ef_reqs.pop_front();\n\t\tef_take_front();\n",
    "\t\txq451_owe(r.i);       // exp 0451 (tag xq451): its marker, when it comes, is this flip's\n"
    "\t\tlz451_done(r.i, 'f'); // exp 0451 (tag lz451)\n"
    "\t\tt_ef_due.push_back(r);\n\t\tg_ef_reqs.pop_front();\n\t\tef_take_front();\n")
sub("\t\t\t\tif (fb) g_ef451_fallback++;\n",
    "\t\t\t\tif (fb) g_ef451_fallback++;\n"
    "\t\t\t\tif (fb) xq451_owe(r.i);           // exp 0451 (tag xq451)\n"
    "\t\t\t\tlz451_done(r.i, fb ? 'f' : 'e'); // exp 0451 (tag lz451)\n")

# ---- bc5-ef451: run for xq451 and lz451 too, and register due lists for lz451 ----
sub("\tconst bool want = ef451_fix() || fq451_on();\n", "\tconst bool want = ef451_fix() || fq451_on() || xq451_on() || lz451_on(); // tags xq451, lz451\n")
sub("\tconst bool want = ef451_fix();\n", "\tconst bool want = ef451_fix() || xq451_on(); // tag xq451\n")
sub("\t\tstd::this_thread::sleep_for(std::chrono::microseconds(250));\n",
    "\t\txq451_lz451_poll(); // exp 0451 (tags xq451, lz451)\n"
    "\t\tstd::this_thread::sleep_for(std::chrono::microseconds(250));\n")

# ---- VideoOut's clear of a deferred EOP flip ----
sub("\t\t\t\t\t\t\tBc5Gc::g_fs448_clr[it.second]++; // exp 0448 (tags fs448, fm448): before the clear, so a racing stale write sees it\n",
    "\t\t\t\t\t\t\tBc5Gc::Direct::xq451_at_clear(it.second); // exp 0451 (tag xq451)\n"
    "\t\t\t\t\t\t\tBc5Gc::g_fs448_clr[it.second]++; // exp 0448 (tags fs448, fm448): before the clear, so a racing stale write sees it\n")

open(out, "wb").write(t.encode("utf-8"))
print("xq451h: one executed marker completes one EOP flip request (BC5_0451_FLIP_ONE); lz451 label sets per request (BC5_0451_LABEL_COUNT)")
