// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 29: a title-free check of the backend's OWN submission path (bc5::direct::Device, with the
// cr443 patch) on every compute index the device offers: 4 on the stock module, 7 on 0001, 10 on 0003 at
// num_kcq=11. Unlike pinwaitn2 it does not issue ioctls itself: every job goes through Device::submit (the policy
// filter, the scratch slots, the BO list, libdrm's or the raw CS path) and every wait through Device::finish or
// Device::wait_idle (libdrm's or DRM_AMDGPU_WAIT_CS).
//
//   1. sync:  one job per index k (WRITE_DATA buf[k] = 0xC0DE0000 + k), submit() waits for each; the CPU checks it.
//   2. async: set_async(true); one job per index (buf[64 + k]), then finish() for each, in order; the CPU checks.
//   3. deps:  async; job A on index 0 writes buf[200] = 1; add_next_submit_dependency(0, A); job B on the LAST index
//             waits (WAIT_REG_MEM) for buf[200] == 1 and writes buf[201] = 1. B's submit carries the kernel
//             dependency on A (on the raw path: an AMDGPU_CHUNK_ID_DEPENDENCIES chunk). The wait is met by A's write,
//             so it cannot hang; finish(B) must return done and buf[201] == 1.
//   4. wait_idle() over every ring.
// Memory: one 2 MiB anonymous buffer, mapped with map_userptr (GPU VA = CPU VA, as the host maps guest memory).
// Safety: every wait is bounded (3 s); the only GPU wait (3) is satisfied by an earlier job ordered before it by the
// kernel. Exit 3 (a job not done in 3 s) means stop (R55). Without --submit it opens the device, prints the count
// and the path, and stops.
// Build: with the patched backend's objects (kit/cr443build.sh). Exit: 0 PASS, 1 FAIL, 2 refused, 3 STUCK.
#include "bc5/direct.hpp"
#include "bc5/policy.hpp"

#include <sys/mman.h>

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <span>
#include <vector>

namespace {
std::vector<std::uint32_t> write_data(std::uint64_t va, std::uint32_t v) {
    return {0xC0033700u, (5u << 8) | (1u << 20), static_cast<std::uint32_t>(va), static_cast<std::uint32_t>(va >> 32), v};
}
std::vector<std::uint32_t> wait_then_write(std::uint64_t wait_va, std::uint32_t ref, std::uint64_t out_va, std::uint32_t v) {
    std::vector<std::uint32_t> ib = {0xC0053C00u, 3u | (1u << 4), static_cast<std::uint32_t>(wait_va),
                                     static_cast<std::uint32_t>(wait_va >> 32), ref, 0xffffffffu, 0x10u};
    const auto w = write_data(out_va, v);
    ib.insert(ib.end(), w.begin(), w.end());
    return ib;
}
} // namespace

