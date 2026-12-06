# BC5 exp 0451 (tags fw451, wj451): u29i's host part, bc5LleAgc.cpp after mkwi451h.py.
# usage: python3 -I mkwj451h.py <src/libs/bc5LleAgc.cpp after mkwi451h.py> <out>
# Why (u29h): the title's render thread was blocked on a recursive mutex owned by bc5-chainwd, which slept in the
# kernel (dma_fence_wait_any_timeout) while holding it: most likely a chain slot's flush_mu, held by chain_submit
# through submit_now (the device lock, the mapping sync, the kernel's VA and CS calls). On the PS5 a submit never
# blocks the title on GPU progress.
# fw451, BC5_0451_NOLOCK_WAIT=1 (a fix; both builds; off unless "1"): the title's own end-of-call flushes of its held
#   chain (why 0, the call's end; why 10, the hold bound at chain_end) take the slot's flush_mu with a try-lock. When
#   another thread holds it (the watchdog or a foreign flush submitting the slot's earlier chain), the segments stay
#   in the open chain, in order, the watchdog is woken, and the call returns at once; the watchdog sends them when it
#   is free (the chain is due by its hold bound). Every other flush (a wait, a drain, a ring change, ...) takes the
#   lock as before: those come before a wait of the title's own on what the chain carries.
# wj451 (catchers, normal only, with BC5_0451_LOOP_WHY=1):
#   - at the fire, first: every thread's comm, state and wchan, then eu-stack of every thread (user stacks, the host's
#     symbols), started in the background so the quick dump is not delayed: faults/wj451-<time>-<pid>-stacks.txt;
#   - the lock holders at the fire (glibc's owner words): g_chains_mu, g_dev_mutex, each ring's su436 mutex, and
#     each chain slot's mu and flush_mu (holder, recorded holder and why, last waiter and why, f16 phase, open chain);
#   - the quick dump is read even when its spawner gave up at 4 s (u29h: rc -2 but the file was written): up to 8 s
#     more for the CP registers to be in it;
#   - the sampler reads the stack from the sampling thread (the handler's read failed in u29h), and names the owner
#     of a glibc mutex the sampled thread waits on (its comm, state and wchan).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# ---- fw451: the fix
sub("static void chain_submit(ChainSlot& s, int why, bool foreign) {\n",
    "static void chainwd_wake(); // exp 0451 (tag fw451): below\n"
    "static bool fw451_on() { // exp 0451 (tag fw451): BC5_0451_NOLOCK_WAIT, off unless \"1\"\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_NOLOCK_WAIT\");\n"
    "\t\tconst bool  v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tif (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag fw451): BC5_0451_NOLOCK_WAIT=1 (the title's end-of-call flush never waits for another thread's submit of its chain slot)\\n\");\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "static std::atomic<uint64_t> g_fw451_skips {0}; // exp 0451 (tag fw451)\n"
    "static void chain_submit(ChainSlot& s, int why, bool foreign) {\n")
sub("\tstd::lock_guard order(s.flush_mu);\n",
    "\tstd::unique_lock<std::recursive_mutex> order(s.flush_mu, std::defer_lock); // exp 0451 (tag fw451)\n"
    "\tif (!foreign && (why == 0 || why == 10) && fw451_on()) {\n"
    "\t\tif (!order.try_lock()) { // another thread submits this slot's earlier chain: ours stays open, in order\n"
    "\t\t\tconst uint64_t k = ++g_fw451_skips;\n"
    "#ifndef BC5_LEAN\n"
    "\t\t\tif (k <= 8 || (k & (k - 1)) == 0) std::fprintf(stderr, \"[bc5] exp 0451 (tag fw451): an end-of-call flush (why %d) left its chain open: the slot's flush lock is held by tid %d (%\" PRIu64 \" so far)\\n\", why, fw451_owner(s.flush_mu), k);\n"
    "#else\n"
    "\t\t\t(void)k;\n"
    "#endif\n"
    "\t\t\tchainwd_wake();\n"
    "\t\t\treturn;\n"
    "\t\t}\n"
    "\t} else {\n"
    "\t\torder.lock();\n"
    "\t}\n")

