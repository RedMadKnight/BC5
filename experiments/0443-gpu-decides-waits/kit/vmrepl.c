// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33: the title-free test of patch 0006 (amdgpu.bc5_vm_nohole). Does replacing a mapping in
// a VM make a later job wait for a job of the same VM that stands in a wait (README 31, 33)?
//
//   1. A on compute index 0 (libdrm): WAIT_REG_MEM until label a == 1, then WRITE_DATA done_a = 1. A's BO list
//      holds the label and IB BOs only; the VA X is not in it.
//   2. 50 ms later (A must still wait), X, a 2-MiB VA mapped READABLE to a zero cover BO Z (BC5's k1r cover form,
//      trace flags 2), is given a 2-MiB data userptr D (BC5's form, trace flags 0x8e = R|W|X|MTYPE_UC):
//        --mode cover   one AMDGPU_VA_OP_REPLACE of D over X               (0006's case, README 33.8)
//        --mode pair    AMDGPU_VA_OP_UNMAP of Z, then AMDGPU_VA_OP_MAP of D (what BC5 issues today)
//   3. G on the GFX ring, BO list label + IB + D + Z: WAIT_REG_MEM until X's first dword == the marker D holds
//      (it needs the new data through X), then WRITE_DATA seen = 1 and a = 1 (A's release).
//   4. A and G must both be done within 1 s, with no CPU write.
//        --mode hazard  (README 33.15, patch 0007) A on compute 0 polls a label INSIDE X (X[0] == the marker) while X
//                       maps the cover; X is REPLACEd by D (D[0] = 0) under the standing A, then the CPU writes the
//                       marker into D[0]. No other job of the VM starts meanwhile. A done within 1 s = A's translation
//                       follows the new PTEs (PASS). Not done = A still reads the cover through its TLB (or, at 0, the
//                       clear has not run): the CPU then writes the marker into Z[0] (Z mapped UC here), A ends (HELD).
//                       Expected: 0 HELD, 1 HELD if the stale-TLB hazard is real (PASS if not), 2 PASS.
//        --mode unres | import | split  (README 33.24, patch 0008 = bc5_vm_nohole=3; REFUSED unless the module has
//                       0008's counter bc5_vm_nohole_pending AND bc5_vm_nohole reads 0 or 3 (split: 0 only): at 1 or 2 a
//                       non-resident BO's REPLACE writes PTEs without VALID under the polling CP, i.e. a GPU page fault,
//                       a ring timeout and R55; never run them there)
//                       unres:  as hazard, D a userptr created WITHOUT AMDGPU_GEM_USERPTR_VALIDATE (not resident).
//                       import: as hazard, D a udmabuf over a memfd imported as a dma-buf (BC5's import_memfd form).
//                       unres and import: the cover Z is a udmabuf import too (0008 defers only over imports or
//                               pinned BOs; over a native GTT cover the REPLACE takes the stock path: README 33.25).
//                               Both: the CPU writes D[0]; A must NOT see it (the old page stays) for 1 s; then a GFX
//                               job that lists D runs (its CS validates D; 0008 writes D's PTEs and flushes); A must
//                               then see D within 1 s: PASS. At 0: the clear waits for A, the lister is held: HELD.
//                       chain:  as import, but first B (another import, never listed) REPLACEs the cover, then D
//                               REPLACEs B; at 3 A sees the cover until a job lists D, then D (README 33.26); B's
//                               held cover pieces follow its mapping, so pending is 0 after.
//                       drop | unmapdef | cutdef: as import, then before any job lists D: D's BO freed (drop), D's
//                               mapping UNMAPped (unmapdef), or its first 1 MiB REPLACEd by a resident userptr E
//                               (cutdef). The held cover pieces take the stock clear, which waits for A: at 3 A keeps
//                               seeing the cover until the CPU writes Z: HELD rc 4; pending 0 and holds 0 after.
//                       split:  Z a 2-MiB GTT BO aligned to 2 MiB, A polls Z's second 128 KiB, the first 128 KiB is REPLACEd;
//                               only at 0 (the stock control): 0008 has no remainder rule (README 33.24).
// Expected: stock or 0001, either mode: HELD (G waits behind the page-table clear, which waits for A: README 31's
// cycle, title-free). 0006 with bc5_vm_nohole=1: cover PASS; pair HELD (phase 1 keeps stock for UNMAP).
//
// Safety (pinwait's rule, no wait outlives the test): after 1 s the CPU writes a = 1 into the UC label and the marker
// into Z's first dword (in case X still maps Z); every job is then waited for at most 3 s, under lockup_timeout 10 s.
// Packets: only WRITE_DATA (DST_SEL 5 memory, WR_CONFIRM) and WAIT_REG_MEM (memory, equal), as pinwait.c.
// Build (on the box, as the user):
//   gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o vmrepl vmrepl.c /usr/lib64/libdrm_amdgpu.so.1
// Run:  ./vmrepl --mode cover           dry run: buffers made and mapped, the plan printed, nothing submitted
//       ./vmrepl --submit --mode cover|pair
// Exit: 0 PASS; 4 HELD (done only after the CPU release: the stock cycle); 1 FAIL (a wrong value, or A done before
//       G could have released it); 2 refused; 3 STUCK (not done 3 s after the release: stop, R55).
#define _GNU_SOURCE /* memfd_create, F_ADD_SEALS */
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>