int main(int argc, char **argv) {
    const bool submit = argc > 1 && std::strcmp(argv[1], "--submit") == 0;
    auto dev = bc5::direct::Device::open("/dev/dri/renderD128");
    if (!dev) {
        std::printf("cr443check: REFUSED: Device::open failed\n");
        return 2;
    }
    const int n = dev->compute_rings();
    std::printf("cr443check: compute indices %d, submit path %s\n", n, dev->raw_cs() ? "raw ioctls" : "libdrm");
    if (n < 1) {
        std::printf("cr443check: REFUSED: no compute index\n");
        return 2;
    }
    if (!submit) {
        std::printf("cr443check: dry run (no --submit): nothing submitted\n");
        return 0;
    }
    constexpr std::size_t kBytes = 2u << 20;
    void *m = mmap(nullptr, kBytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (m == MAP_FAILED) return 2;
    std::memset(m, 0, kBytes);
    volatile std::uint32_t *buf = static_cast<volatile std::uint32_t *>(m);
    const std::uint64_t va = reinterpret_cast<std::uint64_t>(m);
    if (!dev->map_userptr(va, kBytes)) {
        std::printf("cr443check: REFUSED: map_userptr failed\n");
        return 2;
    }
    const bc5::policy::FilterOptions opt{};
    constexpr std::uint64_t kTo = 3000000000ull;
    int fail = 0, stuck = 0;

    // 1. sync
    for (int k = 0; k < n; ++k) {
        const std::uint32_t v = 0xC0DE0000u + static_cast<std::uint32_t>(k);
        const auto ib = write_data(va + 4u * static_cast<std::uint64_t>(k), v);
        const auto r = dev->submit(std::span<const std::uint32_t>(ib), opt, kTo, false, k);
        if (!r.ok || r.timed_out) {
            std::printf("cr443check: sync index %d: rc %d%s\n", k, r.rc, r.timed_out ? " TIMED OUT" : "");
            (r.timed_out ? stuck : fail)++;
            if (r.timed_out) break;
        } else if (buf[k] != v) {
            std::printf("cr443check: sync index %d: wrote 0x%x, expected 0x%x\n", k, buf[k], v);
            fail++;
        }
    }
    std::printf("cr443check: 1. sync: %d indices, %d failed, %d stuck\n", n, fail, stuck);
    if (stuck) {
        std::printf("cr443check: RESULT STUCK: stop (R55)\n");
        return 3;
    }

    // 2. async
    dev->set_async(true);
    std::vector<bc5::direct::SubmitResult> pend;
    for (int k = 0; k < n; ++k) {
        const auto ib = write_data(va + 4u * static_cast<std::uint64_t>(64 + k), 0xA5000000u + static_cast<std::uint32_t>(k));
        pend.push_back(dev->submit(std::span<const std::uint32_t>(ib), opt, kTo, false, k));
        if (!pend.back().pending) { std::printf("cr443check: async index %d not pending: rc %d\n", k, pend.back().rc); fail++; }
    }
    int afail = 0;
    for (int k = 0; k < n; ++k) {
        if (!pend[static_cast<std::size_t>(k)].pending) continue;
        const auto f = dev->finish(pend[static_cast<std::size_t>(k)].seq_no, pend[static_cast<std::size_t>(k)].slot, kTo);
        if (f.timed_out) { std::printf("cr443check: async index %d TIMED OUT\n", k); stuck++; continue; }
        if (buf[64 + k] != 0xA5000000u + static_cast<std::uint32_t>(k)) { std::printf("cr443check: async index %d: wrote 0x%x\n", k, buf[64 + k]); afail++; }
    }
    fail += afail;
    std::printf("cr443check: 2. async: %d submitted, %d failed, %d stuck\n", n, afail, stuck);
    if (stuck) {
        std::printf("cr443check: RESULT STUCK: stop (R55)\n");
        return 3;
    }

    // 3. a kernel dependency into the last index
    const int last = n - 1;
    const auto ia = write_data(va + 4u * 200u, 1u);
    const auto ra = dev->submit(std::span<const std::uint32_t>(ia), opt, kTo, false, 0);
    bc5::direct::Device::add_next_submit_dependency(0, ra.seq_no);
    const auto ibb = wait_then_write(va + 4u * 200u, 1u, va + 4u * 201u, 1u);
    const auto rb = dev->submit(std::span<const std::uint32_t>(ibb), opt, kTo, false, last);
    int dfail = 0;
    if (!ra.pending || !rb.pending) { std::printf("cr443check: deps: A pending %d, B pending %d (rc %d / %d)\n", ra.pending, rb.pending, ra.rc, rb.rc); dfail++; }
    if (ra.pending) { const auto f = dev->finish(ra.seq_no, ra.slot, kTo); if (f.timed_out) stuck++; }
    if (rb.pending) { const auto f = dev->finish(rb.seq_no, rb.slot, kTo); if (f.timed_out) stuck++; }
    if (!stuck && buf[201] != 1u) { std::printf("cr443check: deps: B did not write (0x%x)\n", buf[201]); dfail++; }
    fail += dfail;
    std::printf("cr443check: 3. deps: A on index 0, B on index %d with the dependency: %d failed, %d stuck\n", last, dfail, stuck);
    if (stuck) {
        std::printf("cr443check: RESULT STUCK: stop (R55)\n");
        return 3;
    }

    // 4. wait_idle
    const bool idle = dev->wait_idle(kTo);
    std::printf("cr443check: 4. wait_idle: %s\n", idle ? "idle" : "NOT idle");
    if (!idle) fail++;
    dev->unmap_userptr(va);
    std::printf("cr443check: RESULT %s (%d indices, path %s)\n", fail ? "FAIL" : "PASS", n, dev->raw_cs() ? "raw" : "libdrm");
    return fail ? 1 : 0;
}
