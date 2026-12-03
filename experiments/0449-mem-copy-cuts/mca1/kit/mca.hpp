// SPDX-License-Identifier: GPL-2.0-only
// Kit mca1 (the memory-copy audit of 2026-11-30, notes/mem-copy-audit/PLAN.md proposals 3, 4 and 7): the parts of
// Device::submit's cost cuts that need no device, so that they compile and are tested on any machine
// (kit/test_mca.cpp). Installed as backend/include/bc5/mca.hpp by mkmca_backend.py.
//
// Every word is OFF unless it is exactly "1", is read once, means the same for every title and keeps nothing between
// runs. The backend has one archive for the lean and the normal build, so the words are readable in both.
//   BC5_MCA_ONE_COPY     proposal 3: the filtered main buffer goes from its vector straight into the job's scratch;
//                        it is no longer copied into the staging image first.
//   BC5_MCA_SURVEY       proposal 4: one walk right after the filter gives the executed offsets and three facts
//                        (no draw or dispatch, no INDIRECT_BUFFER, a checked indirect packet or none); the walks that
//                        asked for them one by one are skipped where the fact answers them.
//   BC5_MCA_PREFIX_FAST  proposal 7: exp 0367's C1, full_state::Tracker::emit_prefix without the byte-by-byte scan.
//   BC5_MCA_CHECK        the compare word, for normal builds: every change that is on also runs the old code and the
//                        two results are compared; the old result is the one used. Counts and the first 16
//                        differences go to stderr, a summary every 4,096 jobs and at close. Never set it in a
//                        measured run: it costs more than the changes save.
// None of them changes a dword the GPU receives. With BC5_MCA_CHECK the proof is made in the running process, job by
// job, because two runs of a title never submit the same stream (their timing differs), so run-to-run hashes of a
// play cannot be compared; the stream hash printed in the summary is for replays of a recorded stream only.
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <span>
#include <vector>

