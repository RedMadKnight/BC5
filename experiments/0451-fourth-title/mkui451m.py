# BC5 exp 0451 (tag ui451): u29k's memory.cpp part (normal and lean), after the earlier memory.cpp patches.
# usage: python3 -I mkui451m.py <src/kernel/memory.cpp> <out>
#
# Where an AMM Unmap's 15.6 ms goes (u29j). Read from the source, to be measured in u29k:
#   - Unmap calls KernelMunmap. KernelReserveVirtualRange with FIXED does the same work; it is MapAsPrt's zero pages,
#     and AllocatePaForPrt's map over a reserved range takes the same path.
#   - KernelMunmap calls UnmapGpuRange while it holds the guest memory lock (g_memory_operation_mutex).
#   - UnmapGpuRange calls GpuResourceManager::UnmapMemory (KytyPlus src/graphics/host_gpu/renderer/cache/
#     gpuResourceManager.cpp:57-87). That makes a SendCommandSync round trip to the kyty-gpu thread, and the thread's
#     loop is paced by the presenter.
# In direct mode that call's Vulkan flush is already left out (exp 0156, the bc5_direct test there). What is left is
# the wait for the GPU thread's turn plus its cache bookkeeping:
#   - BufferCache::UnmapMemory and TextureCache::UnmapMemory, whose caches hold only the presentation's resources in
#     direct mode; TextureCache calls m_scheduler.Finish() only when an image lies in the range;
#   - the page manager's OnGpuUnmap;
#   - the mapped-range set.
# There is no whole-GPU idle wait on this path, no TLB flush and no VA ioctl. The direct backend's GPU mappings
# follow the host's own maps through sync_mappings at the next submit; they do not come through here.
#
# ui451 (BC5_0451_UNMAP_NOIDLE=1 in direct mode, default off):
#   - the GPU-side notices (UnmapGpuRange, and a MapGpuRange made while unmap notices are pending) go to one ordered
#     queue, served by a host thread of their own (bc5-gpumap);
#   - so neither the guest memory lock holder nor the AMM command waits for the GPU thread's turn.
# Why this is safe:
#   (1) The order of map and unmap notices is kept: one FIFO, and a map goes into the FIFO while anything is
#       pending.
#   (2) The memory manager's own state (ranges, backing, host maps) still changes at once, under its lock, as
#       before.
#   (3) In direct mode the guest's GPU work runs through the backend, whose mappings do not depend on these notices.
#   (4) On the PS5 an AMM unmap does not wait for a renderer thread.
# Open (TODO(verify)): whether a presentation image ever lies in an AMM range unmapped this way. The deferred notice
# then deletes it after the unmap, not during it.
# Measured (normal, BC5_0451_AMM_FAIL=1): each deferred notice's time on bc5-gpumap (the old wait) and the queue
# depth, as a line every 10 s.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("#include <thread>\n", "#include <thread>\n#include <condition_variable> // exp 0451 (tag ui451)\n#include <deque>              // exp 0451 (tag ui451)\n#include <pthread.h>          // exp 0451 (tag ui451): the thread name\n")

