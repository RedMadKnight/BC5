#!/usr/bin/env python3
# bake 0448f (b), after the three lean runs of 12-02 10:08-10:18. Tags fm448b (the flip's own mark), dca448 (no drain in
# the decompress path), pr448b (the present waits for nothing when its flip's mark is kept).
#   mkf6e.py <unit after mkf6d.py (ef1111ec)> <videoOut.cpp after mkf6d.py (a0fa044e)>
# Run 1: "flip of index 2 (request 3929) ... compressed: the mark kept for this request 0, the latest state 1; ... last
# flipped index 2 seq 3937, mark 1". The mark VideoOut keeps for a request was read at VideoOutSubmitFlip from the
# INDEX's state (bc5_dc439_index_plain), and that state is one slot per index: a later flip of the same index (the
# title may reuse an index after a bounded flip-label wait) resets it, and the earlier flip's decompress callback wrote
# its result into whichever flip of the index was current. With the split queues the flip's post runs earlier relative
# to the title, so the overlap shows. Fix (fm448b): every flip carries its own outcome, keyed by its flip_seq: the
# decompress callback records it for ITS flip only (and touches the index's state only while it is still that flip),
# and the flip's post hands that outcome to VideoOut (bc5_dc439_index_plain answers it on that thread).
# Run 2: a compute job waiting on a label that no submitted job writes, the title thread not submitting it. One path in
# F stops the title thread on ALL completion queues: the decompress (dca439) waited up to 2 s for one of its 8 buffers
# and then fell back to drain(), which waits until every completion queue is empty, compute queues included, whose
# jobs may wait on the title's NEXT dcb: the title never submits it. Fix (dca448): the decompress buffers are a pool
# that grows (a buffer stays with its job until its callback); the pinned path never waits or drains.
# And the present (pr448b): with the request's own mark kept, the presenter no longer calls bc5_dc439_plain(), which
# waited for the NEWEST flip of the surface's address (another flip) to finish its decompress.
import hashlib, sys

p, v = sys.argv[1], sys.argv[2]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'ef1111ec', 'not the unit after mkf6d.py'
s = raw.decode('utf-8', 'surrogateescape')
rv = open(v, 'rb').read()
assert hashlib.md5(rv).hexdigest()[:8] == 'a0fa044e', 'not the videoOut.cpp after mkf6d.py'
t = rv.decode('utf-8', 'surrogateescape')


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:100], s.count(a))
    s = s.replace(a, b)


def repv(a, b):
    global t
    assert t.count(a) == 1, (a[:100], t.count(a))
    t = t.replace(a, b)


# --- fm448b: the per-flip record, before dc439_flip ---
rep('static void dc439_flip(int index) {\n', '''// exp 0448 (tag fm448b): each flip's own decompress outcome, by its flip_seq (-1 not known yet, 0 compressed, 1 plain);
// t_dc439_seq: the flip dc439_flip just judged (this thread); t_fm448_mark: the outcome VideoOut takes for the flip it is
// submitting on this thread (-2 none: the index's state as before)
static std::mutex             g_fm448b_mu;
static uint64_t               g_fm448b_seq[256]  = {};
static int                    g_fm448b_mark[256] = {};
static thread_local uint64_t  t_dc439_seq  = 0;
static thread_local int       t_fm448_mark = -2;
static void fm448b_set(uint64_t seq, int mark) {
	if (seq == 0) return;
	std::lock_guard lk(g_fm448b_mu);
	g_fm448b_seq[seq & 255u]  = seq;
	g_fm448b_mark[seq & 255u] = mark;
}
static int fm448b_get(uint64_t seq) {
	if (seq == 0) return -1;
	std::lock_guard lk(g_fm448b_mu);
	return g_fm448b_seq[seq & 255u] == seq ? g_fm448b_mark[seq & 255u] : -1;
}
static void dc439_flip(int index) {
	t_dc439_seq = 0; // exp 0448 (tag fm448b)
''')
rep('''		s            = *it;
	}
''', '''		s            = *it;
	}
	t_dc439_seq = s.flip_seq; // exp 0448 (tag fm448b)
	fm448b_set(s.flip_seq, -1);
''')
rep('''					x.how   = 1; // exp 0448 (tag fm448)
				}
			return;''', '''					x.how   = 1; // exp 0448 (tag fm448)
				}
			fm448b_set(s.flip_seq, 1); // exp 0448 (tag fm448b)
			return;''')
