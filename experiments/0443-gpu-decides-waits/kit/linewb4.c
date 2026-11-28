// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33.42: does a bypass write under a cached line blind GPU pollers? (the top's stall of 11:53:50,
// priv107 with CACHE_POLICY 3 on every data-writing RELEASE_MEM: the title writes a "done" word with WRITE_DATA 0, policy
// 0 (through GL2), and later RELEASE_MEM 1; with the release bypassing GL2, the cached 0 stays and every poller reads it).
//   --mode same    per iteration n, word A = line+0:
//                    W (GFX): WRITE_DATA A = 0 (policy 0); RELEASE_MEM A = n (the title's, --relpol P); WAIT_REG_MEM
//                             A == n (W's own wait, as the title's dcb); WRITE_DATA ackW = n (UC)
//                    Q (compute index 0): WAIT_REG_MEM A == n; WRITE_DATA ackQ = n (UC)
//                  a side that has not acked 1 s after W's submit is BLIND (counted); then a rescue job on compute index
//                  1 writes A = n with policy 0 (through GL2, where the pollers read); not done 2 s later = STUCK
//   --mode remap   per iteration n (the 0x255 -> 0x254 family): the VA mapped with the default MTYPE; a GFX job writes
//                  A = 2n-1 (WRITE_DATA policy 0, into GL2); the VA is REPLACEd by the same BO with --remap-to (uc); a
//                  GFX job writes A = 2n through the new mapping; a poller Q waits A == 2n; a GFX job with the title's
//                  full ACQUIRE_MEM writes GL2 back; the CPU reads A: 2n-1 = STEP BACK (the line cached under the old
//                  mapping written back over the newer write); then REPLACE back to default for the next iteration
// Exit: 0 nothing seen; 1 BLIND pollers or STEP BACKs (a FINDING); 2 refused; 3 STUCK (stop, R55).
// Sources: README 33.38-33.42 (nvd.h RELEASE_MEM 354-390, WRITE_DATA 107-157, WAIT_REG_MEM 166-216, ACQUIRE_MEM
// 447-501; gmc_v10_0.c:488-503 MTYPE).
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o linewb4 linewb4.c /usr/lib64/libdrm_amdgpu.so.1
// Run:   ./linewb4 --mode same --relpol 3          dry run
//        ./linewb4 --submit --mode same --relpol 3 --mtype default --n 50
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
static uint32_t write_data(uint32_t *p, uint64_t va, uint32_t v, uint32_t pol) {
    p[0] = PKT3(0x37, 3);
    p[1] = (5u << 8) | (1u << 20) | ((pol & 3u) << 25); /* DST_SEL memory, WR_CONFIRM, CACHE_POLICY */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = v;
    return 5;
}
static uint32_t wait_eq(uint32_t *p, uint64_t va, uint32_t ref) {
    p[0] = PKT3(0x3C, 5);
    p[1] = 0x13u; /* the title's: equal, memory, ME, policy 0 */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x19u;
    return 7;
}
static uint32_t release64(uint32_t *p, uint64_t va, uint64_t v, uint32_t pol) { /* the title's 0x528 / 0x40010000 */
    p[0] = PKT3(0x49, 6);
    p[1] = 0x00000528u | ((pol & 3u) << 25);
    p[2] = 0x40010000u;
    p[3] = (uint32_t)va;
    p[4] = (uint32_t)(va >> 32);
    p[5] = (uint32_t)v;
    p[6] = (uint32_t)(v >> 32);
    p[7] = 0;
    return 8;
}
static uint32_t acquire_full(uint32_t *p) { /* the title's ACQUIRE_MEM, GCR 0xc3e1 */
    p[0] = PKT3(0x58, 6);
    p[1] = 0x86007fc0u;
    p[2] = 0xfffffffeu;
    p[3] = 0x000000ffu;
    p[4] = 0x00000001u;
    p[5] = 0x00000000u;
    p[6] = 0x00000019u;
    p[7] = 0x0000c3e1u;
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
static amdgpu_device_handle dev;
static uint64_t mt_of(const char *s) {
    if (!strcmp(s, "default")) return AMDGPU_VM_MTYPE_DEFAULT;
    if (!strcmp(s, "uc")) return AMDGPU_VM_MTYPE_UC;
    if (!strcmp(s, "cc")) return AMDGPU_VM_MTYPE_CC;
    if (!strcmp(s, "nc")) return AMDGPU_VM_MTYPE_NC;
    if (!strcmp(s, "wc")) return AMDGPU_VM_MTYPE_WC;
    return ~0ull;
}
#define RWX (AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE)
static int buf_make(uint64_t size, uint64_t mtype, struct buf *b) {
    struct amdgpu_bo_alloc_request req;
    memset(&req, 0, sizeof req);
    req.alloc_size = size;
    req.phys_alignment = 4096;
    req.preferred_heap = AMDGPU_GEM_DOMAIN_GTT;
    if (amdgpu_bo_alloc(dev, &req, &b->bo) || amdgpu_bo_cpu_map(b->bo, &b->cpu)) return -1;
    if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, size, 4096, 0, &b->va, &b->vah, 0)) return -1;
    if (amdgpu_bo_va_op_raw(dev, b->bo, 0, size, b->va, RWX | mtype, AMDGPU_VA_OP_MAP)) return -1;
    memset(b->cpu, 0, size);
    return 0;
}
static amdgpu_context_handle ctx;
static amdgpu_bo_list_handle list;
static int submit(unsigned ip, unsigned ring, uint64_t ib_va, uint32_t ndw, uint64_t *seq) {
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = ib_va;
    ib.size = ndw;
    req.ip_type = ip;
    req.ring = ring;
    req.resources = list;
    req.number_of_ibs = 1;
    req.ibs = &ib;
    const int r = amdgpu_cs_submit(ctx, 0, &req, 1);
    *seq = req.seq_no;
    return r;
}
static int done(unsigned ip, unsigned ring, uint64_t seq, uint64_t timeout_ns) {
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = ip;
    f.ring = ring;
    f.fence = seq;
    if (amdgpu_cs_query_fence_status(&f, timeout_ns, 0, &expired)) return -1;
    return expired != 0;
}

