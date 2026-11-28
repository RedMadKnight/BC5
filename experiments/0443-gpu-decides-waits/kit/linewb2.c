// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33.38: does a RELEASE_MEM through TC_L2 reach a poller on another ring without a write-back?
// The title's stall of 2026-11-27 (exp 0439's heads.txt, LUt3): the dcb's root RELEASE_MEM (BOTTOM_OF_PIPE_TS,
// DST_SEL TC_L2, 64-bit) had executed, yet the compute pollers and the CPU read the old value, and the dcb then stood
// at a wait before any ACQUIRE_MEM with GL2_WB. This test has the same shape with NO write-back unless an arm adds one:
//   per iteration n = 1..N:
//     P (compute index 0, pinned ring): WAIT_REG_MEM line+0 == n (--pollpol, --pollop), then WRITE_DATA ack = n
//     W (GFX ring): RELEASE_MEM n to line+0 (--rel tcl2|mem, --relpol), then --wb none|range|gl2wb|title, then
//        WAIT_REG_MEM ack == n (ack is UC), so W cannot end before P has seen n
//     CPU: samples line+0 from W's submit; records when memory first shows n and when the ack comes
//   If P has not acked 1 s after W: a TIMEOUT (counted), the CPU writes n into line+0 (P's release through memory) and
//   waits 1 s more; still none: the CPU writes the ack itself (W's release) and counts it FORCED; a job not done 2 s
//   later is STUCK (exit 3, R55).
// Sources (README 33.38): RELEASE_MEM DST_SEL 0 = MC, 1 = TC/L2, CACHE_POLICY bits 25-26 (nvd.h 367-390, the box
// kernel's amdgpu source); WAIT_REG_MEM OPERATION bits 6-7 (0 wait, 3 WAIT_MEM_PREEMPTABLE), CACHE_POLICY bits 25-26
// 0 LRU .. 3 BYPASS (nvd.h 180-216); ACQUIRE_MEM GCR_CNTL GL2_RANGE bits 11-12 (2 = RANGE), GL2_WB bit 15 (nvd.h
// 447-501). TODO(verify): CP_COHER_BASE/SIZE units for the ranged arm (taken here as 256 bytes: base = va >> 8).
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o linewb2 linewb2.c /usr/lib64/libdrm_amdgpu.so.1
// Run:   ./linewb2 [arm options]               dry run: buffers and the IBs printed, nothing submitted
//        ./linewb2 --submit --n 200 [arm options]
// Exit: 0 every iteration acked without the CPU; 1 TIMEOUTs (a FINDING, not a stop); 2 refused; 3 STUCK (stop, R55).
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

static double now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e3 + t.tv_nsec / 1e6;
}
static uint32_t write_data(uint32_t *p, uint64_t va, uint32_t v) {
    p[0] = PKT3(0x37, 3);
    p[1] = (5u << 8) | (1u << 20); /* DST_SEL(5) memory, WR_CONFIRM */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = v;
    return 5;
}
/* dw1: FUNCTION 3 equal, MEM_SPACE 1, OPERATION op, ENGINE ME, CACHE_POLICY pol; the title's dw1 is 0x13 (op 0, pol 0) */
static uint32_t wait_eq(uint32_t *p, uint64_t va, uint32_t ref, uint32_t op, uint32_t pol) {
    p[0] = PKT3(0x3C, 5);
    p[1] = 0x13u | ((op & 3u) << 6) | ((pol & 3u) << 25);
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x19u; /* the title's poll interval */
    return 7;
}
/* the title's dw1 0x00000528 (BOTTOM_OF_PIPE_TS, EVENT_INDEX 5) and dw2 0x40010000 (DATA_SEL 2, DST_SEL 1) */
/* --relgcr: the kernel gfx10 fence's GCR bits in dw1, SEQ | GL2_WB | GLM_INV | GLM_WB (gfx_v10_0.c:8884-8887,
   nvd.h:357-366); the title's dw1 has none */
static uint32_t g_relgcr = 0;
/* --hold MS (README 33.41): after P's ack, W waits for a second ack (ack+0x40) that the CPU writes MS later, so W's job
   (and the kernel fence after it) does not end for MS; the CPU samples line+0 the whole time. The title's dcb runs for
   tens of ms after a release. */
static double g_hold = 0;
/* --nop (README 33.43, needs --hold): no P at all; W releases and stands for the hold; the CPU alone samples line+0 from
   W's submit, so a write-back triggered by P's poll or P's WRITE_DATA is ruled out */
