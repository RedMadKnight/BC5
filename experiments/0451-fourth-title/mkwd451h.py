# BC5 exp 0451 (tag wd451): u29b's host part, bc5LleAgc.cpp after mkfx451h.py. Normal only (#ifndef BC5_LEAN).
# usage: python3 -I mkwd451h.py <src/libs/bc5LleAgc.cpp after mkfx451h.py> <out>
#   At load: every BC5_* and KYTY_BC5_* word of the emulator's environment on stderr (one line each), so that a run's
#     log answers "did the word reach the emulator" (u29a's open question).
#   bc5_wd451_crash(rip, av), called by the guest exception path (mkwd451l.py) before the process ends:
#     - ls451's dump (mkwd451p.py: bc5_ls451_dump_now): every guest thread's sync call in flight, its object, how long,
#       the waiters on it, its last signaller; the other host threads; the APR and AMM queues' heads;
#     - per BC5 ring: the newest completed job pl439 knows (id, kernel seq, kind, guest queue, age), then qm451's map
#       of the jobs in flight.
#     It runs always (no word): it costs nothing until a crash. Code addresses go to the private log only.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


WD = r"""#ifndef BC5_LEAN
// exp 0451 (tag wd451): u29b, see mkwd451h.py
extern "C" void bc5_ls451_dump_now(const char* why); // kernel/pthread.cpp (mkwd451p.py)
static const int g_wd451_env = [] {
	int           n = 0;
	for (char** e = ::environ; e != nullptr && *e != nullptr; ++e)
		if (std::strncmp(*e, "BC5_", 4) == 0 || std::strncmp(*e, "KYTY_BC5_", 9) == 0) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag wd451): env %s\n", *e);
			n++;
		}
	std::fprintf(stderr, "[bc5] exp 0451 (tag wd451): %d BC5 words in the environment at load\n", n);
	return n;
}();
extern "C" void bc5_wd451_crash(unsigned long long rip, unsigned long long av) {
	static std::atomic<bool> once {false};
	if (once.exchange(true)) return;
	std::fprintf(stderr, "[bc5] exp 0451 (tag wd451): the guest's exception (rip 0x%llx, address 0x%llx, host tid %d): the state before the exit\n", rip, av, static_cast<int>(syscall(SYS_gettid)));
	std::fflush(stderr);
	bc5_ls451_dump_now("the guest's exception (wd451)");
	const uint64_t now = SoftCp::now_ns();
	std::fprintf(stderr, "[bc5] exp 0451 (tag wd451): per BC5 ring, the newest completed job pl439 knows:\n");
	for (int r = -1; r < 16; r++) {
		const Pl439Job* b = nullptr;
		for (const Pl439Job& j: g_pl_jobs)
			if (j.id != 0 && j.done && j.ring == r && (b == nullptr || j.id > b->id)) b = &j;
		if (b != nullptr)
			std::fprintf(stderr, "[bc5] wd451   ring %d: #%llu kseq %llu %s queue %d, submitted %.3f s ago\n", r, static_cast<unsigned long long>(b->id), static_cast<unsigned long long>(b->kseq), b->kind, b->queue,
			             b->t_sub != 0 ? static_cast<double>(now - b->t_sub) / 1e9 : -1.0);
	}
	qm451_map(stderr);
	std::fprintf(stderr, "[bc5] exp 0451 (tag wd451): end of the crash dump\n");
	std::fflush(stderr);
}
#endif
"""
sub("static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n",
    WD + "static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n")
open(out, "wb").write(t.encode("utf-8"))
print("wd451h: BC5 words at load; the crash dump (threads, queues, rings)")
