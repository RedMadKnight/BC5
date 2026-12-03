#!/usr/bin/env python3
# bake 0448f kitRo, the backend part (tag rp448): D1 stage 1, the submitted root's guest segment fetched in place.
# On kitRn's backend (be-changed/src/direct.cpp 344d2b50, be-changed/include/bc5/direct.hpp 296772c3).
# The host tells the backend, per submission (a thread-local list set just before Device::submit on the same thread),
# where the guest's own dwords sit in the buffer it hands over: {guest source, offset in the buffer, dwords}. When the
# job holds exactly one such segment and, after every filter and backend change and the re-pointing of its IB packets,
# its bytes in the root copy equal the guest's bytes; the GPU has it mapped; it fits the kernel's IB size; no COND_EXEC
# in it reaches past its end; the root was not grown and the job needs no exp 0349 cut: the job goes to the kernel as
# three IBs (libdrm's limit is 4): [scratch: prologue + the buffer before the segment, e.g. the acb's CS prefix]
# [guest: the segment at its own VA] [scratch: the buffer after it + the epilogue]. The CP then reads the guest's
# dwords from guest memory when it gets there, as the console's CP does. The scratch copy is still written (nothing
# points at it); the executed offsets, and so the host's bookkeeping, are the same as for the copy.
# Word BC5_0448_ROOT_INPLACE (std::getenv): on unless "0"; "32" also requires 32-byte aligned IB starts (the CP's fetch
# chunk, exp 0349's cut rule) for the guest segment and the IB after it. One line at powers of two: jobs with a guest
# segment, in place, and why not (bytes changed, more than one segment, not mapped, too long, cond_exec past its end,
# root grown or cut, alignment).
#   mkbe448o.py <kitRn be-changed dir> <out dir>
import hashlib, os, sys

S, O = sys.argv[1], sys.argv[2]


def load(rel, want):
    raw = open(os.path.join(S, rel), 'rb').read()
    assert hashlib.md5(raw).hexdigest()[:8] == want, (rel, 'not ' + want)
    return raw.decode('utf-8')


