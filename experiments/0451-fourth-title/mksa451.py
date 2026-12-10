# BC5 exp 0451 (tag sa451): u33's AMM part, src/libs/libAmpr.cpp after the u32 chain (mkpq451.py last). Normal only.
# usage: python3 -I mksa451.py <src/libs/libAmpr.cpp> <out>
# Why (u32): the gfx job that writes the label a stalled acb waits on was never submitted, and at the stall the title's
# dcb thread was inside AmmSubmitCommandBuffer. BC5_0451_AMM_SUBMIT=1 (off unless "1") records each AMM submit call:
#   - the call, the thread, the buffer, its start and end, the return code;
#   - inside ExecuteAprCommandBuffer: when it asked for and got the APR queue lock, what it did with the buffer
#     (Q queued for the worker, R ran whole on the caller, P ran in part and parked at command n, ? another path), its
#     command counts, and its first two address waits (address, op, reference, value at the end of the call);
#   - per thread, the call in progress (begun, not ended) and its phase.
# bc5_sa451_dump(f), at the stall (mkfo451h.py calls it): the calls in progress, the last 4 s of calls, oldest first,
# then each APR/AMM queue's first buffers and the command each stands at (bc5_apr_heads0451, ls451's reader).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %r (%d)" % (n, old[:100], t.count(old))
    t = t.replace(old, new)


