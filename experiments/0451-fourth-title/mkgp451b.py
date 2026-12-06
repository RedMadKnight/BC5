# BC5 exp 0451 (tags gp451, sm451, wl451, al451): u25's catchers, backend side (direct.cpp after mkrc451b.py).
# usage: python3 -I mkgp451b.py <backend src/direct.cpp after mkpi451b.py, mkpe451b.py, mkrc451b.py> <out>
#
# Why (F956 item 21, the devcoredump decode of 2026-12-06): the CP stops on compute-label waits whose labels read 0 from
# the CPU, while the gfx ring passed later EOP waits on the same page. Either the label writes land in a page the CPU
# does not see, or they are never performed. The top's GO for u25 (a-e). Every word is off unless "1"; the archive is
# shared by normal and lean, and only the normal host calls bc5_gp451_stall (mkgp451h.py).
#
# sm451 (b), BC5_0451_START_MARK=1: each job's prologue gets two WRITE_DATAs of its BC5 job id into a BC5 page, one per
#   ring: at the prologue's top (the CP fetched the job) and at its end (after BC5's own prologue waits, the submit gate).
#   At a stall the words say which jobs each ring actually began.
# wl451 (c), BC5_0451_LEDGER=1: every packet that writes a label (RELEASE_MEM with data, WRITE_DATA of one or two dwords to
#   memory or L2, COPY_DATA to memory or L2, ATOMIC_MEM) and every memory WAIT_REG_MEM(64), read from BC5's own copy of
#   the job after the filter (the image the slot gets), prologue included. Per written address the last 8 writers: job,
#   ring, slot, piece, dword, value, the destination after the filter, and whether the filter changed the packet (the
#   guest's destination beside it). Per job in flight its memory waits. Not seen: the tails a REWIND continuation (rc451)
#   builds later.
# gp451 (a), BC5_0451_GPU_VIEW=1: at a stall (sw451's hook) a BC5 job on a compute index of BC5's context (the highest
#   one BC5 has not submitted to, else 7; BC5_0451_GP_RING overrides; 8-10 are refused, u25a-void2) copies each page holding a wait of a job in flight (up to 8)
#   into a readback page twice: COPY_DATA with SRC_SEL TC_L2 (2) and with SRC_SEL memory (1) (Mesa src/amd/common/sid.h
#   0866ae7, COPY_DATA_TC_L2 / COPY_DATA_SRC_MEM; TODO(verify) whether SRC_SEL 1 skips the GL2 on gfx10). Each wait of
#   each job in flight is then shown under three views (CPU now, GPU L2, GPU memory): the first wait each view leaves
#   unmet, per job; the writer ledger of those labels; per page, how many words the views disagree on. The full lists go
#   to ~/bc5-data/captures/faults/gp451-<date>-<time>-<pid>-<n>.txt (private, never committed).
# al451 (e), BC5_0451_ALIAS=1: the label page's round trip. A page is a label page once a job waited on it and a
#   RELEASE_MEM wrote it (run-time state). At the first four such pages, and at a stall, on two words of a 32-byte slot
#   that no packet named and that read 0: the CPU writes magic A (compare-and-swap from 0), the probe job reads A (TC_L2
#   and memory) and writes magic B with WRITE_DATA (DST_SEL 5, WR_CONFIRM: as amdgpu's gfx_v10_0.c emits its KIQ fence;
#   TODO(verify) the line), the CPU reads B after the job's fence. Both words go back to 0 (compare-and-swap). Beside
#   it, the page's backing: the CPU's from /proc/self/maps (inode, file offset) and the GPU's from BC5's own mapping
#   (userptr, or the imported memfd's inode and offset + the map's BO offset). A mismatch is a unified-memory alias bug.
# The probe job holds only reads of the title's pages and the two spare words; a probe that does not finish in 2 s turns
# the probe off for the run (its buffer could still be read by it later).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("#include <map> // exp 0448 (tag va448s)\n", """#include <map> // exp 0448 (tag va448s)
#include <functional> // exp 0451 (tags gp451, wl451)
#include <unordered_map>
#include <unordered_set>
#include <sys/stat.h>
#include <ctime>
""")

# al451: the imported memfd's inode and offset, for the backing comparison
sub("""    void *cs_lock_p = nullptr; // exp 0439 (tag cs439 ml): the host's mlocked mapping of this import (BC5_0439_MLOCK_IMPORTS)
""", """    void *cs_lock_p = nullptr; // exp 0439 (tag cs439 ml): the host's mlocked mapping of this import (BC5_0439_MLOCK_IMPORTS)
    std::uint64_t gp_ino = 0, gp_off = 0; // exp 0451 (tag al451): the memfd's inode and the import's offset in it
