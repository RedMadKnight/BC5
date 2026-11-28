#!/usr/bin/env python3
# BC5 exp 0439 (tag qk439, 11-26 evening after PQ7, the top session's three changes): normal build only, with sh439
# (BC5_0439_SH=<dir>); no new switch.
#   Why: PQ7's helper call from the watchdog's record (std::system) did not reach sudo until 17 ms after the kernel's
#   ring reset, 9.2 s later (host journal: sudo's PAM line 17:32:28.169, the reset 17:32:28.15). The leading reading
#   (TODO(verify) against the driver source): the spawned child's exec closes the emulator's close-on-exec DRM files,
#   and amdgpu's flush on that close waits for every scheduler entity of the file to empty, without a bound for a
#   process that is not exiting; with both of the GFX ring's hardware slots taken, a further GFX job stays in its entity
#   until the reset. QP2's stall (one compute job, the GFX ring free) did not show it.
#   (a) the spawner: at the first submit (a healthy GPU), one /bin/sh is started with posix_spawn, every file above 2
#       closed (posix_spawn_file_actions_addclosefrom_np), reading one command per line from a pipe and answering
#       "rc N". At a stall the emulator only writes a line and reads the answer with a poll bound: no fork, no exec, no
#       DRM file closed by the emulator's side. A command that overruns is left running; a later call skips while it is
#       pending.
#   (b) the quick dump at EVERY stall, in the watchdog's record before any release: sudo -n /usr/local/bin/bc5-gpu-hang-
#       quick (v1 0.2-0.25 s, no wave halt; v2 adds extra names and vm-decode walks) into <dir>/quick-<k>.txt, bound 4 s; up to 300 of its lines copied into direct.log as
#       "sh439 quick <k>:"; CP_IB1/IB2 base classed (sh439_class) and, when CPU-readable, their first 16 dwords.
#   (c) the wave dump (bc5-gpu-hang-dump) only at stall BC5_0439_SH_DUMP_AT (now default 0, none), through the
#       spawner, bound 8 s; std::system stays only for runs without BC5_0439_SH.
# Usage: python3 mkqk439.py <d2/new>   (after mksh439.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag qk439)' not in s and '(tag sh439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


# includes and environ at file scope
rep('#include <dlfcn.h>        // exp 0439 (tag xw439): dladdr for the record\'s frames\n',
    '#include <dlfcn.h>        // exp 0439 (tag xw439): dladdr for the record\'s frames\n#include <spawn.h> // exp 0439 (tag qk439)\n#include <poll.h>\n#include <fcntl.h>\n#include <sys/wait.h>\n'
    'extern char** environ; // exp 0439 (tag qk439): the spawner\'s environment\n'
    'extern "C" unsigned long long bc5_va439_plain_busy(); // exp 0439 (tag va439s): backend counters\n'
    'extern "C" unsigned long long bc5_va439_scratch_replace();\n'
    'extern "C" unsigned long long bc5_va439_plain_other();\n'
    'extern "C" unsigned long long bc5_va439_prt_cvt();\n'
    'extern "C" unsigned long long bc5_va439_map_cvt();\n'
    'extern "C" unsigned long long bc5_va439_einval();\n'
    'extern "C" unsigned long long bc5_va439_log_lines();\n'
    'extern "C" unsigned long long bc5_va439_log_sync_us();\n'
    'extern "C" void bc5_va439_mark(const char *what, double emu_s); // tag va439l: a marker line in the VA log\n')

