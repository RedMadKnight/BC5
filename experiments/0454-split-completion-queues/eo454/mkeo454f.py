#!/usr/bin/env python3
# exp 0454 eo454f (2026-12-09, F950): the exit flag at a flip boundary, on bake 0454's unit src/libs/bc5LleAgc.cpp
# (9038a1ee) or on d6's (4c991cb5). Exact replacements, each must match once, or nothing is written. Nothing of eo454
# v1-v4 (mkeo454.py, closed) comes with it: the old exit path is otherwise unchanged (gate, ex448f passes, ex448c).
# Word BC5_0454_EXIT_AT_FLIP: off unless "1" (lean too). With it, at SIGTERM, SIGINT, exit or quick_exit the drain asks
# for the flag and the gate closes when the title's next flip call (VideoOutSubmitEopFlip) returns, so the work issued
# before the flag is whole frames. If no flip comes within 1 s, the flag goes up at 1 s (as today, 1 s later).
# Why (Nc1, Nd1: records 20261209-111756, -114458): the frame order of title 3 is acb q0, q49, q50, q48, q16, q24, the
# frame's dcb (166 chained pieces), acb q40, then the flip. The q24 acb waits on labels its own frame's dcb writes
# (0x2000008100 from piece 10, 0x20000081e0 from piece 91; the frame counter 0x146a is written by the same dcb), so the
# compute does not run a frame ahead. The flag fell about 10 ms after the dcb, before q40's acb and the flip. Work
# issued after the dcb in the same frame (q40 here) was parked, while the issued dcb and q24 acb may wait on it.
# usage: mkeo454f.py <bc5LleAgc.cpp of bake 0454 or d6> [--check]
import hashlib
import sys

path = sys.argv[1]
check = "--check" in sys.argv[2:]
src = open(path, "rb").read().decode("utf-8")
md5 = hashlib.md5(src.encode("utf-8")).hexdigest()[:8]
if md5 not in ("9038a1ee", "4c991cb5"):
    sys.exit("mkeo454f: unit md5 %s, not 9038a1ee (bake 0454) or 4c991cb5 (d6)" % md5)

R = []

# 1. the word, the request and the flip's hook, after ex448h's word
R.append(("""static bool ex448h_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_QUEUED_DRAIN");
	return v;
}
""", """static bool ex448h_on() {
	static const bool v = ex448f_word("BC5_0448_EXIT_QUEUED_DRAIN");
	return v;
}
// exp 0454 (tag eo454f): see mkeo454f.py. BC5_0454_EXIT_AT_FLIP=1 (off unless "1", lean too): the exit flag goes up
// when the title's next flip call returns (its frame's submits are all made), at most 1 s after the exit's request
static bool eo454f_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0454_EXIT_AT_FLIP");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static std::atomic<bool> g_eo454f_req {false}; // tag eo454f: the exit drain waits for the next flip
static void eo454f_flip_returned() { // tag eo454f: at the return of the title's flip call
	if (eo454f_on() && g_eo454f_req.load()) g_pl_exit.store(true);
}
"""))

# 2. the drain: the flag at the next flip, bounded
R.append(("""	g_pl_exit.store(true); // the gate: no new submit from here
	const uint64_t t0   = SoftCp::now_ns();
""", """	if (eo454f_on() && !g_pl_exit.load()) { // exp 0454 (tag eo454f): the flag at the title's next flip, at most 1 s from here
		g_eo454f_req.store(true);
		const uint64_t r0 = SoftCp::now_ns();
		while (!g_pl_exit.load() && SoftCp::now_ns() - r0 < 1'000'000'000ull) std::this_thread::sleep_for(std::chrono::microseconds(200));
#ifndef BC5_LEAN // exp 0454 (tag eo454f): a diagnostic, not in lean
		std::fprintf(stderr, "[bc5] exp 0454 (tag eo454f): exit flag %.3f s after the request, at %s\\n", static_cast<double>(SoftCp::now_ns() - r0) / 1e9,
		             g_pl_exit.load() ? "the title's flip" : "the 1-s bound (no flip)");
#endif
	}
	g_pl_exit.store(true); // the gate: no new submit from here
	const uint64_t t0   = SoftCp::now_ns();
"""))

# 3. the flip call: its return raises the flag when the exit asked for it
R.append(("""static KYTY_SYSV_ABI int SubmitEopFlip(int handle, int index, int flip_mode, int64_t flip_arg,
                                       void* unk) {
""", """static KYTY_SYSV_ABI int SubmitEopFlip(int handle, int index, int flip_mode, int64_t flip_arg,
                                       void* unk) {
	struct Eo454fGuard { // exp 0454 (tag eo454f): at every return, the frame's submits are made
		~Eo454fGuard() { Bc5Gc::Direct::eo454f_flip_returned(); }
	} eo454f_guard;
"""))

for old, new in R:
    n = src.count(old)
    if n != 1:
        sys.exit("mkeo454f: %d matches for: %s" % (n, old[:120]))
out = src
for old, new in R:
    out = out.replace(old, new, 1)
new_md5 = hashlib.md5(out.encode("utf-8")).hexdigest()[:8]
print("mkeo454f: %s -> %s (%d replacements)" % (md5, new_md5, len(R)))
if not check:
    open(path, "wb").write(out.encode("utf-8"))
