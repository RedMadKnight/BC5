# BC5 exp 0451 (tag fp451): bc5-flipdone posts every queued EOP flip at once, and a second thread waits for the
# flips and clears their labels in order; unit src/libs/bc5LleAgc.cpp (after mkfc451h.py).
# Word BC5_0451_FLIP_POST_AHEAD=1, off in code, normal and lean (its line is normal only).
# usage: python3 -I mkfp451h.py <bc5LleAgc.cpp> <out>
#
# Why (c11, the third title): with CLEAR_AT_FLIP=2 the third title's frames come in lock-step pairs, about two per
# 6 vblanks (20.25 fps against 27-29). bc5-flipdone is one serial thread. For each flip it submits the deferred
# flip (fr451's post), then waits for that flip's completion (done-time, =2) or copy (=0), then clears the label.
# The next flip's post waits behind that wait, so VideoOut never has more than one of the title's flips queued.
# On the console a submitted flip goes into VideoOut's queue at once, and each label is cleared when its own flip
# is done.
# With the word, the post stays on bc5-flipdone. The wait and the clear (the same code, unchanged) move to
# bc5-flipclr, one thread fed in the order of the posts, so the clears keep their order and their point
# (completion for =2, the copy for =0).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode()
if "\r" in t:
    sys.exit("CR in bc5LleAgc.cpp")
if "tag fp451" in t:
    sys.exit("fp451 already in")

I7 = "\t" * 7
start = I7 + "if (Bc5Gc::Direct::cf451_done()) { // exp 0451 (tag cf451m): cleared once the copy's GPU work is done\n"
end_tail = (I7 + "Bc5Gc::fl439_note('D', it.second, Bc5Gc::g_flip_pending[it.second].load(), false, 0.0f, false, false); // exp 0439 (tag fl439)\n"
            "#endif\n")
if t.count(start) != 1:
    sys.exit(f"{t.count(start)} matches for the clear block's start")
a = t.index(start)
b = t.index(end_tail, a)
if b - a > 4000:
    sys.exit("the clear block is longer than expected")
b += len(end_tail)
block = t[a:b]
loop_head = (
    "\t\t\t\t\t\tpthread_setname_np(pthread_self(), \"bc5-flipdone\");\n"
    "\t\t\t\t\t\tfor (;;) {\n")
if t.count(loop_head) != 1:
    sys.exit("bc5-flipdone's loop head not found once")

# the wait + clear as a captureless lambda, defined before the loop
lam = ("\t\t\t\t\t\tpthread_setname_np(pthread_self(), \"bc5-flipdone\");\n"
       "\t\t\t\t\t\t// exp 0451 (tag fp451): the wait and the clear of one flip (as before), run here or on bc5-flipclr\n"
       "\t\t\t\t\t\tauto clear_one = [](const std::pair<int, int> it) {\n"
       + "".join(("\t" + ln if ln and not ln.startswith("#") else ln) + "\n" for ln in block.rstrip("\n").split("\n")) +
       "\t\t\t\t\t\t};\n"
       "\t\t\t\t\t\tstatic const bool fp451 = [] { // exp 0451 (tag fp451): see mkfp451h.py\n"
       "\t\t\t\t\t\t\tconst char* e = std::getenv(\"BC5_0451_FLIP_POST_AHEAD\");\n"
       "\t\t\t\t\t\t\tconst bool  v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
       "#ifndef BC5_LEAN\n"
       "\t\t\t\t\t\t\tstd::fprintf(stderr, \"[bc5] exp 0451 (tag fp451): BC5_0451_FLIP_POST_AHEAD=%d (bc5-flipdone posts each flip at once; bc5-flipclr waits and clears the labels in order)\\n\", v ? 1 : 0);\n"
       "#endif\n"
       "\t\t\t\t\t\t\treturn v;\n"
       "\t\t\t\t\t\t}();\n"
       "\t\t\t\t\t\tstatic std::mutex                      cm;\n"
       "\t\t\t\t\t\tstatic std::condition_variable         ccv;\n"
       "\t\t\t\t\t\tstatic std::deque<std::pair<int, int>> cq;\n"
       "\t\t\t\t\t\tif (fp451)\n"
       "\t\t\t\t\t\t\tstd::thread([clear_one] {\n"
       "\t\t\t\t\t\t\t\tpthread_setname_np(pthread_self(), \"bc5-flipclr\");\n"
       "\t\t\t\t\t\t\t\tfor (;;) {\n"
       "\t\t\t\t\t\t\t\t\tstd::pair<int, int> c;\n"
       "\t\t\t\t\t\t\t\t\t{\n"
       "\t\t\t\t\t\t\t\t\t\tstd::unique_lock lk(cm);\n"
       "\t\t\t\t\t\t\t\t\t\tccv.wait(lk, [] { return !cq.empty(); });\n"
       "\t\t\t\t\t\t\t\t\t\tc = cq.front();\n"
       "\t\t\t\t\t\t\t\t\t\tcq.pop_front();\n"
       "\t\t\t\t\t\t\t\t\t}\n"
       "\t\t\t\t\t\t\t\t\tclear_one(c);\n"
       "\t\t\t\t\t\t\t\t}\n"
       "\t\t\t\t\t\t\t}).detach();\n"
       "\t\t\t\t\t\tfor (;;) {\n")
call = (I7 + "if (fp451) { // exp 0451 (tag fp451): the wait and the clear on bc5-flipclr, in post order\n"
        + I7 + "\t{\n"
        + I7 + "\t\tstd::lock_guard lk(cm);\n"
        + I7 + "\t\tcq.push_back(it);\n"
        + I7 + "\t}\n"
        + I7 + "\tccv.notify_one();\n"
        + I7 + "} else {\n"
        + I7 + "\tclear_one(it);\n"
        + I7 + "}\n")
t = t[:a] + call + t[b:]
t = t.replace(loop_head, lam, 1)
open(out, "wb").write(t.encode())
print(f"fp451: the clear block ({b - a} bytes) moved into clear_one; bc5-flipclr behind the word")
