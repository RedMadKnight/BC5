# BC5 exp 0451 (tags nr451, lq451): u55's host part, src/libs/bc5LleAgc.cpp (after mklm451h.py). See mknr451b.py.
# usage: python3 -I mknr451h.py <bc5LleAgc.cpp> <out>
# nr451 (BC5_0451_INPLACE_NOREPLAY, read by the backend): the soft CP's execute() treats a packet the backend names
# as run in place as done, as it does for packets with a GPU mark, so its writes and waits are not repeated on the
# CPU. Not after a failed submission (t_replay_failed): then the CPU replay is the only execution.
# lq451 (BC5_0451_LABEL_OWNER=1, a catcher): sceVideoOutGetBufferLabelAddress prints the pointer it hands the title
# (BC5's g_labels: a static-init mmap of 4096 bytes, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, exp 0071),
# the guest address of the title's variable that receives it, whether each lies in the guest span
# (0x40000-0xfbffffffff), and the /proc/self/maps line that holds g_labels.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("extern \"C\" __attribute__((weak)) bool bc5_lm451_owned(unsigned long va); // exp 0451 (tag lm451): the backend's label grains (file scope)\n",
    "extern \"C\" __attribute__((weak)) bool bc5_lm451_owned(unsigned long va); // exp 0451 (tag lm451): the backend's label grains (file scope)\n"
    "extern \"C\" __attribute__((weak)) int bc5_nr451_inplace(const unsigned int* p); // exp 0451 (tag nr451): the backend's, see mknr451b.py\n")
sub("\t\tif (!done && t_gpu_done.empty() && !t_replay_failed && nm451_on() && bc5_rk451_done != nullptr && bc5_rk451_done(buf + i) != 0) done = true; // exp 0451 (tag nm451)\n",
    "\t\tif (!done && t_gpu_done.empty() && !t_replay_failed && nm451_on() && bc5_rk451_done != nullptr && bc5_rk451_done(buf + i) != 0) done = true; // exp 0451 (tag nm451)\n"
    "\t\tif (!done && !t_replay_failed && bc5_nr451_inplace != nullptr && bc5_nr451_inplace(buf + i) != 0) done = true; // exp 0451 (tag nr451): it ran in place on the GPU\n")
sub("\t*out = Bc5Gc::g_labels;\n\tstatic int logged = 0;\n",
    "\t*out = Bc5Gc::g_labels;\n"
    "\t{ // exp 0451 (tag lq451): BC5_0451_LABEL_OWNER=1, a catcher\n"
    "\t\tstatic const bool lo = [] { const char* e = std::getenv(\"BC5_0451_LABEL_OWNER\"); return e != nullptr && e[0] == '1' && e[1] == 0; }();\n"
    "\t\tstatic std::atomic<int> lo_n {0};\n"
    "\t\tif (lo && lo_n++ < 8) {\n"
    "\t\t\tconst uint64_t l = reinterpret_cast<uint64_t>(Bc5Gc::g_labels), o = reinterpret_cast<uint64_t>(out);\n"
    "\t\t\tauto in_span = [](uint64_t a) { return a >= 0x40000ull && a < 0xfc00000000ull ? 1 : 0; };\n"
    "\t\t\tchar vma[160] = \"not found\";\n"
    "\t\t\tif (FILE* f = std::fopen(\"/proc/self/maps\", \"r\")) {\n"
    "\t\t\t\tchar ln[256];\n"
    "\t\t\t\twhile (std::fgets(ln, sizeof ln, f) != nullptr) {\n"
    "\t\t\t\t\tunsigned long long a0 = 0, a1 = 0;\n"
    "\t\t\t\t\tif (std::sscanf(ln, \"%llx-%llx\", &a0, &a1) == 2 && l >= a0 && l < a1) {\n"
    "\t\t\t\t\t\tln[strcspn(ln, \"\\n\")] = 0;\n"
    "\t\t\t\t\t\tstd::snprintf(vma, sizeof vma, \"%s (%llu KiB)\", ln, (a1 - a0) / 1024);\n"
    "\t\t\t\t\t\tbreak;\n"
    "\t\t\t\t\t}\n"
    "\t\t\t\t}\n"
    "\t\t\t\tstd::fclose(f);\n"
    "\t\t\t}\n"
    "\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag lq451): GetBufferLabelAddress(%d) hands the title 0x%llx (BC5's g_labels, %llu bytes used: static-init mmap(4096, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS)); in the guest span %d; the title's variable at 0x%llx, in the guest span %d; VMA %s\\n\",\n"
    "\t\t\t             handle, static_cast<unsigned long long>(l), static_cast<unsigned long long>(Bc5Gc::kLabelsBytes), in_span(l), static_cast<unsigned long long>(o), in_span(o), vma);\n"
    "\t\t}\n"
    "\t}\n"
    "\tstatic int logged = 0;\n")

open(out, "wb").write(t.encode("utf-8"))
print("nr451h: the replay skips in-place packets; lq451 names the label owner")
