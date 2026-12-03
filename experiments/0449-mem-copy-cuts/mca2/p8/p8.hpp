// SPDX-License-Identifier: GPL-2.0-only
// Kit mca2, part p8 (the memory-copy audit of 2026-11-30, PLAN.md proposal 8): one small packet index per command
// buffer in the unit, built by ONE header walk on the title's submitting thread and read by the later passes of the
// same submit call instead of their own header walks. Installed as src/bc5/mca2_p8.hpp by mkp8.py / mkp8_final.py.
//
// What the index holds: the offsets of the few packets the readers act on (label-write packets, WAIT_REG_MEM[64],
// COND_EXEC), the offset of the first draw, and where the walk stopped. It holds NO operand, NO label value and NO
// table content: every reader goes back to the buffer in hand at the indexed offset and runs its OWN old per-packet
// test there (each reader has its own length conditions), so what a reader finds is what its old walk found, as long
// as the buffer's dwords are those the index was built from (assumption A1 in NOTES-p8.md).
//
// The walk rule of the index ("R1", the rule of piece_check's wait scan, submit_split, f10_note, ib_has_draw):
//   type 3 and type 0: count = bits 16-29, length = count + 2, a count of 0x3fff is ONE dword; type 1 and type 2:
//   one dword; a packet that runs past the end stops the walk before the packet is looked at.
// ib_cond_past_end has the same lengths but does NOT stop at an overrunning packet: it looks at that last header too.
// The index keeps where the walk stopped (`end`), and the COND_EXEC reader adds the old walk's result for that one
// header (see ix_cond_past_end).
//
// Test form: BC5_MCA_PKT_INDEX (exactly "1") turns the readers on; BC5_MCA_CHECK (exactly "1") makes every reader
// that would take the index ALSO run a word-for-word copy of its old walk, compare, count, and report "not taken", so
// the unit's own old walk runs and its result is the one used. Both are read once with plain getenv.
// After acceptance (mkp8_final.py defines BC5_MCA2_P8_FINAL before the include): only the index, its readers and
// nothing else of this file is compiled.
#pragma once

#include <algorithm>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace bc5::mca2p8 {

inline constexpr std::uint32_t kWrite = 1; // type 3, op 0x37 WRITE_DATA, 0x49 RELEASE_MEM, 0x47 EVENT_WRITE_EOP, 0x1e
inline constexpr std::uint32_t kWait = 2;  // type 3, op 0x3c WAIT_REG_MEM, 0x93 WAIT_REG_MEM64
inline constexpr std::uint32_t kCond = 4;  // type 3, op 0x22 COND_EXEC

struct Ev {
    std::uint32_t off = 0;
    std::uint32_t kind = 0;
};

struct Index {
    const std::uint32_t *base = nullptr; // the buffer it was built from (the title's own memory)
    std::uint32_t n = 0;                 // its dwords
    std::uint32_t end = 0;               // where the R1 walk stopped: n, or the start of the packet that overruns
    std::uint32_t first_draw = ~0u;      // offset of the first draw packet (ib_has_draw's list), ~0u: none
    std::vector<Ev> ev;                  // by offset, ascending
};

// The one walk. Classifies by type and opcode only; the readers apply their own length and operand tests.
inline void build(Index &x, const std::uint32_t *ib, std::uint32_t n) {
    x.base = ib;
    x.n = n;
    x.first_draw = ~0u;
    x.ev.clear();
    std::uint32_t i = 0;
    while (i < n) {
        const std::uint32_t h = ib[i], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) {
            const std::uint32_t c = (h >> 16u) & 0x3fffu;
            len = c == 0x3fffu ? 1 : c + 2;
        }
        if (i + len > n) break;
        if (type == 3) {
            const std::uint32_t op = (h >> 8u) & 0xffu;
            std::uint32_t kind = 0;
            if (op == 0x37 || op == 0x49 || op == 0x47 || op == 0x1e) kind = kWrite;
            else if (op == 0x3c || op == 0x93) kind = kWait;
            else if (op == 0x22) kind = kCond;
            if (kind != 0) x.ev.push_back({i, kind});
            if (x.first_draw == ~0u && (op == 0x24 || op == 0x25 || op == 0x27 || op == 0x2c || op == 0x2d || op == 0x35 || op == 0x38)) x.first_draw = i;
        }
        i += len;
    }
    x.end = i;
}

