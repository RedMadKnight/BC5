# BC5 exp 0451 (tag ef451): an event-flag catcher (u15, normal only, BC5_0451_EF_WATCH=1).
# usage: python3 -I mkef451.py <src/kernel/eventFlag.cpp after mksy451.py> <out>
#
# The question (the top's u15 GO): does one Set of the job pool's event flag hand one job (one bit) to two workers?
# What BC5 does today (eventFlag.cpp of the shared kitS9, md5 3399e000, the same file as this kit's base):
# - Wait queues a waiter whose bits are not met (:176-215, exp 0448's ef448, BC5_0448_EVF_SETTIME on by default).
# - Set ORs the pattern in (:295), then walks the queue in order (:297-313). A met waiter gets the bits as they are,
#   its clear (all, or its own bits) is applied, and only then is the next waiter tested.
# - A waiter whose bits are already met at Wait takes them at once and clears (:263-275).
# - A single-waiter flag (attr 0x00 or 0x10, :383-387) refuses a second waiter with EPERM (:157-160, :433, :461).
#   AnyPS5 f145139 does the same (core/libs/prx/libkernel/EventFlag/src/EventFlag.cpp:128, :142).
# So a strictly serial Set is the default already; a fix "BC5_0451_EF_SERIAL" would change nothing and is not built.
# AnyPS5 decides at wake time instead (EventFlag.cpp:94-102 Set only notifies; :136-175 each waiter re-tests and
# consumes when it runs), where the first waiter to run takes a cleared bit.
#
# The catcher logs each flag's creation (name, attributes) and keeps a ring of events: a Set (pattern, bits before
# and after), each waiter it releases (the waiter's bits, wait and clear mode, the bits it saw, the bits after its
# clear, its thread), a waiter that took bits at Wait, and a Clear. Per flag it counts Sets that released two or more
# waiters, those with a clear mode, and those where two released clear-mode waiters wanted overlapping bits (one bit
# to two waiters). At the crash: the per-flag table, and every event of the last 300 ms on the flags the crashing
# thread used.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8").replace("\r\n", "\n")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub('#include <vector>\n\nnamespace Libs::LibKernel::EventFlag {\n',
    '#include <vector>\n'
    '#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ef451)\n'
    '#include <atomic>\n#include <cstring>\n#include <ctime>\n#include <sys/syscall.h>\n#include <unistd.h>\n#endif\n'
    '\nnamespace Libs::LibKernel::EventFlag {\n')

# the waiter's thread
sub("\t\tuint64_t  result   = 0;\n\t\tbool      released = false;\n\t};\n",
    "\t\tuint64_t  result   = 0;\n\t\tbool      released = false;\n\t\tint       tid      = 0; // exp 0451 (tag ef451)\n\t};\n")
# the flag's index in the catcher's table
sub("\tKYTY_CLASS_NO_COPY(KernelEventFlagPrivate);\n",
    "\tKYTY_CLASS_NO_COPY(KernelEventFlagPrivate);\n\n\tint m_ef451 = -1; // exp 0451 (tag ef451): this flag's row in the catcher's table\n")

