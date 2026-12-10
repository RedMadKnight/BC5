# BC5 exp 0451 (tags rn451, dh451, ry451, wb451, rq451): u70's native REWIND and the catcher fixes, backend/direct.cpp
# (after mkrb451b.py).
# usage: python3 -I mkrn451b.py <direct.cpp> <out>
#
# Why (u69a and the step-back note in RUNS.md): rc451 copies "the rest of the job" into pool images once the title sets
# VALID. The same guest REWIND was hooked by several images ("registered again" 66 times), and watched labels stepped
# back (guest work run twice). The console's CP fetches the title's memory in place and waits at the REWIND itself;
# the BC-250's CP does the same when the memory is mapped CC or UC (F958, rw451), and ix451 maps every guest range CC.
#
# rn451 (BC5_0451_RC_NATIVE=1, fix; needs BC5_0451_INPLACE=1): where rc451 would hook a REWIND (at the submit in a
#   copied piece, and in a continuation image for a nested REWIND), BC5 writes INDIRECT_BUFFER with CHAIN to the
#   REWIND's own guest address, sized to the piece's remaining dwords, and NOPs the rest of its copy. The CP then fetches
#   the REWIND from the title's memory, waits on VALID itself and runs the tail and what it chains to in place. No
#   record, no pool buffer, no poller. Fallback (rc451's hook as before) when the range is not GPU-mapped or the copy has
#   no room. The CPU replay must not run a native range: the REWIND addresses are kept (the last 65536) and
#   bc5_rn451_native() answers the host's soft CP (mkrn451h.py: everything from such a REWIND on, in that buffer and in
#   the buffers it reaches, is the GPU's). Not tested by rw451: a REWIND in an IB2 (the copied pieces are IB2 targets).
# dh451 (BC5_0451_RC_ONE_HOOK=1, fix for rc451's path): a REWIND address that a live record already hooks gets no second
#   record and no second pool buffer: the second site waits on the first record's word and chains to its image.
# ry451 (was "rv451" in mkrb451b.py; rv451 is BC5_0451_REWIND_ALL's tag; the word stays BC5_0451_RC_RECYCLE): the
#   registration copy is taken when VALID is first seen (at registration when set, else by the poller), and compared
#   with live memory at the record's fence and at a stop record, not at the build. rh451's copy follows the same rule.
# wb451 (fixed): co451 shows that CP_IB1_BASE is the IB1's start and BUFSZ what is left to fetch. wg451 now walks from
#   CP_IB1_BASE to its region's end (the record's image end in the pool, the kernel IB's end in a slot); u69a's form
#   walked the part before the IB1.
# rq451: also ticks after each submit, so a second with no pending record still prints.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