inline std::vector<Ev>::const_iterator first_at(const Index &x, std::uint32_t off) {
    return std::lower_bound(x.ev.begin(), x.ev.end(), off, [](const Ev &e, std::uint32_t o) { return e.off < o; });
}
inline bool is_wait_at(const Index &x, std::uint32_t off) {
    const auto it = first_at(x, off);
    return it != x.ev.end() && it->off == off && (it->kind & kWait) != 0;
}

// Is [part, part + n) a piece of the indexed buffer whose own R1 walk is the indexed walk cut to it? True for the
// whole buffer, and for a piece that starts at 0 or at an indexed wait packet and ends at the buffer's end or at an
// indexed wait packet (the only cuts submit_split makes). A walk that starts at a packet start meets the same packets
// as the whole walk from there; a piece that ends at a packet start holds only whole packets; a piece that ends at
// the buffer's end stops at the same overrunning packet. Anything else: not usable, the old walk runs.
inline bool covers(const Index &x, const std::uint32_t *part, std::uint32_t n, std::uint32_t *lo) {
    if (x.base == nullptr || n == 0) return false;
    const auto b = reinterpret_cast<std::uintptr_t>(x.base), p = reinterpret_cast<std::uintptr_t>(part);
    if (p < b || (p - b) % 4 != 0) return false;
    const std::uint64_t l = (p - b) / 4;
    if (l + n > x.n) return false;
    const auto l32 = static_cast<std::uint32_t>(l);
    if (l32 != 0 && !is_wait_at(x, l32)) return false;
    if (l32 + n != x.n && !is_wait_at(x, l32 + n)) return false;
    *lo = l32;
    return true;
}

// ---- the readers: each runs its old per-packet test at the indexed offsets of the buffer in hand ----------------

// piece_check's wait list (unit 10142-10150), whole buffer.
inline void ix_waits(const Index &x, const std::uint32_t *ib, std::uint32_t num_dwords, std::vector<std::size_t> &waits) {
    for (const Ev &e : x.ev) {
        if ((e.kind & kWait) == 0) continue;
        const std::uint32_t i = e.off;
        const std::uint32_t h = ib[i], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
        if (i + len > num_dwords) break;
        const std::uint32_t op = (h >> 8u) & 0xffu;
        if (type == 3 && (op == 0x3c || op == 0x93) && len >= 4 && ((ib[i + 1] >> 4u) & 1u) != 0) waits.push_back(i);
    }
}

// ib_has_draw (unit 8347-8360), whole buffer.
inline bool ix_has_draw(const Index &x) { return x.first_draw != ~0u; }

// submit_split's loop (unit 9446-9762): the next packet at or behind i that the loop acts on (a label-write packet
// or a wait), or the buffer's end. The loop's own code then parses that packet as before; every packet in between
// only advanced i.
inline std::uint32_t ix_next_split(const Index &x, std::uint32_t i) {
    for (auto it = first_at(x, i); it != x.ev.end(); ++it)
        if ((it->kind & (kWrite | kWait)) != 0) return it->off;
    return x.n;
}

