// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 19: label visibility on the stock driver, no title, no pin boot. Does a value reach a
// queue that is ALREADY polling it, and the CPU, depending on the label's GPU mapping (default MTYPE, i.e. NC,
// against AMDGPU_VM_MTYPE_UC) and on the release's DST_SEL (TC/L2 against memory)?
//
// Arm rel (the third title's shape, exp 0439's dump rr-010863-acb-q24-r2.bin dwords 211 and 226: a compute queue
// releases a label, a GFX queue waits on it):
//   B, GFX ring:     WAIT_REG_MEM L1 == 1 (submitted first; it polls L1 = 0 for 20 ms), then WRITE_DATA LB = 1
//   A, compute ring: RELEASE_MEM L1 = 1 in the title's form: dword 1 0x00000528 (BOTTOM_OF_PIPE_TS, index 5, no GCR
//                    bits), dword 2 DATA_SEL 2 (64-bit data), INT_SEL 0, DST_SEL 1 (TC/L2, --dst l2, the title's) or
//                    0 (memory, --dst mc); then WRITE_DATA LA = 1
//   CPU: polls L1, LA, LB every ~20 us for 2 s: when the CPU sees L1, when A is done, when B passed.
// Arm cpuw (relwait's stuck control of 06:06, 18.2): a compute queue already polling a label the CPU writes:
//   A, compute ring: WAIT_REG_MEM L2 == 1, then WRITE_DATA LA = 1
//   CPU: writes L2 = 1 (and a full fence) --late-ms after the submit (default 200), then polls LA for 2 s.
//
// The release of last resort never depends on a CPU write (one may not be seen, 18.4): if the waiter has not passed
// 2 s after its release, job C, on the OTHER engine than the waiter (so it cannot queue behind it), runs
// ACQUIRE_MEM with the kernel's own GCR_CNTL (GL2 INV+WB, GLM INV+WB, GL1/GLV/GLK/GLI INV: gfx_v10_0_emit_mem_sync,
// gfx_v10_0.c:9479-9500) and then WRITE_DATA label = 1 (memory, WR_CONFIRM). Every arm is bounded: 20 ms + 2 s +
// C's 1.5 s, far under lockup_timeout 10 s. Exit 3 (STUCK: the waiter did not finish even after C) is a stop (R55).
// The kernel emits the same ACQUIRE_MEM before every IB (amdgpu_ib_schedule -> emit_mem_sync), so a stale line can
// only arise within a job, which is exactly what the waits here test.
//
// Labels: one 4 KiB GTT BO (cached, snooped: amdgpu_ttm.c:1212-1215, :1440-1460), each label in its own 256-byte slot
// so that no two share a GL2 line; GPU-mapped by amdgpu_bo_va_op_raw with READABLE|WRITEABLE|EXECUTABLE and, for
// --mtype uc, AMDGPU_VM_MTYPE_UC (as BC5's scratch, wt0439 backend/src/direct.cpp:505-511); --mtype nc leaves the
// default, which gfx10 maps to NC (gmc_v10_0.c:488-493). The IB BO keeps the default mapping (each IB is new).
// Packets: PACKET3 nvd.h:48-50; WRITE_DATA / WAIT_REG_MEM as pinwait.c; RELEASE_MEM nvd.h:354-390; ACQUIRE_MEM
// 0x58 and GCR_CNTL nvd.h:447-489. Without --submit it prints the IBs only.
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o relwait2 relwait2.c /usr/lib64/libdrm_amdgpu.so.1
// Exit: 0 the waiter passed by its own release; 1 it passed only after job C (the value was NOT seen: a result);
//       2 refused; 3 STUCK.
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define PKT3(op, n) ((3u << 30) | (((op) & 0xffu) << 8) | (((n) & 0x3fffu) << 16)) /* nvd.h:48-50 */
#define OP_WRITE_DATA 0x37u
#define OP_WAIT_REG_MEM 0x3Cu
#define OP_RELEASE_MEM 0x49u
#define OP_ACQUIRE_MEM 0x58u
#define GCR_KERNEL_SYNC 0x0000C3B1u /* GL2_INV|GL2_WB|GLM_INV|GLM_WB|GL1_INV|GLV_INV|GLK_INV|GLI_INV, nvd.h:458-489 */