rep('''			if (x.index == index) x.how = 2; // exp 0448 (tag fm448)
		return;''', '''			if (x.index == index) x.how = 2; // exp 0448 (tag fm448)
		fm448b_set(s.flip_seq, 0); // exp 0448 (tag fm448b)
		return;''')
# --- dca448: a growing pool, no wait, no drain; the callback for its own flip ---
a = s.index('''		static std::vector<uint32_t>  bufs[8];''')
b = s.index('''			return;
		}
''', a) + len('''			return;
		}
''')
old = s[a:b]
assert old.count('post_on(0, [slot, index, sd, sw, sh](bool failed) {') == 1 and old.count('busy[slot].store(false);') == 1
new = '''		// exp 0448 (tag dca448): the decompress buffers are a pool that grows; a buffer stays with its job until the job's
		// callback (behind its fence): the title's thread never waits for one, never drains (a drain waits for every
		// completion queue, compute jobs that wait on the title's next dcb included)
		struct DcaBuf {
			std::vector<uint32_t> ib;
			std::atomic<bool>     busy {false};
		};
		static std::mutex          pool_mu;
		static std::deque<DcaBuf>  pool;
		DcaBuf*                    buf = nullptr;
		{
			std::lock_guard lk(pool_mu);
			for (DcaBuf& d: pool)
				if (!d.busy.load()) { buf = &d; break; }
			if (buf == nullptr) buf = &pool.emplace_back();
			buf->busy.store(true);
		}
#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean
		static std::atomic<uint64_t>  n_async {0};
#endif
		{
			buf->ib = bc5::dc439::build(s.block, s.w, s.h, dc439::g_vs_va, dc439::g_ps_va);
			const uint64_t fseq = s.flip_seq; // exp 0448 (tag fm448b)
			{ // exp 0439 (tag dp113): the present waits for this job's callback
				std::lock_guard lk(dc439::g_mu);
				for (auto& x: dc439::g_surf)
					if (x.index == index && x.flip_seq == fseq) x.pending = true;
			}
#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean
			const uint64_t k = n_async++;
			if (k < 4 || (k & 0xfffu) == 0)
				journal("dca439: flip index %d: the decompress submitted on the GFX ring without a drain (%" PRIu64 " so far, %zu buffers)\\n", index, k + 1, pool.size());
#endif
			submit_now(buf->ib.data(), static_cast<uint32_t>(buf->ib.size()), "dc439", bc5::direct::kGfxRing, nullptr);
			const uint64_t sd = s.data;
			const auto sw = s.w;
			const auto sh = s.h;
			post_on(0, [buf, index, fseq, sd, sw, sh](bool failed) { // exp 0448 (tag cs448b): the graphics queue, before the flip
				const bool ok = !failed && g_dev && !g_dev->wedged();
				fm448b_set(fseq, ok ? 1 : 0); // exp 0448 (tag fm448b): this flip's own outcome
				{
					std::lock_guard lk(dc439::g_mu);
					for (auto& x: dc439::g_surf)
						if (x.index == index && x.flip_seq == fseq) { // exp 0448 (tag fm448b): only while it is still this flip
							x.plain   = ok;
							x.pending = false; // exp 0439 (tag dp113)
							x.how     = ok ? 3 : 4; // exp 0448 (tag fm448)
						}
				}
				dc439::g_cv.notify_all(); // exp 0439 (tag dp113)
#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean
				if (ok) sr439b_dark(sd, sw, sh);
				if (ok) sr439c_display(sd, sw, sh);
#endif
				if (!ok) std::fprintf(stderr, "[bc5] exp 0439 (tag dca439): decompress of index %d (surface 0x%" PRIx64 ") FAILED; the present reads it compressed\\n", index, sd);
				buf->busy.store(false);
			});
			return;
		}
'''
s = s[:a] + new + s[b:]
# after the pool block, the old fall-back lines of the pinned path (n_fallback, its journal and FINDING) are unreachable: out
a = s.index('''			return;
		}
''', s.index('struct DcaBuf {')) + len('''			return;
		}
''')
b = s.index('	}\n	ib = bc5::dc439::build(s.block, s.w, s.h, dc439::g_vs_va, dc439::g_ps_va);', a)
tail = s[a:b]
assert 'n_fallback' in tail and 'FINDING' in tail, tail[:300]
s = s[:a] + s[b:]
# the stock path's end: its own outcome too
rep('''			if (x.index == index) {
				x.plain = ok;
				x.how   = ok ? 3 : 4; // exp 0448 (tag fm448)
			}
	}''', '''			if (x.index == index) {
				x.plain = ok;
				x.how   = ok ? 3 : 4; // exp 0448 (tag fm448)
			}
	}
	fm448b_set(s.flip_seq, ok ? 1 : 0); // exp 0448 (tag fm448b)''')