""")
sub("""    b.size = size;
    if (cs439::env().mlock_imports)""", """    b.size = size;
    { // exp 0451 (tag al451)
        struct stat st {};
        if (fstat(memfd, &st) == 0) b.gp_ino = static_cast<std::uint64_t>(st.st_ino);
        b.gp_off = offset;
    }
    if (cs439::env().mlock_imports)""")

CORE = r"""
// exp 0451 (tags gp451, sm451, wl451, al451): u25's catchers, see mkgp451b.py
namespace gp451 {
inline bool env1(const char *n) { const char *e = std::getenv(n); return e != nullptr && e[0] == '1' && e[1] == 0; }
inline bool said(const char *tag, bool v, const char *what) {
    if (v) std::fprintf(stderr, "[bc5] exp 0451 (tag %s): %s\n", tag, what);
    return v;
}
inline bool view_on() {
    static const bool b = said("gp451", env1("BC5_0451_GPU_VIEW"), "BC5_0451_GPU_VIEW=1 (at a stall a BC5 job on a spare compute ring copies the waited label pages through L2 and from memory)");
    return b;
}
inline bool mark_on() {
    static const bool b = said("sm451", env1("BC5_0451_START_MARK"), "BC5_0451_START_MARK=1 (each job's prologue writes its BC5 job id into a per-ring word, at its top and at its end)");
    return b;
}
inline bool ledger_on() {
    static const bool b = said("wl451", env1("BC5_0451_LEDGER"), "BC5_0451_LEDGER=1 (every label write and memory wait of BC5's copy of each job: the last 8 writers of each address)");
    return b;
}
inline bool alias_on() {
    static const bool b = said("al451", env1("BC5_0451_ALIAS"), "BC5_0451_ALIAS=1 (a CPU->GPU->CPU round trip on spare words of a label page at its first use and at a stall, with the CPU's and the GPU's backing of the page)");
    return b;
}
inline bool scan_on() { return view_on() || ledger_on() || alias_on(); }
inline bool any_on() { return scan_on() || mark_on(); }
inline std::uint64_t now_ns() {
    timespec ts {};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return static_cast<std::uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<std::uint64_t>(ts.tv_nsec);
}
inline bool read_safe(std::uint64_t a, void *o, std::size_t n) {
    iovec l {o, n}, r {reinterpret_cast<void *>(a), n};
    return process_vm_readv(getpid(), &l, 1, &r, 1, 0) == static_cast<ssize_t>(n);
}
inline std::uint32_t lo32(std::uint64_t v) { return static_cast<std::uint32_t>(v & 0xffffffffu); }
inline std::uint32_t hi32(std::uint64_t v) { return static_cast<std::uint32_t>(v >> 32); }
inline std::uint64_t a64(std::uint32_t lo, std::uint32_t hi) { return (static_cast<std::uint64_t>(lo) & ~3ull) | (static_cast<std::uint64_t>(hi & 0xffffu) << 32); }
inline std::size_t plen(std::uint32_t h) {
    const std::uint32_t type = h >> 30, c = (h >> 16) & 0x3fffu;
    return (type == 3 || type == 0) && c != 0x3fffu ? c + 2 : 1;
}
constexpr std::uint32_t kPrologue = 0xffffffffu; // the piece number of BC5's prologue

struct W { // one write to an address, as BC5 sent it
    std::uint64_t job = 0, t_ns = 0, value = 0, orig = 0;
    int ring = 0, slot = -1;
    std::uint32_t piece = 0, dw = 0, ctl = 0;
    std::uint8_t op = 0;
    bool changed = false, known = false, inplace = false; // known: the guest's words were compared
};
struct Hist { W w[8]; std::uint32_t n = 0; };
struct Wt { std::uint64_t addr = 0, ref = 0, mask = 0; std::uint32_t fn = 0, piece = 0, dw = 0; bool b64 = false; };
struct Job { std::uint64_t id = 0, seq = 0, t_ns = 0; int ring = 0; bool live = false; std::vector<Wt> waits; };
struct Pend { std::uint64_t id = 0; std::vector<Wt> waits; std::vector<std::pair<std::uint64_t, W>> writes; };
struct Seen { std::uint64_t id = 0, seq = 0; int ring = 0; };
inline std::mutex g_mu;
inline std::unordered_map<std::uint64_t, Hist> g_led;           // under g_mu
inline std::unordered_set<std::uint64_t> g_used;                // 32-byte slots a packet named, under g_mu
inline std::unordered_map<std::uint64_t, std::uint8_t> g_pages; // page -> 1 waited on, 2 written by a RELEASE_MEM, 4 probed
inline std::vector<Job> g_slots;                                // by BC5 slot, under g_mu
inline Seen g_seen[4096];                                       // job id -> ring, seq (by id % 4096), under g_mu
inline std::atomic<std::uint64_t> g_next {1}, g_led_skip {0}, g_jobs {0};
inline thread_local Pend t_pend;

// sm451: the marks page, two words per ring (0 gfx, 1 + n compute n)
constexpr int kMk = 16;
inline amdgpu_bo_handle g_mk_bo = nullptr;
inline amdgpu_va_handle g_mk_vah = nullptr;
inline std::uint64_t g_mk_va = 0;
inline volatile std::uint64_t *g_mk_cpu = nullptr;
inline bool g_mk_failed = false;
inline int mk_index(int ring) { return ring < 0 ? 0 : 1 + ring; }
// true when made just now (the caller's BO list must then be made again); device lock held
inline bool mk_make(amdgpu_device_handle dev) {
    if (g_mk_bo != nullptr || g_mk_failed) return false;
    amdgpu_bo_alloc_request rq {};
    rq.alloc_size = 4096;
    rq.phys_alignment = 4096;
    rq.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
    void *cpu = nullptr;
    amdgpu_bo_handle bo = nullptr;
    if (amdgpu_bo_alloc(dev, &rq, &bo) != 0 || amdgpu_bo_cpu_map(bo, &cpu) != 0 ||
        amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, 4096, 4096, 0, &g_mk_va, &g_mk_vah, 0) != 0 ||
        amdgpu_bo_va_op_raw(dev, bo, 0, 4096, g_mk_va, AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE, AMDGPU_VA_OP_MAP) != 0) {
        g_mk_failed = true;
        std::fprintf(stderr, "[bc5] exp 0451 (tag sm451): the marks page could not be made: no marks\n");
        return false;
    }
    bc5_va439_coalesce_flush();
    std::memset(cpu, 0, 4096);
    g_mk_cpu = static_cast<volatile std::uint64_t *>(cpu);
    g_mk_bo = bo;
    std::fprintf(stderr, "[bc5] exp 0451 (tag sm451): marks page at VA 0x%llx\n", static_cast<unsigned long long>(g_mk_va));
    return true;
}
// PKT3(WRITE_DATA) of a 64-bit id, DST_SEL 5 (memory), WR_CONFIRM (BC5's own job-timestamp COPY_DATA uses the same
// field places; WRITE_DATA_DST_SEL and WRITE_DATA_WR_CONFIRM: Mesa src/amd/common/sid.h 0866ae7)
inline void mk_packet(std::vector<std::uint32_t> &v, std::size_t at, int ring, int which, std::uint64_t id) {
    const std::uint64_t a = g_mk_va + static_cast<std::uint64_t>(mk_index(ring) * 2 + which) * 8u;
    const std::uint32_t p[6] = {0xC0043700u, (5u << 8) | (1u << 20), lo32(a), hi32(a), lo32(id), hi32(id)};
    v.insert(v.begin() + static_cast<std::ptrdiff_t>(at), p, p + 6);
}