// ib_cond_past_end (unit 7107-7120) for the piece [part, part + n) = [lo, lo + n) of the indexed buffer.
// The old walk has no overrun stop: when the piece ends at the buffer's end and the indexed walk stopped at an
// overrunning packet, the old walk looks at that header as well. For it `q + len > n` holds, so with len == 5 the old
// test `q + 5 + (ib[q + 4] & 0x3fff) > n` is true whatever the dword behind the buffer holds: past = true.
inline bool ix_cond_past_end(const Index &x, const std::uint32_t *part, std::uint32_t lo, std::uint32_t n, bool *any) {
    bool past = false;
    for (auto it = first_at(x, lo); it != x.ev.end() && it->off < lo + n; ++it) {
        if ((it->kind & kCond) == 0) continue;
        const std::uint32_t q = it->off - lo;
        const std::uint32_t h = part[q], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
        if (type == 3 && ((h >> 8u) & 0xffu) == 0x22) {
            *any = true;
            if (len == 5 && q + 5 + (part[q + 4] & 0x3fffu) > n) past = true;
        }
    }
    if (lo + n == x.n && x.end < x.n && x.end >= lo) { // the overrunning last header (a covered piece never starts behind it)
        const std::uint32_t q = x.end - lo;
        const std::uint32_t h = part[q], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
        if (type == 3 && ((h >> 8u) & 0xffu) == 0x22) {
            *any = true;
            if (len == 5) past = true;
        }
    }
    return past;
}

// f10_note (unit 7349-7373) for the piece [part, part + n) = [lo, lo + n).
inline void ix_f10_note(const Index &x, std::vector<std::uint64_t> &out, const std::uint32_t *part, std::uint32_t lo, std::uint32_t n) {
    for (auto it = first_at(x, lo); it != x.ev.end() && it->off < lo + n; ++it) {
        if ((it->kind & kWrite) == 0) continue;
        const std::uint32_t q = it->off - lo;
        const std::uint32_t h = part[q], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) {
            const std::uint32_t c = (h >> 16u) & 0x3fffu;
            len = c == 0x3fffu ? 1 : c + 2;
        }
        if (q + len > n) break;
        if (type == 3) {
            const std::uint32_t *w = part + q;
            const std::uint32_t op = (h >> 8u) & 0xffu;
            auto addr = [w](int a, int b) { return (static_cast<std::uint64_t>(w[a]) & ~3ull) | (static_cast<std::uint64_t>(w[b] & 0xffffu) << 32u); };
            std::uint64_t a = 0;
            if (op == 0x49 && len >= 8 && (w[2] >> 29u) != 0) a = addr(3, 4);
            else if (op == 0x47 && len >= 6 && (w[3] >> 29u) != 0) a = addr(2, 3);
            else if (op == 0x37 && len >= 5) {
                const std::uint32_t d = (w[1] >> 8u) & 0xfu;
                if (d == 1 || d == 2 || d == 5) a = addr(2, 3);
            }
            if (a != 0 && std::find(out.begin(), out.end(), a) == out.end()) out.push_back(a);
        }
    }
}

#ifndef BC5_MCA2_P8_FINAL
// =================================================================================================================
// Test form only: the words, the counters, word-for-word copies of the old walks, and the front ends the unit calls.

inline bool word(const char *name) {
    const char *e = std::getenv(name);
    return e != nullptr && e[0] == '1' && e[1] == 0;
}
inline bool on() {
    static const bool v = word("BC5_MCA_PKT_INDEX");
    return v;
}
inline bool check() {
    static const bool v = word("BC5_MCA_CHECK");
    return v;
}

