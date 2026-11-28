// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 17: the title-free test of N pinned compute rings (patch 0001 compute_pin=1, and with
// patch 0003 num_kcq up to 32). pinwait.c's packets and safety, over every ring.
//
// The module gives R = popcount(available_rings) - 1 normal-priority rings (7 with 8 rings, 31 with 32);
// index i names the normal ring (i % R) + 1, i.e. comp_1.p.q with ring k = q * 4 + p (gfx_v10_0_sw_init's
// order, "horizontally across pipes"; ring 0 = comp_1.0.0 is the high-priority one).
//
//   --mode map    one WRITE_DATA job on each index 0 .. R-1, each to its own dword. With the fence counters read
//                 before and after (amdgpu_fence_info, root, the top session) every compute ring 1 .. R must have
//                 advanced exactly once, ring 0 not at all: that proves the doorbell map.
//   --mode wait   W waiters (default 5, the third title's most at once) on indices K .. K+W-1 (mod R; --waiter-base K,
//                 default 0), each in WAIT_REG_MEM on its own label. While they wait, every index but the waiters' and
//                 the writer's runs one WRITE_DATA (it must finish within 500 ms); then the writer, index (K+W) mod R,
//                 writes every label, and every waiter must finish within 500 ms.
//   Submission: with more than 8 compute rings (or --raw) the kernel's ioctls directly, since libdrm 2.4.134 refuses a
//                 ring index above 7 (README 27); otherwise libdrm's amdgpu_cs_submit as before.
//   --mode soak   --jobs J (default 3000) short WRITE_DATA jobs, round robin over all R indices, each writing its
//                 job number to its index's dword; every 128 jobs the oldest is waited for; at the end every dword
//                 must hold its last job number.
//
// Safety as pinwait.c: no wait outlives the test. If a runner or a waiter is late, the CPU writes every label
// itself, and each job is then waited for at most 3 s: under the box's lockup_timeout of 10 s.
// Packets: only WRITE_DATA (DST_SEL 5 memory, WR_CONFIRM) and WAIT_REG_MEM (memory, equal), as pinwait.c.
//
// Build (on the box, as the user, the same headers as pinwait, README 12):
//   gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o pinwaitn pinwaitn.c /usr/lib64/libdrm_amdgpu.so.1
// Run:  ./pinwaitn --mode map              prints the plan only (no GPU access beyond opening the device)
//       ./pinwaitn --submit --mode map | wait [--waiters W] | soak [--jobs J]
// It refuses unless /sys/module/amdgpu/parameters/compute_pin reads 1 and at least 2 compute rings are available.
// Exit: 0 PASS, 1 FAIL (a wrong value, or a runner/waiter late but released by the CPU), 2 refused,
//       3 STUCK (a job did not finish even after the CPU release: stop, R55, no further GPU run on this boot).
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>

#define PKT3(op, n) ((3u << 30) | (((op) & 0xffu) << 8) | (((n) & 0x3fffu) << 16)) /* nvd.h:48-50 */
#define OP_WRITE_DATA 0x37u
#define OP_WAIT_REG_MEM 0x3Cu
#define MAXR 32
#define IBDW 64 /* dwords per IB slot */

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

/* README 25/27: libdrm 2.4.134's amdgpu_cs_submit_one and amdgpu_cs_query_fence_status refuse a ring index above 7
   before any ioctl (objdump of /usr/lib64/libdrm_amdgpu.so.1: "cmp $0x7 ... ja" on the ring field). With more than
   8 compute rings the test therefore submits and waits with the kernel's own ioctls (amdgpu_drm.h: DRM_AMDGPU_CTX,
   DRM_AMDGPU_BO_LIST, DRM_AMDGPU_CS with one AMDGPU_CHUNK_ID_IB chunk, DRM_AMDGPU_WAIT_CS), whose ring bound is
   the kernel's amdgpu_ctx_num_entities (32 with patch 0003). */
