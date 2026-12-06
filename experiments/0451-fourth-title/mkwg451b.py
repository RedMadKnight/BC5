# BC5 exp 0451 (tag wg451): u29f's backend, applied to direct.cpp after mkfx451b.py. BC5_0451_ME_WHERE=1.
# usage: python3 -I mkwg451b.py <direct.cpp after mkfx451b.py> <out>
# Why (u29c, u29e): at BC5's timeout CP_STAT says the ME is idle (ME_BUSY 0, MEQ_BUSY 0) while the PFP is busy and
# IB1 is fetched to its end (CP_IB1_BUFSZ 0); no wave runs. The question: which exact wait the CP sits on.
#   - At each submit, the slot's layout: its VA, its CPU map, the IB1s given to the kernel (VA, dwords) and the
#     pieces copied into the slot (offset, dwords, the guest source, in place or not), with the job's ring, seq and
#     gp451 id.
#   - rc451 records also keep the submitting thread (tid, name); a nested record takes its parent's.
#   - bc5_wg451_where(ib1, ib1_dw, ib2, ib2_dw, f, sum, sumn): names what each address is (a BC5 slot and its job, an
#     rc451 pool buffer and its record, guest memory, or no BC5 mapping) and walks the IB1 from its start in BC5's
#     own copy, IBs followed (depth 3): every WAIT_REG_MEM (engine, function, address, reference, mask, value now,
#     met), every IB (target named), every RELEASE_MEM field by field (event type and index, DST_SEL, INT_SEL,
#     DATA_SEL, address, data) beside the guest's own packet when BC5's copy keeps its length, and the first wait not
#     met now, with the ledger's last writers of its address (wl451's, across earlier jobs).
#   - bc5_wg451_hooks(f): every rc451 record: the guest's REWIND address and its VALID dword now, polls, times
#     (registered, VALID seen, built), state, slot, ring, seq, the submitting thread, its pool buffer's events, and the
#     guest words around the REWIND (the title's command words: the file is private, never committed).
# Packet fields as gp451's scan reads them (Mesa src/amd/common/sid.h); WAIT_REG_MEM's ENGINE_SEL bit 8 (0 ME, 1 PFP)
# as rc451's own hook writes it; RELEASE_MEM EVENT_TYPE 5:0 and EVENT_INDEX 11:8 in its first dword, DST_SEL 17:16,
# INT_SEL 26:24, DATA_SEL 31:29 in its second (sid.h; TODO(verify) the commit for gfx10).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


# rc451: the submitting thread of each record
sub("    std::uint64_t rt_seen = 0;                                                               // exp 0451 (tag rt451): VALID first seen\n",
    "    std::uint64_t rt_seen = 0;                                                               // exp 0451 (tag rt451): VALID first seen\n"
    "    int tid = 0; char tn[16] = {};                                                           // exp 0451 (tag wg451): the submitting thread\n")
sub("    r->ring = ring, r->comp = comp, r->slot = slot, r->nest = nest, r->t_reg = pi451::now_ns();\n",
    "    r->ring = ring, r->comp = comp, r->slot = slot, r->nest = nest, r->t_reg = pi451::now_ns();\n"
    "    r->tid = static_cast<int>(::gettid()), pthread_getname_np(pthread_self(), r->tn, sizeof r->tn); // exp 0451 (tag wg451)\n")
sub("        n2->seq = rec.seq, n2->seq_set = rec.seq_set;\n",
    "        n2->seq = rec.seq, n2->seq_set = rec.seq_set;\n"
    "        n2->tid = rec.tid, std::memcpy(n2->tn, rec.tn, sizeof n2->tn); // exp 0451 (tag wg451): the parent's thread\n")

