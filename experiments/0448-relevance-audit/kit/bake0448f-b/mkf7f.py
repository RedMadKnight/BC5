#!/usr/bin/env python3
# bake 0448f (b): no ring sharing behind a waiting queue (tag pl448), and xq448 off by default.
# pl439's placement keeps every compute ring that holds another guest queue's wait-carrying job closed to all other
# queues, and gives a wait-carrying job only a ring with no other queue's job in flight; a job that finds no such ring is
# held on the host. After 2 s of holding it placed the job anyway, on the least-loaded ring: behind another queue's
# waiting job, the shape of a ring deadlock (a GPU wait lasts as long as the title makes it last). With
# BC5_0448_PL_NOSHARE (std::getenv: lean too; on unless "0") the hold lasts until a ring qualifies; the exit flag still
# ends a hold (the exit drain). "0" gives the 2-s placement back (A/B).
# The third title's picture needs the GPU-kept waits whose writer is not yet submitted (the XQ-off run za-SW1-180410 was
# dark), so xq448 (BC5_0448_XQ_WRITER) is now off unless "1": exp 0439's rule, every cross-queue wait on the GPU.
#   mkf7f.py <unit after mkf7e.py (e8af6913)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'e8af6913', 'not the unit after mkf7e.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''// exp 0448 (tag xq448): BC5_0448_XQ_WRITER (std::getenv: lean too; on unless "0"): a cross-queue wait stays on the GPU
// only when it is met now or a submitted job's write will meet it, so no waiting job holds a ring in front of its writer.
static bool xq448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_XQ_WRITER");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();''', '''// exp 0448 (tag xq448): BC5_0448_XQ_WRITER (std::getenv: lean too; off unless "1", tag pl448: the third title's picture
// needs the GPU waits whose writer is not yet submitted): a cross-queue wait stays on the GPU only when it is met now or a
// submitted job's write will meet it.
static bool xq448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_XQ_WRITER");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();''')
rep('''// XQ_RING's placement (xq_ring_for), lean: -1 when off
static int pl439_ring_for(''', '''// exp 0448 (tag pl448): BC5_0448_PL_NOSHARE (std::getenv: lean too; on unless "0"): a held placement waits until a ring
// qualifies, never the 2-s placement behind another queue's waiting job
static bool pl448_noshare() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_PL_NOSHARE");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
// XQ_RING's placement (xq_ring_for), lean: -1 when off
static int pl439_ring_for(''')
rep("		if (hold && SoftCp::now_ns() - th >= 2'000'000'000ull) {\n",
    "		if (hold && (g_pl_exit.load() || (!pl448_noshare() && SoftCp::now_ns() - th >= 2'000'000'000ull))) { // exp 0448 (tag pl448)\n")
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7f: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
