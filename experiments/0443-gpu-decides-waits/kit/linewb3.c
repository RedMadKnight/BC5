// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33.39: the mixed-path hazard of one 64-byte line (could CACHE_POLICY 3 on label releases become
// BC5's rule?). Word A = line+0, word B = line+0x20, the line mapped with the default MTYPE (NC on gfx10) unless --mtype.
// Per iteration n = 1..N, by --mode:
//   rel   W (GFX): B = n by RELEASE_MEM TC_L2 policy 0 (through GL2), A = n by RELEASE_MEM policy 3 (bypass), one job
//   wd    W (GFX): B = n by WRITE_DATA (DST_SEL memory, policy 0), A = n by RELEASE_MEM policy 3, one job
//   ring  X (compute index 0) writes B = n by WRITE_DATA policy 0 while W (GFX) releases A = n with policy 3: two rings,
//         submitted back to back with no order between them
//   cpu   the reverse: W releases A = n through GL2 (TC_L2 policy 0); after W's fence the CPU writes B = n (BC5's CPU
//         presets); a poller Q (compute index 0) waits for B == n
//   --order ba (default: the cached word first, so GL2 holds the line when the bypass write lands) or ab
// Then F (GFX): the title's full ACQUIRE_MEM (GL2 WB + INV), the forced write-back. Then the checks:
//   the CPU reads A and B: A < n is a STEP BACK in memory (a stale line written back over the bypass write); in cpu mode
//   B != n means the write-back DESTROYED the CPU's write; a cached word != n after F is "not written back".
//   rel/wd/ring: a poller Q waits for A == n (it must see it); cpu: Q waited for B == n before F (does it see the CPU?).
//   The CPU samples A from W's submit to F's fence; any decrease is counted.
// A poller not done 1 s after its submit is a POLLER TIMEOUT: a GFX rescue job writes the word (full ACQUIRE_MEM,
// WRITE_DATA policy 3, full ACQUIRE_MEM); a job not done 2 s after that is STUCK (exit 3, R55).
// Sources: README 33.38 and 33.39 (nvd.h RELEASE_MEM 354-390, WRITE_DATA 107-157, ACQUIRE_MEM 447-501).
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o linewb3 linewb3.c /usr/lib64/libdrm_amdgpu.so.1
// Run:   ./linewb3 --mode rel                    dry run: the IBs printed, nothing submitted
//        ./linewb3 --submit --mode rel --n 200
// Exit: 0 nothing seen; 1 a step back, a destroyed write, a decrease or a poller timeout (a FINDING); 2 refused; 3 STUCK.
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
    p[1] = (5u << 8) | (1u << 20) | ((pol & 3u) << 25); /* DST_SEL(5) memory, WR_CONFIRM, CACHE_POLICY */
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
/* the title's dw1 0x528 and dw2 0x40010000 (DATA_SEL 2, DST_SEL TC_L2), with CACHE_POLICY pol in dw1 bits 25-26 */
static uint32_t release64(uint32_t *p, uint64_t va, uint64_t v, uint32_t pol) {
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
static uint32_t acquire_full(uint32_t *p) { /* the title's ACQUIRE_MEM, GCR 0xc3e1 (README 30.1) */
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
/* 1 done, 0 not yet, -1 error */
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

static struct buf line, ack, ibb;
static uint32_t *ib;
static volatile uint64_t *L;
static volatile uint32_t *A;
static long decreases;
static uint64_t last_a;
/* waits for a job while sampling A from the CPU; 1 done, 0 not done after ms, -1 error */
static int wait_sampling(unsigned ip, uint64_t seq, double ms) {
    const double t = now_ms();
    for (;;) {
        const uint64_t v = L[0];
        if (v < last_a) {
            if (decreases < 10) printf("linewb3: A stepped back in memory %#" PRIx64 " -> %#" PRIx64 "\n", last_a, v);
            ++decreases;
        }
        last_a = v;
        const int d = done(ip, seq, 0);
        if (d) return d;
        if (now_ms() - t > ms) return 0;
    }
}
/* a GFX rescue job at slot offset o: full ACQUIRE_MEM, WRITE_DATA va = v policy 3, full ACQUIRE_MEM */
static int rescue(uint32_t o, uint64_t va, uint32_t v) {
    uint32_t k = acquire_full(ib + o);
    k += write_data(ib + o + k, va, v, 3);
    k = pad(ib + o, k + acquire_full(ib + o + k));
    __sync_synchronize();
    uint64_t s = 0;
    return submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * o, k, &s);
}

int main(int argc, char **argv) {
    const char *mt = "default", *mode = "rel", *order = "ba";
    int sub = 0, N = 200;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) sub = 1;
        else if (!strcmp(argv[i], "--mtype") && i + 1 < argc) mt = argv[++i];
        else if (!strcmp(argv[i], "--mode") && i + 1 < argc) mode = argv[++i];
        else if (!strcmp(argv[i], "--order") && i + 1 < argc) order = argv[++i];
        else if (!strcmp(argv[i], "--n") && i + 1 < argc) N = atoi(argv[++i]);
        else { fprintf(stderr, "usage: %s [--submit] [--mode rel|wd|ring|cpu] [--order ba|ab] [--mtype default|uc|nc|wc|cc|rw] [--n N]\n", argv[0]); return 2; }
    }
    uint64_t mtype;
    if (!strcmp(mt, "default")) mtype = AMDGPU_VM_MTYPE_DEFAULT;
    else if (!strcmp(mt, "uc")) mtype = AMDGPU_VM_MTYPE_UC;
    else if (!strcmp(mt, "nc")) mtype = AMDGPU_VM_MTYPE_NC;
    else if (!strcmp(mt, "wc")) mtype = AMDGPU_VM_MTYPE_WC;
    else if (!strcmp(mt, "cc")) mtype = AMDGPU_VM_MTYPE_CC;
    else if (!strcmp(mt, "rw")) mtype = AMDGPU_VM_MTYPE_RW;
    else { fprintf(stderr, "--mtype default|uc|nc|wc|cc|rw\n"); return 2; }
    const int m_rel = !strcmp(mode, "rel"), m_wd = !strcmp(mode, "wd"), m_ring = !strcmp(mode, "ring"), m_cpu = !strcmp(mode, "cpu");
    if (!(m_rel || m_wd || m_ring || m_cpu)) { fprintf(stderr, "--mode rel|wd|ring|cpu\n"); return 2; }
    const int ba = !strcmp(order, "ba");
    if (!ba && strcmp(order, "ab")) { fprintf(stderr, "--order ba|ab\n"); return 2; }
    if (N < 1 || N > 100000) { fprintf(stderr, "--n 1..100000\n"); return 2; }
    char pin[8] = {0};
    FILE *pf = fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
    if (pf) { if (!fgets(pin, sizeof pin, pf)) pin[0] = 0; fclose(pf); }
    pin[strcspn(pin, "\n")] = 0;
    printf("linewb3: mode %s, order %s, mtype %s, N %d, compute_pin %s\n", mode, order, mt, N, pf ? pin : "absent");
    if (sub && pin[0] != '1') { printf("linewb3: REFUSED: needs compute_pin=1\n"); return 2; }
    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("linewb3: REFUSED: device init\n"); return 2; }
    if (buf_make(dev, 4096, mtype, &line) || buf_make(dev, 4096, AMDGPU_VM_MTYPE_UC, &ack) || buf_make(dev, 65536, AMDGPU_VM_MTYPE_UC, &ibb)) {
        printf("linewb3: REFUSED: buffers\n");
        return 2;
    }
    L = (volatile uint64_t *)line.cpu; /* A = L[0], B = L[4] */
    A = (volatile uint32_t *)ack.cpu;
    ib = (uint32_t *)ibb.cpu;
    const uint64_t va_a = line.va, va_b = line.va + 0x20;
    enum { IB_X = 0, IB_W = 128, IB_Q = 256, IB_F = 384, IB_R = 512, SLOT = 1024, NSLOT = 16 }; /* UC IBs (README 33.33) */
    printf("linewb3: line %#" PRIx64 " (A +0, B +0x20), ack %#" PRIx64 " (UC), IBs %#" PRIx64 " (UC)\n", line.va, ack.va, ibb.va);
    amdgpu_bo_handle bos[3] = {line.bo, ack.bo, ibb.bo};
    if (sub && (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 3, bos, NULL, &list))) { printf("linewb3: REFUSED: context\n"); return 2; }
    long stepback = 0, destroyed = 0, notwb = 0, ptimeouts = 0, qblind = 0;
    int rc = 0, ran = 0;
    const double t0 = now_ms();
    for (int it = 1; it <= (sub ? N : 1) && rc < 2; ++it) {
        const uint32_t so = SLOT * (uint32_t)(it % NSLOT), n = (uint32_t)it;
        uint32_t nx = 0, nw = 0;
        /* W and X */
        if (m_rel || m_wd) {
            uint32_t *w = ib + so + IB_W;
            if (ba) {
                nw = m_rel ? release64(w, va_b, n, 0) : write_data(w, va_b, n, 0);
                nw += release64(w + nw, va_a, n, 3);
            } else {
                nw = release64(w, va_a, n, 3);
                nw += m_rel ? release64(w + nw, va_b, n, 0) : write_data(w + nw, va_b, n, 0);
            }
        } else if (m_ring) {
            nx = write_data(ib + so + IB_X, va_b, n, 0);
            nw = release64(ib + so + IB_W, va_a, n, 3);
        } else {
            nw = release64(ib + so + IB_W, va_a, n, 0);
        }
        nw = pad(ib + so + IB_W, nw);
        if (nx) nx = pad(ib + so + IB_X, nx);
        /* Q: the poller, then the ack */
        const uint64_t qva = m_cpu ? va_b : va_a;
        uint32_t nq = wait_eq(ib + so + IB_Q, qva, n);
        nq = pad(ib + so + IB_Q, nq + write_data(ib + so + IB_Q + nq, ack.va, n, 0));
        /* F: the forced write-back */
        const uint32_t nf = pad(ib + so + IB_F, acquire_full(ib + so + IB_F));
        if (!sub) {
            const char *nm[4] = {"X", "W", "Q", "F"};
            const uint32_t off[4] = {IB_X, IB_W, IB_Q, IB_F}, len[4] = {nx, nw, nq, nf};
            for (int j = 0; j < 4; ++j) {
                if (!len[j]) continue;
                printf("linewb3: %s (n = 1):", nm[j]);
                for (uint32_t k = 0; k < len[j]; ++k) printf(" %08x", ib[so + off[j] + k]);
                printf("\n");
            }
            printf("linewb3: dry run (no --submit): nothing submitted\n");
            return 0;
        }
        __sync_synchronize();
        uint64_t sx = 0, sw = 0, sq = 0, sf = 0;
        if (nx && submit(AMDGPU_HW_IP_COMPUTE, ibb.va + 4 * (so + IB_X), nx, &sx)) { printf("linewb3: submit X failed\n"); rc = 2; break; }
        if (submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * (so + IB_W), nw, &sw)) { printf("linewb3: submit W failed\n"); rc = 2; break; }
        if (wait_sampling(AMDGPU_HW_IP_GFX, sw, 2000.0) != 1 || (nx && done(AMDGPU_HW_IP_COMPUTE, sx, 2000000000ull) != 1)) {
            printf("linewb3: iteration %d: W or X not done in 2 s: STUCK\n", it);
            rc = 3;
            break;
        }
        if (m_cpu) {
            L[4] = n; /* the CPU preset of B */
            __sync_synchronize();
        }
        /* cpu mode: the poller before the write-back (does it see the CPU's write?); others: after it */
        int qfirst = m_cpu;
        for (int pass = 0; pass < 2; ++pass) {
            if (pass == (qfirst ? 0 : 1)) {
                if (submit(AMDGPU_HW_IP_COMPUTE, ibb.va + 4 * (so + IB_Q), nq, &sq)) { printf("linewb3: submit Q failed\n"); rc = 2; break; }
                int d = wait_sampling(AMDGPU_HW_IP_COMPUTE, sq, 1000.0);
                if (d == 0) {
                    if (ptimeouts < 10) printf("linewb3: iteration %d: POLLER TIMEOUT: Q did not see %s == %u in 1 s (memory: A %#" PRIx64 ", B %#" PRIx64 "): a GFX rescue job writes it\n",
                                               it, m_cpu ? "B" : "A", n, L[0], L[4]);
                    ++ptimeouts;
                    if (m_cpu) ++qblind;
                    if (rescue(so + IB_R, qva, n)) printf("linewb3: rescue submit failed\n");
                    d = done(AMDGPU_HW_IP_COMPUTE, sq, 2000000000ull);
                }
                if (d != 1) { printf("linewb3: iteration %d: Q not done after the rescue: STUCK\n", it); rc = 3; break; }
            } else {
                if (submit(AMDGPU_HW_IP_GFX, ibb.va + 4 * (so + IB_F), nf, &sf)) { printf("linewb3: submit F failed\n"); rc = 2; break; }
                if (wait_sampling(AMDGPU_HW_IP_GFX, sf, 2000.0) != 1) { printf("linewb3: iteration %d: F not done in 2 s: STUCK\n", it); rc = 3; break; }
                const uint64_t a = L[0], b = L[4];
                if (a < n) {
                    if (stepback < 10) printf("linewb3: iteration %d: after the write-back A = %#" PRIx64 " < %u: STEP BACK\n", it, a, n);
                    ++stepback;
                } else if (a != n && !m_cpu) ++notwb;
                if (m_cpu) {
                    if (b != n) {
                        if (destroyed < 10) printf("linewb3: iteration %d: after the write-back B = %#" PRIx64 ", the CPU wrote %u: DESTROYED\n", it, b, n);
                        ++destroyed;
                    }
                    if (a != n) ++notwb;
                } else if (b != n) ++notwb;
            }
        }
        if (rc) break;
        ran = it;
    }
    printf("linewb3: %d iterations in %.0f ms: %ld STEP BACKs of A after the write-back, %ld decreases of A seen by the CPU, "
           "%ld POLLER TIMEOUTs, %ld CPU writes of B DESTROYED, %ld polls blind to the CPU's B, %ld cached words not written back\n",
           ran, now_ms() - t0, stepback, decreases, ptimeouts, destroyed, qblind, notwb);
    if (rc == 0 && (stepback || decreases || ptimeouts || destroyed)) rc = 1;
    printf("linewb3: RESULT %s\n", rc == 0 ? "nothing seen" : rc == 1 ? "a FINDING (see the counts)" : rc == 2 ? "REFUSED" : "STUCK: stop (R55)");
    if (list) amdgpu_bo_list_destroy(list);
    if (ctx) amdgpu_cs_ctx_free(ctx);
    return rc;
}
