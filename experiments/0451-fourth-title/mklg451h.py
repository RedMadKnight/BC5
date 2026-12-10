# BC5 exp 0451 (tag lg451): u56's source fix for the flip labels, src/libs/bc5LleAgc.cpp (after mknr451h.py).
# Switch BC5_0451_LABELS_GUEST, off in code. Universal: every title that asks for its flip labels.
# usage: python3 -I mklg451h.py <bc5LleAgc.cpp> <out>
# u55 (lq451): sceVideoOutGetBufferLabelAddress hands the title BC5's g_labels, a host page from a static-init
# mmap(4096, rw, private, anonymous), outside the guest span. The title keeps that pointer in its own memory and
# writes it into its RELEASE_MEM / WAIT_REG_MEM packets. On the console the labels live in title-visible memory.
# With the switch, the first call allocates one 16-KiB page of direct memory and maps it CPU+GPU read-write
# through the same calls the title's direct memory uses (KernelAllocateDirectMemory, KernelMapDirectMemory), copies
# the labels already there, and points g_labels at it. Every later call, and every BC5 path that reads g_labels,
# then uses the guest page; the GPU sees it through the direct-memory mapping, so LABEL_MAP has nothing to map for
# it. If either call fails, a line says so and the host page stays.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("\t*out = Bc5Gc::g_labels;\n",
    "\t{ // exp 0451 (tag lg451): BC5_0451_LABELS_GUEST=1, the labels in guest (direct) memory; see mklg451h.py\n"
    "\t\tstatic const bool lg = [] {\n"
    "\t\t\tconst char* e = std::getenv(\"BC5_0451_LABELS_GUEST\");\n"
    "\t\t\tconst bool b = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lg451): BC5_0451_LABELS_GUEST=%d (the flip labels in guest direct memory)\\n\", b ? 1 : 0);\n"
    "\t\t\treturn b;\n"
    "\t\t}();\n"
    "\t\tstatic std::once_flag lg_once;\n"
    "\t\tif (lg) std::call_once(lg_once, [] {\n"
    "\t\t\tconstexpr size_t kLen = 0x4000;\n"
    "\t\t\tint64_t phys = 0;\n"
    "\t\t\tconst int ra = LibKernel::Memory::KernelAllocateDirectMemory(0, static_cast<int64_t>(LibKernel::Memory::KernelGetDirectMemorySize()), kLen, kLen, 0, &phys);\n"
    "\t\t\tvoid* va = nullptr;\n"
    "\t\t\tconst int rm = ra == 0 ? LibKernel::Memory::KernelMapDirectMemory(&va, kLen, 0x01 | 0x02 | 0x10 | 0x20, 0, phys, kLen) : -1;\n"
    "\t\t\tif (ra != 0 || rm != 0 || va == nullptr) {\n"
    "\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lg451): the guest page for the labels failed (allocate %d, map %d): the host page stays at %p\\n\", ra, rm, static_cast<void*>(Bc5Gc::g_labels));\n"
    "\t\t\t\treturn;\n"
    "\t\t\t}\n"
    "\t\t\tauto* g = static_cast<uint64_t*>(va);\n"
    "\t\t\tfor (size_t i = 0; i < Bc5Gc::kLabelsBytes / sizeof(uint64_t); ++i) g[i] = Bc5Gc::g_labels[i];\n"
    "\t\t\tstd::atomic_thread_fence(std::memory_order_seq_cst);\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lg451): the flip labels moved from the host page %p to guest direct memory %p (phys 0x%llx, 16 KiB, CPU+GPU rw)\\n\",\n"
    "\t\t\t             static_cast<void*>(Bc5Gc::g_labels), va, static_cast<unsigned long long>(phys));\n"
    "\t\t\tBc5Gc::g_labels = g;\n"
    "\t\t});\n"
    "\t}\n"
    "\t*out = Bc5Gc::g_labels;\n")

open(out, "wb").write(t.encode("utf-8"))
print("lg451h: the flip labels in guest direct memory (BC5_0451_LABELS_GUEST=1)")
