# BC5 exp 0451 (tag ro451): u50's backend catcher, direct.cpp after mkjt451b.py (applied last). No host part.
# usage: python3 -I mkro451b.py <direct.cpp after mkjt451b.py> <out>
#
# Why (u49, RUNS.md): 9,071 of 13,921 dwords of the faulting gfx job's pieces were rewritten about 2 s after BC5 read
# them, most as the old value in 256-byte units (>> 8, or rounded up first), headers too; and a shader (TCP) wrote to
# 0x1001dc69e000, 256 x a guest address. Who writes the title's command memory? The top's two checks (u50 GO):
#
# ro451, BC5_0451_RO_TRAP=1 (catcher, normal build; off unless "1"): from BC5_0451_RO_TRAP_AFTER seconds after the
#   first submit (default 55), every gfx job's pieces (pi451's list, so BC5_0451_PIECE_DETECT=1 is needed) give their
#   4-KiB pages; a page that one of the job's own packets writes (RELEASE_MEM, WRITE_DATA, DMA_DATA, COPY_DATA,
#   EVENT_WRITE_EOP, ATOMIC_MEM destinations) is left alone. Every other page, up to 512 in all, is re-mapped on the
#   GPU READ-ONLY in place: AMDGPU_VA_OP_REPLACE of that one page of its own BO at its own offset, flags READABLE |
#   EXECUTABLE. The CP still fetches; a GPU write to the page now faults, and the kernel's gfxhub line (vf451 reads it)
#   names the client, the VMID and the process thread. CPU writes are not affected (the CPU mapping is separate).
#   BC5's own later REPLACE or unmap of the range undoes a page's trap (kernel semantics; counted, not prevented).
# ra451 (same word): the alias census of every newly trapped page, and of every page of the job's pieces: the page's
#   backing (memfd inode, file offset: the import's offset + the map's BO offset + the page's place) against every
#   shared GPU mapping (AMM Map/MapDirect/MultiMap/Remap all end in map_shared): any OTHER GPU VA whose backing covers
#   the same file page is an alias, printed with its mapping (va, size, BO offset, read-only or not). og451's pool,
#   the census arena and PRT pages are BOs of their own, not the title's memfd, and cannot alias it.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d: %s" % (n, old[:90])
    t = t.replace(old, new)


sub("SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,\n",
    r'''namespace ro451 { // exp 0451 (tags ro451, ra451): see mkro451b.py
inline bool on() {
    static const bool b = [] { const char *e = std::getenv("BC5_0451_RO_TRAP"); const bool v = e != nullptr && e[0] == '1' && e[1] == 0;
        std::fprintf(stderr, "[bc5] exp 0451 (tag ro451): BC5_0451_RO_TRAP=%d (the title's gfx command pages read-only on the GPU, and their backing checked for aliases)\n", v ? 1 : 0);
        return v; }();
    return b;
}
inline double after_s() { static const double v = [] { const char *e = std::getenv("BC5_0451_RO_TRAP_AFTER"); return e != nullptr && e[0] != 0 ? std::atof(e) : 55.0; }(); return v; }
inline double now() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
inline double t0() { static const double v = now(); return v; }
inline std::set<std::uint64_t> g_trapped, g_seen; // under the device mutex
inline std::uint64_t g_alias = 0, g_fail = 0;
constexpr std::size_t kMax = 512;
inline void dsts(const std::uint32_t *d, std::size_t n, std::set<std::uint64_t> &o) { // the pages the job's own packets write
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = d[i];
        if ((h >> 30) != 3u) { ++i; continue; }
        const std::uint32_t op = (h >> 8) & 0xffu;
        const std::size_t len = ((h >> 16) & 0x3fffu) + 2u;
        auto at = [&](std::size_t lo) { if (i + lo + 1 < n) o.insert(((static_cast<std::uint64_t>(d[i + lo]) | (static_cast<std::uint64_t>(d[i + lo + 1] & 0xffffu) << 32)) & ~0xfffull)); };
        if (op == 0x49) at(3);
        else if (op == 0x37 || op == 0x47 || op == 0x1e) at(2);
        else if (op == 0x50) at(4);
        else if (op == 0x40) at(3);
        i += len;
    }
}
} // namespace ro451
SubmitResult Device::submit_impl(std::span<const std::uint32_t> ib, const policy::FilterOptions &opt,
''')