rep('static void dc439_flip(int) {}\n', 'static void dc439_flip(int) {}\nstatic thread_local uint64_t t_dc439_seq = 0;   // exp 0448 (tag fm448b)\nstatic thread_local int t_fm448_mark = -2;     // exp 0448 (tag fm448b)\nstatic int fm448b_get(uint64_t) { return -1; } // exp 0448 (tag fm448b)\n')
# --- the flip hands its own outcome to VideoOut ---
rep('''	Bc5Gc::Direct::dc439_flip(index); // exp 0439 (tag dc439): a compressed display buffer decompressed in place''',
    '''	Bc5Gc::Direct::dc439_flip(index); // exp 0439 (tag dc439): a compressed display buffer decompressed in place
	const uint64_t fm448b_seq = Bc5Gc::Direct::t_dc439_seq; // exp 0448 (tag fm448b): this flip's own record''')
rep('post_on(0, [handle, index, flip_mode, flip_arg](bool) {', 'post_on(0, [handle, index, flip_mode, flip_arg, fm448b_seq](bool) {')
rep('''			Bc5Gc::Direct::cs448_catch_up(); // exp 0448 (tag cs448b): the compute jobs the GPU has finished are processed first
			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''',
    '''			Bc5Gc::Direct::cs448_catch_up(); // exp 0448 (tag cs448b): the compute jobs the GPU has finished are processed first
			Bc5Gc::Direct::t_fm448_mark = fm448b_seq != 0 ? Bc5Gc::Direct::fm448b_get(fm448b_seq) : -2; // exp 0448 (tag fm448b)
			const int vo_rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
			Bc5Gc::Direct::t_fm448_mark = -2;''')
rep('''	const int rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);''',
    '''	Bc5Gc::Direct::t_fm448_mark = fm448b_seq != 0 ? Bc5Gc::Direct::fm448b_get(fm448b_seq) : -2; // exp 0448 (tag fm448b)
	const int rc = VideoOut::VideoOutSubmitFlip(handle, index, flip_mode, flip_arg);
	Bc5Gc::Direct::t_fm448_mark = -2;''')
rep('''extern "C" int bc5_dc439_index_plain(int index) {
''', '''extern "C" int bc5_dc439_index_plain(int index) {
	if (Libs::Bc5Gc::Direct::t_fm448_mark != -2) return Libs::Bc5Gc::Direct::t_fm448_mark; // exp 0448 (tag fm448b): the flip being submitted on this thread
''')
# --- pr448b: the present asks the surface's latest state only when no mark is kept for its request ---
repv('''			const int fm448_now  = bc5_dc439_plain(source_info.data.address) != 0 ? 1 : 0;
			const int fm448_kept = fm448_get(request_id);''',
     '''			const int fm448_kept = fm448_get(request_id);
			// exp 0448 (tag pr448b): with the request's own mark kept, no wait for another flip's decompress
			const int fm448_now = fm448_on() && fm448_kept >= 0 ? fm448_kept : (bc5_dc439_plain(source_info.data.address) != 0 ? 1 : 0);''')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
open(v, 'wb').write(t.encode('utf-8', 'surrogateescape'))
print('mkf6e: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8], 'videoOut', hashlib.md5(t.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
