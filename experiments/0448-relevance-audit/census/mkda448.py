#!/usr/bin/env python3
# BC5 exp 0448 (tag da448): the indirect draw argument journal of experiment 0381, extended. It reads only: CPU reads
# of the title's argument memory at submit and after the job, no packet is added or changed.
# What the journal could not say (kit/STALL-CATCHER-PLAN.md): it read DRAW_INDIRECT and DRAW_INDEX_INDIRECT only
# (the MULTI forms are most of a frame's indirect draws on the second title), it printed one flagged draw in 4,096
# after the first 256, and it kept no count of what the host's check would skip.
# With BC5_DIRECT_DRAW_ARGS_JOURNAL=2 (the journal's own switch; "1" is byte for byte the journal as before):
#   - DRAW_INDIRECT_MULTI (0x2c) and DRAW_INDEX_INDIRECT_MULTI (0x38) are read too: up to 8 argument sets a packet
#     (data offset + k * stride from SET_BASE index 1; draw count in body dword 5, stride in body dword 8, as Mesa's
#     radv_cs_emit_indirect_draw_packet emits the packet, src/amd/vulkan/radv_cmd_buffer.c);
#   - every draw flagged when its job has ended is printed (the first 50,000, then one in 4,096), with the time
#     (monotonic seconds, the journal's clock), the job's sequence number, the packet, base and address, and for a
#     MULTI packet which of its sets; a draw flagged only at submit keeps the old budget (256, then one in 4,096);
#   - each summary gets a second line "draw-args periodic2": MULTI packets and their sets read, and the draws over
#     the check's limits (vertex or instance count) at submit and after the job, single and MULTI apart. The check
#     itself covers the single forms only; the MULTI count says what it would meet there.
# The backend's direct.cpp only (the one journal file the private build takes from the kit's backend directory).
# Usage: python3 mkda448.py <backend dir>   (src/direct.cpp, mkcb448.py applied or not)
import os
import sys

assert len(sys.argv) == 2, 'usage: mkda448.py <backend dir>'
P = os.path.join(sys.argv[1], 'src', 'direct.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
assert 'da448' not in raw, 'direct.cpp: already applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')

FREE = r'''// Experiment 0448 (tag da448): the 0381 journal's extension, BC5_DIRECT_DRAW_ARGS_JOURNAL=2 (mkda448.py). CPU reads only.
namespace da448 {
constexpr std::uint32_t kMaxSets = 8; // argument sets read per MULTI packet
// A MULTI record keeps its set number in bits 27:24 of Rec::at and the sets read minus one in bits 31:28.
inline bool multi_op(std::uint32_t op) { return op == 0x2c || op == 0x38; }
// Appends the argument sets of every DRAW_INDIRECT_MULTI / DRAW_INDEX_INDIRECT_MULTI of ib to out.
inline void scan_multi(std::span<const std::uint32_t> ib, std::uint64_t base_in, const draw_args::Reader &read,
                       std::vector<draw_args::Rec> &out, std::uint32_t &unbased, std::uint64_t &packets) {
    std::uint64_t base = base_in;
    for (std::size_t i = 0; i < ib.size();) {
        const std::uint32_t h = ib[i], type = h >> 30, count = (h >> 16) & 0x3fffu;
        const std::size_t len = (type == 3 || type == 0) ? (count == 0x3fffu ? 1 : count + 2) : 1;
        if (i + len > ib.size()) break;
        const std::uint32_t op = (h >> 8) & 0xffu;
        if (type == 3 && op == 0x11 && len >= 4 && (ib[i + 1] & 0xfu) == 1)
            base = (static_cast<std::uint64_t>(ib[i + 2]) & ~3ull) | (static_cast<std::uint64_t>(ib[i + 3] & 0xffffu) << 32);
        if (type == 3 && multi_op(op) && len >= 10) {
            if (base == 0) {
                unbased++;
            } else {
                packets++;
                const std::uint32_t sets = std::min(std::max(ib[i + 5], 1u), kMaxSets);
                const std::uint32_t stride = ib[i + 8] != 0 ? ib[i + 8] : (op == 0x38 ? 20u : 16u);
                for (std::uint32_t k = 0; k < sets; ++k) {
                    draw_args::Rec r;
                    r.at = (static_cast<std::uint32_t>(i) & 0xffffffu) | (k << 24) | ((sets - 1) << 28);
                    r.op = op;
                    r.base = base;
                    r.addr = base + ib[i + 1] + static_cast<std::uint64_t>(k) * stride;
                    r.read = read && read(r.addr, r.v);
                    out.push_back(r);
                }
            }
        }
        i += len;
    }
}
// One line of the extended journal (no newline).
inline std::string text(double t, std::uint64_t seq, const draw_args::Rec &r0, std::uint32_t f0, const char *then_phase,
                        const draw_args::Rec &r1, std::uint32_t f1) {
    draw_args::Rec a = r0, b = r1;
    char head[352], tail[64] = "";
    std::snprintf(head, sizeof(head), "t=%.3f ", t);
    if (multi_op(r0.op)) {
        a.at = b.at = r0.at & 0xffffffu;
        std::snprintf(tail, sizeof(tail), " multi set %u of %u read", (r0.at >> 24) & 0xfu, ((r0.at >> 28) & 0xfu) + 1);
    }
    return head + draw_args::line("submit", seq, a, f0, then_phase, &b, f1) + tail;
}
} // namespace da448

'''