// wl451: one piece of BC5's copy (out), beside the guest's words it came from (src; nullptr when the length differs)
inline void scan(const std::uint32_t *out, std::size_t n, const std::uint32_t *src, std::uint64_t job, int ring, int slot, std::uint32_t k, bool inplace) {
    const std::uint64_t t = now_ns();
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = out[i];
        const std::size_t len = plen(h);
        if (i + len > n) break;
        if ((h >> 30) == 3) {
            const std::uint32_t op = (h >> 8) & 0xffu;
            const std::uint32_t *p = out + i;
            W w;
            w.job = job, w.t_ns = t, w.ring = ring, w.slot = slot, w.piece = k, w.dw = static_cast<std::uint32_t>(i), w.op = static_cast<std::uint8_t>(op), w.inplace = inplace;
            std::uint64_t dst = 0;
            std::size_t oa = 0; // the address's dword in the packet
            if ((op == 0x3c && len >= 7) || (op == 0x93 && len >= 9)) { // WAIT_REG_MEM, WAIT_REG_MEM64 (Mesa sid.h PKT3_WAIT_REG_MEM; 0x93 TODO(verify))
                if (((p[1] >> 4) & 1u) != 0) {
                    Wt x;
                    x.addr = a64(p[2], p[3]), x.fn = p[1] & 7u, x.piece = k, x.dw = w.dw, x.b64 = op == 0x93;
                    if (op == 0x3c) x.ref = p[4], x.mask = p[5];
                    else x.ref = p[4] | static_cast<std::uint64_t>(p[5]) << 32, x.mask = p[6] | static_cast<std::uint64_t>(p[7]) << 32;
                    t_pend.waits.push_back(x);
                }
            } else if (op == 0x49 && len >= 7) { // RELEASE_MEM: DATA_SEL 31:29 (1 32-bit, 2 64-bit, 3 timestamp), as policy.cpp rm448 reads it
                const std::uint32_t ds = p[2] >> 29;
                if (ds >= 1 && ds <= 3) dst = a64(p[3], p[4]), oa = 3, w.ctl = p[2], w.value = ds == 1 ? p[5] : p[5] | static_cast<std::uint64_t>(p[6]) << 32;
            } else if (op == 0x37 && (len == 5 || len == 6)) { // WRITE_DATA of one or two dwords, DST_SEL 11:8 (Mesa sid.h)
                const std::uint32_t sel = (p[1] >> 8) & 0xfu;
                if (sel == 1 || sel == 2 || sel == 5) dst = a64(p[2], p[3]), oa = 2, w.ctl = p[1], w.value = len == 6 ? p[4] | static_cast<std::uint64_t>(p[5]) << 32 : p[4];
            } else if (op == 0x40 && len >= 6) { // COPY_DATA to memory or L2 (Mesa sid.h COPY_DATA_DST_SEL)
                const std::uint32_t ds = (p[1] >> 8) & 0xfu;
                if (ds == 1 || ds == 2 || ds == 5) dst = a64(p[4], p[5]), oa = 4, w.ctl = p[1], w.value = (p[1] & 0xfu) == 5 ? p[2] : a64(p[2], p[3]);
            } else if (op == 0x1e && len >= 6) { // ATOMIC_MEM (TODO(verify) its layout: op, address, source data)
                dst = a64(p[2], p[3]), oa = 2, w.ctl = p[1], w.value = p[4] | static_cast<std::uint64_t>(p[5]) << 32;
            }
            if (dst != 0) {
                if (src != nullptr) {
                    w.known = true;
                    w.changed = std::memcmp(p, src + i, len * sizeof(std::uint32_t)) != 0;
                    w.orig = a64(src[i + oa], src[i + oa + 1]);
                }
                t_pend.writes.emplace_back(dst, w);
            }
        }
        i += len;
    }
}

// al451: the first use of a label page, probed on a worker thread
inline std::mutex g_wq_mu;
inline std::condition_variable g_wq_cv;
inline std::deque<std::uint64_t> g_wq;
inline int g_first = 0; // under g_mu
inline void worker();
inline void first_use(std::uint64_t page) {
    static std::once_flag once;
    std::call_once(once, [] { std::thread(worker).detach(); });
    std::lock_guard<std::mutex> lk(g_wq_mu);
    g_wq.push_back(page);
    g_wq_cv.notify_one();
}
// after the kernel call: the job's ledger entries and its waits
inline void commit(int slot, int ring, std::uint64_t seq, bool ok) {
    Pend p;
    std::swap(p, t_pend);
    if (!ok || p.id == 0) return;
    g_jobs++;
    std::vector<std::uint64_t> fresh;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        g_seen[p.id % 4096] = Seen {p.id, seq, ring};
        auto page = [&](std::uint64_t a, std::uint8_t f) {
            auto it = g_pages.find(a & ~0xfffull);
            if (it == g_pages.end()) {
                if (g_pages.size() >= (1u << 16)) return;
                it = g_pages.emplace(a & ~0xfffull, 0).first;
            }
            it->second |= f;
            if (alias_on() && (it->second & 7) == 3 && g_first < 4) it->second |= 4, g_first++, fresh.push_back(it->first);
        };
        for (auto &[a, w] : p.writes) {
            if (g_used.size() < (1u << 20)) g_used.insert(a & ~31ull);
            if (w.op == 0x49) page(a, 2);
            auto it = g_led.find(a);
            if (it == g_led.end()) {
                if (g_led.size() >= (1u << 17)) { g_led_skip++; continue; }
                it = g_led.emplace(a, Hist {}).first;
            }
            Hist &h = it->second;
            w.ring = ring;
            h.w[h.n % 8] = w;
            h.n++;
        }
        for (const Wt &x : p.waits) {
            if (g_used.size() < (1u << 20)) g_used.insert(x.addr & ~31ull);
            page(x.addr, 1);
        }
        if (slot >= 0) {
            if (g_slots.size() <= static_cast<std::size_t>(slot)) g_slots.resize(static_cast<std::size_t>(slot) + 1);
            Job &j = g_slots[static_cast<std::size_t>(slot)];
            j.id = p.id, j.seq = seq, j.ring = ring, j.live = true, j.t_ns = now_ns(), j.waits = std::move(p.waits);
        }
    }
    for (std::uint64_t pg : fresh) first_use(pg);
}
inline void at_finish(std::uint32_t slot, std::uint64_t seq, bool ok) {
    if (!ok || !scan_on()) return;
    std::lock_guard<std::mutex> lk(g_mu);
    if (slot < g_slots.size() && g_slots[slot].live && g_slots[slot].seq == seq) g_slots[slot].live = false, g_slots[slot].waits.clear();
}

