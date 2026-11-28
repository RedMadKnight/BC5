// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 11.4: the title-free wait test on pinned compute rings (amdgpu compute_pin=1).
//
// Question: when one hardware compute queue sits in a WAIT_REG_MEM poll, does another queue on the SAME pipe still
// run? (The HQD quantum, gfx_v10_0.c:7024-7026 in v7.3.5-ogc2; the open item of README 8.9 and 10.3.)
//
//   A  index 0 (comp_1.1.0, pipe 1): WAIT_REG_MEM until L == 1, then WRITE_DATA M = 1
//   C  index 4 (comp_1.1.1, pipe 1, A's pipe)   --arm same     WRITE_DATA C = 1
//      index 1 (comp_1.2.0, pipe 2, the control) --arm other
//   B  index 2 (comp_1.3.0, pipe 3): WRITE_DATA L = 1, the writer A waits for
// (index -> ring: the 0443 README 8.9 table; patch 0001 maps index i to the i-th normal-priority ring)
//
// Order: A, then 20 ms later C; C must finish within 500 ms while A still waits. Then B; A must finish within 500 ms.
// Safety: no wait outlives the test. If C or A is late, the CPU writes L = 1 itself, which releases A, and everything
// is waited for at most 3 s more: far under the box's lockup_timeout of 10 s, so no ring timeout, no reset.
//
// Packets: only WRITE_DATA (dst_sel 5 = memory, WR_CONFIRM; as gfx_v10_0_ring_test_ib, gfx_v10_0.c:4097-4101) and
// WAIT_REG_MEM (memory space 1, function 3 = equal, operation 0 = wait; as gfx_v10_0_wait_reg_mem, :4011-4031), with
// PACKET3 and the opcodes 0x37 / 0x3C from nvd.h:48-50, :106-116, :166-184. No shader, no title memory.
//
// Build (on the box, as the user):  gcc -O2 -Wall -o pinwait pinwait.c $(pkg-config --cflags --libs libdrm_amdgpu)
// Run:   ./pinwait                         prints the IBs only (no GPU access beyond opening the device)
//        ./pinwait --submit --arm other    the control: C on another pipe
//        ./pinwait --submit --arm same     the question: C on A's pipe
// It refuses unless /sys/module/amdgpu/parameters/compute_pin reads 1.
// Exit: 0 PASS (C ran while A waited, A ended by B's write), 1 C BLOCKED (C ran only after the CPU released A),
//       2 refused, 3 a job did not finish even after the CPU release (stop: R55, no further run on this boot).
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

#define PKT3(op, n) ((3u << 30) | (((op) & 0xffu) << 8) | (((n) & 0x3fffu) << 16)) /* nvd.h:48-50 */
#define OP_WRITE_DATA 0x37u
#define OP_WAIT_REG_MEM 0x3Cu

enum { IDX_A = 0, IDX_B = 2, IDX_C_SAME = 4, IDX_C_OTHER = 1 };
enum { OFF_L = 0, OFF_M = 1, OFF_C = 2 };          /* label dwords in the label BO */
enum { IB_A = 0, IB_B = 256, IB_C = 512 };          /* dword offsets of the three IBs in the IB BO */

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
    p[1] = (3u << 0) | (1u << 4); /* FUNCTION(3) equal, MEM_SPACE(1) memory, OPERATION(0) wait, ENGINE(0) */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x10u; /* poll interval, as the kernel's own users */
    return 7;
}

struct buf {
    amdgpu_bo_handle bo;
    amdgpu_va_handle vah;
    uint64_t va;
    void *cpu;
};

