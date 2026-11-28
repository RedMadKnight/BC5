#!/usr/bin/env python3
# BC5 exp 0439 (tag k6439, 11-26 night, the top session's go after ZT26): the K6 write fault on a chunk dt412 forced.
# ZT26 (priv71): a WRITE at 0x50cbd13000 (GCVM_L2_PROTECTION_FAULT_STATUS 0x00741041, PERMISSION_FAULTS 0x4, MAPPING_ERROR 0)
# in a 2 MiB chunk dt412 had forced at 0.894 s ("chunk imported, forced; GPU mapping yes", mr412). K1r (BC5_GUARD_K1R, on by
# default since 11-13, also in the shared builds) maps never-written view parts READ-ONLY onto one zero buffer.
#   1. The catcher (no switch, normal build): layout-mappings.txt gains each mapping's readonly and shared flags; the mr412
#      fault line names the GPU mapping at the fault (readonly, shared) and whether the host's map list has a K1r cover there.
#   2. BC5_0439_K1R_FORCED=1 (default off; a candidate): k1r412_want leaves out of the cover every chunk in S.forced (a chunk
#      a scan asked to import), so a forced chunk is never under the read-only cover, whatever the import's state; the
#      journal counts the chunks left out.
# Usage: python3 mkk6439.py <d2/new>
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag k6439)' not in s and '(tag k1r412)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


# 1a. the mapping dump
rep('''			std::fprintf(fm, "# gpu_va size\\n");
			for (const auto& m: maps) {
				std::fprintf(fm, "0x%" PRIx64 " 0x%" PRIx64 "\\n", static_cast<uint64_t>(m.va), static_cast<uint64_t>(m.size));
''', '''			std::fprintf(fm, "# gpu_va size readonly shared (exp 0439 tag k6439: the flags)\\n");
			for (const auto& m: maps) {
				std::fprintf(fm, "0x%" PRIx64 " 0x%" PRIx64 " %d %d\\n", static_cast<uint64_t>(m.va), static_cast<uint64_t>(m.size), m.readonly ? 1 : 0, m.shared ? 1 : 0);
''')
# 1b. the mr412 fault line
rep('''	k1r412_fault(fault, status, under, imported); // exp 0412 (tag k1r412)
''', '''	k1r412_fault(fault, status, under, imported); // exp 0412 (tag k1r412)
	if (g_dev) { // exp 0439 (tag k6439): the GPU mapping at the fault and the host's map entry there
		int ro = -1, sh = -1, cover = -1;
		uint64_t mva = 0, msz = 0;
		for (const auto& m: g_dev->mappings())
			if (page >= m.va && page < m.va + m.size) { ro = m.readonly ? 1 : 0; sh = m.shared ? 1 : 0; mva = m.va; msz = m.size; break; }
		for (auto& S2: g_d)
			for (const auto& dm: S2.maps)
				if (page >= dm.va && page < dm.va + dm.size) cover = k1r412_is_cover(dm.id) ? 1 : 0;
		journal("k6439: fault 0x%" PRIx64 ": GPU mapping 0x%" PRIx64 "+0x%" PRIx64 " readonly %d shared %d; the host's map entry there is %s\\n", fault, mva, msz, ro, sh,
		        cover < 0 ? "absent" : (cover ? "the K1r READ-ONLY ZERO COVER" : "the title's memory"));
	}
''')
# 2. K1R_FORCED
rep('''		for (const auto& p: pieces) {
			want.push_back({p.va, p.size, 0, id});
			n++;
			bytes += p.size;
		}
''', '''		static const bool k6_forced = [] { // exp 0439 (tag k6439): BC5_0439_K1R_FORCED=1, forced chunks never under the cover
			const char* e = std::getenv("BC5_0439_K1R_FORCED");
			const bool  on = e != nullptr && e[0] == '1' && e[1] == 0;
			if (on) std::fprintf(stderr, "[bc5] exp 0439 (tag k6439): K1r leaves every forced chunk out of its read-only cover\\n");
			return on;
		}();
		static uint64_t k6_left = 0;
		for (const auto& p: pieces) {
			if (k6_forced && !S.forced.empty()) { // split the piece around forced chunks (pieces lie on chunk bounds of the view)
				uint64_t run_va = p.va, run_sz = 0;
				for (uint64_t va = p.va; va < p.va + p.size; va += kDChunk) {
					const uint64_t c   = (v.off + (va - v.va)) & ~(kDChunk - 1);
					const uint64_t len = std::min<uint64_t>(kDChunk, p.va + p.size - va);
					if (S.forced.count(c) != 0) {
						if (run_sz != 0) { want.push_back({run_va, run_sz, 0, id}); n++; bytes += run_sz; }
						run_va = va + len;
						run_sz = 0;
						if ((k6_left++ & 0xffu) == 0) journal("k6439: K1r left forced chunk 0x%" PRIx64 " (va 0x%" PRIx64 ") out of its cover (%" PRIu64 " so far)\\n", c, va, k6_left);
					} else {
						run_sz += len;
					}
				}
				if (run_sz != 0) { want.push_back({run_va, run_sz, 0, id}); n++; bytes += run_sz; }
				continue;
			}
			want.push_back({p.va, p.size, 0, id});
			n++;
			bytes += p.size;
		}
''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkk6439: patched', U)
