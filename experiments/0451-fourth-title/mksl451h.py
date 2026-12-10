# BC5 exp 0451 (tags sl451, so451): u77's unit part, src/libs/bc5LleAgc.cpp (after mkon451h.py).
# usage: python3 -I mksl451h.py <bc5LleAgc.cpp> <out>
#
# At each guest dcb submit (submit_one, before ADR 0010's chain_append or submit_now), the backend's tracker (mksl451b.py)
# records the buffer and says whether the title's live REWIND slot ring already reaches it.
# so451 (BC5_0451_STREAM_ONCE=1, fix, off in code; normal and lean): such a dcb is not submitted again: the GPU's CP
#   reaches it through the title's ring, as the console's CP does (it follows the ring, and a buffer the title links
#   there is reached that way only), and the soft CP does not replay it (the GPU runs it from the title's memory, as
#   rn451's native range). Run-time state only: the buffer is reached by a ring that rn451 chained into.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n",
    "extern \"C\" __attribute__((weak)) int bc5_sl451_submit(const uint32_t* p, uint32_t n); // exp 0451 (tag sl451): the backend's, see mksl451b.py\n"
    "static bool so451_on() { // exp 0451 (tag so451): see mksl451h.py\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_STREAM_ONCE\");\n"
    "\t\treturn e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "static void submit_one(const uint32_t* ib, uint32_t num_dwords, const char* kind) {\n")
sub("\tif (chain_on()) { // ADR 0010: appended; submitted with the call's other buffers\n\t\tconst bool host_built = std::strstr(kind, \"-state\") != nullptr;\n",
    "\tif (std::strcmp(kind, \"dcb\") == 0 && bc5_sl451_submit != nullptr && bc5_sl451_submit(ib, num_dwords) != 0 && so451_on()) {\n"
    "\t\treturn; // exp 0451 (tag so451): the title's live REWIND slot ring already reaches this dcb\n"
    "\t}\n"
    "\tif (chain_on()) { // ADR 0010: appended; submitted with the call's other buffers\n\t\tconst bool host_built = std::strstr(kind, \"-state\") != nullptr;\n")

open(out, "wb").write(t.encode("utf-8"))
print("sl451h: each dcb submit told to the slot-ring tracker; so451 skips one the ring already reaches (BC5_0451_STREAM_ONCE)")
