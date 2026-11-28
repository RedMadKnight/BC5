#!/usr/bin/env python3
# BC5 exp 0439 (tag rd439, 11-27, the top session's priv100): residency on by default in the pinned layout.
# k8u (T1, 11-27 07:14, 0007 boot): with BC5_0439_VA_RESIDE=1 the trace showed 0 maps without VALID in the whole run,
# the merges at 47-54 s included; k8n (the same arm with it off) 32,243 (exp 0443's trace classifier). So the
# residency CS (va439r2) becomes the default wherever BC5_0443_PIN=1 and the module has compute_pin 1 (exp 0443), off elsewhere.
# BC5_0439_VA_RESIDE=0 turns it off, =1 forces it on (also on stock, as before). The coalescer stays behind its switch.
# Usage: python3 mkrd439be.py <backend/src/direct.cpp>   (after mkvd439be.py)
import sys

P = sys.argv[1]
s = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')
assert '(tag rd439)' not in s and '(tag va439r2)' in s
A = '''        const char *e = std::getenv("BC5_0439_VA_RESIDE");
        const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;'''
B = '''        const char *e = std::getenv("BC5_0439_VA_RESIDE");
        // exp 0439 (tag rd439): the default is on in the pinned layout (BC5_0443_PIN=1 on a module with compute_pin 1,
        // the same test as the host's p443_pinned); "0" off, "1" on anywhere
        const char *pin = std::getenv("BC5_0443_PIN");
        bool        pinned = pin != nullptr && pin[0] == '1' && pin[1] == 0;
        if (pinned) {
            char  cb[8] = {};
            FILE *f     = std::fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
            if (f == nullptr || std::fgets(cb, sizeof cb, f) == nullptr) cb[0] = 0;
            if (f != nullptr) std::fclose(f);
            pinned = cb[0] == '1';
        }
        const bool  b = e != nullptr ? (e[0] == '1' && e[1] == 0) : pinned;'''
assert s.count(A) == 1, s.count(A)
s = s.replace(A, B)
if crlf:
    s = s.replace('\n', '\r\n')
open(P, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkrd439be: patched', P)
