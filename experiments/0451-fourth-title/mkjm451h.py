# BC5 exp 0451 (tag jm451): u45's host part, src/libs/bc5LleAgc.cpp after mkbw451h.py: lb451's line names jm451's job
# pieces (bc5_rk451_where 10/11, see mkjm451b.py). Nothing else changes on the host: the replay already asks
# bc5_rk451_done, which now also answers for job pieces when BC5_0451_JOB_MARKS_ALL=1.
# usage: python3 -I mkjm451h.py <src/libs/bc5LleAgc.cpp after mkbw451h.py> <out>
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub('''	const char* rk = wh == 1 ? "in an rc451 piece the GPU RUNS (rk451 missed it)" : wh == 0 ? "in an rc451 piece, filtered off the GPU there" : wh == -1 ? "in no rc451 piece" : "rc451 not asked";''',
    '''	const char* rk = wh == 1 ? "in an rc451 piece the GPU RUNS (rk451 missed it)" : wh == 0 ? "in an rc451 piece, filtered off the GPU there" : wh == 11 ? "in a job piece the GPU RUNS (jm451 missed it)" : wh == 10 ? "in a job piece, filtered off the GPU there" : wh == -1 ? "in no registered piece" : "rc451 not asked"; // jm451''')
open(out, "wb").write(t.encode("utf-8"))
print("jm451h: lb451 names job pieces")