HELP = r'''// exp 0439 (tag qk439): the spawner and the quick dump; see mkqk439.py
static std::mutex  g_qk_mu;
static pid_t       g_qk_pid = -1;
static int         g_qk_w = -1, g_qk_r = -1, g_qk_pending = 0;
static std::string g_qk_buf;
static void qk439_start() {
	if (sh439_dir() == nullptr) return;
	static std::once_flag once;
	std::call_once(once, [] {
		int a[2], b[2];
		if (pipe2(a, O_CLOEXEC) != 0) return;
		if (pipe2(b, O_CLOEXEC) != 0) {
			close(a[0]);
			close(a[1]);
			return;
		}
		posix_spawn_file_actions_t fa;
		posix_spawn_file_actions_init(&fa);
		posix_spawn_file_actions_adddup2(&fa, a[0], 0);
		posix_spawn_file_actions_adddup2(&fa, b[1], 1);
		posix_spawn_file_actions_addopen(&fa, 2, "/dev/null", O_WRONLY, 0);
		posix_spawn_file_actions_addclosefrom_np(&fa, 3);
		static char sc[] = "while IFS= read -r c; do sh -c \"$c\" < /dev/null > /dev/null 2>&1; echo \"rc $?\"; done";
		static char a0[] = "sh", a1[] = "-c";
		char*       argv[] = {a0, a1, sc, nullptr};
		const double t0 = timing_now();
		pid_t        pid = -1;
		const int    rc  = posix_spawn(&pid, "/bin/sh", &fa, nullptr, argv, environ);
		posix_spawn_file_actions_destroy(&fa);
		close(a[0]);
		close(b[1]);
		if (rc != 0) {
			close(a[1]);
			close(b[0]);
			journal("qk439: the spawner did not start (posix_spawn %d)\n", rc);
			return;
		}
		g_qk_pid = pid;
		g_qk_w   = a[1];
		g_qk_r   = b[0];
		journal("qk439: the spawner pid %d started at %.3f s in %.3f s (every file above 2 closed in it; at a stall the emulator only writes a line)\n", static_cast<int>(pid), t0, timing_now() - t0);
	});
}
static constexpr int kQkTimeout = -1000000;
// one "rc N" line from the spawner within ms (0: only what is there now)
static int qk439_line(int ms) {
	const double t_end = timing_now() + ms / 1000.0;
	for (;;) {
		const size_t nl = g_qk_buf.find('\n');
		if (nl != std::string::npos) {
			const std::string l = g_qk_buf.substr(0, nl);
			g_qk_buf.erase(0, nl + 1);
			return l.rfind("rc ", 0) == 0 ? std::atoi(l.c_str() + 3) : -5;
		}
		const double left = t_end - timing_now();
		if (ms > 0 && left <= 0) return kQkTimeout;
		struct pollfd p {g_qk_r, POLLIN, 0};
		const int pr = poll(&p, 1, ms == 0 ? 0 : std::max(1, static_cast<int>(left * 1000.0)));
		if (pr < 0 && errno == EINTR) continue;
		if (pr == 0 && ms == 0) return kQkTimeout;
		if (pr <= 0) continue;
		char          b[256];
		const ssize_t n = read(g_qk_r, b, sizeof b);
		if (n <= 0) return -6;
		g_qk_buf.append(b, static_cast<size_t>(n));
	}
}
// run one shell command line through the spawner; its exit status, or a negative code
static int qk439_run(const char* cmd, double limit_s) {
	std::lock_guard lk(g_qk_mu);
	if (g_qk_pid <= 0) return -3;
	int st = 0;
	if (waitpid(g_qk_pid, &st, WNOHANG) != 0) {
		journal("qk439: the spawner is gone\n");
		g_qk_pid = -1;
		return -4;
	}
	while (g_qk_pending > 0 && qk439_line(0) != kQkTimeout) g_qk_pending--;
	if (g_qk_pending > 0) {
		journal("qk439: the spawner still runs an earlier command (%d pending): skipped\n", g_qk_pending);
		return -7;
	}
	const std::string line = std::string(cmd) + "\n";
	if (line.find('\n') != line.size() - 1) return -8;
	if (write(g_qk_w, line.data(), line.size()) != static_cast<ssize_t>(line.size())) return -9;
	g_qk_pending++;
	const int r = qk439_line(std::max(1, static_cast<int>(limit_s * 1000.0)));
	if (r == kQkTimeout) {
		journal("qk439: no answer in %.1f s: the command is left running\n", limit_s);
		return -2;
	}
	g_qk_pending--;
	return r;
}
// (b) the quick dump at a stall
static void qk439_quick(int stall) {
	const char* dir = sh439_dir();
	if (dir == nullptr) return;
	const std::string out = std::string(dir) + "/quick-" + std::to_string(stall) + ".txt";
	char              cmd[1024];
	std::snprintf(cmd, sizeof cmd, "sudo -n /usr/local/bin/bc5-gpu-hang-quick > %s 2>&1", out.c_str());
	const double t0 = timing_now();
	const int    rc = qk439_run(cmd, 4.0); // v2 of the helper (extra names, vm-decode walks) can take longer than v1
	journal("sh439 quick %d: rc %d in %.3f s, called at %.3f s, file %s\n", stall, rc, timing_now() - t0, t0, out.c_str());
	journal("va439: at stall %d: %llu plain UNMAPs/CLEARs issued while a job was in flight (0 in a clean run), %llu scratch slot grows as one REPLACE, %llu arena unmaps (ring state unknown); mode 4: %llu MAPs as REPLACE, %llu UNMAP/CLEARs as PRT REPLACE, %llu VA ops -EINVAL; VA log %llu lines, %llu us in fsync\n", stall, bc5_va439_plain_busy(), bc5_va439_scratch_replace(), bc5_va439_plain_other(), bc5_va439_map_cvt(), bc5_va439_prt_cvt(), bc5_va439_einval(), bc5_va439_log_lines(), bc5_va439_log_sync_us()); // tag va439s/va439p/va439l
	{ // tag va439l: a marker in the VA log at every watchdog record
		char mb[64];
		std::snprintf(mb, sizeof mb, "watchdog record stall %d", stall);
		bc5_va439_mark(mb, t0);
	}
	FILE* f = std::fopen(out.c_str(), "r");
	if (f == nullptr) return;
	char     line[512];
	int      n     = 0;
	uint64_t ib[4] = {0, 0, 0, 0}; // IB1 lo, hi, IB2 lo, hi
	while (std::fgets(line, sizeof line, f) != nullptr && n < 300) {
		line[std::strcspn(line, "\r\n")] = 0;
		if (line[0] == 0) continue;
		journal("sh439 quick %d: %s\n", stall, line);
		n++;
		const char* e = std::strstr(line, " => ");
		if (e == nullptr) continue;
		const uint64_t v = std::strtoull(e + 4, nullptr, 16);
		if (std::strstr(line, "mmCP_IB1_BASE_LO ") != nullptr) ib[0] = v;
		if (std::strstr(line, "mmCP_IB1_BASE_HI ") != nullptr) ib[1] = v;
		if (std::strstr(line, "mmCP_IB2_BASE_LO ") != nullptr) ib[2] = v;
		if (std::strstr(line, "mmCP_IB2_BASE_HI ") != nullptr) ib[3] = v;
	}
	std::fclose(f);
	for (int i = 0; i < 2; i++) {
		const uint64_t a = ib[2 * i] | ((ib[2 * i + 1] & 0xffffu) << 32u);
		if (a == 0) continue;
		uint32_t w[16];
		if (sh439_read(a & ~3ull, w, sizeof w))
			journal("sh439 quick %d: CP_IB%d_BASE 0x%" PRIx64 " (%s): %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x %08x\n", stall, i + 1, a, sh439_class(a), w[0], w[1], w[2], w[3], w[4], w[5], w[6], w[7], w[8],
			        w[9], w[10], w[11], w[12], w[13], w[14], w[15]);
		else
			journal("sh439 quick %d: CP_IB%d_BASE 0x%" PRIx64 " (%s)\n", stall, i + 1, a, sh439_class(a));
	}
}
'''
rep("static void umr_on_timeout(); // exp 0439 (tag sh439): the helper's call, defined below\n",
    HELP + "static void umr_on_timeout(); // exp 0439 (tag sh439): the helper's call, defined below\n")

