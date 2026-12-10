#!/usr/bin/env python3
# exp 0454 (tag ib454, 2026-12-09): a guard for bake 0454's soft CP. exp 0451's u91 died in SoftCp::execute reading
# 0x340: execute was entered from indirect_buffer with an IB target below one page (buf + 4*i = 0x340). The soft CP
# reads an IB's target as a host pointer; Linux maps nothing below vm.mmap_min_addr (65536 on the box, read
# 2026-12-09; Documentation/admin-guide/sysctl/vm.rst, mmap_min_addr), so such a target can only fault the host.
# R1: indirect_buffer does not follow a target below 0x10000 (as it does not follow address 0); normal counts it.
# R2: when rs454 gave the job's copied words and their IB target is below the floor, the guest's own packet is used
#     instead (fail soft to guest memory, rs454's own fallback); R1 still applies to it.
# R3/R4 (normal only): the two counts are declared beside rs454's cost counts and printed on a line of their own each
#     time rs454's cost line is printed ("tag ib454): N IB targets below 0x10000 not followed, M taken from the guest").
# Usage: mkib454.py <unit in> [<unit out>] (in place when no out). Every replacement must match exactly once.
import sys
src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else src
b = open(src, 'rb').read()
if b.count(b'\r'):
    sys.exit('CR in the unit')
NL = b'\\n'  # a C "\n" inside a string literal
reps = []

r1_old = (b'static bool indirect_buffer(const uint32_t* p, int depth) {\n'
          b'\tconst uint64_t a     = addr64(p[1], p[2], 0xffu);\n'
          b'\tconst uint32_t size  = p[3] & 0xfffffu;\n'
          b'\tconst bool     rule  = bc5::ib_chain::enabled();\n'
          b'\tconst bool     chain = rule && bc5::ib_chain::is_chain(p[3]);\n'
          b'\tif (a == 0 || size == 0 || (depth >= 4 && !chain)) {\n'
          b'\t\treturn false;\n'
          b'\t}\n')
r1_new = (b'static constexpr uint64_t kIb454Floor = 0x10000; // exp 0454 (tag ib454): vm.mmap_min_addr: nothing is mapped below it\n'
          b'static bool ib454_low(const uint32_t* p) { // exp 0454 (tag ib454): an IB target that can only fault the host\n'
          b'\tconst uint64_t a = addr64(p[1], p[2], 0xffu);\n'
          b'\treturn a != 0 && a < kIb454Floor;\n'
          b'}\n'
          + r1_old +
          b'\tif (a < kIb454Floor) { // exp 0454 (tag ib454): not followed, as address 0 is not\n'
          b'#ifndef BC5_LEAN\n'
          b'\t\tconst uint64_t k = g_ib454_refused.fetch_add(1, std::memory_order_relaxed) + 1;\n'
          b'\t\tif (k <= 16 || (k & (k - 1)) == 0)\n'
          b'\t\t\tstd::fprintf(stderr, "[bc5] exp 0454 (tag ib454): %llu IB targets below 0x10000 not followed (this one 0x%llx, %u dwords, depth %d; %llu taken from the guest instead of the job\'s words)' + NL + b'",\n'
          b'\t\t\t             static_cast<unsigned long long>(k), static_cast<unsigned long long>(a), size, depth, static_cast<unsigned long long>(g_ib454_guest.load()));\n'
          b'#endif\n'
          b'\t\treturn false;\n'
          b'\t}\n')
reps.append((r1_old, r1_new))

r2_old = (b'\t\t\t\tcase IT_INDIRECT_BUFFER:\n'
          b'\t\t\t\tcase IT_INDIRECT_BUFFER_CNST:\n'
          b'\t\t\t\t\tif (indirect_buffer(p, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n'
          b'\t\t\t\t\tbreak;\n')
r2_new = (b'\t\t\t\tcase IT_INDIRECT_BUFFER:\n'
          b'\t\t\t\tcase IT_INDIRECT_BUFFER_CNST: {\n'
          b'\t\t\t\t\tconst uint32_t* q = p;\n'
          b'\t\t\t\t\tif (q != buf + i && ib454_low(q)) { // exp 0454 (tag ib454): the copy\'s target cannot be read: the guest\'s packet\n'
          b'\t\t\t\t\t\tq = buf + i;\n'
          b'#ifndef BC5_LEAN\n'
          b'\t\t\t\t\t\tg_ib454_guest.fetch_add(1, std::memory_order_relaxed);\n'
          b'#endif\n'
          b'\t\t\t\t\t}\n'
          b'\t\t\t\t\tif (indirect_buffer(q, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n'
          b'\t\t\t\t\tbreak;\n'
          b'\t\t\t\t}\n')
reps.append((r2_old, r2_new))

r3_old = (b'#ifndef BC5_LEAN\n'
          b'static std::atomic<uint64_t> g_rs454_copies {0}, g_rs454_bytes {0}, g_rs454_ns {0};\n'
          b'#endif\n')
r3_new = (b'#ifndef BC5_LEAN\n'
          b'static std::atomic<uint64_t> g_rs454_copies {0}, g_rs454_bytes {0}, g_rs454_ns {0};\n'
          b'static std::atomic<uint64_t> g_ib454_refused {0}, g_ib454_guest {0}; // exp 0454 (tag ib454): counted in indirect_buffer and the IB case\n'
          b'#endif\n')
reps.append((r3_old, r3_new))

r4_old = (b'\tif ((k >= 1024 && (k & (k - 1)) == 0) || (k % 65536) == 0)\n'
          b'\t\tstd::fprintf(stderr, "[bc5] exp 0454 (tag rs454): cost: %llu job copies, %llu bytes, %llu ns (%.1f ns per KiB) by t %.1f s' + NL + b'", static_cast<unsigned long long>(k),\n'
          b'\t\t             static_cast<unsigned long long>(by), static_cast<unsigned long long>(tn), by != 0 ? static_cast<double>(tn) * 1024.0 / static_cast<double>(by) : 0.0, Direct::timing_now());\n')
r4_new = (b'\tif ((k >= 1024 && (k & (k - 1)) == 0) || (k % 65536) == 0) {\n'
          b'\t\tstd::fprintf(stderr, "[bc5] exp 0454 (tag rs454): cost: %llu job copies, %llu bytes, %llu ns (%.1f ns per KiB) by t %.1f s' + NL + b'", static_cast<unsigned long long>(k),\n'
          b'\t\t             static_cast<unsigned long long>(by), static_cast<unsigned long long>(tn), by != 0 ? static_cast<double>(tn) * 1024.0 / static_cast<double>(by) : 0.0, Direct::timing_now());\n'
          b'\t\tstd::fprintf(stderr, "[bc5] exp 0454 (tag ib454): %llu IB targets below 0x10000 not followed, %llu taken from the guest, by t %.1f s' + NL + b'", // exp 0454 (tag ib454)\n'
          b'\t\t             static_cast<unsigned long long>(g_ib454_refused.load()), static_cast<unsigned long long>(g_ib454_guest.load()), Direct::timing_now());\n'
          b'\t}\n')
reps.append((r4_old, r4_new))

for k, (o, n) in enumerate(reps, 1):
    c = b.count(o)
    if c != 1:
        sys.exit(f'R{k}: {c} matches')
    b = b.replace(o, n, 1)
open(dst, 'wb').write(b)
print(f'{len(reps)} replacements')
