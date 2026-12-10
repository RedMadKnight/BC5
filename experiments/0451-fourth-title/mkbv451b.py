# BC5 exp 0451 (u82, tags bv451, wk451): the backend's direct.cpp, last in the u82 backend list (after mkgp451b.py and
# mkwr451b.py).
# usage: python3 -I mkbv451b.py <direct.cpp> <out>
#
# bv451: bc5_bv451_backing(a, out, n), a page's GPU backing (BC5's userptr or imported-memfd mapping that holds it, with
#   the memfd inode and offset) against its CPU backing (/proc/self/maps), al451's comparison for any page. Returns 1
#   (the same backing), 0 (a mismatch or no BC5 mapping), -1 (no device yet). For mkwk451h.py's bp451 view lines.
# wk451: kr451's stop record takes the waves first (bc5_wv451_kernel, the unit's, BC5_0451_WAVES_KERNEL=1), then its
#   own records as before, then bp451's view of the last build's pointers (bc5_bp451_stall, BC5_0451_BUILD_PRODUCERS_LOG=1).
#   Both are weak: without the unit's definitions nothing changes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("inline std::mutex g_probe_mu;\n",
    "inline std::mutex g_probe_mu;\n"
    "inline std::function<int(std::uint64_t, std::string &)> g_backing; // exp 0451 (u82, tag bv451)\n")

MEMBER = r'''    int bv451_backing(std::uint64_t pg, std::string &o) { // exp 0451 (u82, tag bv451): al451's comparison for one page
        std::unique_lock<std::mutex> lk(mutex, std::defer_lock);
        for (int t = 0; t < 200 && !lk.try_lock(); ++t) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        if (!lk.owns_lock()) {
            o = "the device lock was held for 200 ms: not compared";
            return 0;
        }
        char s[512];
        std::uint64_t c_ino = 0, c_off = 0;
        std::string c_path;
        const bool c_ok = gp451::cpu_backing(pg, c_ino, c_off, c_path);
        for (const auto &u : userptrs)
            if (pg >= u.va && pg < u.va + u.size) {
                std::snprintf(s, sizeof s, "GPU: a userptr BO over the CPU's own pages (0x%llx+0x%llx); CPU: %s: the same backing", static_cast<unsigned long long>(u.va),
                              static_cast<unsigned long long>(u.size), c_ok ? c_path.c_str() : "(not in /proc/self/maps)");
                o = s;
                return c_ok ? 1 : 0;
            }
        for (const auto &m : shared_maps)
            if (pg >= m.va && pg < m.va + m.size) {
                const SharedBo *b = shared_bo_locked(m.id);
                const std::uint64_t g_ino = b != nullptr ? b->gp_ino : 0, g_off = (b != nullptr ? b->gp_off : 0) + m.bo_offset + (pg - m.va);
                const bool same = c_ok && c_ino == g_ino && c_off == g_off;
                std::snprintf(s, sizeof s, "GPU: memfd inode %llu offset 0x%llx (map 0x%llx+0x%llx%s); CPU: %s inode %llu offset 0x%llx: %s", static_cast<unsigned long long>(g_ino),
                              static_cast<unsigned long long>(g_off), static_cast<unsigned long long>(m.va), static_cast<unsigned long long>(m.size), m.readonly ? ", read-only" : "",
                              c_ok ? c_path.c_str() : "(not in /proc/self/maps)", static_cast<unsigned long long>(c_ino), static_cast<unsigned long long>(c_off),
                              same ? "the same backing" : "BACKING MISMATCH");
                o = s;
                return same ? 1 : 0;
            }
        std::snprintf(s, sizeof s, "no BC5 mapping holds it; CPU: %s", c_ok ? c_path.c_str() : "(not in /proc/self/maps)");
        o = s;
        return 0;
    }
'''
sub("    bool vd439_any_busy() const { // tag va439s: any ring, whatever the mode\n",
    MEMBER + "    bool vd439_any_busy() const { // tag va439s: any ring, whatever the mode\n")

sub("    if (gp_id != 0) {\n        gp451::t_pend = gp451::Pend {};\n",
    "    if (gp_id != 0) {\n"
    "        { // exp 0451 (u82, tag bv451): the backing comparison's hook\n"
    "            static std::once_flag bv_once;\n"
    "            Impl *bv_im = impl_.get();\n"
    "            std::call_once(bv_once, [bv_im] { gp451::g_backing = [bv_im](std::uint64_t a, std::string &o) { return bv_im->bv451_backing(a, o); }; });\n"
    "        }\n"
    "        gp451::t_pend = gp451::Pend {};\n")

sub("extern \"C\" void bc5_gp451_stall() { bc5::direct::gp451::stall(); }\n",
    "extern \"C\" void bc5_gp451_stall() { bc5::direct::gp451::stall(); }\n"
    "// exp 0451 (u82, tag bv451): see mkbv451b.py\n"
    "extern \"C\" int bc5_bv451_backing(std::uint64_t a, char *out, std::size_t n) {\n"
    "    if (!bc5::direct::gp451::g_backing) return -1;\n"
    "    std::string o;\n"
    "    const int r = bc5::direct::gp451::g_backing(a, o);\n"
    "    if (out != nullptr && n != 0) std::snprintf(out, n, \"%s\", o.c_str());\n"
    "    return r;\n"
    "}\n")

sub("namespace kr451 { // exp 0451 (tags kr451, kc451): see mkwr451b.py\n",
    "extern \"C\" __attribute__((weak)) void bc5_wv451_kernel(const char *why); // exp 0451 (u82, tag wk451): the unit's\n"
    "extern \"C\" __attribute__((weak)) void bc5_bp451_stall(const char *why);  // exp 0451 (u82, tag bp451): the unit's\n"
    "namespace kr451 { // exp 0451 (tags kr451, kc451): see mkwr451b.py\n")
sub("    std::fprintf(stderr, \"[bc5] exp 0451 (tag kr451): the full stop record is taken now: %s\\n\", why);\n    std::fflush(stderr);\n",
    "    std::fprintf(stderr, \"[bc5] exp 0451 (tag kr451): the full stop record is taken now: %s\\n\", why);\n    std::fflush(stderr);\n"
    "    if (bc5_wv451_kernel != nullptr) bc5_wv451_kernel(why); // exp 0451 (u82, tag wk451): the waves first\n")
sub("    wg451::fire(why);\n    std::fprintf(stderr, \"[bc5] exp 0451 (tag kr451): the stop record is done\\n\");\n",
    "    wg451::fire(why);\n"
    "    if (bc5_bp451_stall != nullptr) bc5_bp451_stall(why); // exp 0451 (u82, tag bp451): the last build's pointers, GPU view against CPU view\n"
    "    std::fprintf(stderr, \"[bc5] exp 0451 (tag kr451): the stop record is done\\n\");\n")

open(out, "wb").write(t.encode("utf-8"))
print("bv451b: page backing comparison for any page; kr451 takes the waves first and bp451's view last")