namespace bc5::mca {

inline bool word(const char *name) {
    const char *e = std::getenv(name);
    return e != nullptr && e[0] == '1' && e[1] == 0;
}
inline bool one_copy() {
    static const bool v = word("BC5_MCA_ONE_COPY");
    return v;
}
inline bool survey_on() {
    static const bool v = word("BC5_MCA_SURVEY");
    return v;
}
inline bool prefix_fast() {
    static const bool v = word("BC5_MCA_PREFIX_FAST");
    return v;
}
inline bool check() {
    static const bool v = word("BC5_MCA_CHECK");
    return v;
}

struct Counters {
    std::atomic<std::uint64_t> jobs{0};
    std::atomic<std::uint64_t> one_copy_jobs{0}, one_copy_fallback{0};           // proposal 3
    std::atomic<std::uint64_t> survey_jobs{0}, survey_not_uniform{0};           // proposal 4
    std::atomic<std::uint64_t> skipped_checked{0}, skipped_repoint{0}, skipped_draw{0};
    std::atomic<std::uint64_t> prefixes{0};                                     // proposal 7
    std::atomic<std::uint64_t> bad_image{0}, bad_executed{0}, bad_checked{0}, bad_repoint{0}, bad_draw{0}, bad_prefix{0};
    std::atomic<std::uint64_t> lines{0};
    std::atomic<std::uint64_t> stream_hash{0xcbf29ce484222325ull}; // FNV-1a 64 over every job's submitted dwords (CHECK)
};
inline Counters &counters() {
    static Counters c;
    return c;
}
inline std::uint64_t bad_total() {
    const Counters &c = counters();
    return c.bad_image + c.bad_executed + c.bad_checked + c.bad_repoint + c.bad_draw + c.bad_prefix;
}
// One line per difference, the first 16 only.
inline bool may_print() { return counters().lines.fetch_add(1) < 16; }

inline void summary(const char *when) {
    if (!one_copy() && !survey_on() && !prefix_fast() && !check()) return;
    const Counters &c = counters();
    std::fprintf(stderr,
                 "bc5-direct: mca1 %s: words ONE_COPY %d SURVEY %d PREFIX_FAST %d CHECK %d; %llu jobs; one copy %llu (fallback to the old copy %llu); "
                 "survey %llu (not uniform %llu), walks skipped: checked %llu, re-point %llu, draw %llu; fast prefixes %llu; "
                 "DIFFERENCES %llu (image %llu, executed %llu, checked %llu, re-point %llu, draw %llu, prefix %llu); stream hash %016llx\n",
                 when, one_copy() ? 1 : 0, survey_on() ? 1 : 0, prefix_fast() ? 1 : 0, check() ? 1 : 0,
                 static_cast<unsigned long long>(c.jobs.load()), static_cast<unsigned long long>(c.one_copy_jobs.load()),
                 static_cast<unsigned long long>(c.one_copy_fallback.load()), static_cast<unsigned long long>(c.survey_jobs.load()),
                 static_cast<unsigned long long>(c.survey_not_uniform.load()), static_cast<unsigned long long>(c.skipped_checked.load()),
                 static_cast<unsigned long long>(c.skipped_repoint.load()), static_cast<unsigned long long>(c.skipped_draw.load()),
                 static_cast<unsigned long long>(c.prefixes.load()), static_cast<unsigned long long>(bad_total()),
                 static_cast<unsigned long long>(c.bad_image.load()), static_cast<unsigned long long>(c.bad_executed.load()),
                 static_cast<unsigned long long>(c.bad_checked.load()), static_cast<unsigned long long>(c.bad_repoint.load()),
                 static_cast<unsigned long long>(c.bad_draw.load()), static_cast<unsigned long long>(c.bad_prefix.load()),
                 static_cast<unsigned long long>(c.stream_hash.load()));
}
// Called once per job by Device::submit.
inline void job_done() {
    const std::uint64_t n = counters().jobs.fetch_add(1) + 1;
    if ((n & 0xfffu) == 0) summary("periodic");
}

inline std::uint64_t fnv(std::uint64_t h, const void *p, std::size_t bytes) {
    const auto *b = static_cast<const unsigned char *>(p);
    for (std::size_t i = 0; i < bytes; ++i) {
        h ^= b[i];
        h *= 0x100000001b3ull;
    }
    return h;
}

// ---- proposal 3 -------------------------------------------------------------------------------------------------
// The job's scratch is written front to back in pieces; with hashing on, the bytes written are hashed as they go, so
// that they can be held against the hash of the image the old code would have copied.
struct Writer {
    unsigned char *cpu = nullptr;
    bool hashing = false;
    std::size_t at = 0;
    std::uint64_t h = 0xcbf29ce484222325ull;
    void put(const void *p, std::size_t bytes) {
        if (bytes == 0) return;
        std::memcpy(cpu + at, p, bytes);
        if (hashing) h = fnv(h, p, bytes);
        at += bytes;
    }
};

// The main piece's tail as the old code leaves it in the image: the epilogue right behind the buffer, NOPs up to the
// piece's padded size. tail_dw = padded - main_n; the caller's layout guarantees epi.size() <= tail_dw.
inline void make_tail(std::vector<std::uint32_t> &tail, std::size_t tail_dw, std::span<const std::uint32_t> epi, std::uint32_t nop) {
    tail.assign(tail_dw, nop);
    for (std::size_t i = 0; i < epi.size() && i < tail_dw; ++i) tail[i] = epi[i];
}

// Writes [0, bytes) of the job: the image up to the main piece, the main buffer from its own vector, the tail, the
// image behind the main piece. Returns false (and writes nothing) when the layout does not fit the rule above; the
// caller then copies the old way.
inline bool write_job(Writer &w, const std::uint32_t *image, std::size_t bytes, std::size_t main_off_dw, std::size_t main_padded_dw,
                      std::span<const std::uint32_t> main, std::span<const std::uint32_t> epi, std::uint32_t nop,
                      std::vector<std::uint32_t> &tail) {
    if (main.size() + epi.size() > main_padded_dw) return false;
    if ((main_off_dw + main_padded_dw) * 4 > bytes) return false;
    make_tail(tail, main_padded_dw - main.size(), epi, nop);
    w.put(image, main_off_dw * 4);
    w.put(main.data(), main.size() * 4);
    w.put(tail.data(), tail.size() * 4);
    const std::size_t behind = (main_off_dw + main_padded_dw) * 4;
    w.put(reinterpret_cast<const unsigned char *>(image) + behind, bytes - behind);
    return w.at == bytes;
}

// ---- proposal 4 -------------------------------------------------------------------------------------------------
struct Survey {
    bool valid = false;   // src and out have the same packet boundaries wherever a packet survived (see survey())
    bool any_draw = false;    // out holds a draw or a dispatch (has_draw_or_dispatch's test)
    bool any_ib = false;      // out holds an INDIRECT_BUFFER of 4 dwords or more (the re-point pass's test)
    bool any_checked = false; // out holds a packet indirect_check::apply would check (any_checked's test)
};

// One walk over the title's buffer `src` and its filtered copy `out` (same length, the filter NOPs in place), by
// executed_offsets_of's own length rule. `executed` gets exactly what executed_offsets_of gives. The three facts are
// taken from `out`'s header at each packet start; they equal what a walk of `out` alone finds only when `out` has
// the same packet boundaries, so `valid` is false as soon as
//   - a packet type the three old walks step over differently is met (type 1; type 0 with the count 0x3fff),
//   - a packet runs past the end,
//   - out's header at a packet start has another length than src's and the packet's dwords are not all `nop`.
// With valid false the caller runs the old walks. is_draw(op) and checked(h, len) are the callers' own predicates
// (policy::is_draw_or_dispatch, indirect_check::checked_packet), so no opcode list is repeated here.
template <class IsDraw, class Checked>
inline Survey survey(std::span<const std::uint32_t> src, const std::uint32_t *out, std::uint32_t nop, std::vector<std::uint32_t> &executed,
                     IsDraw is_draw, Checked checked) {
    Survey s;
    s.valid = true;
    for (std::size_t i = 0; i < src.size();) {
        const std::uint32_t h = src[i];
        const std::uint32_t type = h >> 30;
        std::size_t len = 1;
        if (type == 3) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            len = count == 0x3fff ? 1 : count + 2;
            const std::uint32_t op_in = (h >> 8) & 0xff;
            const std::uint32_t op_out = (out[i] >> 8) & 0xff;
            if (op_in != 0x10 && (out[i] >> 30) == 3 && op_out != 0x10) executed.push_back(static_cast<std::uint32_t>(i));
        } else if (type == 0) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            if (count == 0x3fff) s.valid = false;
            len = count + 2;
        } else if (type == 2) {
            len = 1;
        } else {
            s.valid = false;
            break;
        }
        if (i + len > src.size()) {
            s.valid = false;
            break; // executed_offsets_of stops here too: its loop condition fails after i += len
        }
        const std::uint32_t ho = out[i];
        const std::uint32_t to = ho >> 30;
        std::size_t len_o = 1;
        if (to == 3 || to == 0) {
            const std::uint32_t c = (ho >> 16) & 0x3fff;
            len_o = c == 0x3fff ? 1 : c + 2;
        }
        if (len_o != len) {
            // the filter took the packet out: every dword of it has to be the one-dword NOP, else out's packets
            // are not src's and a walk of out would see headers this walk does not
            for (std::size_t k = 0; k < len; ++k)
                if (out[i + k] != nop) s.valid = false;
        } else if (to == 3) {
            const std::uint32_t c = (ho >> 16) & 0x3fff;
            const auto op = static_cast<std::uint8_t>((ho >> 8) & 0xff);
            if (c != 0x3fff && is_draw(op)) s.any_draw = true;
            if ((op == 0x3f || op == 0x33) && len >= 4) s.any_ib = true;
            if (checked(ho, len)) s.any_checked = true;
        }
        i += len;
    }
    return s;
}