int main(int argc, char **argv) {
    const char *mt = "default", *mode = "same", *to = "uc";
    int sub = 0, N = 50;
    uint32_t relpol = 3;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) sub = 1;
        else if (!strcmp(argv[i], "--mtype") && i + 1 < argc) mt = argv[++i];
        else if (!strcmp(argv[i], "--mode") && i + 1 < argc) mode = argv[++i];
        else if (!strcmp(argv[i], "--relpol") && i + 1 < argc) relpol = (uint32_t)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--remap-to") && i + 1 < argc) to = argv[++i];
        else if (!strcmp(argv[i], "--n") && i + 1 < argc) N = atoi(argv[++i]);
        else { fprintf(stderr, "usage: %s [--submit] [--mode same|remap] [--mtype default|uc|cc|nc|wc] [--relpol 0-3] [--remap-to uc|cc|...] [--n N]\n", argv[0]); return 2; }
    }
    const int m_same = !strcmp(mode, "same"), m_remap = !strcmp(mode, "remap");
    const uint64_t mtype = mt_of(mt), mto = mt_of(to);
    if (!(m_same || m_remap) || mtype == ~0ull || mto == ~0ull || relpol > 3 || N < 1 || N > 10000) {
        fprintf(stderr, "bad arguments\n");
        return 2;
    }
    if (m_remap && strcmp(mt, "default")) { fprintf(stderr, "--mode remap starts from --mtype default\n"); return 2; }
    char pin[8] = {0}, nh[8] = {0};
    FILE *pf = fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
    if (pf) { if (!fgets(pin, sizeof pin, pf)) pin[0] = 0; fclose(pf); }
    pin[strcspn(pin, "\n")] = 0;
    FILE *hf = fopen("/sys/module/amdgpu/parameters/bc5_vm_nohole", "r");
    if (hf) { if (!fgets(nh, sizeof nh, hf)) nh[0] = 0; fclose(hf); }
    nh[strcspn(nh, "\n")] = 0;
    printf("linewb4: mode %s, mtype %s, relpol %u, remap-to %s, N %d, compute_pin %s, bc5_vm_nohole %s\n", mode, mt, relpol,
           m_remap ? to : "-", N, pf ? pin : "absent", hf ? nh : "absent");
    if (sub && pin[0] != '1') { printf("linewb4: REFUSED: needs compute_pin=1\n"); return 2; }
    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("linewb4: REFUSED: device init\n"); return 2; }
    struct buf line, ack, ibb;
    if (buf_make(4096, mtype, &line) || buf_make(4096, AMDGPU_VM_MTYPE_UC, &ack) || buf_make(65536, AMDGPU_VM_MTYPE_UC, &ibb)) {
        printf("linewb4: REFUSED: buffers\n");
        return 2;
    }
    volatile uint64_t *L = (volatile uint64_t *)line.cpu;
    volatile uint32_t *A = (volatile uint32_t *)ack.cpu; /* A[0] ackQ, A[16] ackW */
    uint32_t *ib = (uint32_t *)ibb.cpu;
    const uint64_t va = line.va;
    enum { IB_W = 0, IB_Q = 128, IB_R = 256, IB_W2 = 384, IB_F = 512, SLOT = 1024, NSLOT = 16 }; /* UC IBs (README 33.33) */
    printf("linewb4: line %#" PRIx64 " (A +0), acks %#" PRIx64 " (UC), IBs %#" PRIx64 " (UC)\n", line.va, ack.va, ibb.va);
    amdgpu_bo_handle bos[3] = {line.bo, ack.bo, ibb.bo};
    if (sub && (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 3, bos, NULL, &list))) { printf("linewb4: REFUSED: context\n"); return 2; }
    long blindW = 0, blindQ = 0, stepback = 0, remapfail = 0;
    int rc = 0, ran = 0;
    const double t0 = now_ms();
    for (int it = 1; it <= (sub ? N : 1) && rc < 2; ++it) {
        const uint32_t so = SLOT * (uint32_t)(it % NSLOT);
        if (m_same) {
            const uint32_t n = (uint32_t)it;
            uint32_t nw = write_data(ib + so + IB_W, va, 0, 0);
            nw += release64(ib + so + IB_W + nw, va, n, relpol);
            nw += wait_eq(ib + so + IB_W + nw, va, n);
            nw = pad(ib + so + IB_W, nw + write_data(ib + so + IB_W + nw, ack.va + 0x40, n, 0));
            uint32_t nq = wait_eq(ib + so + IB_Q, va, n);
            nq = pad(ib + so + IB_Q, nq + write_data(ib + so + IB_Q + nq, ack.va, n, 0));
            const uint32_t nr = pad(ib + so + IB_R, write_data(ib + so + IB_R, va, n, 0)); /* rescue: through GL2 */
            if (!sub) {
                printf("linewb4: W (n = 1):");
                for (uint32_t k = 0; k < nw; ++k) printf(" %08x", ib[so + IB_W + k]);
                printf("\nlinewb4: Q (n = 1):");
                for (uint32_t k = 0; k < nq; ++k) printf(" %08x", ib[so + IB_Q + k]);
                printf("\nlinewb4: rescue (compute index 1):");
                for (uint32_t k = 0; k < nr; ++k) printf(" %08x", ib[so + IB_R + k]);
                printf("\nlinewb4: dry run (no --submit): nothing submitted\n");
                return 0;
            }
            __sync_synchronize();
            uint64_t sq = 0, sw = 0, sr = 0;
            if (submit(AMDGPU_HW_IP_COMPUTE, 0, ibb.va + 4 * (so + IB_Q), nq, &sq)) { printf("linewb4: submit Q failed\n"); rc = 2; break; }
            const double ts = now_ms();
            if (submit(AMDGPU_HW_IP_GFX, 0, ibb.va + 4 * (so + IB_W), nw, &sw)) { printf("linewb4: submit W failed\n"); rc = 2; break; }
            while ((A[0] != n || A[16] != n) && now_ms() - ts < 1000.0) {}
            const int bw = A[16] != n, bq = A[0] != n;
            if (bw || bq) {
                if (blindW + blindQ < 10)
                    printf("linewb4: iteration %d: BLIND after 1 s: W's own wait %s, compute poller %s (memory A %#" PRIx64 "): rescue on compute index 1\n",
                           it, bw ? "BLIND" : "passed", bq ? "BLIND" : "passed", L[0]);
                blindW += bw;
                blindQ += bq;
                if (submit(AMDGPU_HW_IP_COMPUTE, 1, ibb.va + 4 * (so + IB_R), nr, &sr)) printf("linewb4: rescue submit failed\n");
            }
            if (done(AMDGPU_HW_IP_GFX, 0, sw, 2000000000ull) != 1 || done(AMDGPU_HW_IP_COMPUTE, 0, sq, 2000000000ull) != 1) {
                printf("linewb4: iteration %d: W or Q not done 2 s after the rescue: STUCK\n", it);
                rc = 3;
                break;
            }
            if (blindW + blindQ >= 5) { ran = it; printf("linewb4: 5 BLIND sides: the arm is decided, stopping early\n"); break; }
        } else {
            const uint32_t v1 = 2u * (uint32_t)it - 1u, v2 = 2u * (uint32_t)it;
            const uint32_t n1 = pad(ib + so + IB_W, write_data(ib + so + IB_W, va, v1, 0));
            const uint32_t n2 = pad(ib + so + IB_W2, write_data(ib + so + IB_W2, va, v2, 0));
            uint32_t nq = wait_eq(ib + so + IB_Q, va, v2);
            nq = pad(ib + so + IB_Q, nq + write_data(ib + so + IB_Q + nq, ack.va, v2, 0));
            const uint32_t nf = pad(ib + so + IB_F, acquire_full(ib + so + IB_F));
            const uint32_t nr = pad(ib + so + IB_R, write_data(ib + so + IB_R, va, v2, 0));
            if (!sub) {
                printf("linewb4: W1 default (n = 1):");
                for (uint32_t k = 0; k < n1; ++k) printf(" %08x", ib[so + IB_W + k]);
                printf("\nlinewb4: then REPLACE to %s; W2:", to);
                for (uint32_t k = 0; k < n2; ++k) printf(" %08x", ib[so + IB_W2 + k]);
                printf("\nlinewb4: Q:");
                for (uint32_t k = 0; k < nq; ++k) printf(" %08x", ib[so + IB_Q + k]);
                printf("\nlinewb4: F:");
                for (uint32_t k = 0; k < nf; ++k) printf(" %08x", ib[so + IB_F + k]);
                printf("\nlinewb4: dry run (no --submit): nothing submitted\n");
                return 0;
            }
            __sync_synchronize();
            uint64_t s1 = 0, s2 = 0, sq = 0, sf = 0, sr = 0;
            if (submit(AMDGPU_HW_IP_GFX, 0, ibb.va + 4 * (so + IB_W), n1, &s1) || done(AMDGPU_HW_IP_GFX, 0, s1, 2000000000ull) != 1) { printf("linewb4: W1 failed/not done: STUCK\n"); rc = 3; break; }
            if (amdgpu_bo_va_op_raw(dev, line.bo, 0, 4096, va, RWX | mto, AMDGPU_VA_OP_REPLACE)) { ++remapfail; printf("linewb4: REPLACE to %s failed\n", to); rc = 2; break; }
            if (submit(AMDGPU_HW_IP_GFX, 0, ibb.va + 4 * (so + IB_W2), n2, &s2) || done(AMDGPU_HW_IP_GFX, 0, s2, 2000000000ull) != 1) { printf("linewb4: W2 failed/not done: STUCK\n"); rc = 3; break; }
            if (submit(AMDGPU_HW_IP_COMPUTE, 0, ibb.va + 4 * (so + IB_Q), nq, &sq)) { printf("linewb4: submit Q failed\n"); rc = 2; break; }
            const double ts = now_ms();
            while (A[0] != v2 && now_ms() - ts < 1000.0) {}
            if (A[0] != v2) {
                if (blindQ < 10) printf("linewb4: iteration %d: BLIND: the poller did not see %u through the %s mapping in 1 s (memory A %#" PRIx64 "): rescue\n", it, v2, to, L[0]);
                ++blindQ;
                if (submit(AMDGPU_HW_IP_COMPUTE, 1, ibb.va + 4 * (so + IB_R), nr, &sr)) printf("linewb4: rescue submit failed\n");
            }
            if (done(AMDGPU_HW_IP_COMPUTE, 0, sq, 2000000000ull) != 1) { printf("linewb4: iteration %d: Q not done: STUCK\n", it); rc = 3; break; }
            if (submit(AMDGPU_HW_IP_GFX, 0, ibb.va + 4 * (so + IB_F), nf, &sf) || done(AMDGPU_HW_IP_GFX, 0, sf, 2000000000ull) != 1) { printf("linewb4: F failed/not done: STUCK\n"); rc = 3; break; }
            const uint64_t a = L[0];
            if (a < v2) {
                if (stepback < 10) printf("linewb4: iteration %d: after the write-back A = %#" PRIx64 " < %u: STEP BACK\n", it, a, v2);
                ++stepback;
            }
            if (amdgpu_bo_va_op_raw(dev, line.bo, 0, 4096, va, RWX | AMDGPU_VM_MTYPE_DEFAULT, AMDGPU_VA_OP_REPLACE)) { ++remapfail; printf("linewb4: REPLACE back failed\n"); rc = 2; break; }
        }
        ran = it;
    }
    printf("linewb4: %d iterations in %.0f ms: %ld W own waits BLIND, %ld compute pollers BLIND, %ld STEP BACKs, %ld REPLACE failures\n",
           ran, now_ms() - t0, blindW, blindQ, stepback, remapfail);
    if (rc == 0 && (blindW || blindQ || stepback)) rc = 1;
    printf("linewb4: RESULT %s\n", rc == 0 ? "nothing seen" : rc == 1 ? "a FINDING (see the counts)" : rc == 2 ? "REFUSED" : "STUCK: stop (R55)");
    if (list) amdgpu_bo_list_destroy(list);
    if (ctx) amdgpu_cs_ctx_free(ctx);
    return rc;
}