# (b)+(c) the record: quick at every stall, the waves only at BC5_0439_SH_DUMP_AT (default 0: none)
rep('''	static const int at = [] { const char* e = std::getenv("BC5_0439_SH_DUMP_AT"); return e != nullptr && *e != 0 ? std::atoi(e) : 1; }();
	static int stall = 0;
	if (++stall != at) { journal("sh439: stall %d (the helper fires at stall %d)\\n", stall, at); return; }
''', '''	static const int at = [] { const char* e = std::getenv("BC5_0439_SH_DUMP_AT"); return e != nullptr && *e != 0 ? std::atoi(e) : 0; }(); // exp 0439 (tag qk439): default 0, no wave dump
	static int stall = 0;
	++stall;
	qk439_quick(stall); // exp 0439 (tag qk439): every stall, before any release
	if (stall != at) { journal("sh439: stall %d: no wave dump (BC5_0439_SH_DUMP_AT %d)\\n", stall, at); return; }
''')

# (a) the spawner starts at the first submit
rep("\tif (sh439_dir() == nullptr || kind == nullptr) return;\n\t{\n",
    "\tif (sh439_dir() == nullptr || kind == nullptr) return;\n\tqk439_start(); // exp 0439 (tag qk439)\n"
    "\t{ // exp 0439 (tag va439l): a marker in the VA log every 10 s of emulator time\n"
    "\t\tstatic std::mutex mk_mu;\n"
    "\t\tstatic double     next_mark = 10.0;\n"
    "\t\tconst double      tn        = timing_now();\n"
    "\t\tstd::lock_guard   mk(mk_mu);\n"
    "\t\tif (tn >= next_mark) {\n"
    "\t\t\tbc5_va439_mark(\"every 10 s\", tn);\n"
    "\t\t\twhile (next_mark <= tn) next_mark += 10.0;\n"
    "\t\t}\n"
    "\t}\n"
    "\t{\n")

# (c) the wave dump through the spawner when sh439 is on
rep("\tconst int rc = std::system(cmd);\n\tconst double t_umr = timing_now() - t_umr0;\n",
    "#ifndef BC5_LEAN\n"
    "\tconst int rc = sh439_dir() != nullptr ? qk439_run(cmd, 8.0) : std::system(cmd); // exp 0439 (tag qk439): no exec from the emulator at a stall\n"
    "#else\n"
    "\tconst int rc = std::system(cmd);\n"
    "#endif\n"
    "\tconst double t_umr = timing_now() - t_umr0;\n")

if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkqk439: patched', U)
