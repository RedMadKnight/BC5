# BC5 exp 0451 (tag gw451): build u13. Two catchers (normal only, under gv451's switch BC5_0451_GV=1) and one
# candidate fix (BC5_0451_AMM_SUBMIT_BYTES=1, std::getenv, lean too, off unless "1").
# usage: python3 -I mkgw451.py <src/libs/libAmpr.cpp after mkgv451.py> <out>
#
# Sources for the meaning of the two words BC5 ignored (AnyPS5 f145139, GPL-2.0, read only, nothing copied):
#  - The read family's two words after the buffer are the buffer's gather and scatter state pointers:
#    core/libs/prx/libSceAmpr/Export.cpp:289 (sceAmprAprCommandBufferReadFile(buffer, uint64_t* gatherState,
#    uint64_t* scatterState, fileId, destination, size, offset)), :296, :303, :310 for the gather/scatter variants.
#    AnyPS5's constructor zeroes them (:259-262) and every read call ignores them (:290-291). So there is no
#    completion value for BC5 to write there: the candidate "write them at the read's end" has no source and is not
#    built. The catcher below only shows what the title keeps in them and whether it changes them.
#  - The AMM submit's first word is the number of command bytes to run from base: Export.cpp:776-779
#    (sceAmprAmmSubmitCommandBuffer(base, offset, priority) -> AmmSubmit_nid_no_patch(base, offset)), and
#    core/libs/prx/libkernel/Apr/src/Apr.cpp:642-643, which builds the buffer from base with that many bytes and runs
#    it. Its second word is the priority (Export.cpp:777: above 2 is EINVAL). The same for the two variants
#    (Export.cpp:783-798). BC5 ignored both and ran every command recorded below the buffer's write offset.
#
# Catcher 1 (gw451 words): for every buffer whose reads carry the two pointers, their 16 bytes when a read is
#   recorded, when the buffer is submitted, when it is done, and sampled every millisecond in between (a title write
#   shows as a change). Each change is logged with its phase and thread; a summary per buffer every 60 s and at a
#   crash. A title READ of the words cannot be seen from here.
# Catcher 2 (gw451 amm): at each AMM submit, the submitted byte count against BC5's recorded end (write_offset), and
#   the commands BC5 would run that lie at or past the submitted count. Counted by outcome; the mismatches logged.
#   The AMM submit calls' non-OK returns are counted too (they go straight to the title, not through WriteResult).
# Fix (gw451 bytes): BC5_0451_AMM_SUBMIT_BYTES=1 runs only the commands that lie below the submitted byte count,
#   as AnyPS5 does. With the word off, BC5 runs what it ran before.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# --- AprShared: the words catcher (after gv451's block)
sub(r"""#endif
static int ResolveOnePath(const char* guest_path, uint32_t* id, uint64_t* size) {""", r"""#endif
#ifndef BC5_LEAN // exp 0451 (tag gw451): the read calls' gather and scatter state words, see mkgw451.py
struct Gw451Pair {
	uint64_t a0 = 0, a1 = 0, obs = 0, changes = 0;
	uint8_t  last[16] = {};
	bool     seen     = false;
};
static std::mutex                    g_gw451_mu;
static std::map<uint64_t, Gw451Pair> g_gw451_cb; // buffer -> its two words
static uint64_t                      g_gw451_lines = 0;
static double Gw451T() {
	static const auto t0 = std::chrono::steady_clock::now();
	return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
}
static bool Gw451Read16(uint64_t a0, uint64_t a1, uint8_t* out) { // an unmapped address is an error, not a fault
	struct iovec l[2] = {{out, 8}, {out + 8, 8}}, r[2] = {{reinterpret_cast<void*>(a0), 8}, {reinterpret_cast<void*>(a1), 8}};
	return process_vm_readv(getpid(), l, 2, r, 2, 0) == 16;
}
static void Gw451Note(uint64_t cb, Gw451Pair& p, const char* phase, const char* thr) { // under g_gw451_mu
	uint8_t v[16];
	if (!Gw451Read16(p.a0, p.a1, v)) std::memset(v, 0xee, sizeof v);
	p.obs++;
	if (p.seen && std::memcmp(p.last, v, sizeof v) == 0) return;
	if (p.seen) p.changes++;
	uint64_t w[4];
	std::memcpy(w, p.last, 16), std::memcpy(w + 2, v, 16);
	if (++g_gw451_lines <= 4000 || (g_gw451_lines & (g_gw451_lines - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag gw451): t %.6f %s cb 0x%" PRIx64 " words 0x%" PRIx64 " 0x%" PRIx64 ": 0x%016" PRIx64 " 0x%016" PRIx64 "%s (was 0x%016" PRIx64 " 0x%016" PRIx64 ") on '%s'\n",
		             Gw451T(), phase, cb, p.a0, p.a1, w[2], w[3], v[0] == 0xee && v[15] == 0xee ? " (unreadable)" : "", w[0], w[1], thr);
	std::memcpy(p.last, v, sizeof v);
	p.seen = true;
}
static void Gw451Dump() {
	std::lock_guard lk(g_gw451_mu);
	std::fprintf(stderr, "[bc5] exp 0451 (tag gw451): t %.6f %zu buffers with gather/scatter words:\n", Gw451T(), g_gw451_cb.size());
	for (const auto& [cb, p]: g_gw451_cb) {
		uint64_t w[2];
		std::memcpy(w, p.last, 16);
		std::fprintf(stderr, "[bc5] exp 0451 (tag gw451):   cb 0x%" PRIx64 " words 0x%" PRIx64 " 0x%" PRIx64 ": %" PRIu64 " looks, %" PRIu64 " changes, now 0x%016" PRIx64 " 0x%016" PRIx64 "\n", cb, p.a0, p.a1,
		             p.obs, p.changes, w[0], w[1]);
	}
}
static void Gw451Sampler() { // every millisecond: a change between our own looks is the title's (or a reader's) write
	for (uint64_t k = 1;; k++) {
		std::this_thread::sleep_for(std::chrono::milliseconds(1));
		{
			std::lock_guard lk(g_gw451_mu);
			for (auto& [cb, p]: g_gw451_cb) Gw451Note(cb, p, "sampled", "sampler");
		}
		if (k % 60000 == 0) Gw451Dump();
	}
}
// a0 == a1 == 0: look up the buffer's words (submit, done); else record them (a read was recorded)
static void Gw451Words(uint64_t cb, uint64_t a0, uint64_t a1, const char* phase) {
	if (!Gv451On()) return;
	static std::once_flag once;
	std::call_once(once, [] { std::thread(Gw451Sampler).detach(); });
	char thr[16] = "?";
	pthread_getname_np(pthread_self(), thr, sizeof thr);
	std::lock_guard lk(g_gw451_mu);
	auto            it = g_gw451_cb.find(cb);
	if (a0 == 0 && a1 == 0) {
		if (it != g_gw451_cb.end()) Gw451Note(cb, it->second, phase, thr);
		return;
	}
	if (it == g_gw451_cb.end()) {
		if (g_gw451_cb.size() >= 1024) return;
		it = g_gw451_cb.emplace(cb, Gw451Pair {}).first;
	}
	if (it->second.a0 != a0 || it->second.a1 != a1) it->second.a0 = a0, it->second.a1 = a1, it->second.seen = false;
	Gw451Note(cb, it->second, phase, thr);
}
#endif
static int ResolveOnePath(const char* guest_path, uint32_t* id, uint64_t* size) {""")
sub("""static void Ex451DoneCb(uint64_t cb) {
	if (!Ex451On()) return;
""", """static void Ex451DoneCb(uint64_t cb) {
	Gw451Words(cb, 0, 0, "done"); // exp 0451 (tag gw451)
	if (!Ex451On()) return;
""")
for fn in ["AprCommandBufferReadFile", "AprCommandBufferReadFileGather", "AprCommandBufferReadFileScatter",
           "AprCommandBufferReadFileGatherScatter"]:
    a = 'AprShared::Gv451Args("%s", {static_cast<uint64_t>(gv451_a0), static_cast<uint64_t>(gv451_a1)}); // exp 0451 (tag gv451)\n' % fn
    sub(a, a + '\tAprShared::Gw451Words(reinterpret_cast<uint64_t>(command_buffer), gv451_a0, gv451_a1, "record"); // exp 0451 (tag gw451)\n')