# fw451_owner: a small reader of the flush lock's holder for fw451's line (mo451_owner_of is defined later)
sub("static std::atomic<uint64_t> g_fw451_skips {0}; // exp 0451 (tag fw451)\n",
    "static std::atomic<uint64_t> g_fw451_skips {0}; // exp 0451 (tag fw451)\n"
    "#ifndef BC5_LEAN\n"
    "static int fw451_owner(std::recursive_mutex& m) { return m.native_handle()->__data.__owner; } // glibc's holder word, read unlocked\n"
    "#endif\n")
sub("#include <signal.h>       // exp 0439 (tag xw439): SIGRTMIN+7\n",
    "#include <signal.h>       // exp 0439 (tag xw439): SIGRTMIN+7\n"
    "#include <spawn.h>        // exp 0451 (tag wj451): the stack dump's shell\n"
    "#include <sys/wait.h>     // exp 0451 (tag wj451)\n")

# ---- wj451: the catchers at the fire
WJ = r"""// exp 0451 (tag wj451): at the fire, the lock holders and every thread's stack (see mkwj451h.py)
static bool wj451_on() {
	const char* e = std::getenv("BC5_0451_LOOP_WHY");
	return e != nullptr && e[0] == '1' && e[1] == 0;
}
static std::string wj451_stem(const char* home) {
	char              ts[32];
	const std::time_t tt = std::time(nullptr);
	std::tm           tmv {};
	localtime_r(&tt, &tmv);
	std::strftime(ts, sizeof ts, "%Y%m%d-%H%M%S", &tmv);
	return std::string(home) + "/bc5-data/captures/faults/wj451-" + ts + "-" + std::to_string(getpid());
}
static int wj451_ring_owner(int r); // after the su436 ring mutexes: -2 past the last
static void wj451_at_fire(const char* home) {
	if (!wj451_on()) return;
	const std::string stem = wj451_stem(home), pid = std::to_string(getpid());
	{ // every thread first (states before eu-stack stops them), then the user stacks; in the background
		const std::string f   = stem + "-stacks.txt";
		const std::string cmd = "{ echo '=== threads (exp 0451, tag wj451)'; for t in /proc/" + pid + "/task/*; do echo \"== tid ${t##*/} $(cat $t/comm) $(grep '^State' $t/status) wchan $(cat $t/wchan)\"; done; "
		                        "echo '=== user stacks'; /usr/bin/timeout 10 /usr/bin/eu-stack -p " + pid + "; } > " + f + " 2>&1";
		pid_t       child = 0;
		const char* argv[] = {"/bin/sh", "-c", cmd.c_str(), nullptr};
		if (posix_spawn(&child, "/bin/sh", nullptr, nullptr, const_cast<char* const*>(argv), ::environ) == 0) {
			std::thread([child] { int st = 0; waitpid(child, &st, 0); }).detach();
			std::fprintf(stderr, "[bc5] exp 0451 (tag wj451): every thread's state and stack to %s (in the background)\n", f.c_str());
		} else {
			std::fprintf(stderr, "[bc5] exp 0451 (tag wj451): the stack dump could not be started\n");
		}
	}
	const std::string path = stem + "-locks.txt";
	FILE*             f    = std::fopen(path.c_str(), "w");
	if (f == nullptr) return;
	const uint64_t now = SoftCp::now_ns();
	auto           ms  = [&](uint64_t x) { return x == 0 || x > now ? -1.0 : static_cast<double>(now - x) / 1e6; };
	std::vector<ChainSlot*> sl;
	bool                    sl_locked = false;
	{
		std::unique_lock lk(g_chains_mu, std::try_to_lock);
		sl_locked = lk.owns_lock();
		sl        = g_chains;
	}
	std::fprintf(f, "lock holders at the fire (glibc's owner words, read unlocked): g_chains_mu tid %d%s, g_dev_mutex tid %d, g_pl_mu tid %d; su436 ring mutexes:", mo451_owner_of(g_chains_mu),
	             sl_locked ? "" : " (the slot list read without it)", mo451_owner_of(g_dev_mutex), mo451_owner_of(g_pl_mu));
	for (int r = 0; wj451_ring_owner(r) != -2; r++) std::fprintf(f, " %d", wj451_ring_owner(r));
	std::fprintf(f, "\nfw451 skips so far: %" PRIu64 "; %zu chain slots\n", g_fw451_skips.load(), sl.size());
	for (ChainSlot* s: sl)
		std::fprintf(f,
		             "slot of tid %d: mu held by %d; flush_mu held by %d (count %u; recorded holder %d for %.1f ms, why %d, depth %d); last waiter %d for %.1f ms (why %d); f16 phase %d; in_submit %d cross %d; "
		             "holds %zu; open chain %zu segments %zu dwords, open %.1f ms; paf448 flight %u\n",
		             static_cast<int>(s->xw_tid), mo451_owner_of(s->mu), mo451_owner_of(s->flush_mu), s->flush_mu.native_handle()->__data.__count, static_cast<int>(s->mo451_owner.load()),
		             ms(s->mo451_t.load()), s->mo451_why.load(), s->mo451_depth, static_cast<int>(s->mo451_waiter.load()), ms(s->mo451_wt.load()), s->mo451_wwhy.load(), s->f16_phase.load(),
		             s->in_submit ? 1 : 0, s->cross ? 1 : 0, s->hold.size(), s->c.segs.size(), s->c.buf.size(), ms(s->open_ns), s->paf448_flight);
	std::fprintf(f, "(why: 0 end, 1 wait, 2 ring/class, 3 cond-past-end, 4 size, 5 drain, 6 acb head, 7 other, 8 observe, 9 hold (watchdog), 10 hold (owner); f16 phase: 0 idle, 1 before the device lock (back-pressure), 2 asking for g_dev_mutex, 3 holding it, 4 draining the GPU)\n");
	std::fclose(f);
	std::fprintf(stderr, "[bc5] exp 0451 (tag wj451): the lock holders at the fire: %s\n", path.c_str());
	std::fflush(stderr);
}
// the quick dump even when its spawner gave up: up to 8 s more for the CP registers to be in the file
static std::string wj451_quick(const std::string& q, int rc) {
	if (rc >= 0 || !wj451_on()) return rc < 0 ? std::string() : q;
	const double t0 = timing_now();
	while (timing_now() - t0 < 8.0) {
		if (FILE* f = std::fopen(q.c_str(), "r")) {
			char line[512];
			bool have = false;
			while (std::fgets(line, sizeof line, f) != nullptr)
				if (std::strstr(line, "mmCP_IB1_BUFSZ") != nullptr) have = true;
			std::fclose(f);
			if (have) {
				std::this_thread::sleep_for(std::chrono::milliseconds(300));
				std::fprintf(stderr, "[bc5] exp 0451 (tag wj451): the quick dump has the CP registers %.1f s after its spawner gave up: read\n", timing_now() - t0);
				return q;
			}
		}
		std::this_thread::sleep_for(std::chrono::milliseconds(100));
	}
	std::fprintf(stderr, "[bc5] exp 0451 (tag wj451): the quick dump has no CP registers 8 s after its spawner gave up\n");
	return std::string();
}
static void wi451_record() {
"""
sub("static void wi451_record() {\n", WJ)
sub("\tif (home == nullptr) return;\n\tconst std::string q   = std::string(home) + \"/bc5-data/captures/faults/quick-wh451-\"",
    "\tif (home == nullptr) return;\n\twj451_at_fire(home); // exp 0451 (tag wj451): first\n\tconst std::string q   = std::string(home) + \"/bc5-data/captures/faults/quick-wh451-\"")
