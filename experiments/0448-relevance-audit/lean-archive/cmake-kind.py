#!/usr/bin/env python3
# BC5 exp 0448, the lean archive, step (a): the four edits of backend/CMakeLists.txt, by anchor, so that they apply
# to main's file and to the deployed export's (the two differ in comments only: 24 lines, none of them a build line).
# The result is the same four additions as commit f67f3dac made on main's file.
# Usage: python3 cmake-kind.py <backend/CMakeLists.txt>     (edits in place; every anchor exactly once)
import sys

p = sys.argv[1]
s = open(p, 'rb').read().decode('utf-8')
assert '\r' not in s and 'BC5_LEAN' not in s, 'not a plain CMakeLists.txt without the option'
for a, b in (
        ('option(BC5_BUILD_TESTS "Build unit tests (Catch2)" ON)\n',
         'option(BC5_BUILD_TESTS "Build unit tests (Catch2)" ON)\n'
         '# Experiment 0448: the archive for the lean emulator. The definition is PUBLIC and the archive exports a symbol named\n'
         '# after its kind (include/bc5/backend_kind.hpp), so a host of the other kind fails at link time.\n'
         'option(BC5_LEAN "The lean archive: diagnostics compiled out" OFF)\n'),
        ('add_library(bc5_backend\n    src/version.cpp\n', 'add_library(bc5_backend\n    src/version.cpp\n    src/backend_kind.cpp\n'),
        ('target_link_libraries(bc5_backend PRIVATE bc5_warnings)\n',
         'target_link_libraries(bc5_backend PRIVATE bc5_warnings)\nif(BC5_LEAN)\n    target_compile_definitions(bc5_backend PUBLIC BC5_LEAN=1)\nendif()\n'),
        ('    add_executable(bc5_backend_tests tests/placeholder_test.cpp tests/pm4_test.cpp tests/policy_test.cpp\n',
         '    add_executable(bc5_backend_tests tests/placeholder_test.cpp tests/backend_kind_test.cpp tests/pm4_test.cpp\n'
         '                   tests/policy_test.cpp\n')):
    assert s.count(a) == 1, 'anchor %r found %d times' % (a[:60], s.count(a))
    s = s.replace(a, b)
open(p, 'wb').write(s.encode('utf-8'))
print('cmake-kind: 4 edits')