def save(rel, s):
    p = os.path.join(O, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    out = s.encode('utf-8')
    open(p, 'wb').write(out)
    print(p, hashlib.md5(out).hexdigest()[:8])


def rep(s, a, b, count=1):
    assert s.count(a) == count, (a[:80], s.count(a))
    return s.replace(a, b)


h = load('include/bc5/direct.hpp', '296772c3')
h = rep(h, '''void set_xq448_wait_ahead(std::function<bool(const std::uint32_t *, bool, int)> f);
''', '''void set_xq448_wait_ahead(std::function<bool(const std::uint32_t *, bool, int)> f);
// exp 0448 (tag rp448): where the guest's own dwords sit in the buffer the next Device::submit on this thread gets
// ({the guest source, its offset in that buffer, its dwords}); consumed (and cleared) by that submit. See mkbe448o.py.
struct GuestSeg {
    const std::uint32_t *src = nullptr;
    std::uint32_t off = 0, n = 0;
};
void set_next_submit_segments(std::vector<GuestSeg> segs);
''')
save('include/bc5/direct.hpp', h)

d = load('src/direct.cpp', '344d2b50')
d = rep(d, '''void set_xq448_wait_ahead(std::function<bool(const std::uint32_t *, bool, int)> f) { xq448_wait_ahead() = std::move(f); }
''', '''void set_xq448_wait_ahead(std::function<bool(const std::uint32_t *, bool, int)> f) { xq448_wait_ahead() = std::move(f); }
namespace { thread_local std::vector<GuestSeg> t_rp448_segs; } // exp 0448 (tag rp448)
void set_next_submit_segments(std::vector<GuestSeg> segs) { t_rp448_segs = std::move(segs); }
''')
d = rep(d, '''                                 const std::function<void()> *before_call) {
    SubmitResult r;
''', '''                                 const std::function<void()> *before_call) {
    SubmitResult r;
    std::vector<GuestSeg> rp_segs; // exp 0448 (tag rp448): this submission's guest segments, taken from the thread
    rp_segs.swap(t_rp448_segs);
''')
d = rep(d, '''    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB
''', '''    const std::size_t padded = pro_padded + pieces[0].padded; // the CP runs prologue then IB
    // exp 0448 (tag rp448): D1 stage 1, the root's one guest segment fetched in place (mkbe448o.py)
    static const int rp448 = [] {
        const char *e = std::getenv("BC5_0448_ROOT_INPLACE");
        const int v = e != nullptr && e[0] == '0' && e[1] == 0 ? 0 : (e != nullptr && std::strcmp(e, "32") == 0 ? 2 : 1);
        std::fprintf(stderr, "[bc5] exp 0448 (tag rp448): BC5_0448_ROOT_INPLACE=%s (a job's one guest segment fetched from the guest's memory)\\n", v == 0 ? "0" : v == 2 ? "32" : "1");
        return v;
    }();
    static std::atomic<std::uint64_t> rp_jobs{0}, rp_in{0}, rp_changed{0}, rp_many{0}, rp_unmapped{0}, rp_long{0}, rp_cond{0}, rp_grown{0}, rp_align{0};
    std::size_t rp_a = 0, rp_c = 0; // the scratch IBs around the segment: [0, rp_a) and [rp_c, padded)
    const GuestSeg *rp_seg = nullptr;
    if (rp448 != 0 && !rp_segs.empty()) {
        const char *why = nullptr;
        const GuestSeg &g = rp_segs.front();
        if (rp_segs.size() != 1) why = "many";
        else if (main_n != ib.size() || padded > impl_->ib_max_dw || g.off + static_cast<std::size_t>(g.n) > main_n || g.n == 0) why = "grown";
        else if (g.n > impl_->ib_max_dw) why = "long";
        else if (!opt.mapped || !opt.mapped(reinterpret_cast<std::uint64_t>(g.src), static_cast<std::uint64_t>(g.n) * 4u)) why = "unmapped";
        else if (std::memcmp(dst + pieces[0].off + g.off, g.src, static_cast<std::size_t>(g.n) * sizeof(std::uint32_t)) != 0) why = "changed";
        else {
            for (std::size_t i = 0; i < g.n && why == nullptr;) { // a COND_EXEC that skips past the segment's end
                const std::uint32_t hh = g.src[i], type = hh >> 30;
                std::size_t len = 1;
                if (type == 3 || type == 0) { const std::uint32_t count = (hh >> 16) & 0x3fff; len = count == 0x3fff ? 1 : count + 2; }
                if (i + len > g.n) { why = "cond"; break; }
                if (type == 3 && ((hh >> 8) & 0xff) == 0x22 && len >= 5 && i + len + (g.src[i + 4] & 0x3fffu) > g.n) why = "cond";
                i += len;
            }
            const std::size_t c_off = pieces[0].off + g.off + g.n;
            if (why == nullptr && rp448 == 2 && ((reinterpret_cast<std::uintptr_t>(g.src) & 31u) != 0 || ((c_off * 4) & 31u) != 0)) why = "align";
            if (why == nullptr && c_off >= padded) why = "grown"; // nothing after it: the epilogue must follow in scratch
            if (why == nullptr && pieces[0].off + g.off == 0) why = "grown"; // nothing before it in scratch
            if (why == nullptr) {
                rp_seg = &g;
                rp_a = pieces[0].off + g.off;
                rp_c = c_off;
                touched.emplace_back(reinterpret_cast<std::uint64_t>(g.src), static_cast<std::uint64_t>(g.n) * 4u); // its pages on a short BO list
            }
        }
        if (rp_seg != nullptr) rp_in++;
        else if (std::strcmp(why, "many") == 0) rp_many++;
        else if (std::strcmp(why, "grown") == 0) rp_grown++;
        else if (std::strcmp(why, "long") == 0) rp_long++;
        else if (std::strcmp(why, "unmapped") == 0) rp_unmapped++;
        else if (std::strcmp(why, "changed") == 0) rp_changed++;
        else if (std::strcmp(why, "cond") == 0) rp_cond++;
        else rp_align++;
        const std::uint64_t j = ++rp_jobs;
        if ((j & (j - 1)) == 0)
            std::fprintf(stderr, "[bc5] exp 0448 (tag rp448): %llu jobs with guest segments: %llu fetched in place; not: %llu bytes changed, %llu more than one segment, %llu not mapped, %llu too long, %llu cond_exec past the end, %llu root grown or cut, %llu alignment\\n",
                         static_cast<unsigned long long>(j), static_cast<unsigned long long>(rp_in.load()), static_cast<unsigned long long>(rp_changed.load()),
                         static_cast<unsigned long long>(rp_many.load()), static_cast<unsigned long long>(rp_unmapped.load()), static_cast<unsigned long long>(rp_long.load()),
                         static_cast<unsigned long long>(rp_cond.load()), static_cast<unsigned long long>(rp_grown.load()), static_cast<unsigned long long>(rp_align.load()));
    }
''')
d = rep(d, '''    amdgpu_cs_ib_info ib_info[ib_split::kMaxPieces]{};
    std::uint32_t n_ibs = 0;
    if (ib_pieces.empty()) {''', '''    amdgpu_cs_ib_info ib_info[ib_split::kMaxPieces]{};
    std::uint32_t n_ibs = 0;
    if (rp_seg != nullptr && ib_pieces.empty()) { // exp 0448 (tag rp448): [scratch before] [the guest segment] [scratch after]
        ib_info[0].ib_mc_address = impl_->slots[impl_->cur].va;
        ib_info[0].size = static_cast<std::uint32_t>(rp_a);
        ib_info[1].ib_mc_address = reinterpret_cast<std::uint64_t>(rp_seg->src);
        ib_info[1].size = rp_seg->n;
        ib_info[2].ib_mc_address = impl_->slots[impl_->cur].va + rp_c * 4;
        ib_info[2].size = static_cast<std::uint32_t>(padded - rp_c);
        n_ibs = 3;
    } else if (ib_pieces.empty()) {''')
save('src/direct.cpp', d)
