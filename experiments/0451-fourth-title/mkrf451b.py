# BC5 exp 0451 (tag rf451): candidate fix after u63a, backend/direct.cpp (after mkco451b.py). BC5_0451_RC_FREE_STALE=1.
# usage: python3 -I mkrf451b.py <direct.cpp> <out>
#
# Why (u63a, 2026-12-08 09:03): the run held at about 80 s with no GPU line. 907 rc451 continuations had "its job ...
# passed its fence before VALID was seen (a reset?); its buffer is kept" (u61a 30, u62a 75). Each kept record holds
# one pool buffer for good, so the pool reached its cap (1024 buffers, og451 "SHORT"), every later submit with a
# REWIND waited for a buffer (bw451 waits, wu451 #8192), the title's submissions stopped (jt451: 2491 jobs, then
# none), and 30 s later came the title's own null write (exit 65, its stall watchdog, u58 analysis item 4).
# A record whose job has passed its fence is not waited on by the GPU any more: the hook sat in that job's copy, and
# the job is done. VALID never came because the CP never reached that REWIND (a dead image, u58 analysis item 1, from
# BC5_0451_REWIND_ALL's hooks of every REWIND). Keeping the buffer protects nothing.
# rf451 (fix, normal and lean, off unless set): the rc451 poller, at the start of each round under g_mu, frees every
# record that is finished (its job's fence passed) and not built, through the same free_rec_locked as a built one.
# Done in the poller's round, not in at_finish, because the poller builds due records outside g_mu and a record must
# not be freed under it (records are erased only by the poller or once built). A count line at 1, 2, 4, 8 ... frees.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("inline void poller() {\n    pthread_setname_np(pthread_self(), \"bc5-rc451\");\n",
    "inline bool rf451_on() { // exp 0451 (tag rf451): see mkrf451b.py\n"
    "    static const bool b = [] {\n"
    "        const bool v = pi451::env1(\"BC5_0451_RC_FREE_STALE\");\n"
    "        if (v) std::fprintf(stderr, \"[bc5] exp 0451 (tag rf451): BC5_0451_RC_FREE_STALE=1 (a continuation whose job passed its fence with no VALID frees its pool buffer)\\n\");\n"
    "        return v;\n"
    "    }();\n"
    "    return b;\n"
    "}\n"
    "inline std::uint64_t g_rf451_freed = 0; // under g_mu\n"
    "inline void poller() {\n    pthread_setname_np(pthread_self(), \"bc5-rc451\");\n")
sub("            ph(11); // pb451: polling\n            bool pending = false;\n",
    "            ph(11); // pb451: polling\n"
    "            if (rf451_on()) // exp 0451 (tag rf451): records of finished jobs that never saw VALID; no record is in a due list here\n"
    "                for (auto it = g_recs.begin(); it != g_recs.end();) {\n"
    "                    if ((*it)->finished && !(*it)->done) {\n"
    "                        const std::uint64_t k = ++g_rf451_freed;\n"
    "                        if ((k & (k - 1)) == 0)\n"
    "                            std::fprintf(stderr, \"[bc5] exp 0451 (tag rf451): continuation #%llu (job seq %llu, pool buffer %zu) freed: its job passed its fence with no VALID (#%llu)\\n\",\n"
    "                                         static_cast<unsigned long long>((*it)->id), static_cast<unsigned long long>((*it)->seq), (*it)->buf, static_cast<unsigned long long>(k));\n"
    "                        it = free_rec_locked(it);\n"
    "                    } else {\n"
    "                        ++it;\n"
    "                    }\n"
    "                }\n"
    "            bool pending = false;\n")
open(out, "wb").write(t.encode("utf-8"))
print("rf451b: the rc451 poller frees a continuation whose job passed its fence with no VALID (BC5_0451_RC_FREE_STALE=1)")