enum { S_L1 = 0, S_LA = 64, S_LB = 128, S_L2 = 192 }; /* dword offsets: 256-byte slots */
enum { IB_A = 0, IB_B = 128, IB_C = 256 };            /* dword offsets of the IBs in the IB BO */

static double now_us(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e6 + t.tv_nsec / 1e3;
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
    p[1] = (3u << 0) | (1u << 4); /* equal, memory space, wait, ENGINE ME */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x10u;
    return 7;
}
static uint32_t release64(uint32_t *p, uint32_t dst_sel, uint64_t va, uint64_t v) {
    p[0] = PKT3(OP_RELEASE_MEM, 6);
    p[1] = 0x00000528u;                                  /* the title's dword 1 */
    p[2] = (2u << 29) | ((dst_sel & 3u) << 16);          /* DATA_SEL 2, INT_SEL 0, DST_SEL */
    p[3] = (uint32_t)va;
    p[4] = (uint32_t)(va >> 32);
    p[5] = (uint32_t)v;
    p[6] = (uint32_t)(v >> 32);
    p[7] = 0;
    return 8;
}
static uint32_t acquire_sync(uint32_t *p) { /* gfx_v10_0_emit_mem_sync's packet */
    p[0] = PKT3(OP_ACQUIRE_MEM, 6);
    p[1] = 0;
    p[2] = 0xffffffffu;
    p[3] = 0x00ffffffu;
    p[4] = 0;
    p[5] = 0;
    p[6] = 0x0000000Au;
    p[7] = GCR_KERNEL_SYNC;
    return 8;
}
static uint32_t pad(uint32_t *p, uint32_t n) {
    while (n & 7u) p[n++] = 0xffff1000u; /* type-3 NOP (IGT GFX_COMPUTE_NOP, amd_PM4.h:221) */
    return n;
}

struct buf {
    amdgpu_bo_handle bo;
    amdgpu_va_handle vah;
    uint64_t va;
    void *cpu;
};
static int buf_make(amdgpu_device_handle dev, uint64_t size, uint64_t mtype, struct buf *b) {
    struct amdgpu_bo_alloc_request req;
    memset(&req, 0, sizeof req);
    req.alloc_size = size;
    req.phys_alignment = 4096;
    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
    if (amdgpu_bo_alloc(dev, &req, &b->bo)) return -1;
    if (amdgpu_bo_cpu_map(b->bo, &b->cpu)) return -1;
    if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, size, 4096, 0, &b->va, &b->vah, 0)) return -1;
    const uint64_t fl = AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | mtype;
    if (amdgpu_bo_va_op_raw(dev, b->bo, 0, size, b->va, fl, AMDGPU_VA_OP_MAP)) return -1;
    memset(b->cpu, 0, size);
    return 0;
}

static amdgpu_context_handle ctx;
static amdgpu_bo_list_handle list;
static int submit(uint32_t ip, uint64_t va, uint32_t ndw, uint64_t *seq) {
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = va;
    ib.size = ndw;
    req.ip_type = ip;
    req.ring = 0;
    req.resources = list;
    req.number_of_ibs = 1;
    req.ibs = &ib;
    int r = amdgpu_cs_submit(ctx, 0, &req, 1);
    *seq = req.seq_no;
    return r;
}
static int done(uint32_t ip, uint64_t seq, uint64_t ns) {
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = ip;
    f.ring = 0;
    f.fence = seq;
    if (amdgpu_cs_query_fence_status(&f, ns, 0, &expired)) return -1;
    return expired != 0;
}
static const char *after(char *b, size_t n, double t, double base) { /* "123 us" after base, or "NEVER" */
    if (t < 0) snprintf(b, n, "NEVER");
    else snprintf(b, n, "%.0f us", t - base);
    return b;
}
static void dump(const char *name, const uint32_t *p, uint32_t n) {
    printf("  %s (%u dwords):", name, n);
    for (uint32_t i = 0; i < n; ++i) printf("%s%08x", i % 8 ? " " : "\n    ", p[i]);
    printf("\n");
}