static int g_nop = 0;
static uint32_t release64(uint32_t *p, uint64_t va, uint64_t v, uint32_t dst, uint32_t pol) {
    p[0] = PKT3(0x49, 6);
    p[1] = 0x00000528u | ((pol & 3u) << 25) | g_relgcr;
    p[2] = (2u << 29) | ((dst & 3u) << 16);
    p[3] = (uint32_t)va;
    p[4] = (uint32_t)(va >> 32);
    p[5] = (uint32_t)v;
    p[6] = (uint32_t)(v >> 32);
    p[7] = 0;
    return 8;
}
/* ACQUIRE_MEM, the title's dw1 (README 30.1); ranged: base/size of the 256-byte block around va (TODO(verify) units) */
static uint32_t acquire(uint32_t *p, uint32_t gcr, int ranged, uint64_t va) {
    p[0] = PKT3(0x58, 6);
    p[1] = 0x86007fc0u;
    p[2] = ranged ? 1u : 0xfffffffeu;
    p[3] = ranged ? 0u : 0x000000ffu;
    p[4] = ranged ? (uint32_t)(va >> 8) : 0x00000001u;
    p[5] = ranged ? (uint32_t)(va >> 40) & 0xffffffu : 0u;
    p[6] = 0x00000019u;
    p[7] = gcr;
    return 8;
}
static uint32_t pad(uint32_t *p, uint32_t n) {
    while (n & 7u) p[n++] = 0xffff1000u;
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
    if (amdgpu_bo_alloc(dev, &req, &b->bo) || amdgpu_bo_cpu_map(b->bo, &b->cpu)) return -1;
    if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, size, 4096, 0, &b->va, &b->vah, 0)) return -1;
    if (amdgpu_bo_va_op_raw(dev, b->bo, 0, size, b->va,
                            AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | mtype,
                            AMDGPU_VA_OP_MAP)) return -1;
    memset(b->cpu, 0, size);
    return 0;
}
static amdgpu_context_handle ctx;
static amdgpu_bo_list_handle list;
static int submit(unsigned ip, uint64_t ib_va, uint32_t ndw, uint64_t *seq) {
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = ib_va;
    ib.size = ndw;
    req.ip_type = ip;
    req.ring = 0;
    req.resources = list;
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
static int cmpd(const void *a, const void *b) {
    const double x = *(const double *)a, y = *(const double *)b;
    return x < y ? -1 : x > y;
}

int main(int argc, char **argv) {
    const char *mt = "default", *rel = "tcl2", *wb = "none";
    int sub = 0, N = 200;
    uint32_t relpol = 0, pollpol = 0, pollop = 0;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) sub = 1;
        else if (!strcmp(argv[i], "--mtype") && i + 1 < argc) mt = argv[++i];
        else if (!strcmp(argv[i], "--rel") && i + 1 < argc) rel = argv[++i];
        else if (!strcmp(argv[i], "--relpol") && i + 1 < argc) relpol = (uint32_t)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--wb") && i + 1 < argc) wb = argv[++i];
        else if (!strcmp(argv[i], "--hold") && i + 1 < argc) g_hold = atof(argv[++i]);
        else if (!strcmp(argv[i], "--nop")) g_nop = 1;
        else if (!strcmp(argv[i], "--relgcr")) g_relgcr = (1u << 22) | (1u << 21) | (1u << 13) | (1u << 12);
        else if (!strcmp(argv[i], "--pollpol") && i + 1 < argc) pollpol = (uint32_t)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--pollop") && i + 1 < argc) pollop = (uint32_t)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--n") && i + 1 < argc) N = atoi(argv[++i]);
        else {
            fprintf(stderr, "usage: %s [--submit] [--mtype default|uc|nc|wc|cc|rw] [--rel tcl2|mem] [--relpol 0-3] "
                            "[--wb none|range|gl2wb|title] [--relgcr] [--hold MS] [--pollpol 0-3] [--pollop 0|3] [--n N]\n", argv[0]);
            return 2;
        }
    }
    uint64_t mtype;
    if (!strcmp(mt, "default")) mtype = AMDGPU_VM_MTYPE_DEFAULT;
    else if (!strcmp(mt, "uc")) mtype = AMDGPU_VM_MTYPE_UC;
    else if (!strcmp(mt, "nc")) mtype = AMDGPU_VM_MTYPE_NC; /* gfx10: default and rw also become NC (README 33.40) */
    else if (!strcmp(mt, "wc")) mtype = AMDGPU_VM_MTYPE_WC;
    else if (!strcmp(mt, "cc")) mtype = AMDGPU_VM_MTYPE_CC;
    else if (!strcmp(mt, "rw")) mtype = AMDGPU_VM_MTYPE_RW;
    else { fprintf(stderr, "--mtype default|uc|nc|wc|cc|rw\n"); return 2; }
    uint32_t dst;
    if (!strcmp(rel, "tcl2")) dst = 1;
    else if (!strcmp(rel, "mem")) dst = 0;
    else { fprintf(stderr, "--rel tcl2|mem\n"); return 2; }
    /* none; range: GL2_RANGE 2 + GL2_WB on the line's block; gl2wb: GL2_WB alone, whole cache; title: the title's 0xc3e1 */
    int wbk;
    uint32_t gcr = 0;
    if (!strcmp(wb, "none")) wbk = 0;
    else if (!strcmp(wb, "range")) { wbk = 1; gcr = (2u << 11) | (1u << 15); }
    else if (!strcmp(wb, "gl2wb")) { wbk = 2; gcr = 1u << 15; }
    else if (!strcmp(wb, "title")) { wbk = 3; gcr = 0x0000c3e1u; }
    else { fprintf(stderr, "--wb none|range|gl2wb|title\n"); return 2; }
    if (g_hold < 0 || g_hold > 500) { fprintf(stderr, "--hold 0..500 ms\n"); return 2; }
    if (g_nop && g_hold <= 0) { fprintf(stderr, "--nop needs --hold MS\n"); return 2; }
    if (relpol > 3 || pollpol > 3 || (pollop != 0 && pollop != 3)) { fprintf(stderr, "policy 0-3, pollop 0|3\n"); return 2; }
    if (N < 1 || N > 100000) { fprintf(stderr, "--n 1..100000\n"); return 2; }
    char pin[8] = {0};
    FILE *pf = fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
    if (pf) { if (!fgets(pin, sizeof pin, pf)) pin[0] = 0; fclose(pf); }
    pin[strcspn(pin, "\n")] = 0;
    printf("linewb2: arm mtype %s rel %s relpol %u relgcr 0x%x wb %s (GCR 0x%05x) hold %.0f ms pollpol %u pollop %u, N %d, compute_pin %s\n", mt,
           rel, relpol, g_relgcr, wb, gcr, g_hold, pollpol, pollop, N, pf ? pin : "absent");
    if (sub && pin[0] != '1') { printf("linewb2: REFUSED: needs compute_pin=1 (P on a pinned ring)\n"); return 2; }
    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("linewb2: REFUSED: device init\n"); return 2; }
    struct buf line, ack, ibb;
    if (buf_make(dev, 4096, mtype, &line) || buf_make(dev, 4096, AMDGPU_VM_MTYPE_UC, &ack) || buf_make(dev, 65536, AMDGPU_VM_MTYPE_UC, &ibb)) {
        printf("linewb2: REFUSED: buffers\n");
        return 2;
    }
    volatile uint64_t *L = (volatile uint64_t *)line.cpu;
    volatile uint32_t *A = (volatile uint32_t *)ack.cpu;
    uint32_t *ib = (uint32_t *)ibb.cpu;
    enum { IB_P = 0, IB_W = 256, SLOT = 1024, NSLOT = 16 }; /* UC IBs rotating over 16 slots (README 33.33) */
    printf("linewb2: line %#" PRIx64 ", ack %#" PRIx64 " (UC), IBs %#" PRIx64 " (UC)\n", line.va, ack.va, ibb.va);
    if (!sub) {
        uint32_t n = wait_eq(ib + IB_P, line.va, 1, pollop, pollpol);
        n += write_data(ib + IB_P + n, ack.va, 1);
        uint32_t m = release64(ib + IB_W, line.va, 1, dst, relpol);
        if (wbk) m += acquire(ib + IB_W + m, gcr, wbk == 1, line.va);
        if (!g_nop) m += wait_eq(ib + IB_W + m, ack.va, 1, 0, 0);
        if (g_hold > 0) m += wait_eq(ib + IB_W + m, ack.va + 0x40, 1, 0, 0);
        printf("linewb2: P (n = 1):");
        for (uint32_t k = 0; k < n; ++k) printf(" %08x", ib[IB_P + k]);
        printf("\nlinewb2: W (n = 1):");
        for (uint32_t k = 0; k < m; ++k) printf(" %08x", ib[IB_W + k]);
        printf("\nlinewb2: dry run (no --submit): nothing submitted\n");
        return 0;
    }
    amdgpu_bo_handle bos[3] = {line.bo, ack.bo, ibb.bo};
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 3, bos, NULL, &list)) { printf("linewb2: REFUSED: context\n"); return 2; }
    double *lat = calloc((size_t)N, sizeof *lat), *mem = calloc((size_t)N, sizeof *mem);
    if (!lat || !mem) return 2;
    long timeouts = 0, forced = 0, mem_before_ack = 0, mem_after_ack = 0, mem_never = 0, nl = 0, nm = 0;
    /* where memory (the CPU's view) first showed n, for iterations P acked alone: 0 before the ack, 1 right after,
       2 at +1 ms, 3 at +10 ms, 4 after W's fence, 5 after a GFX job with the title's full ACQUIRE_MEM, 6 not even then */
    long late[8] = {0}, nh = 0; /* 7: during --hold, while W still runs */
    double *hold_t = calloc((size_t)N, sizeof *hold_t);
    if (!hold_t) return 2;
    int rc = 0, ran = 0;
    const double t0 = now_ms();
    for (int it = 1; it <= N && rc < 2; ++it) {
        const uint32_t so = SLOT * (uint32_t)(it % NSLOT), ip = so + IB_P, iw = so + IB_W;
        uint32_t n = wait_eq(ib + ip, line.va, (uint32_t)it, pollop, pollpol);
        n = pad(ib + ip, n + write_data(ib + ip + n, ack.va, (uint32_t)it));
        uint32_t m = release64(ib + iw, line.va, (uint64_t)it, dst, relpol);
        if (wbk) m += acquire(ib + iw + m, gcr, wbk == 1, line.va);
        if (!g_nop) m += wait_eq(ib + iw + m, ack.va, (uint32_t)it, 0, 0);
        if (g_hold > 0) m += wait_eq(ib + iw + m, ack.va + 0x40, (uint32_t)it, 0, 0); /* --hold: the second ack */
        m = pad(ib + iw, m);
        __sync_synchronize();
        uint64_t sp = 0, sw = 0;
        if (!g_nop && submit(AMDGPU_HW_IP_COMPUTE, ibb.va + 4 * ip, n, &sp)) { printf("linewb2: submit P failed at %d\n", it); rc = 2; break; }
        const double ts = now_ms();
        if (submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * iw, m, &sw)) {
            printf("linewb2: submit W failed at %d: the CPU releases P\n", it);
            L[0] = (uint64_t)it;
            rc = 2;
        }
        double tmem = -1, tack = -1;
        int helped = 0;
        for (;;) {
            const double t = now_ms() - ts;
            if (tmem < 0 && L[0] == (uint64_t)it) tmem = t;
            if (g_nop || A[0] == (uint32_t)it) { tack = g_nop ? 0.0 : t; break; } /* --nop: the hold counts from W's submit */
            if (t >= 1000.0 && helped == 0) {
                if (timeouts < 10) printf("linewb2: iteration %d: TIMEOUT, P not done 1 s after W (ack %u, line+0 in memory %#" PRIx64 "): the CPU writes n into line+0\n", it, A[0], L[0]);
                ++timeouts;
                helped = 1;
                L[0] = (uint64_t)it;
                __sync_synchronize();
            } else if (t >= 2000.0 && helped == 1) {
                printf("linewb2: iteration %d: P still not done 1 s after the CPU's line write: the CPU writes the ack (FORCED) "
                       "and a GFX rescue job writes n back (GL2 WB+INV, WRITE_DATA bypass)\n", it);
                ++forced;
                A[0] = (uint32_t)it;
                __sync_synchronize();
                /* README 19: a CPU write may not reach a polling queue; W ends on the forced ack, then the rescue job
                   runs on the GFX ring after it: the title's full ACQUIRE_MEM, then WRITE_DATA n, CACHE_POLICY bypass */
                const uint32_t ir = so + 512;
                uint32_t k = acquire(ib + ir, 0x0000c3e1u, 0, 0);
                ib[ir + k] = PKT3(0x37, 3);
                ib[ir + k + 1] = (5u << 8) | (1u << 20) | (3u << 25);
                ib[ir + k + 2] = (uint32_t)line.va;
                ib[ir + k + 3] = (uint32_t)(line.va >> 32);
                ib[ir + k + 4] = (uint32_t)it;
                k = pad(ib + ir, k + 5);
                __sync_synchronize();
                uint64_t sr = 0;
                if (submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * ir, k, &sr)) printf("linewb2: rescue submit failed\n");
                break;
            }
        }
        if (!helped) {
            lat[nl++] = tack;
            if (tmem >= 0) { ++mem_before_ack; mem[nm++] = tmem; }
            else if (L[0] == (uint64_t)it) ++mem_after_ack; /* read once right after the ack */
            else ++mem_never;
        }
        int st = helped ? -1 : tmem >= 0 ? 0 : L[0] == (uint64_t)it ? 1 : -1;
        if (g_hold > 0) {
            /* --hold: W still runs (it waits for the second ack); the CPU samples memory for the whole hold */
            while (now_ms() - ts < tack + g_hold) {
                if (!helped && st < 0 && L[0] == (uint64_t)it) { st = 7; hold_t[nh++] = now_ms() - ts - tack; }
            }
            A[16] = (uint32_t)it; /* W's release */
            __sync_synchronize();
        } else {
            if (!helped && st < 0) {
                while (now_ms() - ts < tack + 1.0) {}
                if (L[0] == (uint64_t)it) st = 2;
            }
            if (!helped && st < 0) {
                while (now_ms() - ts < tack + 10.0) {}
                if (L[0] == (uint64_t)it) st = 3;
            }
        }
        if ((!g_nop && done(AMDGPU_HW_IP_COMPUTE, sp, 2000000000ull) != 1) || (sw && done(AMDGPU_HW_IP_GFX, sw, 2000000000ull) != 1)) {
            printf("linewb2: iteration %d: a job not done 2 s after the releases: STUCK\n", it);
            rc = 3;
        }
        if (!helped && st < 0 && rc != 3 && L[0] == (uint64_t)it) st = 4;
        if (!helped && st < 0 && rc != 3) {
            const uint32_t ifl = so + 768; /* a separate GFX job: the title's full ACQUIRE_MEM (GL2 WB + INV) */
            const uint32_t k = pad(ib + ifl, acquire(ib + ifl, 0x0000c3e1u, 0, 0));
            __sync_synchronize();
            uint64_t sf = 0;
            if (submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * ifl, k, &sf) || done(AMDGPU_HW_IP_GFX, sf, 2000000000ull) != 1) {
                printf("linewb2: iteration %d: the flush job failed or is not done: STUCK\n", it);
                rc = 3;
            } else if (L[0] == (uint64_t)it) st = 5;
        }
        if (!helped) ++late[st < 0 ? 6 : st];
        A[16] = (uint32_t)it; /* in every path: W must not wait on the second ack past its iteration */
        ran = it;
        if (timeouts >= 20 && rc == 0) { printf("linewb2: 20 TIMEOUTs: the arm is decided, stopping early\n"); break; }
    }
    qsort(lat, (size_t)nl, sizeof *lat, cmpd);
    qsort(mem, (size_t)nm, sizeof *mem, cmpd);
    printf("linewb2: %d iterations in %.0f ms: %ld acked by P alone, %ld TIMEOUTs, %ld FORCED\n", ran, now_ms() - t0, nl, timeouts, forced);
    if (nl) printf("linewb2: P's ack after W's submit: median %.3f ms, max %.3f ms\n", lat[nl / 2], lat[nl - 1]);
    printf("linewb2: line+0 in memory (CPU) showed n: before the ack %ld (median %.3f ms), right after the ack %ld, not even then %ld\n",
           mem_before_ack, nm ? mem[nm / 2] : -1.0, mem_after_ack, mem_never);
    printf("linewb2: memory first showed n: before the ack %ld, right after %ld, +1 ms %ld, +10 ms %ld, during the %.0f-ms hold "
           "(W still running) %ld, after W's fence %ld, after a full-ACQUIRE_MEM job %ld, not even then %ld\n", late[0], late[1],
           late[2], late[3], g_hold, late[7], late[4], late[5], late[6]);
    if (nh) {
        qsort(hold_t, (size_t)nh, sizeof *hold_t, cmpd);
        printf("linewb2: during the hold, memory showed n after the ack: median %.3f ms, min %.3f, max %.3f\n", hold_t[nh / 2],
               hold_t[0], hold_t[nh - 1]);
    }
    if (rc == 0 && timeouts) rc = 1;
    printf("linewb2: RESULT %s\n", rc == 0 ? "P saw every release by itself" : rc == 1 ? "TIMEOUTs: P did not see the release (a finding)" : rc == 2 ? "REFUSED" : "STUCK: stop (R55)");
    amdgpu_bo_list_destroy(list);
    amdgpu_cs_ctx_free(ctx);
    return rc;
}
