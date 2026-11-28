#!/usr/bin/env python3
# BC5 exp 0439 (tag c105b, 11-27): c105's cache keyed on a LIVE snapshot. c105 keyed a walk on the mapping index's address
# and entry count; a new snapshot allocated at a freed one's address with the same count (likeliest at the start, when
# imports change the mappings constantly) would have been taken for the old one, and a walk made against the old
# coverage reused. Now a walk is cached only when the caller's index IS the device's current snapshot, and the entry holds
# that snapshot (a shared_ptr), so its address cannot be reused while the entry exists; a caller holding an older
# snapshot walks fresh and caches nothing. The normal build's check stays.
# Usage: python3 mkc105b.py <d2/new>   (after mkc105.py)
import os
import sys

U = os.path.join(sys.argv[1], 'bc5LleAgc.cpp')
s = open(U, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag c105b)' not in s and '(tag c105)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:100], s.count(a))
    s = s.replace(a, b)


rep('''	const void*             idx = nullptr;
''', '''	const void*             idx = nullptr;
	std::shared_ptr<const bc5::direct::MappingIndex> keep; // tag c105b: the snapshot, alive while cached
''')
rep('''		if (e.gen != gen || e.ib != ib || e.n != n || e.idx != &idx || e.isz != idx.size()) continue;''',
    '''		if (e.gen != gen || e.ib != ib || e.n != n || e.idx != &idx || e.keep.get() != &idx) continue; // tag c105b''')
rep('''	auto      r = bc5::ib_chain::collect(ib, n, cov, true);
	C105Ent&  e = t_c105[t_c105_next++ & 7u];''', '''	auto      r = bc5::ib_chain::collect(ib, n, cov, true);
	std::shared_ptr<const bc5::direct::MappingIndex> cur = g_dev ? g_dev->sorted_mappings() : nullptr; // tag c105b
	if (cur.get() != &idx) return r; // an older snapshot: walked fresh, not cached
	C105Ent&  e = t_c105[t_c105_next++ & 7u];
	e.keep = std::move(cur);''')
if crlf:
    s = s.replace('\n', '\r\n')
open(U, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkc105b: patched', U)