sub("\twg451_at_record(rc < 0 ? std::string() : q);\n\twi451_record();",
    "\twg451_at_record(wj451_quick(q, rc)); // exp 0451 (tag wj451)\n\twi451_record();")

# ---- the sampler: the stack from the sampling thread; a glibc mutex's owner
sub("\tg_smp[i].nstk = static_cast<long>(syscall(SYS_process_vm_readv, getpid(), &lo, 1, &re, 1, 0));\n",
    "\t(void)lo, (void)re;\n\tg_smp[i].nstk = 0; // exp 0451 (tag wj451): read by the sampling thread (the handler's read failed in u29h)\n")
sub("\t\tg_want.store(-1);\n\t\tconst Smp& s = g_smp[i];\n",
    "\t\tg_want.store(-1);\n"
    "\t\t{ // exp 0451 (tag wj451): the stack, read here; the thread is back in its wait\n"
    "\t\t\tSmp&           w  = g_smp[i];\n"
    "\t\t\tconst uint64_t sp = w.g[REG_RSP];\n"
    "\t\t\tsize_t         n  = sizeof w.stk;\n"
    "\t\t\tw.nstk           = -1;\n"
    "\t\t\tfor (int tries = 0; tries < 2 && w.nstk < 0; tries++) {\n"
    "\t\t\t\tstruct iovec lo2 {w.stk, n}, re2 {reinterpret_cast<void*>(sp), n};\n"
    "\t\t\t\tw.nstk = static_cast<long>(syscall(SYS_process_vm_readv, getpid(), &lo2, 1, &re2, 1, 0));\n"
    "\t\t\t\tif (w.nstk < 0) w.nstk = -errno, n = 4096 - (sp & 0xfffu); // then only to the page's end\n"
    "\t\t\t}\n"
    "\t\t}\n"
    "\t\tconst Smp& s = g_smp[i];\n")