WG = r"""
// exp 0451 (tag wg451): u29f, see mkwg451b.py
namespace wg451 {
inline bool on() {
    static const bool b = gp451::said("wg451", gp451::env1("BC5_0451_ME_WHERE"),
                                      "BC5_0451_ME_WHERE=1 (each slot's IB layout kept; at BC5's timeout the CP's IB1/IB2 named and walked, every rc451 hook's state)");
    return b;
}
struct Pc { const std::uint32_t *src = nullptr; std::size_t n = 0, out_n = 0, off = 0; bool inplace = false; };
struct Slot { std::uint64_t va = 0, size = 0, gp = 0, seq = 0, t_ns = 0; const std::uint32_t *cpu = nullptr; int ring = 0; bool comp = false, sent = false;
              std::vector<std::pair<std::uint64_t, std::uint32_t>> ibs; std::vector<Pc> pcs; std::size_t main_n = 0; };
inline std::mutex g_mu;
inline std::map<int, Slot> g_slot; // under g_mu
inline void at_submit(int slot, const Slot &s) {
    std::lock_guard<std::mutex> lk(g_mu);
    g_slot[slot] = s;
}
inline void at_seq(int slot, std::uint64_t seq, bool ok) {
    std::lock_guard<std::mutex> lk(g_mu);
    auto it = g_slot.find(slot);
    if (it != g_slot.end()) it->second.seq = seq, it->second.sent = ok;
}
// what an address is; *sl the slot (or -1), *pb the pool buffer (or -1)
inline void name(std::uint64_t a, char *o, std::size_t on, int *sl, long *pb) {
    *sl = -1, *pb = -1;
    for (const auto &[k, s] : g_slot)
        if (s.cpu != nullptr && a >= s.va && a < s.va + s.size) {
            *sl = k;
            const std::uint64_t dw = (a - s.va) / 4;
            int ib = -1, pc = -1;
            for (std::size_t i = 0; i < s.ibs.size(); ++i) if (s.ibs[i].first == a) ib = static_cast<int>(i);
            for (std::size_t i = 0; i < s.pcs.size(); ++i) {
                const std::size_t n = s.pcs[i].out_n != 0 ? s.pcs[i].out_n : (i == 0 ? s.main_n : s.pcs[i].n);
                if (dw >= s.pcs[i].off && dw < s.pcs[i].off + n) pc = static_cast<int>(i);
            }
            std::snprintf(o, on, "BC5 slot %d +0x%llx (dword %llu): job gp #%llu ring %d %s seq %llu%s, the kernel's IB1 #%d of %zu, copied piece %d of %zu", k,
                          static_cast<unsigned long long>(a - s.va), static_cast<unsigned long long>(dw), static_cast<unsigned long long>(s.gp), s.ring, s.comp ? "compute" : "gfx",
                          static_cast<unsigned long long>(s.seq), s.sent ? "" : " (not sent)", ib, s.ibs.size(), pc, s.pcs.size());
            return;
        }
    const std::uint64_t span = static_cast<std::uint64_t>(rc451::kBufDw) * 4;
    if (a >= rc451::kPoolVa && a < rc451::kPoolVa + rc451::kPoolMax * span) {
        *pb = static_cast<long>((a - rc451::kPoolVa) / span);
        const std::uint64_t off = (a - rc451::kPoolVa) % span;
        std::snprintf(o, on, "rc451 pool buffer %ld +0x%llx (%s)", *pb, static_cast<unsigned long long>(off),
                      off == 0 ? "its hook word" : off == rc451::kC * 4 ? "its trampoline" : off >= rc451::kD * 4 ? "its continuation image" : "between word and image");
        return;
    }
    std::uint32_t v = 0;
    if (a >= 0x10'0000'0000ull && a < 0x100'0000'0000ull && gp451::read_safe(a, &v, 4)) {
        for (const auto &[k, s] : g_slot)
            for (std::size_t i = 0; i < s.pcs.size(); ++i)
                if (reinterpret_cast<std::uint64_t>(s.pcs[i].src) == a) {
                    std::snprintf(o, on, "guest memory (the title's): piece %zu of slot %d's job gp #%llu%s", i, k, static_cast<unsigned long long>(s.gp), s.pcs[i].inplace ? ", run in place" : ", copied");
                    return;
                }
        std::snprintf(o, on, "guest memory (the title's), no piece of a kept slot starts there");
        return;
    }
    std::snprintf(o, on, "no BC5 mapping (not a slot, the rc451 pool or guest memory BC5 reads; another client's VA or unmapped)");
}
// n dwords at a: a slot through its CPU map, the pool, else guest memory (0x10'... to 0x100'...)
inline bool rd(std::uint64_t a, std::size_t n, std::uint32_t *o) {
    for (const auto &[k, s] : g_slot)
        if (s.cpu != nullptr && a >= s.va && a + n * 4 <= s.va + s.size) {
            std::memcpy(o, reinterpret_cast<const char *>(s.cpu) + (a - s.va), n * 4);
            return true;
        }
    const std::uint64_t span = static_cast<std::uint64_t>(rc451::kBufDw) * 4;
    if (a >= rc451::kPoolVa && a < rc451::kPoolVa + rc451::kPoolMax * span) return hp451::rd(a, n, o);
    if (a >= 0x10'0000'0000ull && a + n * 4 <= 0x100'0000'0000ull) return gp451::read_safe(a, o, n * 4);
    return false;
}
struct St { std::size_t lines = 0, waits = 0, unmet = 0, ibs = 0, rel = 0, hooks = 0, bad = 0, budget = 1u << 22; bool first = false; std::uint64_t fa = 0; std::uint32_t fv = 0, fref = 0, ffn = 0; char fwhere[200] = ""; };
inline void walk(FILE *f, std::uint64_t a, std::size_t n, int depth, St &st) {
    if (n == 0 || depth > 3) return;
    if (n > st.budget) { st.bad++; return; }
    std::vector<std::uint32_t> v(n);
    if (!rd(a, n, v.data())) {
        st.bad++;
        std::fprintf(f, "%*s(0x%llx, %zu dwords: not readable by BC5)\n", depth * 2, "", static_cast<unsigned long long>(a), n);
        return;
    }
    st.budget -= n;
    int sl = -1;
    long pb = -1;
    char nm[256];
    name(a, nm, sizeof nm, &sl, &pb);
    const Slot *S = sl >= 0 ? &g_slot[sl] : nullptr;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = v[i];
        const std::size_t len = gp451::plen(h);
        if (i + len > n) break;
        const std::uint32_t *p = v.data() + i;
        const std::uint64_t at = a + i * 4;
        const bool say = st.lines < 600;
        if ((h >> 30) == 3) {
            const std::uint32_t op = (h >> 8) & 0xffu;
            if ((op == 0x3c && len >= 7) || (op == 0x93 && len >= 9)) {
                st.waits++;
                const bool mem = ((p[1] >> 4) & 1u) != 0, pfp = ((p[1] >> 8) & 1u) != 0;
                gp451::Wt x;
                x.fn = p[1] & 7u, x.b64 = op == 0x93;
                if (op == 0x3c) x.ref = p[4], x.mask = p[5];
                else x.ref = p[4] | static_cast<std::uint64_t>(p[5]) << 32, x.mask = p[6] | static_cast<std::uint64_t>(p[7]) << 32;
                std::uint64_t val = 0;
                bool rv = false, met = true;
                char tn[256] = "";
                long hb = -1;
                if (mem) {
                    x.addr = gp451::a64(p[2], p[3]);
                    std::uint32_t w2[2] = {0, 0};
                    rv = rd(x.addr, x.b64 ? 2 : 1, w2) || gp451::read_safe(x.addr, w2, x.b64 ? 8 : 4);
                    val = w2[0] | (x.b64 ? static_cast<std::uint64_t>(w2[1]) << 32 : 0);
                    met = rv && gp451::met(x, val);
                    int s2 = -1;
                    name(x.addr, tn, sizeof tn, &s2, &hb);
                    if (hb >= 0 && (x.addr - rc451::kPoolVa) % (static_cast<std::uint64_t>(rc451::kBufDw) * 4) == 0) st.hooks++;
                    else hb = -1;
                }
                if (!met) st.unmet++;
                if (!met && !st.first) {
                    st.first = true, st.fa = x.addr, st.fv = static_cast<std::uint32_t>(val), st.fref = static_cast<std::uint32_t>(x.ref), st.ffn = x.fn;
                    std::snprintf(st.fwhere, sizeof st.fwhere, "%s wait at 0x%llx (depth %d)", pfp ? "PFP" : "ME", static_cast<unsigned long long>(at), depth);
                }
                if (say || !met) {
                    st.lines++;
                    std::fprintf(f, "%*s+%zu %s %s, engine %s, fn %u ref 0x%llx mask 0x%llx", depth * 2, "", i, op == 0x3c ? "WAIT_REG_MEM" : "WAIT_REG_MEM64", mem ? "memory" : "register",
                                 pfp ? "PFP" : "ME", x.fn, static_cast<unsigned long long>(x.ref), static_cast<unsigned long long>(x.mask));
                    if (mem) std::fprintf(f, " on 0x%llx = %s0x%llx: %s%s%s", static_cast<unsigned long long>(x.addr), rv ? "" : "(unread) ", static_cast<unsigned long long>(val), met ? "met" : "NOT MET",
                                          hb >= 0 ? " -- an rc451 HOOK (BC5's wait on its pool word): " : " -- ", tn);
                    else std::fprintf(f, " on register 0x%x", p[2]);
                    std::fputc('\n', f);
                }
            } else if ((op == 0x3f || op == 0x33) && len >= 4) {
                st.ibs++;
                const std::uint64_t ta = gp451::a64(p[1], p[2]);
                const std::size_t tn = p[3] & 0xfffffu;
                char tnm[256];
                int s2 = -1;
                long b2 = -1;
                name(ta, tnm, sizeof tnm, &s2, &b2);
                if (say) {
                    st.lines++;
                    std::fprintf(f, "%*s+%zu %s to 0x%llx, %zu dwords%s%s: %s\n", depth * 2, "", i, op == 0x3f ? "INDIRECT_BUFFER" : "INDIRECT_BUFFER_CNST", static_cast<unsigned long long>(ta), tn,
                                 ((p[3] >> 20) & 1u) != 0 ? ", CHAIN" : "", ((p[3] >> 23) & 1u) != 0 ? ", VALID" : ", not VALID", tnm);
                }
                walk(f, ta, tn, depth + 1, st);
            } else if (op == 0x49 && len >= 7) {
                st.rel++;
                if (say) {
                    st.lines++;
                    std::fprintf(f, "%*s+%zu RELEASE_MEM event type 0x%x index %u (dword1 0x%08x), DST_SEL %u INT_SEL %u DATA_SEL %u, address 0x%llx, data 0x%08x %08x", depth * 2, "", i, p[1] & 0x3fu,
                                 (p[1] >> 8) & 0xfu, p[1], (p[2] >> 16) & 3u, (p[2] >> 24) & 7u, p[2] >> 29, static_cast<unsigned long long>(gp451::a64(p[3], p[4])), p[6], p[5]);
                    // the guest's packet at the same place, when this is a slot piece BC5 copied at its own length
                    if (S != nullptr) {
                        const std::uint64_t dw = (at - S->va) / 4;
                        for (std::size_t k = 0; k < S->pcs.size(); ++k) {
                            const Pc &q = S->pcs[k];
                            const std::size_t qn = k == 0 ? S->main_n : (q.out_n != 0 ? q.out_n : q.n);
                            const bool same = k == 0 ? S->main_n == q.n : q.out_n == 0;
                            if (dw < q.off || dw >= q.off + qn) continue;
                            std::uint32_t g[7];
                            if (same && q.src != nullptr && gp451::read_safe(reinterpret_cast<std::uint64_t>(q.src) + (dw - q.off) * 4, g, sizeof g))
                                std::fprintf(f, "; the guest's (piece %zu +%llu): %s dword1 0x%08x dword2 0x%08x", k, static_cast<unsigned long long>(dw - q.off),
                                             std::memcmp(g, p, sizeof g) == 0 ? "the same" : "DIFFERENT,", g[1], g[2]);
                            else std::fprintf(f, "; piece %zu: the guest's packet not at the same place (length changed)", k);
                            break;
                        }
                    }
                    std::fputc('\n', f);
                }
            } else if (say && (op == 0x59 || op == 0x22 || op == 0x8b || op == 0x84 || op == 0x85 || op == 0x86 || op == 0x83)) {
                st.lines++; // REWIND, COND_EXEC, SWITCH_BUFFER, the CE counter packets (Mesa sid.h numbers; TODO(verify) 0x83-0x86 on gfx10)
                std::fprintf(f, "%*s+%zu packet 0x%02x (%zu dwords): %08x %08x\n", depth * 2, "", i, op, len, p[0], len > 1 ? p[1] : 0u);
            }
        }
        i += len;
    }
}
inline void hook_list(FILE *f) {
    struct R { std::uint64_t id, root, seq, t_reg, t_valid, t_built; std::size_t buf, tail_n, img_n; const std::uint32_t *rw; int ring, slot, nest, tid; char tn[16]; std::uint32_t polls; bool seq_set, done, stuck, finished, said, var; };
    std::vector<R> rs;
    std::vector<std::pair<std::size_t, std::vector<rc451::Ev>>> evs;
    bool locked = false;
    for (int i = 0; i < 1000 && !locked; ++i) {
        locked = rc451::g_mu.try_lock();
        if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    if (!locked) {
        std::fprintf(f, "rc451's lock not free in 1 s: no hook list\n");
        return;
    }
    {
        std::lock_guard<std::mutex> lk(rc451::g_mu, std::adopt_lock);
        for (const auto &p : rc451::g_recs) {
            R r {p->id, p->root, p->seq, p->t_reg, p->t_valid, p->t_built, p->buf, p->tail_n, p->img_n, p->rw, p->ring, p->slot, p->nest, p->tid, {}, p->polls, p->seq_set, p->done, p->stuck, p->finished, p->said, p->valid_at_reg};
            std::memcpy(r.tn, p->tn, sizeof r.tn);
            rs.push_back(r);
            std::vector<rc451::Ev> v;
            const std::uint32_t n = p->buf < rc451::kPoolMax ? rc451::g_ev_n[p->buf] : 0;
            for (std::uint32_t j = n > 8 ? n - 8 : 0; j < n; ++j) v.push_back(rc451::g_ev[p->buf][j % 8]);
            evs.emplace_back(p->buf, std::move(v));
        }
    }
    const std::uint64_t now = pi451::now_ns();
    auto age = [&](std::uint64_t t) { return t == 0 ? -1.0 : static_cast<double>(now - t) / 1e6; };
    std::fprintf(f, "=== rc451 records (%zu): each hook's state\n", rs.size());
    for (std::size_t q = 0; q < rs.size(); ++q) {
        const R &r = rs[q];
        std::uint32_t w[2] = {0, 0};
        const bool rv = pi451::read_safe(r.rw, 2, w);
        std::fprintf(f, "record #%llu (root #%llu, nest %d) pool buffer %zu (hook word 0x%llx): REWIND at %p, VALID dword at %p = %s0x%08x (%s); registered %.1f ms ago (VALID %s at registration), polls %u, VALID seen %.1f ms ago, built %.1f ms ago; %s%s%s%s; slot %d ring %d seq %s%llu; submitting thread tid %d %s; tail %zu dwords, image %zu\n",
                     static_cast<unsigned long long>(r.id), static_cast<unsigned long long>(r.root), r.nest, r.buf,
                     static_cast<unsigned long long>(rc451::kPoolVa + r.buf * rc451::kBufDw * 4), static_cast<const void *>(r.rw), static_cast<const void *>(r.rw + 1), rv ? "" : "(unread) ", w[1],
                     rv && (w[1] & 0x80000000u) != 0 ? "VALID set" : "VALID NOT SET", age(r.t_reg), r.var ? "set" : "not set", r.polls, age(r.t_valid), age(r.t_built), r.done ? "done (built)" : "WAITING (not built)",
                     r.stuck ? ", stuck" : "", r.finished ? ", its job passed its fence" : "", r.said ? ", said at 100 ms" : "", r.slot, r.ring, r.seq_set ? "" : "(not yet) ", static_cast<unsigned long long>(r.seq), r.tid, r.tn,
                     r.tail_n, r.img_n);
        std::fprintf(f, "  events of buffer %zu:", evs[q].first);
        for (const rc451::Ev &e : evs[q].second) std::fprintf(f, " %c#%llu@-%.1fms(%llu)", e.what, static_cast<unsigned long long>(e.rec), age(e.t), static_cast<unsigned long long>(e.seq));
        std::fputc('\n', f);
        if (!r.done) {
            std::uint32_t g[24];
            if (pi451::read_safe(r.rw - 8, 24, g)) {
                std::fprintf(f, "  guest words REWIND-8 .. REWIND+15:");
                for (int i = 0; i < 24; ++i) std::fprintf(f, "%s%08x", i == 8 ? " [" : " ", g[i]);
                std::fputc('\n', f);
            }
        }
    }
}
} // namespace wg451
"""
sub("} // namespace cx451\n", "} // namespace cx451\n" + WG)