#define PKT3(op, n) ((3u << 30) | (((op) & 0xffu) << 8) | (((n) & 0x3fffu) << 16)) /* nvd.h:48-50 */
#define OP_WRITE_DATA 0x37u
#define OP_WAIT_REG_MEM 0x3Cu
#define IBDW 64
#define SZ (2u << 20)
#define MARK 0xD1A70006u

static double now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e3 + t.tv_nsec / 1e6;
}
static uint32_t write_data(uint32_t *p, uint64_t va, uint32_t v) {
    p[0] = PKT3(OP_WRITE_DATA, 3);
    p[1] = (5u << 8) | (1u << 20); /* DST_SEL(5) memory, WR_CONFIRM */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = v;
    return 5;
}
static uint32_t wait_eq(uint32_t *p, uint64_t va, uint32_t ref) {
    p[0] = PKT3(OP_WAIT_REG_MEM, 5);
    p[1] = (3u << 0) | (1u << 4); /* FUNCTION(3) equal, MEM_SPACE(1) memory, OPERATION(0) wait */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x10u;
    return 7;
}

struct buf {
    amdgpu_bo_handle bo;
    amdgpu_va_handle vah;
    uint64_t va;
    void *cpu;
};
static int buf_make(amdgpu_device_handle dev, uint64_t size, uint64_t vaflags, struct buf *b) {
    struct amdgpu_bo_alloc_request req;
    memset(&req, 0, sizeof req);
    req.alloc_size = size;
    req.phys_alignment = 4096;
    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
    if (amdgpu_bo_alloc(dev, &req, &b->bo)) return -1;
    if (amdgpu_bo_cpu_map(b->bo, &b->cpu)) return -1;
    if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, size, 4096, 0, &b->va, &b->vah, 0)) return -1;
    if (amdgpu_bo_va_op_raw(dev, b->bo, 0, size, b->va,
                            AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | vaflags,
                            AMDGPU_VA_OP_MAP)) return -1;
    memset(b->cpu, 0, size);
    return 0;
}

/* a udmabuf over a sealed memfd of sz bytes, imported as a dma-buf (BC5's import_memfd form); cpu = the memfd's mapping */
static int udmabuf_bo(amdgpu_device_handle dev, uint64_t sz, amdgpu_bo_handle *bo, void **cpu) {
    struct { uint32_t memfd, flags; uint64_t offset, size; } uc; /* linux/udmabuf.h struct udmabuf_create */
    const int mfd = memfd_create("vmrepl", MFD_ALLOW_SEALING);
    if (mfd < 0 || ftruncate(mfd, (off_t)sz) || fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK)) { perror("memfd"); return -1; }
    *cpu = mmap(NULL, sz, PROT_READ | PROT_WRITE, MAP_SHARED, mfd, 0);
    if (*cpu == MAP_FAILED) { perror("mmap memfd"); return -1; }
    const int ufd = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
    if (ufd < 0) { perror("/dev/udmabuf"); return -1; }
    memset(&uc, 0, sizeof uc);
    uc.memfd = (uint32_t)mfd;
    uc.flags = 0x01; /* UDMABUF_FLAGS_CLOEXEC */
    uc.size = sz;
    const int dbfd = ioctl(ufd, _IOW('u', 0x42, uc), &uc); /* UDMABUF_CREATE */
    struct amdgpu_bo_import_result res;
    if (dbfd < 0 || amdgpu_bo_import(dev, amdgpu_bo_handle_type_dma_buf_fd, (uint32_t)dbfd, &res)) return -1;
    *bo = res.buf_handle;
    return 0;
}

