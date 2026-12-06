# BC5 exp 0451 (tag rp451): u29p's backend part, after mkif451b.py (direct.cpp, normal and lean).
# usage: python3 -I mkrp451b.py <direct.cpp after mkif451b.py> <out>
# BC5_0451_RC_POOL_FULL=1 (default off): rc451's pool is made whole (all kPoolMax = 64 buffers of 1 MiB, 64 MiB of
# GTT) at the first submit that has a REWIND to hook, so every later job's BO list names all of them.
# Why (u29o, u29c): a continuation can only take a buffer its job's BO list already names (take(rec.pool_lim)); the
# submit grew the pool to the REWINDs it saw plus 4 spare, and nested REWINDs in a continuation used them up. Then "its
# tail runs as copied": the REWIND's VALID stays clear in the copy and the chain the title wrote after it is NOP-ed, so
# the rest of the frame is lost. In u29o the second such case came just before the F956 hang, in the hung wait's range.
# Diagnostic (with the switch): a line for every REWIND that still finds no buffer at the submit (the continuation path
# already prints one).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("inline long take(std::size_t lim) { // caller holds g_mu; a free buffer below lim, its word cleared\n",
    "inline bool pool_full_on() { // exp 0451 (tag rp451): BC5_0451_RC_POOL_FULL, see mkrp451b.py\n"
    "    static const bool b = [] {\n"
    "        const bool v = pi451::env1(\"BC5_0451_RC_POOL_FULL\");\n"
    "        if (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag rp451): BC5_0451_RC_POOL_FULL=1 (rc451's pool made whole, %zu buffers, at the first REWIND: a nested REWIND always finds one)\\n\", kPoolMax);\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n"
    "inline long take(std::size_t lim) { // caller holds g_mu; a free buffer below lim, its word cleared\n")
sub("        while (need != 0 && free_n < need + 4 && rc451::alloc_one(impl_->dev)) free_n++, grew = true;\n",
    "        while (need != 0 && free_n < need + 4 && rc451::alloc_one(impl_->dev)) free_n++, grew = true;\n"
    "        if (need != 0 && rc451::pool_full_on() && rc451::g_pool_n < rc451::kPoolMax) { // exp 0451 (tag rp451)\n"
    "            while (rc451::alloc_one(impl_->dev)) free_n++, grew = true;\n"
    "            std::fprintf(stderr, \"[bc5] exp 0451 (tag rp451): rc451's pool is %zu buffers%s\\n\", rc451::g_pool_n,\n"
    "                         rc451::g_pool_n < rc451::kPoolMax ? \" (an allocation failed: short of the whole pool)\" : \"\");\n"
    "        }\n")
sub("""            if (b < 0) { // no buffer: the piece stays as filtered (the old way), its size as it was
                rc451::g_np_pool++;
""", """            if (b < 0) { // no buffer: the piece stays as filtered (the old way), its size as it was
                rc451::g_np_pool++;
                if (rc451::pool_full_on()) // exp 0451 (tag rp451)
                    std::fprintf(stderr, "[bc5] exp 0451 (tag rp451): a REWIND without a pool buffer at the submit: %p +%zu (piece %zu of %zu, pool %zu): its tail runs as copied\\n",
                                 static_cast<const void *>(pieces[k].src), rc_r[k], k, pieces.size(), rc451::g_pool_n);
""")
open(out, "wb").write(t.encode("utf-8"))
print("rp451b: rc451's pool made whole at the first REWIND (BC5_0451_RC_POOL_FULL=1)")