# --- rn451's namespace, after ix451's first block
sub("inline std::uint64_t ro_mtype() { return on() ? AMDGPU_VM_MTYPE_CC : 0; }\n} // namespace ix451\n",
    r'''inline std::uint64_t ro_mtype() { return on() ? AMDGPU_VM_MTYPE_CC : 0; }
} // namespace ix451
namespace rn451 { // exp 0451 (tag rn451): see mkrn451b.py
inline bool on() {
    static const bool b = [] {
        const char *e = std::getenv("BC5_0451_RC_NATIVE"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0 && ix451::on();
        std::fprintf(stderr, "[bc5] exp 0451 (tag rn451): BC5_0451_RC_NATIVE=%d (1, with BC5_0451_INPLACE=1: a REWIND rc451 would hook is chained to in the title's memory; the CP waits on VALID itself)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline thread_local bool t_job = false; // this submit chained a REWIND: the full mapping list
inline std::mutex g_mu;
inline std::unordered_set<const std::uint32_t *> g_set; // under g_mu: native REWIND addresses
inline std::deque<const std::uint32_t *> g_order;       // under g_mu
inline std::atomic<std::uint64_t> g_native{0}, g_nested{0}, g_fb_unmapped{0}, g_fb_room{0}, g_host{0};
inline void chain(std::uint32_t *d, const std::uint32_t *rw, std::size_t rest) { // INDIRECT_BUFFER, CHAIN, VALID, to the guest REWIND
    const std::uint64_t a = reinterpret_cast<std::uint64_t>(rw);
    d[0] = 0xC0023F00u;
    d[1] = static_cast<std::uint32_t>(a) & ~3u, d[2] = static_cast<std::uint32_t>(a >> 32) & 0xffffu;
    d[3] = static_cast<std::uint32_t>(rest & 0xfffffu) | (1u << 20) | (1u << 23);
}
inline void note(const std::uint32_t *rw, std::size_t rest, bool nested) {
    {
        std::lock_guard<std::mutex> lk(g_mu);
        if (g_set.insert(rw).second) g_order.push_back(rw);
        while (g_order.size() > 65536) { g_set.erase(g_order.front()); g_order.pop_front(); }
    }
    const std::uint64_t k = ++(nested ? g_nested : g_native);
    if (k <= 8 || (k & (k - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (tag rn451): %s REWIND at %p (%zu dwords to its piece's end) chained in place (#%llu); %llu at submits, %llu in images, fallbacks: %llu unmapped, %llu no room; host replay skips %llu\n",
                     nested ? "a nested" : "a", static_cast<const void *>(rw), rest, static_cast<unsigned long long>(k), static_cast<unsigned long long>(g_native.load()),
                     static_cast<unsigned long long>(g_nested.load()), static_cast<unsigned long long>(g_fb_unmapped.load()), static_cast<unsigned long long>(g_fb_room.load()),
                     static_cast<unsigned long long>(g_host.load()));
}
inline void fallback(const std::uint32_t *rw, bool unmapped) {
    const std::uint64_t k = ++(unmapped ? g_fb_unmapped : g_fb_room);
    if (k <= 8 || (k & (k - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (tag rn451): the REWIND at %p stays on rc451's hook: %s (#%llu)\n", static_cast<const void *>(rw),
                     unmapped ? "its range is not GPU-mapped" : "no room for the chain", static_cast<unsigned long long>(k));
}
} // namespace rn451
// the host's soft CP: 1 when p is a REWIND BC5 chained to in place (the GPU runs it and everything after it)
extern "C" int bc5_rn451_native(const std::uint32_t *p) {
    if (!rn451::on()) return 0;
    std::lock_guard<std::mutex> lk(rn451::g_mu);
    const int r = rn451::g_set.count(p) != 0 ? 1 : 0;
    if (r) rn451::g_host++;
    return r;
}
''')

# --- rn451 at the submit, before rc451 takes a buffer
sub("            if (rc_r[k] == ~std::size_t{0}) continue;\n            if ((reinterpret_cast<const volatile std::uint32_t *>(pieces[k].src)[rc_r[k] + 1] & 0x80000000u) != 0) rc451::g_valid_at_copy++;\n",
    r'''            if (rc_r[k] == ~std::size_t{0}) continue;
            if (rn451::on()) { // exp 0451 (tag rn451): the CP waits at the title's own REWIND
                const std::uint32_t *rn_rw = pieces[k].src + rc_r[k];
                const std::size_t rn_rest = pieces[k].n - rc_r[k];
                if (!opt.mapped || !opt.mapped(reinterpret_cast<std::uint64_t>(rn_rw), static_cast<std::uint64_t>(rn_rest) * 4u)) {
                    rn451::fallback(rn_rw, true);
                } else if (rn_rest < 2 || rc_r[k] + 4 > pieces[k].padded) {
                    rn451::fallback(rn_rw, false);
                } else {
                    std::uint32_t *rn_d = dst + pieces[k].off;
                    rn451::chain(rn_d + rc_r[k], rn_rw, rn_rest);
                    for (std::size_t i = rc_r[k] + 4; i < pieces[k].padded; ++i) rn_d[i] = policy::kNop;
                    rn451::note(rn_rw, rn_rest, false);
                    rn451::t_job = true;
                    continue;
                }
            }
            if ((reinterpret_cast<const volatile std::uint32_t *>(pieces[k].src)[rc_r[k] + 1] & 0x80000000u) != 0) rc451::g_valid_at_copy++;
''')
sub("    rc451::t_job.clear();\n    if (!rc_r.empty()) { // exp 0451 (tag rc451)\n",
    "    rc451::t_job.clear();\n    rn451::t_job = false; // exp 0451 (tag rn451)\n    if (!rc_r.empty()) { // exp 0451 (tag rc451)\n")