enum Reader { kRWaits = 0, kRDraw, kRSplit, kRCond, kRF10, kReaders };
inline const char *reader_name(int r) {
    static const char *const names[kReaders] = {"waits", "draw", "split", "cond", "f10"};
    return names[r];
}
struct Counters {
    std::atomic<std::uint64_t> scopes{0}, builds{0}, adopted{0};
    std::atomic<std::uint64_t> took[kReaders] = {}, fell[kReaders] = {}, compared[kReaders] = {}, bad[kReaders] = {};
    std::atomic<std::uint64_t> lines{0};
};
inline Counters &counters() {
    static Counters c;
    return c;
}
inline std::uint64_t bad_total() {
    std::uint64_t t = 0;
    for (int r = 0; r < kReaders; r++) t += counters().bad[r].load();
    return t;
}
inline void miss(int reader) { counters().fell[reader].fetch_add(1, std::memory_order_relaxed); }
// One line per difference, the first 16 only.
inline void differs(int reader, const std::uint32_t *ib, std::uint32_t n, const char *what) {
    counters().bad[reader].fetch_add(1);
    if (counters().lines.fetch_add(1) < 16)
        std::fprintf(stderr, "bc5-direct: mca2 p8 DIFFERENCE (%s): buffer %p %u dwords: %s\n", reader_name(reader), static_cast<const void *>(ib), n, what);
}
inline void summary(const char *when) {
    if (!on()) return;
    const Counters &c = counters();
    const auto u = [](const std::atomic<std::uint64_t> &v) { return static_cast<unsigned long long>(v.load()); };
    std::fprintf(stderr,
                 "bc5-direct: mca2 p8 %s: words PKT_INDEX 1 CHECK %d; %llu submit_split calls, index built %llu, taken from piece_check %llu; "
                 "took / fell back / compared: waits %llu/%llu/%llu, draw %llu/%llu/%llu, split %llu/%llu/%llu, cond %llu/%llu/%llu, f10 %llu/%llu/%llu; "
                 "DIFFERENCES %llu (waits %llu, draw %llu, split %llu, cond %llu, f10 %llu)\n",
                 when, check() ? 1 : 0, u(c.scopes), u(c.builds), u(c.adopted), u(c.took[0]), u(c.fell[0]), u(c.compared[0]), u(c.took[1]), u(c.fell[1]),
                 u(c.compared[1]), u(c.took[2]), u(c.fell[2]), u(c.compared[2]), u(c.took[3]), u(c.fell[3]), u(c.compared[3]), u(c.took[4]), u(c.fell[4]),
                 u(c.compared[4]), static_cast<unsigned long long>(bad_total()), u(c.bad[0]), u(c.bad[1]), u(c.bad[2]), u(c.bad[3]), u(c.bad[4]));
}

// ---- word-for-word copies of the old walks' extraction (each with its own length rule) --------------------------

