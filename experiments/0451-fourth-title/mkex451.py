# BC5 exp 0451 (tag ex451): what stood behind an AMM early-access exit (normal only, off unless BC5_0451_EXIT_CATCH=1).
# usage: python3 -I mkex451.py <src/libs/libAmpr.cpp after mkap451.py, mkam451.py, mkcw451.py and mkp451.py> <out>
# The hook in kernel/memory.cpp is mkex451m.py (the same build needs both).
# The top's order of 2026-12-05 (with the GO for build u9), two catchers at the AMM early-access exit
# (KernelHandleReservedRangeAccessViolation: "AMM virtual-memory unmap is unsupported"):
#  1. What the faulting thread last waited on through libAmpr before it touched the range. BC5's libAmpr has two
#     waits a title can call: sceKernelAprWaitCommandBuffer and sceAmprAmmWaitCommandBufferCompletion (both through
#     CompleteSubmission). It has no counter or label read a title can call: counters and labels are read only by
#     buffers. A title that polls its result buffer or a label in its own memory is not seen here; for that the
#     catcher logs, for each submit that maps the address, when BC5 set its completion and what its result buffer
#     holds now. So the line tells: the thread waited on the buffer that maps the address, and BC5 had (or had not)
#     completed it; or it waited on something else, or on nothing.
#  2. The submit order: every APR/AMM submit gets a global sequence number (seq). At the exit the catcher logs the
#     seq of each queued buffer that maps the address, the command it is held at, and, for a held counter wait, the
#     seq of every queued buffer that writes that counter, with "earlier" or "later" in submit order. Under p451
#     (one queue in submit order) a writer that comes later can never run before the held buffer.
# Also logged: the last submits that map the address (seq, thread, completion) and the last map or unmap commands
# that ran over it (kind, thread, time), from two rings of 2048 entries each.
# Cost when off: one static bool per submit, map command and wait. Lean: nothing (#ifndef BC5_LEAN), except the
# wait helper Ex451Complete, which in lean is CompleteSubmission itself.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# 1. AprShared: the switch, the per-thread wait record, the submit sequence and the two rings
sub("""static uint32_t AllocateSubmissionId(uint64_t command_buffer, uint64_t result) {""", """#ifndef BC5_LEAN // exp 0451 (tag ex451): BC5_0451_EXIT_CATCH=1, see mkex451.py
static bool Ex451On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_EXIT_CATCH");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): BC5_0451_EXIT_CATCH=1 (at an AMM early-access exit: the thread's last libAmpr wait, the submit order of the buffer that maps the address and of its counter's writers)\\n");
		return b;
	}();
	return v;
}
static uint64_t Ex451Now() {
	return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());
}
struct Ex451Wait {
	uint64_t t0   = 0; // entered
	uint64_t t1   = 0; // returned (0 while in the wait)
	uint32_t id   = 0;
	int      what = 0; // 1 sceKernelAprWaitCommandBuffer, 2 sceAmprAmmWaitCommandBufferCompletion
	int      rc   = 0; // 1 the submission had run, 2 no such submission (ESRCH)
};
struct Ex451Sub { // one map command of a submitted buffer
	uint64_t seq = 0, cb = 0, va = 0, size = 0, t = 0, t_done = 0, result_ptr = 0;
	uint32_t id = 0, kind = 0, n_maps = 0, n_reads = 0;
	bool     amm_only = false;
	char     thr[16]  = {};
};
struct Ex451Run { // one map command as it starts to run
	uint64_t va = 0, size = 0, t = 0;
	uint32_t kind = 0;
	char     thr[16] = {};
};
static thread_local Ex451Wait                t_ex451_wait;
static thread_local uint64_t                 t_ex451_sub_seq = 0, t_ex451_sub_t = 0, t_ex451_n_waits = 0;
static std::atomic<uint64_t>                 g_ex451_seq {0};
static std::mutex                            g_ex451_mu;
static std::map<uint64_t, uint64_t>          g_ex451_cb_seq;   // command buffer -> the seq of its latest submit
static std::map<uint32_t, uint64_t>          g_ex451_id_seq;   // submission id -> seq
static std::map<uint64_t, uint64_t>          g_ex451_seq_done; // seq -> when BC5 finished it
static std::array<Ex451Sub, 2048>            g_ex451_subs;
static std::array<Ex451Run, 2048>            g_ex451_runs;
static size_t                                g_ex451_subs_n = 0, g_ex451_runs_n = 0;
static bool Ex451Lock(std::unique_lock<std::mutex>& lk) { // a try-lock for at most 500 ms (the exit must not hang)
	for (int i = 0; i < 100; i++) {
		if (lk.try_lock()) return true;
		std::this_thread::sleep_for(std::chrono::milliseconds(5));
	}
	return false;
}
static void Ex451DoneCb(uint64_t cb) {
	if (!Ex451On()) return;
	std::lock_guard lk(g_ex451_mu);
	const auto      it = g_ex451_cb_seq.find(cb);
	if (it == g_ex451_cb_seq.end()) return;
	g_ex451_seq_done[it->second] = Ex451Now();
	while (g_ex451_seq_done.size() > 8192) g_ex451_seq_done.erase(g_ex451_seq_done.begin());
}
#endif
static uint32_t AllocateSubmissionId(uint64_t command_buffer, uint64_t result) {""")