sub("    if (!rc451::t_job.empty()) draws = true; // exp 0451 (tag rc451): a continuation may reach any mapping: the full list\n",
    "    if (!rc451::t_job.empty() || rn451::t_job) draws = true; // exp 0451 (tag rc451): a continuation may reach any mapping: the full list (rn451: so may the title's chain)\n")

# --- rn451 and dh451 in a continuation's build, for a nested REWIND
sub("""        std::uint32_t *d = img.data() + (off[j] - kD);
        std::lock_guard<Mu451> lk(g_mu);
        long b2 = take(rec.pool_lim);
""", """        std::uint32_t *d = img.data() + (off[j] - kD);
        if (rn451::on()) { // exp 0451 (tag rn451): the nested REWIND in the title's memory
            const std::uint32_t *rn_rw = cr.pieces[j].src + rwo[j];
            const std::size_t rn_rest = cr.pieces[j].n - rwo[j];
            if (!opt.mapped || !opt.mapped(reinterpret_cast<std::uint64_t>(rn_rw), static_cast<std::uint64_t>(rn_rest) * 4u)) {
                rn451::fallback(rn_rw, true);
            } else {
                rn451::chain(d + rwo[j], rn_rw, rn_rest);
                for (std::size_t i = rwo[j] + 4; i < ((room[j] + 7) & ~std::size_t{7}); ++i) d[i] = policy::kNop;
                rn451::note(rn_rw, rn_rest, true);
                continue;
            }
        }
        std::lock_guard<Mu451> lk(g_mu);
        if (dh_on()) { // exp 0451 (tag dh451): this REWIND already has a live record: its word and image
            const Rec *dh_q = dh_live(cr.pieces[j].src + rwo[j]);
            if (dh_q != nullptr) {
                hook(d + rwo[j], g_pool[dh_q->buf], rec.comp);
                for (std::size_t i = rwo[j] + kHook; i < ((room[j] + 7) & ~std::size_t{7}); ++i) d[i] = policy::kNop;
                dh_say(*dh_q, rec.id);
                continue;
            }
        }
        long b2 = take(rec.pool_lim);
""")
# dh451 at the submit too (rc451's own loop holds g_mu as lk)
sub("            long b = rc451::take(rc451::g_pool_n);\n            if (b < 0 && og451::on() && rc451::grow(4, \"submit\", 0) != 0) b = rc451::take(rc451::g_pool_n); // exp 0451 (tag og451)\n",
    r'''            if (rc451::dh_on()) { // exp 0451 (tag dh451): this REWIND already has a live record
                const rc451::Rec *dh_q = rc451::dh_live(pieces[k].src + rc_r[k]);
                if (dh_q != nullptr) {
                    std::uint32_t *dh_d = dst + pieces[k].off;
                    rc451::hook(dh_d + rc_r[k], rc451::g_pool[dh_q->buf], comp);
                    for (std::size_t i = rc_r[k] + rc451::kHook; i < pieces[k].padded; ++i) dh_d[i] = policy::kNop;
                    rc451::dh_say(*dh_q, 0);
                    continue;
                }
            }
            long b = rc451::take(rc451::g_pool_n);
            if (b < 0 && og451::on() && rc451::grow(4, "submit", 0) != 0) b = rc451::take(rc451::g_pool_n); // exp 0451 (tag og451)
''')

