#!/usr/bin/env python3
# bake 0448f kitRz (tags ta448, wt448): two catchers, normal build only, off by default, for the first title's
# "Access to Invalid Handle" assertion (eboot+0x4be40c8, `int $0x41` after the title's own assert report; normal runs
# za-NW1-001907 at 186 s on kitRw and za-NW1-023232 at 198 s on kitRy; notes/e448/nb448/smoke/assert-4be40c8.md). The
# title's handle list for an object was empty; which subsystem the object belongs to, and which emulator result came
# before it, are not known.
# Four files of the shared tree change (the tree as rebuilt from KytyPlus f266548 + series 0001-0006 + 0007 of bake
# 0448f (b), checked against the (k) pins: unit 0af37a7e, switch_defaults 34d9977f, videoOut 64dbbe93, libAmpr 81b28ae4;
# kitRw and kitRy changed only the unit and libAmpr):
#   src/loader/runtimeLinker.cpp d3541aed, src/kernel/pthread.cpp f1ff5b6e, src/kernel/semaphore.cpp be766529,
#   src/kernel/eventQueue.cpp 3c0b776d.
# - ta448 (BC5_0448_TITLE_ASSERT=1, runtimeLinker.cpp): at a guest exception whose instruction is `int $0x41` (cd 41),
#   the title's assertion trap, every register and the first 32 stack words that point at an object whose first word is
#   a vtable inside a loaded program get one line: the vtable's program and offset, and the class name from the
#   object's RTTI (vtable[-1] -> type_info -> its name, read in the live process, demangled). The object one level in
#   (its word at +8) is named too: the asserting function works on `this->[8]`.
# - wt448 (BC5_0448_WAIT_TRACE=<from_s>,<to_s>, seconds since the emulator's start; pthread.cpp holds the ring): inside
#   that window, every wait the emulator ends with a timeout (pthread mutex/rwlock/cond timed waits, a kernel semaphore
#   wait, an event-queue wait with a timeout other than 0), and every thread create and join, go into a ring of 2048
#   events (time, what, a value, the guest return address, the host thread's name); the ring is written to the crash
#   log at a guest exception. Outside the window: one atomic load and a clock read per such call.
# Lean: both compile out (BC5_LEAN); the ring's two C functions are empty there.
#   mktree448z.py <tree dir> <out dir>      (writes out/runtimeLinker.cpp, pthread.cpp, semaphore.cpp, eventQueue.cpp)
import hashlib, os, sys

T, O = sys.argv[1], sys.argv[2]
os.makedirs(O, exist_ok=True)


