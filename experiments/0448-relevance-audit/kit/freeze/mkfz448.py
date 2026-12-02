#!/usr/bin/env python3
# BC5 exp 0448 (tag fz448), 2026-12-01: ONE private test build against the third title's whole-box freeze at a scene
# reload (kit/freeze/FR448-RESULT-AND-NEXT.md sections 4 to 8). The unit only, on bake 0448d's tree (unit 9102ff4e).
# Every switch is OFF by default (the build behaves as bake 0448d) and each is counted in the normal build:
#   1. BC5_DIRECT_UNMAP_NOWAIT, now readable in the LEAN build as well (it was forced on there): "0" waits for every
#      job before a rebuild that changes GPU mappings (the existing wait_jobs() path). This also covers "wait idle
#      before a large rebuild": the same wait, for every changing rebuild.
#   4. BC5_0448_IMPORT_BURST=N (1..10000; unset or 0: off): at most N new imports in one direct sync that is not
#      forced; the rest is imported by the next sync. RISK, stated: a GPU-writable view whose chunk is left for the
#      next sync can be written by the GPU before it is imported (a fault record names it).
#   5. BC5_0448_SOFT_WAIT_MS=N (1..2000; unset: 8, as today): the soft CP's bound on a WAIT_REG_MEM poll in a replay
#      (the "soft-cp wait ... TIMED OUT after 8.0 ms" lines; dc448c made it a constant).
#   J. BC5_0448_JOURNAL_FLUSH=1 (normal build only; off unless "1"): the journal's "min" file is flushed after every
#      line, so a streamed copy loses nothing at a stop (today: flushed twice a second). With
#      BC5_DIRECT_JOURNAL_QUIET=0 (an existing word) the per-submission lines are written too: the observation run.
# Usage: python3 mkfz448.py <dir with bc5LleAgc.cpp>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkfz448.py <dir>'
P = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
assert 'fz448' not in raw and 'fm448' in raw, 'bc5LleAgc.cpp: not bake 0448d, or already applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'))


def rep(a, b, what):
    global s
    assert s.count(a) == 1, '%s: found %d times, not once' % (what, s.count(a))
    s = s.replace(a, b)


# 1. the word readable in lean
rep('	static const bool v = BC5_LEAN_OR(true, word_on("BC5_DIRECT_UNMAP_NOWAIT"));\n',
    '	static const bool v = word_on("BC5_DIRECT_UNMAP_NOWAIT"); // exp 0448 (tag fz448): readable in lean too (was forced on there)\n',
    'the unmap-nowait reader')

# the switches' readers, before journal()
A = 'static void journal(const char* fmt, ...) {\n'
rep(A, '''// exp 0448 (tag fz448): the freeze test build's switches (kit/freeze/mkfz448.py). Read once; off by default.
namespace fz448 {
inline uint32_t env_u(const char* name, uint32_t lo, uint32_t hi, uint32_t def) {
	const char* e = std::getenv(name);
	if (e == nullptr || *e == 0) return def;
	const long v = std::strtol(e, nullptr, 10);
	return v < static_cast<long>(lo) || v > static_cast<long>(hi) ? def : static_cast<uint32_t>(v);
}
inline uint32_t burst() { static const uint32_t v = env_u("BC5_0448_IMPORT_BURST", 1, 10000, 0); return v; }
inline uint32_t soft_wait_ms() { static const uint32_t v = env_u("BC5_0448_SOFT_WAIT_MS", 1, 2000, 8); return v; }
#ifndef BC5_LEAN
inline bool journal_flush() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_JOURNAL_FLUSH");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
#endif
static std::atomic<uint64_t> g_deferred {0}, g_capped_syncs {0};
} // namespace fz448
''' + A, 'the journal head')

# J. flush per line in the min path
rep('''		if (FILE* f = journal_min_file(false); f != nullptr) {
			va_list ap;
			va_start(ap, fmt);
			std::vfprintf(f, fmt, ap);
			va_end(ap);
		}
''', '''		if (FILE* f = journal_min_file(false); f != nullptr) {
			va_list ap;
			va_start(ap, fmt);
			std::vfprintf(f, fmt, ap);
			va_end(ap);
#ifndef BC5_LEAN
			if (fz448::journal_flush()) std::fflush(f); // exp 0448 (tag fz448): every line out at once
#endif
		}
''', 'the min journal path')

