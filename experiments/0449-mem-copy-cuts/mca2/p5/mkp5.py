#!/usr/bin/env python3
# BC5 kit mca2, part p5 (the memory-copy audit of 2026-11-30, notes/mem-copy-audit/PLAN.md proposal 5), TEST FORM:
# heap_guards_apply reads the device's kept sorted mapping index (Device::sorted_mappings, exp 0438 A2) and makes no
# copy of the whole mapping list and no sort of the copy, behind the word BC5_MCA_MAPS_INDEX (OFF unless exactly "1",
# plain getenv, lean and normal alike). With BC5_MCA_CHECK=1 as well, the old copy + sort is ALSO made and is the
# list used; the snapshot, every hole walk and the list at the end of the pass are compared (see mca2_p5.hpp).
# Usage: python3 mkp5.py <dir holding bc5LleAgc.cpp> [<backend dir>]
#   <dir>/bc5LleAgc.cpp is patched in place (LF or CRLF kept as found); <dir>/../bc5/mca2_p5.hpp is installed from
#   p5.hpp beside this file. With <backend dir> the facts the cut rests on in the backend are asserted too.
# A second run is refused (the file already names the kit's part).
#
# What is changed (lines of the unit 49237a33):
#   58          one #include
#   4789        scratch_fill gets a fourth, defaulted parameter: the view of the kept index (nullptr = today's path)
#   4800-4810   the sorted walk for the holes: from the view when the word is on and CHECK is off, else today's block
#               unchanged; with CHECK the view's walk is run after it and compared
#   4846        have_insert: the view gets the new zero piece too; the old list only when it is the one read
#   5559-5560   the copy + sort: made only with the word off, or with CHECK; with the word on ONE snapshot of the
#               kept index is taken at this place (after the release loop 5549-5557, before the first guard is mapped)
#   5582        the call passes the view
#   5585, 5588  the compare at the end of the pass; the journal line's count
# NOT changed: sync_mappings' copy at 4513 (and 4528). NOTES-p5.md says why: pass 1 unmaps in the order of the copy
# (userptrs in the order they were made, direct.cpp:932), which the index does not keep, and pass 2 appends to the
# copy (4631), so a private vector is needed there in any case and there is no sort to save.
import hashlib
import os
import sys

assert len(sys.argv) in (2, 3), 'usage: mkp5.py <dir> [<backend dir>]'
D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
name = 'bc5LleAgc.cpp'
path = os.path.join(D, name)
rawb = open(path, 'rb').read()
print('mkp5: %s md5 %s' % (name, hashlib.md5(rawb).hexdigest()))
raw = rawb.decode('utf-8', 'surrogateescape')
assert 'mca2 (p5)' not in raw and 'mca2_p5' not in raw and 'mca2 p5' not in raw, name + ': already applied (the file names mca2 p5)'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')
n0 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'))
K = ' // kit mca2 (p5)'


def rep(s, a, b, count=1):
    assert s.count(a) == count, 'anchor %r found %d times, not %d' % (a[:90], s.count(a), count)
    return s.replace(a, b)


# ---- the facts the cut rests on, checked in the file that is being patched
# 1. the list scratch_fill reads is kept in address order by have_insert, a new entry after the ones at its address:
#    the view's insert and its merged order copy this rule
HAVE_INSERT = '''static void have_insert(std::vector<bc5::direct::Mapping>& have, bc5::direct::Mapping m) {
\thave.insert(std::upper_bound(have.begin(), have.end(), m, [](const bc5::direct::Mapping& a, const bc5::direct::Mapping& b) { return a.va < b.va; }), m);
}
'''
assert s.count(HAVE_INSERT) == 1, 'have_insert is not the function the view copies'
# 2. scratch_fill and have_insert have one caller each; heap_guards_apply has one caller
assert s.count('scratch_fill(') == 2 and s.count('have_insert(') == 2, 'scratch_fill or have_insert has another caller'
assert s.count('heap_guards_apply()') == 2, 'heap_guards_apply has another caller'
# 3. that caller runs under the host's device mutex (every map and unmap of the unit is made under it), so the
#    snapshot and the old copy are the same moment
call = s.index('\tif (!guard0412_defer_apply()) heap_guards_apply();')
lock = s.rindex('\tstd::unique_lock<std::mutex> lock(g_dev_mutex);\n', 0, call)
assert '\n}\n' not in s[lock:call], 'heap_guards_apply is no longer called in the function that holds g_dev_mutex'
# 4. the unit already reads the kept index elsewhere, as a shared snapshot
assert s.count('g_dev->sorted_mappings()') >= 10 and 'std::shared_ptr<const bc5::direct::MappingIndex> maps_p = g_dev->sorted_mappings();' in s, 'the unit does not read Device::sorted_mappings()'
# 5. inside heap_guards_apply the list has three readers: the sort, scratch_fill, the journal line's count
i0 = s.index('static void heap_guards_apply() {\n')
body = s[i0:s.index('\n}\n', i0)]
assert body.count('have') == 5 and body.count('have.size()') == 1 and body.count('scratch_fill(end, end + guard, have);') == 1, 'heap_guards_apply reads its list in another place'
# 6. inside scratch_fill the list has two readers: the walk and have_insert
j0 = s.index('static void scratch_fill(uint64_t lo, uint64_t hi, std::vector<bc5::direct::Mapping>& have) {\n')
fbody = s[j0:s.index('\n}\n', j0)]
assert fbody.count('have') == 6 and fbody.count('for (const auto& m: have) {') == 1 and fbody.count('have_insert(have, {pa, n});') == 1, 'scratch_fill reads its list in another place'