// The old executed_offsets_of, kept here word for word for the compare word and the test.
inline void executed_offsets_old(std::span<const std::uint32_t> src, const std::uint32_t *dst, std::vector<std::uint32_t> &out) {
    for (std::size_t i = 0; i < src.size();) {
        const std::uint32_t h = src[i];
        const std::uint32_t type = h >> 30;
        std::size_t len = 1;
        if (type == 3) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            len = count == 0x3fff ? 1 : count + 2;
            const std::uint32_t op_in = (h >> 8) & 0xff;
            const std::uint32_t op_out = (dst[i] >> 8) & 0xff;
            if (op_in != 0x10 && (dst[i] >> 30) == 3 && op_out != 0x10) out.push_back(static_cast<std::uint32_t>(i));
        } else if (type == 0) {
            len = ((h >> 16) & 0x3fff) + 2;
        } else if (type == 2) {
            len = 1;
        } else {
            break;
        }
        i += len;
    }
}

// Does a buffer hold an INDIRECT_BUFFER the re-point pass would touch? The pass's own walk, for the compare word.
inline bool any_ib_old(const std::uint32_t *d, std::size_t n) {
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = d[i];
        const std::uint32_t type = h >> 30;
        std::size_t len = 1;
        if (type == 3 || type == 0) {
            const std::uint32_t count = (h >> 16) & 0x3fff;
            len = count == 0x3fff ? 1 : count + 2;
        }
        if (i + len > n) break;
        const std::uint32_t op = (h >> 8) & 0xff;
        if (type == 3 && (op == 0x3f || op == 0x33) && len >= 4) return true;
        i += len;
    }
    return false;
}

