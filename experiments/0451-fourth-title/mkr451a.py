# BC5 exp 0451 (tag ai451): the host's sceKernelGetAppInfo writes the size the console's kernel answers, not a size
# read off one driver's stack frame.
# usage: python3 -I mkr451a.py <bc5LleAgc.cpp in> <out>
# Before: GetAppInfo zero-filled 0x98 bytes, the room one libSceAgcDriver build leaves between its struct (rbp-0xc8)
# and its stack canary (rbp-0x30). The fourth title's own copy keeps the struct at rbp-0xc0 with the canary still at
# rbp-0x30 (0x90 bytes of room), so the last 8 bytes of 0x98 overwrote its canary: __stack_chk_fail at
# libSceAgcDriver+0xba1f (exp 0451, run 00:13 and 00:15 of 2026-12-05).
# The console's kernel (sysctl kern.proc.appinfo) answers 72 bytes (AppInfo) or 88 (AppInfoEx) and nothing else:
# RPCSX kernel/orbis/include/orbis/AppInfo.hpp and src/sys/sys_sysctl.cpp @ e8ae1481a. The driver reads the byte at
# +0x48, inside the 88-byte form only, so 88 bytes are written. TODO(verify): the PS5 kernel's own size; both driver
# builds seen leave at least 0x90 bytes, so 88 fits both.
# BC5_0451_APPINFO: on unless "0" (lean too, a fix); "0" = the old 0x98.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")

old = """	if (info != nullptr) {
		// The libSceAgcDriver caller keeps the struct at rbp-0xc8 and its stack canary at
		// rbp-0x30, so the struct is at most 0x98 bytes; it reads a byte at offset 0x48.
		std::memset(info, 0, 0x98);
	}
	return 0;"""
new = """	if (info != nullptr) {
		// exp 0451 (tag ai451): the console's kernel answers kern.proc.appinfo with 72 bytes (AppInfo) or 88
		// (AppInfoEx), nothing else (RPCSX kernel/orbis/include/orbis/AppInfo.hpp, src/sys/sys_sysctl.cpp @
		// e8ae1481a); libSceAgcDriver reads the byte at +0x48, so the 88-byte form. The old 0x98 was the room one
		// driver build leaves before its stack canary; the fourth title's driver leaves 0x90 and lost its canary.
		// TODO(verify): the PS5 kernel's own size. BC5_0451_APPINFO=0: the old 0x98.
		static const size_t ai451 = [] {
			const char* e = std::getenv("BC5_0451_APPINFO");
			const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
			std::fprintf(stderr, "[bc5] exp 0451 (tag ai451): BC5_0451_APPINFO=%d (%s)\\n", b ? 1 : 0,
			             b ? "GetAppInfo writes the kernel's 88-byte AppInfoEx" : "off: GetAppInfo writes 0x98 bytes");
			return b ? static_cast<size_t>(88) : static_cast<size_t>(0x98);
		}();
		std::memset(info, 0, ai451);
	}
	return 0;"""
assert t.count(old) == 1, "the GetAppInfo block is not found exactly once"
t = t.replace(old, new)
open(out, "wb").write(t.encode("utf-8"))
print("ai451: GetAppInfo patched")
