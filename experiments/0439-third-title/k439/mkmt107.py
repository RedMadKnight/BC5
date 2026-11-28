#!/usr/bin/env python3
# BC5 exp 0439 (tag mt107, 11-27, the top session's order (c)): BC5_0439_MTYPE, the GPU mapping's MTYPE for guest memory.
# The hypothesis (the top session, after gshape: game-main's three hot spots are timed spin loops, rdtsc/rdtsc/cmp/jl,
# about half of its core): the main thread spin-waits on memory the GPU writes, and the CPU sees such a write only at the
# title's next GL2 write-back, because BC5 maps guest memory with the default MTYPE and the title releases through TC_L2
# with cache policy 0 (exp 0443's linewb2: the CPU never sees such a release on a default mapping; CACHE_POLICY 3 or a UC
# mapping makes it visible).
# The faithful rule is: the GPU mapping's MTYPE follows the memory type the title asked for. This title asks one type for
# all of its direct memory: memory_type 12 in all 9 logged allocations, 0 type edits (exp 0439 README, k8u's log; which
# SCE constant 12 is and whether it is CPU-coherent on the PS5: TODO(verify), no public source read). So for this title
# "by its type" and "every guest mapping" are the same set, and the word is applied to every guest mapping (the two guest
# map paths uc439 already rewrites: map_userptr and map_shared); the per-type plumbing (the host's memory_type per range
# down to Device::map_shared, which today takes none) is needed only when a title uses a second type.
#   BC5_0439_MTYPE=0 or unset: today (no MTYPE flag: the kernel's default for the BO);
#   =1: AMDGPU_VM_MTYPE_CC (cache coherent); =2: AMDGPU_VM_MTYPE_UC (the control).
# libdrm include/drm/amdgpu_drm.h:824-836 (the box's ~/src/libdrm): MTYPE_MASK (0xf << 5), DEFAULT 0, NC 1, WC 2, CC 3,
# UC 4, RW 5 (<< 5). Whether gfx10's GMC honours CC for system memory: TODO(verify) (gmc_v10_0_get_vm_pte), and exp 0443
# tests CC title-free first (linewb2 --mtype cc). Both builds (the backend archive is one); stderr says the mode once.
# Usage: python3 mkmt107.py <d2/be>   (after mkuc439.py)
import os
import sys

P = os.path.join(sys.argv[1], 'src/direct.cpp')
s = open(P, 'rb').read().decode('utf-8', 'surrogateescape')
assert '(tag mt107)' not in s and '(tag uc439)' in s
crlf = '\r\n' in s
s = s.replace('\r\n', '\n')
A = '''std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size) {
    const int m = uc439_mode();'''
B = '''std::uint64_t uc439_flags(std::uint64_t va, std::uint64_t size) {
    { // exp 0439 (tag mt107): BC5_0439_MTYPE (see mkmt107.py)
        static const int mt = [] {
            const char *e = std::getenv("BC5_0439_MTYPE");
            const int   v = (e != nullptr && e[0] == '1' && e[1] == 0) ? 1 : ((e != nullptr && e[0] == '2' && e[1] == 0) ? 2 : 0);
            if (v != 0) std::fprintf(stderr, "[bc5] exp 0439 (tag mt107): BC5_0439_MTYPE=%d: every guest mapping %s\\n", v, v == 1 ? "AMDGPU_VM_MTYPE_CC" : "AMDGPU_VM_MTYPE_UC");
            return v;
        }();
        if (mt != 0) {
            g_uc_maps++;
            return mt == 1 ? AMDGPU_VM_MTYPE_CC : AMDGPU_VM_MTYPE_UC;
        }
    }
    const int m = uc439_mode();'''
assert s.count(A) == 1, s.count(A)
s = s.replace(A, B)
if crlf:
    s = s.replace('\n', '\r\n')
open(P, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mkmt107: patched', P)
