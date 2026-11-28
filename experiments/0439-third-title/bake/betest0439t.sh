#!/usr/bin/env bash
# BC5 exp 0439, bake 0439t: the backend's stub build with its unit tests, warnings as errors (the backend's own CMake
# settings), from a copy of the shared export plus replay_rule.hpp and replay_rule_test.cpp. Nothing shared is written.
#   bash betest0439t.sh      (on the box, after the emulator build: CPU only)
set -u
X=$HOME/bc5-work/exp0439; BT=$HOME/bc5-work/d19/export/backend; T=$X/d2bake/betest; B=$X/bake
stop() { echo "betest0439t STOP: $*"; exit 1; }
rm -rf "$T"; cp -a "$BT" "$T" || stop "copy the export"
cp "$B/replay_rule.hpp" "$T/include/bc5/" && cp "$B/replay_rule_test.cpp" "$T/tests/" || stop "copy the new files"
grep -q 'tests/reg_catch_test.cpp)' "$T/CMakeLists.txt" || stop "the test list's last entry moved"
sed -i 's#tests/reg_catch_test.cpp)#tests/reg_catch_test.cpp\n                   tests/replay_rule_test.cpp)#' "$T/CMakeLists.txt"
echo "CMakeLists.txt: +$(diff "$BT/CMakeLists.txt" "$T/CMakeLists.txt" | grep -c '^>') line"
export PATH=$HOME/bc5-toolchain/bin:$PATH
cmake -S "$T" -B "$T/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBC5_BUILD_TESTS=ON > "$T/configure.out" 2>&1 || { tail -20 "$T/configure.out"; stop configure; }
nice -n 19 cmake --build "$T/build" --target bc5_backend_tests > "$T/build.out" 2>&1 || { grep -a "error" "$T/build.out" | head -20; stop build; }
echo "build: warnings $(grep -c 'warning:' "$T/build.out")"
"$T/build/bc5_backend_tests" "[replay_rule]" 2>&1 | tail -4
"$T/build/bc5_backend_tests" 2>&1 | tail -3
