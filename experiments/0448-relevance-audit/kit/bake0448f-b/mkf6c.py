#!/usr/bin/env python3
# bake 0448f (b), after B2's second F run (12-02 08:26: the third title ended by itself at 44 s, exit 65, KytyPlus
# textureCache "compressed video-out read requires clean native GPU contents"; no GPU line), on the unit after mkf6b.py
# (06b21bad). Tag cs448b.
# What the one queue gave for free and the split took away (read):
# - the decompress job's callback (dca439: the surface's `plain`, which VideoOut reads at the flip as the flip's mark,
#   fm448) went through post(), i.e. to the queue of the thread's last fence: not always the graphics queue the flip's
#   post now goes to. With one queue it always ran before the flip. Now it goes to the graphics queue explicitly.
# - the flip's post waited, with one queue, until every earlier job's fence had been PROCESSED (bc5_ranges_complete, the
#   texture cache's view of what the GPU wrote), compute jobs included. A frame's compute job that writes the display
#   surface is finished on the GPU when the frame's marker dcb is (the title's dcb waits for it on the GPU), but the
#   host had not processed its fence yet. Now each compute ring has its own completion queue (a ring runs its jobs in
#   order, so a queue's head that the GPU has not finished means nothing behind it is finished either), and the flip's
#   post first waits until every compute queue has processed all the jobs the GPU HAS finished; it does not wait for a
#   job the GPU has not finished (the cycle of the first run).
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '06b21bad', 'not the unit after mkf6b.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''struct Cq {
	std::mutex              mutex;
	std::condition_variable cv;
	std::deque<CqItem>      items;
	std::once_flag          started;
};
static Cq                    g_cqs[4]; // exp 0448 (tag cs448): [source + 2 * class], class 0 graphics, 1 compute
static thread_local int      t_cq_class = 0; // exp 0448 (tag cs448): the class of this thread's last fence
''', '''struct Cq {
	std::mutex              mutex;
	std::condition_variable cv;
	std::deque<CqItem>      items;
	std::once_flag          started;
	int                     work_ring = -2; // exp 0448 (tag cs448b), under mutex: the item in hand: -2 none, -3 a post, else its job's ring
	uint64_t                work_seq  = 0;  // and its job's kernel seq
};
static constexpr int         kCs448Classes = 1 + bc5::direct::kComputeRings; // exp 0448 (tag cs448b): graphics, then one per compute ring
static Cq                    g_cqs[2 * kCs448Classes]; // exp 0448 (tag cs448): [source + 2 * class], class 0 graphics, 1 + ring a compute ring
static thread_local int      t_cq_class = 0; // exp 0448 (tag cs448): the class of this thread's last fence
''')
rep('''		if (it.fence) t_cq_class = it.job.cs448_ring >= 0 && it.job.cs448_ring != bc5::direct::kGfxRing ? 1 : 0;
		index += 2 * (it.fence || cls < 0 ? t_cq_class : (cls != 0 ? 1 : 0));''',
    '''		if (it.fence) t_cq_class = it.job.cs448_ring >= 0 && it.job.cs448_ring < bc5::direct::kComputeRings ? 1 + it.job.cs448_ring : 0; // tag cs448b: per ring
		index += 2 * (it.fence || cls < 0 ? t_cq_class : (cls > 0 && cls < kCs448Classes ? cls : 0));''')
rep('''			it = std::move(cq.items.front());
			cq.items.pop_front();
		}
		if (it.fence) {
			const PendingJob&          j = it.job;''', '''			it = std::move(cq.items.front());
			cq.items.pop_front();
			cq.work_ring = it.fence ? it.job.cs448_ring : -3; // exp 0448 (tag cs448b)
			cq.work_seq  = it.fence ? it.job.seq : 0;
		}
		if (it.fence) {
			const PendingJob&          j = it.job;''')
rep('''		g_cq_items--;
''', '''		{
			std::lock_guard lk(cq.mutex);
			cq.work_ring = -2; // exp 0448 (tag cs448b)
		}
		g_cq_items--;
''')
rep('''static void post_on(int cls, std::function<void(bool failed)> fn) { // exp 0448 (tag cs448)
	if (!g_async) {
		fn(false);
		return;
	}
	CqItem it;
	it.post = std::move(fn);
	cq_push(std::move(it), cls);
}
''', '''static void post_on(int cls, std::function<void(bool failed)> fn) { // exp 0448 (tag cs448)
	if (!g_async) {
		fn(false);
		return;
	}
	CqItem it;
	it.post = std::move(fn);
	cq_push(std::move(it), cls);
}
// exp 0448 (tag cs448b): at the flip's post, before VideoOut reads the surface: every compute queue has processed the jobs
// the GPU has finished (their fences: the texture cache's view of what they wrote). A queue stops counting at an item
// whose job the GPU has not finished (a ring runs in order: nothing behind it is finished); a post in hand is waited for.
static void cs448_catch_up() {
	if (!cs448_on() || !g_dev) return;
	for (int src = 0; src < 2; src++)
		for (int c = 1; c < kCs448Classes; c++) {
			Cq& q = g_cqs[src + 2 * c];
			for (;;) {
				if (g_pl_exit.load() || !g_dev || g_dev->wedged()) return;
				int      ring = -2;
				uint64_t seq  = 0;
				{
					std::lock_guard lk(q.mutex);
					if (q.work_ring != -2) ring = q.work_ring, seq = q.work_seq;
					else if (q.items.empty()) break;
					else if (q.items.front().fence) ring = q.items.front().job.cs448_ring, seq = q.items.front().job.seq;
					else ring = -3;
				}
				if (ring >= 0 && !g_dev->fence_signaled(ring, seq)) break; // not finished on the GPU: not this frame's writer
				std::this_thread::sleep_for(std::chrono::microseconds(50));
			}
		}
}
''')
rep('static void post_on(int, std::function<void(bool failed)> fn) { fn(false); } // exp 0448 (tag cs448)\n',
    'static void post_on(int, std::function<void(bool failed)> fn) { fn(false); } // exp 0448 (tag cs448)\nstatic void cs448_catch_up() {} // exp 0448 (tag cs448b)\n')
rep('''			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''',
    '''			Bc5Gc::Direct::cs448_catch_up(); // exp 0448 (tag cs448b): the compute jobs the GPU has finished are processed first
			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''')
# the decompress job's callback: the graphics queue, before the flip's post
rep('''			post([slot, index, sd, sw, sh](bool failed) {''',
    '''			post_on(0, [slot, index, sd, sw, sh](bool failed) { // exp 0448 (tag cs448b): the graphics queue, before the flip''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf6c:', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
