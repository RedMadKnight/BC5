# BC5 exp 0451 (tag pc451, c19): the completion queues' posts counted and timed per origin and replay kind.
# Unit (src/libs/bc5LleAgc.cpp) after mkch451i.py.
# usage: python3 -I mkpc451j.py <bc5LleAgc.cpp after mkch451i.py> <out>
# Word BC5_0451_POST_COUNT=1, off in code; normal only (every line compiled out of lean; the tag macro is empty there).
#
# c18n: the graphics completion queue held 2049 items, 2038 of them posts, about 185 per gfx job, run on one thread
# that c17cq's sampler saw busy ~970 ms of each second. Which posts these are is not in any record. With the word:
# - each post is tagged where it is made (its origin: chain-soft, soft-pending, submit-raw, eop, lib-callback,
#   ring-pass, lost-write, pre-flip, flip; "other" for an untagged one) with the replay kind and size it carries;
# - a thread of its own (bc5-pc451) prints once a second: posts pushed (graphics class / compute), posts run and
#   their time, gfx jobs pushed and retired, posts pushed per gfx job pushed; then the ten origins/kinds with the
#   most time: count, time, mean and max, mean queue wait, dwords, soft-CP polls and timeouts, how many did no work
#   (under 20 us with no poll), and the slowest one's packets (count, NOPs, the four commonest opcodes);
# - while any completion queue holds more than 100 items, one backlog line a second (items, fences, posts per queue).
# The soft-CP poll and timeout counts are global counters read around each post (other threads' polls can mix in).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r" % (n, old[:120])
    t = t.replace(old, new)


# 1. the tag: thread-locals beside post()'s declaration, and the macro
old = "static void post_on(int cls, std::function<void(bool failed)> fn); // exp 0448 (tag cs448): 0 the graphics queue\n"
sub(old, old +
    "#ifndef BC5_LEAN // exp 0451 (tag pc451, c19): the next post's origin, replay kind and buffer (see mkpc451j.py)\n"
    "static thread_local const char*     t_pc451_from = nullptr;\n"
    "static thread_local const char*     t_pc451_kind = nullptr;\n"
    "static thread_local const uint32_t* t_pc451_p    = nullptr;\n"
    "static thread_local uint32_t        t_pc451_n    = 0;\n"
    "#define PC451_TAG(o, k, p, n) (::Libs::Bc5Gc::Direct::t_pc451_from = (o), ::Libs::Bc5Gc::Direct::t_pc451_kind = (k), ::Libs::Bc5Gc::Direct::t_pc451_p = (p), ::Libs::Bc5Gc::Direct::t_pc451_n = (n))\n"
    "#else\n"
    "#define PC451_TAG(o, k, p, n) ((void)0)\n"
    "#endif\n")

# 2. the call sites
sites = [
    ("\t\tDirect::post([eop_value](bool) { fire_eop(eop_value); });\n",
     "\t\tPC451_TAG(\"eop\", nullptr, nullptr, 0u);\n"),
    ("\tDirect::post([fn, arg](bool) { fn(arg); });\n",
     "\tPC451_TAG(\"lib-callback\", nullptr, nullptr, 0u);\n"),
    ("\t\t\t\tDirect::post([ring, r, n, w = w_take, pending = take, qq, count0, marks = std::move(marks)](bool failed) mutable {\n",
     "\t\t\t\tPC451_TAG(\"ring-pass\", nullptr, nullptr, 0u);\n"),
    ("\t\tpost([e, marks](bool failed) {\n",
     "\t\tPC451_TAG(\"chain-soft\", e.kind, e.dwords, e.n);\n"),
    ("\t\t\tpost_on(lw448_cls(), [cpu](bool) {\n",
     "\t\t\tPC451_TAG(\"lost-write\", nullptr, nullptr, 0u);\n"),
    ("\t\t\tpost_on(0, [buf, index, fseq, sd, sw, sh](bool failed) { // exp 0448 (tag cs448b): the graphics queue, before the flip\n",
     "\t\t\tPC451_TAG(\"pre-flip\", nullptr, nullptr, 0u);\n"),
    ("\t\t\tDirect::post([s, marks](bool failed) {\n",
     "\t\t\tPC451_TAG(\"soft-pending\", s.kind, s.dwords, s.n);\n"),
    ("\t\tDirect::post([dwords, num, kind, marks = std::move(marks)](bool failed) mutable {\n",
     "\t\tPC451_TAG(\"submit-raw\", kind, dwords, num);\n"),
]
for old, tag in sites:
    sub(old, tag + old)
old = "else Bc5Gc::Direct::post_on(cls, std::move(fn)); }; // exp 0451 (tag dq451)\n"
sub(old, "else { PC451_TAG(\"flip\", nullptr, nullptr, 0u); Bc5Gc::Direct::post_on(cls, std::move(fn)); } }; // exp 0451 (tag dq451)\n")

