# BC5 exp 0451 (tag aw451, c17): aw451c's per-buffer record reset at each submit, libAmpr.cpp after mkaw451c.py.
# usage: python3 -I mkaw451d.py <src/libs/libAmpr.cpp after mkaw451c.py> <out>
# c16t4: buffer addresses are reused, so a buffer's record (first run, reads, waits) summed every use of its address
# (first runs read -50 to -77 s). Each submit through q451's path now starts the buffer's record afresh. A buffer that
# never passes there keeps summing (none was seen).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
old = "\tconst size_t ahead = oq.size();\n"
assert t.count(old) == 1, "not exactly once: " + old
t = t.replace(old, old + "\t{ // c17: a new use of this buffer address\n\t\tstd::lock_guard lk0(g_mu);\n\t\tg_life.erase(cb);\n\t}\n")
open(out, "wb").write(t.encode("utf-8"))
print("mkaw451d: ok")
