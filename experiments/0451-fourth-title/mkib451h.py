# BC5 exp 0451 (u92, tags ib454 and ib454b, ported): exp 0454's guard against a soft-CP IB target the host cannot read,
# brought into exp 0451's unit (bc5LleAgc.cpp). Source: branch exp/0454-split-completion-queues,
# experiments/0454-split-completion-queues/ib454/mkib454.py (commit 79071385) and mkib454b.py (commit 6a9149ad, written
# there, not yet built), plus the coordinator's fail-closed rule for a null mapping list. Ported, not rewritten: the rules
# and the lines are exp 0454's; what differs is named below.
#
# Why (RUNS.md, "u91 ... two runs", run 1): u91 run 1 died in SoftCp::execute reading buf = 0x340, entered from
# indirect_buffer() with a target below one page; indirect_buffer only refuses address 0 and size 0. In exp 0451's unit
# the packet the replay uses is `at` (rs454's copied words, or the guest's), so a stale link in the copy can be followed.
#
# R1 (ib454): indirect_buffer() does not follow a target below 0x10000 (vm.mmap_min_addr on the box: nothing is mapped
#     there), as it does not follow address 0; normal counts and prints it (power-of-two lines).
# R2 (ib454 + ib454b): in execute()'s IB case, when the packet used is the copy (p != buf + i) and its target is below the
#     floor, or its four words differ from the guest's and its target is not GPU-mapped, the guest's packet is used
#     instead if it is the same packet kind and its own target is mapped; otherwise the link is not followed. Then
#     rs454's own rule (rs454_link_ok) applies to the packet chosen, as before.
# R3 (fail closed, the coordinator's rule): the mapping test of R2 is a new Direct::ib451_gpu_mapped, which answers "not
#     mapped" when there is no device or no mapping list (lw448_gpu_mapped answers "mapped" there and is left as it is).
#     The build without KYTY_BC5_DIRECT gets a stub (false), beside lw448's stub.
# Differs from exp 0454: no hook on rs454's cost line (exp 0451's unit has none); the counts print on their own.
# No switch: a guard against reading an unmapped host address (it can only crash the host), as in exp 0454.
# usage: python3 -I mkib451h.py <bc5LleAgc.cpp> <out>
import sys

src, dst = sys.argv[1], sys.argv[2]
b = open(src, 'rb').read().decode()
if '\r' in b:
    sys.exit('CR in the unit')
if 'tag ib451' in b or 'tag ib454)' in b:
    sys.exit('ib454/ib451 already in')
reps = []

# R3: the strict mapping test, declared beside lw448's, defined beside it, stubbed beside its stub
reps.append(('static bool lw448_gpu_mapped(uint64_t a, uint64_t bytes);           // exp 0448 (tag lw448): below, with r438\n',
             'static bool lw448_gpu_mapped(uint64_t a, uint64_t bytes);           // exp 0448 (tag lw448): below, with r438\n'
             'static bool ib451_gpu_mapped(uint64_t a, uint64_t bytes);           // exp 0451 (u92, tag ib451): below; false with no device or no list\n'))
reps.append(('static bool lw448_gpu_mapped(uint64_t a, uint64_t bytes) {\n'
             '\tif (!g_dev) return true;\n'
             '\tconst auto maps = g_dev->sorted_mappings();\n'
             '\treturn maps == nullptr || covered_sorted(*maps, a, bytes);\n'
             '}\n',
             'static bool lw448_gpu_mapped(uint64_t a, uint64_t bytes) {\n'
             '\tif (!g_dev) return true;\n'
             '\tconst auto maps = g_dev->sorted_mappings();\n'
             '\treturn maps == nullptr || covered_sorted(*maps, a, bytes);\n'
             '}\n'
             'static bool ib451_gpu_mapped(uint64_t a, uint64_t bytes) { // exp 0451 (u92, tag ib451): exp 0454\'s rule, failing closed\n'
             '\tif (!g_dev) return false;\n'
             '\tconst auto maps = g_dev->sorted_mappings();\n'
             '\treturn maps != nullptr && covered_sorted(*maps, a, bytes);\n'
             '}\n'))
reps.append(('static bool lw448_gpu_mapped(uint64_t, uint64_t) { return true; } // exp 0448 (tag lw448)\n',
             'static bool lw448_gpu_mapped(uint64_t, uint64_t) { return true; } // exp 0448 (tag lw448)\n'
             'static bool ib451_gpu_mapped(uint64_t, uint64_t) { return false; } // exp 0451 (u92, tag ib451)\n'))

# R1: the floor in indirect_buffer (mkib454.py's R1, its counters normal only)
r1_old = ('static bool indirect_buffer(const uint32_t* p, int depth) {\n'
          '\tconst uint64_t a     = addr64(p[1], p[2], 0xffu);\n'
          '\tconst uint32_t size  = p[3] & 0xfffffu;\n'
          '\tconst bool     rule  = bc5::ib_chain::enabled();\n'
          '\tconst bool     chain = rule && bc5::ib_chain::is_chain(p[3]);\n'
          '\tif (a == 0 || size == 0 || (depth >= 4 && !chain)) {\n'
          '\t\treturn false;\n'
          '\t}\n')