# 3. CqItem carries the tag
old = "\tuint64_t                  ps451_n  = 0;  // a post: that job's submit number\n"
sub(old, old +
    "#ifndef BC5_LEAN // exp 0451 (tag pc451): a post's origin, replay kind, buffer, and when it was pushed\n"
    "\tconst char*               pc451_from = nullptr;\n"
    "\tconst char*               pc451_kind = nullptr;\n"
    "\tconst uint32_t*           pc451_p    = nullptr;\n"
    "\tuint32_t                  pc451_n    = 0;\n"
    "\tuint64_t                  pc451_t    = 0;\n"
    "#endif\n")

# 4. the counter, before ch451's namespace
old = "#ifndef BC5_LEAN\nnamespace ch451 { // exp 0451 (tag ch451, c18): see mkch451i.py\n"
sub(old,
    "#ifndef BC5_LEAN\n"
    "namespace pc451 { // exp 0451 (tag pc451, c19): see mkpc451j.py\n"
    "static bool on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_POST_COUNT\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag pc451): BC5_0451_POST_COUNT=%d (the completion queues' posts per origin and replay kind, per second and per gfx job; the backlog while over 100)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "struct S {\n"
    "\tuint64_t n = 0, ns = 0, max_ns = 0, wait_ns = 0, dw = 0, polls = 0, tos = 0, quick = 0, gfx = 0;\n"
    "\tuint64_t smax_ns = 0, s_polls = 0, s_tos = 0;\n"
    "\tchar     sample[200] = {};\n"
    "};\n"
    "static std::mutex                        g_mu;\n"
    "static std::map<std::string, S>          g_s; // per second, by \"origin/kind\"\n"
    "static std::atomic<uint64_t>             g_push_gfx_posts {0}, g_push_comp_posts {0}, g_push_gfx_jobs {0}, g_ret_gfx_jobs {0}, g_run {0}, g_run_ns {0};\n"
    "static std::once_flag                    g_started;\n"
    "static void decode(const uint32_t* p, uint32_t n, char* out, size_t cap) { // PM4 headers: type 3 count+2 dwords, type 2 one\n"
    "\tuint32_t pk = 0, nop = 0, other = 0, i = 0;\n"
    "\tuint32_t ops[256] = {};\n"
    "\twhile (i < n && pk < 100000) {\n"
    "\t\tconst uint32_t h = p[i], ty = h >> 30;\n"
    "\t\tif (ty == 3) {\n"
    "\t\t\tconst uint32_t op = (h >> 8) & 0xffu;\n"
    "\t\t\tops[op]++, pk++;\n"
    "\t\t\tif (op == 0x10) nop++;\n"
    "\t\t\ti += ((h >> 16) & 0x3fffu) + 2u;\n"
    "\t\t} else if (ty == 2) {\n"
    "\t\t\ti++, other++;\n"
    "\t\t} else {\n"
    "\t\t\ti += ((h >> 16) & 0x3fffu) + 2u, other++;\n"
    "\t\t}\n"
    "\t}\n"
    "\tint best[4] = {-1, -1, -1, -1};\n"
    "\tfor (int k = 0; k < 4; k++)\n"
    "\t\tfor (int op = 0; op < 256; op++) {\n"
    "\t\t\tif (ops[op] == 0) continue;\n"
    "\t\t\tbool taken = false;\n"
    "\t\t\tfor (int m = 0; m < k; m++) taken = taken || best[m] == op;\n"
    "\t\t\tif (!taken && (best[k] < 0 || ops[op] > ops[best[k]])) best[k] = op;\n"
    "\t\t}\n"
    "\tint w = std::snprintf(out, cap, \"%u dwords, %u packets (NOP %u), %u other headers; ops\", n, pk, nop, other);\n"
    "\tfor (int k = 0; k < 4 && best[k] >= 0 && w > 0 && static_cast<size_t>(w) < cap; k++) w += std::snprintf(out + w, cap - static_cast<size_t>(w), \" 0x%02x:%u\", best[k], ops[best[k]]);\n"
    "}\n"
    "static void tick(); // below\n"
    "static void start() {\n"
    "\tstd::call_once(g_started, [] {\n"
    "\t\tstd::thread([] {\n"
    "\t\t\tpthread_setname_np(pthread_self(), \"bc5-pc451\");\n"
    "\t\t\tfor (int k = 0; k < 900; k++) {\n"
    "\t\t\t\tstd::this_thread::sleep_for(std::chrono::seconds(1));\n"
    "\t\t\t\ttick();\n"
    "\t\t\t}\n"
    "\t\t}).detach();\n"
    "\t});\n"
    "}\n"
    "static void pushed(CqItem& it, int index) {\n"
    "\tif (!on()) return;\n"
    "\tstart();\n"
    "\tif (it.fence) {\n"
    "\t\tif (it.job.cs448_ring < 0) g_push_gfx_jobs++;\n"
    "\t\treturn;\n"
    "\t}\n"
    "\tit.pc451_from = t_pc451_from != nullptr ? t_pc451_from : \"other\";\n"
    "\tit.pc451_kind = t_pc451_kind;\n"
    "\tit.pc451_p    = t_pc451_p;\n"
    "\tit.pc451_n    = t_pc451_n;\n"
    "\tit.pc451_t    = SoftCp::now_ns();\n"
    "\tt_pc451_from = nullptr, t_pc451_kind = nullptr, t_pc451_p = nullptr, t_pc451_n = 0;\n"
    "\t((index / 2) == 0 ? g_push_gfx_posts : g_push_comp_posts)++;\n"
    "}\n"
    "static void retired(int ring) {\n"
    "\tif (on() && ring < 0) g_ret_gfx_jobs++;\n"
    "}\n"
    "static void done(int index, const CqItem& it, uint64_t t_post, uint64_t p0, uint64_t to0) {\n"
    "\tif (!on()) return;\n"
    "\tconst uint64_t now = SoftCp::now_ns(), ns = now - t_post;\n"
    "\tconst uint64_t polls = SoftCp::g_soft_polls.load() - p0, tos = SoftCp::g_soft_timeouts.load() - to0;\n"
    "\tg_run++, g_run_ns += ns;\n"
    "\tstd::string key = it.pc451_from != nullptr ? it.pc451_from : \"other\";\n"
    "\tkey += '/';\n"
    "\tkey += it.pc451_kind != nullptr ? it.pc451_kind : \"-\";\n"
    "\tstd::lock_guard lk(g_mu);\n"
    "\tS& s = g_s[key];\n"
    "\ts.n++, s.ns += ns, s.dw += it.pc451_n, s.polls += polls, s.tos += tos;\n"
    "\ts.max_ns = std::max(s.max_ns, ns);\n"
    "\tif (it.pc451_t != 0 && t_post > it.pc451_t) s.wait_ns += t_post - it.pc451_t;\n"
    "\tif (ns < 20'000ull && polls == 0) s.quick++;\n"
    "\tif ((index / 2) == 0) s.gfx++;\n"
    "\tif (ns > s.smax_ns) {\n"
    "\t\ts.smax_ns = ns, s.s_polls = polls, s.s_tos = tos;\n"
    "\t\tif (it.pc451_p != nullptr && it.pc451_n != 0) decode(it.pc451_p, it.pc451_n, s.sample, sizeof s.sample);\n"
    "\t\telse std::snprintf(s.sample, sizeof s.sample, \"no buffer named at its origin\");\n"
    "\t}\n"
    "}\n"
    "} // namespace pc451\n"
    "#endif\n" + old)

# 5. the hooks: push, run, retire
old = "\tps451::at_push(it, index); // exp 0451 (tag ps451)\n"
sub(old, old + "\tpc451::pushed(it, index); // exp 0451 (tag pc451)\n")
old = "\t\t\tconst uint64_t t_post = SoftCp::now_ns();\n\t\t\tSoftCp::t_wait_bound_ns = (index & 1) == 0 ? soft_wait_ns() : 0ull; // experiment 0343; exp 0448 (tag cs448): the game thread's queues\n"
sub(old, "#ifndef BC5_LEAN\n\t\t\tconst uint64_t pc_p0 = SoftCp::g_soft_polls.load(), pc_t0 = SoftCp::g_soft_timeouts.load(); // exp 0451 (tag pc451)\n#endif\n" + old)
old = "\t\t\tconst double post_ms = static_cast<double>(SoftCp::now_ns() - t_post) / 1e6;\n\t\t\tif (index == 0) frame_profile_post(post_ms);\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\t\tpc451::done(index, it, t_post, pc_p0, pc_t0); // exp 0451 (tag pc451)\n#endif\n")
old = "\t\t\tg_ic_ring[ic448_idx(j.cs448_ring)]--; // exp 0448 (tag ic448)\n"
sub(old, old + "#ifndef BC5_LEAN\n\t\t\tpc451::retired(j.cs448_ring); // exp 0451 (tag pc451)\n#endif\n")