sub("""static int WriteResult(void* result, int32_t execution_result = 0, uint32_t error_offset = 0) {""", """// exp 0451 (tag ex451): CompleteSubmission, with the calling thread's wait recorded (normal, BC5_0451_EXIT_CATCH=1)
static bool Ex451Complete(int what, uint32_t submission_id, SubmissionState* state) {
#ifndef BC5_LEAN
	if (Ex451On()) {
		t_ex451_wait = Ex451Wait {Ex451Now(), 0, submission_id, what, 0};
		t_ex451_n_waits++;
		const bool found = CompleteSubmission(submission_id, state);
		t_ex451_wait.t1  = Ex451Now();
		t_ex451_wait.rc  = found ? 1 : 2;
		return found;
	}
#endif
	return CompleteSubmission(submission_id, state);
}

static int WriteResult(void* result, int32_t execution_result = 0, uint32_t error_offset = 0) {""")

# 2. the two waits
sub("""	AprShared::SubmissionState state {};
	if (!AprShared::CompleteSubmission(submission_id, &state)) {
		return KernelSyscallResult(LibKernel::KERNEL_ERROR_ESRCH);""", """	AprShared::SubmissionState state {};
	if (!AprShared::Ex451Complete(1, submission_id, &state)) { // exp 0451 (tag ex451)
		return KernelSyscallResult(LibKernel::KERNEL_ERROR_ESRCH);""")
sub("""	AprShared::SubmissionState state {};
	if (!AprShared::CompleteSubmission(submission_id, &state)) {
		return LibKernel::KERNEL_ERROR_ESRCH;""", """	AprShared::SubmissionState state {};
	if (!AprShared::Ex451Complete(2, submission_id, &state)) { // exp 0451 (tag ex451)
		return LibKernel::KERNEL_ERROR_ESRCH;""")

# 3. the submit record and the run record (before ExecuteAmmMapCommand, which records each map as it starts)
sub("""static int ExecuteAmmMapCommand(const CommandBufferState::AmmMapCommand& command) {
	bc5::load_stat::Scope ls_scope""", """#ifndef BC5_LEAN // exp 0451 (tag ex451)
static void Ex451Submit(uint64_t cb, const CommandBufferState& state, uint32_t id, uint64_t result_ptr, bool amm_only) {
	if (!AprShared::Ex451On()) return;
	const uint64_t seq = ++AprShared::g_ex451_seq, now = AprShared::Ex451Now();
	AprShared::t_ex451_sub_seq = seq, AprShared::t_ex451_sub_t = now;
	char thr[16] = "?";
	pthread_getname_np(pthread_self(), thr, sizeof thr);
	std::lock_guard lk(AprShared::g_ex451_mu);
	AprShared::g_ex451_cb_seq[cb] = seq;
	if (AprShared::g_ex451_cb_seq.size() > 65536) AprShared::g_ex451_cb_seq.clear(), AprShared::g_ex451_cb_seq[cb] = seq;
	if (id != 0) {
		AprShared::g_ex451_id_seq[id] = seq;
		while (AprShared::g_ex451_id_seq.size() > 8192) AprShared::g_ex451_id_seq.erase(AprShared::g_ex451_id_seq.begin());
	}
	for (const auto& m: state.amm_map_commands) {
		if (m.record_offset >= state.write_offset) continue;
		auto& s = AprShared::g_ex451_subs[AprShared::g_ex451_subs_n++ % AprShared::g_ex451_subs.size()];
		s       = AprShared::Ex451Sub {seq, cb, m.va, m.size, now, 0, result_ptr, id, static_cast<uint32_t>(m.kind), static_cast<uint32_t>(state.amm_map_commands.size()),
                                 static_cast<uint32_t>(state.read_file_commands.size()), amm_only, {}};
		std::memcpy(s.thr, thr, sizeof thr);
	}
}
static void Ex451Ran(const CommandBufferState::AmmMapCommand& m) {
	if (!AprShared::Ex451On()) return;
	char thr[16] = "?";
	pthread_getname_np(pthread_self(), thr, sizeof thr);
	std::lock_guard lk(AprShared::g_ex451_mu);
	auto&           r = AprShared::g_ex451_runs[AprShared::g_ex451_runs_n++ % AprShared::g_ex451_runs.size()];
	r                 = AprShared::Ex451Run {m.va, m.size, AprShared::Ex451Now(), static_cast<uint32_t>(m.kind), {}};
	std::memcpy(r.thr, thr, sizeof thr);
}
#endif
static int ExecuteAmmMapCommand(const CommandBufferState::AmmMapCommand& command) {
#ifndef BC5_LEAN
	Ex451Ran(command); // exp 0451 (tag ex451)
#endif
	bc5::load_stat::Scope ls_scope""")

