#!/usr/bin/env python3
# bake 0448f kitRn, the unit part, on kitRm's unit b75b6256: four candidate fixes toward "the GPU runs the guest's
# packets as the console does", each with its own word, on unless "0" (the new behaviour); "=0" gives today's.
# - lf448 (BC5_0448_FLIP_GPU): the flip labels (g_labels, one host page) are mapped for the GPU at the same VA when the
#   device opens, and kept through the sync's revalidation. Then the filter passes the flip markers (RELEASE_MEM to a
#   label) and a flip-label wait is kept on the GPU (xq_label_ok no longer refuses the labels), so the host's flip-label
#   service (fw448, fh448, the ew2439 hold, the forced clear, the pieces' fl439 service) is no longer reached; the soft
#   CP stops writing the labels itself (the GPU's release does). VideoOut's clear after the flip stays, as on the
#   console.
# - ev448 (BC5_0448_ALL_EAGER): every view of guest memory, direct and private, is eager (imported whole when it
#   appears), so no packet is NOP-ed for an unmapped operand because a lazy or by-data view had not been imported yet.
#   Risk: pinned memory at the first title's GTT wall; measure before trusting a run.
# - od448 (BC5_0448_NO_DROPS; unset or "1": all, "0": none, or letters): the unit's own offset drops go:
#   a = indirect draws after a given-up CPU wait, d = a multi-draw with a count over 65536, f = indirect arguments
#   judged "insane" when read on the CPU. Kept as they are: arguments that are not mapped (the GPU would fault), and a
#   compute-form DISPATCH_INDIRECT sent to the GFX ring with MEC indirect off (the GFX CP would read another layout).
# - ki448 (BC5_0448_KEEP_INT_SEL): RELEASE_MEM / EVENT_WRITE_EOP keep their INT_SEL (FilterOptions::clear_int_sel
#   false): the GPU raises its interrupts as the console's CP does (amdgpu's EOP handler processes that ring's fences);
#   the title's events still come from the host. With it, a buffer with such packets can stay unchanged by the filter
#   and so run in place (ip448).
#   mkr448n.py <bc5LleAgc.cpp b75b6256> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'b75b6256', 'not the kitRl/kitRm unit b75b6256'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''static bool fs448_on() {
''', r'''// exp 0448 (tags lf448, ev448, od448, ki448): see mkr448n.py. Each on unless "0" (std::getenv: lean too).
static bool w448_on(const char* word) {
	const char* e = std::getenv(word);
	return !(e != nullptr && e[0] == '0' && e[1] == 0);
}
static bool lf448_on() {
	static const bool v = w448_on("BC5_0448_FLIP_GPU");
	return v;
}
static bool ev448_on() {
	static const bool v = w448_on("BC5_0448_ALL_EAGER");
	return v;
}
static bool ki448_on() {
	static const bool v = w448_on("BC5_0448_KEEP_INT_SEL");
	return v;
}
static bool od448(char which) { // BC5_0448_NO_DROPS: unset or "1" every drop goes, "0" none, else the letters given
	static const std::string v = [] {
		const char* e = std::getenv("BC5_0448_NO_DROPS");
		return std::string(e == nullptr || (e[0] == '1' && e[1] == 0) ? "adf" : e);
	}();
	return v != "0" && v.find(which) != std::string::npos;
}
static bool fs448_on() {
''')
# lf448: the labels page mapped for the GPU when the device opens
rep('''	g_dev = bc5::direct::Device::open(kRenderNode, oo);
''', '''	g_dev = bc5::direct::Device::open(kRenderNode, oo);
	if (g_dev && lf448_on()) { // exp 0448 (tag lf448): the flip labels in GPU-mapped memory, at their own VA
		const bool lf_ok = g_dev->map_userptr(reinterpret_cast<uint64_t>(g_labels), 4096);
		std::fprintf(stderr, "[bc5] exp 0448 (tag lf448): flip labels at %p mapped for the GPU: %s\\n", static_cast<void*>(g_labels), lf_ok ? "yes" : "NO (the host service stays)");
	}
''')
rep('''		if (m.shared) continue; // an imported direct-memory range: direct_sync's business
''', '''		if (m.shared) continue; // an imported direct-memory range: direct_sync's business
		if (lf448_on() && m.va == reinterpret_cast<uint64_t>(g_labels)) continue; // exp 0448 (tag lf448): the flip labels stay mapped
''')
rep('''	if (label >= l0 && label < l0 + kLabelsBytes) return false;
''', '''	if (label >= l0 && label < l0 + kLabelsBytes) return lf448_on() && g_dev != nullptr && g_dev->sorted_mappings() != nullptr && covered_sorted(*g_dev->sorted_mappings(), label & ~7ull, 8); // exp 0448 (tag lf448)
''')
rep('''		for (size_t k = 1; vlb && k < cr.pieces.size(); k++) {''', '''		for (size_t k = 1; vlb && !lf448_on() && k < cr.pieces.size(); k++) { // exp 0448 (tag lf448): the GPU waits''')
rep('''	if (data_sel != 0 && ro112_skip(address)) return; // exp 0439 (tag ro112)
''', '''	if (data_sel != 0 && ro112_skip(address)) return; // exp 0439 (tag ro112)
	if (lf448_on() && address >= reinterpret_cast<uint64_t>(g_labels) && address < reinterpret_cast<uint64_t>(g_labels) + kLabelsBytes) return; // exp 0448 (tag lf448): the GPU's release writes it
''')
# ev448: every view eager
rep('''static_cast<std::vector<DView>*>(p)->push_back({start, size, offset, name != nullptr ? name : "", ls415_name_class(name, false) && !gw, ls415_name_class(name, true) || gw});''',
    '''static_cast<std::vector<DView>*>(p)->push_back({start, size, offset, name != nullptr ? name : "", ls415_name_class(name, false) && !gw && !ev448_on(), ls415_name_class(name, true) || gw || ev448_on()}); // exp 0448 (tag ev448)''')
rep('''static_cast<std::vector<DView>*>(p)->push_back({start, size, start, n, ls415_name_class(name, false) || type == 3, ls415_name_class(name, true)});''',
    '''static_cast<std::vector<DView>*>(p)->push_back({start, size, start, n, (ls415_name_class(name, false) || type == 3) && !ev448_on(), ls415_name_class(name, true) || ev448_on()}); // exp 0448 (tag ev448)''')
# od448
rep('''chain_given_up_at(chain, q) && bc5::indirect_draws_mode(std::getenv("BC5_DIRECT_INDIRECT_DRAWS")) != bc5::IndirectDraws::off)''',
    '''chain_given_up_at(chain, q) && bc5::indirect_draws_mode(std::getenv("BC5_DIRECT_INDIRECT_DRAWS")) != bc5::IndirectDraws::off && !od448('a'))''')
rep('''ib[q + 5] > 65536u) { // experiment 0054''', '''ib[q + 5] > 65536u && !od448('d')) { // experiment 0054; exp 0448 (tag od448)''')
rep('''if (insane) opt.drop_offsets.push_back(q);''', '''if (insane && !od448('f')) opt.drop_offsets.push_back(q); // exp 0448 (tag od448)''')
# ki448
rep('''	opt.clear_int_sel = true;
''', '''	opt.clear_int_sel = !ki448_on(); // exp 0448 (tag ki448): the GPU raises the interrupts the guest asked for
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
