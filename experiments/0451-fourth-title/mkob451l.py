# BC5 exp 0451 (tag ob451): the crash's real object, read from the crashing function's saved stack slots (u20, normal only).
# usage: python3 -I mkob451l.py <src/loader/runtimeLinker.cpp after mkfa451l.py> <out>
#
# Correction found while preparing u20: crash site C1 lies in an outer loop that walks an array of 8-byte elements.
# The registers the earlier catchers read as the object (rsi) and the holder's base (rdx) are overwritten by the inner
# loop of the earlier iterations. The function keeps the object, its own rdx and the array's end in stack slots
# below rsp. BC5_0451_OBJ_DUMP=1 reads them at the crash. BC5_0451_SLOTS=<end>,<object>,<rdx> are their distances
# below rsp, in hex. BC5_0451_CHAIN gives the holder, array and count offsets. Both words are private (from the title's
# code). The dump: the object, the holder's value now, the array, the count and capacity, the element index of r8,
# whether array + count * 8 equals the saved end, and the elements around r8 (pointer-like or not).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""		bc5_fa451_crash(); // exp 0451 (tag fa451)
""", """		bc5_fa451_crash(); // exp 0451 (tag fa451)
		Ob451Crash(info); // exp 0451 (tag ob451)
""")
sub("""static bool IsDumpableRange(uint64_t addr, uint64_t size) {""", """static bool IsDumpableRange(uint64_t addr, uint64_t size);
#if !defined(BC5_LEAN) && defined(__linux__) // exp 0451 (tag ob451): BC5_0451_OBJ_DUMP=1, see mkob451l.py
template <typename I>
static void Ob451Crash(const I* info) {
	const char* on = std::getenv("BC5_0451_OBJ_DUMP");
	if (on == nullptr || on[0] != '1') return;
	uint64_t    se = 0, so = 0, sd = 0, ca = 0, cb = 0, cc = 0;
	const char* s  = std::getenv("BC5_0451_SLOTS");
	const char* c  = std::getenv("BC5_0451_CHAIN");
	if (s == nullptr || std::sscanf(s, "%" SCNx64 ",%" SCNx64 ",%" SCNx64, &se, &so, &sd) != 3) return;
	if (c == nullptr || std::sscanf(c, "%" SCNx64 ",%" SCNx64 ",%" SCNx64, &ca, &cb, &cc) != 3) return;
	const auto q = [](uint64_t a, uint64_t* v) {
		if (a == 0 || !IsDumpableRange(a, 8)) return false;
		std::memcpy(v, reinterpret_cast<const void*>(a), 8);
		return true;
	};
	const auto ptr = [](uint64_t v) { return (v >= 0x100000000ull && v < 0x800000000000ull) ? "pointer-like" : "not a pointer"; };
	const uint64_t rsp = info->rsp;
	uint64_t       end = 0, obj = 0, rdx0 = 0;
	const bool     ok  = q(rsp - se, &end) && q(rsp - so, &obj) && q(rsp - sd, &rdx0);
	std::fprintf(stderr, "[bc5] exp 0451 (tag ob451): crash on rsp 0x%016" PRIx64 ": %s; saved end 0x%016" PRIx64 ", object 0x%016" PRIx64 ", own rdx 0x%016" PRIx64 "; r8 0x%016" PRIx64 " r9 0x%" PRIx64 " rbp 0x%016" PRIx64 " rax 0x%016" PRIx64 "\\n",
	             rsp, ok ? "slots read" : "SLOTS NOT READABLE", end, obj, rdx0, info->r8, info->r9, info->rbp, info->rax);
	if (!ok) return;
	uint64_t holder = 0, arr = 0, cnt = 0;
	const bool hok = q(rdx0 + ca, &holder);
	const bool aok = q(obj + cb, &arr);
	const bool cok = q(obj + cc, &cnt);
	const uint64_t n = cnt & 0xffffu, cap = (cnt >> 16u) & 0xffffu;
	std::fprintf(stderr, "[bc5] exp 0451 (tag ob451):   holder 0x%016" PRIx64 " holds 0x%016" PRIx64 " (%s); array 0x%016" PRIx64 "%s, count %" PRIu64 ", capacity %" PRIu64 "%s; array + count * 8 %s the saved end\\n",
	             rdx0 + ca, holder, !hok ? "unreadable" : (holder == obj ? "the object" : "ANOTHER object now"), arr, aok ? "" : " (unreadable)", n, cap,
	             cok ? "" : " (unreadable)", arr + n * 8 == end ? "equals" : "DIFFERS FROM");
	if (!aok || arr == 0 || info->r8 < arr) return;
	const uint64_t idx = (info->r8 - arr) / 8;
	std::fprintf(stderr, "[bc5] exp 0451 (tag ob451):   r8 is element %" PRIu64 " of %" PRIu64 " (%s)\\n", idx, n, (info->r8 - arr) % 8 == 0 ? "aligned" : "NOT on an element");
	const uint64_t lo = idx > 4 ? idx - 4 : 0;
	for (uint64_t i = lo; i < idx + 4 && i < n + 2; i++) {
		uint64_t v = 0;
		const bool vok = q(arr + i * 8, &v);
		std::fprintf(stderr, "[bc5] exp 0451 (tag ob451):     element %" PRIu64 " at 0x%016" PRIx64 ": %s0x%016" PRIx64 " (%s)%s\\n", i, arr + i * 8, vok ? "" : "unreadable ", v,
		             ptr(v), i == idx ? " <- r8" : "");
	}
	for (uint64_t i = 0; i < 4 && i < n; i++) {
		uint64_t v = 0;
		q(arr + i * 8, &v);
		std::fprintf(stderr, "[bc5] exp 0451 (tag ob451):     first element %" PRIu64 ": 0x%016" PRIx64 " (%s)\\n", i, v, ptr(v));
	}
}
#else
template <typename I>
static void Ob451Crash(const I*) {}
#endif
static bool IsDumpableRange(uint64_t addr, uint64_t size) {""")
open(out, "wb").write(t.encode("utf-8"))
print("ob451l: the crash dumps the object from the saved stack slots")
