// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 18: does a RELEASE_MEM land while its own queue then sits in a WAIT_REG_MEM?
//
// Why: exp 0439's pin-boot record (2026-11-26) has the third title's queue-24 job stopped in a WAIT_REG_MEM at
// dword 226 after passing a RELEASE_MEM at dword 211 that writes label 0x20000082e0 = N; a second later the
// label still held N-1, and the GFX job that waits on it never moved. This runs the same shape on ONE compute
// ring of the STOCK driver (no pin boot needed), with no title memory:
//
//   IB = [ optional: a 1x16-group dispatch of s_endpgm ]
//        [ RELEASE_MEM  L1 = 1, in the arm's form ]
//        [ WAIT_REG_MEM until L2 == 1 ]
//        [ WRITE_DATA   L3 = 1 ]                    (marks "the CP got past the wait")
//
// CPU: zero the labels, submit, poll L1 for up to 2 s while the queue waits; then write L2 = 1 (the release) and
// wait up to 3 s for the job's fence. Result per arm:
//   LANDED-WHILE-WAITING (after N us), LANDED-AFTER-RELEASE (L1 = 1 only once L2 was written), or NEVER.
//
// Arms (--arm):
//   kernel      the kernel's own fence form, without its interrupt: dword 1 = GCR_SEQ | GL2_WB | GLM_INV |
//               GLM_WB | CACHE_POLICY(3) | EVENT_TYPE(CACHE_FLUSH_AND_INV_TS_EVENT) | EVENT_INDEX(5), dword 2 =
//               DATA_SEL(1) (gfx_v10_0_ring_emit_fence, gfx_v10_0.c:8721-8752 in v7.3.5-ogc2 e330c7ba). Control.
//   bop         BOTTOM_OF_PIPE_TS / index 5, DATA_SEL(1), INT_SEL 0: the shape BC5's filter gives a no-data
//               CS_DONE on the GFX ring (policy.cpp:694-702 in exp 0439's tree, 298fdccb).
//   csdone      CS_DONE / index 6, DATA_SEL(1), INT_SEL 0: what BC5 submits on a COMPUTE ring for a title's
//               CS_DONE release with data (only clear_int_sel applies there, policy.cpp:704-712).
//   csdone-int2 the same with INT_SEL(2), the title-like form before BC5 clears INT_SEL. TODO(verify) which
//               INT_SEL the title wrote: the exact dwords come from exp 0439; use --rel for them.
//   title       the third title's own packet, exp 0439's dump rr-010863-acb-q24-r2.bin dword 211 (BC5 submits it
//               unchanged): dword 1 0x00000528 (BOTTOM_OF_PIPE_TS, index 5), dword 2 0x40010000 (DATA_SEL 2 = 64-bit
//               data, INT_SEL 0, DST_SEL 1 = "TC/L2", nvd.h:387-390, kfd_pm4_headers_ai.h:481-482).
//   title-mc    the same with DST_SEL 0 (memory controller): the control for DST_SEL.
//   custom      --rel DW1,DW2 gives RELEASE_MEM's dwords 1 and 2 exactly (the address, data and ctxid are ours).
// --dispatch puts a dispatch before the release (any arm). The shader is s_endpgm (0xbf810000), the last
// instruction of IGT's gfx10 shaders (igt-gpu-tools lib/amdgpu/amd_shaders.c:183, 9d4b6ef, MIT), and the
// register setup is IGT's gfx10 compute path (lib/amdgpu/compute_utils/amd_dispatch_helpers.c
// amdgpu_dispatch_init / _write_cumask / _write2hw and amd_dispatch.c:169-179): START_X-Z 0, TMPRING_SIZE 0,
// PGM_LO/HI, PGM_RSRC1 0x000C0041, PGM_RSRC2 0x90, NUM_THREAD_X/Y/Z 0x40/1/1, PGM_RSRC3 0, the CU masks all on,
// RESOURCE_LIMITS 0, DISPATCH_DIRECT 0x10, 1, 1 with initiator 1 (COMPUTE_SHADER_EN), as IGT writes it.
//
// Packet layouts: PACKET3 / PACKET3_COMPUTE nvd.h:48-52; RELEASE_MEM 0x49 and its fields nvd.h:354-387 (8 dwords:
// header, event+GCR, DATA_SEL/INT_SEL/DST_SEL, addr lo, addr hi, data lo, data hi, int ctxid); WAIT_REG_MEM as
// pinwait.c; WRITE_DATA as pinwait.c; SET_SH_REG 0x76 / base 0x2c00 nvd.h:525-526; SET_SH_REG_INDEX 0x9B nvd.h:576;
// DISPATCH_DIRECT 0x15 nvd.h:61. Event types: CACHE_FLUSH_AND_INV_TS_EVENT 0x14, BOTTOM_OF_PIPE_TS 0x28,
// CS_DONE 0x2f (include/asic_reg/gca/gfx_7_2_enum.h:4794, :4814, :4821; the same values kfd_pm4_headers_ai.h:658
// uses for gfx9+ and Mesa's ac_barrier.c uses for gfx10). Whether RDNA1's MEC treats every event the same as
// older chips is what this test measures, not an assumption.
//
// Safety: every wait is released by the CPU within 2 s, the fence waited for 3 s more: far under the box's
// lockup_timeout of 10 s. Exit 3 (STUCK: the job did not finish after the release) means stop (R55), no further
// GPU run on that boot. Without --submit it prints the IB only.
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o relwait relwait.c /usr/lib64/libdrm_amdgpu.so.1
// Exit: 0 the arm ran to its end (the result line says how the release landed), 2 refused, 3 STUCK.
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
#define PKT3C(op, n) (PKT3(op, n) | (1u << 1))                                     /* nvd.h:52 */
#define OP_WRITE_DATA 0x37u
#define OP_WAIT_REG_MEM 0x3Cu
#define OP_RELEASE_MEM 0x49u
#define OP_SET_SH_REG 0x76u
#define OP_SET_SH_REG_INDEX 0x9Bu
#define OP_DISPATCH_DIRECT 0x15u
#define EV_CACHE_FLUSH_AND_INV_TS 0x14u
#define EV_BOTTOM_OF_PIPE_TS 0x28u
#define EV_CS_DONE 0x2fu
#define RM_GCR_GLM_WB (1u << 12)
#define RM_GCR_GLM_INV (1u << 13)
#define RM_GCR_GL2_WB (1u << 21)
#define RM_GCR_SEQ (1u << 22)
#define RM_CACHE_POLICY(x) ((uint32_t)(x) << 25)
#define RM_DATA_SEL(x) ((uint32_t)(x) << 29)
#define RM_INT_SEL(x) ((uint32_t)(x) << 24)