CORE = r'''
#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ef451): see mkef451.py
static bool Ef451On() {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_EF_WATCH");
		const bool  b = (e != nullptr && e[0] == '1');
		if (b) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag ef451): BC5_0451_EF_WATCH=1 (event flags: creation, each Set and the "
			                     "waiters it releases, dumped at a crash)\n");
		}
		return b;
	}();
	return on;
}
static uint64_t Ef451Ns() {
	timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
}
struct Ef451Row {
	uint64_t              ef = 0;
	char                  name[32] {};
	uint32_t              attr = 0;
	std::atomic<uint64_t> sets {0}, rels {0}, takes {0}, clears {0}, multi {0}, multi_clear {0}, same_bit {0}, same_bit_noclear {0};
	std::atomic<uint64_t> rel_clear[3] {}, take_clear[3] {}; // by clear mode: none, all, bits
};
constexpr int                 kEf451Rows = 4096;
static Ef451Row               g_ef451_row[kEf451Rows];
static std::atomic<int>       g_ef451_nrow {0};
enum : uint8_t { kEf451Set = 0, kEf451Rel = 1, kEf451Take = 2, kEf451Clear = 3 };
struct Ef451Ev {
	uint64_t t;
	uint64_t ef;
	uint64_t a;
	uint64_t b;
	uint64_t c;
	int32_t  tid;
	uint8_t  kind;
	uint8_t  wait;
	uint8_t  clear;
	uint8_t  n;
};
constexpr uint32_t            kEf451Ring = 262144;
static Ef451Ev                g_ef451_ev[kEf451Ring];
static std::atomic<uint64_t>  g_ef451_nev {0};
static int Ef451Tid() {
	static thread_local int tid = 0;
	if (tid == 0) {
		tid = static_cast<int>(syscall(SYS_gettid));
	}
	return tid;
}
static void Ef451Rec(uint8_t kind, uint64_t ef, uint64_t a, uint64_t b, uint64_t c, int tid, int wait, int clear, int n) {
	const uint64_t k = g_ef451_nev.fetch_add(1, std::memory_order_relaxed);
	Ef451Ev&       e = g_ef451_ev[k % kEf451Ring];
	e.t              = Ef451Ns();
	e.ef             = ef;
	e.a              = a;
	e.b              = b;
	e.c              = c;
	e.tid            = tid;
	e.kind           = kind;
	e.wait           = static_cast<uint8_t>(wait);
	e.clear          = static_cast<uint8_t>(clear);
	e.n              = static_cast<uint8_t>(n > 255 ? 255 : n);
}
static Ef451Row* Ef451RowOf(int idx) {
	return (idx >= 0 && idx < kEf451Rows) ? &g_ef451_row[idx] : nullptr;
}
#endif

KernelEventFlagPrivate::~KernelEventFlagPrivate() {'''
sub("\nKernelEventFlagPrivate::~KernelEventFlagPrivate() {", CORE)

# a waiter that queues: its thread
sub("\t\tw.priority = m_fifo ? 0 : LibKernel::PthreadGetCurrentPriorityForKernel();\n",
    "\t\tw.priority = m_fifo ? 0 : LibKernel::PthreadGetCurrentPriorityForKernel();\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\t\tif (Ef451On()) {\n\t\t\tw.tid = Ef451Tid(); // exp 0451 (tag ef451)\n\t\t}\n"
    "#endif\n")

# a waiter whose bits are met at Wait takes them here
sub("\tupdate_timeout();\n\n\tswitch (clear_mode) {\n\t\tcase ClearMode::All: m_bits = 0; break;\n\t\tcase ClearMode::Bits: m_bits &= ~bits; break;\n\t\tcase ClearMode::None: break;\n\t}\n\n\treturn Result::Ok;\n}\n",
    "\tupdate_timeout();\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tconst uint64_t ef451_before = m_bits; // exp 0451 (tag ef451)\n"
    "#endif\n\n"
    "\tswitch (clear_mode) {\n\t\tcase ClearMode::All: m_bits = 0; break;\n\t\tcase ClearMode::Bits: m_bits &= ~bits; break;\n\t\tcase ClearMode::None: break;\n\t}\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tif (Ef451On()) { // exp 0451 (tag ef451): bits met at Wait (or Poll)\n"
    "\t\tif (auto* row = Ef451RowOf(m_ef451)) {\n\t\t\trow->takes.fetch_add(1, std::memory_order_relaxed);\n"
    "\t\t\trow->take_clear[static_cast<int>(clear_mode) % 3].fetch_add(1, std::memory_order_relaxed);\n\t\t}\n"
    "\t\tEf451Rec(kEf451Take, reinterpret_cast<uint64_t>(this), bits, ef451_before, m_bits, Ef451Tid(), static_cast<int>(wait_mode),\n"
    "\t\t         static_cast<int>(clear_mode), (ptr_micros != nullptr && micros == 0) ? 1 : 0);\n"
    "\t}\n"
    "#endif\n\n\treturn Result::Ok;\n}\n")