static int raw_mode, dfd = -1;
static uint32_t raw_ctx, raw_list;
static int xioctl(int fd, unsigned long req, void *arg) {
    int r;
    do r = ioctl(fd, req, arg); while (r == -1 && (errno == EINTR || errno == EAGAIN));
    return r == -1 ? -errno : 0;
}
static int raw_setup(amdgpu_bo_handle *bos, int n) {
    union drm_amdgpu_ctx c;
    memset(&c, 0, sizeof c);
    c.in.op = AMDGPU_CTX_OP_ALLOC_CTX;
    int r = xioctl(dfd, DRM_IOCTL_AMDGPU_CTX, &c);
    if (r) return r;
    raw_ctx = c.out.alloc.ctx_id;
    struct drm_amdgpu_bo_list_entry e[4];
    for (int i = 0; i < n; ++i) {
        uint32_t h = 0;
        if (amdgpu_bo_export(bos[i], amdgpu_bo_handle_type_kms, &h)) return -EINVAL;
        e[i].bo_handle = h;
        e[i].bo_priority = 0;
    }
    union drm_amdgpu_bo_list l;
    memset(&l, 0, sizeof l);
    l.in.operation = AMDGPU_BO_LIST_OP_CREATE;
    l.in.bo_number = (uint32_t)n;
    l.in.bo_info_size = sizeof e[0];
    l.in.bo_info_ptr = (uint64_t)(uintptr_t)e;
    r = xioctl(dfd, DRM_IOCTL_AMDGPU_BO_LIST, &l);
    if (r) return r;
    raw_list = l.out.list_handle;
    return 0;
}

static int submit(uint32_t ring, uint64_t ib_va, uint32_t ndw, uint64_t *seq) {
    if (raw_mode) {
        struct drm_amdgpu_cs_chunk_ib ibc;
        struct drm_amdgpu_cs_chunk ch;
        uint64_t chp;
        union drm_amdgpu_cs cs;
        memset(&ibc, 0, sizeof ibc);
        memset(&ch, 0, sizeof ch);
        memset(&cs, 0, sizeof cs);
        ibc.ip_type = AMDGPU_HW_IP_COMPUTE;
        ibc.ring = ring;
        ibc.va_start = ib_va;
        ibc.ib_bytes = ndw * 4;
        ch.chunk_id = AMDGPU_CHUNK_ID_IB;
        ch.length_dw = sizeof ibc / 4;
        ch.chunk_data = (uint64_t)(uintptr_t)&ibc;
        chp = (uint64_t)(uintptr_t)&ch;
        cs.in.ctx_id = raw_ctx;
        cs.in.bo_list_handle = raw_list;
        cs.in.num_chunks = 1;
        cs.in.chunks = (uint64_t)(uintptr_t)&chp;
        const int r = xioctl(dfd, DRM_IOCTL_AMDGPU_CS, &cs);
        *seq = r ? 0 : cs.out.handle;
        return r;
    }
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = ib_va;
    ib.size = ndw;
    req.ip_type = AMDGPU_HW_IP_COMPUTE;
    req.ring = ring;
    req.resources = list;
    req.number_of_ibs = 1;
    req.ibs = &ib;
    int r = amdgpu_cs_submit(ctx, 0, &req, 1);
    *seq = req.seq_no;
    return r;
}

static int done(uint32_t ring, uint64_t seq, uint64_t timeout_ns) {
    if (raw_mode) {
        union drm_amdgpu_wait_cs w;
        memset(&w, 0, sizeof w);
        w.in.handle = seq;
        w.in.ip_type = AMDGPU_HW_IP_COMPUTE;
        w.in.ring = ring;
        w.in.ctx_id = raw_ctx;
        if (timeout_ns) { /* the kernel takes an absolute CLOCK_MONOTONIC time (as libdrm's amdgpu_cs_calculate_timeout) */
            struct timespec t;
            clock_gettime(CLOCK_MONOTONIC, &t);
            w.in.timeout = (uint64_t)t.tv_sec * 1000000000ull + (uint64_t)t.tv_nsec + timeout_ns;
        }
        if (xioctl(dfd, DRM_IOCTL_AMDGPU_WAIT_CS, &w)) return -1;
        return w.out.status == 0; /* status 1 = still busy at the timeout (amdgpu_cs_wait_ioctl) */
    }
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = AMDGPU_HW_IP_COMPUTE;
    f.ring = ring;
    f.fence = seq;
    if (amdgpu_cs_query_fence_status(&f, timeout_ns, 0, &expired)) return -1;
    return expired != 0;
}

static int R; /* normal-priority rings */
static void ring_name(uint32_t idx, char *s, size_t n) {
    const unsigned k = idx % R + 1;
    snprintf(s, n, "comp_1.%u.%u", k % 4, k / 4);
}

