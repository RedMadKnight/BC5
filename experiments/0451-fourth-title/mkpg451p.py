# BC5 exp 0451 (tag pg451): the write watch follows the object (u17, normal only). See mkpg451.py.
# usage: python3 -I mkpg451p.py <src/kernel/pthread.cpp after mksy451.py> <out>
# BC5_0451_SYNC_WFOLLOW=1 without BC5_0451_SYNC_WADDR arms two watches on two words of BC5's own at each guest thread's
# start. bc5_wp451_retarget (called by libAmpr's follow poller) moves every armed breakpoint to the new addresses with
# PERF_EVENT_IOC_MODIFY_ATTRIBUTES; threads started later arm on the new addresses. Each hit records the address the
# watch had when the hit was drained.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8").replace("\r\n", "\n")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# follow mode: two placeholder words until the first move
sub("""		for (int i = 0; i < k; i++) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag wp451): write watch %d on 0x%llx (8 bytes), every guest thread\\n", i,""",
    """		const char* fw = std::getenv("BC5_0451_SYNC_WFOLLOW"); // exp 0451 (tag pg451): placeholders until libAmpr moves the watch
		if (k == 0 && fw != nullptr && fw[0] == '1') {
			static uint64_t placeholder[2] = {0, 0};
			g_wp451_addr[0] = reinterpret_cast<uint64_t>(&placeholder[0]);
			g_wp451_addr[1] = reinterpret_cast<uint64_t>(&placeholder[1]);
			k               = 2;
			std::fprintf(stderr, "[bc5] exp 0451 (tag pg451): BC5_0451_SYNC_WFOLLOW=1 (the write watch follows the object; placeholders until then)\\n");
		}
		for (int i = 0; i < k; i++) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag wp451): write watch %d on 0x%llx (8 bytes), every guest thread\\n", i,""")
# the hit keeps the address
sub("""struct Wp451Hit {
	uint64_t ns;
	uint64_t ip;
	uint64_t val;""", """struct Wp451Hit {
	uint64_t ns;
	uint64_t ip;
	uint64_t addr; // exp 0451 (tag pg451): the watch's address when drained
	uint64_t val;""")
sub("""				hit.val            = 0;
				Sy451Read8(g_wp451_addr[b->widx], &hit.val);""", """				hit.val            = 0;
				hit.addr           = g_wp451_addr[b->widx];
				Sy451Read8(g_wp451_addr[b->widx], &hit.val);""")
sub("""			std::fprintf(stderr, "[bc5] wp451: hit t %llu tid %d watch %d ip 0x%llx value@drain 0x%llx\\n",
			             static_cast<unsigned long long>(h.ns), h.tid, h.widx, static_cast<unsigned long long>(h.ip),
			             static_cast<unsigned long long>(h.val));""", """			std::fprintf(stderr, "[bc5] wp451: hit t %llu tid %d watch %d addr 0x%llx ip 0x%llx value@drain 0x%llx\\n",
			             static_cast<unsigned long long>(h.ns), h.tid, h.widx, static_cast<unsigned long long>(h.addr),
			             static_cast<unsigned long long>(h.ip), static_cast<unsigned long long>(h.val));""")
# the move
sub("""// --- sy451: the per-thread ring
""", """extern "C" void bc5_wp451_retarget(unsigned long long a0, unsigned long long a1) { // exp 0451 (tag pg451)
	if (Wp451Addrs() < 2 || (a0 & 7u) != 0 || (a1 & 7u) != 0) {
		return;
	}
	g_wp451_addr[0] = a0;
	g_wp451_addr[1] = a1;
	static std::atomic<int> errors {0};
	int                     moved = 0;
	const int               nb    = std::min(g_wp451_nbuf.load(std::memory_order_acquire), kWp451MaxBuf);
	for (int i = 0; i < nb; i++) {
		Wp451Buf* b = g_wp451_buf[i].load(std::memory_order_acquire);
		if (b == nullptr || b->widx > 1) {
			continue;
		}
		perf_event_attr a {};
		a.type           = PERF_TYPE_BREAKPOINT;
		a.size           = sizeof(a);
		a.bp_type        = HW_BREAKPOINT_W;
		a.bp_addr        = g_wp451_addr[b->widx];
		a.bp_len         = HW_BREAKPOINT_LEN_8;
		a.sample_period  = 1;
		a.sample_type    = PERF_SAMPLE_IP | PERF_SAMPLE_TID | PERF_SAMPLE_TIME;
		a.exclude_kernel = 1;
		a.exclude_hv     = 1;
		a.use_clockid    = 1;
		a.clockid        = CLOCK_MONOTONIC;
		if (ioctl(b->fd, PERF_EVENT_IOC_MODIFY_ATTRIBUTES, &a) == 0) {
			moved++;
		} else if (errors.fetch_add(1, std::memory_order_relaxed) < 8) {
			std::fprintf(stderr, "[bc5] pg451: moving watch %d of tid %d failed: errno %d\\n", b->widx, b->tid, errno);
		}
	}
	std::fprintf(stderr, "[bc5] pg451: write watch moved to 0x%llx and 0x%llx on %d breakpoints\\n", a0, a1, moved);
}

// --- sy451: the per-thread ring
""")
sub("#include <sys/mman.h>\n", "#include <sys/mman.h>\n#include <sys/ioctl.h> // exp 0451 (tag pg451)\n")
open(out, "wb").write(t.encode("utf-8"))
print("pg451p: the write watch can follow the object")