# 4. the import burst
rep('''			guard0412_imported(S.kind, fd, off, size); // exp 0412 (tag g412): the guardian's ledger and BC5_GUARD_MLOCK
			imported++;
		}
		i = j;
	}
''', '''			guard0412_imported(S.kind, fd, off, size); // exp 0412 (tag g412): the guardian's ledger and BC5_GUARD_MLOCK
			imported++;
		}
		i = j;
		if (fz448::burst() != 0 && imported >= fz448::burst() && !force && i < need.size()) { // exp 0448 (tag fz448)
			fz448::g_deferred += need.size() - i;
			fz448::g_capped_syncs++;
			break;
		}
	}
''', 'the import loop')

# 5. the soft CP's bound
rep('''static uint64_t soft_wait_ns() {
	return 8ull * 1'000'000ull; // exp 0448 (tag dc448c): 8 ms; its word was taken out of the environment at start
}''', '''static uint64_t soft_wait_ns() {
	return static_cast<uint64_t>(fz448::soft_wait_ms()) * 1'000'000ull; // exp 0448 (tag dc448c): 8 ms; tag fz448: BC5_0448_SOFT_WAIT_MS for a test
}''', 'the soft wait bound')

# the count, once at start and on the existing d432 summary line's schedule: one stderr line when the burst deferred
rep('''	if (fz448::burst() != 0 && imported >= fz448::burst() && !force && i < need.size()) { // exp 0448 (tag fz448)
			fz448::g_deferred += need.size() - i;
			fz448::g_capped_syncs++;
			break;
		}''', '''	if (fz448::burst() != 0 && imported >= fz448::burst() && !force && i < need.size()) { // exp 0448 (tag fz448)
			fz448::g_deferred += need.size() - i;
			[[maybe_unused]] const uint64_t c = fz448::g_capped_syncs++;
#ifndef BC5_LEAN
			if (c < 16 || (c & 255u) == 0)
				std::fprintf(stderr, "[bc5] exp 0448 (tag fz448): import burst: a sync stopped after %u imports, %zu chunks left for the next (%llu such syncs, %llu chunks deferred so far)\\n",
				             imported, need.size() - i, static_cast<unsigned long long>(c + 1), static_cast<unsigned long long>(fz448::g_deferred.load()));
#endif
			break;
		}''', 'the burst line')
# one start line naming the switches (normal build)
rep('''inline uint32_t soft_wait_ms() { static const uint32_t v = env_u("BC5_0448_SOFT_WAIT_MS", 1, 2000, 8); return v; }
''', '''inline uint32_t soft_wait_ms() { static const uint32_t v = env_u("BC5_0448_SOFT_WAIT_MS", 1, 2000, 8); return v; }
inline void say_once() {
#ifndef BC5_LEAN
	static std::atomic<bool> said {false};
	if (!said.exchange(true))
		std::fprintf(stderr, "[bc5] exp 0448 (tag fz448): the freeze test build: BC5_DIRECT_UNMAP_NOWAIT %s, BC5_0448_IMPORT_BURST %u, BC5_0448_SOFT_WAIT_MS %u, BC5_0448_JOURNAL_FLUSH %s\\n",
		             std::getenv("BC5_DIRECT_UNMAP_NOWAIT") != nullptr ? std::getenv("BC5_DIRECT_UNMAP_NOWAIT") : "(unset: on)", burst(), soft_wait_ms(),
		             std::getenv("BC5_0448_JOURNAL_FLUSH") != nullptr ? std::getenv("BC5_0448_JOURNAL_FLUSH") : "(unset: off)");
#endif
}
''', 'say_once')
rep('''	static const bool v = word_on("BC5_DIRECT_UNMAP_NOWAIT"); // exp 0448 (tag fz448): readable in lean too (was forced on there)
''', '''	static const bool v = [] { fz448::say_once(); return word_on("BC5_DIRECT_UNMAP_NOWAIT"); }(); // exp 0448 (tag fz448): readable in lean too (was forced on there)
''', 'say_once at the reader')
assert (s.count('\n#if'), s.count('\n#endif')) == (n0[0] + 4, n0[1] + 4), 'the #if / #endif balance: %s' % ((s.count('\n#if') - n0[0], s.count('\n#endif') - n0[1]),)
assert s.index('namespace fz448 {') < s.index('static const bool v = [] { fz448::say_once()'), 'fz448 is used before it is declared'
open(P, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkfz448: bc5LleAgc.cpp: the freeze test build (unmap-nowait readable in lean, import burst, soft wait bound, journal flush)')