// gp451/al451: the probe, made by Device::Impl (it needs the device, its context and its mappings)
struct Req { std::vector<std::uint64_t> pages; std::uint64_t a = 0, b = 0; };
struct Res {
    bool ran = false, done = false, a_set = false;
    int ring = -1;
    double ms = 0;
    std::string err, backing;
    std::vector<char> page_ok;
    std::vector<std::vector<std::uint32_t>> l2, mem; // 1024 dwords a page
    std::uint32_t ma = 0, mb = 0, a_l2 = 0, a_mem = 0, b_cpu = 0;
    std::uint64_t ring_seq = 0;
};
inline std::function<void(const Req &, Res &)> g_probe;
inline std::mutex g_probe_mu;
// the CPU's backing of an address: /proc/self/maps (inode, file offset of the address, path)
inline bool cpu_backing(std::uint64_t a, std::uint64_t &ino, std::uint64_t &off, std::string &path) {
    FILE *f = std::fopen("/proc/self/maps", "r");
    if (f == nullptr) return false;
    char line[1024];
    bool found = false;
    while (std::fgets(line, sizeof line, f) != nullptr) {
        unsigned long long s = 0, e = 0, o = 0, in = 0;
        char perms[8] = "";
        unsigned dmaj = 0, dmin = 0;
        int used = 0;
        if (std::sscanf(line, "%llx-%llx %7s %llx %x:%x %llu %n", &s, &e, perms, &o, &dmaj, &dmin, &in, &used) < 7) continue;
        if (a < s || a >= e) continue;
        ino = in, off = o + (a - s);
        path = std::string(line + used);
        while (!path.empty() && (path.back() == '\n' || path.back() == ' ')) path.pop_back();
        path = std::string(perms) + " " + (path.empty() ? "(anonymous)" : path);
        found = true;
        break;
    }
    std::fclose(f);
    return found;
}
// two spare words of a page: a 32-byte slot no packet named, reading 0 (g_mu held)
inline bool spare(std::uint64_t page, std::uint64_t &a, std::uint64_t &b) {
    for (std::uint64_t off = 4096 - 32;; off -= 32) {
        const std::uint64_t s = page + off;
        std::uint64_t v[4] {};
        if (g_used.count(s) == 0 && read_safe(s, v, sizeof v) && (v[0] | v[1] | v[2] | v[3]) == 0) {
            a = s, b = s + 8;
            return true;
        }
        if (off == 0) return false;
    }
}
inline void alias_line(FILE *f, const char *when, const Req &q, const Res &o) {
    char s[640];
    if (q.a == 0) std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag al451): %s: no spare 32-byte slot in the page: no round trip\n", when);
    else if (!o.a_set) std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag al451): %s: 0x%llx no longer read 0 at the write: no round trip\n", when, static_cast<unsigned long long>(q.a));
    else if (!o.done) std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag al451): %s: round trip on 0x%llx/0x%llx: the probe job did not finish (%s)\n", when, static_cast<unsigned long long>(q.a), static_cast<unsigned long long>(q.b), o.err.c_str());
    else {
        const bool ok = o.a_l2 == o.ma && o.a_mem == o.ma && o.b_cpu == o.mb;
        std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag al451): %s: round trip: the CPU wrote 0x%08x to 0x%llx; the GPU read it through L2 as 0x%08x, from memory as 0x%08x; the GPU wrote 0x%08x to 0x%llx; the CPU read 0x%08x: %s (probe %.2f ms on ring %d, behind BC5's seq %llu there)\n",
                      when, o.ma, static_cast<unsigned long long>(q.a), o.a_l2, o.a_mem, o.mb, static_cast<unsigned long long>(q.b), o.b_cpu,
                      ok ? "ONE PAGE (both ways)" : "MISMATCH: the CPU and the GPU do not see the same words", o.ms, o.ring, static_cast<unsigned long long>(o.ring_seq));
    }
    std::fputs(s, stderr);
    if (f != nullptr) std::fputs(s, f);
}
inline void pages_lines(FILE *f, const char *when, const Req &q, const Res &o) {
    if (!o.backing.empty()) {
        std::fputs(o.backing.c_str(), stderr);
        if (f != nullptr) std::fputs(o.backing.c_str(), f);
    }
    if (!o.done) return;
    for (std::size_t i = 0; i < q.pages.size() && i < o.l2.size(); ++i) {
        if (o.page_ok.size() <= i || !o.page_ok[i]) continue;
        std::uint32_t cpu[1024] {};
        const bool rd = read_safe(q.pages[i], cpu, sizeof cpu);
        std::size_t d_l2 = 0, d_mem = 0, d_lm = 0, nz_c = 0, nz_l = 0, nz_m = 0;
        for (std::size_t w = 0; w < 1024; ++w) {
            d_l2 += rd && cpu[w] != o.l2[i][w];
            d_mem += rd && cpu[w] != o.mem[i][w];
            d_lm += o.l2[i][w] != o.mem[i][w];
            nz_c += cpu[w] != 0, nz_l += o.l2[i][w] != 0, nz_m += o.mem[i][w] != 0;
        }
        std::fprintf(stderr, "[bc5] exp 0451 (tag gp451): %s: page 0x%llx: nonzero words CPU %zu%s, GPU L2 %zu, GPU memory %zu; words the GPU's L2 view and the CPU's differ on %zu, memory and CPU %zu, L2 and memory %zu\n",
                     when, static_cast<unsigned long long>(q.pages[i]), nz_c, rd ? "" : " (unreadable)", nz_l, nz_m, d_l2, d_mem, d_lm);
        if (f == nullptr) continue;
        std::fprintf(f, "page 0x%llx (%s): offset cpu l2 mem, the words where any view differs\n", static_cast<unsigned long long>(q.pages[i]), when);
        for (std::size_t w = 0; w < 1024; ++w)
            if (!rd || cpu[w] != o.l2[i][w] || cpu[w] != o.mem[i][w])
                std::fprintf(f, "  +0x%03zx %08x %08x %08x\n", w * 4, cpu[w], o.l2[i][w], o.mem[i][w]);
    }
}
inline void worker() {
    pthread_setname_np(pthread_self(), "bc5-gp451");
    for (;;) {
        std::uint64_t pg = 0;
        {
            std::unique_lock<std::mutex> lk(g_wq_mu);
            g_wq_cv.wait(lk, [] { return !g_wq.empty(); });
            pg = g_wq.front();
            g_wq.pop_front();
        }
        Req q;
        q.pages.push_back(pg);
        {
            std::lock_guard<std::mutex> lk(g_mu);
            if (!spare(pg, q.a, q.b)) q.a = q.b = 0;
        }
        Res o;
        if (!g_probe) continue;
        g_probe(q, o);
        char when[96];
        std::snprintf(when, sizeof when, "first use of label page 0x%llx", static_cast<unsigned long long>(pg));
        pages_lines(nullptr, when, q, o);
        alias_line(nullptr, when, q, o);
        std::fflush(stderr);
    }
}
inline bool met(const Wt &x, std::uint64_t v) { // WAIT_REG_MEM functions: 3 ==, 4 !=, 5 >= (Mesa sid.h); 1 <, 2 <=, 6 > TODO(verify)
    const std::uint64_t m = (x.b64 ? v : v & 0xffffffffull) & x.mask, r = x.ref;
    switch (x.fn) {
    case 0: return true;
    case 1: return m < r;
    case 2: return m <= r;
    case 3: return m == r;
    case 4: return m != r;
    case 5: return m >= r;
    case 6: return m > r;
    default: return false;
    }
}
inline const char *opname(std::uint8_t op) {
    switch (op) {
    case 0x49: return "RELEASE_MEM";
    case 0x37: return "WRITE_DATA";
    case 0x40: return "COPY_DATA";
    case 0x1e: return "ATOMIC_MEM";
    default: return "?";
    }
}
inline void ledger_lines(FILE *f, std::uint64_t a, std::size_t budget_lines) { // g_mu held
    auto it = g_led.find(a);
    const std::uint64_t now = now_ns();
    if (it == g_led.end()) {
        std::fprintf(f, "    writers of 0x%llx: none in any job BC5 sent since the start (the ledger holds %zu addresses, %llu skipped when full)\n",
                     static_cast<unsigned long long>(a), g_led.size(), static_cast<unsigned long long>(g_led_skip.load()));
        return;
    }
    const Hist &h = it->second;
    std::fprintf(f, "    writers of 0x%llx: %u writes seen, the last %u:\n", static_cast<unsigned long long>(a), h.n, std::min<std::uint32_t>(h.n, 8));
    const std::uint32_t k0 = h.n > 8 ? h.n - 8 : 0;
    std::size_t lines = 0;
    for (std::uint32_t k = h.n; k-- > k0 && lines < budget_lines; ++lines) {
        const W &w = h.w[k % 8];
        const Seen &s = g_seen[w.job % 4096];
        char piece[24];
        if (w.piece == kPrologue) std::snprintf(piece, sizeof piece, "prologue");
        else std::snprintf(piece, sizeof piece, "piece %u", w.piece);
        std::fprintf(f, "      job #%llu ring %d seq %llu slot %d %s +%u: %s ctl 0x%08x value 0x%llx, %s; %.1f ms ago\n", static_cast<unsigned long long>(w.job), w.ring,
                     static_cast<unsigned long long>(s.id == w.job ? s.seq : 0), w.slot, piece, w.dw, opname(w.op), w.ctl, static_cast<unsigned long long>(w.value),
                     !w.known ? "the guest's words not compared (grown or the root's length changed)"
                     : w.changed ? (w.orig == a ? "changed by the filter, same destination" : "changed by the filter, the guest's destination differs")
                                 : (w.inplace ? "as the guest's (run in place)" : "as the guest's"),
                     static_cast<double>(now - w.t_ns) / 1e6);
        if (w.known && w.changed && w.orig != a) std::fprintf(f, "        the guest's destination: 0x%llx\n", static_cast<unsigned long long>(w.orig));
    }
}
inline void stall() {
    if (!any_on()) return;
    static std::atomic<int> n_st {0};
    const int k = ++n_st;
    if (k > 4) {
        std::fprintf(stderr, "[bc5] exp 0451 (tag gp451): stall #%d: past the budget of 4\n", k);
        return;
    }
    FILE *f = nullptr;
    char path[256] = "";
    if (const char *home = std::getenv("HOME"); home != nullptr) {
        const std::time_t tt = std::time(nullptr);
        std::tm tmv {};
        localtime_r(&tt, &tmv);
        std::snprintf(path, sizeof path, "%s/bc5-data/captures/faults/gp451-%04d%02d%02d-%02d%02d%02d-%d-%d.txt", home, tmv.tm_year + 1900, tmv.tm_mon + 1, tmv.tm_mday,
                      tmv.tm_hour, tmv.tm_min, tmv.tm_sec, static_cast<int>(getpid()), k);
        f = std::fopen(path, "w");
    }
    std::vector<Job> live;
    {
        std::lock_guard<std::mutex> lk(g_mu);
        for (const Job &j : g_slots)
            if (j.live) live.push_back(j);
    }
    std::sort(live.begin(), live.end(), [](const Job &x, const Job &y) { return x.ring != y.ring ? x.ring < y.ring : x.id < y.id; });
    std::fprintf(stderr, "[bc5] exp 0451 (tag gp451): stall #%d: %zu jobs in flight (by BC5's record); the full lists in %s\n", k, live.size(), f != nullptr ? path : "(no file)");
    // sm451: what each ring began
    if (mark_on() && g_mk_cpu != nullptr) {
        for (int r = -1; r < kMk - 1; ++r) {
            const std::uint64_t top = g_mk_cpu[mk_index(r) * 2], end = g_mk_cpu[mk_index(r) * 2 + 1];
            std::size_t fl = 0, not_begun = 0;
            std::uint64_t first_not = 0;
            for (const Job &j : live)
                if (j.ring == r) {
                    fl++;
                    if (j.id > top) { not_begun++; if (first_not == 0) first_not = j.id; }
                }
            if (top == 0 && fl == 0) continue;
            std::uint64_t seq_top = 0, seq_end = 0;
            {
                std::lock_guard<std::mutex> lk(g_mu);
                if (g_seen[top % 4096].id == top) seq_top = g_seen[top % 4096].seq;
                if (g_seen[end % 4096].id == end) seq_end = g_seen[end % 4096].seq;
            }
            char s[400];
            std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag sm451): stall #%d: ring %d%s: the last job whose prologue began #%llu (seq %llu), ended #%llu (seq %llu); %zu jobs in flight, %zu not begun (the first #%llu)\n",
                          k, r, r < 0 ? " (gfx)" : "", static_cast<unsigned long long>(top), static_cast<unsigned long long>(seq_top), static_cast<unsigned long long>(end),
                          static_cast<unsigned long long>(seq_end), fl, not_begun, static_cast<unsigned long long>(first_not));
            std::fputs(s, stderr);
            if (f != nullptr) std::fputs(s, f);
        }
    }
    if (!scan_on()) {
        if (f != nullptr) std::fclose(f);
        std::fflush(stderr);
        return;
    }
    // the pages to probe: each job's first wait the CPU leaves unmet first, then the rest
    std::vector<std::size_t> first_cpu(live.size(), ~std::size_t {0});
    Req q;
    auto add_page = [&](std::uint64_t a) {
        const std::uint64_t pg = a & ~0xfffull;
        if (std::find(q.pages.begin(), q.pages.end(), pg) == q.pages.end() && q.pages.size() < 8) q.pages.push_back(pg);
    };
    for (std::size_t j = 0; j < live.size(); ++j)
        for (std::size_t i = 0; i < live[j].waits.size(); ++i) {
            std::uint64_t v = 0;
            if (read_safe(live[j].waits[i].addr, &v, live[j].waits[i].b64 ? 8 : 4) && met(live[j].waits[i], v)) continue;
            first_cpu[j] = i;
            add_page(live[j].waits[i].addr);
            break;
        }
    for (const Job &j : live)
        for (const Wt &x : j.waits) add_page(x.addr);
    if (alias_on() && !q.pages.empty()) {
        std::lock_guard<std::mutex> lk(g_mu);
        for (std::uint64_t pg : q.pages) {
            auto it = g_pages.find(pg);
            if (it != g_pages.end() && (it->second & 3) == 3 && spare(pg, q.a, q.b)) break;
            q.a = q.b = 0;
        }
    }
    Res o;
    if ((view_on() || alias_on()) && g_probe && !q.pages.empty()) g_probe(q, o);
    char when[32];
    std::snprintf(when, sizeof when, "stall #%d", k);
    pages_lines(f, when, q, o);
    if (alias_on()) alias_line(f, when, q, o);
    if (!view_on() && !ledger_on()) {
        if (f != nullptr) std::fclose(f);
        std::fflush(stderr);
        return;
    }
    // each wait under the three views
    auto gpu_v = [&](const Wt &x, bool l2, std::uint64_t &v) {
        if (!o.done) return false;
        for (std::size_t i = 0; i < q.pages.size(); ++i) {
            if (q.pages[i] != (x.addr & ~0xfffull) || o.page_ok.size() <= i || !o.page_ok[i]) continue;
            const std::size_t w = (x.addr & 0xfffu) / 4;
            const auto &pg = l2 ? o.l2[i] : o.mem[i];
            v = pg[w];
            if (x.b64 && w + 1 < 1024) v |= static_cast<std::uint64_t>(pg[w + 1]) << 32;
            return true;
        }
        return false;
    };
    std::vector<std::uint64_t> labels;
    for (std::size_t j = 0; j < live.size(); ++j) {
        const Job &jb = live[j];
        std::size_t fc = ~std::size_t {0}, fl = ~std::size_t {0}, fm = ~std::size_t {0};
        if (f != nullptr) std::fprintf(f, "job #%llu ring %d seq %llu: %zu memory waits (index piece+dw addr fn ref mask: cpu l2 mem)\n", static_cast<unsigned long long>(jb.id), jb.ring,
                                       static_cast<unsigned long long>(jb.seq), jb.waits.size());
        for (std::size_t i = 0; i < jb.waits.size(); ++i) {
            const Wt &x = jb.waits[i];
            std::uint64_t c = 0, l = 0, m = 0;
            const bool hc = read_safe(x.addr, &c, x.b64 ? 8 : 4), hl = gpu_v(x, true, l), hm = gpu_v(x, false, m);
            const bool mc = hc && met(x, c), ml = hl && met(x, l), mm = hm && met(x, m);
            if (!mc && fc == ~std::size_t {0}) fc = i;
            if (hl && !ml && fl == ~std::size_t {0}) fl = i;
            if (hm && !mm && fm == ~std::size_t {0}) fm = i;
            if (f != nullptr) {
                char sl[40] = "?", sm[40] = "?";
                if (hl) std::snprintf(sl, sizeof sl, "%llx%s", static_cast<unsigned long long>(l), ml ? "+" : "-");
                if (hm) std::snprintf(sm, sizeof sm, "%llx%s", static_cast<unsigned long long>(m), mm ? "+" : "-");
                std::fprintf(f, "  #%zu %s%u+%u 0x%llx fn %u ref 0x%llx mask 0x%llx: %llx%s %s %s\n", i, x.piece == kPrologue ? "P" : "", x.piece == kPrologue ? 0u : x.piece, x.dw,
                             static_cast<unsigned long long>(x.addr), x.fn, static_cast<unsigned long long>(x.ref), static_cast<unsigned long long>(x.mask), static_cast<unsigned long long>(c),
                             hc ? (mc ? "+" : "-") : "?", sl, sm);
            }
        }
        auto one = [&](const char *view, std::size_t i) -> std::string {
            if (i == ~std::size_t {0}) return std::string(view) + " none";
            const Wt &x = jb.waits[i];
            std::uint64_t c = 0, l = 0, m = 0;
            read_safe(x.addr, &c, x.b64 ? 8 : 4);
            const bool hl = gpu_v(x, true, l), hm = gpu_v(x, false, m);
            char s[320];
            std::snprintf(s, sizeof s, "%s #%zu (%s%u +%u) 0x%llx fn %u ref 0x%llx: CPU 0x%llx, GPU L2 %s0x%llx, GPU memory %s0x%llx", view, i, x.piece == kPrologue ? "prologue" : "piece ",
                          x.piece == kPrologue ? 0u : x.piece, x.dw, static_cast<unsigned long long>(x.addr), x.fn, static_cast<unsigned long long>(x.ref), static_cast<unsigned long long>(c),
                          hl ? "" : "(not read) ", static_cast<unsigned long long>(l), hm ? "" : "(not read) ", static_cast<unsigned long long>(m));
            if (std::find(labels.begin(), labels.end(), x.addr) == labels.end()) labels.push_back(x.addr);
            return s;
        };
        const std::string a = one("CPU view", fc), b = one("GPU L2 view", fl), c = one("GPU memory view", fm);
        std::fprintf(stderr, "[bc5] exp 0451 (tag gp451): stall #%d: job #%llu ring %d seq %llu, %zu memory waits; the first unmet: %s; %s; %s\n", k, static_cast<unsigned long long>(jb.id), jb.ring,
                     static_cast<unsigned long long>(jb.seq), jb.waits.size(), a.c_str(), b.c_str(), c.c_str());
    }
    if (ledger_on()) {
        std::lock_guard<std::mutex> lk(g_mu);
        std::fprintf(stderr, "[bc5] exp 0451 (tag wl451): stall #%d: the writers of the %zu labels the jobs stand on (%llu jobs scanned):\n", k, labels.size(), static_cast<unsigned long long>(g_jobs.load()));
        for (std::size_t i = 0; i < labels.size() && i < 16; ++i) ledger_lines(stderr, labels[i], 8);
        if (f != nullptr) {
            std::vector<std::uint64_t> all;
            for (const Job &j : live)
                for (const Wt &x : j.waits)
                    if (std::find(all.begin(), all.end(), x.addr) == all.end()) all.push_back(x.addr);
            std::fprintf(f, "writers of every waited label (%zu):\n", all.size());
            for (std::uint64_t a : all) ledger_lines(f, a, 8);
        }
    }
    if (f != nullptr) std::fclose(f);
    std::fflush(stderr);
}
} // namespace gp451
"""
sub("constexpr std::uint32_t kPfpSyncMe = 0xC0004200u;\n", "constexpr std::uint32_t kPfpSyncMe = 0xC0004200u;\n" + CORE)

# gp451/al451: the probe job, a member of Device::Impl
PROBE = r"""    // exp 0451 (tags gp451, al451): the probe job of mkgp451b.py, on a compute ring BC5 does not use
    amdgpu_bo_handle gp_bo = nullptr;
    amdgpu_va_handle gp_vah = nullptr;
    std::uint64_t gp_va = 0;
    std::uint32_t *gp_cpu = nullptr;
    int gp_ring = -1;
    bool gp_failed = false;
    std::uint32_t gp_n = 0;
    static constexpr std::size_t kGpBytes = 512u << 10, kGpRb = 256u << 10, kGpAl = 448u << 10, kGpPages = 8;
    void gp451_probe(const gp451::Req &q, gp451::Res &o) {
        std::lock_guard<std::mutex> pl(gp451::g_probe_mu);
        if (gp_bo == nullptr && !gp_failed) {
            drm_amdgpu_info_hw_ip hi {};
            std::uint32_t avail = 0;
            if (amdgpu_query_hw_ip_info(dev, AMDGPU_HW_IP_COMPUTE, 0, &hi) == 0) avail = hi.available_rings;
            // u25a-void2: the context takes compute indices 0..kComputeRings-1 only (8, 9 and 10 of available_rings 0x7ff gave
            // -EINVAL; amdgpu_ctx.c's per-context entity count, TODO(verify) the line), so the probe shares an index with
            // BC5: the highest one BC5 has not submitted to, else the last (chosen at each probe, below)
            {
                amdgpu_bo_alloc_request rq {};
                rq.alloc_size = kGpBytes;
                rq.phys_alignment = 4096;
                rq.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
                void *cpu = nullptr;
                if (amdgpu_bo_alloc(dev, &rq, &gp_bo) != 0 || amdgpu_bo_cpu_map(gp_bo, &cpu) != 0 ||
                    amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, kGpBytes, 4096, 0, &gp_va, &gp_vah, 0) != 0 ||
                    amdgpu_bo_va_op_raw(dev, gp_bo, 0, kGpBytes, gp_va, AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE, AMDGPU_VA_OP_MAP) != 0) {
                    gp_failed = true;
                    std::fprintf(stderr, "[bc5] exp 0451 (tag gp451): the probe's buffer could not be made: no probe\n");
                } else {
                    bc5_va439_coalesce_flush();
                    gp_cpu = static_cast<std::uint32_t *>(cpu);
                    std::fprintf(stderr, "[bc5] exp 0451 (tag gp451): the probe's buffer at VA 0x%llx (the kernel offers compute rings 0x%x)\n", static_cast<unsigned long long>(gp_va), avail);
                }
            }
        }
        if (gp_failed) {
            o.err = "no probe ring or buffer";
            return;
        }
        if (const char *e = std::getenv("BC5_0451_GP_RING"); e != nullptr && e[0] != 0) gp_ring = std::atoi(e);
        else {
            gp_ring = kComputeRings - 1;
            for (int k = kComputeRings - 1; k >= 0; --k)
                if (last_seq_comp[k].load() == 0) { gp_ring = k; break; }
        }
        if (gp_ring < 0 || gp_ring >= kComputeRings) {
            o.err = "probe ring " + std::to_string(gp_ring) + " outside 0.." + std::to_string(kComputeRings - 1);
            return;
        }
        o.ring = gp_ring;
        o.ring_seq = last_seq_comp[gp_ring].load(); // BC5's last job on that index: the probe runs after it (one entity)
        const std::size_t np = std::min(q.pages.size(), kGpPages);
        o.page_ok.assign(np, 0);
        std::vector<amdgpu_bo_handle> bos {gp_bo};
        char s[512];
        {
            std::unique_lock<std::mutex> lk(mutex, std::defer_lock);
            for (int t = 0; t < 2000 && !lk.try_lock(); ++t) std::this_thread::sleep_for(std::chrono::milliseconds(1));
            if (!lk.owns_lock()) {
                o.err = "the device lock was held for 2 s";
                return;
            }
            for (std::size_t i = 0; i < np; ++i) {
                const std::uint64_t pg = q.pages[i];
                std::uint64_t c_ino = 0, c_off = 0;
                std::string c_path;
                const bool c_ok = gp451::cpu_backing(pg, c_ino, c_off, c_path);
                bool found = false;
                for (const auto &u : userptrs)
                    if (pg >= u.va && pg < u.va + u.size) {
                        if (std::find(bos.begin(), bos.end(), u.bo) == bos.end()) bos.push_back(u.bo);
                        std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag al451): page 0x%llx: GPU: a userptr BO over the CPU's own pages (0x%llx+0x%llx); CPU: %s inode %llu offset 0x%llx\n",
                                      static_cast<unsigned long long>(pg), static_cast<unsigned long long>(u.va), static_cast<unsigned long long>(u.size), c_ok ? c_path.c_str() : "(not in /proc/self/maps)",
                                      static_cast<unsigned long long>(c_ino), static_cast<unsigned long long>(c_off));
                        found = true;
                        break;
                    }
                if (!found)
                    for (const auto &m : shared_maps)
                        if (pg >= m.va && pg < m.va + m.size) {
                            const SharedBo *b = shared_bo_locked(m.id);
                            const std::uint64_t g_ino = b != nullptr ? b->gp_ino : 0, g_off = (b != nullptr ? b->gp_off : 0) + m.bo_offset + (pg - m.va);
                            if (std::find(bos.begin(), bos.end(), m.bo) == bos.end()) bos.push_back(m.bo);
                            std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag al451): page 0x%llx: GPU: imported memfd inode %llu offset 0x%llx (map 0x%llx+0x%llx at BO offset 0x%llx%s); CPU: %s inode %llu offset 0x%llx: %s\n",
                                          static_cast<unsigned long long>(pg), static_cast<unsigned long long>(g_ino), static_cast<unsigned long long>(g_off), static_cast<unsigned long long>(m.va),
                                          static_cast<unsigned long long>(m.size), static_cast<unsigned long long>(m.bo_offset), m.readonly ? ", read-only" : "",
                                          c_ok ? c_path.c_str() : "(not in /proc/self/maps)", static_cast<unsigned long long>(c_ino), static_cast<unsigned long long>(c_off),
                                          c_ok && c_ino == g_ino && c_off == g_off ? "the same backing" : "BACKING MISMATCH (an alias)");
                            found = true;
                            break;
                        }
                if (!found)
                    std::snprintf(s, sizeof s, "[bc5] exp 0451 (tag al451): page 0x%llx: no BC5 mapping holds it (not probed); CPU: %s\n", static_cast<unsigned long long>(pg),
                                  c_ok ? c_path.c_str() : "(not in /proc/self/maps)");
                o.backing += s;
                o.page_ok[i] = found ? 1 : 0;
            }
        }
        // the job: the round trip first, then each page twice (COPY_DATA: Mesa sid.h 0866ae7; BC5's job-timestamp packet has the same field places)
        std::uint32_t *ib = gp_cpu, *rb = gp_cpu + kGpRb / 4, *al = gp_cpu + kGpAl / 4;
        std::size_t n = 0;
        auto copy = [&](std::uint32_t src_sel, std::uint64_t from, std::uint64_t to, bool b64) {
            const std::uint32_t p[6] = {0xC0044000u, src_sel | (5u << 8) | (b64 ? 1u << 16 : 0u) | (1u << 20), gp451::lo32(from), gp451::hi32(from), gp451::lo32(to), gp451::hi32(to)};
            for (std::uint32_t x : p) ib[n++] = x;
        };
        for (std::size_t i = 0; i < np * 2 * 1024; ++i) rb[i] = 0x5a5a5a5au;
        al[0] = al[1] = 0x5a5a5a5au;
        gp_n++;
        if (q.a != 0 && q.b != 0 && gp451::alias_on()) {
            const auto ok_page = [&](std::uint64_t a) {
                for (std::size_t i = 0; i < np; ++i)
                    if (q.pages[i] == (a & ~0xfffull)) return o.page_ok[i] != 0;
                return false;
            };
            o.ma = 0xA1A50000u | (gp_n & 0xffffu), o.mb = 0xB1B50000u | (gp_n & 0xffffu);
            std::uint32_t z = 0;
            if (ok_page(q.a) && __atomic_load_n(reinterpret_cast<std::uint32_t *>(q.b), __ATOMIC_SEQ_CST) == 0 &&
                __atomic_compare_exchange_n(reinterpret_cast<std::uint32_t *>(q.a), &z, o.ma, false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST)) {
                o.a_set = true;
                copy(2u, q.a, gp_va + kGpAl, false);
                copy(1u, q.a, gp_va + kGpAl + 4, false);
                const std::uint32_t wd[5] = {0xC0033700u, (5u << 8) | (1u << 20), gp451::lo32(q.b), gp451::hi32(q.b), o.mb}; // WRITE_DATA, DST_SEL 5, WR_CONFIRM
                for (std::uint32_t x : wd) ib[n++] = x;
            }
        }
        for (std::size_t i = 0; i < np; ++i) {
            if (!o.page_ok[i]) continue;
            for (std::uint32_t v = 0; v < 2; ++v)
                for (std::uint64_t w = 0; w < 512; ++w) copy(v == 0 ? 2u : 1u, q.pages[i] + w * 8, gp_va + kGpRb + (i * 2 + v) * 4096 + w * 8, true);
        }
        const auto undo_a = [&]() {
            std::uint32_t x = o.ma;
            if (o.a_set) __atomic_compare_exchange_n(reinterpret_cast<std::uint32_t *>(q.a), &x, 0u, false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST);
        };
        if (n == 0) {
            o.err = "nothing to probe";
            return;
        }
        while ((n & 7u) != 0) ib[n++] = policy::kNop;
        amdgpu_bo_list_handle list = nullptr;
        int rc = amdgpu_bo_list_create(dev, static_cast<std::uint32_t>(bos.size()), bos.data(), nullptr, &list);
        if (rc != 0) {
            o.err = "bo list " + std::to_string(rc);
            undo_a();
            return;
        }
        amdgpu_cs_ib_info ibi {};
        ibi.ib_mc_address = gp_va;
        ibi.size = static_cast<std::uint32_t>(n);
        amdgpu_cs_request req {};
        req.ip_type = AMDGPU_HW_IP_COMPUTE;
        req.ring = static_cast<std::uint32_t>(gp_ring);
        req.resources = list;
        req.number_of_ibs = 1;
        req.ibs = &ibi;
        const std::uint64_t t0 = gp451::now_ns();
        rc = amdgpu_cs_submit(ctx, 0, &req, 1);
        amdgpu_bo_list_destroy(list);
        if (rc != 0) {
            o.err = "cs submit " + std::to_string(rc);
            undo_a();
            return;
        }
        o.ran = true;
        amdgpu_cs_fence fc {};
        fc.context = ctx;
        fc.ip_type = AMDGPU_HW_IP_COMPUTE;
        fc.ring = static_cast<std::uint32_t>(gp_ring);
        fc.fence = req.seq_no;
        std::uint32_t expired = 0;
        rc = amdgpu_cs_query_fence_status(&fc, 2'000'000'000ull, 0, &expired);
        o.ms = static_cast<double>(gp451::now_ns() - t0) / 1e6;
        if (rc != 0 || expired == 0) {
            o.err = "not finished in 2 s (rc " + std::to_string(rc) + "): held by the kernel's scheduler, or stuck; the probe is off from now";
            gp_failed = true;
            undo_a();
            return;
        }
        o.done = true;
        o.l2.assign(np, std::vector<std::uint32_t>(1024));
        o.mem.assign(np, std::vector<std::uint32_t>(1024));
        for (std::size_t i = 0; i < np; ++i) {
            std::memcpy(o.l2[i].data(), rb + i * 2 * 1024, 4096);
            std::memcpy(o.mem[i].data(), rb + (i * 2 + 1) * 1024, 4096);
        }
        if (o.a_set) {
            o.a_l2 = al[0], o.a_mem = al[1];
            o.b_cpu = __atomic_load_n(reinterpret_cast<std::uint32_t *>(q.b), __ATOMIC_SEQ_CST);
            if (o.b_cpu != o.mb) {
                std::this_thread::sleep_for(std::chrono::milliseconds(50));
                o.b_cpu = __atomic_load_n(reinterpret_cast<std::uint32_t *>(q.b), __ATOMIC_SEQ_CST);
            }
            undo_a();
            std::uint32_t x = o.mb;
            __atomic_compare_exchange_n(reinterpret_cast<std::uint32_t *>(q.b), &x, 0u, false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST);
        }
    }
