#!/usr/bin/env python3
# bake 0448f kitS7 (tag wf450b; exp 0450), on the kitS6 unit e254ab8a (mkr450f.py). kitS6's writer-first hold opened
# the submit gate (sg448_hold_point) before it held. That gate (BC5_0448_SUBMIT_GATE, F951) keeps a game-thread submit
# call's GPU work from starting before the call has returned, or before the call's first CPU-served wait. Before kitS6
# a dcb wait that xq439 keeps for the GPU was not such a point. So every kitS6 hold let the call's earlier work start
# while the call was still open, as without F951. That is the slot handshake's race (F946), in every title that
# reaches a hold.
# kitS6's acceptance (12-04): the third title hung on lean at 34.2 s (record 20261204-150238; the GFX ring and compute
# rings 1.1.0 and 1.2.0 timed out together; ring 1.1.0's queue was in an IB, its header dump cycling on WAIT_REG_MEM).
# The first title had a lean box-down (record 20261204-150029). Lean has no journal, so neither is tied to the hold by a
# line. This change removes the one thing in the hold that changes what the GPU sees ahead of the call's return.
# The hold no longer opens the gate. The thread's held chain still goes to the kernel first (chain_flush): its label
# writes are then registered, so a wait on one of them is released by rule 2 at once. Its jobs stay behind the gate
# until the call returns, as at any other point of the call.
# Why no deadlock: the hold ends when a writer is submitted, not when it runs. If the writer's submit itself depends on
# the gated work (bc5-ring leaves an acb in its queue until a label the gated work writes is met), rule 3 (that
# label written before the wait, in this dcb) or rule 5 (two bc5-ring passes, no taken writer) ends the hold.
#   mkr450g.py <unit e254ab8a> <out>
import hashlib, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'e254ab8a', 'not the kitS6 unit e254ab8a (mkr450f.py)'
s = raw.decode('utf-8', 'surrogateescape')
assert 'wf450b' not in s

a = ('\tsg448_hold_point(); // exp 0448 (tag sg448): the call\'s earlier work goes now\n'
     '\tchain_flush(1);     // ADR 0010: the thread\'s held chain goes first\n')
b = ('\tchain_flush(1); // ADR 0010: the thread\'s held chain goes first; exp 0450 (tag wf450b): the submit gate stays closed (F951)\n')
assert s.count(a) == 1, s.count(a)
s = s.replace(a, b)

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print(sys.argv[2], hashlib.md5(out).hexdigest()[:8])
