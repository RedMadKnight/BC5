# BC5 exp 0451 (u94, tag vb451): the host's soft CP follows an IB link, or reads a COND_EXEC flag, only when the target
# is GPU-mapped for its whole size; unit src/libs/bc5LleAgc.cpp (after mkvn451h.py). Switch BC5_0451_IB_VALIDATE=1, off
# in code; normal and lean (a fix; its lines are normal only).
# usage: python3 -I mkvb451h.py <bc5LleAgc.cpp> <out>
#
# Why (the 0454 agent's trace of u93 and u92): bc5-cq0 took SIGSEGV in SoftCp::execute, 4 or more nested
# indirect_buffer calls deep. It read 0x104ae000 in u93, 0xc0036300 in u92 (a PM4 header word), and 0x340 in u91a.
# These are garbage IB targets, and the first two are above ib454's 0x10000 floor.
# The ib454b port did not stop them because its check runs only when the walk reads from a job copy that differs from
# the guest's packet (q != buf + i). Words read live from guest memory, which is what every nested buffer is, are not
# checked at all apart from the floor.
# vb451: in indirect_buffer, a target not GPU-mapped for size*4 bytes (ib451_gpu_mapped, failing closed) is not
# followed. It is counted and printed with the packet's address, the target, the size, the depth, the parent buffer,
# and whether the words came from the job's copy or the guest's memory. COND_EXEC's flag read gets the same test for 4
# bytes; a flag that cannot be read counts as nonzero, so nothing is skipped.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in bc5LleAgc.cpp")
if "tag vb451" in t:
    sys.exit("vb451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


# 1. state and the test, before indirect_buffer
sub("static bool indirect_buffer(const uint32_t* p, int depth) {\n"
    "\tconst uint64_t a     = addr64(p[1], p[2], 0xffu);\n",
    "static bool vb451_on() { // exp 0451 (u94, tag vb451): BC5_0451_IB_VALIDATE, see mkvb451h.py\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_IB_VALIDATE\");\n"
    "\t\tconst bool  v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vb451): BC5_0451_IB_VALIDATE=%d (an IB link or COND_EXEC flag of the soft CP is followed only when GPU-mapped for its size)\\n\", v ? 1 : 0);\n"
    "#endif\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n"
    "static thread_local const uint32_t* t_vb451_parent = nullptr; // exp 0451 (u94, tag vb451): the buffer the link was read in\n"
    "static thread_local bool            t_vb451_copy   = false;   // its words came from the job's copy, not the guest's memory\n"
    "static std::atomic<uint64_t>        g_vb451_refused {0}, g_vb451_cond {0};\n"
    "static bool indirect_buffer(const uint32_t* p, int depth) {\n"
    "\tconst uint64_t a     = addr64(p[1], p[2], 0xffu);\n")
# 2. the check after the floor
sub("\tif (t_ib439_nest++ == 0) t_ib439_budget = static_cast<uint32_t>(bc5::ib_chain::kMaxChainPieces + bc5::ib_chain::kMaxCallPieces);\n",
    "\tif (vb451_on() && !Direct::ib451_gpu_mapped(a, static_cast<uint64_t>(size) * 4u)) { // exp 0451 (u94, tag vb451)\n"
    "\t\tconst uint64_t k = g_vb451_refused.fetch_add(1, std::memory_order_relaxed) + 1;\n"
    "#ifndef BC5_LEAN\n"
    "\t\tif (k <= 32 || (k & (k - 1)) == 0)\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (u94, tag vb451): IB link #%llu not followed: packet at %p [%08x %08x %08x %08x] -> 0x%llx, %u dwords, depth %d, chain %d, parent buffer %p, words from %s\\n\",\n"
    "\t\t\t             static_cast<unsigned long long>(k), static_cast<const void*>(p), p[0], p[1], p[2], p[3], static_cast<unsigned long long>(a), size, depth, chain ? 1 : 0,\n"
    "\t\t\t             static_cast<const void*>(t_vb451_parent), t_vb451_copy ? \"the job's copy\" : \"the guest's memory\");\n"
    "#else\n"
    "\t\t(void)k;\n"
    "#endif\n"
    "\t\treturn chain;\n"
    "\t}\n"
    "\tif (t_ib439_nest++ == 0) t_ib439_budget = static_cast<uint32_t>(bc5::ib_chain::kMaxChainPieces + bc5::ib_chain::kMaxCallPieces);\n")
# 3. the parent at the call in execute
sub("\t\t\t\t\tif (indirect_buffer(q, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n",
    "\t\t\t\t\tt_vb451_parent = buf, t_vb451_copy = q != buf + i; // exp 0451 (u94, tag vb451)\n"
    "\t\t\t\t\tif (indirect_buffer(q, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n")
# 4. COND_EXEC's flag
sub("\t\t\t\t\tif (a != 0 && *reinterpret_cast<volatile uint32_t*>(a) == 0) {\n"
    "\t\t\t\t\t\tlen += exec_count;\n"
    "\t\t\t\t\t}\n",
    "\t\t\t\t\tconst bool vb_ok = !vb451_on() || Direct::ib451_gpu_mapped(a, 4); // exp 0451 (u94, tag vb451): an unreadable flag counts as nonzero\n"
    "\t\t\t\t\tif (!vb_ok) g_vb451_cond.fetch_add(1, std::memory_order_relaxed);\n"
    "\t\t\t\t\tif (a != 0 && vb_ok && *reinterpret_cast<volatile uint32_t*>(a) == 0) {\n"
    "\t\t\t\t\t\tlen += exec_count;\n"
    "\t\t\t\t\t}\n")
open(out, "wb").write(t.encode())
print("vb451: 4 replacements")