sub("""static void Gv451Submit(uint64_t cb, const CommandBufferState& state) {
	if (!AprShared::Gv451On()) return;
""", """static void Gv451Submit(uint64_t cb, const CommandBufferState& state) {
	if (!AprShared::Gv451On()) return;
	AprShared::Gw451Words(cb, 0, 0, "submit"); // exp 0451 (tag gw451)
""")
sub("""	AprShared::Gv451DumpCounts();
	std::fflush(stderr);
""", """	AprShared::Gv451DumpCounts();
	AprShared::Gw451Dump(); // exp 0451 (tag gw451)
	std::fflush(stderr);
""")

# --- the AMM submit's byte count: the switch, the catcher, the fix
sub("""static int ExecuteAprCommandBuffer(uint64_t command_buffer, int32_t* execution_result,
                                   uint32_t* error_offset, uint32_t priority, uint32_t submission_id,
                                   uint64_t result_ptr) {
""", r"""// exp 0451 (tag gw451): BC5_0451_AMM_SUBMIT_BYTES=1 (lean too; off unless "1"), see mkgw451.py
static bool AmmSubmitBytes() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_AMM_SUBMIT_BYTES");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag gw451): BC5_0451_AMM_SUBMIT_BYTES=1 (an AMM submit runs only the commands below its submitted byte count, as AnyPS5 Apr.cpp:642)\n");
#endif
		return v;
	}();
	return b;
}
static thread_local int64_t t_gw451_amm_bytes = -1; // set by the AMM submit calls for the ExecuteAprCommandBuffer they call
#ifndef BC5_LEAN
static void Gw451AmmSubmit(uint64_t cb, const CommandBufferState& state, uint64_t bytes) {
	if (!AprShared::Gv451On()) return;
	const char* how = bytes == state.write_offset ? "equal" : (bytes < state.write_offset ? "BELOW the recorded end" : "PAST the recorded end");
	AprShared::Gv451Count(std::string("AMM submit: submitted byte count ") + how);
	if (bytes == state.write_offset) return;
	size_t      past = 0;
	std::string list;
	for (const auto& m: state.amm_map_commands) {
		if (m.record_offset >= state.write_offset || m.record_offset < bytes) continue;
		if (++past <= 4) {
			char b[96];
			std::snprintf(b, sizeof b, " [rec 0x%" PRIx64 " kind %u va 0x%" PRIx64 " size 0x%" PRIx64 "]", m.record_offset, static_cast<unsigned>(m.kind), m.va, m.size);
			list += b;
		}
	}
	static std::atomic<uint64_t> n {0};
	const uint64_t               k = ++n;
	if (k <= 64 || (k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0451 (tag gw451): AMM submit cb 0x%" PRIx64 ": submitted 0x%" PRIx64 " bytes, recorded end 0x%" PRIx64 " (%s); %zu AMM commands at or past the submitted count:%s (mismatch #%" PRIu64 ")\n",
		             cb, bytes, state.write_offset, how, past, list.c_str(), k);
}
static void Gw451AmmRc(const char* fn, int rc) {
	if (!AprShared::Gv451On() || rc == OK) return;
	char b[128];
	std::snprintf(b, sizeof b, "%s returned 0x%08x to the title", fn, static_cast<unsigned>(rc));
	AprShared::Gv451Count(b);
}
#endif
static int ExecuteAprCommandBuffer(uint64_t command_buffer, int32_t* execution_result,
                                   uint32_t* error_offset, uint32_t priority, uint32_t submission_id,
                                   uint64_t result_ptr) {
	const int64_t gw451_amm_bytes = t_gw451_amm_bytes; // exp 0451 (tag gw451): -1 unless an AMM submit call set it
	t_gw451_amm_bytes             = -1;
""")
sub(r"""	if (AmmTrace()) {
		AmmTraceStamp(), std::fprintf(stderr, "amm trace: submit 0x%016" PRIx64 ": %zu reads""", r"""	if (gw451_amm_bytes >= 0) { // exp 0451 (tag gw451)
#ifndef BC5_LEAN
		Gw451AmmSubmit(command_buffer, state, static_cast<uint64_t>(gw451_amm_bytes));
#endif
		if (AmmSubmitBytes() && static_cast<uint64_t>(gw451_amm_bytes) < state.write_offset) state.write_offset = static_cast<uint64_t>(gw451_amm_bytes);
	}
	if (AmmTrace()) {
		AmmTraceStamp(), std::fprintf(stderr, "amm trace: submit 0x%016" PRIx64 ": %zu reads""")
