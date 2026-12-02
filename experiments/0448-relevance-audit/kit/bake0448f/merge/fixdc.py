import sys
p = sys.argv[1]
s = open(p, encoding='utf-8', errors='surrogateescape').read()
H = '// ---- BC5 exp 0439 (tag dc439): the third title\'s DCC display buffers (dcc-present-design.md; F891) ----\n'
assert s.count(H) == 2, s.count(H)
a = s.index(H)
b = s.index(H, a + 1)
shared_block = s[a:b]
assert 'tag fm448' in shared_block and 'pending' not in shared_block
s = s[:a] + s[b:]  # shared's block out; priv's (dp113, dca439) stays


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''	bool              pending = false; // exp 0439 (tag dp113): its decompress is on the GPU, the callback not yet run
	uint64_t          flip_seq = 0;  // the order of its last flip (indices sharing a buffer: the latest decides)
};''', '''	bool              pending = false; // exp 0439 (tag dp113): its decompress is on the GPU, the callback not yet run
	uint64_t          flip_seq = 0;  // the order of its last flip (indices sharing a buffer: the latest decides)
	int               how = 0;       // exp 0448 (tag fm448): how dc439_flip last left: 0 never called, 1 plain by its keys, 2 no colour block, 3 decompress passed, 4 decompress failed, 5 judging now
};''')
rep('''		it->pending  = false; // exp 0439 (tag dp113)
		it->flip_seq = ++dc439::g_flip_seq;
		s            = *it;''', '''		it->pending  = false; // exp 0439 (tag dp113)
		it->flip_seq = ++dc439::g_flip_seq;
		it->how      = 5; // exp 0448 (tag fm448)
		s            = *it;''')
rep('''			for (auto& x: dc439::g_surf)
				if (x.index == index) x.plain = true;
			return;''', '''			for (auto& x: dc439::g_surf)
				if (x.index == index) {
					x.plain = true;
					x.how   = 1; // exp 0448 (tag fm448)
				}
			return;''')
rep('''	if (!s.block.valid || !s.block.dcc_enable() || s.block.base() != s.data) return; // no matching block: presented as before''',
    '''	if (!s.block.valid || !s.block.dcc_enable() || s.block.base() != s.data) { // no matching block: presented as before
		std::lock_guard lk(dc439::g_mu);
		for (auto& x: dc439::g_surf)
			if (x.index == index) x.how = 2; // exp 0448 (tag fm448)
		return;
	}''')
rep('''							x.plain   = ok;
							x.pending = false; // exp 0439 (tag dp113)''', '''							x.plain   = ok;
							x.pending = false; // exp 0439 (tag dp113)
							x.how     = ok ? 3 : 4; // exp 0448 (tag fm448)''')
rep('''		for (auto& x: dc439::g_surf)
			if (x.index == index) x.plain = ok;
	}
	if (ok) sr439b_dark''', '''		for (auto& x: dc439::g_surf)
			if (x.index == index) {
				x.plain = ok;
				x.how   = ok ? 3 : 4; // exp 0448 (tag fm448)
			}
	}
	if (ok) sr439b_dark''')
open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(s)
print('ok, shared block of', shared_block.count('\n'), 'lines removed')
