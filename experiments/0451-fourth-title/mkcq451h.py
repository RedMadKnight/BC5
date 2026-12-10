# BC5 exp 0451 (tag cq451): u62's host catcher, src/libs/bc5LleAgc.cpp (after mkcf451h.py). BC5_0451_CQ_BLOCKED=1.
# usage: python3 -I mkcq451h.py <bc5LleAgc.cpp> <out>
#
# Why (the top's addition (b) after u61a): bc5-cq0 writes label values on the CPU (hw451) and its replays run
# beside the GPU. If bc5-cq0 is held on something gfx-side in the seconds before a stop, a release it owes comes late
# and a compute job that waits for it holds. At u61a's sweep bc5-cq0 was in D (kernel_clone, the record's own spawn),
# which says nothing about the seconds before.
#
# cq451 (catcher, normal build only, off unless set): a sampler thread reads the state and kernel wait channel of
# bc5-cq0 and bc5-cq1 every 5 ms (/proc/self/task/<tid>/stat and wchan) into a ring of 8 s. At ws451's stall sweep
# it prints, for each of them and each of the last 8 seconds: ms running, and ms blocked per wait channel (the top 4),
# plus the longest blocked stretch with its channel and when it began. A futex wait is a user lock: lk451 and mo451
# name the holders in the same record.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


# inside ws451's #ifndef BC5_LEAN block, before its namespace
sub("namespace ws451 {\nstatic bool on() {\n",
    "namespace cq451 { // exp 0451 (tag cq451): see mkcq451h.py\n"
    "static bool on() {\n"
    "\tstatic const bool v = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_CQ_BLOCKED\");\n"
    "\t\tconst bool  b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag cq451): BC5_0451_CQ_BLOCKED=%d (bc5-cq0/1 sampled every 5 ms; at the stall: per second of the last 8 s, ms running and ms blocked per wait channel)\\n\", b ? 1 : 0);\n"
    "\t\treturn b;\n"
    "\t}();\n"
    "\treturn v;\n"
    "}\n"
    "constexpr int kN = 1600; // 8 s at 5 ms\n"
    "struct S { uint64_t t; char st; char wc[31]; };\n"
    "static std::atomic<int> g_tid[2] {{0}, {0}};\n"
    "static S               g_s[2][kN];\n"
    "static std::atomic<uint64_t> g_n[2] {{0}, {0}};\n"
    "static std::atomic<bool>     g_stop {false};\n"
    "static uint64_t now_ns() { return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count()); }\n"
    "static void read1(int tid, S& s) {\n"
    "\tchar p[64], b[512];\n"
    "\ts.st = '?', s.wc[0] = 0;\n"
    "\tstd::snprintf(p, sizeof p, \"/proc/self/task/%d/stat\", tid);\n"
    "\tif (FILE* f = std::fopen(p, \"r\")) {\n"
    "\t\tconst size_t n = std::fread(b, 1, sizeof b - 1, f);\n"
    "\t\tstd::fclose(f);\n"
    "\t\tb[n] = 0;\n"
    "\t\tif (const char* r = std::strrchr(b, ')')) if (r[1] == ' ' && r[2] != 0) s.st = r[2];\n"
    "\t}\n"
    "\tstd::snprintf(p, sizeof p, \"/proc/self/task/%d/wchan\", tid);\n"
    "\tif (FILE* f = std::fopen(p, \"r\")) {\n"
    "\t\tconst size_t n = std::fread(s.wc, 1, sizeof s.wc - 1, f);\n"
    "\t\tstd::fclose(f);\n"
    "\t\ts.wc[n] = 0;\n"
    "\t}\n"
    "}\n"
    "static void note(int index) { // on bc5-cqN at its start\n"
    "\tif (!on() || index < 0 || index > 1) return;\n"
    "\tg_tid[index].store(static_cast<int>(syscall(SYS_gettid)));\n"
    "\tstatic std::once_flag started;\n"
    "\tstd::call_once(started, [] {\n"
    "\t\tstd::thread([] {\n"
    "\t\t\tpthread_setname_np(pthread_self(), \"bc5-cq451\");\n"
    "\t\t\twhile (!g_stop.load()) {\n"
    "\t\t\t\tfor (int k = 0; k < 2; k++) {\n"
    "\t\t\t\t\tconst int tid = g_tid[k].load();\n"
    "\t\t\t\t\tif (tid == 0) continue;\n"
    "\t\t\t\t\tS s;\n"
    "\t\t\t\t\ts.t = now_ns();\n"
    "\t\t\t\t\tread1(tid, s);\n"
    "\t\t\t\t\tg_s[k][g_n[k].load() % kN] = s;\n"
    "\t\t\t\t\tg_n[k]++;\n"
    "\t\t\t\t}\n"
    "\t\t\t\tstd::this_thread::sleep_for(std::chrono::milliseconds(5));\n"
    "\t\t\t}\n"
    "\t\t}).detach();\n"
    "\t});\n"
    "}\n"
    "static void dump(FILE* f) { // at ws451's stall sweep\n"
    "\tstatic std::atomic<bool> done {false};\n"
    "\tif (!on() || done.exchange(true)) return;\n"
    "\tg_stop.store(true);\n"
    "\tstd::this_thread::sleep_for(std::chrono::milliseconds(10));\n"
    "\tconst uint64_t now = now_ns();\n"
    "\tfor (int k = 0; k < 2; k++) {\n"
    "\t\tconst uint64_t n = g_n[k].load(), first = n > kN ? n - kN : 0;\n"
    "\t\tstd::fprintf(f, \"[bc5] exp 0451 (tag cq451): bc5-cq%d (tid %d), %llu samples at 5 ms, the last 8 s by second (0 = the last second before this record):\\n\", k, g_tid[k].load(), static_cast<unsigned long long>(n - first));\n"
    "\t\tstd::map<std::string, int> by[8];\n"
    "\t\tint run[8] = {0};\n"
    "\t\tint best = 0, cur = 0;\n"
    "\t\tstd::string best_wc, cur_wc;\n"
    "\t\tuint64_t best_t = 0, cur_t = 0;\n"
    "\t\tfor (uint64_t i = first; i < n; i++) {\n"
    "\t\t\tconst S& s = g_s[k][i % kN];\n"
    "\t\t\tconst uint64_t age = now > s.t ? now - s.t : 0;\n"
    "\t\t\tconst int sec = static_cast<int>(age / 1'000'000'000ull);\n"
    "\t\t\tconst bool blocked = s.st != 'R';\n"
    "\t\t\tif (sec >= 0 && sec < 8) { if (blocked) by[sec][std::string(1, s.st) + \" \" + s.wc] += 5; else run[sec] += 5; }\n"
    "\t\t\tconst std::string w = std::string(1, s.st) + \" \" + s.wc;\n"
    "\t\t\tif (blocked && w == cur_wc) cur += 5;\n"
    "\t\t\telse if (blocked) cur = 5, cur_wc = w, cur_t = s.t;\n"
    "\t\t\telse cur = 0, cur_wc.clear();\n"
    "\t\t\tif (cur > best) best = cur, best_wc = cur_wc, best_t = cur_t;\n"
    "\t\t}\n"
    "\t\tfor (int sec = 7; sec >= 0; sec--) {\n"
    "\t\t\tstd::vector<std::pair<int, std::string>> v;\n"
    "\t\t\tfor (const auto& [w, ms]: by[sec]) v.push_back({ms, w});\n"
    "\t\t\tstd::sort(v.rbegin(), v.rend());\n"
    "\t\t\tstd::string o;\n"
    "\t\t\tfor (size_t i = 0; i < v.size() && i < 4; i++) o += (o.empty() ? \"\" : \", \") + v[i].second + \" \" + std::to_string(v[i].first) + \" ms\";\n"
    "\t\t\tstd::fprintf(f, \"[bc5] exp 0451 (tag cq451):   bc5-cq%d second -%d: running %d ms; blocked: %s\\n\", k, sec + 1, run[sec], o.empty() ? \"none\" : o.c_str());\n"
    "\t\t}\n"
    "\t\tstd::fprintf(f, \"[bc5] exp 0451 (tag cq451):   bc5-cq%d's longest blocked stretch: %d ms in %s, from %.1f ms before this record\\n\", k, best, best_wc.empty() ? \"-\" : best_wc.c_str(),\n"
    "\t\t             best_t == 0 ? 0.0 : static_cast<double>(now - best_t) / 1e6);\n"
    "\t}\n"
    "}\n"
    "} // namespace cq451\n"
    "namespace ws451 {\nstatic bool on() {\n")