NS = r"""#ifndef BC5_LEAN // exp 0451 (tag sa451): see mksa451.py
extern "C" size_t bc5_apr_heads0451(char* out, size_t out_size);
namespace sa451 {
static bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_AMM_SUBMIT");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag sa451): BC5_0451_AMM_SUBMIT=1 (each AMM submit call: its time, the APR queue lock, what it did with the buffer, its address waits; at the stall)\n");
		return b;
	}();
	return v;
}
static int64_t ns() {
	timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<int64_t>(ts.tv_sec) * 1000000000ll + static_cast<int64_t>(ts.tv_nsec);
}
struct Op {
	int64_t     t0 = 0, tla = 0, tlg = 0, t1 = 0;
	uint64_t    cb = 0;
	int         tid = 0, rc = 0, nw = 0;
	const char* call = "";
	char        path = '-';
	uint32_t    n_ord = 0, n_wait = 0, n_cnt = 0, n_map = 0, n_read = 0, n_write = 0, n_ev = 0, next = 0;
	uint64_t    w_addr[2] {}, w_val[2] {}, w_now[2] {};
	uint8_t     w_op[2] {};
	bool        w_ok[2] {};
};
constexpr size_t           kN = 8192, kSlots = 256;
static Op*                 g_ring = nullptr;
static uint64_t            g_n = 0;
static std::mutex          g_mu;
static Op                  g_cur[kSlots];        // the call in progress, per thread slot
static std::atomic<int>    g_cur_tid[kSlots] {}; // its thread (0: free)
static thread_local int    t_slot = -1;
static thread_local Op*    t_op   = nullptr;
static int tid_now() {
	static thread_local int v = static_cast<int>(syscall(SYS_gettid));
	return v;
}
static void begin(const char* call, const void* cb) {
	if (!on()) return;
	if (t_slot < 0) {
		for (size_t i = 0; i < kSlots; i++) {
			int z = 0;
			if (g_cur_tid[i].compare_exchange_strong(z, tid_now())) {
				t_slot = static_cast<int>(i);
				break;
			}
		}
		if (t_slot < 0) return;
	}
	Op& o = g_cur[t_slot];
	o     = Op {};
	o.call = call, o.cb = reinterpret_cast<uint64_t>(cb), o.tid = tid_now(), o.t0 = ns();
	t_op = &o;
}
static void lock_ask() {
	if (t_op != nullptr) t_op->tla = ns();
}
static void lock_got() {
	if (t_op != nullptr) t_op->tlg = ns();
}
static void path(char p, size_t next) {
	if (t_op != nullptr) t_op->path = p, t_op->next = static_cast<uint32_t>(next);
}
static void end(int rc) {
	Op* o = t_op;
	if (o == nullptr) return;
	t_op = nullptr;
	o->t1 = ns(), o->rc = rc;
	for (int k = 0; k < o->nw && k < 2; k++) {
		uint64_t v = 0;
		iovec    l {&v, 8}, r {reinterpret_cast<void*>(o->w_addr[k]), 8};
		o->w_ok[k] = process_vm_readv(getpid(), &l, 1, &r, 1, 0) == 8, o->w_now[k] = v;
	}
	std::lock_guard lk(g_mu);
	if (g_ring == nullptr) g_ring = new (std::nothrow) Op[kN];
	if (g_ring == nullptr) return;
	g_ring[g_n++ % kN] = *o;
	o->t0              = 0; // the slot no longer shows a call in progress
}
static void line(FILE* f, const Op& o, int64_t now, const char* pre) {
	char ws[200];
	int  w = 0;
	ws[0]  = 0;
	for (int k = 0; k < o.nw && k < 2 && w < 180; k++)
		w += std::snprintf(ws + w, sizeof ws - static_cast<size_t>(w), " [wait 0x%llx op %u ref 0x%llx, at the end %s0x%llx]", static_cast<unsigned long long>(o.w_addr[k]),
		                   static_cast<unsigned>(o.w_op[k]), static_cast<unsigned long long>(o.w_val[k]), o.w_ok[k] ? "" : "(unread) ", static_cast<unsigned long long>(o.w_now[k]));
	const auto ms = [&](int64_t a) { return a != 0 ? static_cast<double>(now - a) / 1e6 : -1.0; };
	std::fprintf(f,
	             "%s-%.3f ms %s tid %d cb 0x%llx: %s; queue lock asked %+.3f got %+.3f ms after the start; path %c (command %u of %u); %u reads %u writes %u events %u maps %u waits %u counters;%s\n",
	             pre, ms(o.t0), o.call, o.tid, static_cast<unsigned long long>(o.cb),
	             o.t1 != 0 ? (std::string("returned after ") + std::to_string(static_cast<double>(o.t1 - o.t0) / 1e6) + " ms, rc " + std::to_string(o.rc)).c_str()
	                       : (std::string("NOT RETURNED, in it for ") + std::to_string(static_cast<double>(now - o.t0) / 1e6) + " ms").c_str(),
	             o.tla != 0 ? static_cast<double>(o.tla - o.t0) / 1e6 : -1.0, o.tlg != 0 ? static_cast<double>(o.tlg - o.t0) / 1e6 : -1.0, o.path, o.next, o.n_ord, o.n_read, o.n_write,
	             o.n_ev, o.n_map, o.n_wait, o.n_cnt, ws);
}
} // namespace sa451
extern "C" void bc5_sa451_dump(FILE* f) {
	static std::atomic<bool> done {false};
	if (!sa451::on() || done.exchange(true)) return;
	const int64_t now = sa451::ns();
	std::fprintf(f, "[bc5] exp 0451 (tag sa451): stall: AMM submit calls in progress now:\n");
	int inprog = 0;
	for (size_t i = 0; i < sa451::kSlots; i++) {
		if (sa451::g_cur_tid[i].load() == 0) continue;
		const sa451::Op o = sa451::g_cur[i]; // read unlocked: a diagnostic copy
		if (o.t0 == 0 || o.t1 != 0) continue;
		sa451::line(f, o, now, "[bc5] exp 0451 (tag sa451):   in progress: ");
		inprog++;
	}
	if (inprog == 0) std::fprintf(f, "[bc5] exp 0451 (tag sa451):   none\n");
	{
		std::lock_guard lk(sa451::g_mu);
		std::fprintf(f, "[bc5] exp 0451 (tag sa451): stall: AMM submit calls that ended in the last 4 s, oldest first (%llu in all):\n", static_cast<unsigned long long>(sa451::g_n));
		if (sa451::g_ring != nullptr)
			for (uint64_t i = sa451::g_n > sa451::kN ? sa451::g_n - sa451::kN : 0; i < sa451::g_n; i++) {
				const sa451::Op& o = sa451::g_ring[i % sa451::kN];
				if (o.t1 == 0 || o.t1 > now || now - o.t1 > 4000000000ll) continue;
				sa451::line(f, o, now, "[bc5] exp 0451 (tag sa451):   ");
			}
	}
	static char buf[65536];
	const size_t n = bc5_apr_heads0451(buf, sizeof buf);
	std::fprintf(f, "[bc5] exp 0451 (tag sa451): stall: the APR/AMM queues' first buffers (ls451's reader):\n%.*s", static_cast<int>(n), buf);
	std::fflush(f);
}
#endif
"""