sub("""	return ExecuteAprCommandBuffer(reinterpret_cast<uint64_t>(command_buffer_base),
	                               &execution_result, &error_offset);
""", """	t_gw451_amm_bytes = static_cast<int64_t>(gv451_a0); // exp 0451 (tag gw451): the submitted byte count
	const int gw451_rc = ExecuteAprCommandBuffer(reinterpret_cast<uint64_t>(command_buffer_base),
	                                             &execution_result, &error_offset);
#ifndef BC5_LEAN
	Gw451AmmRc("AmmSubmitCommandBuffer", gw451_rc);
#endif
	return gw451_rc;
""")
sub("""	auto     submit_result =
	    ExecuteAprCommandBuffer(command_buffer_addr, &execution_result, &error_offset, 0, id, 0);
""", """	t_gw451_amm_bytes = static_cast<int64_t>(gv451_a0); // exp 0451 (tag gw451): the submitted byte count
	auto     submit_result =
	    ExecuteAprCommandBuffer(command_buffer_addr, &execution_result, &error_offset, 0, id, 0);
#ifndef BC5_LEAN
	Gw451AmmRc("AmmSubmitCommandBufferAndGetId", submit_result);
#endif
""")
sub("""	auto     submit_result =
	    ExecuteAprCommandBuffer(command_buffer_addr, &execution_result, &error_offset, 0, id, reinterpret_cast<uint64_t>(result));
""", """	t_gw451_amm_bytes = static_cast<int64_t>(gv451_a0); // exp 0451 (tag gw451): the submitted byte count
	auto     submit_result =
	    ExecuteAprCommandBuffer(command_buffer_addr, &execution_result, &error_offset, 0, id, reinterpret_cast<uint64_t>(result));
#ifndef BC5_LEAN
	Gw451AmmRc("AmmSubmitCommandBufferAndGetResult", submit_result);
#endif
""")
open(out, "wb").write(t.encode("utf-8"))
print("gw451: the read calls' gather/scatter words, the AMM submit's byte count (catchers under BC5_0451_GV=1), and the fix BC5_0451_AMM_SUBMIT_BYTES (off unless 1)")
