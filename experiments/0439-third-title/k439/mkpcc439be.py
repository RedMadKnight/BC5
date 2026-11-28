#!/usr/bin/env python3
# BC5 exp 0439 (tag pcc439, 11-26, for exp 0446's bake, the top session's request): BC5_0439_PASS_CONTEXT_CONTROL alone, without
# the cs439 bundle (CS_COUNT, PUSH_NO_CLEAR, PIECE_STATE_STACK, COND_POP_NOP, CC_CENSUS, CC_GUARDED, MLOCK_IMPORTS, REGTAB_DUMP,
# state_stack.cpp, cs0439.hpp). It is the same one-line effect as mkcs439be.py:49: with the word set to anything but empty or
# "0", the guest's CONTEXT_CONTROL passes the filter unchanged (policy::FilterOptions::safe_context_control = false for the
# job; policy.hpp:116 defaults it to true, policy.cpp:614 rewrites the packet only while it is true). Off by default, so the
# backend behaves as the shared one with the word unset. Lean and normal alike (no journal line).
# Usage: python3 mkpcc439be.py <backend tree>   (on the shared d19/export/backend copy, or after b2-ib-be/b2be439)
import os
import sys

p = os.path.join(sys.argv[1], 'src/direct.cpp')
s = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag pcc439)' not in s and '(tag cs439)' not in s, 'already patched, or the cs439 bundle is in'
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')
a = "    policy::FilterOptions fopt = opt;\n"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, a +
              "    { // exp 0439 (tag pcc439): BC5_0439_PASS_CONTEXT_CONTROL, the guest's CONTEXT_CONTROL passes unchanged\n"
              "        static const bool pass_cc = [] {\n"
              "            const char *e = std::getenv(\"BC5_0439_PASS_CONTEXT_CONTROL\");\n"
              "            return e != nullptr && e[0] != 0 && !(e[0] == '0' && e[1] == 0);\n"
              "        }();\n"
              "        if (pass_cc) fopt.safe_context_control = false;\n"
              "    }\n")
if '#include <cstdlib>' not in s:
    s = '#include <cstdlib> // exp 0439 (tag pcc439)\n' + s
if crlf:
    s = s.replace('\n', '\r\n')
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkpcc439be: patched', p)
