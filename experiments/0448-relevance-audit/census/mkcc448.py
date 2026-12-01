#!/usr/bin/env python3
# BC5 exp 0448 (tag cc448): a count of the CONTEXT_CONTROL packets a run sends. It reads only.
# Why: the test of BC5_0439_PASS_CONTEXT_CONTROL needs a line that says whether the title's own CONTEXT_CONTROL
# values reached the GPU; the journal's "submit #" lines carry that count but are not written in the quiet journal.
# The count runs only when BC5_0439_PASS_CONTEXT_CONTROL is in the environment at all ("0" for the control run, "1"
# for the run that passes the packets), so no new word enters the builds. About every 2 s, on stderr:
#   bc5-direct: exp 0448 context control: t=<s> jobs N, CONTEXT_CONTROL packets P, rewritten to the forced value R,
#   sent on with another value S (the pass word is on|off)
# P counts the packets in the filtered stream of the job's top level (the host's prefix among them, which always
# carries the forced value); R is the filter's own count; S are those that reach the GPU with a value that is not
# the forced one. Expected: word off: S = 0; word on: R = 0 and S the title's own packets.
# The backend's direct.cpp only. Usage: python3 mkcc448.py <backend dir>
import os
import sys

assert len(sys.argv) == 2, 'usage: mkcc448.py <backend dir>'
P = os.path.join(sys.argv[1], 'src', 'direct.cpp')
raw = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
assert 'cc448' not in raw, 'direct.cpp: already applied'
crlf = '\r\n' in raw
s = raw.replace('\r\n', '\n')

FREE = r'''// Experiment 0448 (tag cc448): the CONTEXT_CONTROL packets of the filtered top-level stream, counted when
// BC5_0439_PASS_CONTEXT_CONTROL is set to anything (mkcc448.py). A count only.
namespace cc448 {
inline void note(const std::uint32_t *out, std::size_t n, std::uint64_t rewrites) {
    static const char *const word = std::getenv("BC5_0439_PASS_CONTEXT_CONTROL");
    if (word == nullptr) return;
    static std::atomic<std::uint64_t> jobs{0}, packets{0}, rewritten{0}, other{0};
    static std::atomic<std::int64_t> last{0};
    jobs++;
    rewritten += rewrites;
    for (std::size_t i = 0; i < n;) {
        const std::uint32_t h = out[i], type = h >> 30, count = (h >> 16) & 0x3fffu;
        const std::size_t len = (type == 3 || type == 0) ? (count == 0x3fffu ? 1 : count + 2) : 1;
        if (i + len > n) break;
        if (type == 3 && ((h >> 8) & 0xffu) == 0x28 && len >= 3) { // CONTEXT_CONTROL: load enables, shadow enables
            packets++;
            if (out[i + 1] != 0x80000000u || out[i + 2] != 0x80000000u) other++;
        }
        i += len;
    }
    const double now = std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
    const std::int64_t slot = static_cast<std::int64_t>(now / 2.0);
    std::int64_t l = last.load();
    if (slot > l && last.compare_exchange_strong(l, slot))
        std::fprintf(stderr, "bc5-direct: exp 0448 context control: t=%.3f jobs %llu, CONTEXT_CONTROL packets %llu, rewritten to the forced value %llu, sent on with another value %llu (the pass word is %s)\n",
                     now, static_cast<unsigned long long>(jobs.load()), static_cast<unsigned long long>(packets.load()),
                     static_cast<unsigned long long>(rewritten.load()), static_cast<unsigned long long>(other.load()),
                     (word[0] != 0 && !(word[0] == '0' && word[1] == 0)) ? "on" : "off");
}
} // namespace cc448

'''


def rep(a, b):
    global s
    assert s.count(a) == 1, 'anchor %r found %d times, not 1' % (a[:70], s.count(a))
    s = s.replace(a, b)


rep('struct Device::Impl {\n', FREE + 'struct Device::Impl {\n')
rep('    policy::filter(policy::Policy::builtin(), ib, main_out, fopt, r.filter);\n',
    '    policy::filter(policy::Policy::builtin(), ib, main_out, fopt, r.filter);\n'
    '    cc448::note(main_out.data(), main_out.size(), r.filter.context_control_rewrites); // experiment 0448 (tag cc448): a count only\n')
open(P, 'wb').write((s.replace('\n', '\r\n') if crlf else s).encode('utf-8', 'surrogateescape'))
print('mkcc448: direct.cpp')