sub("\t\tif (s.nstk <= 0) std::fprintf(f, \"  (stack not read: %ld)\\n\", s.nstk);\n",
    "\t\tif (s.nstk <= 0) std::fprintf(f, \"  (stack not read: %ld)\\n\", s.nstk);\n"
    "\t\tif (i == 0 && s.g[REG_RAX] == 202) { // exp 0451 (tag wj451): in futex(): the word at rdi as a glibc mutex\n"
    "\t\t\tint32_t mw[5] = {};\n"
    "\t\t\tif (rdm(s.g[REG_RDI], mw, sizeof mw)) {\n"
    "\t\t\t\tchar oc[32] = \"?\", ow[96] = \"?\", os[64] = \"?\";\n"
    "\t\t\t\tchar pp[64];\n"
    "\t\t\t\tstd::snprintf(pp, sizeof pp, \"/proc/self/task/%d/comm\", mw[2]);\n"
    "\t\t\t\tif (FILE* c = std::fopen(pp, \"r\")) { if (std::fgets(oc, sizeof oc, c) != nullptr) oc[std::strcspn(oc, \"\\n\")] = 0; std::fclose(c); }\n"
    "\t\t\t\tstd::snprintf(pp, sizeof pp, \"/proc/self/task/%d/wchan\", mw[2]);\n"
    "\t\t\t\tif (FILE* c = std::fopen(pp, \"r\")) { if (std::fgets(ow, sizeof ow, c) == nullptr) std::snprintf(ow, sizeof ow, \"?\"); std::fclose(c); }\n"
    "\t\t\t\tstd::snprintf(pp, sizeof pp, \"/proc/self/task/%d/status\", mw[2]);\n"
    "\t\t\t\tif (FILE* c = std::fopen(pp, \"r\")) { char ln[128]; while (std::fgets(ln, sizeof ln, c) != nullptr) if (std::strncmp(ln, \"State:\", 6) == 0) { std::snprintf(os, sizeof os, \"%s\", ln + 7); os[std::strcspn(os, \"\\n\")] = 0; } std::fclose(c); }\n"
    "\t\t\t\tstd::fprintf(f, \"  futex word 0x%llx as a glibc mutex: lock %d, count %d, owner tid %d (%s, state %s, wchan %s), nusers %d, kind %d\\n\", static_cast<unsigned long long>(s.g[REG_RDI]), mw[0], mw[1], mw[2], oc, os,\n"
    "\t\t\t\t             ow, mw[3], mw[4]);\n"
    "\t\t\t}\n"
    "\t\t}\n")

# the su436 ring mutexes are defined after the fire code: their reader goes after them
sub("static std::atomic<uint64_t> g_su436_calls {0};",
    "#ifndef BC5_LEAN\n"
    "static int wj451_ring_owner(int r) { // exp 0451 (tag wj451)\n"
    "\treturn r < 0 || r > bc5::direct::kComputeRings ? -2 : g_su436_ring_mu[r].native_handle()->__data.__owner;\n"
    "}\n"
    "#endif\n"
    "static std::atomic<uint64_t> g_su436_calls {0};")
open(out, "wb").write(t.encode("utf-8"))
print("wj451h: fw451 (the title's end-of-call flush never waits for another thread's submit of its slot); at the fire: locks, stacks, the late quick dump; the sampler's stack and mutex owner")