static amdgpu_context_handle ctx;
static int submit(unsigned ip, amdgpu_bo_list_handle l, uint64_t ib_va, uint32_t ndw, uint64_t *seq) {
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = ib_va;
    ib.size = ndw;
    req.ip_type = ip;
    req.ring = 0;
    req.resources = l;
    req.number_of_ibs = 1;
    req.ibs = &ib;
    const int r = amdgpu_cs_submit(ctx, 0, &req, 1);
    *seq = req.seq_no;
    return r;
}
static int done(unsigned ip, uint64_t seq, uint64_t timeout_ns) {
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = ip;
    f.ring = 0;
    f.fence = seq;
    if (amdgpu_cs_query_fence_status(&f, timeout_ns, 0, &expired)) return -1;
    return expired != 0;
}
static int read_param(const char *name, char *v, size_t n) {
    char p[128];
    snprintf(p, sizeof p, "/sys/module/amdgpu/parameters/%s", name);
    FILE *f = fopen(p, "r");
    if (!f) { snprintf(v, n, "absent"); return 0; }
    if (!fgets(v, (int)n, f)) v[0] = 0;
    fclose(f);
    v[strcspn(v, "\n")] = 0;
    return 1;
}

int main(int argc, char **argv) {
    const char *mode = "cover";
    int sub = 0;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) sub = 1;
        else if (!strcmp(argv[i], "--mode") && i + 1 < argc) mode = argv[++i];
        else { fprintf(stderr, "usage: %s [--submit] [--mode cover|pair|hazard|exit|unres|import|chain|drop|unmapdef|cutdef|split]\n", argv[0]); return 2; }
    }
    const int m_cover = !strcmp(mode, "cover"), m_exit = !strcmp(mode, "exit");
    const int m_chain = !strcmp(mode, "chain");
    /* README 33.27: a deferred D then leaves by the stock routes: its BO freed, its mapping UNMAPped, or cut by a REPLACE */
    const int m_drop = !strcmp(mode, "drop"), m_unmapdef = !strcmp(mode, "unmapdef"), m_cutdef = !strcmp(mode, "cutdef");
    const int m_post = m_drop || m_unmapdef || m_cutdef;
    const int m_unres = !strcmp(mode, "unres"), m_import = !strcmp(mode, "import") || m_chain || m_post, m_split = !strcmp(mode, "split");
    const int m_hazard = !strcmp(mode, "hazard") || m_unres || m_import || m_split; /* the standing-poller family */
    if (!m_cover && !m_hazard && !m_exit && strcmp(mode, "pair")) { fprintf(stderr, "--mode is cover, pair, hazard, exit, unres, import, chain, drop, unmapdef, cutdef or split\n"); return 2; }
    char nohole[16], pin[16];
    read_param("bc5_vm_nohole", nohole, sizeof nohole);
    read_param("compute_pin", pin, sizeof pin);
    if (m_unres || m_import || m_split) {
        char u[16];
        if (!read_param("bc5_vm_nohole_pending", u, sizeof u)) {
            printf("vmrepl: REFUSED: mode %s needs patch 0008 (no bc5_vm_nohole_pending parameter): on 0006/0007 it faults the GPU\n", mode);
            return 2;
        }
        if (strcmp(nohole, "0") && (m_split || strcmp(nohole, "3"))) {
            printf("vmrepl: REFUSED: mode %s at bc5_vm_nohole %s: allowed at %s only (else a GPU page fault)\n", mode, nohole,
                   m_split ? "0" : "0 and 3");
            return 2;
        }
    }
    printf("vmrepl: mode %s, bc5_vm_nohole %s, compute_pin %s\n", mode, nohole, pin);

    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("vmrepl: REFUSED: device init\n"); return 2; }

    /* labels UC (eopwait3's rule: a CPU write must reach a queue already polling) */
    struct buf lab, ibb, z;
    if (buf_make(dev, 4096, AMDGPU_VM_MTYPE_UC, &lab) || buf_make(dev, 4096 * 4, 0, &ibb)) {
        printf("vmrepl: REFUSED: label/IB buffers\n");
        return 2;
    }
    /* Z: the zero cover, a GTT BO, mapped READABLE only at a 2-MiB aligned VA X */
    struct amdgpu_bo_alloc_request req;
    memset(&req, 0, sizeof req);
    req.alloc_size = SZ;
    /* split: a 2-MiB GTT BO aligned to 2 MiB; the 11-27 VRAM_CONTIGUOUS form could not be made on this box (README
       33.33). TTM's pool hands out order-9 pages when it can, so its DMA addresses are often one 2-MiB run, i.e. a
       PDE-as-PTE candidate; pt443's fragment count on a trace of the run says whether it was one. */
    req.phys_alignment = m_split ? SZ : 4096;
    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
    uint64_t X = 0;
    amdgpu_va_handle xvah;
    {
        int zr = (m_unres || m_import) ? udmabuf_bo(dev, SZ, &z.bo, &z.cpu) : amdgpu_bo_alloc(dev, &req, &z.bo);
        if (!zr && !(m_unres || m_import)) zr = amdgpu_bo_cpu_map(z.bo, &z.cpu) ? -1000 : 0;
        if (!zr) zr = amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, SZ, SZ, 0, &X, &xvah, 0) ? -2000 : 0;
        if (zr) {
            printf("vmrepl: REFUSED: cover buffer (%s: %d)\n", zr == -1000 ? "cpu map" : zr == -2000 ? "va range" : "alloc/import", zr);
            return 2;
        }
    }
    memset(z.cpu, 0, SZ);
    const uint64_t zflags = AMDGPU_VM_PAGE_READABLE | (m_hazard ? AMDGPU_VM_MTYPE_UC : 0);
    if (amdgpu_bo_va_op_raw(dev, z.bo, 0, SZ, X, zflags, AMDGPU_VA_OP_MAP)) {
        printf("vmrepl: REFUSED: cover map\n");
        return 2;
    }
    /* D: the data, a userptr of 2 MiB (BC5 imports guest memory so), its first dword the marker */
    const uint64_t DS = m_split ? (128u << 10) : SZ; /* the new mapping's size */
    void *dmem = NULL;
    amdgpu_bo_handle dbo;
    amdgpu_bo_handle bbo = NULL; /* chain: the middle import, never listed */
    void *bmem = NULL;
    if (m_import) { /* a udmabuf over a sealed memfd, imported as a dma-buf (no AMDGPU validation until a CS) */
        if (udmabuf_bo(dev, SZ, &dbo, &dmem)) { printf("vmrepl: REFUSED: udmabuf/import\n"); return 2; }
        if (m_chain && udmabuf_bo(dev, SZ, &bbo, &bmem)) { printf("vmrepl: REFUSED: udmabuf/import (B)\n"); return 2; }
        if (m_chain) memset(bmem, 0, SZ);
    } else {
        dmem = aligned_alloc(SZ, SZ);
        if (!dmem) { printf("vmrepl: REFUSED: data memory\n"); return 2; }
    }
    memset(dmem, 0, SZ);
    ((volatile uint32_t *)dmem)[0] = m_hazard ? 0u : MARK;
    if (m_unres) { /* DRM_AMDGPU_GEM_USERPTR without VALIDATE: the BO stays in TTM_PL_SYSTEM until a CS */
        struct drm_amdgpu_gem_userptr ua;
        memset(&ua, 0, sizeof ua);
        ua.addr = (uint64_t)(uintptr_t)dmem;
        ua.size = SZ;
        ua.flags = AMDGPU_GEM_USERPTR_ANONONLY | AMDGPU_GEM_USERPTR_REGISTER;
        struct amdgpu_bo_import_result res;
        if (ioctl(fd, DRM_IOCTL_AMDGPU_GEM_USERPTR, &ua)) {
            printf("vmrepl: REFUSED: DRM_AMDGPU_GEM_USERPTR without VALIDATE: errno %d (%s)\n", errno, strerror(errno));
            return 2;
        }
        const int ir = amdgpu_bo_import(dev, amdgpu_bo_handle_type_kms, ua.handle, &res);
        if (ir) { printf("vmrepl: REFUSED: amdgpu_bo_import of the userptr's handle: %d (%s)\n", ir, strerror(ir < 0 ? -ir : ir)); return 2; }
        dbo = res.buf_handle;
    } else if (!m_import && amdgpu_create_bo_from_user_mem(dev, dmem, DS, &dbo)) {
        printf("vmrepl: REFUSED: userptr\n");
        return 2;
    }

    volatile uint32_t *L = (volatile uint32_t *)lab.cpu;
    uint32_t *ib = (uint32_t *)ibb.cpu;
    enum { LA = 0, LDONE = 64, LSEEN = 128 }; /* 256-byte apart */
    const uint64_t PX = m_split ? X + (128u << 10) : X; /* where A polls */
    uint32_t na = m_hazard ? wait_eq(ib, PX, MARK) : wait_eq(ib, lab.va + 4 * LA, 1);
    na += write_data(ib + na, lab.va + 4 * LDONE, 1);
    uint32_t ng = wait_eq(ib + IBDW, X, MARK);
    ng += write_data(ib + IBDW + ng, lab.va + 4 * LSEEN, 1);
    ng += write_data(ib + IBDW + ng, lab.va + 4 * LA, 1);
    const uint32_t nl = write_data(ib + 2 * IBDW, lab.va + 4 * LSEEN, 2); /* the lister (unres, import): lists D */
    const uint64_t dflags = AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | AMDGPU_VM_MTYPE_UC;
    /* the VA operation each mode issues: pair alone is UNMAP + MAP; cover, hazard and exit issue one REPLACE */
    printf("vmrepl: label %#" PRIx64 " (UC), IBs %#" PRIx64 ", X %#" PRIx64 " (2 MiB): Z READABLE%s, then D flags %#" PRIx64 " by %s\n",
           lab.va, ibb.va, X, m_hazard ? " + UC" : "", dflags, m_cover || m_hazard || m_exit ? "one REPLACE" : "UNMAP Z + MAP D");
    printf("vmrepl: A compute 0: wait a == 1, done_a = 1 (%u dw); G gfx 0: wait X[0] == %#x, seen = 1, a = 1 (%u dw)\n", na, MARK, ng);
    if (m_hazard) printf("vmrepl: %s: A polls %#" PRIx64 " == %#x inside the cover (Z%s mapped UC); REPLACE [X, X + %#" PRIx64 ") by D (%s), then the CPU writes %s\n",
                         mode, PX, MARK, m_split ? " VRAM contiguous" : "", DS,
                         m_unres ? "userptr, no VALIDATE" : m_import ? "udmabuf import" : "userptr", m_split ? "Z at + 128 KiB" : "D[0]");
    if (!sub) { printf("vmrepl: dry run (no --submit): nothing submitted\n"); return 0; }
    if (m_exit) { /* README 33.18: no job; REPLACE, then the process exits at once (amdgpu_vm_fini with the flush maybe pending) */
        const double tx = now_ms();
        const int ex = amdgpu_bo_va_op_raw(dev, dbo, 0, SZ, X, dflags, AMDGPU_VA_OP_REPLACE);
        printf("vmrepl: exit: REPLACE rc %d in %.2f ms; exiting now (time the process from the shell)\n", ex, now_ms() - tx);
        fflush(stdout);
        _exit(ex ? 2 : 0);
    }

    amdgpu_bo_list_handle la, lg, ll;
    amdgpu_bo_handle ba[3] = {lab.bo, ibb.bo, z.bo}, bg[4] = {lab.bo, ibb.bo, dbo, z.bo}; /* A lists an import cover: its CS makes Z resident before A polls it */
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, (m_unres || m_import) ? 3 : 2, ba, NULL, &la) ||
        amdgpu_bo_list_create(dev, 4, bg, NULL, &lg) || amdgpu_bo_list_create(dev, 3, bg, NULL, &ll)) {
        printf("vmrepl: REFUSED: context\n");
        return 2;
    }
    __sync_synchronize();
    int rc = 0;
    uint64_t sa = 0, sg = 0;
    const double t0 = now_ms();
    int e = submit(AMDGPU_HW_IP_COMPUTE, la, ibb.va, na, &sa);
    if (e) { printf("vmrepl: REFUSED: submit A: %d (%s)\n", e, strerror(e < 0 ? -e : e)); return 2; }
    usleep(50000);
    if (done(AMDGPU_HW_IP_COMPUTE, sa, 0) == 1) { printf("vmrepl: A done before any release: FAIL\n"); rc = 1; }
    if (m_hazard) {
        if (m_chain) { /* B over the cover first, never listed */
            e = amdgpu_bo_va_op_raw(dev, bbo, 0, SZ, X, dflags, AMDGPU_VA_OP_REPLACE);
            printf("vmrepl: chain: REPLACE by B rc %d\n", e);
            usleep(20000);
        }
        const double th = now_ms();
        e = amdgpu_bo_va_op_raw(dev, dbo, 0, DS, X, dflags, AMDGPU_VA_OP_REPLACE);
        const double tva = now_ms() - th;
        if (e) {
            printf("vmrepl: REPLACE failed: %d (%s); the CPU writes the marker into Z\n", e, strerror(e < 0 ? -e : e));
            ((volatile uint32_t *)z.cpu)[0] = MARK;
            __sync_synchronize();
            rc = 2;
        } else {
            usleep(20000); /* the page-table update lands (an SDMA job with no user dependency at 1 and 2) */
            if (m_split) ((volatile uint32_t *)z.cpu)[(128u << 10) / 4] = MARK; /* the remainder, still Z's */
            else ((volatile uint32_t *)dmem)[0] = MARK;
            if (m_post) { /* the deferred D leaves before any job lists it */
                int pe = 0;
                if (m_drop) pe = amdgpu_bo_free(dbo);
                else if (m_unmapdef) pe = amdgpu_bo_va_op_raw(dev, dbo, 0, SZ, X, 0, AMDGPU_VA_OP_UNMAP);
                else {
                    void *emem = aligned_alloc(SZ, 1u << 20);
                    amdgpu_bo_handle ebo;
                    pe = !emem || amdgpu_create_bo_from_user_mem(dev, emem, 1u << 20, &ebo) ||
                         amdgpu_bo_va_op_raw(dev, ebo, 0, 1u << 20, X, dflags, AMDGPU_VA_OP_REPLACE);
                }
                printf("vmrepl: %s: rc %d\n", mode, pe);
            }
            __sync_synchronize();
            int a_ok = done(AMDGPU_HW_IP_COMPUTE, sa, 1000000000ull) == 1;
            if ((m_unres || m_import) && !m_post && !a_ok) { /* the old page held for 1 s: now a job that lists D */
                uint64_t sl = 0;
                char k1[24], k2[24];
                read_param("bc5_vm_nohole_pending", k1, sizeof k1);
                read_param("bc5_vm_nohole_skipped", k2, sizeof k2);
                printf("vmrepl: %s: A still sees the old page after 1 s (pending %s, skipped %s); a GFX job that lists D\n", mode, k1, k2);
                if (submit(AMDGPU_HW_IP_GFX, ll, ibb.va + 4 * 2 * IBDW, nl, &sl) == 0) {
                    const int l_ok = done(AMDGPU_HW_IP_GFX, sl, 1000000000ull) == 1;
                    a_ok = done(AMDGPU_HW_IP_COMPUTE, sa, 1000000000ull) == 1;
                    printf("vmrepl: %s: lister %s; A %s within 1 s of it\n", mode, l_ok ? "done" : "NOT done", a_ok ? "done (saw D)" : "still waiting");
                } else {
                    printf("vmrepl: %s: lister submit failed\n", mode);
                }
            } else if ((m_unres || m_import) && a_ok) { /* also post: A must not see D */
                printf("vmrepl: %s: A saw D before any job listed it: FAIL (the old page was not kept)\n", mode);
                rc = 1;
            }
            printf("vmrepl: hazard: REPLACE %.2f ms; the CPU wrote D[0] at +20 ms; A %s within 1 s\n", tva, a_ok ? "done" : "still waiting");
            if (!a_ok) {
                printf("vmrepl: %s: the CPU writes the marker into Z[0]\n", mode);
                ((volatile uint32_t *)z.cpu)[0] = MARK;
                __sync_synchronize();
                if (rc == 0) rc = 4;
            }
        }
        const int stuck = done(AMDGPU_HW_IP_COMPUTE, sa, 3000000000ull) != 1 || L[LDONE] != 1;
        if (stuck) rc = 3;
        printf("vmrepl: all done %.1f ms after t0, %d stuck\n", now_ms() - t0, stuck);
        {
        char c1[24], c2[24], c3[24];
        read_param("bc5_vm_nohole_pending", c1, sizeof c1);
        read_param("bc5_vm_nohole_skipped", c2, sizeof c2);
        read_param("bc5_vm_nohole_released", c3, sizeof c3);
        printf("vmrepl: counters after: pending %s, skipped %s, released %s\n", c1, c2, c3);
    }
        printf("vmrepl: RESULT %s (mode %s, bc5_vm_nohole %s)\n",
               rc == 0 ? "PASS: A saw the new data through X" : rc == 4 ? "HELD: A saw only the cover until the CPU wrote Z" :
               rc == 1 ? "FAIL" : rc == 2 ? "REFUSED" : "STUCK: stop (R55), no further GPU run on this boot", mode, nohole);
        amdgpu_bo_list_destroy(la);
        amdgpu_bo_list_destroy(lg);
        amdgpu_bo_list_destroy(ll);
        amdgpu_cs_ctx_free(ctx);
        return rc;
    }
    const double tv = now_ms();
    if (m_cover) {
        e = amdgpu_bo_va_op_raw(dev, dbo, 0, SZ, X, dflags, AMDGPU_VA_OP_REPLACE);
    } else {
        e = amdgpu_bo_va_op_raw(dev, z.bo, 0, SZ, X, AMDGPU_VM_PAGE_READABLE, AMDGPU_VA_OP_UNMAP);
        if (!e) e = amdgpu_bo_va_op_raw(dev, dbo, 0, SZ, X, dflags, AMDGPU_VA_OP_MAP);
    }
    const double tva = now_ms() - tv;
    int released = 0;
    if (e) {
        printf("vmrepl: VA op failed: %d (%s); the CPU releases A\n", e, strerror(e < 0 ? -e : e));
        L[LA] = 1;
        __sync_synchronize();
        released = 1;
        rc = 2;
    } else {
        e = submit(AMDGPU_HW_IP_GFX, lg, ibb.va + 4 * IBDW, ng, &sg);
        if (e) {
            printf("vmrepl: submit G failed: %d (%s); the CPU releases A\n", e, strerror(e < 0 ? -e : e));
            L[LA] = 1;
            __sync_synchronize();
            released = 1;
            rc = 2;
        }
    }
    const double tg = now_ms();
    int a_ok = 0, g_ok = 0;
    if (!released) {
        a_ok = done(AMDGPU_HW_IP_COMPUTE, sa, 1000000000ull) == 1;
        g_ok = done(AMDGPU_HW_IP_GFX, sg, 0) == 1 || done(AMDGPU_HW_IP_GFX, sg, 100000000ull) == 1;
    }
    const double tdone = now_ms() - tg;
    printf("vmrepl: VA op %.2f ms; after G's submit %.1f ms: A %s, G %s, seen %u\n", tva, tdone, a_ok ? "done" : "waiting",
           g_ok ? "done" : "waiting", L[LSEEN]);
    if (!released && (!a_ok || !g_ok)) {
        printf("vmrepl: not done in 1 s: the CPU writes a = 1 and the marker into Z\n");
        ((volatile uint32_t *)z.cpu)[0] = MARK;
        L[LA] = 1;
        __sync_synchronize();
        released = 1;
        if (rc == 0) rc = 4;
    }
    int stuck = 0;
    if (done(AMDGPU_HW_IP_COMPUTE, sa, 3000000000ull) != 1 || L[LDONE] != 1) stuck++;
    if (sg && done(AMDGPU_HW_IP_GFX, sg, 3000000000ull) != 1) stuck++;
    if (stuck) rc = 3;
    else if (rc == 0 && L[LSEEN] != 1) rc = 1;
    printf("vmrepl: all done %.1f ms after t0, %d stuck\n", now_ms() - t0, stuck);
    printf("vmrepl: RESULT %s (mode %s, bc5_vm_nohole %s)\n",
           rc == 0 ? "PASS" : rc == 4 ? "HELD: done only after the CPU release (the stock cycle)" : rc == 1 ? "FAIL" :
           rc == 2 ? "REFUSED" : "STUCK: stop (R55), no further GPU run on this boot", mode, nohole);
    amdgpu_bo_list_destroy(la);
    amdgpu_bo_list_destroy(lg);
    amdgpu_cs_ctx_free(ctx);
    return rc;
}
