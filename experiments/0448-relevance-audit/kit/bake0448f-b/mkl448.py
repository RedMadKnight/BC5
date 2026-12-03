#!/usr/bin/env python3
# bake 0448f (l): no remap of live GPU mappings while GPU work is in flight, and no full direct pass for chunks that are
# already mapped (tags fz448, mg448).
# The first title's early hang on normal (k1NW-003319, k1n2-004826; devcd1 of 2026-12-03 00:48:45): GRBM_STATUS showed
# GUI_ACTIVE and CP_COHERENCY_BUSY with every shader block idle; every end-of-pipe event (GFX and every compute queue)
# stopped retiring from one moment on: ud434's force at the submit of a compute buffer whose COMPUTE_USER_DATA held a V#
# over 198 MiB of an EAGER view (GpuOnionMemory, already mapped whole). direct_force put 182 MiB of chunks into the forced
# set although every one of them was mapped ("imported (+182.0 MiB)" counted forced chunks, not imports), and the new
# forced count made direct_sync_one take a full pass at that submit: a pass that may merge BOs, which moves their GPU
# mappings, with exp 0432's unmap-nowait (d432) not draining the jobs that use them. With the force left out
# (BC5_GUARD_K1_FILTER=log, 2 runs) neither run hung at the load.
#   fz448: direct_force forces only chunks no BO covers yet; a mapped chunk adds nothing and starts no pass.
#   mg448: the merge of neighbouring BOs (exp 0066/0167, an optimisation: fewer BOs per submit) runs only when no job is
#          in flight (Direct::wait_idle(0)); a busy pass leaves it for a later one (S.merge_ns is not advanced).
# Both are host-made VA operations the PS5 never does. A/B words (std::getenv, lean too): BC5_0448_FORCE_COVERED=1
# forces mapped chunks again (the old count and pass), BC5_0448_MERGE_BUSY=1 merges while busy again. No diagnostic line.
#   mkl448.py <bc5LleAgc.cpp 0af37a7e> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '0af37a7e', 'not the unit 0af37a7e'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static uint64_t direct_covered_end(const DState& S, uint64_t off) {
''', '''// exp 0448 (tags fz448, mg448): see mkl448.py. Each word is read once (std::getenv: lean too; off unless "1").
static bool fz448_force_covered() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_FORCE_COVERED");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static bool mg448_merge_busy() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_MERGE_BUSY");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
static uint64_t direct_covered_end(const DState& S, uint64_t off) {
''')
rep('''				ww412_name(c); // exp 0412 (tag ww412): a hint or force names this chunk
				if (S.forced.insert(c).second) here += kDChunk;
''', '''				ww412_name(c); // exp 0412 (tag ww412): a hint or force names this chunk
				if (!fz448_force_covered() && direct_covered_end(S, c) != 0) continue; // exp 0448 (tag fz448): mapped already
				if (S.forced.insert(c).second) here += kDChunk;
''')
rep('''	if (now - S.merge_ns > 250'000'000ull) {
''', '''	if (now - S.merge_ns > 250'000'000ull && (mg448_merge_busy() || g_dev->wait_idle(0))) { // exp 0448 (tag mg448): not while busy
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