if len(sys.argv) == 3:  # the backend's side of the same facts
    B = sys.argv[2]
    d = open(os.path.join(B, 'src', 'direct.cpp'), 'rb').read().decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
    x = open(os.path.join(B, 'include', 'bc5', 'mapping_index.hpp'), 'rb').read().decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
    # every edit of the two lists edits the index or drops it
    assert d.count('impl_->userptrs.push_back(u);\n    impl_->a2_insert({u.va, u.size, u.readonly, false});') == 1, 'map_userptr'
    assert d.count('impl_->a2_erase({it->va, it->size, it->readonly, false}); // exp 0438 (tag a2)\n            impl_->userptrs.erase(it);') == 1, 'unmap_userptr'
    assert d.count('impl_->shared_maps.insert(at, SharedMap{gpu_va, size, bo_offset, id, b->bo, readonly});\n    impl_->a2_insert({gpu_va, size, readonly, true});') == 1, 'map_shared'
    assert d.count('impl_->a2_erase({it->va, it->size, it->readonly, true}); // exp 0438 (tag a2)\n    impl_->shared_maps.erase(it);') == 1, 'unmap_shared'
    assert d.count('impl_->shared_maps.resize(w);\n        impl_->sorted = nullptr;') == 1, 'free_shared'
    assert d.count('userptrs.push_back(') == 1 and d.count('userptrs.erase(') == 1 and d.count('shared_maps.insert(') == 1 and d.count('shared_maps.erase(') == 1 and d.count('shared_maps.resize(') == 1, \
        'the device edits its lists in another place'
    # with the A2 word off, or after a drop, sorted_mappings() rebuilds by merge when the list generation moved: current in every configuration
    assert 'if (impl_->a2 && impl_->sorted != nullptr) {' in d and 'if (impl_->sorted == nullptr || impl_->sorted_gen != impl_->list_gen) {' in d, 'sorted_mappings'
    # mappings() gives the same four fields of the same two lists
    assert 'for (const auto &u : impl_->userptrs) out.push_back({u.va, u.size, u.readonly, false});\n    for (const auto &m : impl_->shared_maps) out.push_back({m.va, m.size, m.readonly, true});\n    return out;' in d, 'Device::mappings'
    assert 'return a.va < b.va || (a.va == b.va && a.shared && !b.shared);' in x, 'the index is no longer in address order'
    print('mkp5: backend facts hold (direct.cpp md5 %s, mapping_index.hpp md5 %s)' % (
        hashlib.md5(open(os.path.join(B, 'src', 'direct.cpp'), 'rb').read()).hexdigest(),
        hashlib.md5(open(os.path.join(B, 'include', 'bc5', 'mapping_index.hpp'), 'rb').read()).hexdigest()))

# ---- the header
hdr_dir = os.path.join(D, '..', 'bc5')
assert os.path.isdir(hdr_dir), 'no directory %s for the header' % hdr_dir
hdr = open(os.path.join(HERE, 'p5.hpp'), 'rb').read()
assert b'\r' not in hdr and b'test form only: begin' in hdr
open(os.path.join(hdr_dir, 'mca2_p5.hpp'), 'wb').write(hdr)

# ---- the edits
a = '#include "bc5/anon_sync.hpp" // experiment 0415 (as415)\n'
s = rep(s, a, a + '#include "bc5/mca2_p5.hpp"' + K + ': heap_guards_apply reads the kept mapping index (BC5_MCA_MAPS_INDEX)\n')

