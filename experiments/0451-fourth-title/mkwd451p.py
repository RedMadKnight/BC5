# BC5 exp 0451 (tag wd451): u29b, kernel/pthread.cpp after mkls451.py (and the other pthread.cpp scripts). Normal only.
# usage: python3 -I mkwd451p.py <src/kernel/pthread.cpp> <out>
#   bc5_ls451_dump_now(why): ls451's dump (Ls451Dump) on demand, for wd451's crash dump (mkwd451h.py).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
old = "static void Ls451Monitor() {\n"
assert t.count(old) == 1
t = t.replace(old, "extern \"C\" void bc5_ls451_dump_now(const char* why) { // exp 0451 (tag wd451): see mkwd451p.py\n"
                   "\tLs451Dump(why, Sy451Ns());\n"
                   "}\n" + old)
open(out, "wb").write(t.encode("utf-8"))
print("wd451p: ls451's dump on demand")
