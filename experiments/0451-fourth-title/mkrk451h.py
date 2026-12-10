# BC5 exp 0451 (tag rk451): u43's host part, src/libs/bc5LleAgc.cpp after mkfo451h.py. The backend part and the why:
# mkrk451b.py.
# usage: python3 -I mkrk451h.py <src/libs/bc5LleAgc.cpp after mkfo451h.py> <out>
#
# The soft CP's execute(): a packet its job's marks call not run, while the replay has marks (the GPU ran the job), is
# asked of the backend's bc5_rk451_done(): 1 when it sits in an rc451 continuation image the GPU runs. Such a packet is
# treated as GPU-run (no CPU write, wait, copy or atomic; RELEASE_MEM keeps only what the GPU cannot do, as for every
# GPU-run packet). A replay without marks (a failed submission) is unchanged. The backend answers 0 unless
# BC5_0451_REPLAY_GPU_DONE=1.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("struct GpuDone {\n", """extern "C" __attribute__((weak)) int bc5_rk451_done(const uint32_t* p); // exp 0451 (tag rk451): the backend's, see mkrk451b.py
struct GpuDone {
""")
sub("\t\tconst bool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU\n",
    "\t\tbool done = !t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU\n"
    "\t\tif (!done && !t_gpu_done.empty() && bc5_rk451_done != nullptr && bc5_rk451_done(buf + i) != 0) done = true; // exp 0451 (tag rk451): it ran in a continuation image\n")
open(out, "wb").write(t.encode("utf-8"))
print("rk451h: the soft CP skips packets rc451's continuation images ran on the GPU (BC5_0451_REPLAY_GPU_DONE=1)")
