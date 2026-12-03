#!/usr/bin/env python3
# bake 0448f kitRo, the unit part (tag rp448), on kitRn's unit 48b05676: D1 stage 1. Just before Device::submit,
# submit_now tells the backend where the guest's own dwords sit in the buffer it hands over: with a chain (ADR 0010),
# each segment that is a guest part (ChainSeg::src set) at its place after its host prefix; without one, the whole
# buffer. Only when the unit did not rewrite the buffer for this job (no MEC or fast-launch copy: sub_ib == ib). The
# backend (mkbe448o.py) decides, under BC5_0448_ROOT_INPLACE, whether the one segment runs from the guest's memory.
# Nothing else changes in the unit: its offsets, kept waits, drop offsets and the soft CP's marks are the same.
#   mkr448o.py <bc5LleAgc.cpp 48b05676> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '48b05676', 'not the kitRn unit 48b05676'
s = raw.decode('utf-8', 'surrogateescape')


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:80], s.count(a))
    s = s.replace(a, b)


rep('''	dc439_track(sub_ib, sub_n, opt, qring); // exp 0439 (tag dc439): before the job, under the device lock
''', '''	dc439_track(sub_ib, sub_n, opt, qring); // exp 0439 (tag dc439): before the job, under the device lock
	{ // exp 0448 (tag rp448): where the guest's own dwords sit in what goes to the backend (D1 stage 1, mkr448o.py)
		std::vector<bc5::direct::GuestSeg> rp_segs;
		if (sub_ib == ib) {
			if (chain != nullptr) {
				for (const ChainSeg& cs: chain->segs)
					if (cs.src != nullptr) rp_segs.push_back({cs.src, cs.off + cs.prefix, cs.n});
			} else {
				rp_segs.push_back({ib, 0u, num_dwords});
			}
		}
		bc5::direct::set_next_submit_segments(std::move(rp_segs));
	}
''')
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
