#!/usr/bin/env python3
# bake 0448f (b): the second title's hang on the pinned layout (tag xq448). With BC5_0439_XQ_GFX / XQ_ACB on, every
# cross-queue memory wait went to the GPU, also one whose writer the title had not submitted yet. A waiting job holds
# its in-order ring, and guest queues share the seven pinned compute rings (w428's rotation) and the one GFX ring, so
# a writer submitted later behind it on the same ring never ran: a deadlock (the XQ-off run zs-SW1-180020 was clean).
# Now a wait stays on the GPU only when it is met now or its label's last pending write is already in a submitted job
# (ring_will_satisfy, the rule the words-off path uses); otherwise it takes the words-off path (the acb is held on the
# host, the dcb's wait served on the CPU). The backend's piece rule asks the same test through a hook (direct.hpp).
# BC5_0448_XQ_WRITER=0 gives exp 0439's rule back (A/B). Both builds; no diagnostic line.
#   mkf7e.py <unit after mkf7d.py (9e54af9f)>
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '9e54af9f', 'not the unit after mkf7d.py'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('static bool ring_will_satisfy(const uint32_t* p, bool is64, int ring); // experiment 0055\n',
    'static bool ring_will_satisfy(const uint32_t* p, bool is64, int ring, bool no_wait = false); // experiment 0055\n')
rep('''static bool ring_will_satisfy(const uint32_t* p, bool is64, int ring) {
	const uint32_t function = p[1] & 7u;
	const uint64_t a        = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
	const bool     game     = on_game_thread();
''', '''static bool ring_will_satisfy(const uint32_t* p, bool is64, int ring, bool no_wait) {
	const uint32_t function = p[1] & 7u;
	const uint64_t a        = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);
	const bool     game     = !no_wait && on_game_thread(); // exp 0448 (tag xq448): no_wait: an early writer is not on a ring yet
''')
rep('''static bool xq_keeps(const char* kind, uint64_t label, int ring) {
''', '''// exp 0448 (tag xq448): BC5_0448_XQ_WRITER (std::getenv: lean too; on unless "0"): a cross-queue wait stays on the GPU
// only when it is met now or a submitted job's write will meet it, so no waiting job holds a ring in front of its writer.
static bool xq448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_XQ_WRITER");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
static bool xq_keeps(const char* kind, uint64_t label, int ring, const uint32_t* p, bool is64) {
''')
rep('''	return xq_label_ok(label);
}
#ifndef BC5_LEAN
static int  xq_ring_for(''', '''	if (!xq_label_ok(label)) return false;
	return !xq448_on() || wait_satisfied(p, is64) || ring_will_satisfy(p, is64, ring); // exp 0448 (tag xq448): the writer is ahead
}
[[maybe_unused]] static const bool g_xq448_hook = [] { // exp 0448 (tag xq448): the backend's piece rule asks the same (no wait)
	if (xq448_on()) bc5::direct::set_xq448_wait_ahead([](const uint32_t* w, bool is64, int ring) { return wait_satisfied(w, is64) || ring_will_satisfy(w, is64, ring, true); });
	return true;
}();
#ifndef BC5_LEAN
static int  xq_ring_for(''')
rep('	if (xq_keeps("acb", label, ring)) { // exp 0439 (tag xq439)',
    '	if (xq_keeps("acb", label, ring, p, is64)) { // exp 0439 (tag xq439)')
rep('if (xq_keeps(kind, label, job_ring(kind))) { // exp 0439 (tag xq439)',
    'if (xq_keeps(kind, label, job_ring(kind), p, op == 0x93)) { // exp 0439 (tag xq439)')
assert s.count('xq_keeps(') == 3, s.count('xq_keeps(')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkf7e: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