# the dump first in ws451's sweep (before its own once-check, so it prints even with the sweep off)
sub("static void sweep(FILE* f) {\n\tstatic std::atomic<bool> done {false};\n\tif (!on() || done.exchange(true)) return;\n",
    "static void sweep(FILE* f) {\n"
    "\tcq451::dump(f); // exp 0451 (tag cq451)\n"
    "\tstatic std::atomic<bool> done {false};\n"
    "\tif (!on() || done.exchange(true)) return;\n")

# each completion thread notes its tid
sub("\tstatic const bool timing_env = BC5_DIAG_ENV(\"BC5_DIRECT_TIMING\") != nullptr;\n\tconst bool timing = timing_env && ::Log::Bc5LoggingOn();\n\tCq&  cq     = g_cqs[index];\n",
    "#ifndef BC5_LEAN\n"
    "\t::Libs::Bc5Gc::SoftCp::cq451::note(index); // exp 0451 (tag cq451)\n"
    "#endif\n"
    "\tstatic const bool timing_env = BC5_DIAG_ENV(\"BC5_DIRECT_TIMING\") != nullptr;\n"
    "\tconst bool timing = timing_env && ::Log::Bc5LoggingOn();\n"
    "\tCq&  cq     = g_cqs[index];\n")

open(out, "wb").write(t.encode("utf-8"))
print("cq451h: bc5-cq0/1 sampled every 5 ms; at the stall, per second of the last 8 s, running and blocked by wait channel (BC5_0451_CQ_BLOCKED)")