// ---- proposal 7 -------------------------------------------------------------------------------------------------
// Exp 0367's C1 for one register space: the flag bytes read eight at a time, each run written in place with its header
// patched when it closes. `has`, `value`: the flat arrays; `overflow`: the (offset, value) map behind them, in key
// order. The packets are those of the old loop, in the same order (experiments/0367-direct-path-cpu, F483).
template <class Overflow>
inline void emit_space_fast(std::vector<std::uint32_t> &out, std::uint8_t set_op, const std::vector<std::uint8_t> &has,
                            const std::vector<std::uint32_t> &value, const Overflow &overflow) {
    std::uint32_t first = 0;
    std::size_t count = 0, head = 0; // the open run: its value count and its header's index in out
    const auto flush = [&] {
        if (count == 0) return;
        out[head] = 0xC0000000u | (static_cast<std::uint32_t>(count) << 16) | (static_cast<std::uint32_t>(set_op) << 8);
        count = 0;
    };
    const auto add = [&](std::uint32_t off, std::uint32_t v) {
        if (count == 0 || off != first + count || count >= 0x3fff - 1) {
            flush();
            first = off;
            head = out.size();
            out.push_back(0); // the header, patched by flush
            out.push_back(first);
        }
        out.push_back(v);
        count++;
    };
    const std::size_t size = has.size();
    std::size_t k = 0;
    for (; k + 8 <= size; k += 8) {
        std::uint64_t w = 0;
        std::memcpy(&w, &has[k], sizeof(w));
        if (w == 0) continue;
        for (std::size_t j = k; j < k + 8; ++j)
            if (has[j] != 0) add(static_cast<std::uint32_t>(j), value[j]);
    }
    for (; k < size; ++k)
        if (has[k] != 0) add(static_cast<std::uint32_t>(k), value[k]);
    for (const auto &[off, v] : overflow) add(off, v);
    flush();
}

} // namespace bc5::mca
