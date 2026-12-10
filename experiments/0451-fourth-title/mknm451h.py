# BC5 exp 0451 (tag nm451): u47's host part, src/libs/bc5LleAgc.cpp after mkjm451h.py. Backend part: mkpb451b.py.
# usage: python3 -I mknm451h.py <src/libs/bc5LleAgc.cpp after mkjm451h.py> <out>
#
# Why (u46, RUNS.md): lb451's two "jm451 missed it" writes (0x1055c00200 <- 0x1 and 0x2, the first jobs) are dcb
# replays WITHOUT marks: t_gpu_done empty, and the replay asks rk451/jm451 only when it has marks. A replay is without
# marks after a failed submission (tr448f: then it must run in full) or when no marks were recorded for a submission
# that did run.
#
# nm451, BC5_0451_REPLAY_NO_MARKS=1 (fix, normal and lean; off unless "1"): a replay without marks that is NOT after a
# failed submission (t_replay_failed false) also asks bc5_rk451_done: a packet in a piece the GPU ran (rc451 or jm451's
# registry) is treated as GPU-run. After a failed submission nothing changes. lb451's line says which case a replay
# without marks is (failed submission, or submission ok).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("\t\tif (!done && !t_gpu_done.empty() && bc5_rk451_done != nullptr && bc5_rk451_done(buf + i) != 0) done = true; // exp 0451 (tag rk451): it ran in a continuation image\n",
    "\t\tif (!done && !t_gpu_done.empty() && bc5_rk451_done != nullptr && bc5_rk451_done(buf + i) != 0) done = true; // exp 0451 (tag rk451): it ran in a continuation image\n"
    "\t\tif (!done && t_gpu_done.empty() && !t_replay_failed && nm451_on() && bc5_rk451_done != nullptr && bc5_rk451_done(buf + i) != 0) done = true; // exp 0451 (tag nm451)\n")
sub("struct GpuDone {\n", """static bool nm451_on() { // exp 0451 (tag nm451): BC5_0451_REPLAY_NO_MARKS, see mknm451h.py
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_REPLAY_NO_MARKS");
		const bool b = e != nullptr && e[0] == '1' && e[1] == 0;
		std::fprintf(stderr, "[bc5] exp 0451 (tag nm451): BC5_0451_REPLAY_NO_MARKS=%d (1: a replay without marks after a submission that did not fail skips what the GPU ran)\\n", b ? 1 : 0);
		return b;
	}();
	return v;
}
struct GpuDone {
""")
sub("""t_gpu_done.empty() ? " WITHOUT marks" : "", static_cast<unsigned long long>(a)""",
    """t_gpu_done.empty() ? (t_replay_failed ? " WITHOUT marks (after a failed submission)" : " WITHOUT marks (submission ok)") : "", static_cast<unsigned long long>(a)""")
open(out, "wb").write(t.encode("utf-8"))
print("nm451h: a replay without marks after a good submission skips GPU-run packets (BC5_0451_REPLAY_NO_MARKS=1)")