// unit 10142-10150
inline void old_waits(const std::uint32_t *ib, std::uint32_t num_dwords, std::vector<std::size_t> &waits) {
    for (std::uint32_t i = 0; i < num_dwords;) {
        const std::uint32_t h = ib[i], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
        if (i + len > num_dwords) break;
        const std::uint32_t op = (h >> 8u) & 0xffu;
        if (type == 3 && (op == 0x3c || op == 0x93) && len >= 4 && ((ib[i + 1] >> 4u) & 1u) != 0) waits.push_back(i);
        i += len;
    }
}
// unit 8347-8360
inline bool old_has_draw(const std::uint32_t *ib, std::uint32_t num_dwords) {
    for (std::uint32_t i = 0; i < num_dwords;) {
        const std::uint32_t h = ib[i], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
        if (i + len > num_dwords) break;
        if (type == 3) {
            const std::uint32_t op = (h >> 8u) & 0xffu;
            if (op == 0x24 || op == 0x25 || op == 0x27 || op == 0x2c || op == 0x2d || op == 0x35 || op == 0x38) return true;
        }
        i += len;
    }
    return false;
}
// unit 7107-7120. As the unit's, it reads ib[q + 4] of a 5-dword COND_EXEC that overruns the buffer.
inline bool old_cond_past_end(const std::uint32_t *ib, std::uint32_t n, bool *any) {
    bool past = false;
    for (std::uint32_t q = 0; q < n;) {
        const std::uint32_t h = ib[q], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
        if (type == 3 && ((h >> 8u) & 0xffu) == 0x22) {
            *any = true;
            if (len == 5 && q + 5 + (ib[q + 4] & 0x3fffu) > n) past = true;
        }
        q += len;
    }
    return past;
}
// unit 7349-7373
inline void old_f10_note(std::vector<std::uint64_t> &out, const std::uint32_t *ib, std::uint32_t n) {
    for (std::uint32_t q = 0; q < n;) {
        const std::uint32_t h = ib[q], type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) {
            const std::uint32_t c = (h >> 16u) & 0x3fffu;
            len = c == 0x3fffu ? 1 : c + 2;
        }
        if (q + len > n) break;
        if (type == 3) {
            const std::uint32_t *w = ib + q;
            const std::uint32_t op = (h >> 8u) & 0xffu;
            auto addr = [w](int lo, int hi) { return (static_cast<std::uint64_t>(w[lo]) & ~3ull) | (static_cast<std::uint64_t>(w[hi] & 0xffffu) << 32u); };
            std::uint64_t a = 0;
            if (op == 0x49 && len >= 8 && (w[2] >> 29u) != 0) a = addr(3, 4);
            else if (op == 0x47 && len >= 6 && (w[3] >> 29u) != 0) a = addr(2, 3);
            else if (op == 0x37 && len >= 5) {
                const std::uint32_t d = (w[1] >> 8u) & 0xfu;
                if (d == 1 || d == 2 || d == 5) a = addr(2, 3);
            }
            if (a != 0 && std::find(out.begin(), out.end(), a) == out.end()) out.push_back(a);
        }
        q += len;
    }
}
// What submit_split's loop extracts (unit 9446-9462 and 9761): in order, each address it adds to `written`
// (what 1) and each wait it reaches (what 2, with its label and whether an earlier packet of the buffer wrote it).
struct SplitEv {
    std::uint32_t off = 0, what = 0;
    std::uint64_t addr = 0;
    bool self = false;
    bool operator==(const SplitEv &o) const { return off == o.off && what == o.what && addr == o.addr && self == o.self; }
};
// skip: nullptr = the old walk; an index = the loop as the patched unit runs it (ix_next_split in front of each step).
inline void split_trace(const std::uint32_t *ib, std::uint32_t num_dwords, const Index *skip, std::vector<SplitEv> &out) {
    std::vector<std::uint64_t> written;
    std::uint32_t i = 0;
    while (i < num_dwords) {
        if (skip != nullptr) {
            if (const std::uint32_t j = ix_next_split(*skip, i); j != i) {
                i = j;
                continue;
            }
        }
        const std::uint32_t h = ib[i];
        const std::uint32_t type = h >> 30u;
        std::uint32_t len = 1;
        if (type == 3 || type == 0) { const std::uint32_t c = (h >> 16u) & 0x3fffu; len = c == 0x3fffu ? 1 : c + 2; }
        if (i + len > num_dwords) break;
        const std::uint32_t op = (h >> 8u) & 0xffu;
        const std::uint32_t *p = ib + i;
        if (type == 3) {
            const std::uint32_t dst_sel = len >= 2 ? (p[1] >> 8u) & 0xfu : 0;
            const std::size_t before = written.size();
            if (op == 0x37 && len >= 4 && (dst_sel == 1 || dst_sel == 2 || dst_sel == 5)) written.push_back((p[2] & ~3u) | (static_cast<std::uint64_t>(p[3] & 0xffffu) << 32u));
            else if (op == 0x49 && len >= 6) written.push_back((p[3] & ~3u) | (static_cast<std::uint64_t>(p[4] & 0xffffu) << 32u));
            else if (op == 0x47 && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<std::uint64_t>(p[3] & 0xffffu) << 32u));
            else if (op == 0x1e && len >= 4) written.push_back((p[2] & ~3u) | (static_cast<std::uint64_t>(p[3] & 0xffffu) << 32u));
            else if ((op == 0x3c || op == 0x93) && len >= 4 && ((p[1] >> 4u) & 1u) != 0) {
                const std::uint64_t label = (p[2] & ~3u) | (static_cast<std::uint64_t>(p[3] & 0xffffu) << 32u);
                out.push_back({i, 2, label, std::find(written.begin(), written.end(), label) != written.end()});
            }
            if (written.size() != before) out.push_back({i, 1, written.back(), false});
        }
        i += len;
    }
}

// ---- the front ends the patched unit calls ----------------------------------------------------------------------
// Each returns "taken" only when the index answered AND the compare word is off. With the compare word the old copy
// runs here, the two results are compared and counted, and "not taken" is returned: the unit's old walk then runs
// and its result is the one used.