# 4. the submit hook
sub("""	const bool amm_only = !state.amm_map_commands.empty() && state.read_file_commands.empty();
	const size_t qi = AprQueueIndex(priority);
""", """	const bool amm_only = !state.amm_map_commands.empty() && state.read_file_commands.empty();
	const size_t qi = AprQueueIndex(priority);
#ifndef BC5_LEAN
	Ex451Submit(command_buffer, state, submission_id, result_ptr, amm_only); // exp 0451 (tag ex451)
#endif
""")

# 5. the completion marks: the workers' finish, p451's run on the submitter, the old run on the submitter
sub("""static void FinishAprSubmission(const ParkedAprBuffer& b, int32_t result, uint32_t offset) {
""", """static void FinishAprSubmission(const ParkedAprBuffer& b, int32_t result, uint32_t offset) {
#ifndef BC5_LEAN
	AprShared::Ex451DoneCb(b.command_buffer); // exp 0451 (tag ex451)
#endif
""")
sub("""		if (submission_id != 0) {
			AprShared::SetSubmissionResult(submission_id, *execution_result, *error_offset);
		}
		g_apr_queue_cv.notify_all(); // its maps or writes may meet a worker's wait""", """#ifndef BC5_LEAN
		AprShared::Ex451DoneCb(command_buffer); // exp 0451 (tag ex451)
#endif
		if (submission_id != 0) {
			AprShared::SetSubmissionResult(submission_id, *execution_result, *error_offset);
		}
		g_apr_queue_cv.notify_all(); // its maps or writes may meet a worker's wait""")
sub("""	if (state.bc5_journal && next >= ordered.size()) { // BC5 (experiment 0203)
		AprJournal("finish cb 0x%016" PRIx64 " sub %u = 0x%08x at 0x%x (on the submitting thread)\"""", """#ifndef BC5_LEAN
	if (next >= ordered.size()) AprShared::Ex451DoneCb(command_buffer); // exp 0451 (tag ex451)
#endif
	if (state.bc5_journal && next >= ordered.size()) { // BC5 (experiment 0203)
		AprJournal("finish cb 0x%016" PRIx64 " sub %u = 0x%08x at 0x%x (on the submitting thread)\"""")

