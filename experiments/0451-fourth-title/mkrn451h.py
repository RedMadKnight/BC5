# BC5 exp 0451 (tag rn451): the host's soft CP never re-runs a native REWIND range, src/libs/bc5LleAgc.cpp (after
# mkfb451m.py).
# usage: python3 -I mkrn451h.py <bc5LleAgc.cpp> <out>
#
# With rn451 (BC5_0451_RC_NATIVE=1, mkrn451b.py) the GPU runs a REWIND, its tail and every buffer the tail reaches
# from the title's memory. BC5 never sees what the title writes there after the submit. So execute() treats as done
# every packet from a REWIND the backend chained to (bc5_rn451_native) to the end of that buffer, and every packet of
# the buffers reached from there (a thread-local depth count, kept until that buffer's execute() returns). Packets
# before the REWIND, and the parent's packets after the call returns, are judged as before.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub('extern "C" __attribute__((weak)) int bc5_nr451_inplace(const unsigned int* p); // exp 0451 (tag nr451): the backend\'s, see mknr451b.py\n',
    'extern "C" __attribute__((weak)) int bc5_nr451_inplace(const unsigned int* p); // exp 0451 (tag nr451): the backend\'s, see mknr451b.py\n'
    'extern "C" __attribute__((weak)) int bc5_rn451_native(const unsigned int* p); // exp 0451 (tag rn451): the backend\'s, see mkrn451b.py\n')
sub("static void execute(const uint32_t* buf, uint32_t num_dwords, int depth) {\n\tuint32_t i = 0;\n",
    "static thread_local int t_rn451_nest = 0; // exp 0451 (tag rn451): > 0 inside a native REWIND range\n"
    "struct Rn451Scope { bool on = false; ~Rn451Scope() { if (on) t_rn451_nest--; } };\n"
    "static void execute(const uint32_t* buf, uint32_t num_dwords, int depth) {\n\tuint32_t i = 0;\n"
    "\tRn451Scope rn_s; // exp 0451 (tag rn451)\n")
sub("\t\tif (!done && !t_replay_failed && bc5_nr451_inplace != nullptr && bc5_nr451_inplace(buf + i) != 0) done = true; // exp 0451 (tag nr451): it ran in place on the GPU\n",
    "\t\tif (!done && !t_replay_failed && bc5_nr451_inplace != nullptr && bc5_nr451_inplace(buf + i) != 0) done = true; // exp 0451 (tag nr451): it ran in place on the GPU\n"
    "\t\tif (!rn_s.on && bc5_rn451_native != nullptr && (buf[i] >> 30u) == 3u && ((buf[i] >> 8u) & 0xffu) == 0x59u && bc5_rn451_native(buf + i) != 0) rn_s.on = true, t_rn451_nest++; // exp 0451 (tag rn451)\n"
    "\t\tif (t_rn451_nest > 0) done = true; // exp 0451 (tag rn451): the GPU runs it from the title's memory\n")

open(out, "wb").write(t.encode("utf-8"))
print("rn451h: the soft CP treats a native REWIND range, and what it reaches, as run on the GPU")