# the namespace goes before ExecuteAprCommandBuffer (which uses it) and after bc5_apr_heads0451's definition
a = "static thread_local int64_t t_gw451_amm_bytes = -1;"
sub(a, NS + a)
if "#include <sys/syscall.h>" not in t:
    sub("#include <sys/uio.h> // exp 0451 (tag gv451): process_vm_readv\n",
        "#include <sys/uio.h> // exp 0451 (tag gv451): process_vm_readv\n#include <sys/syscall.h> // exp 0451 (tag sa451): SYS_gettid\n#include <unistd.h>\n")
# begin: the three AMM calls set the byte count just before ExecuteAprCommandBuffer
b = "\tt_gw451_amm_bytes = static_cast<int64_t>(gv451_a0); // exp 0451 (tag gw451): the submitted byte count\n"
sub(b, b + "#ifndef BC5_LEAN\n\tsa451::begin(__func__, command_buffer_base); // exp 0451 (tag sa451)\n#endif\n", 3)
for name, var in (("AmmSubmitCommandBuffer", "gw451_rc"), ("AmmSubmitCommandBufferAndGetId", "submit_result"), ("AmmSubmitCommandBufferAndGetResult", "submit_result")):
    sub("\tGw451AmmRc(\"%s\", %s);\n" % (name, var), "\tGw451AmmRc(\"%s\", %s);\n\tsa451::end(%s); // exp 0451 (tag sa451)\n" % (name, var, var))
# inside ExecuteAprCommandBuffer
sub("\tstd::scoped_lock queue_lock(g_apr_queue_mutex);\n\tauto& queue = g_apr_parked[qi];\n",
    "#ifndef BC5_LEAN\n"
    "\tif (sa451::t_op != nullptr) { // exp 0451 (tag sa451): the buffer's counts and its first address waits\n"
    "\t\tsa451::Op& o = *sa451::t_op;\n"
    "\t\to.n_ord = static_cast<uint32_t>(ordered.size()), o.n_read = static_cast<uint32_t>(state.read_file_commands.size()), o.n_write = static_cast<uint32_t>(state.write_address_commands.size());\n"
    "\t\to.n_ev = static_cast<uint32_t>(state.kernel_event_commands.size()), o.n_map = static_cast<uint32_t>(state.amm_map_commands.size());\n"
    "\t\to.n_wait = static_cast<uint32_t>(state.wait_address_commands.size()), o.n_cnt = static_cast<uint32_t>(state.bc5_counter_commands.size());\n"
    "\t\tfor (const auto& w: state.wait_address_commands) {\n"
    "\t\t\tif (o.nw >= 2) break;\n"
    "\t\t\to.w_addr[o.nw] = w.address, o.w_val[o.nw] = w.value, o.w_op[o.nw] = w.op, o.nw++;\n"
    "\t\t}\n"
    "\t\tsa451::lock_ask();\n"
    "\t}\n"
    "#endif\n"
    "\tstd::scoped_lock queue_lock(g_apr_queue_mutex);\n"
    "#ifndef BC5_LEAN\n\tsa451::lock_got(); // exp 0451 (tag sa451)\n\tsa451::path('?', 0);\n#endif\n"
    "\tauto& queue = g_apr_parked[qi];\n")
sub("\t\t\toq.push_back({command_buffer, state, ordered, 0, submission_id, result_ptr});\n",
    "\t\t\toq.push_back({command_buffer, state, ordered, 0, submission_id, result_ptr});\n#ifndef BC5_LEAN\n\t\t\tsa451::path('Q', 0); // exp 0451 (tag sa451)\n#endif\n")
sub("\t\t\toq.push_back({command_buffer, state, ordered, next, submission_id, result_ptr});\n",
    "\t\t\toq.push_back({command_buffer, state, ordered, next, submission_id, result_ptr});\n#ifndef BC5_LEAN\n\t\t\tsa451::path('P', next); // exp 0451 (tag sa451)\n#endif\n")
sub("\t\tAprShared::Ex451DoneCb(command_buffer); // exp 0451 (tag ex451)\n\t\tif (af451_s0 != 0)",
    "\t\tAprShared::Ex451DoneCb(command_buffer); // exp 0451 (tag ex451)\n\t\tsa451::path('R', ordered.size()); // exp 0451 (tag sa451)\n\t\tif (af451_s0 != 0)")
open(out, "wb").write(t.encode("utf-8"))
print("sa451: AMM submit calls, the APR queue lock, their path and address waits, at the stall")
