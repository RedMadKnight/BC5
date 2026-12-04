#!/usr/bin/env python3
# bake 0448f kitS3 (tag fr448), on kitS2's unit b23fb4cc: a catcher for sceKernelReleaseFlexibleMemory (NID teiItL2boFw).
# On the console the call leaves the range mapped, with its protection and contents, and only returns the bytes to the
# flexible budget (measured on firmware 13.60, recorded by AnyPS5 80a2fcf620 docs/dev/debt/changes/
# docs-libkernel-flexible-budget-measured-1360.md; exp 0405's r3 row M4). BC5 calls KernelMunmap, which also changes the
# GPU VA (UnmapGpuRange): a VA change the console never makes, and the trigger of the kernel-hold class (F948). Whether
# our titles call it at all is not known (it was an import of the original driver module in exp 0010; BC5's own
# re-creation replaced that module). Before the port (which needs a flexible backing that outlives the budget, in
# memory.cpp), this catcher says whether it is called, how often, how large, and whether the range was GPU-mapped.
# Word BC5_0448_FLEX_LOG=1 (normal only, off by default): one journal line per call for the first 64 calls, then every
# 1024th, and a stderr line at the first call.
#   mkr448s3.py <unit b23fb4cc> <out>
import hashlib, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'b23fb4cc', 'not kitS2 unit b23fb4cc'
s = raw.decode('utf-8', 'surrogateescape')
assert 'fr448' not in s


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static KYTY_SYSV_ABI int ReleaseFlexibleMemory(void* addr, size_t len) {
	PRINT_NAME();
	return Mem::KernelMunmap(reinterpret_cast<uint64_t>(addr), len);
}
''', r'''static KYTY_SYSV_ABI int ReleaseFlexibleMemory(void* addr, size_t len) {
	PRINT_NAME();
#ifndef BC5_LEAN
	static const bool fr448 = [] { // exp 0448 (tag fr448): BC5_0448_FLEX_LOG=1, see mkr448s3.py
		const char* e = std::getenv("BC5_0448_FLEX_LOG");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	if (fr448) {
		static std::atomic<uint64_t> n {0}, bytes {0};
		const uint64_t               k = n++;
		const uint64_t               b = bytes += len;
		const uint64_t               a = reinterpret_cast<uint64_t>(addr);
		const bool                   gpu_all = len != 0 && Bc5Gc::Direct::lw448_gpu_mapped(a, len), gpu_first = len != 0 && Bc5Gc::Direct::lw448_gpu_mapped(a, 0x1000);
		if (k == 0) std::fprintf(stderr, "[bc5] exp 0448 (tag fr448): the title calls sceKernelReleaseFlexibleMemory (first: 0x%" PRIx64 " + 0x%zx)\n", a, len);
		if (k < 64 || (k & 0x3ffu) == 0)
			Bc5Gc::Direct::journal("fr448 (exp 0448): t %.3f s ReleaseFlexibleMemory 0x%" PRIx64 " + 0x%zx (%.1f MiB), GPU-mapped %s, call %" PRIu64 ", %.1f MiB in all; BC5 unmaps it (the console keeps it mapped)\n",
			                       Bc5Gc::Direct::timing_now(), a, len, static_cast<double>(len) / 1048576.0, gpu_all ? "all" : (gpu_first ? "the first page" : "no"), k + 1,
			                       static_cast<double>(b) / 1048576.0);
	}
#endif
	return Mem::KernelMunmap(reinterpret_cast<uint64_t>(addr), len);
}
''')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr448s3: unit', hashlib.md5(out).hexdigest()[:8])