# --- dh451's helpers and ry451, next to rq451's (mkrb451b.py's block)
sub("struct Rq { std::uint64_t t0 = 0, n = 0, sub = 0, sum = 0, mx = 0, mx_id = 0, vsum = 0, vmx = 0; };\n",
    r'''inline bool dh_on() {
    static const bool b = [] {
        const bool v = pi451::env1("BC5_0451_RC_ONE_HOOK");
        std::fprintf(stderr, "[bc5] exp 0451 (tag dh451): BC5_0451_RC_ONE_HOOK=%d (1: a REWIND a live record already hooks gets no second record: the second site waits on the first's word and chains to its image)\n", v ? 1 : 0);
        return v;
    }();
    return b;
}
inline std::atomic<std::uint64_t> g_dh{0};
inline const Rec *dh_live(const std::uint32_t *rw) { // caller holds g_mu
    for (const auto &q : g_recs)
        if (q->rw == rw && !q->stuck) return q.get();
    return nullptr;
}
inline void dh_say(const Rec &q, std::uint64_t parent) {
    const std::uint64_t k = ++g_dh;
    if (k <= 16 || (k & (k - 1)) == 0)
        std::fprintf(stderr, "[bc5] exp 0451 (tag dh451): the REWIND at %p is #%llu's (buf %zu, nest %d, %s): %s shares its word and image, no second record (#%llu)\n",
                     static_cast<const void *>(q.rw), static_cast<unsigned long long>(q.id), q.buf, q.nest, q.done ? "built" : "not built",
                     parent != 0 ? "a continuation's image" : "a submit", static_cast<unsigned long long>(k));
}
inline void ry_fence(const Rec &r, const char *when) { // ry451: the VALID-time copy against live memory now; caller holds g_mu
    if (!rv_on() || !r.rh_ok) return;
    ib_chain::Result cr;
    if (ib_chain::enabled()) cr = ib_chain::collect(r.rw + 2, r.tail_n, if451::mapped_or_readable(r.opt->mapped), true);
    else cr.pieces.push_back({r.rw + 2, r.tail_n, 0, -1, false});
    if (cr.cycle || cr.chain_cap) cr.pieces.resize(1);
    rv_check(r, cr, when);
}
inline void ry_stop() { // ry451: every live record with a VALID-time copy, at a stop record
    if (!rv_on()) return;
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) { std::fprintf(stderr, "[bc5] exp 0451 (tag ry451): g_mu not free in 1 s: no stop compare\n"); return; }
    std::lock_guard<Mu451> lk(g_mu, std::adopt_lock);
    std::size_t n = 0;
    for (const auto &q : g_recs) if (q->rh_ok) { ry_fence(*q, "at the stop"); n++; }
    std::fprintf(stderr, "[bc5] exp 0451 (tag ry451): stop compare of %zu live records done (%llu changed of %llu checked in all)\n", n,
                 static_cast<unsigned long long>(g_rv_chg.load()), static_cast<unsigned long long>(g_rv_n.load()));
}
struct Rq { std::uint64_t t0 = 0, n = 0, sub = 0, sum = 0, mx = 0, mx_id = 0, vsum = 0, vmx = 0; };
''')

# ry451: rv_check's form and tag
sub("inline void rv_check(const Rec &rec, const ib_chain::Result &cr) { // rv451: at the build (no g_mu), the live chain against the registration copy\n",
    "inline void rv_check(const Rec &rec, const ib_chain::Result &cr, const char *when) { // ry451: the live chain against the VALID-time copy\n")
sub('''        std::fprintf(stderr, "[bc5] exp 0451 (tag rv451): continuation #%llu (REWIND at %p, ring %d %s, seq %llu%s, nest %d, slot %d) built %.3f ms after registration: %s (#%llu changed of %llu checked)\\n",
                     static_cast<unsigned long long>(rec.id), static_cast<const void *>(rec.rw), rec.ring, rec.comp ? "compute" : "gfx", static_cast<unsigned long long>(rec.seq),
                     rec.seq_set ? "" : " (not set)", rec.nest, rec.slot, static_cast<double>(pi451::now_ns() - rec.rh_t) / 1e6, what, static_cast<unsigned long long>(k),''',
    '''        std::fprintf(stderr, "[bc5] exp 0451 (tag ry451): continuation #%llu (REWIND at %p, ring %d %s, seq %llu%s, nest %d, slot %d, %s), %s, %.3f ms after its VALID-time copy: %s (#%llu changed of %llu checked)\\n",
                     static_cast<unsigned long long>(rec.id), static_cast<const void *>(rec.rw), rec.ring, rec.comp ? "compute" : "gfx", static_cast<unsigned long long>(rec.seq),
                     rec.seq_set ? "" : " (not set)", rec.nest, rec.slot, rec.done ? "built" : "not built", when, static_cast<double>(pi451::now_ns() - rec.rh_t) / 1e6, what, static_cast<unsigned long long>(k),''')