# at the submit: the slot's layout; after it, the seq
sub("    amdgpu_cs_request req{};\n    req.ip_type = comp ? AMDGPU_HW_IP_COMPUTE : AMDGPU_HW_IP_GFX;\n",
    "    if (wg451::on()) { // exp 0451 (tag wg451): this slot's layout\n"
    "        wg451::Slot ws;\n"
    "        ws.va = impl_->slots[cur].va, ws.size = impl_->slots[cur].size, ws.cpu = static_cast<const std::uint32_t *>(impl_->slots[cur].cpu), ws.gp = gp_id, ws.ring = ring, ws.comp = comp;\n"
    "        ws.t_ns = pi451::now_ns(), ws.main_n = main_n;\n"
    "        for (std::uint32_t i = 0; i < n_ibs; ++i) ws.ibs.push_back({ib_info[i].ib_mc_address, ib_info[i].size});\n"
    "        for (std::size_t k = 0; k < pieces.size(); ++k) ws.pcs.push_back({pieces[k].src, pieces[k].n, pieces[k].out_n, pieces[k].off, k < inplace.size() && inplace[k] != 0});\n"
    "        wg451::at_submit(static_cast<int>(cur), ws);\n"
    "    }\n"
    "    amdgpu_cs_request req{};\n    req.ip_type = comp ? AMDGPU_HW_IP_COMPUTE : AMDGPU_HW_IP_GFX;\n")
