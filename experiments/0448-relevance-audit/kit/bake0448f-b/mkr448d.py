#!/usr/bin/env python3
# bake 0448f (r), on the eo448 v2 unit c3aca222 (tag fw448): the frame-end wait on a flip label is served until the
# label reads what the wait wants, with no bound and no forced clear.
# The flip label (sceVideoOutGetBufferLabelAddress) is host memory: the frame's last RELEASE_MEM sets it, the console's
# VideoOut clears it when that buffer's flip has been presented, and the next frame that renders into the buffer waits
# for it (WAIT_REG_MEM64 == 0). The filter drops that wait from what the GPU gets ("unmapped": the label is not GPU
# memory); the soft CP serves it on the CPU before the whole buffer goes. Until now it gave up there: at a 100-ms bound,
# or when the flip's marker was done, a label still set was cleared by force ("flip label ... still set at the wait:
# cleared"; 35 such lines in ic-20261203-094255's tail, and in every first-title record read), so a frame could go on
# before its buffer's flip had cleared the label.
# Now: at both places it is served (the buffer's top level and its chained or called pieces), the wait goes on until
# the label satisfies it, which VideoOut's clear does (bc5-fliplabel after the flip is done). No timeout; only the exit
# drain (g_pl_exit) ends it. The other queues, the completion queues and the presenter do not wait for it; it holds
# the thread that submits that buffer, as the code did up to its bound before.
# BC5_0448_FLIP_WAIT=0 (std::getenv: lean too) restores the bound and the forced clear (the A/B). Normal only: one
# line when a wait has lasted 1 s (label, value, the buffer's pending flips and queued posts), and a count at powers
# of two of the waits that found the label still set.
#   mkr448d.py <bc5LleAgc.cpp c3aca222> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'c3aca222', 'not the (r)+eo448 v2 unit c3aca222'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static std::atomic<bool> g_pl_exit {false};
''', r'''static std::atomic<bool> g_pl_exit {false};
// exp 0448 (tag fw448): see mkr448d.py. BC5_0448_FLIP_WAIT (std::getenv: lean too; on unless "0").
static bool fw448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_FLIP_WAIT");
		return !(e != nullptr && e[0] == '0' && e[1] == 0);
	}();
	return v;
}
// a flip label's wait, until the label satisfies it (VideoOut's clear after the flip); no bound, no forced clear
static void fw448_wait(const uint32_t* p, bool is64, [[maybe_unused]] uint64_t label, [[maybe_unused]] size_t idx) {
	if (wait_satisfied(p, is64)) return;
	const uint64_t tw = SoftCp::now_ns();
#ifndef BC5_LEAN // exp 0448 (tag fw448): a diagnostic line
	static std::atomic<uint64_t> n_fw {0};
	const uint64_t               k = ++n_fw;
	if ((k & (k - 1)) == 0)
		std::fprintf(stderr, "[bc5] exp 0448 (tag fw448): %" PRIu64 " flip-label waits found the label still set (this one: 0x%" PRIx64 " buffer %zu, %d flips pending, %d posts queued)\n", k, label, idx,
		             g_flip_pending[idx].load(), g_ep448_queued[idx].load());
	bool said = false;
#endif
	while (!wait_satisfied(p, is64) && !g_pl_exit.load()) {
		std::this_thread::sleep_for(std::chrono::microseconds(50));
#ifndef BC5_LEAN
		if (!said && SoftCp::now_ns() - tw >= 1'000'000'000ull) {
			said = true;
			std::fprintf(stderr, "[bc5] exp 0448 (tag fw448): a flip-label wait held 1 s: 0x%" PRIx64 " (buffer %zu) reads 0x%" PRIx64 ", %d flips pending, %d posts queued\n", label, idx,
			             static_cast<uint64_t>(*reinterpret_cast<const volatile uint64_t*>(label & ~7ull)), g_flip_pending[idx].load(), g_ep448_queued[idx].load());
		}
#endif
	}
	frame_profile_wait(on_game_thread(), false, static_cast<double>(SoftCp::now_ns() - tw) / 1e6);
}
''')
# the buffer's top level: before the 100-ms wait and the forced clear (both then find the label free)
rep('''						if (label >= l0 && label < l0 + kLabelsBytes && !wait_satisfied(p, op == 0x93)) {
							// Experiment 0069''', '''						if (fw448_on() && label >= l0 && label < l0 + kLabelsBytes) fw448_wait(p, op == 0x93, label, static_cast<size_t>((label - l0) / sizeof(uint64_t))); // exp 0448 (tag fw448)
						if (label >= l0 && label < l0 + kLabelsBytes && !wait_satisfied(p, op == 0x93)) {
							// Experiment 0069''')
# a chained or called piece: before the bounded loop and the forced clear
rep('''						while (g_flip_pending[idx].load() > 0 && (fwfix || !wait_satisfied(p, is64)) && SoftCp::now_ns() - tw < fl_bound)''',
    '''						if (fw448_on()) fw448_wait(p, is64, label, idx); // exp 0448 (tag fw448)
						while (g_flip_pending[idx].load() > 0 && (fwfix || !wait_satisfied(p, is64)) && SoftCp::now_ns() - tw < fl_bound)''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
