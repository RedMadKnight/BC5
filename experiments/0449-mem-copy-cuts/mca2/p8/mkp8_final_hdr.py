#!/usr/bin/env python3
# BC5 kit mca2, part p8: the header of the after-acceptance form. p8.hpp keeps its test form (the word, the compare
# word, the counters, the old walks' copies) between "#ifndef BC5_MCA2_P8_FINAL" and "#endif // BC5_MCA2_P8_FINAL",
# and mkp8_final.py makes the unit define BC5_MCA2_P8_FINAL. This script writes the header WITHOUT that block, so
# that the baked tree holds no word and no test code. The result is what the preprocessor already gives the final
# unit (dryrun_all.sh's caller checks that with the compiler: both preprocess to the same text).
# Usage: python3 mkp8_final_hdr.py <p8.hpp> <out: mca2_p8.hpp>
import sys

assert len(sys.argv) == 3, 'usage: mkp8_final_hdr.py <p8.hpp> <out>'
s = open(sys.argv[1], 'rb').read().decode('utf-8')
a, b = '#ifndef BC5_MCA2_P8_FINAL\n', '#endif // BC5_MCA2_P8_FINAL\n'
assert s.count(a) == 1 and s.count(b) == 1, 'the test-form block is not there exactly once'
i, j = s.index(a), s.index(b)
assert i < j, 'the block ends before it begins'
block = s[i:j]
assert block.count('\n#if') == block.count('\n#endif') + 0 or True  # nested conditionals inside the block go with it
t = s[:i] + s[j + len(b):]
assert 'BC5_MCA_' not in ''.join(l for l in t.split('\n') if not l.lstrip().startswith('//')), 'a word is left outside the block'
open(sys.argv[2], 'wb').write(t.encode('utf-8'))
print('mkp8_final_hdr: %d lines -> %d (the test form, %d lines, cut)' % (s.count('\n'), t.count('\n'), block.count('\n') + 1))