MEMBERS = r'''    // Experiment 0448 (tag da448): BC5_DIRECT_DRAW_ARGS_JOURNAL=2, the extended journal (mkda448.py).
    bool env_draw_args2 = false;
    std::uint64_t da448_multi_packets = 0, da448_multi_sets = 0, da448_lines = 0;
    std::uint64_t da448_over_submit[2] = {0, 0}, da448_over_done[2] = {0, 0}; // [single, MULTI]
    void da448_note(std::uint64_t seq, const draw_args::Rec &r0, std::uint32_t f0, const draw_args::Rec &r1, std::uint32_t f1,
                    bool timed_out) { // da_mu held
        const std::uint32_t over = draw_args::kOverVertices | draw_args::kOverInstances;
        if (f1 & over) da448_over_done[da448::multi_op(r0.op) ? 1 : 0]++;
        bool print = timed_out;
        if (!print && f1 != 0) print = da448_lines++ < 50000 || da448_lines % 4096 == 0;
        if (!print && f0 != 0) print = da_loud++ < 256 || da_loud % 4096 == 0;
        if (!print) return;
        const double t = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
        std::fprintf(stderr, "bc5-direct: exp 0381 %s\n", da448::text(t, seq, r0, f0, timed_out ? "timeout" : "done", r1, f1).c_str());
    }
'''


def rep(a, b):
    global s
    assert s.count(a) == 1, 'anchor %r found %d times, not 1' % (a[:70], s.count(a))
    s = s.replace(a, b)


rep('struct Device::Impl {\n', FREE + 'struct Device::Impl {\n')
rep('    bool env_draw_args = false;\n', '    bool env_draw_args = false;\n' + MEMBERS)
rep('        da.unbased += unbased;\n',
    '        da.unbased += unbased;\n'
    '        if (env_draw_args2) // experiment 0448 (tag da448)\n'
    '            for (const auto &r : recs) {\n'
    '                const int m = da448::multi_op(r.op) ? 1 : 0;\n'
    '                da448_multi_sets += static_cast<std::uint64_t>(m);\n'
    '                if (draw_args::classify(r, da_limits) & (draw_args::kOverVertices | draw_args::kOverInstances)) da448_over_submit[m]++;\n'
    '            }\n')
rep('            if (timed_out || ((f0 | f1) != 0 && (da_loud++ < 256 || da_loud % 4096 == 0)))\n',
    '            if (env_draw_args2) { // experiment 0448 (tag da448): every draw flagged after its job is printed\n'
    '                da448_note(seq, recs[k], f0, done[k], f1, timed_out);\n'
    '                continue;\n'
    '            }\n'
    '            if (timed_out || ((f0 | f1) != 0 && (da_loud++ < 256 || da_loud % 4096 == 0)))\n')
rep('                     da_limits.vertices, da_limits.instances);\n',
    '                     da_limits.vertices, da_limits.instances);\n'
    '        if (env_draw_args2) // experiment 0448 (tag da448)\n'
    '            std::fprintf(stderr,\n'
    '                         "bc5-direct: exp 0381 draw-args %s2: MULTI packets %llu with %llu argument sets read (at most %u a packet); over the check\'s limits at submit: single %llu, MULTI %llu; after the job: single %llu, MULTI %llu; lines of draws flagged after the job %llu\\n",\n'
    '                         when, static_cast<unsigned long long>(da448_multi_packets), static_cast<unsigned long long>(da448_multi_sets), da448::kMaxSets,\n'
    '                         static_cast<unsigned long long>(da448_over_submit[0]), static_cast<unsigned long long>(da448_over_submit[1]),\n'
    '                         static_cast<unsigned long long>(da448_over_done[0]), static_cast<unsigned long long>(da448_over_done[1]),\n'
    '                         static_cast<unsigned long long>(da448_lines));\n')
a = '        d->impl_->env_draw_args = true; // experiment 0381'
assert s.count(a) == 1, 'the switch line is found %d times' % s.count(a)
j = s.index('\n', s.index(a)) + 1
s = s[:j] + '        d->impl_->env_draw_args2 = std::strcmp(e, "2") == 0; // experiment 0448 (tag da448): the extended journal\n' + s[j:]
rep('        da_recs = draw_args::scan(main_out, base0, &Impl::da_read, &unbased);\n',
    '        da_recs = draw_args::scan(main_out, base0, &Impl::da_read, &unbased);\n'
    '        if (impl_->env_draw_args2) { // experiment 0448 (tag da448): the MULTI forms too\n'
    '            std::lock_guard<std::mutex> g(impl_->da_mu);\n'
    '            da448::scan_multi(main_out, base0, &Impl::da_read, da_recs, unbased, impl_->da448_multi_packets);\n'
    '        }\n')
for inc in ('#include <span>\n', '#include <string>\n', '#include <vector>\n'):
    if inc not in s:
        rep('#include <algorithm>\n', '#include <algorithm>\n' + inc)
open(P, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkda448: direct.cpp')
