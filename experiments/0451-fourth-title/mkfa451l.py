# BC5 exp 0451 (tag fa451): failed allocations of the title's own allocators (u19, normal only).
# usage: python3 -I mkfa451l.py <src/loader/runtimeLinker.cpp after mkhd451l.py> <out>
#
# The top's u19 GO, item 3. The fourth title's eboot.bin imports malloc and std::_Xbad_alloc from its own libc.prx,
# and its other modules import calloc and the sceLibcMspace* calls. That code is the title's, not BC5's, so a failure
# there is only seen at the import. With BC5_0451_ALLOC_CATCH=1 the runtime linker binds each such import (by NID,
# names from the GPL-2.0 ps5rs stub list) to a small thunk. The thunk calls the real function and hands the result,
# the first four argument registers and the caller's return address to bc5_fa451_after(), which logs a failure: null
# with a non-zero size, a non-zero int result, or any call of std::_Xbad_alloc (logged before it; it throws, so that
# thunk jumps on and keeps no frame). Each failure also goes to exp 0412's ff412 (bc5_mem_firstfail_note), which
# prints the direct and flexible memory free totals at that moment when KYTY_BC5_MEM_FIRSTFAIL=1. ff412 itself covers
# the HLE kernel calls (sceKernelAllocate*/Map*/ReserveVirtualRange) with their callers. At a crash, the counts per
# call and the last 32 failures with their threads are printed.
# Not covered: allocators compiled into eboot.bin (a fios or pool allocator there makes no import call), and the
# title's mspace free totals (sceLibcMspaceMallocStats is title code; its struct is not known to BC5).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""static void RelocateRecord(uint32_t index, Elf64_Rela* r, Program* program, bool jmprela_table,
""", r"""#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag fa451): BC5_0451_ALLOC_CATCH=1, see mkfa451l.py
extern "C" void bc5_mem_firstfail_note(const char* call, int result, uint64_t a0, uint64_t a1, uint64_t a2, uint64_t a3); // memory.cpp (ff412)
namespace fa451 {
enum Rule : uint8_t { kNull0, kNull1, kNull2, kNullAny, kErr, kPre };
struct Fn {
	const char* nid;
	const char* name;
	Rule        rule; // kNullN: null with argument N (the size) non-zero; kNullAny: null; kErr: int != 0; kPre: every call
};
static const Fn kFns[] = {
    {"gQX+4GDQjpM", "malloc", kNull0},
    {"2X5agFjKxMc", "calloc", kNullAny},
    {"Y7aJ1uydPMo", "realloc", kNull1},
    {"Ujf3KzMvRmI", "memalign", kNull1},
    {"2Btkg8k24Zg", "aligned_alloc", kNull1},
    {"OGybVuPAhAY", "reallocalign", kNull1},
    {"cVSk9y8URbc", "posix_memalign", kErr},
    {"OJjm-QOIHlI", "sceLibcMspaceMalloc", kNull1},
    {"LYo3GhIlB38", "sceLibcMspaceCalloc", kNullAny},
    {"gigoVHZvVPE", "sceLibcMspaceRealloc", kNull2},
    {"iF1iQHzxBJU", "sceLibcMspaceMemalign", kNull2},
    {"qWESlyXMI3E", "sceLibcMspacePosixMemalign", kErr},
    {"p6lrRW8-MLY", "sceLibcMspaceReallocalign", kNull2},
    {"-hn1tcVHq5Q", "sceLibcMspaceCreate", kNullAny},
    {"eT2UsmTewbU", "std::_Xbad_alloc", kPre},
    {"Q07J7XpvhrU", "sceAmprAmmGiveDirectMemory", kErr},
    {"mL8NDH86iQI", "sceKernelMapNamedFlexibleMemory", kErr},
};
constexpr int kN = static_cast<int>(sizeof(kFns) / sizeof(kFns[0]));
struct Ev {
	uint64_t ns, ret, a[4], ra;
	int      tid, fn;
	char     thr[16];
};
constexpr uint32_t           kRing = 4096;
static Ev                    g_ev[kRing];
static std::atomic<uint64_t> g_nev {0};
static std::atomic<uint64_t> g_calls[kN];
static std::atomic<uint64_t> g_fails[kN];
static bool On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_ALLOC_CATCH");
		const bool  b = e != nullptr && e[0] == '1';
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag fa451): BC5_0451_ALLOC_CATCH=1 (the title's allocation imports are wrapped; failures logged)\n");
		return b;
	}();
	return v;
}
static uint64_t Ns() {
	struct timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
}
static void Note(int id, uint64_t ret, const uint64_t* sv, uint64_t ra, const char* why) {
	const Fn& f = kFns[id];
	Ev        e {};
	e.ns  = Ns();
	e.ret = ret;
	e.a[0] = sv[3], e.a[1] = sv[2], e.a[2] = sv[1], e.a[3] = sv[0]; // rdi rsi rdx rcx (pushed in that order)
	e.ra  = ra;
	e.tid = static_cast<int>(syscall(SYS_gettid));
	e.fn  = id;
	pthread_getname_np(pthread_self(), e.thr, sizeof(e.thr));
	const uint64_t n = g_nev.fetch_add(1, std::memory_order_acq_rel);
	g_ev[n % kRing]  = e;
	g_fails[id].fetch_add(1, std::memory_order_relaxed);
	if (n < 64 || (n & (n + 1)) == 0) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag fa451): failure %llu: %s (%s) %s 0x%llx; args 0x%llx 0x%llx 0x%llx 0x%llx; caller 0x%llx; '%s' tid %d; monotonic %llu ns\n",
		             static_cast<unsigned long long>(n + 1), f.name, f.nid, why, static_cast<unsigned long long>(ret), static_cast<unsigned long long>(e.a[0]),
		             static_cast<unsigned long long>(e.a[1]), static_cast<unsigned long long>(e.a[2]), static_cast<unsigned long long>(e.a[3]),
		             static_cast<unsigned long long>(ra), e.thr, e.tid, static_cast<unsigned long long>(e.ns));
	}
	bc5_mem_firstfail_note(f.name, static_cast<int>(ret), e.a[0], e.a[1], e.a[2], e.a[3]);
}
// called by the thunks; sv: rcx, rdx, rsi, rdi as saved by the thunk; ra: the caller's return address
extern "C" void KYTY_SYSV_ABI bc5_fa451_after(uint64_t id, uint64_t ret, const uint64_t* sv, uint64_t ra) {
	if (id >= static_cast<uint64_t>(kN)) return;
	const int i = static_cast<int>(id);
	g_calls[i].fetch_add(1, std::memory_order_relaxed);
	const uint64_t a0 = sv[3], a1 = sv[2], a2 = sv[1];
	switch (kFns[i].rule) {
		case kNull0: if (ret == 0 && a0 != 0) Note(i, ret, sv, ra, "returned null for size"); break;
		case kNull1: if (ret == 0 && a1 != 0) Note(i, ret, sv, ra, "returned null for size"); break;
		case kNull2: if (ret == 0 && a2 != 0) Note(i, ret, sv, ra, "returned null for size"); break;
		case kNullAny: if (ret == 0) Note(i, ret, sv, ra, "returned null"); break;
		case kErr: if (static_cast<uint32_t>(ret) != 0) Note(i, ret, sv, ra, "returned error"); break;
		case kPre: Note(i, 0, sv, ra, "was called (it throws std::bad_alloc)"); break;
	}
}
static std::mutex                       g_mu;
static std::vector<std::pair<uint64_t, uint64_t>> g_made; // (target, thunk)
static uint64_t                         g_page = 0, g_off = 0;
// a thunk that calls `target` and then bc5_fa451_after(id, rax, saved args, return address), or, for kPre, calls
// bc5_fa451_after first and then jumps to `target`
static uint64_t Wrap(const std::string& name, SymbolType type, uint64_t target) {
	if (type != SymbolType::Func || target == 0 || !On()) return target;
	int id = -1;
	for (int i = 0; i < kN; i++) {
		if ((name.size() >= 11 && name.compare(0, 11, kFns[i].nid) == 0 && (name.size() == 11 || name[11] == '#' || name[11] == '[')) || name == kFns[i].name) id = i;
	}
	static std::atomic<int> seen {0}; // the names as the linker gives them, for the first few resolved functions
	if (id < 0 && seen.fetch_add(1) < 4) std::fprintf(stderr, "[bc5] exp 0451 (tag fa451): a resolved function's name looks like '%s'\n", name.c_str());
	if (id < 0) return target;
	std::lock_guard g(g_mu);
	for (const auto& [tg, th]: g_made) {
		if (tg == target) return th;
	}
	constexpr uint64_t kSize = 96, kPage = 0x10000;
	if (g_page == 0 || g_off + kSize > kPage) {
		g_page = Libs::LibKernel::Memory::AllocateRuntimeMemory(0, kPage, Common::VirtualMemory::Mode::ExecuteReadWrite, "fa451_thunk");
		g_off  = 0;
		if (g_page == 0) return target;
	}
	uint8_t*   c = reinterpret_cast<uint8_t*>(g_page + g_off);
	uint32_t   p = 0;
	const auto b = [&](std::initializer_list<uint8_t> v) {
		for (const uint8_t x: v) c[p++] = x;
	};
	const auto q = [&](uint64_t v) {
		std::memcpy(c + p, &v, 8);
		p += 8;
	};
	const uint64_t logger = reinterpret_cast<uint64_t>(&bc5_fa451_after);
	b({0x55, 0x48, 0x89, 0xe5, 0x57, 0x56, 0x52, 0x51}); // push rbp; mov rbp,rsp; push rdi; push rsi; push rdx; push rcx
	if (kFns[id].rule == kPre) {
		b({0x48, 0xbf}), q(static_cast<uint64_t>(id));   // mov rdi, id
		b({0x31, 0xf6});                                // xor esi, esi
		b({0x48, 0x8d, 0x55, 0xe0});                    // lea rdx, [rbp-0x20]
		b({0x48, 0x8b, 0x4d, 0x08});                    // mov rcx, [rbp+8]
		b({0x48, 0xb8}), q(logger), b({0xff, 0xd0});    // rax = logger; call rax
		b({0x59, 0x5a, 0x5e, 0x5f, 0x5d});              // pop rcx; pop rdx; pop rsi; pop rdi; pop rbp
		b({0x48, 0xb8}), q(target), b({0xff, 0xe0});    // rax = target; jmp rax
	} else {
		b({0x48, 0xb8}), q(target), b({0xff, 0xd0});    // rax = target; call rax
		b({0x50, 0x50});                                // push rax; push rax (keeps rsp 16-aligned)
		b({0x48, 0xbf}), q(static_cast<uint64_t>(id));   // mov rdi, id
		b({0x48, 0x89, 0xc6});                          // mov rsi, rax
		b({0x48, 0x8d, 0x55, 0xe0});                    // lea rdx, [rbp-0x20]
		b({0x48, 0x8b, 0x4d, 0x08});                    // mov rcx, [rbp+8]
		b({0x48, 0xb8}), q(logger), b({0xff, 0xd0});    // rax = logger; call rax
		b({0x58, 0x58, 0xc9, 0xc3});                    // pop rax; pop rax; leave; ret
	}
	EXIT_NOT_IMPLEMENTED(p > kSize);
	Common::VirtualMemory::FlushInstructionCache(reinterpret_cast<uint64_t>(c), p);
	const uint64_t th = reinterpret_cast<uint64_t>(c);
	g_off += kSize;
	g_made.emplace_back(target, th);
	std::fprintf(stderr, "[bc5] exp 0451 (tag fa451): %s (%s) wrapped: 0x%016llx -> thunk 0x%016llx\n", kFns[id].name, kFns[id].nid,
	             static_cast<unsigned long long>(target), static_cast<unsigned long long>(th));
	return th;
}
} // namespace fa451
extern "C" void bc5_fa451_crash() {
	if (!fa451::On()) return;
	static std::atomic<int> once {0};
	if (once.fetch_add(1) != 0) return;
	const uint64_t n = fa451::g_nev.load(std::memory_order_acquire);
	std::fprintf(stderr, "[bc5] exp 0451 (tag fa451): at the crash: %llu failures in all; monotonic now %llu ns\n", static_cast<unsigned long long>(n),
	             static_cast<unsigned long long>(fa451::Ns()));
	for (int i = 0; i < fa451::kN; i++) {
		const uint64_t c = fa451::g_calls[i].load(), f = fa451::g_fails[i].load();
		if (c != 0 || f != 0) {
			std::fprintf(stderr, "[bc5] exp 0451 (tag fa451):   %s: %llu calls, %llu failed\n", fa451::kFns[i].name, static_cast<unsigned long long>(c),
			             static_cast<unsigned long long>(f));
		}
	}
	const uint64_t from = n > 32 ? n - 32 : 0;
	for (uint64_t j = std::max(from, n > fa451::kRing ? n - fa451::kRing : 0); j < n; j++) {
		const fa451::Ev& e = fa451::g_ev[j % fa451::kRing];
		std::fprintf(stderr, "[bc5] exp 0451 (tag fa451):   failure %llu: %s -> 0x%llx; args 0x%llx 0x%llx 0x%llx 0x%llx; caller 0x%llx; '%s' tid %d; monotonic %llu ns\n",
		             static_cast<unsigned long long>(j + 1), fa451::kFns[e.fn].name, static_cast<unsigned long long>(e.ret), static_cast<unsigned long long>(e.a[0]),
		             static_cast<unsigned long long>(e.a[1]), static_cast<unsigned long long>(e.a[2]), static_cast<unsigned long long>(e.a[3]),
		             static_cast<unsigned long long>(e.ra), e.thr, e.tid, static_cast<unsigned long long>(e.ns));
	}
}
#endif

