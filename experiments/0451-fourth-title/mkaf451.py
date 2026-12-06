# BC5 exp 0451 (tags af451, as451): u29j's libAmpr part, libAmpr.cpp after mkpq451.py.
# usage: python3 -I mkaf451.py <src/libs/libAmpr.cpp after mkpq451.py> <out>
#
# af451 (BC5_0451_AMM_FAIL=1, normal only): u29a and u29i ended in the title's own assert after a command-buffer
# recorder returned false. This catcher logs every record BC5 refuses:
#   - the reason (no buffer set, no room, record larger than the buffer, header or backing not valid);
#   - the call kind, the guest header (type, offset, count, size, data) and BC5's state;
#   - the records the buffer holds by kind, and what they would take at AnyPS5's sizes;
#   - where BC5 holds the same buffer address: queue, position, command reached, age.
# It also logs every EINVAL of the AMM recorders the title imports (MapAsPrt, AllocatePaForPrt, Unmap), and a Reset
# or SetBuffer of a buffer still queued in BC5. That reuse is harmless to BC5, which runs a copy taken at the
# submit, but it is logged.
# Measurements under the same word:
#   - per AMM command kind run: count, total and longest time;
#   - per AMM buffer: submit to start (queue wait) and start to done;
#   - a summary line every 10 s and at each refusal.
#
# as451 (BC5_0451_AMM_SIZES=anyps5, normal and lean; default BC5's sizes): the AMM records BC5 writes and its
# measure results take AnyPS5's sizes (AnyPS5 f145139, core/libs/prx/libkernel/Apr/include/AprCommandBuffer.hpp:
# AmmMapCommand 0x28, AmmUnmapCommand 0x18, AmmRemapCommand 0x28, AmmProtectCommand 0x28, via the sizeof() in
# core/libs/prx/libSceAmpr/Export.cpp's recorders and measures). Map and MapDirect 0x28; Unmap, MapAsPrt and
# UnmapToPrt 0x18; Remap, MultiMap and RemapIntoPrt 0x28; ModifyProtect, ModifyMtypeProtect and AllocatePaForPrt
# 0x28. BC5 keeps the commands host-side. The guest bytes of a record are zeros, and its executor orders the
# commands by record offset and runs those below the write offset. So the sizes only move the offsets, and the
# measure, the record and the executor agree under either setting. Neither table is the console's: AnyPS5's header
# says "the encoding is ours".
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# ---- as451: the switch and the six sizes
sub("constexpr uint64_t COMMAND_BUFFER_TYPE_OFFSET    = 0x00;\n",
    "static bool As451Anyps5() { // exp 0451 (tag as451): BC5_0451_AMM_SIZES=anyps5, see mkaf451.py\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_AMM_SIZES\");\n"
    "\t\tconst bool  v = e != nullptr && std::strcmp(e, \"anyps5\") == 0;\n"
    "\t\tif (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag as451): BC5_0451_AMM_SIZES=anyps5 (AMM records and measures at AnyPS5's sizes: map 0x28, unmap and PRT range 0x18, remap and protect 0x28)\\n\");\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "constexpr uint64_t COMMAND_BUFFER_TYPE_OFFSET    = 0x00;\n")
for name, old, new in (("AMM_MAP_RECORD_SIZE", "0x20", "0x28"), ("AMM_MAP_DIRECT_RECORD_SIZE", "0x30", "0x28"),
                       ("AMM_UNMAP_RECORD_SIZE", "0x20", "0x18")):
    pad = " " * (30 - len(name))
    sub("constexpr uint64_t %s%s= %s;\n" % (name, pad, old),
        "constexpr uint64_t %s_BC5 = %s;\n#define %s (As451Anyps5() ? uint64_t {%s} : %s_BC5) // exp 0451 (tag as451)\n" % (name, old, name, new, name))
for name, old, new, rest in (("BC5_AMM_PRT_RECORD_SIZE", "0x20", "0x18", "      = 0x20; // MapAsPrt, UnmapToPrt: an address and a size, as Unmap\n"),
                             ("BC5_AMM_REMAP_RECORD_SIZE", "0x30", "0x28", "    = 0x30; // Remap, MultiMap, RemapIntoPrt: two addresses, size, protection\n"),
                             ("BC5_AMM_PROTECT_RECORD_SIZE", "0x30", "0x28", "  = 0x30; // ModifyProtect, ModifyMtypeProtect, AllocatePaForPrt\n")):
    sub("constexpr uint64_t " + name + rest,
        "constexpr uint64_t %s_BC5 = %s; // %s" % (name, old, rest.split("// ", 1)[1]) +
        "#define %s (As451Anyps5() ? uint64_t {%s} : %s_BC5) // exp 0451 (tag as451)\n" % (name, new, name))

# ---- af451: declarations before the record-space check
DECL = r"""#ifndef BC5_LEAN
// exp 0451 (tag af451): BC5_0451_AMM_FAIL, see mkaf451.py (defined after the APR queues)
static bool    Af451On();
static int64_t Af451Ns();
static void    Af451Refuse(uint64_t cb, const CommandBufferState* state, uint64_t record_size, const char* why);
static void    Af451Einval(const char* call, uint64_t cb, uint64_t va, uint64_t size, int32_t prot);
static void    Af451Reuse(const char* call, uint64_t cb);
static void    Af451AmmRan(uint32_t kind, int64_t ns);
static thread_local int t_af451_kind = -1; // the AMM kind being recorded (-1: another record)
#endif
static bool EnsureCommandBufferRecordSpace(uint64_t command_buffer, CommandBufferState* state,
                                           uint64_t record_size) {
	if (state == nullptr || record_size == 0 ||
	    !ValidateCommandBufferHeader(command_buffer, state) || state->buffer == 0 ||
	    record_size > state->size || state->write_offset > state->size - record_size) {
#ifndef BC5_LEAN
		if (Af451On()) {
			Af451Refuse(command_buffer, state, record_size,
			            state == nullptr                                  ? "no state"
			            : state->buffer == 0                              ? "no buffer set"
			            : record_size > state->size                       ? "record larger than the buffer"
			            : state->write_offset > state->size - record_size ? "no room"
			                                                              : "header not valid");
		}
#endif
		return false;
	}

	if (!ValidateCommandBufferBacking(state)) {
#ifndef BC5_LEAN
		if (Af451On()) Af451Refuse(command_buffer, state, record_size, "backing not valid");
#endif
		return false;
	}
	return true;
}
"""
sub("""static bool EnsureCommandBufferRecordSpace(uint64_t command_buffer, CommandBufferState* state,
                                           uint64_t record_size) {
	if (state == nullptr || record_size == 0 ||
	    !ValidateCommandBufferHeader(command_buffer, state) || state->buffer == 0 ||
	    record_size > state->size || state->write_offset > state->size - record_size) {
		return false;
	}

	return ValidateCommandBufferBacking(state);
}
""", DECL)

# the AMM kind in flight for the refusal's line
sub("""	auto& state = it->second;
	if (!EnsureCommandBufferRecordSpace(command_buffer, &state, record_size)) {
		return false;
	}

	auto record          = cmd;
	record.record_offset = state.write_offset;""",
    """	auto& state = it->second;
#ifndef BC5_LEAN
	t_af451_kind = static_cast<int>(cmd.kind); // exp 0451 (tag af451)
	const bool af451_room = EnsureCommandBufferRecordSpace(command_buffer, &state, record_size);
	t_af451_kind = -1;
	if (!af451_room) {
		return false;
	}
#else
	if (!EnsureCommandBufferRecordSpace(command_buffer, &state, record_size)) {
		return false;
	}
#endif

	auto record          = cmd;
	record.record_offset = state.write_offset;""")

# ---- the parked buffer's times
sub("\tuint64_t                          ls_t0    = bc5::load_stat::begin(); // experiment 0415 (ls415): queued at\n",
    "\tuint64_t                          ls_t0    = bc5::load_stat::begin(); // experiment 0415 (ls415): queued at\n"
    "#ifndef BC5_LEAN\n"
    "\tint64_t                           af451_t0 = Af451Ns(); // exp 0451 (tag af451): queued at (ns)\n"
    "\tint64_t                           af451_ts = 0;         // exp 0451 (tag af451): the worker's first run (ns)\n"
    "#endif\n")

# ---- the AMM command timing in the executor
sub("""			case CommandKind::AmmMap: {
				const auto& command = state.amm_map_commands[entry.index];
				int         result  = OK;
""", """			case CommandKind::AmmMap: {
				const auto& command = state.amm_map_commands[entry.index];
				int         result  = OK;
#ifndef BC5_LEAN
				const int64_t af451_c0 = Af451On() ? Af451Ns() : 0; // exp 0451 (tag af451)
#endif
""")
sub("\t\t\t\tGv451RanAmm(command, result, true); // exp 0451 (tag gv451)\n#endif\n",
    "\t\t\t\tGv451RanAmm(command, result, true); // exp 0451 (tag gv451)\n"
    "\t\t\t\tif (af451_c0 != 0) Af451AmmRan(static_cast<uint32_t>(command.kind), Af451Ns() - af451_c0); // exp 0451 (tag af451)\n"
    "#endif\n")

# ---- the worker's start and finish (AMM queue only)
sub("""		if (!front.ls_taken) { // experiment 0415 (ls415): from the submit to the worker's first look
			front.ls_taken = true;
			bc5::load_stat::end(bc5::load_stat::kAprQueueWait, front.ls_t0);
		}
""", """		if (!front.ls_taken) { // experiment 0415 (ls415): from the submit to the worker's first look
			front.ls_taken = true;
			bc5::load_stat::end(bc5::load_stat::kAprQueueWait, front.ls_t0);
		}
#ifndef BC5_LEAN
		if (front.af451_ts == 0) front.af451_ts = Af451Ns(); // exp 0451 (tag af451)
#endif
""")
sub("""		FinishAprSubmission(front, result, offset);
		if (AmmTrace()) {
			AmmTraceStamp(), std::fprintf(stderr, "amm trace: submission 0x%016" PRIx64 " finished on worker %zu = 0x%08x\\n", front.command_buffer, qi,""",
    """#ifndef BC5_LEAN
		if (qi == APR_AMM_QUEUE && Af451On()) Af451BufferDone(front.af451_t0, front.af451_ts, Af451Ns(), front.ordered.size()); // exp 0451 (tag af451)
#endif
		FinishAprSubmission(front, result, offset);
		if (AmmTrace()) {
			AmmTraceStamp(), std::fprintf(stderr, "amm trace: submission 0x%016" PRIx64 " finished on worker %zu = 0x%08x\\n", front.command_buffer, qi,""")
# a buffer run at once on its submitter under q451 (queue wait 0)
sub("""		size_t next = 0;
		if (!RunOrderedAprCommands(command_buffer, state, ordered, &next, execution_result, error_offset)) {
			oq.push_back({command_buffer, state, ordered, next, submission_id, result_ptr});""",
    """		size_t next = 0;
#ifndef BC5_LEAN
		const int64_t af451_s0 = amm_only && Af451On() ? Af451Ns() : 0; // exp 0451 (tag af451)
#endif
		if (!RunOrderedAprCommands(command_buffer, state, ordered, &next, execution_result, error_offset)) {
			oq.push_back({command_buffer, state, ordered, next, submission_id, result_ptr});""")
sub("""#ifndef BC5_LEAN
		AprShared::Ex451DoneCb(command_buffer); // exp 0451 (tag ex451)
#endif
		if (submission_id != 0) {
			AprShared::SetSubmissionResult(submission_id, *execution_result, *error_offset);
		}
		g_apr_queue_cv.notify_all(); // its maps or writes may meet a worker's wait
		return OK;
	}
	if (AprSubmitterRuns()) {""",
    """#ifndef BC5_LEAN
		AprShared::Ex451DoneCb(command_buffer); // exp 0451 (tag ex451)
		if (af451_s0 != 0) Af451BufferDone(af451_s0, af451_s0, Af451Ns(), ordered.size()); // exp 0451 (tag af451): ran on its submitter
#endif
		if (submission_id != 0) {
			AprShared::SetSubmissionResult(submission_id, *execution_result, *error_offset);
		}
		g_apr_queue_cv.notify_all(); // its maps or writes may meet a worker's wait
		return OK;
	}
	if (AprSubmitterRuns()) {""")

# ---- the catcher's body, before the worker (the queues are defined by then)
BODY = r"""#ifndef BC5_LEAN
// exp 0451 (tag af451): see mkaf451.py
static bool Af451On() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_AMM_FAIL");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag af451): BC5_0451_AMM_FAIL=1 (every refused record, AMM recorder EINVAL and reuse of a queued buffer logged; AMM command and buffer times)\n");
		return v;
	}();
	return b;
}
static int64_t Af451Ns() {
	return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
static const char* const     kAf451Kind[11] = {"Map", "MapDirect", "Unmap", "MapAsPrt", "UnmapToPrt", "AllocatePaForPrt", "RemapIntoPrt", "Remap", "MultiMap", "ModifyProtect", "ModifyMtypeProtect"};
static const uint64_t        kAf451Anyps5[11] = {0x28, 0x28, 0x18, 0x18, 0x18, 0x28, 0x28, 0x28, 0x28, 0x28, 0x28}; // AnyPS5 f145139's sizeof() per kind
static std::atomic<uint64_t> g_af451_kn[11], g_af451_kns[11], g_af451_kmax[11];
static std::atomic<uint64_t> g_af451_bn {0}, g_af451_bwait {0}, g_af451_bwmax {0}, g_af451_brun {0}, g_af451_brmax {0}, g_af451_bcmds {0};
static std::atomic<int64_t>  g_af451_last_sum {0};
static void Af451Max(std::atomic<uint64_t>& m, uint64_t v) {
	uint64_t o = m.load(std::memory_order_relaxed);
	while (v > o && !m.compare_exchange_weak(o, v, std::memory_order_relaxed)) {}
}
static void Af451Summary(const char* why) {
	std::string s;
	char        b[256];
	for (int k = 0; k < 11; k++) {
		const uint64_t n = g_af451_kn[k].load();
		if (n == 0) continue;
		std::snprintf(b, sizeof b, " %s %" PRIu64 " (avg %.1f us, max %.1f us, total %.1f ms);", kAf451Kind[k], n, static_cast<double>(g_af451_kns[k].load()) / 1e3 / static_cast<double>(n),
		              static_cast<double>(g_af451_kmax[k].load()) / 1e3, static_cast<double>(g_af451_kns[k].load()) / 1e6);
		s += b;
	}
	const uint64_t bn = g_af451_bn.load();
	std::fprintf(stderr, "[bc5] exp 0451 (tag af451): AMM times (%s): commands run:%s AMM buffers done %" PRIu64 " (%" PRIu64 " commands), queue wait avg %.2f ms max %.2f ms, run avg %.2f ms max %.2f ms; AMM queue now %zu\n", why,
	             s.empty() ? " none;" : s.c_str(), bn, g_af451_bcmds.load(), bn == 0 ? 0.0 : static_cast<double>(g_af451_bwait.load()) / 1e6 / static_cast<double>(bn),
	             static_cast<double>(g_af451_bwmax.load()) / 1e6, bn == 0 ? 0.0 : static_cast<double>(g_af451_brun.load()) / 1e6 / static_cast<double>(bn),
	             static_cast<double>(g_af451_brmax.load()) / 1e6, g_apr_parked[APR_AMM_QUEUE].size()); // the size read unlocked: a count for the log
}
static void Af451Periodic() {
	const int64_t now  = Af451Ns();
	int64_t       last = g_af451_last_sum.load(std::memory_order_relaxed);
	if (now - last >= 10'000'000'000LL && g_af451_last_sum.compare_exchange_strong(last, now)) Af451Summary("every 10 s");
}
static void Af451AmmRan(uint32_t kind, int64_t ns) {
	const uint32_t k = kind < 11 ? kind : 0;
	g_af451_kn[k]++, g_af451_kns[k] += static_cast<uint64_t>(ns);
	Af451Max(g_af451_kmax[k], static_cast<uint64_t>(ns));
	Af451Periodic();
}
static void Af451BufferDone(int64_t t0, int64_t ts, int64_t te, size_t cmds) {
	const uint64_t w = static_cast<uint64_t>(std::max<int64_t>(0, ts - t0)), r = static_cast<uint64_t>(std::max<int64_t>(0, te - ts));
	g_af451_bn++, g_af451_bwait += w, g_af451_brun += r, g_af451_bcmds += cmds;
	Af451Max(g_af451_bwmax, w), Af451Max(g_af451_brmax, r);
}
// where BC5 holds the buffer address: queues and pq451's held lists (the lock is tried, never waited on for long)
static std::string Af451Where(uint64_t cb, int tries) {
	std::unique_lock<std::recursive_mutex> lk(g_apr_queue_mutex, std::defer_lock);
	for (int i = 0; !lk.try_lock() && i < tries; i++) std::this_thread::sleep_for(std::chrono::milliseconds(1));
	if (!lk.owns_lock() && tries == 0) return std::string(" not queued (lock busy, not read)");
	std::string s;
	char        b[256];
	if (!lk.owns_lock()) s = " (the APR queue lock stayed held: the queues are read unlocked)";
	const int64_t now = Af451Ns();
	for (size_t q = 0; q < g_apr_parked.size(); q++) {
		const auto& d = g_apr_parked[q];
		for (size_t p = 0; p < d.size(); p++)
			if (d[p].command_buffer == cb) {
				std::snprintf(b, sizeof b, " queue %zu%s position %zu of %zu: at command %zu of %zu, submission %u, queued %.1f ms ago%s;", q, q == APR_AMM_QUEUE ? " (AMM)" : "", p, d.size(), d[p].next,
				              d[p].ordered.size(), d[p].submission_id, static_cast<double>(now - d[p].af451_t0) / 1e6, d[p].af451_ts != 0 ? ", started" : ", not started");
				s += b;
			}
		for (const auto& h: g_pq451_held[q])
			if (h.command_buffer == cb) {
				std::snprintf(b, sizeof b, " queue %zu held (pq451): at command %zu of %zu;", q, h.next, h.ordered.size());
				s += b;
			}
	}
	return s.empty() ? std::string(" not queued in BC5 (never submitted, or finished)") : s;
}
static bool Af451Due(std::atomic<uint64_t>& n) {
	const uint64_t k = ++n;
	return k <= 64 || (k & (k - 1)) == 0;
}
static void Af451Refuse(uint64_t cb, const CommandBufferState* state, uint64_t record_size, const char* why) {
	static std::atomic<uint64_t> n {0};
	if (!Af451Due(n)) return;
	const int32_t  type = ReadCommandBufferUnchecked<int32_t>(cb + COMMAND_BUFFER_TYPE_OFFSET), num = ReadCommandBufferUnchecked<int32_t>(cb + COMMAND_BUFFER_NUM_OFFSET);
	const uint32_t off = ReadCommandBufferUnchecked<uint32_t>(cb + COMMAND_BUFFER_OFFSET_OFFSET), size = ReadCommandBufferUnchecked<uint32_t>(cb + COMMAND_BUFFER_SIZE_OFFSET);
	const uint64_t data = ReadCommandBufferUnchecked<uint64_t>(cb + COMMAND_BUFFER_DATA_OFFSET);
	std::string    kinds;
	uint64_t       anyps5 = 0, amm_n = 0;
	char           b[160];
	if (state != nullptr) {
		uint64_t per[11] = {};
		for (const auto& c: state->amm_map_commands) per[static_cast<uint32_t>(c.kind) < 11 ? static_cast<uint32_t>(c.kind) : 0]++;
		for (int k = 0; k < 11; k++)
			if (per[k] != 0) {
				std::snprintf(b, sizeof b, " %s %" PRIu64, kAf451Kind[k], per[k]);
				kinds += b, anyps5 += per[k] * kAf451Anyps5[k], amm_n += per[k];
			}
	}
	std::fprintf(stderr,
	             "[bc5] exp 0451 (tag af451): record refused (#%" PRIu64 "): %s; recording %s, record 0x%" PRIx64 " bytes; guest header: type 0x%x, offset 0x%x, count %d, size 0x%x, data 0x%016" PRIx64
	             "; BC5's state: buffer 0x%016" PRIx64 " size 0x%" PRIx64 " write offset 0x%" PRIx64 "; it holds %zu reads, %zu address writes, %zu address waits, %zu counter records, %zu events, %" PRIu64
	             " AMM records (%s), which take 0x%" PRIx64 " bytes at AnyPS5's sizes; sizes %s; buffer 0x%016" PRIx64 ":%s\n",
	             n.load(), why, t_af451_kind < 0 ? "a non-AMM record" : kAf451Kind[t_af451_kind < 11 ? t_af451_kind : 0], record_size, static_cast<unsigned>(type), off, num, size, data,
	             state ? state->buffer : 0, state ? state->size : 0, state ? state->write_offset : 0, state ? state->read_file_commands.size() : 0, state ? state->write_address_commands.size() : 0,
	             state ? state->wait_address_commands.size() : 0, state ? state->bc5_counter_commands.size() : 0, state ? state->kernel_event_commands.size() : 0, amm_n, kinds.empty() ? "none" : kinds.c_str() + 1,
	             anyps5, As451Anyps5() ? "AnyPS5's" : "BC5's", cb, Af451Where(cb, 50).c_str());
	Af451Summary("at the refusal");
}
static void Af451Einval(const char* call, uint64_t cb, uint64_t va, uint64_t size, int32_t prot) {
	static std::atomic<uint64_t> n {0};
	if (!Af451Due(n)) return;
	std::fprintf(stderr, "[bc5] exp 0451 (tag af451): %s refused with EINVAL (#%" PRIu64 "): buffer 0x%016" PRIx64 " va 0x%016" PRIx64 " size 0x%" PRIx64 " prot 0x%x\n", call, n.load(), cb, va, size,
	             static_cast<unsigned>(prot));
}
static void Af451Reuse(const char* call, uint64_t cb) {
	static std::atomic<uint64_t> n {0};
	std::unique_lock<std::recursive_mutex> probe(g_apr_queue_mutex, std::try_to_lock); // the title's call never waits here
	if (!probe.owns_lock()) return;
	const std::string w = Af451Where(cb, 0);
	if (w.rfind(" not queued", 0) == 0 || !Af451Due(n)) return;
	std::fprintf(stderr, "[bc5] exp 0451 (tag af451): %s of buffer 0x%016" PRIx64 " while BC5 still holds it (#%" PRIu64 "; BC5 runs its own copy):%s\n", call, cb, n.load(), w.c_str());
}
#endif
static void AprWorkerThread(size_t qi) {
"""
sub("static void AprWorkerThread(size_t qi) {\n\tchar name[16];\n", BODY + "\tchar name[16];\n")
sub("static void    Af451AmmRan(uint32_t kind, int64_t ns);\n",
    "static void    Af451AmmRan(uint32_t kind, int64_t ns);\n"
    "static void    Af451BufferDone(int64_t t0, int64_t ts, int64_t te, size_t cmds);\n")

# ---- EINVAL of the AMM recorders the title imports, and reuse of a queued buffer
sub("""static int KYTY_SYSV_ABI Bc5AmmCommandBufferMapAsPrt(void* command_buffer, uint64_t va, uint64_t size) { // [Export.cpp:868-873]
	PRINT_NAME();
	if (command_buffer == nullptr || !ValidateAmmMapArgs(va, size)) {
""", """static int KYTY_SYSV_ABI Bc5AmmCommandBufferMapAsPrt(void* command_buffer, uint64_t va, uint64_t size) { // [Export.cpp:868-873]
	PRINT_NAME();
	if (command_buffer == nullptr || !ValidateAmmMapArgs(va, size)) {
#ifndef BC5_LEAN
		if (Af451On()) Af451Einval("MapAsPrt", reinterpret_cast<uint64_t>(command_buffer), va, size, 0); // exp 0451 (tag af451)
#endif
""")
sub("""	PRINT_NAME();
	if (!Bc5ValidProt(prot) || command_buffer == nullptr || !ValidateAmmMapArgs(va, size)) {
		return LibKernel::KERNEL_ERROR_EINVAL;
	}
	return Bc5RecordAmm(command_buffer, AmmCommandKind::AllocatePaForPrt,""",
    """	PRINT_NAME();
	if (!Bc5ValidProt(prot) || command_buffer == nullptr || !ValidateAmmMapArgs(va, size)) {
#ifndef BC5_LEAN
		if (Af451On()) Af451Einval("AllocatePaForPrt", reinterpret_cast<uint64_t>(command_buffer), va, size, prot); // exp 0451 (tag af451)
#endif
		return LibKernel::KERNEL_ERROR_EINVAL;
	}
	return Bc5RecordAmm(command_buffer, AmmCommandKind::AllocatePaForPrt,""")
UNMAP_OLD = """static int KYTY_SYSV_ABI AmmCommandBufferUnmap(void* command_buffer, uint64_t va, uint64_t size) {
	PRINT_NAME();
"""
i = t.index(UNMAP_OLD)
j = t.index("return LibKernel::KERNEL_ERROR_EINVAL;", i)
seg = t[i:j]
assert seg.count("{") >= 2 and "ValidateAmmMapArgs" in seg, seg
t = t[:j] + ("\n#ifndef BC5_LEAN\n\t\tif (Af451On()) Af451Einval(\"Unmap\", reinterpret_cast<uint64_t>(command_buffer), va, size, 0); // exp 0451 (tag af451)\n#endif\n\t\t") + t[j:]
sub("""	const auto va = reinterpret_cast<uint64_t>(buffer);
#if KYTY_BC5_SETBUFFER_TEST_HOOK""", """	const auto va = reinterpret_cast<uint64_t>(buffer);
#ifndef BC5_LEAN
	if (Af451On()) Af451Reuse("SetBuffer", reinterpret_cast<uint64_t>(command_buffer)); // exp 0451 (tag af451)
#endif
#if KYTY_BC5_SETBUFFER_TEST_HOOK""")
sub("""	const auto         command_buffer_addr = reinterpret_cast<uint64_t>(command_buffer);
	CommandBufferState state {};
	if (!TryGetCommandBufferState(command_buffer_addr, &state)) {
		return LibKernel::KERNEL_ERROR_EFAULT;
	}
	if (state.buffer == 0) {
		return LibKernel::KERNEL_ERROR_EPERM;
	}
""", """	const auto         command_buffer_addr = reinterpret_cast<uint64_t>(command_buffer);
#ifndef BC5_LEAN
	if (Af451On()) Af451Reuse("Reset", command_buffer_addr); // exp 0451 (tag af451)
#endif
	CommandBufferState state {};
	if (!TryGetCommandBufferState(command_buffer_addr, &state)) {
		return LibKernel::KERNEL_ERROR_EFAULT;
	}
	if (state.buffer == 0) {
		return LibKernel::KERNEL_ERROR_EPERM;
	}
""")
open(out, "wb").write(t.encode("utf-8"))
print("af451/as451: refused records, AMM EINVAL, reuse of queued buffers, AMM times; AnyPS5's AMM record sizes behind BC5_0451_AMM_SIZES=anyps5")