enum { OFF_L1 = 0, OFF_L2 = 4, OFF_L3 = 8 }; /* label dwords, 16 bytes apart: a 64-bit release to L1 writes 2 dwords */
enum { SHADER_OFF = 1024 };                   /* byte offset of the shader in the IB BO (256-byte aligned) */

static double now_us(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e6 + t.tv_nsec / 1e3;
}

static uint32_t sh(uint32_t *p, uint32_t reg, uint32_t v) { /* one SET_SH_REG, reg = dword offset from 0x2c00 */
    p[0] = PKT3C(OP_SET_SH_REG, 1);
    p[1] = reg;
    p[2] = v;
    return 3;
}

static uint32_t dispatch(uint32_t *p, uint64_t shader_va) {
    uint32_t n = 0;
    p[n++] = PKT3C(OP_SET_SH_REG, 3); /* COMPUTE_START_X..Z = 0 */
    p[n++] = 0x204;
    p[n++] = 0;
    p[n++] = 0;
    p[n++] = 0;
    n += sh(p + n, 0x218, 0); /* COMPUTE_TMPRING_SIZE */
    n += sh(p + n, 0x22a, 0); /* COMPUTE_SHADER_CHKSUM (IGT, version 10) */
    p[n++] = PKT3C(OP_SET_SH_REG_INDEX, 2); /* COMPUTE_STATIC_THREAD_MGMT_SE0..SE1, all CUs */
    p[n++] = 0x30000216;
    p[n++] = 0xffffffffu;
    p[n++] = 0xffffffffu;
    p[n++] = PKT3C(OP_SET_SH_REG_INDEX, 2); /* SE2..SE3 */
    p[n++] = 0x219;
    p[n++] = 0xffffffffu;
    p[n++] = 0xffffffffu;
    p[n++] = PKT3C(OP_SET_SH_REG, 2); /* COMPUTE_PGM_LO/HI */
    p[n++] = 0x20c;
    p[n++] = (uint32_t)(shader_va >> 8);
    p[n++] = (uint32_t)(shader_va >> 40);
    n += sh(p + n, 0x2e12 - 0x2c00, 0x000C0041u); /* COMPUTE_PGM_RSRC1 */
    n += sh(p + n, 0x2e13 - 0x2c00, 0x00000090u); /* COMPUTE_PGM_RSRC2 */
    n += sh(p + n, 0x2e07 - 0x2c00, 0x40);        /* COMPUTE_NUM_THREAD_X */
    n += sh(p + n, 0x2e08 - 0x2c00, 1);
    n += sh(p + n, 0x2e09 - 0x2c00, 1);
    n += sh(p + n, 0x228, 0); /* COMPUTE_PGM_RSRC3 */
    n += sh(p + n, 0x215, 0); /* COMPUTE_RESOURCE_LIMITS */
    p[n++] = PKT3C(OP_DISPATCH_DIRECT, 3);
    p[n++] = 0x10; /* dim x, as IGT */
    p[n++] = 1;
    p[n++] = 1;
    p[n++] = 1; /* COMPUTE_DISPATCH_INITIATOR: COMPUTE_SHADER_EN */
    return n;
}

