// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33.29: the label mechanism of stall 1, title-free (exp 0439's specification, via the top).
// Reading under test: a RELEASE_MEM through TC_L2 writes two labels in one 64-byte line, while stores of a UC page
// bypass GL2; a stale line written back whole makes the first label step BACK.
//   per iteration n = 1..N:
//     P (compute index 0, pinned ring): WAIT_REG_MEM until line+0 == n (low dword), then WRITE_DATA ack = n
//     W (GFX ring): RELEASE_MEM (BOTTOM_OF_PIPE_TS, DST_SEL TC_L2, DATA_SEL 64-bit) n to line+0, the same with 0 to
//        line+0x20, then ACQUIRE_MEM (default: the title's full-range GCR 0x0000c3e1, GL2_WB among it; --gcr G)
//     CPU: samples line+0 (64-bit) from W's submit until ack == n; any sample lower than the last one = a DECREASE
//   --mtype default|uc|nc|cc  the line buffer's mapping (two arms: run once with default, once with uc)
// Expected by the reading: decreases only with uc.
// Safety (pinwait's rule): if P is not done 1 s after W, the CPU writes n into line+0 and waits 2 s more; a job not
// done then is STUCK (exit 3, R55). With a cached mapping a CPU write may not reach a polling queue (README 19): the
// ack label is UC, and P's wait is on line+0, so a cached arm that loses its release is reported, not hidden.
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o linewb linewb.c /usr/lib64/libdrm_amdgpu.so.1
// Run:   ./linewb --mtype uc            dry run: buffers, the IBs printed, nothing submitted
//        ./linewb --submit --mtype default --n 2000 ; ./linewb --submit --mtype uc --n 2000
// Exit: 0 no decrease; 1 decreases seen (a FINDING, not a stop); 2 refused; 3 STUCK (stop, R55).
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
static uint32_t wait_eq(uint32_t *p, uint64_t va, uint32_t ref) {
    p[0] = PKT3(0x3C, 5);
    p[1] = 0x13u; /* FUNCTION 3 equal, MEM_SPACE memory, ENGINE ME: the title's control (README 30.1) */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x19u; /* the title's poll interval */
    return 7;
}
static uint32_t release64(uint32_t *p, uint64_t va, uint64_t v) {
    p[0] = PKT3(0x49, 6);
    p[1] = 0x00000528u; /* EVENT BOTTOM_OF_PIPE_TS, EVENT_INDEX 5: the title's dword 1 (README 30.1) */
    p[2] = 0x40010000u; /* DATA_SEL 2 (64-bit), DST_SEL 1 (TC_L2): the title's dword 2 */
    p[3] = (uint32_t)va;
    p[4] = (uint32_t)(va >> 32);
    p[5] = (uint32_t)v;
    p[6] = (uint32_t)(v >> 32);
    p[7] = 0;
    return 8;
}
static uint32_t g_gcr = 0x0000c3e1u;
static uint32_t acquire(uint32_t *p) { /* the title's ACQUIRE_MEM (README 30.1), GCR_CNTL from --gcr */
    p[0] = PKT3(0x58, 6);
    p[1] = 0x86007fc0u;
    p[2] = 0xfffffffeu;
    p[3] = 0x000000ffu;
    p[4] = 0x00000001u;
    p[5] = 0x00000000u;
    p[6] = 0x00000019u;
    p[7] = g_gcr;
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

int main(int argc, char **argv) {
    const char *mt = "default";
    int sub = 0, N = 2000;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) sub = 1;
        else if (!strcmp(argv[i], "--mtype") && i + 1 < argc) mt = argv[++i];
        else if (!strcmp(argv[i], "--n") && i + 1 < argc) N = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--gcr") && i + 1 < argc) g_gcr = (uint32_t)strtoul(argv[++i], NULL, 16);
        else { fprintf(stderr, "usage: %s [--submit] [--mtype default|uc|nc|cc] [--n N] [--gcr HEX]\n", argv[0]); return 2; }
    }
    uint64_t mtype = AMDGPU_VM_MTYPE_DEFAULT;
    if (!strcmp(mt, "uc")) mtype = AMDGPU_VM_MTYPE_UC;
    else if (!strcmp(mt, "nc")) mtype = AMDGPU_VM_MTYPE_NC;
    else if (!strcmp(mt, "cc")) mtype = AMDGPU_VM_MTYPE_CC;
    else if (strcmp(mt, "default")) { fprintf(stderr, "--mtype default|uc|nc|cc\n"); return 2; }
    if (N < 1 || N > 1000000) { fprintf(stderr, "--n 1..1000000\n"); return 2; }
    char pin[8] = {0};
    FILE *pf = fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
    if (pf) { if (!fgets(pin, sizeof pin, pf)) pin[0] = 0; fclose(pf); }
    pin[strcspn(pin, "\n")] = 0;
    printf("linewb: line mtype %s, N %d, GCR 0x%08x, compute_pin %s\n", mt, N, g_gcr, pf ? pin : "absent");
    if (sub && pin[0] != '1') { printf("linewb: REFUSED: needs compute_pin=1 (P on a pinned ring)\n"); return 2; }
    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("linewb: REFUSED: device init\n"); return 2; }
    struct buf line, ack, ibb;
    if (buf_make(dev, 4096, mtype, &line) || buf_make(dev, 4096, AMDGPU_VM_MTYPE_UC, &ack) || buf_make(dev, 65536, AMDGPU_VM_MTYPE_UC, &ibb)) {
        printf("linewb: REFUSED: buffers\n");
        return 2;
    }
    volatile uint64_t *L = (volatile uint64_t *)line.cpu; /* line+0 = L[0], line+0x20 = L[4] */
    volatile uint32_t *A = (volatile uint32_t *)ack.cpu;
    uint32_t *ib = (uint32_t *)ibb.cpu;
    /* README 33.33: the IBs are UC and rotate over 16 slots of 1024 dwords: an IB rewritten in place on a cached
       mapping can be fetched by the CP through a stale GL2 line (exp 0016), which is what the first build showed:
       every second iteration ran the previous one's P (it passed at once on the old n and acked the old n) */
    enum { IB_P = 0, IB_W = 256, SLOT = 1024, NSLOT = 16 };
    printf("linewb: line %#" PRIx64 " (labels at +0 and +0x20), ack %#" PRIx64 " (UC), IBs %#" PRIx64 "\n", line.va, ack.va, ibb.va);
    if (!sub) {
        uint32_t n = wait_eq(ib + IB_P, line.va, 1);
        n += write_data(ib + IB_P + n, ack.va, 1);
        uint32_t m = release64(ib + IB_W, line.va, 1);
        m += release64(ib + IB_W + m, line.va + 0x20, 0);
        m += acquire(ib + IB_W + m);
        printf("linewb: P (n = 1):");
        for (uint32_t k = 0; k < n; ++k) printf(" %08x", ib[IB_P + k]);
        printf("\nlinewb: W (n = 1):");
        for (uint32_t k = 0; k < m; ++k) printf(" %08x", ib[IB_W + k]);
        printf("\nlinewb: dry run (no --submit): nothing submitted\n");
        return 0;
    }
    amdgpu_bo_handle bos[3] = {line.bo, ack.bo, ibb.bo};
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 3, bos, NULL, &list)) { printf("linewb: REFUSED: context\n"); return 2; }
    long decreases = 0, releases = 0, samples = 0;
    int rc = 0;
    const double t0 = now_ms();
    for (int it = 1; it <= N && rc != 3; ++it) {
        const uint32_t so = SLOT * (uint32_t)(it % NSLOT), ip = so + IB_P, iw = so + IB_W;
        uint32_t n = wait_eq(ib + ip, line.va, (uint32_t)it);
        n = pad(ib + ip, n + write_data(ib + ip + n, ack.va, (uint32_t)it));
        uint32_t m = release64(ib + iw, line.va, (uint64_t)it);
        m += release64(ib + iw + m, line.va + 0x20, 0);
        m = pad(ib + iw, m + acquire(ib + iw + m));
        __sync_synchronize();
        uint64_t sp = 0, sw = 0;
        if (submit(AMDGPU_HW_IP_COMPUTE, ibb.va + 4 * ip, n, &sp)) { printf("linewb: submit P failed at %d\n", it); rc = 2; break; }
        if (submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * iw, m, &sw)) {
            printf("linewb: submit W failed at %d: the CPU releases P\n", it);
            L[0] = (uint64_t)it;
            rc = 2;
        }
        uint64_t last = L[0];
        const double ts = now_ms();
        while (A[0] != (uint32_t)it && now_ms() - ts < 1000.0) {
            const uint64_t v = L[0];
            ++samples;
            if (v < last) {
                if (decreases < 10) printf("linewb: iteration %d: line+0 stepped back %#" PRIx64 " -> %#" PRIx64 "\n", it, last, v);
                ++decreases;
            }
            last = v;
        }
        if (A[0] != (uint32_t)it) {
            printf("linewb: iteration %d: P not done 1 s after W (ack %u, line+0 %#" PRIx64 "): the CPU writes n into line+0\n", it, A[0], L[0]);
            L[0] = (uint64_t)it;
            __sync_synchronize();
            ++releases;
        }
        if (done(AMDGPU_HW_IP_COMPUTE, sp, 2000000000ull) != 1 || (sw && done(AMDGPU_HW_IP_GFX, sw, 2000000000ull) != 1)) {
            printf("linewb: iteration %d: a job not done after the release: STUCK\n", it);
            rc = 3;
        }
    }
    printf("linewb: %d iterations in %.0f ms, %ld CPU samples, %ld decreases of line+0, %ld CPU releases (mtype %s)\n", N,
           now_ms() - t0, samples, decreases, releases, mt);
    if (rc == 0 && decreases) rc = 1;
    printf("linewb: RESULT %s\n", rc == 0 ? "no decrease" : rc == 1 ? "DECREASES seen (a finding)" : rc == 2 ? "REFUSED" : "STUCK: stop (R55)");
    amdgpu_bo_list_destroy(list);
    amdgpu_cs_ctx_free(ctx);
    return rc;
}