sub('std::fprintf(stderr, "[bc5] exp 0451 (tag rv451): BC5_0451_RC_RECYCLE=%d (1: at the build, the tail and its pieces are compared with their registration copy; the first changed packet is logged)\\n", v ? 1 : 0);',
    'std::fprintf(stderr, "[bc5] exp 0451 (tag ry451): BC5_0451_RC_RECYCLE=%d (1: the tail and its pieces copied when VALID is first seen, compared with live memory at the record\'s fence and at a stop; the first changed packet is logged)\\n", v ? 1 : 0);')
sub('std::fprintf(stderr, "[bc5] exp 0451 (tag rh451): BC5_0451_RC_SNAP_TAIL=%d (1: the tail and its IB pieces are copied at registration; the continuation is built from that copy)\\n", v ? 1 : 0);',
    'std::fprintf(stderr, "[bc5] exp 0451 (tag rh451): BC5_0451_RC_SNAP_TAIL=%d (1: the tail and its IB pieces are copied when VALID is first seen; the continuation is built from that copy)\\n", v ? 1 : 0);')
sub("    if (rv_on()) rv_check(rec, cr); // exp 0451 (tag rv451): the live chain against the registration's\n", "")
# the copy at VALID time
sub("    if (rh_on() || rv_on()) rh_take(*p); // exp 0451 (tags rh451, rv451)\n",
    "    { std::uint32_t ry_v = 0; if ((rh_on() || rv_on()) && pi451::read_safe(rw + 1, 1, &ry_v) && (ry_v & 0x80000000u) != 0) rh_take(*p); } // exp 0451 (tags rh451, ry451): VALID set now\n")
sub("                    if (p->rt_seen == 0) p->rt_seen = now;\n",
    "                    if (p->rt_seen == 0) { p->rt_seen = now; if ((rh_on() || rv_on()) && !p->rh_ok) rh_take(*p); } // exp 0451 (tags rh451, ry451): the copy at VALID\n")
# compare at the fence
sub("inline std::deque<std::unique_ptr<Rec>>::iterator free_rec_locked(std::deque<std::unique_ptr<Rec>>::iterator it) {\n    Rec &r = **it;\n",
    "inline std::deque<std::unique_ptr<Rec>>::iterator free_rec_locked(std::deque<std::unique_ptr<Rec>>::iterator it) {\n    Rec &r = **it;\n    ry_fence(r, \"at its fence\"); // exp 0451 (tag ry451)\n")
# and at the stop records
sub("    wr451::report(why);\n    wg451::fire(why);\n", "    rc451::ry_stop(); // exp 0451 (tag ry451)\n    wr451::report(why);\n    wg451::fire(why);\n")
sub('    if (r.timed_out) wr451::report("a job timeout in Device::finish"); // exp 0451 (tag wr451)\n',
    '    if (r.timed_out) rc451::ry_stop(), wr451::report("a job timeout in Device::finish"); // exp 0451 (tags wr451, ry451)\n')

# --- rq451: a tick after each submit
sub("inline const char *ph_name(int p) {\n",
    "inline void rq_tick_submit() { // exp 0451 (tag rq451): after each submit, so an idle poller still prints\n    if (!rq_on()) return;\n    std::lock_guard<Mu451> lk(g_mu);\n    rq_tick();\n}\ninline const char *ph_name(int p) {\n")
sub("    rc451::rb_drain(); // exp 0451 (tag rb451)\n", "    rc451::rb_drain(); // exp 0451 (tag rb451)\n    rc451::rq_tick_submit(); // exp 0451 (tag rq451)\n", 2)

