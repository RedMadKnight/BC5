# BC5 exp 0451 (u92, tag up451): the anon walk's read-only userptr attempts; unit bc5LleAgc.cpp (after mkib451h.py).
# usage: python3 -I mkup451h.py <bc5LleAgc.cpp> <out>
#
# Why (RUNS.md, "u92: history and the held acb"): in u91 run 2 bc5-ring took no queue's run for about 2.5 s before the
# 2-s completion bound wedged the device. In that window the journal (direct.log) has only the anon walk's
# "map ro <range> ... FAILED" lines: 802 failed read-only userptr attempts between #11271's completion and the refused
# #11273, against 1,165 in the whole run. Over every run directory of December on the box (649), 20,896 "map ro" attempts
# failed and none succeeded. direct.cpp's own comment on that path says "NOT USABLE YET" (the raw userptr ioctl's GEM
# handle cannot be imported by libdrm). The walk remembers a failed piece only by its exact bounds, so a resident run that
# grows is tried again.
#
# Fix, BC5_0451_RO_USERPTR_SKIP=1 (std::getenv, lean too; off in code unless "1"): the walk makes no read-only userptr
# attempt; the piece goes into the walk's failed list at once, as after a failed attempt. Same mappings for the GPU (no
# attempt ever succeeded), so the same bytes reach the GPU; what goes is the attempt's cost. Trigger: run-time state only
# (the VMA's own read-only flag from /proc/self/maps).
# Catcher (normal only): each attempt's time; a walk of 100 ms or more prints a line (its read-only attempts, their
# time, the skipped ones); qh451 (mkqh451h.py) reads the walk in progress.
import sys

src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read().decode()
if '\r' in b:
    sys.exit('CR in the unit')
if 'tag up451' in b:
    sys.exit('up451 already in')
NS = r'''// exp 0451 (u92, tag up451): see mkup451h.py
namespace up451 {
static bool skip() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_RO_USERPTR_SKIP");
		const bool  r = e != nullptr && e[0] == '1' && e[1] == 0;
#ifndef BC5_LEAN
		std::fprintf(stderr, "[bc5] exp 0451 (u92, tag up451): BC5_0451_RO_USERPTR_SKIP=%d (%s)\n", r ? 1 : 0,
		             r ? "the anon walk makes no read-only userptr attempt (none succeeded in December's runs); the piece counts as failed at once"
		               : "the anon walk tries each read-only piece as before");
#endif
		return r;
	}();
	return v;
}
#ifndef BC5_LEAN
static std::atomic<uint64_t> g_walk_since {0}, g_walk_ro {0}, g_walk_ro_ns {0}, g_walk_skip {0}; // the walk in progress (one walker at a time in practice)
static std::atomic<uint64_t> g_ro {0}, g_ro_ns {0}, g_skip {0}, g_long {0};                     // over the run
static std::atomic<long>     g_walk_tid {0};
struct Walk {
	uint64_t t0 = 0;
	Walk() : t0(SoftCp::now_ns()) {
		g_walk_ro = 0, g_walk_ro_ns = 0, g_walk_skip = 0;
		g_walk_tid = static_cast<long>(syscall(SYS_gettid));
		g_walk_since = t0;
	}
	~Walk() {
		const uint64_t d = SoftCp::now_ns() - t0;
		g_walk_since = 0;
		if (d < 100'000'000ull) return;
		const uint64_t k = g_long.fetch_add(1) + 1;
		if (k <= 32 || (k & (k - 1)) == 0)
			std::fprintf(stderr, "[bc5] exp 0451 (u92, tag up451): an anon walk took %.1f ms (thread %ld): %llu read-only userptr attempts in it, %.1f ms in them, %llu skipped; run totals %llu attempts, %.1f ms, %llu skipped (%llu such walks)\n",
			             static_cast<double>(d) / 1e6, g_walk_tid.load(), static_cast<unsigned long long>(g_walk_ro.load()), static_cast<double>(g_walk_ro_ns.load()) / 1e6,
			             static_cast<unsigned long long>(g_walk_skip.load()), static_cast<unsigned long long>(g_ro.load()), static_cast<double>(g_ro_ns.load()) / 1e6,
			             static_cast<unsigned long long>(g_skip.load()), static_cast<unsigned long long>(k));
	}
};
static void note(bool skipped, uint64_t ns) {
	if (skipped) g_walk_skip++, g_skip++;
	else g_walk_ro++, g_walk_ro_ns += ns, g_ro++, g_ro_ns += ns;
}
#endif
} // namespace up451
'''
reps = []
reps.append(('static void sync_mappings(bool force = false, bool urgent = false, bool must = false) { // must (exp 0415, as415): after -EFAULT, never left out\n',
             NS + 'static void sync_mappings(bool force = false, bool urgent = false, bool must = false) { // must (exp 0415, as415): after -EFAULT, never left out\n'
             '#ifndef BC5_LEAN\n'
             '\tconst up451::Walk up451_walk; // exp 0451 (u92, tag up451)\n'
             '#endif\n'))
reps.append(('\t\t\t\t\tjournal("map%s 0x%" PRIx64 " +0x%" PRIx64 " ... ", v.readonly ? " ro" : "", pa, pb - pa);\n'
             '\t\t\t\t\tconst bool mapped_ok = g_dev->map_userptr(pa, pb - pa, v.readonly);\n'
             '\t\t\t\t\tjournal("%s\\n", mapped_ok ? "ok" : "FAILED");\n',
             '\t\t\t\t\tjournal("map%s 0x%" PRIx64 " +0x%" PRIx64 " ... ", v.readonly ? " ro" : "", pa, pb - pa);\n'
             '\t\t\t\t\tconst bool up_skip = v.readonly && up451::skip(); // exp 0451 (u92, tag up451): no read-only attempt\n'
             '#ifndef BC5_LEAN\n'
             '\t\t\t\t\tconst uint64_t up_t0 = v.readonly ? SoftCp::now_ns() : 0;\n'
             '#endif\n'
             '\t\t\t\t\tconst bool mapped_ok = !up_skip && g_dev->map_userptr(pa, pb - pa, v.readonly);\n'
             '#ifndef BC5_LEAN\n'
             '\t\t\t\t\tif (v.readonly) up451::note(up_skip, SoftCp::now_ns() - up_t0);\n'
             '#endif\n'
             '\t\t\t\t\tjournal("%s\\n", up_skip ? "not tried (up451)" : mapped_ok ? "ok" : "FAILED");\n'))
for k, (o, n) in enumerate(reps, 1):
    c = b.count(o)
    if c != 1:
        sys.exit(f'R{k}: {c} matches')
    b = b.replace(o, n, 1)
open(dst, 'wb').write(b.encode())
print(f'up451: {len(reps)} replacements')
