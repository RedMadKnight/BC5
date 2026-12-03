#!/usr/bin/env python3
# bake 0448f (b), after B4 of 12-02 12:01 (the FIRST title, lean: an acb waited 83 s on a label no submitted job writes;
# our fence timeout fired only 80 s late). Tag cs448c.
#   mkf6i.py <unit after mkf6h.py (1cd86f35)>
# A post went to the queue of the thread's LAST fence (t_cq_class), and that class was never reset: when a submission
# pushed no fence of its own (a synchronous one, or one not pending), the post that follows it (a dcb's host replay: its
# label writes and EOP events for a no-marks dcb) went to the compute queue of the thread's last acb, behind a compute job
# that may wait on the GPU for the title's next dcb. The title then never got the event or label it waits for and never
# submitted the writer; and the replay's CPU waits held that compute queue's thread, so its fence timeout came late.
# Fix: every submit_now starts with the graphics class; its own fence (if any) sets the class the following post takes.
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '1cd86f35', 'not the unit after mkf6h.py'
s = raw.decode('utf-8', 'surrogateescape')
a = '''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
	if (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) {
		return;
	}
'''
assert s.count(a) == 1
s = s.replace(a, '''static void submit_now(const uint32_t* ib, uint32_t num_dwords, const char* kind, int ring, const Chain* chain) {
	t_cq_class = 0; // exp 0448 (tag cs448c): a post after this submission follows ITS fence, or the graphics queue; never a stale compute class
	if (g_stage == Stage::Off || !g_dev || ib == nullptr || num_dwords == 0) {
		return;
	}
''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf6i: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