"""
sub("    bool vd439_any_busy() const { // tag va439s: any ring, whatever the mode\n", PROBE + "    bool vd439_any_busy() const { // tag va439s: any ring, whatever the mode\n")

# sm451: the marks in the prologue; the probe hook registered; the job id
sub("""    std::vector<std::uint32_t> pro_v = opt.prologue;
""", """    std::vector<std::uint32_t> pro_v = opt.prologue;
    const std::uint64_t gp_id = gp451::any_on() ? gp451::g_next++ : 0; // exp 0451 (tags sm451, wl451): BC5's job id
    if (gp_id != 0) {
        gp451::t_pend = gp451::Pend {};
        gp451::t_pend.id = gp_id;
        if (gp451::view_on() || gp451::alias_on()) {
            static std::once_flag gp_once;
            Impl *im = impl_.get();
            std::call_once(gp_once, [im] { gp451::g_probe = [im](const gp451::Req &q, gp451::Res &o) { im->gp451_probe(q, o); }; });
        }
        if (gp451::mark_on()) {
            if (gp451::mk_make(impl_->dev)) impl_->list_gen++; // the BO list must name it
            if (gp451::g_mk_bo != nullptr) {
                gp451::mk_packet(pro_v, 0, ring, 0, gp_id);
                gp451::mk_packet(pro_v, pro_v.size(), ring, 1, gp_id);
            }
        }
    }
