# BC5 exp 0451 (u94, tag kd451): kr451 follows the kernel log with read() on the raw pipe, not through a FILE; backend
# direct.cpp (after mkvn451b.py). No word: kr451 is a catcher, and this changes only how it reads.
# usage: python3 -I mkkd451b.py <direct.cpp after mkvn451b.py> <out>
#
# Why (the 0454 agent's trace of u93, ~/bc5-data/captures/faults/wj451-20261209-134508-9807-stacks.txt): a soft-CP
# SIGSEGV went to KytyExceptionHandler, then Common::DbgExit, then glibc's _IO_flush_all. That took the stdio list lock
# and blocked on the FILE lock that bc5-kr451 held inside fgets while it waited for a kernel line. From then on every
# thread that opens or closes a FILE (bc5-ring's anon_vmas_read in sync_mappings, bc5-anonchk, the input thread)
# blocked on the list lock. Submits stopped, the GPU starved, and the kernel's gfx timeout ended the boot.
# With read() on the fd, kr451 holds no stdio lock while it waits.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in direct.cpp")
if "tag kd451" in t:
    sys.exit("kd451 already in")


def sub(old, new):
    global t
    n = t.count(old)
    if n != 1:
        sys.exit(f"{n} matches: {old[:80]!r}")
    t = t.replace(old, new)


sub("    FILE *f = fdopen(fd[0], \"r\");\n"
    "    if (f == nullptr) return;\n"
    "    char line[1024];\n"
    "    int echoed = 0;\n"
    "    while (std::fgets(line, sizeof line, f) != nullptr) {\n",
    "    // exp 0451 (u94, tag kd451): read() on the raw fd, so no stdio lock is held while waiting\n"
    "    char line[1024];\n"
    "    int echoed = 0;\n"
    "    std::string kd_acc;\n"
    "    auto kd_next = [&]() -> bool {\n"
    "        for (;;) {\n"
    "            const std::size_t nl = kd_acc.find('\\n');\n"
    "            if (nl != std::string::npos) {\n"
    "                const std::size_t n = std::min<std::size_t>(nl, sizeof line - 2);\n"
    "                std::memcpy(line, kd_acc.data(), n);\n"
    "                line[n] = '\\n', line[n + 1] = 0;\n"
    "                kd_acc.erase(0, nl + 1);\n"
    "                return true;\n"
    "            }\n"
    "            char b[1024];\n"
    "            const ssize_t r = ::read(fd[0], b, sizeof b);\n"
    "            if (r < 0 && errno == EINTR) continue;\n"
    "            if (r <= 0) return false;\n"
    "            kd_acc.append(b, static_cast<std::size_t>(r));\n"
    "            if (kd_acc.size() > 65536) kd_acc.erase(0, kd_acc.size() - 65536);\n"
    "        }\n"
    "    };\n"
    "    while (kd_next()) {\n")
open(out, "wb").write(t.encode())
print("kd451: 1 replacement")
