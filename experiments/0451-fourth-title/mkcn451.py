# BC5 exp 0451 (tag cn451): the read-armed watch also on the object's count, with a self-test (u19, normal only).
# usage: python3 -I mkcn451.py <src/libs/libAmpr.cpp after mkhd451.py> <out>
#
# The top's u19 GO, items 1 and 2. With BC5_0451_ARM_READ set (mkhd451.py):
# - BC5_0451_ARM_COUNT=1: the armed read also moves write watch 2 onto the object's count (the chain's third value,
#   BC5_0451_CHAIN, private). Watch 1 stays on the array field. Each hit keeps the thread, the value and the
#   instruction address (wp451).
# - BC5_0451_WP_SELFTEST=1: before the real move, each moved watch is first moved onto a scratch word, the word is
#   written from the same thread, and the hit is looked for (bc5_wp451_selftest, mkcn451p.py). It also runs once
#   on a guest thread at its start, where the thread's own breakpoint is surely armed.
# The arming line prints gv451's time and CLOCK_MONOTONIC, the clock of the watch hits.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""extern "C" void bc5_wp451_retarget1(int widx, unsigned long long a); // pthread.cpp (mkhd451p.py), exp 0451 (tag hd451)
""", """extern "C" void bc5_wp451_retarget1(int widx, unsigned long long a); // pthread.cpp (mkhd451p.py), exp 0451 (tag hd451)
extern "C" int  bc5_wp451_selftest(int widx, const char* why);         // pthread.cpp (mkcn451p.py), exp 0451 (tag cn451)
""")
sub("""	const uint64_t          field = destination + k.obj_off + k.cb;
	bc5_wp451_retarget1(1, field);
""", """	const uint64_t          field = destination + k.obj_off + k.cb;
	static const bool       cn    = [] { // exp 0451 (tag cn451)
        const char* e = std::getenv("BC5_0451_ARM_COUNT");
        return e != nullptr && e[0] == '1';
	}();
	static const bool st = [] {
		const char* e = std::getenv("BC5_0451_WP_SELFTEST");
		return e != nullptr && e[0] == '1';
	}();
	const bool     count_ok = cn && k.cc != 0 && k.obj_off + k.cc + 8 <= size;
	const uint64_t count    = destination + k.obj_off + k.cc;
	if (st) {
		bc5_wp451_selftest(1, "the armed read");
		if (count_ok) bc5_wp451_selftest(2, "the armed read");
	}
	bc5_wp451_retarget1(1, field);
	if (count_ok) bc5_wp451_retarget1(2, count);
	{
		struct timespec ts {};
		clock_gettime(CLOCK_MONOTONIC, &ts);
		std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): t %.6f = monotonic %llu ns: watch 1 on the array field%s; the count now 0x%016" PRIx64 "\\n", Gv451T(),
		             static_cast<unsigned long long>(ts.tv_sec) * 1000000000ull + static_cast<unsigned long long>(ts.tv_nsec), count_ok ? ", watch 2 on the count" : "",
		             Gv451Q(count));
	}
""")
open(out, "wb").write(t.encode("utf-8"))
print("cn451: the armed read also watches the count, with a self-test")