# Set: the pattern, each released waiter, the counts
sub("\tm_bits |= bits;\n\n\tif (Bc5EvfSetTime0448()) {",
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tconst bool     ef451_on     = Ef451On(); // exp 0451 (tag ef451)\n"
    "\tconst uint64_t ef451_before = m_bits;\n"
    "\tint            ef451_rel    = 0;\n"
    "\tint            ef451_relc   = 0;\n"
    "\tuint64_t       ef451_cbits  = 0; // the bits of the clear-mode waiters released so far\n"
    "\tuint64_t       ef451_nbits  = 0; // the same for waiters without a clear\n"
    "\tbool           ef451_same   = false;\n"
    "\tbool           ef451_samen  = false;\n"
    "#endif\n"
    "\tm_bits |= bits;\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tif (ef451_on) {\n\t\tEf451Rec(kEf451Set, reinterpret_cast<uint64_t>(this), bits, ef451_before, m_bits, Ef451Tid(), 0, 0,\n"
    "\t\t         static_cast<int>(m_ef448_queue.size()));\n\t}\n"
    "#endif\n\n\tif (Bc5EvfSetTime0448()) {")
sub("\t\t\tw->released = true;\n\t\t\tit          = m_ef448_queue.erase(it);\n\t\t}\n\t}\n",
    "\t\t\tw->released = true;\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\t\t\tif (ef451_on) { // exp 0451 (tag ef451)\n"
    "\t\t\t\tif (auto* row = Ef451RowOf(m_ef451)) {\n"
    "\t\t\t\t\trow->rel_clear[static_cast<int>(w->clear) % 3].fetch_add(1, std::memory_order_relaxed);\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (w->clear != ClearMode::None) {\n"
    "\t\t\t\t\tef451_same = ef451_same || (ef451_cbits & w->bits) != 0;\n"
    "\t\t\t\t\tef451_cbits |= w->bits;\n"
    "\t\t\t\t\tef451_relc++;\n"
    "\t\t\t\t} else {\n"
    "\t\t\t\t\tef451_samen = ef451_samen || (ef451_nbits & w->bits) != 0;\n"
    "\t\t\t\t\tef451_nbits |= w->bits;\n"
    "\t\t\t\t}\n"
    "\t\t\t\tEf451Rec(kEf451Rel, reinterpret_cast<uint64_t>(this), w->bits, w->result, m_bits, w->tid, static_cast<int>(w->wait),\n"
    "\t\t\t\t         static_cast<int>(w->clear), ef451_rel);\n"
    "\t\t\t\tef451_rel++;\n"
    "\t\t\t}\n"
    "#endif\n"
    "\t\t\tit          = m_ef448_queue.erase(it);\n\t\t}\n\t}\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tif (ef451_on) {\n"
    "\t\tif (auto* row = Ef451RowOf(m_ef451)) {\n"
    "\t\t\trow->sets.fetch_add(1, std::memory_order_relaxed);\n"
    "\t\t\trow->rels.fetch_add(static_cast<uint64_t>(ef451_rel), std::memory_order_relaxed);\n"
    "\t\t\tif (ef451_rel >= 2) {\n\t\t\t\trow->multi.fetch_add(1, std::memory_order_relaxed);\n\t\t\t}\n"
    "\t\t\tif (ef451_relc >= 2) {\n\t\t\t\trow->multi_clear.fetch_add(1, std::memory_order_relaxed);\n\t\t\t}\n"
    "\t\t\tif (ef451_same) {\n\t\t\t\trow->same_bit.fetch_add(1, std::memory_order_relaxed);\n\t\t\t}\n"
    "\t\t\tif (ef451_samen) {\n\t\t\t\trow->same_bit_noclear.fetch_add(1, std::memory_order_relaxed);\n\t\t\t}\n"
    "\t\t}\n\t}\n"
    "#endif\n")

