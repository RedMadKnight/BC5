// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0439, bake 0439t: a minimal stand-in for the four Catch2 macros replay_rule_test.cpp uses (TEST_CASE, CHECK,
// CHECK_FALSE), so the test file runs unchanged where Catch2 is not installed (the box, offline). Not Catch2; it counts
// checks and failures and main() returns non-zero on any failure. CI runs the real Catch2.
#pragma once

#include <cstdio>
#include <vector>

namespace shim {
struct Case {
    const char* name;
    void (*fn)();
};
inline std::vector<Case>& cases() {
    static std::vector<Case> v;
    return v;
}
inline int& checks() { static int n = 0; return n; }
inline int& failures() { static int n = 0; return n; }
struct Reg {
    Reg(const char* n, void (*f)()) { cases().push_back({n, f}); }
};
inline void check(bool ok, const char* expr, const char* file, int line) {
    checks()++;
    if (!ok) {
        failures()++;
        std::printf("FAILED: %s (%s:%d)\n", expr, file, line);
    }
}
} // namespace shim

#define SHIM_CAT2(a, b) a##b
#define SHIM_CAT(a, b) SHIM_CAT2(a, b)
#define TEST_CASE(name, tags)                                                                          \
    static void SHIM_CAT(shim_case_, __LINE__)();                                                      \
    static const shim::Reg SHIM_CAT(shim_reg_, __LINE__)(name, &SHIM_CAT(shim_case_, __LINE__));      \
    static void SHIM_CAT(shim_case_, __LINE__)()
#define CHECK(e) shim::check(static_cast<bool>(e), #e, __FILE__, __LINE__)
#define CHECK_FALSE(e) shim::check(!static_cast<bool>(e), "!(" #e ")", __FILE__, __LINE__)

int main() {
    for (const auto& c: shim::cases()) c.fn();
    std::printf("%zu test cases, %d checks, %d failed\n", shim::cases().size(), shim::checks(), shim::failures());
    return shim::failures() == 0 ? 0 : 1;
}