a = 'static void scratch_fill(uint64_t lo, uint64_t hi, std::vector<bc5::direct::Mapping>& have) {\n'
b = ('using p5_view = bc5::mca2p5::View<bc5::direct::MappingIndex, bc5::direct::Mapping>;' + K + '\n'
     'static void scratch_fill(uint64_t lo, uint64_t hi, std::vector<bc5::direct::Mapping>& have, p5_view* p5v = nullptr) {' + K + ': p5v, the kept index and the pieces of this pass\n')
s = rep(s, a, b)

a = '\t{\n\t\tuint64_t cur = lo; // `have` is sorted by address (have_insert)\n'
b = ('\tconst bool p5_new = p5v != nullptr && !bc5::mca2p5::check();' + K + ': the holes from the kept index; with BC5_MCA_CHECK the old walk decides\n'
     '\tif (p5_new) bc5::mca2p5::holes(lo, hi, *p5v, pieces);' + K + '\n'
     '\telse' + K + '\n') + a
s = rep(s, a, b)

a = '\t\tif (cur < hi) pieces.emplace_back(cur, hi);\n\t}\n'
s = rep(s, a, a + '\tif (p5v != nullptr && !p5_new) bc5::mca2p5::check_holes(lo, hi, *p5v, pieces);' + K + ': BC5_MCA_CHECK, the same walk over the kept index, compared\n')

a = '\t\t\thave_insert(have, {pa, n});\n'
b = ('\t\t\tif (p5v != nullptr) p5v->insert({pa, n});' + K + '\n'
     '\t\t\tif (!p5_new) have_insert(have, {pa, n});' + K + ': the old list only when it is the one read\n')
s = rep(s, a, b)

SORT = '\tstd::sort(have.begin(), have.end(), [](const bc5::direct::Mapping& a, const bc5::direct::Mapping& b) { return a.va < b.va; });\n'
a = '\tstd::vector<bc5::direct::Mapping> have = g_dev->mappings();\n' + SORT
b = ('\tconst bool p5_on = bc5::mca2p5::on();' + K + ': BC5_MCA_MAPS_INDEX\n'
     '\tp5_view    p5v;' + K + '\n'
     '\tif (p5_on) {' + K + ': ONE snapshot of the kept sorted index, at the place of the copy (after the releases above, before the first guard is mapped)\n'
     '\t\tp5v.base = g_dev->sorted_mappings();' + K + '\n'
     '\t\tbc5::mca2p5::pass_begins();' + K + '\n'
     '\t}' + K + '\n'
     '\tstd::vector<bc5::direct::Mapping> have;' + K + ': stays empty when the kept index is the list read\n'
     '\tif (!p5_on || bc5::mca2p5::check()) {' + K + ': the old copy and sort\n'
     '\t\thave = g_dev->mappings();' + K + '\n'
     + SORT +
     '\t}' + K + '\n'
     '\tconst bool p5_cmp = p5_on && bc5::mca2p5::check() && bc5::mca2p5::check_take(p5v, have, g_dev->sorted_mappings() != p5v.base);' + K + ': BC5_MCA_CHECK\n')
s = rep(s, a, b)

a = '\t\t\tscratch_fill(end, end + guard, have);\n'
s = rep(s, a, '\t\t\tscratch_fill(end, end + guard, have, p5_on ? &p5v : nullptr);' + K + '\n')

a = '\tconst uint64_t la_t5 = SoftCp::now_ns();\n'
s = rep(s, a, a + '\tbc5::mca2p5::check_end(p5v, have, p5_cmp);' + K + ': BC5_MCA_CHECK, both lists with the pieces this pass added\n')

a = 'static_cast<double>(la_t2 - la_t1) / 1e6, have.size(),\n'
s = rep(s, a, 'static_cast<double>(la_t2 - la_t1) / 1e6, p5_on && !bc5::mca2p5::check() ? p5v.size() : have.size(),' + K + '\n')

n1 = (s.count('\n#if'), s.count('\n#endif'), s.count('{'), s.count('}'))
assert n1[0] == n0[0] and n1[1] == n0[1], name + ': the #if / #endif counts changed'
assert n1[2] - n0[2] == n1[3] - n0[3] == 3, name + ': the brace balance is not +3 / +3 (%d / %d)' % (n1[2] - n0[2], n1[3] - n0[3])
added = [l for l in s.split('\n') if 'kit mca2 (p5)' in l]
assert len(added) == 23, 'expected 23 lines of the kit, found %d' % len(added)
outb = (s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape')
open(path, 'wb').write(outb)
print('mkp5: wrote %s md5 %s (%s line ends kept; %d lines of the kit); header mca2_p5.hpp md5 %s' % (
    name, hashlib.md5(outb).hexdigest(), 'CRLF' if crlf else 'LF', len(added), hashlib.md5(hdr).hexdigest()))
