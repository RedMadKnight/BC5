# BC5 exp 0451 (tag cn451): u29w's host part, bc5LleAgc.cpp after mkql451h.py. Normal only (wi451 is normal only).
# usage: python3 -I mkcn451h.py <src/libs/bc5LleAgc.cpp after mkql451h.py> <out>
# bc5_cn451_sample(tid, role): wi451's sampler (20 samples over about 200 ms: registers, guest return addresses, the
# rip-relative loads and compares near them with their targets read twice 50 ms apart) for one thread, to stderr, so
# the backend's cn451 can name what the title's render thread polls at a job timeout before the box goes down (u29u,
# u29v: wg451's file came too late or not at all). The code around guest return addresses goes to private files under
# ~/bc5-data/captures/faults/cn451-*.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("} // namespace wi451\n", r"""} // namespace wi451
extern "C" void bc5_cn451_sample(int tid, const char* role) { // exp 0451 (tag cn451): see mkcn451h.py
	const char* home = std::getenv("HOME");
	if (home == nullptr || tid <= 0) return;
	char              ts[32];
	const std::time_t tt = std::time(nullptr);
	std::tm           tmv {};
	localtime_r(&tt, &tmv);
	std::strftime(ts, sizeof ts, "%Y%m%d-%H%M%S", &tmv);
	const std::string stem = std::string(home) + "/bc5-data/captures/faults/cn451-" + ts + "-" + std::to_string(getpid());
	std::fprintf(stderr, "[bc5] exp 0451 (tag cn451): sampling tid %d, %s (wi451's sampler; code around guest return addresses in %s-code-*.bin, private)\n", tid, role, stem.c_str());
	wi451::sample(stderr, tid, role, stem);
	std::fflush(stderr);
}
""")
open(out, "wb").write(t.encode("utf-8"))
print("cn451h: wi451's sampler callable by the backend at a job timeout (bc5_cn451_sample), to stderr")