static uint32_t release_mem(uint32_t *p, uint32_t dw1, uint32_t dw2, uint64_t va, uint32_t v) {
    p[0] = PKT3(OP_RELEASE_MEM, 6);
    p[1] = dw1;
    p[2] = dw2;
    p[3] = (uint32_t)va;
    p[4] = (uint32_t)(va >> 32);
    p[5] = v;
    p[6] = 0;
    p[7] = 0;
    return 8;
}

static uint32_t wait_eq(uint32_t *p, uint64_t va, uint32_t ref) { /* as pinwait.c */
    p[0] = PKT3(OP_WAIT_REG_MEM, 5);
    p[1] = (3u << 0) | (1u << 4);
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x10u;
    return 7;
}

static uint32_t write_data(uint32_t *p, uint64_t va, uint32_t v) { /* as pinwait.c */
    p[0] = PKT3(OP_WRITE_DATA, 3);
    p[1] = (5u << 8) | (1u << 20);
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = v;
    return 5;
}

struct buf {
    amdgpu_bo_handle bo;
    amdgpu_va_handle vah;
    uint64_t va;
    void *cpu;
};

static int buf_make(amdgpu_device_handle dev, uint64_t size, struct buf *b) { /* as pinwait.c: GTT, R/W/X map */
    struct amdgpu_bo_alloc_request req;
    memset(&req, 0, sizeof req);
    req.alloc_size = size;
    req.phys_alignment = 4096;
    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
    if (amdgpu_bo_alloc(dev, &req, &b->bo)) return -1;
    if (amdgpu_bo_cpu_map(b->bo, &b->cpu)) return -1;
    if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, size, 4096, 0, &b->va, &b->vah, 0)) return -1;
    if (amdgpu_bo_va_op(b->bo, 0, size, b->va, 0, AMDGPU_VA_OP_MAP)) return -1;
    memset(b->cpu, 0, size);
    return 0;
}