sub("    r.seq_no = req.seq_no;\n    if (gp_id != 0) gp451::commit(",
    "    r.seq_no = req.seq_no;\n    if (wg451::on()) wg451::at_seq(static_cast<int>(cur), req.seq_no, r.rc == 0); // exp 0451 (tag wg451)\n    if (gp_id != 0) gp451::commit(")

EX = r'''// exp 0451 (tag wg451): u29f (see mkwg451b.py)
extern "C" void bc5_wg451_where(std::uint64_t ib1, std::uint32_t ib1_dw, std::uint64_t ib2, std::uint32_t ib2_dw, FILE *f, char *sum, std::size_t sumn) {
    namespace w = bc5::direct::wg451;
    if (sumn != 0) sum[0] = 0;
    if (f == nullptr || !w::on()) return;
    std::lock_guard<std::mutex> lk(w::g_mu);
    char n1[256], n2[256];
    int s1 = -1, s2 = -1;
    long b1 = -1, b2 = -1;
    w::name(ib1, n1, sizeof n1, &s1, &b1);
    w::name(ib2, n2, sizeof n2, &s2, &b2);
    std::fprintf(f, "CP_IB1_BASE 0x%llx (BUFSZ %u dwords left to fetch): %s\nCP_IB2_BASE 0x%llx (BUFSZ %u): %s\n", static_cast<unsigned long long>(ib1), ib1_dw, n1,
                 static_cast<unsigned long long>(ib2), ib2_dw, n2);
    w::St st;
    std::size_t n = 0;
    if (s1 >= 0)
        for (const auto &[va, dw] : w::g_slot[s1].ibs) if (va == ib1) n = dw;
    if (n == 0 && s1 >= 0) std::fprintf(f, "IB1 does not start a kernel IB of slot %d's last job: not walked\n", s1);
    if (n != 0) {
        std::fprintf(f, "=== the IB1 (%zu dwords) as BC5 sent it, IBs followed; waits with their values now\n", n);
        w::walk(f, ib1, n, 0, st);
    }
    std::fprintf(f, "=== %zu waits (%zu NOT MET now, %zu of them rc451 hooks), %zu IBs, %zu RELEASE_MEM, %zu ranges unreadable\n", st.waits, st.unmet, st.hooks, st.ibs, st.rel, st.bad);
    if (st.first) {
        std::fprintf(f, "FIRST WAIT NOT MET NOW (in BC5's order; the CP cannot be past it): %s on 0x%llx fn %u ref 0x%x, value now 0x%x\n", st.fwhere, static_cast<unsigned long long>(st.fa), st.ffn, st.fref, st.fv);
        namespace g = bc5::direct::gp451;
        bool locked = false;
        for (int i = 0; i < 1000 && !locked; ++i) {
            locked = g::g_mu.try_lock();
            if (!locked) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        if (locked) {
            std::lock_guard<std::mutex> lk2(g::g_mu, std::adopt_lock);
            std::fprintf(f, "the ledger's last writers of 0x%llx (BC5's copies at submit, across jobs):\n", static_cast<unsigned long long>(st.fa));
            g::ledger_lines(f, st.fa, 8);
        } else {
            std::fprintf(f, "(the ledger's lock not free in 1 s)\n");
        }
    }
    std::snprintf(sum, sumn, "IB1 %s; %zu waits, %zu not met (%zu rc451 hooks); first not met: %s", s1 >= 0 ? "in a BC5 slot" : b1 >= 0 ? "in the rc451 pool" : "outside BC5's slots and pool", st.waits, st.unmet, st.hooks,
                  st.first ? st.fwhere : "none");
}
extern "C" void bc5_wg451_hooks(FILE *f) {
    if (f != nullptr && bc5::direct::wg451::on()) bc5::direct::wg451::hook_list(f);
}
extern "C" void bc5_rc451_stall(const std::uint64_t *labels, std::size_t nl) {
'''
sub('extern "C" void bc5_rc451_stall(const std::uint64_t *labels, std::size_t nl) {\n', EX)
open(out, "wb").write(t.encode("utf-8"))
print("wg451b: slot IB layouts kept; at BC5's timeout the CP's IB1/IB2 named and walked; every rc451 hook's state")