UI = r"""static Graphics::GpuResourceManager& GetGpuResources() {
	EXIT_IF(g_gpu_resources == nullptr);
	return *g_gpu_resources;
}

// exp 0451 (tag ui451): see mkui451m.py
namespace ui451 {
static bool on() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_UNMAP_NOIDLE");
		const char* m = std::getenv("BC5_GC_MODE");
		const bool  v = e != nullptr && e[0] == '1' && e[1] == 0 && m != nullptr && std::strcmp(m, "direct") == 0;
		if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag ui451): BC5_0451_UNMAP_NOIDLE=1 (the GPU-side map and unmap notices go to bc5-gpumap in order; no guest call waits for the GPU thread's turn)\n");
		return v;
	}();
	return b;
}
struct Notice {
	bool     map;
	uint64_t va, size;
};
static std::mutex              mu;
static std::condition_variable cv;
static std::deque<Notice>      q;
static size_t                  busy = 0; // notices taken by the thread and not yet done (under mu)
static std::once_flag          once;
#ifndef BC5_LEAN
static std::atomic<uint64_t> n_unmap {0}, n_map {0}, ns_sum {0}, ns_max {0}, depth_max {0};
static std::atomic<int64_t>  last_line {0};
static bool                  timed() {
	static const bool b = [] {
		const char* e = std::getenv("BC5_0451_AMM_FAIL");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return b;
}
static int64_t now_ns() { return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
#endif
static void thread_main() {
	pthread_setname_np(pthread_self(), "bc5-gpumap");
	std::unique_lock lk(mu);
	for (;;) {
		cv.wait(lk, [] { return !q.empty(); });
		const Notice n = q.front();
		q.pop_front();
		busy++;
		lk.unlock();
#ifndef BC5_LEAN
		const int64_t t0 = timed() ? now_ns() : 0;
#endif
		if (n.map) {
			GetGpuResources().MapMemory(n.va, n.size);
		} else {
			GetGpuResources().UnmapMemory(n.va, n.size);
		}
#ifndef BC5_LEAN
		if (t0 != 0) {
			const uint64_t d = static_cast<uint64_t>(now_ns() - t0);
			(n.map ? n_map : n_unmap)++, ns_sum += d;
			for (uint64_t o = ns_max.load(); d > o && !ns_max.compare_exchange_weak(o, d);) {}
			const int64_t now = now_ns();
			int64_t       last = last_line.load();
			if (now - last >= 10'000'000'000LL && last_line.compare_exchange_strong(last, now)) {
				const uint64_t k = n_map.load() + n_unmap.load();
				std::fprintf(stderr, "[bc5] exp 0451 (tag ui451): GPU-side notices done on bc5-gpumap: %" PRIu64 " unmaps, %" PRIu64 " maps; each took avg %.2f ms, max %.2f ms (the wait a guest call made before); deepest queue %" PRIu64 "\n",
				             n_unmap.load(), n_map.load(), k == 0 ? 0.0 : static_cast<double>(ns_sum.load()) / 1e6 / static_cast<double>(k), static_cast<double>(ns_max.load()) / 1e6, depth_max.load());
			}
		}
#endif
		lk.lock();
		busy--;
	}
}
static void push(bool map, uint64_t va, uint64_t size) { // caller holds the memory operation lock: the order is the callers' order
	std::call_once(once, [] { std::thread(thread_main).detach(); });
	{
		std::lock_guard lk(mu);
		q.push_back(Notice {map, va, size});
#ifndef BC5_LEAN
		for (uint64_t d = q.size(), o = depth_max.load(); d > o && !depth_max.compare_exchange_weak(o, d);) {}
#endif
	}
	cv.notify_one();
}
static bool pending() {
	std::lock_guard lk(mu);
	return !q.empty() || busy != 0;
}
} // namespace ui451
"""
sub("""static Graphics::GpuResourceManager& GetGpuResources() {
	EXIT_IF(g_gpu_resources == nullptr);
	return *g_gpu_resources;
}
""", UI)

sub("""static void MapGpuRange(uint64_t vaddr, uint64_t size) {
	if (g_gpu_resources == nullptr || !IsGpuAddressRange(vaddr, size)) {
		return;
	}
	GetGpuResources().MapMemory(vaddr, size);
}

static void UnmapGpuRange(uint64_t vaddr, uint64_t size) {
	if (g_gpu_resources == nullptr || !IsGpuAddressRange(vaddr, size)) {
		return;
	}
	GetGpuResources().UnmapMemory(vaddr, size);
}
""", """static void MapGpuRange(uint64_t vaddr, uint64_t size) {
	if (g_gpu_resources == nullptr || !IsGpuAddressRange(vaddr, size)) {
		return;
	}
	if (ui451::on() && ui451::pending()) { // exp 0451 (tag ui451): behind the unmap notices still queued, in order
		ui451::push(true, vaddr, size);
		return;
	}
	GetGpuResources().MapMemory(vaddr, size);
}

static void UnmapGpuRange(uint64_t vaddr, uint64_t size) {
	if (g_gpu_resources == nullptr || !IsGpuAddressRange(vaddr, size)) {
		return;
	}
	if (ui451::on()) { // exp 0451 (tag ui451): no guest call waits for the GPU thread's turn
		ui451::push(false, vaddr, size);
		return;
	}
	GetGpuResources().UnmapMemory(vaddr, size);
}
""")
open(out, "wb").write(t.encode("utf-8"))
print("ui451m: GPU-side map/unmap notices on bc5-gpumap in order (BC5_0451_UNMAP_NOIDLE=1, direct mode)")