/* Labels: dword i of the label BO; the IBs: slot s at IBDW * s dwords. */
int main(int argc, char **argv) {
    const char *mode = "map";
    int sub = 0, W = 5, J = 3000, K = 0, force_raw = 0;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) sub = 1;
        else if (!strcmp(argv[i], "--mode") && i + 1 < argc) mode = argv[++i];
        else if (!strcmp(argv[i], "--waiters") && i + 1 < argc) W = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--waiter-base") && i + 1 < argc) K = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--jobs") && i + 1 < argc) J = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--raw")) force_raw = 1;
        else { fprintf(stderr, "usage: %s [--submit] [--mode map|wait|soak] [--waiters W] [--waiter-base K] [--jobs J] [--raw]\n", argv[0]); return 2; }
    }
    const int m_map = !strcmp(mode, "map"), m_wait = !strcmp(mode, "wait"), m_soak = !strcmp(mode, "soak");
    if (!m_map && !m_wait && !m_soak) { fprintf(stderr, "--mode is map, wait or soak\n"); return 2; }

    char pin[8] = {0}, kcq[16] = {0};
    FILE *pf = fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
    if (pf) { if (!fgets(pin, sizeof pin, pf)) pin[0] = 0; fclose(pf); }
    FILE *kf = fopen("/sys/module/amdgpu/parameters/num_kcq", "r");
    if (kf) { if (!fgets(kcq, sizeof kcq, kf)) kcq[0] = 0; fclose(kf); }
    kcq[strcspn(kcq, "\n")] = 0;
    printf("pinwaitn: mode %s, compute_pin %s, num_kcq %s\n", mode, pf ? (pin[0] == '1' ? "1" : "0") : "absent",
           kf ? kcq : "absent");
    if (pin[0] != '1') { printf("pinwaitn: REFUSED: needs compute_pin=1\n"); return 2; }

    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    dfd = fd;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("pinwaitn: REFUSED: device init\n"); return 2; }
    struct drm_amdgpu_info_hw_ip hw;
    memset(&hw, 0, sizeof hw);
    if (amdgpu_query_hw_ip_info(dev, AMDGPU_HW_IP_COMPUTE, 0, &hw)) { printf("pinwaitn: REFUSED: hw ip info\n"); return 2; }
    const int nav = __builtin_popcount(hw.available_rings);
    R = nav - 1;
    printf("pinwaitn: compute available_rings 0x%08x: %d rings, %d normal-priority indices\n", hw.available_rings, nav, R);
    if (R < 2 || R > MAXR - 1) { printf("pinwaitn: REFUSED: %d normal rings\n", R); return 2; }
    const int wmax = R - 2 < 12 ? R - 2 : 12; /* the writer IB holds 5 dwords per label in IBDW */
    if (m_wait && (W < 1 || W > wmax)) { printf("pinwaitn: REFUSED: --waiters %d, at most %d with %d rings\n", W, wmax, R); return 2; }
    if (m_wait && (K < 0 || K >= R)) { printf("pinwaitn: REFUSED: --waiter-base %d, 0..%d\n", K, R - 1); return 2; }
    raw_mode = force_raw || nav > 8;
    printf("pinwaitn: submit path: %s\n", raw_mode ? "raw ioctls DRM_AMDGPU_CS / DRM_AMDGPU_WAIT_CS (libdrm refuses rings above 7)"
                                                   : "libdrm amdgpu_cs_submit / amdgpu_cs_query_fence_status");
    if (m_soak && (J < R || J > 1000000)) { printf("pinwaitn: REFUSED: --jobs %d\n", J); return 2; }

    struct buf lab, ibb;
    if (buf_make(dev, 4096, &lab) || buf_make(dev, 4096 * 16, &ibb)) { printf("pinwaitn: REFUSED: buffers\n"); return 2; }
    volatile uint32_t *L = (volatile uint32_t *)lab.cpu;
    uint32_t *ib = (uint32_t *)ibb.cpu;
    char nm[24];
    /* Label layout: [0, 32) map/soak value of index i; [32, 64) waiter labels; [64, 96) waiter done marks;
       [96, 128) runner done marks. */
    enum { LV = 0, LW = 32, LD = 64, LR = 96 };

    if (m_map) {
        for (int i = 0; i < R; ++i) {
            write_data(ib + IBDW * i, lab.va + 4 * (LV + i), 0x1000u + i);
            ring_name(i, nm, sizeof nm);
            printf("  index %2d -> %s\n", i, nm);
        }
    } else if (m_wait) {
        /* waiter w on index (K + w) % R, the writer on (K + W) % R, every other index a runner */
        for (int w = 0; w < W; ++w) {
            const int x = (K + w) % R;
            uint32_t n = wait_eq(ib + IBDW * x, lab.va + 4 * (LW + w), 1);
            write_data(ib + IBDW * x + n, lab.va + 4 * (LD + w), 1);
            ring_name(x, nm, sizeof nm);
            printf("  waiter %d on index %2d -> %s (pipe %c)\n", w, x, nm, nm[7]);
        }
        const int wr = (K + W) % R;
        for (int r = 0; r < R; ++r) {
            if (r == wr || (r - K + R) % R < W) continue;
            write_data(ib + IBDW * r, lab.va + 4 * (LR + r), 1);
            ring_name(r, nm, sizeof nm);
            printf("  runner index %2d -> %s\n", r, nm);
        }
        uint32_t n = 0;
        for (int w = 0; w < W; ++w) n += write_data(ib + IBDW * wr + n, lab.va + 4 * (LW + w), 1);
        ring_name(wr, nm, sizeof nm);
        printf("  writer index %2d -> %s (%u dwords)\n", wr, nm, n);
    } else {
        printf("  soak: %d jobs over %d indices; job k on index k %% %d writes k to dword (k %% %d)\n", J, R, R, R);
    }
    if (!sub) { printf("pinwaitn: dry run (no --submit): nothing submitted\n"); return 0; }

    amdgpu_bo_handle bos[2] = {lab.bo, ibb.bo};
    if (raw_mode) {
        const int e = raw_setup(bos, 2);
        if (e) { printf("pinwaitn: REFUSED: raw context/BO list: %d (%s)\n", e, strerror(-e)); return 2; }
    } else if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 2, bos, NULL, &list)) { printf("pinwaitn: REFUSED: context\n"); return 2; }
    __sync_synchronize();
    const double t0 = now_ms();
    int rc = 0;
    uint64_t seq[MAXR];

    if (m_map) {
        /* a refused submit is exit 2 (refused), not 3: nothing is stuck; the jobs already submitted are still checked */
        int nsub = R;
        for (int i = 0; i < R; ++i) {
            const int e = submit(i, ibb.va + 4 * IBDW * i, 5, &seq[i]);
            if (e) {
                printf("pinwaitn: submit on index %d failed: %d (%s)\n", i, e, strerror(e < 0 ? -e : e));
                rc = 2;
                nsub = i;
                break;
            }
        }
        for (int i = 0; i < nsub && rc != 3; ++i) {
            int d = done(i, seq[i], 3000000000ull);
            ring_name(i, nm, sizeof nm);
            if (d != 1) { printf("pinwaitn: index %d (%s) not done in 3 s\n", i, nm); rc = 3; }
            else if (L[LV + i] != 0x1000u + i) { printf("pinwaitn: index %d (%s) wrote 0x%x\n", i, nm, L[LV + i]); rc = 1; }
        }
        printf("pinwaitn: map: %d jobs in %.1f ms\n", nsub, now_ms() - t0);
    } else if (m_wait) {
        uint64_t sw[MAXR], sr[MAXR], swr = 0;
        const int wr = (K + W) % R; /* the writer's index */
        int isr[MAXR], nr = 0;      /* the runners' indices */
        for (int r = 0; r < R; ++r)
            if (r != wr && (r - K + R) % R >= W) isr[nr++] = r;
        int released = 0;
        for (int w = 0; w < W && rc != 3; ++w) {
            const int x = (K + w) % R;
            const int e = submit(x, ibb.va + 4 * IBDW * x, 12, &sw[w]);
            if (e) { printf("pinwaitn: submit waiter %d (index %d) failed: %d (%s)\n", w, x, e, strerror(-e)); rc = 3; W = w; }
        }
        usleep(20000);
        int early = 0;
        for (int w = 0; w < W; ++w) early += done((K + w) % R, sw[w], 0) == 1;
        printf("pinwaitn: %.1f ms: %d waiters submitted (indices %d..%d mod %d), %d done early (expect 0)\n", now_ms() - t0, W,
               K, (K + W - 1) % R, R, early);
        if (early) rc = 1;
        int late = 0;
        for (int j = 0; j < nr && rc != 3; ++j) {
            const int e = submit(isr[j], ibb.va + 4 * IBDW * isr[j], 5, &sr[j]);
            if (e) { printf("pinwaitn: submit runner index %d failed: %d (%s)\n", isr[j], e, strerror(-e)); rc = 3; }
        }
        const double tr = now_ms();
        for (int j = 0; j < nr && rc != 3; ++j) {
            int d = done(isr[j], sr[j], 500000000ull);
            if (d != 1 || L[LR + isr[j]] != 1) { ring_name(isr[j], nm, sizeof nm); printf("pinwaitn: runner index %d (%s) late beside the waiters\n", isr[j], nm); late++; }
        }
        int still = 0;
        for (int w = 0; w < W; ++w) still += done((K + w) % R, sw[w], 0) == 0;
        printf("pinwaitn: runners %d done in %.1f ms, %d late; waiters still waiting %d of %d\n", nr, now_ms() - tr,
               late, still, W);
        if (late || rc == 3) {
            printf("pinwaitn: the CPU writes every label to release the waiters\n");
            for (int w = 0; w < W; ++w) L[LW + w] = 1;
            __sync_synchronize();
            released = 1;
            rc = rc == 3 ? 3 : 1;
        } else {
            const int e = submit(wr, ibb.va + 4 * IBDW * wr, 5 * W, &swr);
            if (e) {
                printf("pinwaitn: submit writer (index %d) failed: %d (%s); the CPU writes every label\n", wr, e, strerror(-e));
                for (int w = 0; w < W; ++w) L[LW + w] = 1;
                __sync_synchronize();
                released = 1;
                rc = 3;
            }
        }
        const double tw = now_ms();
        int wl = 0;
        for (int w = 0; w < W; ++w) if (done((K + w) % R, sw[w], 500000000ull) != 1) wl++;
        if (wl && !released) {
            printf("pinwaitn: %d waiters not done 500 ms after the writer: the CPU writes every label\n", wl);
            for (int w = 0; w < W; ++w) L[LW + w] = 1;
            __sync_synchronize();
            released = 1;
            if (rc == 0) rc = 1;
        }
        int stuck = 0;
        for (int w = 0; w < W; ++w) if (done((K + w) % R, sw[w], 3000000000ull) != 1 || L[LD + w] != 1) stuck++;
        for (int j = 0; j < nr; ++j) if (done(isr[j], sr[j], 3000000000ull) != 1) stuck++;
        if (!released && done(wr, swr, 3000000000ull) != 1) stuck++;
        printf("pinwaitn: waiters released %.1f ms after the writer (index %d), %d late, %d stuck\n", now_ms() - tw, wr, wl, stuck);
        if (stuck) rc = 3;
    } else {
        uint64_t *js = calloc((size_t)J, sizeof *js);
        if (!js) return 2;
        for (int k = 0; k < J && rc != 3; ++k) {
            const int i = k % R, s = k % 128; /* 128 IB slots of 64 dwords = the IB BO; slot s is reused after 128 jobs */
            if (k >= 128 && done((k - 128) % R, js[k - 128], 3000000000ull) != 1) {
                printf("pinwaitn: job %d (index %d) not done in 3 s\n", k - 128, (k - 128) % R);
                rc = 3;
                break;
            }
            write_data(ib + IBDW * s, lab.va + 4 * (LV + i), (uint32_t)k);
            __sync_synchronize();
            if (submit(i, ibb.va + 4 * IBDW * s, 5, &js[k])) { printf("pinwaitn: submit job %d failed\n", k); rc = 3; }
        }
        for (int k = J > 128 ? J - 128 : 0; k < J && rc != 3; ++k)
            if (done(k % R, js[k], 3000000000ull) != 1) { printf("pinwaitn: job %d not done in 3 s\n", k); rc = 3; }
        for (int i = 0; i < R && rc != 3; ++i) {
            const uint32_t last = (uint32_t)(((J - 1 - i) / R) * R + i);
            if (L[LV + i] != last) { printf("pinwaitn: index %d holds %u, expected %u\n", i, L[LV + i], last); rc = 1; }
        }
        printf("pinwaitn: soak: %d jobs in %.1f ms\n", J, now_ms() - t0);
        free(js);
    }
    printf("pinwaitn: RESULT %s (mode %s, %d indices)\n",
           rc == 0 ? "PASS" : rc == 1 ? "FAIL" : rc == 2 ? "REFUSED: a submit was refused (see its errno); nothing stuck" : "STUCK: stop (R55), no further GPU run on this boot", mode, R);
    if (!raw_mode) {
        amdgpu_bo_list_destroy(list);
        amdgpu_cs_ctx_free(ctx);
    } /* raw: the context and BO list go with the file descriptor */
    return rc;
}