# Clear
sub("\tm_bits &= bits;\n}\n",
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tconst uint64_t ef451_before = m_bits; // exp 0451 (tag ef451)\n"
    "#endif\n"
    "\tm_bits &= bits;\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tif (Ef451On()) {\n"
    "\t\tif (auto* row = Ef451RowOf(m_ef451)) {\n\t\t\trow->clears.fetch_add(1, std::memory_order_relaxed);\n\t\t}\n"
    "\t\tEf451Rec(kEf451Clear, reinterpret_cast<uint64_t>(this), bits, ef451_before, m_bits, Ef451Tid(), 0, 0, 0);\n"
    "\t}\n"
    "#endif\n}\n")

# creation
sub("\t*ef = new KernelEventFlagPrivate(std::string(name), single, fifo, init_pattern);\n",
    "\t*ef = new KernelEventFlagPrivate(std::string(name), single, fifo, init_pattern);\n"
    "#if !defined(BC5_LEAN) && defined(__linux__)\n"
    "\tif (Ef451On()) { // exp 0451 (tag ef451)\n"
    "\t\tconst int idx = g_ef451_nrow.fetch_add(1, std::memory_order_relaxed);\n"
    "\t\tif (idx < kEf451Rows) {\n"
    "\t\t\tEf451Row& row = g_ef451_row[idx];\n"
    "\t\t\trow.ef        = reinterpret_cast<uint64_t>(*ef);\n"
    "\t\t\trow.attr      = attr;\n"
    "\t\t\tstd::snprintf(row.name, sizeof(row.name), \"%s\", name);\n"
    "\t\t\t(*ef)->m_ef451 = idx;\n"
    "\t\t}\n"
    "\t\tif (idx < 512) {\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] ef451: create %p '%s' attr 0x%x (%s, %s) init 0x%llx\\n\", static_cast<void*>(*ef), name, attr,\n"
    "\t\t\t             single ? \"single waiter\" : \"multiple waiters\", fifo ? \"fifo\" : \"priority\",\n"
    "\t\t\t             static_cast<unsigned long long>(init_pattern));\n"
    "\t\t}\n"
    "\t}\n"
    "#endif\n")