sub("    if (r.rc == 0 && pi451::detect_on() && !pi_snaps.empty()) pi451::record(cur, ring, req.seq_no, std::move(pi_snaps)); // exp 0451 (tag pi451)\n",
    r'''    if (r.rc == 0 && ro451::on() && ring == kGfxRing && !pi_snaps.empty() && (ro451::t0(), ro451::now() - ro451::t0() >= ro451::after_s())) { // exp 0451 (tags ro451, ra451)
        std::set<std::uint64_t> ro_pages, ro_dst;
        for (const auto &ro_s : pi_snaps) {
            const std::uint64_t ro_a = reinterpret_cast<std::uint64_t>(ro_s.src);
            if (ro_a == 0 || ro_s.n == 0 || ro_a >= 0x1000'0000'0000ull) continue;
            for (std::uint64_t ro_p = ro_a & ~0xfffull; ro_p < ro_a + ro_s.n * 4; ro_p += 0x1000) ro_pages.insert(ro_p);
            ro451::dsts(ro_s.src, ro_s.n, ro_dst);
        }
        std::vector<std::uint64_t> ro_fresh;
        for (std::uint64_t ro_p : ro_pages) if (ro451::g_seen.insert(ro_p).second) ro_fresh.push_back(ro_p);
        if (!ro_fresh.empty()) {
            struct RoB { std::uint64_t ro_ino, f0, f1, va, size, bo_off; bool ro; };
            std::vector<RoB> ro_all;
            ro_all.reserve(impl_->shared_maps.size());
            for (const auto &ro_m : impl_->shared_maps) {
                const SharedBo *ro_b = impl_->shared_bo_locked(ro_m.id);
                if (ro_b == nullptr || ro_b->gp_ino == 0) continue;
                ro_all.push_back({ro_b->gp_ino, ro_b->gp_off + ro_m.bo_offset, ro_b->gp_off + ro_m.bo_offset + ro_m.size, ro_m.va, ro_m.size, ro_m.bo_offset, ro_m.readonly});
            }
            std::size_t n_trap = 0, n_dst = 0, n_nomap = 0;
            for (std::uint64_t ro_pg : ro_fresh) {
                const SharedMap *ro_own = nullptr;
                for (const auto &ro_m : impl_->shared_maps) if (ro_pg >= ro_m.va && ro_pg < ro_m.va + ro_m.size) { ro_own = &ro_m; break; }
                if (ro_own == nullptr) { n_nomap++; continue; }
                const SharedBo *ro_b = impl_->shared_bo_locked(ro_own->id);
                const std::uint64_t ro_boff = ro_own->bo_offset + (ro_pg - ro_own->va);
                const std::uint64_t ro_ino = ro_b != nullptr ? ro_b->gp_ino : 0, ro_fo = (ro_b != nullptr ? ro_b->gp_off : 0) + ro_boff;
                std::size_t ro_cover = 0;
                for (const RoB &ro_x : ro_all)
                    if (ro_x.ro_ino == ro_ino && ro_fo >= ro_x.f0 && ro_fo < ro_x.f1) {
                        ro_cover++;
                        const std::uint64_t ro_ava = ro_x.va + (ro_fo - ro_x.f0);
                        if (ro_ava != ro_pg) {
                            ro451::g_alias++;
                            std::fprintf(stderr, "[bc5] exp 0451 (tag ra451): ALIAS: command page 0x%llx (seq %llu; memfd inode %llu offset 0x%llx) is also GPU VA 0x%llx, in the mapping 0x%llx+0x%llx at BO offset 0x%llx%s (#%llu)\n",
                                         static_cast<unsigned long long>(ro_pg), static_cast<unsigned long long>(req.seq_no), static_cast<unsigned long long>(ro_ino), static_cast<unsigned long long>(ro_fo),
                                         static_cast<unsigned long long>(ro_ava), static_cast<unsigned long long>(ro_x.va), static_cast<unsigned long long>(ro_x.size), static_cast<unsigned long long>(ro_x.bo_off),
                                         ro_x.ro ? ", read-only" : ", WRITABLE", static_cast<unsigned long long>(ro451::g_alias));
                        }
                    }
                if (ro_cover == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag ra451): command page 0x%llx: no shared mapping's backing covers its own file page (inode %llu offset 0x%llx)\n",
                                             static_cast<unsigned long long>(ro_pg), static_cast<unsigned long long>(ro_ino), static_cast<unsigned long long>(ro_fo));
                if (ro_dst.count(ro_pg) != 0) { n_dst++; continue; }
                if (ro_own->readonly || ro451::g_trapped.size() >= ro451::kMax) continue;
                const int ro_rc = amdgpu_bo_va_op_raw(impl_->dev, ro_own->bo, ro_boff, 0x1000, ro_pg, AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_EXECUTABLE, AMDGPU_VA_OP_REPLACE);
                if (ro_rc == 0) ro451::g_trapped.insert(ro_pg), n_trap++;
                else ro451::g_fail++;
                if (ro_rc != 0 || ro451::g_trapped.size() <= 8)
                    std::fprintf(stderr, "[bc5] exp 0451 (tag ro451): page 0x%llx (BO offset 0x%llx of the mapping 0x%llx+0x%llx) read-only on the GPU: rc %d\n",
                                 static_cast<unsigned long long>(ro_pg), static_cast<unsigned long long>(ro_boff), static_cast<unsigned long long>(ro_own->va), static_cast<unsigned long long>(ro_own->size), ro_rc);
            }
            std::fprintf(stderr, "[bc5] exp 0451 (tag ro451): gfx seq %llu at %.3f (%.1f s after the first submit): %zu pages in %zu pieces, %zu new; %zu trapped now (%zu in all), %zu left writable (the job writes them), %zu not in a shared mapping; aliases so far %llu, failed REPLACEs %llu\n",
                         static_cast<unsigned long long>(req.seq_no), ro451::now(), ro451::now() - ro451::t0(), ro_pages.size(), pi_snaps.size(), ro_fresh.size(), n_trap, ro451::g_trapped.size(), n_dst, n_nomap,
                         static_cast<unsigned long long>(ro451::g_alias), static_cast<unsigned long long>(ro451::g_fail));
        }
    }
    if (r.rc == 0 && pi451::detect_on() && !pi_snaps.empty()) pi451::record(cur, ring, req.seq_no, std::move(pi_snaps)); // exp 0451 (tag pi451)
''')
open(out, "wb").write(t.encode("utf-8"))
print("ro451b: command pages read-only on the GPU, alias census (BC5_0451_RO_TRAP=1)")
