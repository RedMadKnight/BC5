// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33.40: the cost of a mapping type (MTYPE) for GPU traffic, CP ONLY (not shader traffic).
// One GFX (or --ip compute) job: GPU clock, then N pairs of {WRITE_DATA i to buf+off (WR_CONFIRM, policy 0); COPY_DATA
// buf+off -> buf+off+4 (SRC_SEL/DST_SEL TC_L2, WR_CONFIRM)}, off = 64 * i mod size, then GPU clock again (COPY_DATA
// SRC_SEL 9, 64-bit, into a UC result page). --size 64 keeps every pair on one line; --size 1048576 walks 16,384 lines.
// The time is the GPU clock difference / N, in ns, from amdgpu's gpu_counter_freq (kHz); median of --reps jobs.
// It measures the command processor's write-then-dependent-read latency through each mapping, not shader loads/stores.
// Sources: nvd.h WRITE_DATA 107-157, COPY_DATA 251-318 (SRC_SEL 2 TC_L2, 9 GPU_CLOCK_COUNT; COUNT_SEL bit 16).
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o mtcost mtcost.c /usr/lib64/libdrm_amdgpu.so.1
// Run:   ./mtcost --mtype default --size 64             dry run: the first packets printed, nothing submitted
//        ./mtcost --submit --mtype default --size 64 --n 2000 --reps 10
// Exit: 0 measured; 2 refused; 3 a job not done in 2 s (STUCK, R55).
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define PKT3(op, n) ((3u << 30) | (((op) & 0xffu) << 8) | (((n) & 0x3fffu) << 16)) /* nvd.h:48-50 */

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
    if (amdgpu_bo_alloc(dev, &req, &b->bo) || amdgpu_bo_cpu_map(b->bo, &b->cpu)) return -1;
    if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, size, 4096, 0, &b->va, &b->vah, 0)) return -1;
    if (amdgpu_bo_va_op_raw(dev, b->bo, 0, size, b->va,
                            AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | mtype,
                            AMDGPU_VA_OP_MAP)) return -1;
    memset(b->cpu, 0, size);
    return 0;
}
static uint32_t clock_to(uint32_t *p, uint64_t va) { /* COPY_DATA SRC_SEL 9 (GPU clock), DST_SEL 2, COUNT_SEL 64-bit */
    p[0] = PKT3(0x40, 4);
    p[1] = 9u | (2u << 8) | (1u << 16) | (1u << 20);
    p[2] = 0;
    p[3] = 0;
    p[4] = (uint32_t)va;
    p[5] = (uint32_t)(va >> 32);
    return 6;
}
static int cmpd(const void *a, const void *b) {
    const double x = *(const double *)a, y = *(const double *)b;
    return x < y ? -1 : x > y;
}

