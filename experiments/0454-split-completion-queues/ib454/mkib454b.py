#!/usr/bin/env python3
# exp 0454 (tag ib454b, 2026-12-09; written, not built): the rule for a stale IB link in rs454's copy, on top of
# mkib454.py. ib454 covers a target below one page; a stale target that is high but unmapped would still be read as a
# host pointer. The rule (the coordinator's): an IB/CHAIN link read from the job's copy is followed only if its three
# address/size words equal the guest's current ones, or its target is GPU-mapped (Direct::lw448_gpu_mapped, the same
# test exp 0451's rs454_link_ok uses). Otherwise the guest's packet is used if it is the same packet kind and its own
# target is GPU-mapped (fail soft to guest memory); else the link is not followed (as address 0 is not).
# Cost: lw448_gpu_mapped (one lock and a sorted-index lookup) only for an IB whose copied words differ from the guest's.
# Usage: mkib454b.py <unit after mkib454.py> [<out>]. Every replacement must match exactly once.
import sys
src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else src
b = open(src, 'rb').read()
if b.count(b'\r'):
    sys.exit('CR in the unit')
if b.count(b'tag ib454)') == 0:
    sys.exit('mkib454.py first')
reps = []
r5_old = (b'\t\t\t\t\tconst uint32_t* q = p;\n'
          b'\t\t\t\t\tif (q != buf + i && ib454_low(q)) { // exp 0454 (tag ib454): the copy\'s target cannot be read: the guest\'s packet\n'
          b'\t\t\t\t\t\tq = buf + i;\n'
          b'#ifndef BC5_LEAN\n'
          b'\t\t\t\t\t\tg_ib454_guest.fetch_add(1, std::memory_order_relaxed);\n'
          b'#endif\n'
          b'\t\t\t\t\t}\n')
r5_new = (b'\t\t\t\t\tconst uint32_t* q = p;\n'
          b'\t\t\t\t\tif (q != buf + i && (ib454_low(q) || !ib454b_link_ok(q, buf + i))) { // exp 0454 (tags ib454, ib454b): the copy\'s link is not one to follow: the guest\'s packet\n'
          b'\t\t\t\t\t\tq = buf + i;\n'
          b'#ifndef BC5_LEAN\n'
          b'\t\t\t\t\t\tg_ib454_guest.fetch_add(1, std::memory_order_relaxed);\n'
          b'#endif\n'
          b'\t\t\t\t\t\tif (ib454b_target_unmapped(q)) break; // exp 0454 (tag ib454b): the guest\'s own target is not mapped either: not followed\n'
          b'\t\t\t\t\t}\n')
reps.append((r5_old, r5_new))
r6_old = b'static bool indirect_buffer(const uint32_t* p, int depth) {\n'
r6_new = (b'static bool ib454b_target_unmapped(const uint32_t* p) { // exp 0454 (tag ib454b): a nonzero target not mapped for the GPU\n'
          b'\tconst uint64_t a = addr64(p[1], p[2], 0xffu);\n'
          b'\tconst uint32_t n = p[3] & 0xfffffu;\n'
          b'\treturn a != 0 && n != 0 && !Direct::lw448_gpu_mapped(a, static_cast<uint64_t>(n) * 4u);\n'
          b'}\n'
          b'static bool ib454b_link_ok(const uint32_t* copy, const uint32_t* guest) { // exp 0454 (tag ib454b): the copy\'s link equals the guest\'s, or it is mapped\n'
          b'\tif (copy[0] == guest[0] && copy[1] == guest[1] && copy[2] == guest[2] && copy[3] == guest[3]) return true;\n'
          b'\treturn !ib454b_target_unmapped(copy);\n'
          b'}\n'
          + r6_old)
reps.append((r6_old, r6_new))
for k, (o, n) in enumerate(reps, 1):
    c = b.count(o)
    if c != 1:
        sys.exit(f'R{k + 4}: {c} matches')
    b = b.replace(o, n, 1)
open(dst, 'wb').write(b)
print(f'{len(reps)} replacements')