inline bool use_waits(const Index &x, const std::uint32_t *ib, std::uint32_t n, std::vector<std::size_t> &waits) {
    Counters &c = counters();
    if (!check()) {
        ix_waits(x, ib, n, waits);
        c.took[kRWaits].fetch_add(1, std::memory_order_relaxed);
        return true;
    }
    std::vector<std::size_t> a, b;
    ix_waits(x, ib, n, a);
    old_waits(ib, n, b);
    c.compared[kRWaits].fetch_add(1);
    if (a != b) differs(kRWaits, ib, n, "piece_check's wait list");
    return false;
}
// -1: not answered here (no index, a piece, or the compare word); else 0 / 1.
inline int use_draw(const Index *x, std::uint32_t lo, const std::uint32_t *ib, std::uint32_t n) {
    if (x == nullptr) return -1;
    Counters &c = counters();
    if (lo != 0 || n != x->n) {
        miss(kRDraw);
        return -1;
    }
    if (!check()) {
        c.took[kRDraw].fetch_add(1, std::memory_order_relaxed);
        return ix_has_draw(*x) ? 1 : 0;
    }
    c.compared[kRDraw].fetch_add(1);
    if (ix_has_draw(*x) != old_has_draw(ib, n)) differs(kRDraw, ib, n, "ib_has_draw");
    return -1;
}
// Called once when submit_split's scope opens: counts, and with the compare word holds the loop as the patched unit
// would run it against the old loop. Returns true when a summary line is due (every 4,096 calls).
inline bool scope_opened(const Index &x, const std::uint32_t *ib, std::uint32_t n, bool adopted) {
    Counters &c = counters();
    const std::uint64_t k = c.scopes.fetch_add(1, std::memory_order_relaxed) + 1;
    (adopted ? c.adopted : c.builds).fetch_add(1, std::memory_order_relaxed);
    if (check()) {
        std::vector<SplitEv> a, b;
        split_trace(ib, n, &x, a);
        split_trace(ib, n, nullptr, b);
        c.compared[kRSplit].fetch_add(1);
        if (!(a == b)) differs(kRSplit, ib, n, "submit_split's label writes and waits");
    } else {
        c.took[kRSplit].fetch_add(1, std::memory_order_relaxed);
    }
    return (k & 0xfffu) == 0;
}
// submit_split's step: i itself when the index is not to be used (none, or the compare word).
inline std::uint32_t use_next_split(const Index *x, std::uint32_t i) {
    if (x == nullptr || check()) return i;
    return ix_next_split(*x, i);
}
inline bool use_cond(const Index *x, std::uint32_t lo, const std::uint32_t *part, std::uint32_t n, bool *any, bool *past) {
    if (x == nullptr) return false;
    Counters &c = counters();
    if (!check()) {
        *past = ix_cond_past_end(*x, part, lo, n, any);
        c.took[kRCond].fetch_add(1, std::memory_order_relaxed);
        return true;
    }
    bool any_a = false, any_b = false;
    const bool past_a = ix_cond_past_end(*x, part, lo, n, &any_a);
    const bool past_b = old_cond_past_end(part, n, &any_b);
    c.compared[kRCond].fetch_add(1);
    if (any_a != any_b || past_a != past_b) differs(kRCond, part, n, "ib_cond_past_end");
    return false;
}
inline bool use_f10(const Index *x, std::uint32_t lo, std::vector<std::uint64_t> &out, const std::uint32_t *part, std::uint32_t n) {
    if (x == nullptr) return false;
    Counters &c = counters();
    if (!check()) {
        ix_f10_note(*x, out, part, lo, n);
        c.took[kRF10].fetch_add(1, std::memory_order_relaxed);
        return true;
    }
    std::vector<std::uint64_t> a = out, b = out;
    ix_f10_note(*x, a, part, lo, n);
    old_f10_note(b, part, n);
    c.compared[kRF10].fetch_add(1);
    if (a != b) differs(kRF10, part, n, "f10_note's addresses");
    return false;
}
#endif // BC5_MCA2_P8_FINAL

} // namespace bc5::mca2p8