# 6. the exit report (called from memory.cpp's KernelHandleReservedRangeAccessViolation, mkex451m.py)
sub("""#endif
static void StartAprWaitThread() {""", """// exp 0451 (tag ex451): the report at an AMM early-access exit, on the faulting thread (see mkex451.py)
static uint64_t Ex451SeqOf(uint64_t cb) {
	std::unique_lock lk(AprShared::g_ex451_mu, std::defer_lock);
	if (!AprShared::Ex451Lock(lk)) return 0;
	const auto it = AprShared::g_ex451_cb_seq.find(cb);
	return it == AprShared::g_ex451_cb_seq.end() ? 0 : it->second;
}
extern "C" void bc5_amm_exit0451(uint64_t vaddr) {
	if (!AprShared::Ex451On()) return;
	const uint64_t now = AprShared::Ex451Now();
	const auto     ms  = [now](uint64_t t) { return t == 0 || t > now ? -1.0 : static_cast<double>(now - t) / 1e6; };
	char           thr[16] = "?";
	pthread_getname_np(pthread_self(), thr, sizeof thr);
	const AprShared::Ex451Wait      w = AprShared::t_ex451_wait;
	uint64_t                        w_seq = 0, w_done = 0;
	bool                            w_maps = false, have = false;
	std::vector<AprShared::Ex451Sub> subs;
	std::vector<AprShared::Ex451Run> runs;
	{
		std::unique_lock lk(AprShared::g_ex451_mu, std::defer_lock);
		if (AprShared::Ex451Lock(lk)) {
			have = true;
			if (w.id != 0) {
				const auto it = AprShared::g_ex451_id_seq.find(w.id);
				if (it != AprShared::g_ex451_id_seq.end()) w_seq = it->second;
			}
			if (w_seq != 0) {
				const auto d = AprShared::g_ex451_seq_done.find(w_seq);
				if (d != AprShared::g_ex451_seq_done.end()) w_done = d->second;
			}
			for (auto s: AprShared::g_ex451_subs) {
				if (s.seq == 0 || vaddr < s.va || vaddr - s.va >= s.size) continue;
				const auto d = AprShared::g_ex451_seq_done.find(s.seq);
				s.t_done     = d == AprShared::g_ex451_seq_done.end() ? 0 : d->second;
				if (s.seq == w_seq) w_maps = true;
				subs.push_back(s);
			}
			for (const auto& r: AprShared::g_ex451_runs)
				if (r.t != 0 && vaddr >= r.va && vaddr - r.va < r.size) runs.push_back(r);
		}
	}
	std::sort(subs.begin(), subs.end(), [](const auto& a, const auto& b) { return a.seq > b.seq; });
	std::sort(runs.begin(), runs.end(), [](const auto& a, const auto& b) { return a.t > b.t; });
	std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): AMM early access at 0x%016" PRIx64 " on thread '%s'; submits so far %" PRIu64 "; this thread's last submit seq %" PRIu64 " %.1f ms ago%s\\n", vaddr, thr,
	             AprShared::g_ex451_seq.load(), AprShared::t_ex451_sub_seq, ms(AprShared::t_ex451_sub_t), have ? "" : " (the record's lock stayed busy)");
	if (w.what == 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): this thread never waited through libAmpr (sceKernelAprWaitCommandBuffer, sceAmprAmmWaitCommandBufferCompletion)\\n");
	else
		std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): this thread's last libAmpr wait (%" PRIu64 " so far): %s id %u = seq %" PRIu64 ", entered %.1f ms ago, %s; that buffer %s the address; BC5 finished it %s%.1f ms ago\\n",
		             AprShared::t_ex451_n_waits, w.what == 1 ? "sceKernelAprWaitCommandBuffer" : "sceAmprAmmWaitCommandBufferCompletion", w.id, w_seq, ms(w.t0),
		             w.rc == 0 ? "still in it" : (w.rc == 1 ? "returned (the submission had run)" : "returned ESRCH (no such submission)"), w_maps ? "maps" : "does not map",
		             w_done == 0 ? "(not recorded) " : "", ms(w_done));
	for (size_t i = 0; i < subs.size() && i < 4; i++) {
		const auto& s   = subs[i];
		uint64_t    res = ~0ull;
		if (s.result_ptr != 0 && !AprShared::ReadGuest(s.result_ptr, &res)) res = ~1ull;
		std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): submit seq %" PRIu64 " (buffer 0x%016" PRIx64 ", id %u, by '%s', %.1f ms ago) maps 0x%016" PRIx64 " +0x%" PRIx64 " (kind %u; %u maps, %u reads%s); BC5 finished it %s%.1f ms ago; result buffer 0x%" PRIx64 " holds 0x%016" PRIx64 "\\n",
		             s.seq, s.cb, s.id, s.thr, ms(s.t), s.va, s.size, s.kind, s.n_maps, s.n_reads, s.amm_only ? ", AMM-only" : "", s.t_done == 0 ? "(not yet) " : "", ms(s.t_done),
		             s.result_ptr, res);
	}
	if (subs.empty()) std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): no recorded submit maps the address (the last 2048 map commands)\\n");
	for (size_t i = 0; i < runs.size() && i < 4; i++)
		std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): a map command of kind %u over 0x%016" PRIx64 " +0x%" PRIx64 " started on '%s' %.1f ms ago\\n", runs[i].kind, runs[i].va, runs[i].size,
		             runs[i].thr, ms(runs[i].t));
	if (runs.empty()) std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): no map command over the address has run (the last 2048)\\n");
	std::unique_lock ql(g_apr_queue_mutex, std::defer_lock);
	bool             qlocked = false;
	for (int i = 0; i < 100 && !(qlocked = ql.try_lock()); i++) std::this_thread::sleep_for(std::chrono::milliseconds(5));
	if (!qlocked) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): the APR queue lock stayed busy for 500 ms: no queue view\\n");
		std::fflush(stderr);
		return;
	}
	size_t n_cov = 0;
	for (size_t q = 0; q < g_apr_parked.size(); q++) {
		for (size_t p = 0; p < g_apr_parked[q].size(); p++) {
			const auto& b   = g_apr_parked[q][p];
			bool        cov = false;
			for (const auto& m: b.state.amm_map_commands) cov = cov || (vaddr >= m.va && vaddr - m.va < m.size);
			if (!cov) continue;
			n_cov++;
			const uint64_t seq  = Ex451SeqOf(b.command_buffer);
			const unsigned kind = b.next < b.ordered.size() ? static_cast<unsigned>(b.ordered[b.next].kind) : 99u;
			std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): queued %zu:%zu seq %" PRIu64 " (buffer 0x%016" PRIx64 ") maps the address and is held at command %zu of %zu (kind %u)\\n", q, p, seq,
			             b.command_buffer, b.next, b.ordered.size(), kind);
			if (b.next >= b.ordered.size()) continue;
			const auto& e = b.ordered[b.next];
			if (e.kind == CommandKind::Bc5Counter && b.state.bc5_counter_commands[e.index].kind == 1) {
				const auto& c = b.state.bc5_counter_commands[e.index];
				std::fprintf(stderr, "[bc5] exp 0451 (tag ex451):   the held command is a counter wait: counter %u access %u compare %u reference 0x%" PRIx64 " mask 0x%" PRIx64 ", the counter reads 0x%" PRIx64 "\\n",
				             static_cast<unsigned>(c.counter), static_cast<unsigned>(c.access), static_cast<unsigned>(c.compare), c.value, c.mask, Bc5ReadCounter(c.counter, c.access));
				size_t n_w = 0;
				for (size_t q2 = 0; q2 < g_apr_parked.size(); q2++) {
					for (size_t p2 = 0; p2 < g_apr_parked[q2].size(); p2++) {
						const auto& b2 = g_apr_parked[q2][p2];
						for (size_t k = 0; k < b2.ordered.size(); k++) {
							const auto& e2 = b2.ordered[k];
							if (e2.kind != CommandKind::Bc5Counter) continue;
							const auto& cc = b2.state.bc5_counter_commands[e2.index];
							if (cc.kind != 0 || cc.counter != c.counter) continue;
							const uint64_t seq2 = Ex451SeqOf(b2.command_buffer);
							n_w++;
							std::fprintf(stderr, "[bc5] exp 0451 (tag ex451):   writer %zu:%zu seq %" PRIu64 " (buffer 0x%016" PRIx64 ") at command %zu of %zu, its write at %zu (%s, op %u value 0x%" PRIx64 "): %s in submit order\\n", q2, p2,
							             seq2, b2.command_buffer, b2.next, b2.ordered.size(), k, k >= b2.next ? "pending" : "already run", static_cast<unsigned>(cc.operation), cc.value,
							             seq2 == 0 || seq == 0 ? "unknown" : (seq2 < seq ? "EARLIER" : "LATER"));
							break;
						}
					}
				}
				if (n_w == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag ex451):   no queued buffer writes counter %u: its writer is not submitted yet (so LATER in submit order), or it already ran\\n", static_cast<unsigned>(c.counter));
			} else if (e.kind == CommandKind::WaitAddress) {
				const auto& wa = b.state.wait_address_commands[e.index];
				char        buf[1024];
				const size_t n = bc5_apr_writers0451(wa.address, buf, sizeof buf);
				std::fprintf(stderr, "[bc5] exp 0451 (tag ex451):   the held command is an address wait on 0x%016" PRIx64 " value 0x%" PRIx64 " op %u; queued writers %zu:%s\\n", wa.address, wa.value,
				             static_cast<unsigned>(wa.op), n, buf);
			}
		}
	}
	if (n_cov == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag ex451): no queued APR/AMM buffer maps the address\\n");
	std::fflush(stderr);
}
#endif
static void StartAprWaitThread() {""")
open(out, "wb").write(t.encode("utf-8"))
print("ex451: the AMM early-access exit's last wait and submit order (off unless BC5_0451_EXIT_CATCH=1)")
