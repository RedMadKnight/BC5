// SPDX-License-Identifier: GPL-2.0-only
// BC5 exp 0448, the lean archive, step (a): a stand-in host for the link guard. It refers to the archive symbol of
// its own kind exactly as the emulator's unit will (kit/mk0448b.py). Compiled with and without -DBC5_LEAN and linked
// against each of the two archives: the two matching pairs link and run, the two mixed pairs must fail at link time.
#include <cstdio>

#include "bc5/backend_kind.hpp"

[[gnu::used]] static const int* const g_bc5_backend_kind = &BC5_BACKEND_KIND;

int main() {
    std::printf("%s\n", bc5::backend_kind());
    return *g_bc5_backend_kind - 1;
}
