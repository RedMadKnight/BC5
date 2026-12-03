#!/usr/bin/env python3
# bake 0448f (h): the normal build's fault record no longer freezes on a hung GPU (tag qk448). Two normal runs of the
# second title (zs-NW1-213517, zs-NW1-214150) left no record: the completion thread that writes it sat in D kernel_clone
# until the kernel's reset failed. fr412 started the hang helper with posix_spawnp and addclosefrom_np(3): the child
# closes its copy of the DRM fd before exec, the close runs amdgpu_flush, and that waits (killable, unbounded) for the
# context's scheduler entities to empty, which they never do while the GPU is hung; the parent waits for the vfork
# child's exec. Now exp 0439's spawner (qk439, a /bin/sh started once with every file above 2 closed) is started right
# after the device opens, when no job is queued, in every normal build (not only with BC5_0439_SH), and fr412 hands the
# helper to it (4 s limit) instead of spawning at the fault. Normal build only (lean has neither).
#   mkf7k.py <unit after mkf7j.py (5bdea7bc)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '5bdea7bc', 'not the unit after mkf7j.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('static bool pl448_escape(uint64_t held_ns);                             // exp 0448 (tag pl448e): a queue held 2 s is placed anyway\n',
    'static bool pl448_escape(uint64_t held_ns);                             // exp 0448 (tag pl448e): a queue held 2 s is placed anyway\n'
    '#ifndef BC5_LEAN\n'
    'static void qk439_start(); // exp 0448 (tag qk448): the spawner, started when the device opens\n'
    '#endif\n')
rep('''	g_dev = bc5::direct::Device::open(kRenderNode, oo);
	if (!g_dev) {
		LOGF_COLOR(Log::Color::Red, "[bc5-direct] device open failed; staying on the soft CP\\n");''', '''	g_dev = bc5::direct::Device::open(kRenderNode, oo);
#ifndef BC5_LEAN
	qk439_start(); // exp 0448 (tag qk448): no job is queued yet, so its child's close of the DRM fd waits for nothing
#endif
	if (!g_dev) {
		LOGF_COLOR(Log::Color::Red, "[bc5-direct] device open failed; staying on the soft CP\\n");''')
rep('''static void qk439_start() {
	if (sh439_dir() == nullptr) return;
	static std::once_flag once;''', '''static void qk439_start() { // exp 0448 (tag qk448): every normal build, not only with BC5_0439_SH
	static std::once_flag once;''')
rep('''		qk107_tmp = fb + "/quick-" + std::to_string(getpid()) + ".txt";
		posix_spawn_file_actions_t fa;
		posix_spawn_file_actions_init(&fa);
		posix_spawn_file_actions_addopen(&fa, 0, "/dev/null", O_RDONLY, 0);
		posix_spawn_file_actions_addopen(&fa, 1, qk107_tmp.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
		posix_spawn_file_actions_addopen(&fa, 2, "/dev/null", O_WRONLY, 0);
		posix_spawn_file_actions_addclosefrom_np(&fa, 3); // the PQ7 lesson: no DRM fd in the child
		static char a0[] = "sudo", a1[] = "-n", a2[] = "/usr/local/bin/bc5-gpu-hang-quick";
		char*       argv[] = {a0, a1, a2, nullptr};
		pid_t       pid    = -1;
		if (posix_spawnp(&pid, "sudo", &fa, nullptr, argv, environ) == 0) {
			const uint64_t t0 = SoftCp::now_ns();
			int            st = 0;
			while (waitpid(pid, &st, WNOHANG) == 0) {
				if (SoftCp::now_ns() - t0 > 4'000'000'000ull) {
					kill(pid, SIGKILL);
					waitpid(pid, &st, 0);
					break;
				}
				std::this_thread::sleep_for(std::chrono::milliseconds(20));
			}
		} else {
			qk107_tmp.clear();
		}
		posix_spawn_file_actions_destroy(&fa);
	}''', '''		qk107_tmp = fb + "/quick-" + std::to_string(getpid()) + ".txt";
		// exp 0448 (tag qk448): through the spawner started at the device's open; a child spawned now would close its
		// copy of the DRM fd before exec, and amdgpu_flush waits for the hung context's queues to empty
		const std::string cmd = "sudo -n /usr/local/bin/bc5-gpu-hang-quick > " + qk107_tmp + " 2>&1";
		if (qk439_run(cmd.c_str(), 4.0) < 0) qk107_tmp.clear();
	}''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7k: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
