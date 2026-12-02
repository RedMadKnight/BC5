import sys
p = sys.argv[1]
s = open(p, encoding='utf-8', errors='surrogateescape').read()


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:90], s.count(a))
    s = s.replace(a, b)


# 1. the pinned rings by themselves: BC5_0443_PIN on unless "0" (the module's compute_pin still decides)
rep('''		const char* e  = std::getenv("BC5_0443_PIN");
		const bool  on = e != nullptr && e[0] != 0 && std::strcmp(e, "0") != 0;
		if (!on) return false;''', '''		const char* e  = std::getenv("BC5_0443_PIN");
		const bool  on = !(e != nullptr && e[0] == '0' && e[1] == 0); // exp 0448 (tag tr448f): on unless "0"; the module decides
		if (!on) return false;''')
# 2. the ten-ring layout's words as defaults, set before any reader (a value in the environment wins)
rep('''[[maybe_unused]] static const bool g_p443_xq_scrub = [] {''', '''// exp 0448 (tag tr448f; bake 0448f): the words of the maintainer's test shortcut (exp 0439 t3fix0439.sh, priv113 lean),
// now chosen by the build at start: on every boot the host-only replay of a buffer the GPU ran (BC5_0439_REPLAY_HOST_ONLY,
// with bake 0448e's failed-submission rule) and the piece filter without the root's offsets (BC5_0439_PIECE_WAITS=1);
// on the ten-ring module (/sys/module/amdgpu/parameters/compute_pin reads 1) the pinned layout: the GPU keeps the GFX and
// compute jobs' cross-queue waits (XQ_GFX, XQ_ACB), a ring per guest compute queue (XQ_RING), the job record (RR_RECORD),
// the flip completed at its end-of-pipe marker (EOP_FLIP, which needs BC5_DIRECT_FLIP_DEFER), unmaps kept for the next
// submit (VA_DEFER=3), release data through TC_L2 (REL_MEM=0). setenv(name, value, 0): a word in the environment wins,
// "0" turns one off. A stock boot keeps the stock path (the XQ words are then taken out by g_p443_xq_scrub below).
[[maybe_unused]] static const bool g_tr448f_defaults = [] {
	setenv("BC5_0439_REPLAY_HOST_ONLY", "1", 0);
	setenv("BC5_0439_PIECE_WAITS", "1", 0);
	const bool pinned = p443_pinned();
	if (pinned) {
		static const char* const kPinned[][2] = {{"BC5_0439_XQ_GFX", "1"},  {"BC5_0439_XQ_ACB", "1"},   {"BC5_0439_XQ_RING", "1"},       {"BC5_0439_RR_RECORD", "1"},
		                                         {"BC5_0439_EOP_FLIP", "1"}, {"BC5_DIRECT_FLIP_DEFER", "1"}, {"BC5_0439_VA_DEFER", "3"}, {"BC5_0439_REL_MEM", "0"}};
		for (const auto& w: kPinned) setenv(w[0], w[1], 0);
	}
	char kcq[16] = {};
	if (FILE* f = std::fopen("/sys/module/amdgpu/parameters/num_kcq", "r"); f != nullptr) {
		if (std::fgets(kcq, sizeof kcq, f) == nullptr) kcq[0] = 0;
		std::fclose(f);
	}
	for (char& c: kcq) if (c == '\\n') c = 0;
	std::fprintf(stderr, "[bc5] exp 0448 (tag tr448f): %s (amdgpu num_kcq %s)\\n", pinned ? "the ten-ring module: the pinned layout" : "the stock module: the stock path", kcq[0] != 0 ? kcq : "unread");
	return pinned;
}();
[[maybe_unused]] static const bool g_p443_xq_scrub = [] {''')
# 3. bake 0448e's rule: a replay after a FAILED submission runs in full
rep('''static thread_local bool     t_ro112 = false; // exp 0439 (tag ro112): this no-marks dcb replay waits nothing and writes no guest memory''',
    '''static thread_local bool     t_ro112 = false; // exp 0439 (tag ro112): this no-marks dcb replay waits nothing and writes no guest memory
static thread_local bool     t_replay_failed = false; // exp 0448 (tag tr448f, bake 0448e's rule): set by the posting site; a replay after a failed submission runs in full''')
rep('''	t_ts111_keep = ts111_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ts111)
	t_ro112 = ro112_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ro112)''',
    '''	t_ts111_keep = ts111_on() && t_gpu_done.empty() && !t_replay_failed && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ts111); tag tr448f: not after a failed submission
	t_ro112 = ro112_on() && t_gpu_done.empty() && !t_replay_failed && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ro112); tag tr448f: not after a failed submission''')
rep('''	t_ro112 = false; // exp 0439 (tag ro112)
#ifndef BC5_LEAN
	ts110_end(); // exp 0439 (tag ts110)''', '''	t_ro112 = false; // exp 0439 (tag ro112)
	t_replay_failed = false; // exp 0448 (tag tr448f)
#ifndef BC5_LEAN
	ts110_end(); // exp 0439 (tag ts110)''')
for old, new in (('''e.kind, e.n, static_cast<const void*>(e.dwords));
			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
''', '''e.kind, e.n, static_cast<const void*>(e.dwords));
			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
			SoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)
'''), ('''s.kind, s.n, static_cast<const void*>(s.dwords));
				SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
''', '''s.kind, s.n, static_cast<const void*>(s.dwords));
				SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : *marks;
				SoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)
'''), ('''			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);
''', '''			SoftCp::t_gpu_done = failed ? std::vector<SoftCp::GpuDone>() : std::move(marks);
			SoftCp::t_replay_failed = failed; // exp 0448 (tag tr448f)
''')):
    rep(old, new)
assert s.index('static thread_local bool     t_replay_failed') < s.index('SoftCp::t_replay_failed = failed')
assert s.index('static bool p443_pinned()') < s.index('g_tr448f_defaults')
open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(s)
print('ok')