static int buf_make(amdgpu_device_handle dev, uint64_t size, struct buf *b) {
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

static amdgpu_context_handle ctx;
static amdgpu_bo_list_handle list;
static int submit_flag;

static int submit(uint32_t ring, uint64_t ib_va, uint32_t ndw, uint64_t *seq) {
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = ib_va;
    ib.size = ndw;
    req.ip_type = AMDGPU_HW_IP_COMPUTE;
    req.ip_instance = 0;
    req.ring = ring;
    req.resources = list;
    req.number_of_ibs = 1;
    req.ibs = &ib;
    int r = amdgpu_cs_submit(ctx, 0, &req, 1);
    *seq = req.seq_no;
    return r;
}

static int done(uint32_t ring, uint64_t seq, uint64_t timeout_ns) {
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = AMDGPU_HW_IP_COMPUTE;
    f.ip_instance = 0;
    f.ring = ring;
    f.fence = seq;
    if (amdgpu_cs_query_fence_status(&f, timeout_ns, 0, &expired)) return -1;
    return expired != 0;
}

int main(int argc, char **argv) {
    const char *arm = "other";
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) submit_flag = 1;
        else if (!strcmp(argv[i], "--arm") && i + 1 < argc) arm = argv[++i];
        else { fprintf(stderr, "usage: %s [--submit] [--arm other|same]\n", argv[0]); return 2; }
    }
    const int same = !strcmp(arm, "same");
    if (!same && strcmp(arm, "other")) { fprintf(stderr, "--arm is other or same\n"); return 2; }
    const uint32_t idx_c = same ? IDX_C_SAME : IDX_C_OTHER;

    char pin[8] = {0};
    FILE *pf = fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
    if (pf) { if (!fgets(pin, sizeof pin, pf)) pin[0] = 0; fclose(pf); }
    printf("pinwait: arm %s (A index %d, C index %u, B index %d), compute_pin %s\n", arm, IDX_A, idx_c, IDX_B,
           pf ? pin : "absent\n");
    if (pin[0] != '1') { printf("pinwait: REFUSED: the stock amdgpu re-picks rings; this test needs compute_pin=1\n"); return 2; }

    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("pinwait: REFUSED: device init\n"); return 2; }
    struct drm_amdgpu_info_hw_ip hw;
    memset(&hw, 0, sizeof hw);
    if (amdgpu_query_hw_ip_info(dev, AMDGPU_HW_IP_COMPUTE, 0, &hw) || hw.available_rings != 0xffu) {
        printf("pinwait: REFUSED: compute available_rings 0x%x, the patched module gives 0xff\n", hw.available_rings);
        return 2;
    }
    struct buf lab, ibb;
    if (buf_make(dev, 4096, &lab) || buf_make(dev, 4096 * 4, &ibb)) { printf("pinwait: REFUSED: buffers\n"); return 2; }
    volatile uint32_t *L = (volatile uint32_t *)lab.cpu;
    uint32_t *ibp = (uint32_t *)ibb.cpu;
    uint32_t na = 0, nb = 0, nc = 0;
    na += wait_eq(ibp + IB_A + na, lab.va + 4 * OFF_L, 1);
    na += write_data(ibp + IB_A + na, lab.va + 4 * OFF_M, 1);
    nb += write_data(ibp + IB_B + nb, lab.va + 4 * OFF_L, 1);
    nc += write_data(ibp + IB_C + nc, lab.va + 4 * OFF_C, 1);
    for (uint32_t i = 0; i < na; ++i) printf("  A[%u] %08x\n", i, ibp[IB_A + i]);
    for (uint32_t i = 0; i < nb; ++i) printf("  B[%u] %08x\n", i, ibp[IB_B + i]);
    for (uint32_t i = 0; i < nc; ++i) printf("  C[%u] %08x\n", i, ibp[IB_C + i]);
    printf("  labels L %#" PRIx64 " M %#" PRIx64 " C %#" PRIx64 "\n", lab.va, lab.va + 4, lab.va + 8);
    if (!submit_flag) { printf("pinwait: dry run (no --submit): nothing submitted\n"); return 0; }

    amdgpu_bo_handle bos[2] = {lab.bo, ibb.bo};
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 2, bos, NULL, &list)) { printf("pinwait: REFUSED: context\n"); return 2; }
    __sync_synchronize();

    uint64_t sa, sb, sc;
    const double t0 = now_ms();
    if (submit(IDX_A, ibb.va + 4 * IB_A, na, &sa)) { printf("pinwait: submit A failed\n"); return 2; }
    usleep(20000);
    const int a_early = done(IDX_A, sa, 0);
    printf("pinwait: %.1f ms A submitted; after 20 ms A done=%d M=%u (expect 0 0: A is waiting)\n", now_ms() - t0, a_early, L[OFF_M]);

    int released = 0, rc = 0;
    if (submit(idx_c, ibb.va + 4 * IB_C, nc, &sc)) { L[OFF_L] = 1; printf("pinwait: submit C failed, A released by the CPU\n"); released = 1; rc = 3; }
    const double tc = now_ms();
    int c_ok = rc ? 0 : done(idx_c, sc, 500000000ull);
    const int a_while = done(IDX_A, sa, 0);
    printf("pinwait: C on index %u: done=%d after %.1f ms, C=%u, A still waiting=%d\n", idx_c, c_ok, now_ms() - tc, L[OFF_C], a_while == 0);
    if (c_ok != 1) {
        printf("pinwait: C did not finish in 500 ms beside the waiting A: the CPU writes L = 1 to release A\n");
        L[OFF_L] = 1;
        __sync_synchronize();
        released = 1;
        c_ok = done(idx_c, sc, 3000000000ull);
        printf("pinwait: after the release C done=%d C=%u\n", c_ok, L[OFF_C]);
        rc = c_ok == 1 ? 1 : 3;
    }
    if (!released) {
        if (submit(IDX_B, ibb.va + 4 * IB_B, nb, &sb)) { L[OFF_L] = 1; printf("pinwait: submit B failed, A released by the CPU\n"); released = 1; rc = 3; }
        else {
            const int b_ok = done(IDX_B, sb, 500000000ull);
            printf("pinwait: B on index %d done=%d L=%u\n", IDX_B, b_ok, L[OFF_L]);
        }
    }
    int a_ok = done(IDX_A, sa, 500000000ull);
    if (a_ok != 1 && !released) {
        printf("pinwait: A not done 500 ms after B's write: the CPU writes L = 1\n");
        L[OFF_L] = 1;
        __sync_synchronize();
        released = 1;
        a_ok = done(IDX_A, sa, 3000000000ull);
        if (rc == 0) rc = 1;
    }
    printf("pinwait: A done=%d M=%u; total %.1f ms\n", a_ok, L[OFF_M], now_ms() - t0);
    if (a_ok != 1 || c_ok != 1) rc = 3;
    printf("pinwait: RESULT %s (arm %s)\n",
           rc == 0 ? "PASS: C ran while A waited; A ended by B's write" :
           rc == 1 ? "C BLOCKED: C ran only after the CPU released A" :
                     "STUCK: a job did not finish; stop (R55), no further run on this boot", arm);
    amdgpu_bo_list_destroy(list);
    amdgpu_cs_ctx_free(ctx);
    return rc;
}