# the dump, before the LIB_FUNC table's namespace ends: append at the end of the first namespace block
DUMP = r'''
#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ef451): the crash dump
extern "C" void bc5_ef451_crash(unsigned long fault) {
	if (!Ef451On()) {
		return;
	}
	static std::atomic<int> calls {0};
	const int               call = calls.fetch_add(1);
	const int               me   = Ef451Tid();
	const uint64_t          now  = Ef451Ns();
	std::fprintf(stderr, "[bc5] ef451: crash %d on tid %d fault 0x%lx at t %llu\n", call, me, fault, static_cast<unsigned long long>(now));
	if (call != 0) {
		return;
	}
	const int nr = std::min(g_ef451_nrow.load(), kEf451Rows);
	std::fprintf(stderr, "[bc5] ef451: %d flags; the ones with a Set (sets, released waiters, takes at Wait, clears, Sets releasing "
	                     ">=2, >=2 with a clear mode, one bit to two clear-mode waiters, overlapping bits without a clear)\n", nr);
	for (int i = 0; i < nr; i++) {
		const Ef451Row& r = g_ef451_row[i];
		if (r.sets.load() == 0 && r.takes.load() == 0) {
			continue;
		}
		std::fprintf(stderr, "[bc5] ef451: flag 0x%llx '%s' attr 0x%x sets %llu rels %llu takes %llu clears %llu multi %llu multi_clear %llu "
		                     "same_bit %llu same_bit_noclear %llu; released by clear none/all/bits %llu/%llu/%llu, took at Wait %llu/%llu/%llu\n",
		             static_cast<unsigned long long>(r.ef), r.name, r.attr, static_cast<unsigned long long>(r.sets.load()),
		             static_cast<unsigned long long>(r.rels.load()), static_cast<unsigned long long>(r.takes.load()),
		             static_cast<unsigned long long>(r.clears.load()), static_cast<unsigned long long>(r.multi.load()),
		             static_cast<unsigned long long>(r.multi_clear.load()), static_cast<unsigned long long>(r.same_bit.load()),
		             static_cast<unsigned long long>(r.same_bit_noclear.load()), static_cast<unsigned long long>(r.rel_clear[0].load()),
		             static_cast<unsigned long long>(r.rel_clear[1].load()), static_cast<unsigned long long>(r.rel_clear[2].load()),
		             static_cast<unsigned long long>(r.take_clear[0].load()), static_cast<unsigned long long>(r.take_clear[1].load()),
		             static_cast<unsigned long long>(r.take_clear[2].load()));
	}
	// the flags the crashing thread used in the last 2 s
	const uint64_t n    = g_ef451_nev.load();
	const uint64_t keep = std::min<uint64_t>(n, kEf451Ring);
	uint64_t       flags[16] {};
	int            nf   = 0;
	uint64_t       last = 0; // the crashing thread's last event; sy451's dump runs first and can outlast the window
	for (uint64_t k = 0; k < keep; k++) {
		const Ef451Ev& e = g_ef451_ev[(n - 1 - k) % kEf451Ring];
		if (e.tid == me && last == 0) {
			last = e.t;
		}
		if (last != 0 && e.t + 2000000000ull < last) {
			break;
		}
		if (e.tid == me && nf < 16 && std::find(flags, flags + nf, e.ef) == flags + nf) {
			flags[nf++] = e.ef;
		}
	}
	static const char* const kind[] = {"set", "rel", "take", "clear"};
	static const char* const wait[] = {"and", "or"};
	static const char* const clr[]  = {"none", "all", "bits"};
	uint32_t                 printed = 0;
	for (uint64_t k = keep; k > 0; k--) {
		const Ef451Ev& e = g_ef451_ev[(n - k) % kEf451Ring];
		if (e.t + 300000000ull < last || e.t > last + 50000000ull || std::find(flags, flags + nf, e.ef) == flags + nf) {
			continue;
		}
		if (printed++ >= 6000) {
			break;
		}
		std::fprintf(stderr, "[bc5] ef451:   t %llu %s flag 0x%llx tid %d bits 0x%llx saw 0x%llx after 0x%llx%s%s%s%s n %u\n",
		             static_cast<unsigned long long>(e.t), kind[e.kind & 3], static_cast<unsigned long long>(e.ef), e.tid,
		             static_cast<unsigned long long>(e.a), static_cast<unsigned long long>(e.b), static_cast<unsigned long long>(e.c),
		             (e.kind == kEf451Rel || e.kind == kEf451Take) ? " wait " : "",
		             (e.kind == kEf451Rel || e.kind == kEf451Take) ? wait[e.wait & 1] : "",
		             (e.kind == kEf451Rel || e.kind == kEf451Take) ? " clear " : "",
		             (e.kind == kEf451Rel || e.kind == kEf451Take) ? clr[e.clear < 3 ? e.clear : 0] : "", e.n);
	}
	std::fprintf(stderr, "[bc5] ef451: dump done (%d flags of the crashing thread, %u events from 300 ms before its last event at t %llu to "
	                     "50 ms after)\n", nf, printed, static_cast<unsigned long long>(last));
}
#endif

int KYTY_SYSV_ABI KernelCreateEventFlag('''
sub("\nint KYTY_SYSV_ABI KernelCreateEventFlag(", DUMP)

open(out, "wb").write(t.encode("utf-8"))
print("ef451: event-flag catcher (BC5_0451_EF_WATCH=1, normal only)")
