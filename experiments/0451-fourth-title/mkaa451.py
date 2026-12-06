# BC5 exp 0451 (tag aa451): u29k's libAmpr part, after mkaf451.py (normal and lean).
# usage: python3 -I mkaa451.py <src/libs/libAmpr.cpp after mkaf451.py> <out>
# BC5_0451_AMM_ASYNC=1 (default off; needs q451, BC5_0451_AMM_SPLIT_RUN=1): the AMM submit calls
# (sceAmprAmmSubmitCommandBuffer and its two forms) always return at once. Under q451 an AMM buffer ran on its
# submitter whenever its queue was empty: u29j measured 0.7 s on average, 9.3 s at the longest, inside the title's
# call. On the PS5 the submit returns at once. Now every AMM-submitted buffer goes to the AMM queue's worker
# (q451's APR_AMM_QUEUE, or its priority's queue for a buffer with reads), in submit order. The worker keeps q451's
# per-queue order and its counter-write wake-up. The submit's own result (OK) is what the title got before whenever
# the buffer was queued. The tag am451 was taken by u7b's AMM queue change (in no kit); the switch word is the top's.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("constexpr size_t Q451_APR_QUEUE = 0; // exp 0451 (tag q451): the one APR queue while q451 is on\n",
    "constexpr size_t Q451_APR_QUEUE = 0; // exp 0451 (tag q451): the one APR queue while q451 is on\n"
    "static bool Aa451On() { // exp 0451 (tag aa451): BC5_0451_AMM_ASYNC, see mkaa451.py (off unless \"1\")\n"
    "\tstatic const bool b = [] {\n"
    "\t\tconst char* e = std::getenv(\"BC5_0451_AMM_ASYNC\");\n"
    "\t\tconst bool  v = e != nullptr && e[0] == '1' && e[1] == 0;\n"
    "\t\tif (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag aa451): BC5_0451_AMM_ASYNC=1 (an AMM submit always returns at once: its buffer goes to its queue's worker in submit order)\\n\");\n"
    "\t\treturn v;\n"
    "\t}();\n"
    "\treturn b;\n"
    "}\n")
sub("\t\tif (!oq.empty() || (Pq451On() && !g_pq451_held[own].empty())) { // its engine has a buffer pending or running: submit order per engine (pq451: or held)\n",
    "\t\tif ((gw451_amm_bytes >= 0 && Aa451On()) || !oq.empty() || (Pq451On() && !g_pq451_held[own].empty())) { // its engine has a buffer pending or running: submit order per engine (pq451: or held); exp 0451 (tag aa451): an AMM submit always queues\n")
open(out, "wb").write(t.encode("utf-8"))
print("aa451: an AMM submit always queues to its worker (BC5_0451_AMM_ASYNC=1)")