int main(int argc, char **argv) {
    const char *arm = NULL, *mt = "nc", *dst = "l2";
    int submit_flag = 0;
    long late_ms = 200;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) submit_flag = 1;
        else if (!strcmp(argv[i], "--arm") && i + 1 < argc) arm = argv[++i];
        else if (!strcmp(argv[i], "--mtype") && i + 1 < argc) mt = argv[++i];
        else if (!strcmp(argv[i], "--dst") && i + 1 < argc) dst = argv[++i];
        else if (!strcmp(argv[i], "--late-ms") && i + 1 < argc) late_ms = strtol(argv[++i], NULL, 0);
        else { arm = NULL; break; }
    }
    const int rel = arm && !strcmp(arm, "rel"), cpuw = arm && !strcmp(arm, "cpuw");
    const int uc = !strcmp(mt, "uc"), l2 = !strcmp(dst, "l2");
    if ((!rel && !cpuw) || (!uc && strcmp(mt, "nc")) || (!l2 && strcmp(dst, "mc")) || late_ms < 0 || late_ms > 1000) {
        fprintf(stderr, "usage: %s --arm rel|cpuw [--mtype nc|uc] [--dst l2|mc] [--late-ms 0..1000] [--submit]\n", argv[0]);
        return 2;
    }
    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("relwait2: REFUSED: device init\n"); return 2; }
    struct buf lab, ibb;
    if (buf_make(dev, 4096, uc ? AMDGPU_VM_MTYPE_UC : 0, &lab) || buf_make(dev, 4096 * 2, 0, &ibb)) {
        printf("relwait2: REFUSED: buffers\n");
        return 2;
    }
    volatile uint32_t *L = (volatile uint32_t *)lab.cpu;
    uint32_t *ib = (uint32_t *)ibb.cpu;
    const uint64_t va1 = lab.va + 4 * S_L1, vaA = lab.va + 4 * S_LA, vaB = lab.va + 4 * S_LB, va2 = lab.va + 4 * S_L2;
    uint32_t na = 0, nb = 0, nc = 0;
    uint32_t ip_wait, ip_c;
    if (rel) {
        nb += wait_eq(ib + IB_B + nb, va1, 1);
        nb += write_data(ib + IB_B + nb, vaB, 1);
        na += release64(ib + IB_A + na, l2 ? 1u : 0u, va1, 1);
        na += write_data(ib + IB_A + na, vaA, 1);
        nc += acquire_sync(ib + IB_C + nc);
        nc += write_data(ib + IB_C + nc, va1, 1);
        ip_wait = AMDGPU_HW_IP_GFX;
        ip_c = AMDGPU_HW_IP_COMPUTE;
    } else {
        na += wait_eq(ib + IB_A + na, va2, 1);
        na += write_data(ib + IB_A + na, vaA, 1);
        nc += acquire_sync(ib + IB_C + nc);
        nc += write_data(ib + IB_C + nc, va2, 1);
        ip_wait = AMDGPU_HW_IP_COMPUTE;
        ip_c = AMDGPU_HW_IP_GFX;
    }
    na = pad(ib + IB_A, na);
    nb = rel ? pad(ib + IB_B, nb) : 0;
    nc = pad(ib + IB_C, nc);
    printf("relwait2: arm %s, labels %s (%s), %s; L1 %#" PRIx64 " LA %#" PRIx64 " LB %#" PRIx64 " L2 %#" PRIx64 "; IBs at %#" PRIx64 "\n",
           arm, mt, uc ? "AMDGPU_VM_MTYPE_UC" : "default MTYPE", rel ? (l2 ? "release DST_SEL 1 TC/L2" : "release DST_SEL 0 memory") : "CPU writes the label",
           va1, vaA, vaB, va2, ibb.va);
    if (rel) {
        dump("B (GFX, the waiter)", ib + IB_B, nb);
        dump("A (compute, the release)", ib + IB_A, na);
    } else {
        dump("A (compute, the waiter)", ib + IB_A, na);
    }
    dump(rel ? "C (compute, last-resort release)" : "C (GFX, last-resort release)", ib + IB_C, nc);
    if (!submit_flag) { printf("relwait2: dry run (no --submit): nothing submitted\n"); return 0; }

    amdgpu_bo_handle bos[2] = {lab.bo, ibb.bo};
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 2, bos, NULL, &list)) { printf("relwait2: REFUSED: context\n"); return 2; }
    __sync_synchronize();
    uint64_t sa = 0, sb = 0, sc = 0, swait;
    double t_cpu_l1 = -1, t_a = -1, t_pass = -1, t_rel;
    const double t0 = now_us();
    if (rel) {
        if (submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * IB_B, nb, &sb)) { printf("relwait2: REFUSED: submit B failed\n"); return 2; }
        usleep(20000); /* B polls L1 = 0 */
        t_rel = now_us() - t0;
        if (submit(AMDGPU_HW_IP_COMPUTE, ibb.va + 4 * IB_A, na, &sa)) {
            printf("relwait2: submit A failed: the last-resort release runs at once\n");
            t_rel = -1;
        }
        swait = sb;
    } else {
        if (submit(AMDGPU_HW_IP_COMPUTE, ibb.va + 4 * IB_A, na, &sa)) { printf("relwait2: REFUSED: submit A failed\n"); return 2; }
        usleep((useconds_t)late_ms * 1000); /* A polls L2 = 0 */
        t_rel = now_us() - t0;
        L[S_L2] = 1;
        __sync_synchronize();
        swait = sa;
    }
    const uint64_t pass_slot = rel ? S_LB : S_LA;
    while (t_rel >= 0 && now_us() - t0 < t_rel + 2e6) {
        const double t = now_us() - t0;
        if (rel && t_cpu_l1 < 0 && L[S_L1] == 1) t_cpu_l1 = t;
        if (rel && t_a < 0 && L[S_LA] == 1) t_a = t;
        if (t_pass < 0 && L[pass_slot] == 1) t_pass = t;
        if (t_pass >= 0 && (!rel || (t_cpu_l1 >= 0 && t_a >= 0))) break;
        usleep(20);
    }
    int rc = 0, used_c = 0;
    if (t_pass < 0) {
        used_c = 1;
        printf("relwait2: the waiter did not pass within 2 s: last-resort release C (ACQUIRE_MEM + GPU write)\n");
        if (submit(ip_c, ibb.va + 4 * IB_C, nc, &sc)) printf("relwait2: submit C FAILED\n");
        else done(ip_c, sc, 1500000000ull);
        const double tc = now_us() - t0;
        while (now_us() - t0 < tc + 500000.0 && L[pass_slot] != 1) usleep(50);
        if (L[pass_slot] == 1) t_pass = now_us() - t0;
        rc = 1;
    }
    const int wdone = done(ip_wait, swait, 1500000000ull);
    const int adone = rel ? done(AMDGPU_HW_IP_COMPUTE, sa, 0) : wdone;
    if (rel && t_cpu_l1 < 0 && L[S_L1] == 1) t_cpu_l1 = now_us() - t0;
    if (wdone != 1) rc = 3;
    const double base = t_rel;
    char b1[32], b2[32], b3[32];
    if (rel) {
        printf("relwait2: release submitted at %.0f us; after it: CPU sees L1 %s, A done (LA) %s, B passed (LB) %s%s\n",
               base, after(b1, sizeof b1, t_cpu_l1, base), after(b2, sizeof b2, t_a, base),
               after(b3, sizeof b3, t_pass, base), used_c ? " (B only after C)" : "");
        printf("relwait2: values at the end: L1 %u%s LA %u LB %u; A fence %d, B fence %d\n", L[S_L1],
               used_c ? " (C wrote it too)" : "", L[S_LA], L[S_LB], adone, wdone);
    } else {
        printf("relwait2: CPU wrote L2 at %.0f us (%ld ms after the submit); A passed (LA) %s after the write%s; A fence %d\n",
               base, late_ms, after(b1, sizeof b1, t_pass, base), used_c ? " (only after C)" : "", wdone);
    }
    printf("relwait2: RESULT %s (arm %s, %s%s%s)\n",
           rc == 0 ? "SEEN: the waiter passed by its own release" :
           rc == 1 ? "NOT SEEN: the waiter passed only after the GPU-side last-resort release" :
                     "STUCK: the waiter did not finish even after C; stop (R55), no further run on this boot",
           arm, mt, rel ? ", dst " : "", rel ? dst : "");
    amdgpu_bo_list_destroy(list);
    amdgpu_cs_ctx_free(ctx);
    return rc;
}