# --- wb451: from CP_IB1_BASE (the IB1's start) to its region's end
sub("""    std::uint64_t wb_base = 0;
    if (wb && n == 0 && s1 >= 0)
        for (const auto &[va, dw] : w::g_slot[s1].ibs)
            if (ib1 > va && ib1 <= va + static_cast<std::uint64_t>(dw) * 4) n = dw, wb_base = va;
    if (wb && n == 0 && b1 >= 0) { // in an rc451 pool buffer: its image from the start to the fetch point
        namespace rc = bc5::direct::rc451;
        const std::uint64_t img = rc::kPoolVa + static_cast<std::uint64_t>(b1) * rc::kBufDw * 4 + rc::kD * 4;
        if (ib1 > img && ib1 - img <= static_cast<std::uint64_t>(rc::kBufDw) * 4) n = static_cast<std::size_t>((ib1 - img) / 4), wb_base = img;
    }
    if (wb_base != 0)
        std::fprintf(f, "=== wb451: CP_IB1_BASE 0x%llx is the fetch point; walked from 0x%llx, %zu dwords\\n", static_cast<unsigned long long>(ib1), static_cast<unsigned long long>(wb_base), n);
""", """    std::uint64_t wb_base = 0; // u70: CP_IB1_BASE is the IB1's start (co451), BUFSZ what is left to fetch
    if (wb && n == 0 && s1 >= 0)
        for (const auto &[va, dw] : w::g_slot[s1].ibs)
            if (ib1 > va && ib1 < va + static_cast<std::uint64_t>(dw) * 4) n = static_cast<std::size_t>((va + static_cast<std::uint64_t>(dw) * 4 - ib1) / 4), wb_base = ib1;
    if (wb && n == 0 && b1 >= 0) { // in an rc451 pool buffer: from the IB1's start to the image's end
        namespace rc = bc5::direct::rc451;
        const std::uint64_t img = rc::kPoolVa + static_cast<std::uint64_t>(b1) * rc::kBufDw * 4 + rc::kD * 4;
        std::size_t img_n = 0;
        bool locked = false;
        for (int i = 0; i < 1000 && !locked; ++i) {
            locked = rc::g_mu.try_lock();
            if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        if (locked) {
            std::lock_guard<rc::Mu451> lk3(rc::g_mu, std::adopt_lock);
            std::uint64_t id = 0;
            for (const auto &q : rc::g_recs)
                if (q->buf == static_cast<std::size_t>(b1) && q->id >= id) id = q->id, img_n = q->img_n;
        }
        if (img_n != 0 && ib1 >= img && ib1 < img + static_cast<std::uint64_t>(img_n) * 4) n = static_cast<std::size_t>((img + static_cast<std::uint64_t>(img_n) * 4 - ib1) / 4), wb_base = ib1;
        else std::fprintf(f, "=== wb451: the IB1 at 0x%llx lies in no live record's image of pool buffer %ld (%s): not walked\\n", static_cast<unsigned long long>(ib1), b1, locked ? "image length unknown" : "rc451's lock not free");
    }
    if (wb_base != 0)
        std::fprintf(f, "=== wb451: walked from CP_IB1_BASE 0x%llx (the IB1's start) to its region's end, %zu dwords (BUFSZ %u left to fetch)\\n", static_cast<unsigned long long>(ib1), n, ib1_dw);
""")
sub('std::fprintf(stderr, "[bc5] exp 0451 (tag wb451): BC5_0451_WG_BASE_WALK=%d (1: wg451 walks a fetched IB1 from its base; CP_IB1_BASE is the fetch point)\\n", v ? 1 : 0);',
    'std::fprintf(stderr, "[bc5] exp 0451 (tag wb451): BC5_0451_WG_BASE_WALK=%d (1: wg451 walks an IB1 that is not a kernel IB from CP_IB1_BASE, its start, to its region\'s end)\\n", v ? 1 : 0);')

open(out, "wb").write(t.encode("utf-8"))
print("rn451b: REWINDs chained to in the title's memory (BC5_0451_RC_NATIVE), one hook per REWIND address (BC5_0451_RC_ONE_HOOK), ry451 at VALID/fence/stop (BC5_0451_RC_RECYCLE), wb451 from CP_IB1_BASE, rq451 per submit")
