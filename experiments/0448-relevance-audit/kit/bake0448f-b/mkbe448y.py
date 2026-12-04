#!/usr/bin/env python3
# bake 0448f kitRy, the backend part (tag sg448), on kitRw's direct.cpp 5d128188: a job's prologue may now carry a
# memory wait (the unit's submit gate, mkr448y.py, on a host page mapped for the GPU). A short BO list is built from the
# memory operands the filter saw, and the prologue is not filtered, so its waits' pages are added to those operands
# here: a WAIT_REG_MEM (0x3c) or WAIT_REG_MEM64 (0x93) on memory in the prologue names its page. Nothing else changes;
# with no prologue (every job today) the code does nothing.
#   mkbe448y.py <direct.cpp 5d128188> <out>
import hashlib, sys

src, dst = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '5d128188', 'not kitRw direct.cpp 5d128188'
s = raw.decode('utf-8', 'surrogateescape')
a = '''    std::vector<std::pair<std::uint64_t, std::uint64_t>> touched;
'''
b = '''    std::vector<std::pair<std::uint64_t, std::uint64_t>> touched;
    if (short_possible) // exp 0448 (tag sg448): a prologue's memory waits name their pages (the unit's submit gate)
        for (std::size_t i = 0; i < pro_v.size();) {
            const std::uint32_t h = pro_v[i], c = (h >> 16) & 0x3fff;
            const std::size_t len = (h >> 30) == 3 && c != 0x3fff ? c + 2 : 1;
            const std::uint32_t op = (h >> 8) & 0xff;
            if ((h >> 30) == 3 && (op == 0x3c || op == 0x93) && i + 4 <= pro_v.size() && ((pro_v[i + 1] >> 4) & 1) != 0)
                touched.emplace_back((static_cast<std::uint64_t>(pro_v[i + 2]) & ~3ull) | (static_cast<std::uint64_t>(pro_v[i + 3] & 0xffff) << 32), 8);
            i += len;
        }
'''
assert s.count(a) == 1, s.count(a)
s = s.replace(a, b)
out = s.encode('utf-8', 'surrogateescape')
open(dst, 'wb').write(out)
print(dst, hashlib.md5(out).hexdigest()[:8])