static void RelocateRecord(uint32_t index, Elf64_Rela* r, Program* program, bool jmprela_table,
""")
sub("""	if (ri.resolved) {
		patched = PatchGuestMemory64(ri.vaddr, ri.value);
	} else {""", """	if (ri.resolved) {
#if !defined(BC5_LEAN) && defined(__linux__)
		patched = PatchGuestMemory64(ri.vaddr, fa451::Wrap(ri.name, ri.type, ri.value)); // exp 0451 (tag fa451)
#else
		patched = PatchGuestMemory64(ri.vaddr, ri.value);
#endif
	} else {""")
sub("""extern "C" void bc5_hd451_crash(unsigned long rdx, unsigned long rsi); // libAmpr.cpp, exp 0451 (tag hd451)
""", """extern "C" void bc5_hd451_crash(unsigned long rdx, unsigned long rsi); // libAmpr.cpp, exp 0451 (tag hd451)
extern "C" void bc5_fa451_crash(); // below, exp 0451 (tag fa451)
#if defined(__linux__)
#include <pthread.h>     // exp 0451 (tag fa451)
#include <sys/syscall.h> // exp 0451 (tag fa451)
#include <time.h>        // exp 0451 (tag fa451)
#include <unistd.h>      // exp 0451 (tag fa451)
#endif
""")
sub("""		bc5_hd451_crash(static_cast<unsigned long>(info->rdx), static_cast<unsigned long>(info->rsi)); // exp 0451 (tag hd451)
""", """		bc5_fa451_crash(); // exp 0451 (tag fa451)
		bc5_hd451_crash(static_cast<unsigned long>(info->rdx), static_cast<unsigned long>(info->rsi)); // exp 0451 (tag hd451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("fa451l: the title's allocation imports are wrapped")