r1_new = ('static constexpr uint64_t kIb454Floor = 0x10000; // exp 0454 (tag ib454): vm.mmap_min_addr: nothing is mapped below it\n'
          '#ifndef BC5_LEAN\n'
          'static std::atomic<uint64_t> g_ib454_refused {0}, g_ib454_guest {0}, g_ib454_dropped {0}; // exp 0454 (tags ib454, ib454b), exp 0451 (u92, tag ib451)\n'
          '#endif\n'
          'static bool ib454_low(const uint32_t* p) { // exp 0454 (tag ib454): an IB target that can only fault the host\n'
          '\tconst uint64_t a = addr64(p[1], p[2], 0xffu);\n'
          '\treturn a != 0 && a < kIb454Floor;\n'
          '}\n'
          'static bool ib454b_target_unmapped(const uint32_t* p) { // exp 0454 (tag ib454b): a nonzero target not mapped for the GPU (u92: failing closed)\n'
          '\tconst uint64_t a = addr64(p[1], p[2], 0xffu);\n'
          '\tconst uint32_t n = p[3] & 0xfffffu;\n'
          '\treturn a != 0 && n != 0 && !Direct::ib451_gpu_mapped(a, static_cast<uint64_t>(n) * 4u);\n'
          '}\n'
          'static bool ib454b_link_ok(const uint32_t* copy, const uint32_t* guest) { // exp 0454 (tag ib454b): the copy\'s link equals the guest\'s, or it is mapped\n'
          '\tif (copy[0] == guest[0] && copy[1] == guest[1] && copy[2] == guest[2] && copy[3] == guest[3]) return true;\n'
          '\treturn !ib454b_target_unmapped(copy);\n'
          '}\n'
          + r1_old +
          '\tif (a < kIb454Floor) { // exp 0454 (tag ib454): not followed, as address 0 is not\n'
          '#ifndef BC5_LEAN\n'
          '\t\tconst uint64_t k = g_ib454_refused.fetch_add(1, std::memory_order_relaxed) + 1;\n'
          '\t\tif (k <= 16 || (k & (k - 1)) == 0)\n'
          '\t\t\tstd::fprintf(stderr, "[bc5] exp 0454 (tag ib454, in exp 0451 u92): %llu IB targets below 0x10000 not followed (this one 0x%llx, %u dwords, depth %d; %llu taken from the guest instead of the job\'s words, %llu links dropped)\\n",\n'
          '\t\t\t             static_cast<unsigned long long>(k), static_cast<unsigned long long>(a), size, depth, static_cast<unsigned long long>(g_ib454_guest.load()), static_cast<unsigned long long>(g_ib454_dropped.load()));\n'
          '#endif\n'
          '\t\treturn false;\n'
          '\t}\n')
reps.append((r1_old, r1_new))

# R2: the IB case
r2_old = ('\t\t\t\tcase IT_INDIRECT_BUFFER:\n'
          '\t\t\t\tcase IT_INDIRECT_BUFFER_CNST:\n'
          '\t\t\t\t\tif (rs454_on() && !rs454_link_ok(p)) break; // exp 0451 (u79, tag rs454): not a mapped link\n'
          '\t\t\t\t\tif (indirect_buffer(p, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n'
          '\t\t\t\t\tbreak;\n')
r2_new = ('\t\t\t\tcase IT_INDIRECT_BUFFER:\n'
          '\t\t\t\tcase IT_INDIRECT_BUFFER_CNST: {\n'
          '\t\t\t\t\tconst uint32_t* q = p;\n'
          '\t\t\t\t\tif (q != buf + i && (ib454_low(q) || !ib454b_link_ok(q, buf + i))) { // exp 0454 (tags ib454, ib454b): the copy\'s link is not one to follow\n'
          '\t\t\t\t\t\tq = buf + i; // the guest\'s packet, if it is the same kind with a mapped target\n'
          '\t\t\t\t\t\tconst bool same = (q[0] >> 30u) == 3u && ((q[0] >> 8u) & 0xffu) == op;\n'
          '#ifndef BC5_LEAN\n'
          '\t\t\t\t\t\t(same && !ib454b_target_unmapped(q) ? g_ib454_guest : g_ib454_dropped).fetch_add(1, std::memory_order_relaxed);\n'
          '#endif\n'
          '\t\t\t\t\t\tif (!same || ib454b_target_unmapped(q)) break; // exp 0454 (tag ib454b): not followed\n'
          '\t\t\t\t\t}\n'
          '\t\t\t\t\tif (rs454_on() && !rs454_link_ok(q)) break; // exp 0451 (u79, tag rs454): not a mapped link\n'
          '\t\t\t\t\tif (indirect_buffer(q, depth)) return; // exp 0439 (tag ib439): a chain ends this buffer\n'
          '\t\t\t\t\tbreak;\n'
          '\t\t\t\t}\n')
reps.append((r2_old, r2_new))

for k, (o, n) in enumerate(reps, 1):
    c = b.count(o)
    if c != 1:
        sys.exit(f'R{k}: {c} matches')
    b = b.replace(o, n, 1)
open(dst, 'wb').write(b.encode())
print(f'ib451: {len(reps)} replacements')