""")
sub("""    if (g_sc439.bo != nullptr) bos.push_back(g_sc439.bo); // exp 0439 (tag sr439c): the pass census's arena
""", """    if (g_sc439.bo != nullptr) bos.push_back(g_sc439.bo); // exp 0439 (tag sr439c): the pass census's arena
    if (gp451::g_mk_bo != nullptr) bos.push_back(gp451::g_mk_bo); // exp 0451 (tag sm451): the marks page
""")
# wl451: the scan of BC5's copy, before the lock may be let go (the image is the device's)
sub("""    std::vector<std::pair<std::uint64_t, std::uint64_t>> snap_mine; // exp 0436: this job's DMA snapshot spans
""", """    if (gp_id != 0 && gp451::scan_on()) { // exp 0451 (tag wl451): this job's label writes and memory waits, from BC5's copy
        gp451::scan(dst, pro, nullptr, gp_id, ring, cur, gp451::kPrologue, false);
        for (std::size_t k = 0; k < pieces.size(); ++k) {
            const Piece &pc = pieces[k];
            const std::size_t n = k == 0 ? main_n : (pc.out_n != 0 ? pc.out_n : pc.n);
            const bool same = k == 0 ? main_n == pc.n : pc.out_n == 0;
            gp451::scan(dst + pc.off, n, same ? pc.src : nullptr, gp_id, ring, cur, static_cast<std::uint32_t>(k), k < inplace.size() && inplace[k] != 0);
        }
    }
    std::vector<std::pair<std::uint64_t, std::uint64_t>> snap_mine; // exp 0436: this job's DMA snapshot spans
""")
sub("""    r.seq_no = req.seq_no;
    if (!rc451::t_job.empty()) { // exp 0451 (tag rc451)""", """    r.seq_no = req.seq_no;
    if (gp_id != 0) gp451::commit(cur, ring, req.seq_no, r.rc == 0); // exp 0451 (tag wl451)
    if (!rc451::t_job.empty()) { // exp 0451 (tag rc451)""")
sub("""    rc451::at_finish(slot, seq_no, r.ok); // exp 0451 (tag rc451)
""", """    rc451::at_finish(slot, seq_no, r.ok); // exp 0451 (tag rc451)
    gp451::at_finish(slot, seq_no, r.ok); // exp 0451 (tag wl451)
""")
sub("""extern "C" void bc5_pi451_stall() { bc5::direct::pi451::stall_all(); }
""", """extern "C" void bc5_pi451_stall() { bc5::direct::pi451::stall_all(); }
// exp 0451 (tags gp451, sm451, wl451, al451): sw451's stall, u25 (see mkgp451b.py)
extern "C" void bc5_gp451_stall() { bc5::direct::gp451::stall(); }
""")
open(out, "wb").write(t.encode("utf-8"))
print("gp451: start marks, writer ledger, GPU-view probe, alias round trip")
