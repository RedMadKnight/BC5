# BC5 exp 0451 (tag hd451): a catcher, normal build only: the jobs in flight when a flip-label wait has held 1 s.
# usage: python3 -I mkr451j.py <src/libs/bc5LleAgc.cpp of kit u1, 3996bf6c> <out>
# Found past CONTINUE (runs b4, c4, e4): at the first loading screen the game's thread stands in fw448's flip-label wait
# (buffer 0 reads 1: its last flip was marked and never presented), and in d4 a gfx job timed out. fc448 shows the flip
# bookkeeping only. pl439_heads (exp 0439, tag pl439c: each ring's head job, the wait it stands at, the jobs in flight
# that write that label) was written only into a fault record's heads.txt; this writes it at fw448's 1-s line too.
# BC5_0451_HEADS=<dir>: <dir>/heads-<pid>-<k>.txt for the first 16 held waits (k = 1..16). Unset: nothing. Lean:
# compiled out (pl439_heads is normal only).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear
static void fw448_wait(""", """#ifndef BC5_LEAN // exp 0451 (tag hd451): pl439_heads at fw448's 1-s line (BC5_0451_HEADS=<dir>), below
static void pl439_heads(const std::string& path);
static void hd451_dump() {
	static const std::string dir = [] {
		const char* e = std::getenv("BC5_0451_HEADS");
		return std::string(e != nullptr ? e : "");
	}();
	if (dir.empty()) return;
	static std::atomic<int> n {0};
	const int k = ++n;
	if (k > 16) return;
	const std::string path = dir + "/heads-" + std::to_string(static_cast<long>(getpid())) + "-" + std::to_string(k) + ".txt";
	pl439_heads(path);
	std::fprintf(stderr, "[bc5] exp 0451 (tag hd451): the jobs in flight at the held flip-label wait: %s\\n", path.c_str());
}
#endif
// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear
static void fw448_wait(""")
sub("""			if (fc448_on()) fc448_dump(label, idx); // exp 0448 (tag fc448); tag cg448: behind its word
""", """			if (fc448_on()) fc448_dump(label, idx); // exp 0448 (tag fc448); tag cg448: behind its word
			hd451_dump(); // exp 0451 (tag hd451)
""")
open(out, "wb").write(t.encode("utf-8"))
print("hd451: the jobs in flight at a held flip-label wait")