def load(rel, want):
    raw = open(os.path.join(T, rel), 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (rel, 'not ' + want)
    return raw.decode('utf-8', 'surrogateescape')


def save(name, s):
    out = s.encode('utf-8', 'surrogateescape')
    open(os.path.join(O, name), 'wb').write(out)
    print(os.path.join(O, name), hashlib.md5(out).hexdigest()[:8])


def rep(s, a, b, count=1):
    # some of the tree's files keep CRLF line ends (as in KytyPlus upstream): match and write in the file's own form
    lf, crlf = chr(10), chr(13) + chr(10)
    if s.count(a) == 0 and s.count(a.replace(lf, crlf)) == count:
        a, b = a.replace(lf, crlf), b.replace(lf, crlf)
    assert s.count(a) == count, (a[:80], s.count(a))
    return s.replace(a, b)


NOTE = 'bc5_wt448_note(__func__, 0, reinterpret_cast<uint64_t>(__builtin_return_address(0))); // exp 0448 (tag wt448)'

# ---- pthread.cpp: the ring, and the notes ----
p = load('src/kernel/pthread.cpp', 'f1ff5b6e')
p = rep(p, '''#ifdef pthread_attr_getguardsize
#undef pthread_attr_getguardsize
#endif
''', r'''#ifdef pthread_attr_getguardsize
#undef pthread_attr_getguardsize
#endif

// exp 0448 (tag wt448): see mktree448z.py. BC5_0448_WAIT_TRACE=<from_s>,<to_s> (normal only).
#ifndef BC5_LEAN
namespace {
struct Wt448Ev {
	uint64_t    t_ns = 0, a = 0, ret = 0;
	const char* what = nullptr;
	char        thread[16] = {};
};
Wt448Ev                     g_wt448[2048];
std::atomic<uint64_t>       g_wt448_n {0};
const auto                  g_wt448_t0 = std::chrono::steady_clock::now();
struct Wt448Win {
	uint64_t from_ns = 0, to_ns = 0;
	bool     on      = false;
};
const Wt448Win& wt448_win() {
	static const Wt448Win w = [] {
		Wt448Win    r;
		const char* e = std::getenv("BC5_0448_WAIT_TRACE");
		if (e != nullptr && e[0] != 0) {
			char*        end = nullptr;
			const double a   = std::strtod(e, &end);
			double       b   = 1e9;
			if (end != nullptr && *end == ',') b = std::strtod(end + 1, nullptr);
			r.from_ns = static_cast<uint64_t>(a * 1e9), r.to_ns = static_cast<uint64_t>(b * 1e9), r.on = b > a;
			std::fprintf(stderr, "[bc5] exp 0448 (tag wt448): wait trace from %.1f s to %.1f s\n", a, b);
		}
		return r;
	}();
	return w;
}
} // namespace
extern "C" void bc5_wt448_note(const char* what, uint64_t a, uint64_t ret) {
	const Wt448Win& w = wt448_win();
	if (!w.on) return;
	const uint64_t t = static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - g_wt448_t0).count());
	if (t < w.from_ns || t > w.to_ns) return;
	Wt448Ev& e = g_wt448[g_wt448_n.fetch_add(1) & 2047u];
	e.t_ns = t, e.a = a, e.ret = ret, e.what = what;
#if KYTY_PLATFORM == KYTY_PLATFORM_LINUX
	pthread_getname_np(pthread_self(), e.thread, sizeof(e.thread));
#endif
}
extern "C" void bc5_wt448_dump(void (*out)(const char* line)) {
	if (!wt448_win().on || out == nullptr) return;
	const uint64_t n = g_wt448_n.load(), first = n > 2048 ? n - 2048 : 0;
	char           l[256];
	std::snprintf(l, sizeof l, "wt448 (exp 0448): %llu events in the window, the last %llu, oldest first\n", static_cast<unsigned long long>(n), static_cast<unsigned long long>(n - first));
	out(l);
	for (uint64_t k = first; k < n; k++) {
		const Wt448Ev& e = g_wt448[k & 2047u];
		std::snprintf(l, sizeof l, "wt448:   t %.3f s %-16s %s value %llu from guest 0x%llx\n", static_cast<double>(e.t_ns) / 1e9, e.thread, e.what != nullptr ? e.what : "?",
		              static_cast<unsigned long long>(e.a), static_cast<unsigned long long>(e.ret));
		out(l);
	}
}
#else
extern "C" void bc5_wt448_note(const char*, uint64_t, uint64_t) {}
extern "C" void bc5_wt448_dump(void (*)(const char*)) {}
#endif
''')
p = rep(p, '''		case ETIMEDOUT: return KERNEL_ERROR_ETIMEDOUT;
''', '''		case ETIMEDOUT: ''' + NOTE + '''
			return KERNEL_ERROR_ETIMEDOUT;
''', 3)
p = rep(p, '''					unregister_writer_wait();
					return KERNEL_ERROR_ETIMEDOUT;''', '''					unregister_writer_wait();
					''' + NOTE + '''
					return KERNEL_ERROR_ETIMEDOUT;''')
p = rep(p, '''int KYTY_SYSV_ABI PthreadCreate(Pthread* thread, const PthreadAttr* attr,
                                pthread_entry_func_t entry, void* arg, const char* name) {
	PRINT_NAME();
''', '''int KYTY_SYSV_ABI PthreadCreate(Pthread* thread, const PthreadAttr* attr,
                                pthread_entry_func_t entry, void* arg, const char* name) {
	PRINT_NAME();
	bc5_wt448_note(name != nullptr && name[0] != 0 ? name : "PthreadCreate (no name)", reinterpret_cast<uint64_t>(entry), reinterpret_cast<uint64_t>(__builtin_return_address(0))); // exp 0448 (tag wt448)
''')
p = rep(p, '''int KYTY_SYSV_ABI PthreadJoin(Pthread thread, void** value) {
	PRINT_NAME();
''', '''int KYTY_SYSV_ABI PthreadJoin(Pthread thread, void** value) {
	PRINT_NAME();
	''' + NOTE + '''
''')
save('pthread.cpp', p)

# ---- semaphore.cpp ----
m = load('src/kernel/semaphore.cpp', 'be766529')
m = rep(m, '''#include "kernel/semaphore.h"
''', '''#include "kernel/semaphore.h"
extern "C" void bc5_wt448_note(const char* what, uint64_t a, uint64_t ret); // exp 0448 (tag wt448), in pthread.cpp
''')
m = rep(m, '''		case KernelSemaPrivate::Result::TimedOut: ret = KERNEL_ERROR_ETIMEDOUT; break;
''', '''		case KernelSemaPrivate::Result::TimedOut:
			ret = KERNEL_ERROR_ETIMEDOUT;
			bc5_wt448_note(__func__, time != nullptr ? static_cast<uint64_t>(*time) : 0, reinterpret_cast<uint64_t>(__builtin_return_address(0))); // exp 0448 (tag wt448)
			break;
''')
save('semaphore.cpp', m)

# ---- eventQueue.cpp ----
q = load('src/kernel/eventQueue.cpp', '3c0b776d')
q = rep(q, '''#include "kernel/eventQueue.h"
''', '''#include "kernel/eventQueue.h"
extern "C" void bc5_wt448_note(const char* what, uint64_t a, uint64_t ret); // exp 0448 (tag wt448), in pthread.cpp
''')
q = rep(q, '''		LOGF("\\tEqueue wait timedout: %s\\n", owner->GetName().c_str());
		return KERNEL_ERROR_ETIMEDOUT;
''', '''		LOGF("\\tEqueue wait timedout: %s\\n", owner->GetName().c_str());
		if (timo == nullptr || *timo != 0) bc5_wt448_note(__func__, timo != nullptr ? static_cast<uint64_t>(*timo) : 0, reinterpret_cast<uint64_t>(__builtin_return_address(0))); // exp 0448 (tag wt448)
		return KERNEL_ERROR_ETIMEDOUT;
''')
save('eventQueue.cpp', q)

# ---- runtimeLinker.cpp: ta448 and the ring's dump, after the register dump of a guest exception ----
r = load('src/loader/runtimeLinker.cpp', 'd3541aed')
r = rep(r, '''		dump_guest_qwords("guest r15", info->r15);
''', r'''		dump_guest_qwords("guest r15", info->r15);
#ifndef BC5_LEAN
		{ // exp 0448 (tags ta448, wt448): see mktree448z.py
			static const bool ta448 = [] {
				const char* e = std::getenv("BC5_0448_TITLE_ASSERT");
				return e != nullptr && e[0] == '1' && e[1] == 0;
			}();
			const auto* ip = reinterpret_cast<const uint8_t*>(info->exception_address);
			if (ta448 && IsReadableRange(info->exception_address, 2) && ip[0] == 0xcd && ip[1] == 0x41) {
				auto name_of = [](uint64_t obj, char* out, size_t cap) -> bool { // the class of an object with a vtable in a loaded program
					if (obj < 0x10000 || (obj & 7u) != 0 || !IsReadableRange(obj, 8)) return false;
					const uint64_t vt = *reinterpret_cast<const uint64_t*>(obj);
					auto*          pv = Common::Singleton<Loader::RuntimeLinker>::Instance()->FindProgramByAddr(vt);
					if (pv == nullptr || vt < pv->base_vaddr || (vt & 7u) != 0 || !IsReadableRange(vt - 8, 8)) return false;
					const uint64_t ti = *reinterpret_cast<const uint64_t*>(vt - 8);
					if (ti < 0x10000 || !IsReadableRange(ti + 8, 8)) {
						std::snprintf(out, cap, "vtable %s+0x%" PRIx64 ", no type_info", Common::FilenameWithoutDirectory(Common::PathToGenericString(pv->file_name)).c_str(), vt - pv->base_vaddr);
						return true;
					}
					const uint64_t np = *reinterpret_cast<const uint64_t*>(ti + 8);
					char           nm[160] = {};
					for (size_t i = 0; np >= 0x10000 && i + 1 < sizeof nm && IsReadableRange(np + i, 1); i++) {
						const char c = *reinterpret_cast<const char*>(np + i);
						if (c == 0) break;
						nm[i] = c;
					}
					int   st = -1;
					char* dm = abi::__cxa_demangle(nm, nullptr, nullptr, &st);
					std::snprintf(out, cap, "vtable %s+0x%" PRIx64 " class %s", Common::FilenameWithoutDirectory(Common::PathToGenericString(pv->file_name)).c_str(), vt - pv->base_vaddr,
					              st == 0 && dm != nullptr ? dm : (nm[0] != 0 ? nm : "?"));
					std::free(dm);
					return true;
				};
				auto one = [&name_of](const char* where, uint64_t v) {
					char buf[256];
					if (name_of(v, buf, sizeof buf)) Bc5CrashLog("ta448 (exp 0448): %s 0x%016" PRIx64 ": %s\n", where, v, buf);
					if (v >= 0x10000 && (v & 7u) == 0 && IsReadableRange(v + 8, 8)) {
						const uint64_t in = *reinterpret_cast<const uint64_t*>(v + 8);
						if (name_of(in, buf, sizeof buf)) Bc5CrashLog("ta448 (exp 0448): %s->[8] 0x%016" PRIx64 ": %s\n", where, in, buf);
					}
				};
				Bc5CrashLog("ta448 (exp 0448): the title's assertion trap (int 0x41) on thread %d; the objects in its registers and stack:\n", Common::Thread::GetThreadIdUnique());
				const struct { const char* n; uint64_t v; } regs[] = {{"rax", info->rax}, {"rbx", info->rbx}, {"rcx", info->rcx}, {"rdx", info->rdx}, {"rsi", info->rsi}, {"rdi", info->rdi},
				                                                     {"rbp", info->rbp}, {"r8", info->r8}, {"r9", info->r9}, {"r10", info->r10}, {"r11", info->r11}, {"r12", info->r12},
				                                                     {"r13", info->r13}, {"r14", info->r14}, {"r15", info->r15}};
				for (const auto& g: regs) one(g.n, g.v);
				if (IsReadableRange(info->rsp, 32u * sizeof(uint64_t))) {
					auto* st = reinterpret_cast<const uint64_t*>(info->rsp);
					for (int i = 0; i < 32; i++) {
						char w[16];
						std::snprintf(w, sizeof w, "stack[%d]", i);
						one(w, st[i]);
					}
				}
			}
			bc5_wt448_dump([](const char* l) { Bc5CrashLog("%s", l); });
		}
#endif
''')
r = rep(r, '''#include "loader/runtimeLinker.h"
''', '''#include "loader/runtimeLinker.h"
#include <cxxabi.h> // exp 0448 (tag ta448): abi::__cxa_demangle
extern "C" void bc5_wt448_dump(void (*out)(const char* line)); // exp 0448 (tag wt448), in pthread.cpp
''')
save('runtimeLinker.cpp', r)
