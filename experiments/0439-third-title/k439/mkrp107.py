#!/usr/bin/env python3
# BC5 exp 0439 (tag rp107, 11-27, the top session's priv107 after exp 0443's linewb2): two changes, both builds.
# linewb2 (exp 0443, title-free, the ten-ring boot, ~/bc5-work/exp0443/lw2-20261127-1115/): a compute poller sees a TC_L2
# RELEASE_MEM at once in every arm; the CPU never sees it on a default mapping, with DST_SEL MEM and policy 0 neither;
# CACHE_POLICY 3 on the release makes the CPU see it (0.010 ms), so does a UC mapping. So rm439's DST word is probably a
# no-op for the GPU pollers, and heads.txt's "value now" (the CPU's read) is blind on default mappings.
#   1. BC5_0439_REL_POL=1 (default off, the test period): a data-writing RELEASE_MEM gets CACHE_POLICY 3 in dword 1 bits
#      26:25 (TODO(verify): the field's position, from the top session's reading of nvd.h/sid.h; to be cited from the box's
#      Mesa before the word's first run), in the root and in every piece, in the same pass as rm439 and independent of its
#      DST word, so the arms DST only, POL only, both and none exist in one binary. Normal: counted beside rm439's line.
#   2. The fault record's first act (fr412), before anything is released or ended, both builds: sudo -n
#      /usr/local/bin/bc5-gpu-hang-quick (v5: per compute HQD the IB base, IB_RPTR, IB_CONTROL, ACTIVE, VMID; GFX CP_IB1/IB2)
#      with stdout into the record as quick.txt (spawned with every fd above 2 closed: the PQ7 lesson; 4-s bound; skipped
#      silently when the helper is absent). heads.txt's label values are marked "(CPU view)". The decode of the hardware
#      positions into "root+N / piece K+N" follows once v5's output has been read (not in this build).
# Usage: python3 mkrp107.py <d2/new>   (after mkrm106.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag rp107)' not in s and '(tag rm439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


# 1. REL_POL beside rm439
rep('''		if (rm && maps_p != nullptr) {''', '''		static const bool pol = [] { // exp 0439 (tag rp107): BC5_0439_REL_POL=1, CACHE_POLICY 3 on data-writing RELEASE_MEMs
			const char* e = std::getenv("BC5_0439_REL_POL");
			const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
			std::fprintf(stderr, "[bc5] exp 0439 (tag rp107): BC5_0439_REL_POL=%d (data-writing RELEASE_MEMs CACHE_POLICY 3, root and pieces)\\n", v ? 1 : 0);
#endif
			return v;
		}();
		size_t kp = 0; // tag rp107
		if ((rm || pol) && maps_p != nullptr) {''')
rep('''			auto one = [](const uint32_t* cb, size_t n) {''', '''			auto one = [&kp](const uint32_t* cb, size_t n) {''')
rep('''						if (((d >> 29u) & 7u) != 0 && ((d >> 16u) & 3u) == 1u) { b[i + dc] = d & ~(3u << 16u); k++; }''',
    '''						if (rm && ((d >> 29u) & 7u) != 0 && ((d >> 16u) & 3u) == 1u) { b[i + dc] = d & ~(3u << 16u); k++; }
						if (pol && op == 0x49u && ((d >> 29u) & 7u) != 0 && ((b[i + 1] >> 25u) & 3u) != 3u) { b[i + 1] |= 3u << 25u; kp++; } // tag rp107''')
rep('''				std::fprintf(stderr, "[bc5] exp 0439 (tag rm439): at %.0f s: label releases given DST_SEL MEM so far: root %" PRIu64 ", pieces %" PRIu64 "\\n", timing_now(), n_root.load(), n_piece.load());''',
    '''				std::fprintf(stderr, "[bc5] exp 0439 (tag rm439): at %.0f s: label releases given DST_SEL MEM so far: root %" PRIu64 ", pieces %" PRIu64 "; CACHE_POLICY 3 (tag rp107) %" PRIu64 "\\n", timing_now(), n_root.load(), n_piece.load(), n_pol.load());''')
rep('''			static std::atomic<uint64_t> n_root {0}, n_piece {0}, t_last {0};''',
    '''			static std::atomic<uint64_t> n_root {0}, n_piece {0}, t_last {0}, n_pol {0};
			n_pol += kp; // tag rp107''')
# 2. the helper first in the fault record
rep('''[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {
''', '''[[noreturn]] static void fr412_record_and_exit(uint64_t fault, uint32_t status, bool timed_out, int rc) {
	// exp 0439 (tag rp107): the hang helper's quick dump before anything is released or ended (both builds)
	std::string qk107_tmp;
	if (access("/usr/local/bin/bc5-gpu-hang-quick", X_OK) == 0) {
		const char* h = std::getenv("HOME");
		const std::string fb = std::string(h != nullptr ? h : ".") + "/bc5-data/captures/faults";
		mkdir(fb.c_str(), 0700);
		qk107_tmp = fb + "/quick-" + std::to_string(getpid()) + ".txt";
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
	}
''')
rep('''	mkdir(base.c_str(), 0700);
	mkdir(dir.c_str(), 0700);
''', '''	mkdir(base.c_str(), 0700);
	mkdir(dir.c_str(), 0700);
	if (!qk107_tmp.empty()) std::rename(qk107_tmp.c_str(), (dir + "/quick.txt").c_str()); // exp 0439 (tag rp107)
''')
# heads.txt: the CPU's view, named
rep('''stands at a wait on 0x%" PRIx64 " fn %u ref 0x%" PRIx64 " mask 0x%" PRIx64 " value now 0x%" PRIx64 " (%s+%u, in %s)''',
    '''stands at a wait on 0x%" PRIx64 " fn %u ref 0x%" PRIx64 " mask 0x%" PRIx64 " value now (CPU view; blind to L2-held releases, tag rp107) 0x%" PRIx64 " (%s+%u, in %s)''')
for inc in ('#include <spawn.h>', '#include <sys/wait.h>'):
    if inc not in s:
        s = inc + ' // exp 0439 (tag rp107)\n' + s
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkrp107: patched', U)