# 6. the per-second line, after cs448_catch_up (needs g_cqs and ic448)
old = "#ifndef BC5_LEAN\n// exp 0451 (tag ch451, c18): the completion queues' heads (see mkch451i.py)\n"
sub(old,
    "#ifndef BC5_LEAN\n"
    "void pc451::tick() { // exp 0451 (tag pc451, c19): once a second on bc5-pc451\n"
    "\tstatic uint64_t lp_gp = 0, lp_cp = 0, lp_gj = 0, lp_rj = 0, lp_run = 0, lp_ns = 0;\n"
    "\tconst uint64_t  gp = g_push_gfx_posts.load(), cp = g_push_comp_posts.load(), gj = g_push_gfx_jobs.load(), rj = g_ret_gfx_jobs.load(), run = g_run.load(), rns = g_run_ns.load();\n"
    "\tstd::map<std::string, S> m;\n"
    "\t{\n"
    "\t\tstd::lock_guard lk(g_mu);\n"
    "\t\tm.swap(g_s);\n"
    "\t}\n"
    "\tconst uint64_t dgp = gp - lp_gp, dcp = cp - lp_cp, dgj = gj - lp_gj, drj = rj - lp_rj, drun = run - lp_run, dns = rns - lp_ns;\n"
    "\tlp_gp = gp, lp_cp = cp, lp_gj = gj, lp_rj = rj, lp_run = run, lp_ns = rns;\n"
    "\tconst double tnow = timing_now();\n"
    "\tif (dgp + dcp + drun != 0) {\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag pc451): t %.1f s, the last second: posts pushed %\" PRIu64 \" (graphics class %\" PRIu64 \", compute %\" PRIu64 \"), run %\" PRIu64 \" in %.1f ms; gfx jobs pushed %\" PRIu64 \", retired %\" PRIu64 \"; graphics-class posts per gfx job pushed %.1f\\n\",\n"
    "\t\t             tnow, dgp + dcp, dgp, dcp, drun, static_cast<double>(dns) / 1e6, dgj, drj, dgj != 0 ? static_cast<double>(dgp) / static_cast<double>(dgj) : 0.0);\n"
    "\t\tstd::vector<std::pair<uint64_t, std::string>> v;\n"
    "\t\tfor (const auto& [k, s]: m) v.push_back({s.ns, k});\n"
    "\t\tstd::sort(v.rbegin(), v.rend());\n"
    "\t\tfor (size_t i = 0; i < v.size() && i < 10; i++) {\n"
    "\t\t\tconst S& s = m[v[i].second];\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag pc451):   %s: %\" PRIu64 \" posts (%\" PRIu64 \" on the graphics class), %.1f ms, mean %.1f us, max %.1f us, queue wait mean %.1f ms; dwords mean %.0f; soft-CP polls %\" PRIu64 \", timed out %\" PRIu64 \"; no work (under 20 us, no poll) %\" PRIu64 \"; the slowest (%.1f us, polls %\" PRIu64 \", timed out %\" PRIu64 \"): %s\\n\",\n"
    "\t\t\t             v[i].second.c_str(), s.n, s.gfx, static_cast<double>(s.ns) / 1e6, static_cast<double>(s.ns) / 1e3 / static_cast<double>(s.n), static_cast<double>(s.max_ns) / 1e3,\n"
    "\t\t\t             static_cast<double>(s.wait_ns) / 1e6 / static_cast<double>(s.n), static_cast<double>(s.dw) / static_cast<double>(s.n), s.polls, s.tos, s.quick, static_cast<double>(s.smax_ns) / 1e3, s.s_polls, s.s_tos, s.sample);\n"
    "\t\t}\n"
    "\t}\n"
    "\tstd::string bl;\n"
    "\tsize_t      most = 0;\n"
    "\tfor (int k = 0; k < 2 * kCs448Classes; k++) {\n"
    "\t\tCq&    q = g_cqs[k];\n"
    "\t\tsize_t f = 0, p = 0;\n"
    "\t\t{\n"
    "\t\t\tstd::unique_lock lk(q.mutex, std::try_to_lock);\n"
    "\t\t\tif (!lk.owns_lock()) continue;\n"
    "\t\t\tfor (const CqItem& it: q.items) (it.fence ? f : p)++;\n"
    "\t\t}\n"
    "\t\tif (f + p == 0) continue;\n"
    "\t\tmost = std::max(most, f + p);\n"
    "\t\tchar b[96];\n"
    "\t\tstd::snprintf(b, sizeof b, \" cq%d %zu (%zu fences, %zu posts)\", k, f + p, f, p);\n"
    "\t\tbl += b;\n"
    "\t}\n"
    "\tif (most > 100) std::fprintf(stderr, \"[bc5] exp 0451 (tag pc451): t %.1f s, backlog:%s; gfx slots in use %u of %u\\n\", tnow, bl.c_str(), g_ic_ring[0].load(), ic448_pool(-1));\n"
    "\tstd::fflush(stderr);\n"
    "}\n"
    "#endif\n" + old)

if "#include <map>\n" not in t:
    t = "#include <map> // exp 0451 (tag pc451)\n" + t

open(out, "wb").write(t.encode("utf-8"))
print("mkpc451j: ok")