int main(int argc, char **argv) {
    const char *mt = "default", *ipn = "gfx";
    int sub = 0, N = 2000, reps = 10;
    long size = 64;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) sub = 1;
        else if (!strcmp(argv[i], "--mtype") && i + 1 < argc) mt = argv[++i];
        else if (!strcmp(argv[i], "--size") && i + 1 < argc) size = atol(argv[++i]);
        else if (!strcmp(argv[i], "--n") && i + 1 < argc) N = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--reps") && i + 1 < argc) reps = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--ip") && i + 1 < argc) ipn = argv[++i];
        else { fprintf(stderr, "usage: %s [--submit] [--mtype default|uc|nc|wc|cc|rw] [--size 64|1048576] [--n N] [--reps R] [--ip gfx|compute]\n", argv[0]); return 2; }
    }
    uint64_t mtype;
    if (!strcmp(mt, "default")) mtype = AMDGPU_VM_MTYPE_DEFAULT;
    else if (!strcmp(mt, "uc")) mtype = AMDGPU_VM_MTYPE_UC;
    else if (!strcmp(mt, "nc")) mtype = AMDGPU_VM_MTYPE_NC;
    else if (!strcmp(mt, "wc")) mtype = AMDGPU_VM_MTYPE_WC;
    else if (!strcmp(mt, "cc")) mtype = AMDGPU_VM_MTYPE_CC;
    else if (!strcmp(mt, "rw")) mtype = AMDGPU_VM_MTYPE_RW;
    else { fprintf(stderr, "--mtype default|uc|nc|wc|cc|rw\n"); return 2; }
    const unsigned ip = !strcmp(ipn, "compute") ? AMDGPU_HW_IP_COMPUTE : AMDGPU_HW_IP_GFX;
    if (size < 64 || size > (64l << 20) || (size & 63) || N < 1 || N > 2900 || reps < 1 || reps > 100) { /* 11 N + 12 dwords must fit the 128-KiB IB */
        fprintf(stderr, "--size 64..64 MiB (multiple of 64), --n 1..2900, --reps 1..100\n");
        return 2;
    }
    const uint64_t bsize = (uint64_t)((size + 4095) & ~4095l);
    printf("mtcost: mtype %s, size %ld, N %d pairs, reps %d, ring %s; CP traffic only (WRITE_DATA + dependent COPY_DATA)\n",
           mt, size, N, reps, ipn);
    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("mtcost: REFUSED: device init\n"); return 2; }
    struct amdgpu_gpu_info gi;
    if (amdgpu_query_gpu_info(dev, &gi) || !gi.gpu_counter_freq) { printf("mtcost: REFUSED: gpu_counter_freq\n"); return 2; }
    struct buf b, res, ibb;
    if (buf_make(dev, bsize, mtype, &b) || buf_make(dev, 4096, AMDGPU_VM_MTYPE_UC, &res) || buf_make(dev, 131072, AMDGPU_VM_MTYPE_UC, &ibb)) {
        printf("mtcost: REFUSED: buffers\n");
        return 2;
    }
    uint32_t *ib = (uint32_t *)ibb.cpu, n = 0;
    n += clock_to(ib + n, res.va);
    for (int i = 0; i < N; ++i) {
        const uint64_t off = (uint64_t)(64l * i % size), va = b.va + off;
        ib[n++] = PKT3(0x37, 3);
        ib[n++] = (5u << 8) | (1u << 20); /* DST_SEL memory, WR_CONFIRM, policy 0 */
        ib[n++] = (uint32_t)va;
        ib[n++] = (uint32_t)(va >> 32);
        ib[n++] = (uint32_t)i;
        ib[n++] = PKT3(0x40, 4);
        ib[n++] = 2u | (2u << 8) | (1u << 20); /* SRC_SEL TC_L2, DST_SEL TC_L2, 32-bit, WR_CONFIRM */
        ib[n++] = (uint32_t)va;
        ib[n++] = (uint32_t)(va >> 32);
        ib[n++] = (uint32_t)(va + 4);
        ib[n++] = (uint32_t)((va + 4) >> 32);
    }
    n += clock_to(ib + n, res.va + 8);
    while (n & 7u) ib[n++] = 0xffff1000u;
    printf("mtcost: buffer %#" PRIx64 " (%" PRIu64 " bytes), IB %u dwords, gpu_counter_freq %u kHz\n", b.va, bsize, n, gi.gpu_counter_freq);
    if (!sub) {
        printf("mtcost: first packets:");
        for (uint32_t k = 0; k < 17; ++k) printf(" %08x", ib[k]);
        printf("\nmtcost: dry run (no --submit): nothing submitted\n");
        return 0;
    }
    amdgpu_context_handle ctx;
    amdgpu_bo_list_handle list;
    amdgpu_bo_handle bos[3] = {b.bo, res.bo, ibb.bo};
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 3, bos, NULL, &list)) { printf("mtcost: REFUSED: context\n"); return 2; }
    double *ns = calloc((size_t)reps, sizeof *ns);
    if (!ns) return 2;
    volatile uint64_t *R = (volatile uint64_t *)res.cpu;
    int rc = 0;
    for (int r = 0; r < reps; ++r) {
        R[0] = R[1] = 0;
        __sync_synchronize();
        struct amdgpu_cs_ib_info ibi;
        struct amdgpu_cs_request req;
        memset(&ibi, 0, sizeof ibi);
        memset(&req, 0, sizeof req);
        ibi.ib_mc_address = ibb.va;
        ibi.size = n;
        req.ip_type = ip;
        req.resources = list;
        req.number_of_ibs = 1;
        req.ibs = &ibi;
        if (amdgpu_cs_submit(ctx, 0, &req, 1)) { printf("mtcost: submit failed\n"); rc = 2; break; }
        struct amdgpu_cs_fence f;
        uint32_t expired = 0;
        memset(&f, 0, sizeof f);
        f.context = ctx;
        f.ip_type = ip;
        f.fence = req.seq_no;
        if (amdgpu_cs_query_fence_status(&f, 2000000000ull, 0, &expired) || !expired) { printf("mtcost: job %d not done in 2 s: STUCK\n", r); rc = 3; break; }
        const uint64_t c0 = R[0], c1 = R[1];
        ns[r] = c1 > c0 ? (double)(c1 - c0) * 1e6 / gi.gpu_counter_freq / N : -1.0;
    }
    if (rc == 0) {
        qsort(ns, (size_t)reps, sizeof *ns, cmpd);
        printf("mtcost: RESULT mtype %s size %ld ring %s: per write+copy pair median %.1f ns (min %.1f, max %.1f) over %d jobs\n",
               mt, size, ipn, ns[reps / 2], ns[0], ns[reps - 1], reps);
    }
    amdgpu_bo_list_destroy(list);
    amdgpu_cs_ctx_free(ctx);
    return rc;
}