int main(int argc, char **argv) {
    const char *arm = "kernel";
    int submit_flag = 0, disp = 0, have_rel = 0;
    uint32_t ring = 0, rel1 = 0, rel2 = 0;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) submit_flag = 1;
        else if (!strcmp(argv[i], "--dispatch")) disp = 1;
        else if (!strcmp(argv[i], "--arm") && i + 1 < argc) arm = argv[++i];
        else if (!strcmp(argv[i], "--ring") && i + 1 < argc) ring = (uint32_t)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--rel") && i + 1 < argc) {
            char *e;
            rel1 = (uint32_t)strtoul(argv[++i], &e, 0);
            if (*e != ',') { fprintf(stderr, "--rel DW1,DW2\n"); return 2; }
            rel2 = (uint32_t)strtoul(e + 1, NULL, 0);
            have_rel = 1;
        } else {
            fprintf(stderr, "usage: %s [--submit] [--dispatch] [--ring N] [--arm kernel|bop|title|title-mc|csdone|csdone-int2|custom] [--rel DW1,DW2]\n", argv[0]);
            return 2;
        }
    }
    uint32_t dw1, dw2;
    if (!strcmp(arm, "kernel")) {
        dw1 = RM_GCR_SEQ | RM_GCR_GL2_WB | RM_GCR_GLM_INV | RM_GCR_GLM_WB | RM_CACHE_POLICY(3) | EV_CACHE_FLUSH_AND_INV_TS | (5u << 8);
        dw2 = RM_DATA_SEL(1);
    } else if (!strcmp(arm, "bop")) {
        dw1 = EV_BOTTOM_OF_PIPE_TS | (5u << 8);
        dw2 = RM_DATA_SEL(1);
    } else if (!strcmp(arm, "csdone")) {
        dw1 = EV_CS_DONE | (6u << 8);
        dw2 = RM_DATA_SEL(1);
    } else if (!strcmp(arm, "csdone-int2")) {
        dw1 = EV_CS_DONE | (6u << 8);
        dw2 = RM_DATA_SEL(1) | RM_INT_SEL(2);
    } else if (!strcmp(arm, "title")) {
        dw1 = 0x00000528u;
        dw2 = 0x40010000u;
    } else if (!strcmp(arm, "title-mc")) {
        dw1 = 0x00000528u;
        dw2 = 0x40000000u;
    } else if (!strcmp(arm, "custom")) {
        if (!have_rel) { fprintf(stderr, "--arm custom needs --rel DW1,DW2\n"); return 2; }
        dw1 = rel1;
        dw2 = rel2;
    } else { fprintf(stderr, "unknown --arm %s\n", arm); return 2; }
    if (have_rel && strcmp(arm, "custom")) { fprintf(stderr, "--rel goes with --arm custom\n"); return 2; }
    /* DST_SEL 0 memory or 1 TC/L2 only; 2 and 3 write a queue register (kfd_pm4_headers_ai.h:483-484) */
    if (((dw2 >> 16) & 3u) > 1u) { fprintf(stderr, "REFUSED: DST_SEL %u (dword 2 bits 17:16) is not memory or L2\n", (dw2 >> 16) & 3u); return 2; }
    if (dw2 >> 29 > 2u) { fprintf(stderr, "REFUSED: DATA_SEL %u: only 0-2 (none, 32-bit, 64-bit data)\n", dw2 >> 29); return 2; }

    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("relwait: REFUSED: device init\n"); return 2; }
    struct buf lab, ibb;
    if (buf_make(dev, 4096, &lab) || buf_make(dev, 4096, &ibb)) { printf("relwait: REFUSED: buffers\n"); return 2; }
    volatile uint32_t *L = (volatile uint32_t *)lab.cpu;
    uint32_t *ib = (uint32_t *)ibb.cpu;
    ib[SHADER_OFF / 4] = 0xbf810000u; /* s_endpgm */
    uint32_t n = 0, at_rel, at_wait, at_mark;
    if (disp) n += dispatch(ib + n, ibb.va + SHADER_OFF);
    at_rel = n;
    n += release_mem(ib + n, dw1, dw2, lab.va + 4 * OFF_L1, 1);
    at_wait = n;
    n += wait_eq(ib + n, lab.va + 4 * OFF_L2, 1);
    at_mark = n;
    n += write_data(ib + n, lab.va + 4 * OFF_L3, 1);
    while (n & 7u) ib[n++] = 0xffff1000u; /* type-3 NOP padding (IGT GFX_COMPUTE_NOP, amd_PM4.h:221) */
    if (n * 4 > SHADER_OFF) { printf("relwait: REFUSED: IB overlaps the shader\n"); return 2; }

    printf("relwait: arm %s%s, compute ring %u, RELEASE_MEM dw1 %08x dw2 %08x (event 0x%02x index %u, DATA_SEL %u, INT_SEL %u, DST_SEL %u)\n",
           arm, disp ? " + dispatch" : "", ring, dw1, dw2, dw1 & 0x3fu, (dw1 >> 8) & 0xfu, dw2 >> 29, (dw2 >> 24) & 3u,
           (dw2 >> 16) & 3u);
    printf("relwait: IB %u dwords at %#" PRIx64 " (release at dword %u, wait at %u, marker at %u); labels L1 %#" PRIx64
           " L2 %#" PRIx64 " L3 %#" PRIx64 "%s\n",
           n, ibb.va, at_rel, at_wait, at_mark, lab.va + 4 * OFF_L1, lab.va + 4 * OFF_L2, lab.va + 4 * OFF_L3, disp ? "; shader s_endpgm at IB + 1024" : "");
    for (uint32_t i = 0; i < n; ++i) printf("%s%08x%s", i % 8 ? " " : "  ", ib[i], i % 8 == 7 || i + 1 == n ? "\n" : "");
    if (!submit_flag) { printf("relwait: dry run (no --submit): nothing submitted\n"); return 0; }

    amdgpu_context_handle ctx;
    amdgpu_bo_list_handle list;
    amdgpu_bo_handle bos[2] = {lab.bo, ibb.bo};
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 2, bos, NULL, &list)) { printf("relwait: REFUSED: context\n"); return 2; }
    __sync_synchronize();

    struct amdgpu_cs_ib_info ibi;
    struct amdgpu_cs_request req;
    memset(&ibi, 0, sizeof ibi);
    memset(&req, 0, sizeof req);
    ibi.ib_mc_address = ibb.va;
    ibi.size = n;
    req.ip_type = AMDGPU_HW_IP_COMPUTE;
    req.ring = ring;
    req.resources = list;
    req.number_of_ibs = 1;
    req.ibs = &ibi;
    const double t0 = now_us();
    if (amdgpu_cs_submit(ctx, 0, &req, 1)) { printf("relwait: REFUSED: submit failed\n"); return 2; }
    double t_l1 = -1;
    while (now_us() - t0 < 2e6) {
        if (L[OFF_L1] == 1) { t_l1 = now_us() - t0; break; }
        usleep(50);
    }
    const uint32_t l3_before = L[OFF_L3];
    const double t_rel = now_us() - t0;
    L[OFF_L2] = 1; /* the release */
    __sync_synchronize();
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = AMDGPU_HW_IP_COMPUTE;
    f.ring = ring;
    f.fence = req.seq_no;
    const int qr = amdgpu_cs_query_fence_status(&f, 3000000000ull, 0, &expired);
    const double t_end = now_us() - t0;
    const uint32_t l1 = L[OFF_L1], l3 = L[OFF_L3];
    printf("relwait: L1 %s; L3 before the release %u; release written at %.0f us; job %s at %.0f us; after: L1 %u L3 %u\n",
           t_l1 >= 0 ? "landed" : "not landed in 2 s", l3_before, t_rel, qr == 0 && expired ? "done" : "NOT done", t_end, l1, l3);
    if (t_l1 >= 0) printf("relwait: L1 landed after %.0f us\n", t_l1);
    int rc = 0;
    const char *res;
    if (qr != 0 || !expired) { res = "STUCK: the job did not finish after the release; stop (R55), no further run on this boot"; rc = 3; }
    else if (t_l1 >= 0) res = "LANDED-WHILE-WAITING";
    else if (l1 == 1) res = "LANDED-AFTER-RELEASE: the release wrote L1 only once the wait behind it was released";
    else res = "NEVER: L1 not written even after the job finished";
    if (l3_before) printf("relwait: NOTE: L3 was 1 before the release: the CP did not wait\n");
    printf("relwait: RESULT %s (arm %s%s)\n", res, arm, disp ? " + dispatch" : "");
    amdgpu_bo_list_destroy(list);
    amdgpu_cs_ctx_free(ctx);
    return rc;
}
