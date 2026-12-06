# BC5 exp 0451 (tag hd451): one write watch moves on its own (u18, normal only). See mkhd451.py.
# usage: python3 -I mkhd451p.py <src/kernel/pthread.cpp after mkpg451p.py> <out>
# With BC5_0451_ARM_READ set and one address in BC5_0451_SYNC_WADDR (the holder), a second watch starts on a placeholder
# word; bc5_wp451_retarget1 moves one watch (by index) on every armed thread.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8").replace("\r\n", "\n")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""		for (int i = 0; i < k; i++) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag wp451): write watch %d on 0x%llx (8 bytes), every guest thread\\n", i,""",
    """		const char* ar = std::getenv("BC5_0451_ARM_READ"); // exp 0451 (tag hd451): a second watch for the armed read
		if (k == 1 && ar != nullptr && ar[0] != 0) {
			static uint64_t placeholder1 = 0;
			g_wp451_addr[1] = reinterpret_cast<uint64_t>(&placeholder1);
			k               = 2;
		}
		for (int i = 0; i < k; i++) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag wp451): write watch %d on 0x%llx (8 bytes), every guest thread\\n", i,""")
sub("""// --- sy451: the per-thread ring
""", """extern "C" void bc5_wp451_retarget1(int widx, unsigned long long a) { // exp 0451 (tag hd451)
	if (widx < 0 || widx >= Wp451Addrs() || (a & 7u) != 0) {
		return;
	}
	g_wp451_addr[widx] = a;
	static std::atomic<int> errors {0};
	int                     moved = 0;
	const int               nb    = std::min(g_wp451_nbuf.load(std::memory_order_acquire), kWp451MaxBuf);
	for (int i = 0; i < nb; i++) {
		Wp451Buf* b = g_wp451_buf[i].load(std::memory_order_acquire);
		if (b == nullptr || b->widx != widx) {
			continue;
		}
		perf_event_attr at {};
		at.type           = PERF_TYPE_BREAKPOINT;
		at.size           = sizeof(at);
		at.bp_type        = HW_BREAKPOINT_W;
		at.bp_addr        = a;
		at.bp_len         = HW_BREAKPOINT_LEN_8;
		at.sample_period  = 1;
		at.sample_type    = PERF_SAMPLE_IP | PERF_SAMPLE_TID | PERF_SAMPLE_TIME;
		at.exclude_kernel = 1;
		at.exclude_hv     = 1;
		at.use_clockid    = 1;
		at.clockid        = CLOCK_MONOTONIC;
		if (ioctl(b->fd, PERF_EVENT_IOC_MODIFY_ATTRIBUTES, &at) == 0) {
			moved++;
		} else if (errors.fetch_add(1, std::memory_order_relaxed) < 8) {
			std::fprintf(stderr, "[bc5] hd451: moving watch %d of tid %d failed: errno %d\\n", widx, b->tid, errno);
		}
	}
	static std::atomic<int> lines {0};
	if (lines.fetch_add(1) < 64) {
		std::fprintf(stderr, "[bc5] hd451: write watch %d moved to 0x%llx on %d breakpoints\\n", widx, a, moved);
	}
}

// --- sy451: the per-thread ring
""")
open(out, "wb").write(t.encode("utf-8"))
print("hd451p: one write watch can move on its own")
