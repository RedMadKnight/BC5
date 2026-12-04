#!/usr/bin/env python3
# bake 0448f kitS3 (tag sm448), on kitRz's src/kernel/semaphore.cpp 2c116089 (mktree448z.py's output): a signal stops at
# the first queued waiter that needs more than is left. Measured on a PS5 (firmware 13.590.001, attr 1, 2 and 0) and
# recorded by AnyPS5 (boykopovar/AnyPS5 80a2fcf620, GPL-2.0, like BC5's host: core/libs/prx/libkernel/Semaphore/src/
# Semaphore.cpp:84-89, docs/dev/debt/changes/fix-libkernel-sema-queue-head.md, commit c5758e7dff). KytyPlus'
# WakeWaiters walks every waiter and serves any that fits, so a smaller later waiter overtakes a larger head: a
# wake-order difference, a candidate for the first title's rare "Access to Invalid Handle" assertion (F-row of kitRz).
# A waiter that times out does not hand its tokens on (as before: no WakeWaiters on that path); a new Wait or a Poll
# still takes tokens that are there (as before, and as AnyPS5). Word BC5_0448_SEMA_HEAD (std::getenv: lean too; on
# unless "0": "0" is KytyPlus' walk).
#   mksm448.py <semaphore.cpp 2c116089> <out>
import hashlib, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '2c116089', 'not kitRz semaphore.cpp 2c116089'
s = raw.decode('utf-8', 'surrogateescape')
assert 'sm448' not in s


def rep(a, b, count=1):
    global s
    lf, crlf = chr(10), chr(13) + chr(10)
    if s.count(a) == 0 and s.count(a.replace(lf, crlf)) == count:
        a, b = a.replace(lf, crlf), b.replace(lf, crlf)
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''void KernelSemaPrivate::WakeWaiters() {
	for (auto* waiter: m_waiting_threads) {
		if (!waiter->ready && waiter->need_count <= m_count) {
''', '''// exp 0448 (tag sm448): BC5_0448_SEMA_HEAD (on unless "0"): the walk stops at the first waiter that needs more than is
// left, as on the console (AnyPS5 Semaphore.cpp:84-89, measured on firmware 13.590.001); "0": every waiter that fits.
static bool Bc5SemaHead0448() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_SEMA_HEAD");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0448 (tag sm448): BC5_0448_SEMA_HEAD=%d (1: a signal stops at the first waiter that needs more than is left)\\n", b ? 1 : 0);
		return b;
	}();
	return v;
}

void KernelSemaPrivate::WakeWaiters() {
	const bool head = Bc5SemaHead0448(); // exp 0448 (tag sm448)
	for (auto* waiter: m_waiting_threads) {
		if (head && !waiter->ready && waiter->need_count > m_count) {
			break; // exp 0448 (tag sm448): the head waits, and so does everyone behind it
		}
		if (!waiter->ready && waiter->need_count <= m_count) {
''')

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mksm448: semaphore.cpp', hashlib.md5(out).hexdigest()[:8])
