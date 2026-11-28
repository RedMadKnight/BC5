#!/usr/bin/env python3
# BC5 exp 0439 (tag tl108, 11-27, the top session's first priority): the frame timeline. Normal build only (every line
# under #ifndef BC5_LEAN); nothing changes behaviour. BC5_0439_TL=<file>: one line per event, "t_ns kind arg" (CLOCK_MONOTONIC,
# buffered, flushed every second), for tl439.py to assemble into frames, gaps and histograms offline.
# Events (kind, where, arg):
#   1  a dcb's kernel submit returned (bc5LleAgc.cpp, the job record at submit_now)             the job's kernel seq
#   2  a dcb's fence signalled (the completion thread, rr439_done)                              the job's kernel seq
#   10 the title's flip call (SubmitEopFlip, each entry: the deferral paths re-enter it)          the buffer index
#   4  BC5 hands a flip to VideoOut (VideoOutSubmitFlip, both call sites)                       the buffer index
#   3  a GPU flip's EOP marker reached: the request Ready (videoOut.cpp FlipQueue::Complete)     the request id
#   9  a Ready flip not due yet (IsFlipDueLocked false: vblank count % (flip_rate + 1))         the vblank count
#   5  the present starts (m_presenter.Present for a flip request)                              the request's buffer index
#   6  the present returned and the flip event is triggered to the title (TriggerVideoOutEvents) flip_status.count
#   8  BC5's vblank (VideoOutDriver VblankEnd: vblank_status.count++)                           the vblank count
#   11 the flip rate the title set, once at the first present                                   cfg.flip_rate
# Usage: python3 mktl108.py <d2/new>   (bc5LleAgc.cpp and videoOut.cpp; after mkvo439.py and the rest of the kit)
import os
import sys

D = sys.argv[1]


def load(name):
    p = os.path.join(D, name)
    s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
    return p, s.replace('\r\n', '\n'), '\r\n' in s


def save(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))


def rep(s, a, b):
    assert s.count(a) == 1, (a[:100], s.count(a))
    return s.replace(a, b)


# ---- the unit: the recorder and four event sites
p, s, c = load('bc5LleAgc.cpp')
assert '(tag tl108)' not in s
s = rep(s, '''extern char** environ; // exp 0439 (tag qk439): the spawner's environment
''', '''extern char** environ; // exp 0439 (tag qk439): the spawner's environment
#ifndef BC5_LEAN
// exp 0439 (tag tl108): the frame timeline, BC5_0439_TL=<file> (see mktl108.py)
#include <time.h>
extern "C" void bc5_tl439(unsigned kind, unsigned long long arg) {
	static const char* path = std::getenv("BC5_0439_TL");
	if (path == nullptr || path[0] == 0) return;
	struct timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	const unsigned long long t = static_cast<unsigned long long>(ts.tv_sec) * 1000000000ull + static_cast<unsigned long long>(ts.tv_nsec);
	static std::mutex          mu;
	static FILE*               f    = nullptr;
	static unsigned long long  last = 0;
	std::lock_guard            lk(mu);
	if (f == nullptr) f = std::fopen(path, "w");
	if (f == nullptr) return;
	std::fprintf(f, "%llu %u %llu\\n", t, kind, arg);
	if (t - last > 1000000000ull) {
		std::fflush(f);
		last = t;
	}
}
#endif
''')
s = rep(s, '''		it.job.rr   = rr439_submit(n, kind, ring, t_queue_idx, ib, num_dwords, r.seq_no);''',
        '''		it.job.rr   = rr439_submit(n, kind, ring, t_queue_idx, ib, num_dwords, r.seq_no);
		if (kind != nullptr && std::strncmp(kind, "dcb", 3) == 0) bc5_tl439(1, r.seq_no); // exp 0439 (tag tl108)''')
s = rep(s, '''			rr439_done(j.rr);                                // exp 0439 (tag rr439)''',
        '''			rr439_done(j.rr);                                // exp 0439 (tag rr439)
			if (j.kind != nullptr && std::strncmp(j.kind, "dcb", 3) == 0) bc5_tl439(2, j.seq); // exp 0439 (tag tl108)''')
s = rep(s, '''			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''',
        '''#ifndef BC5_LEAN
			bc5_tl439(4, static_cast<unsigned long long>(index)); // exp 0439 (tag tl108)
#endif
			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''')
s = rep(s, '''	const int rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''',
        '''#ifndef BC5_LEAN
	bc5_tl439(4, static_cast<unsigned long long>(index)); // exp 0439 (tag tl108)
#endif
	const int rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''')
i = s.index('static KYTY_SYSV_ABI int SubmitEopFlip(int handle, int index, int flip_mode, int64_t flip_arg,')
j = s.index('{', i)
s = s[:j + 1] + '''
#ifndef BC5_LEAN
	bc5_tl439(10, static_cast<unsigned long long>(index)); // exp 0439 (tag tl108): the title's flip call (each entry)
#endif''' + s[j + 1:]
save(p, s, c)

# ---- videoOut.cpp: the queue's Ready, the due test, the present, the event, the vblank
p, v, c = load('videoOut.cpp')
assert '(tag tl108)' not in v and '(tag vo439)' in v
v = '''#ifndef BC5_LEAN
extern "C" void bc5_tl439(unsigned kind, unsigned long long arg); // exp 0439 (tag tl108), in bc5LleAgc.cpp
#endif
''' + v
v = rep(v, '''void FlipQueue::Complete(uint64_t request_id) {''', '''void FlipQueue::Complete(uint64_t request_id) {
#ifndef BC5_LEAN
	bc5_tl439(3, request_id); // exp 0439 (tag tl108): the GPU flip's EOP marker
#endif''')
v = rep(v, '''		vo439::not_due++; // exp 0439 (tag vo439)''', '''		vo439::not_due++; // exp 0439 (tag vo439)
		bc5_tl439(9, r.cfg->vblank_status.count); // exp 0439 (tag tl108)''')
v = rep(v, '''	m_presenter.Present(*r.frame);
''', '''#ifndef BC5_LEAN
	{ // exp 0439 (tag tl108)
		static bool rate_said = false;
		if (!rate_said) {
			rate_said = true;
			bc5_tl439(11, static_cast<unsigned long long>(r.cfg->flip_rate));
		}
		bc5_tl439(5, static_cast<unsigned long long>(r.index));
	}
#endif
	m_presenter.Present(*r.frame);
''')
v = rep(v, '''	TriggerVideoOutEvents(*r.cfg, VideoOutEventKind::Flip, reinterpret_cast<void*>(r.flip_arg));
''', '''#ifndef BC5_LEAN
	bc5_tl439(6, r.cfg->flip_status.count); // exp 0439 (tag tl108): the present returned, the flip event goes to the title
#endif
	TriggerVideoOutEvents(*r.cfg, VideoOutEventKind::Flip, reinterpret_cast<void*>(r.flip_arg));
''')
v = rep(v, '''			ctx.vblank_status.count++;
''', '''			ctx.vblank_status.count++;
#ifndef BC5_LEAN
			bc5_tl439(8, ctx.vblank_status.count); // exp 0439 (tag tl108)
#endif
''')
save(p, v, c)
print('mktl108: patched', D)
