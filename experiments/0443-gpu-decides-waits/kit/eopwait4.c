// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33.13 (eopwait4, from eopwait3): the first stall of run k6aR had the GFX ME at the dcb root's
// full-GL2 ACQUIRE_MEM with GL2C_STATUS = 0x1, NONCACHEABLE_FLOAT_ATOMIC (gc_10_1_0_sh_mask.h:29831). eopwait4 adds to
// --dispatch a real shader (--shader FILE: raw gfx10 code, e.g. fatom.s assembled by llvm-mc -mcpu=gfx1013) that is
// given the VA of a 4-KiB buffer F in COMPUTE_USER_DATA_0/1 (s[0:1]); --fmtype uc|nc|cc|default maps F with that
// MTYPE (default uc). With fatom.s every lane does global_atomic_fmax F[0], 1.0 before G's ACQUIRE_MEM; F[0] is
// printed after the run (0x3f800000 if the atomic was done, 0 if it was dropped) and GL2C_STATUS is the root's to read.
// Everything else is eopwait3 unchanged.
// eopwait3 header follows.
// BC5 exp 0443, section 30 (eopwait3, from eopwait.c of section 22): the third title's first stall (shape S1) has the
// GFX ME at a WAIT_REG_MEM while the dcb's end-of-pipe RELEASE_MEMs issued BEFORE it never land; right before each
// is a full-range ACQUIRE_MEM (COHER_CNTL 0x86007fc0: CB/DB actions; GCR_CNTL 0x0000c3e1: GLI_INV, GLM_INV, GLK_WB,
// GLK_INV, GLV_INV, GL1_INV, GL2_INV, GL2_WB; base 1, size 0xfffffffe as the title writes it). The stall starts in the
// first frame with FOUR compute queues in WAIT_REG_MEM polls. eopwait3 puts that ACQUIRE_MEM in front of the l2-form
// release on the GFX ring (--acq, on by default), sweeps k = 1..5 waiting compute indices (--ks), and optionally has
// G wait after the release for a label A_0 writes once its own wait is met (--gwait), as the title's dcb does.
// The title's exact dwords can be given: --acqdw D1,...,D7 (ACQUIRE_MEM dwords 1-7), --relw D1,D2 (RELEASE_MEM
// dwords 1-2), --wctl CTL --wpoll P (the A's WAIT_REG_MEM control dword and poll interval; address, reference and
// mask stay the test's).
// Original (section 22): does a compute queue standing in a WAIT_REG_MEM poll hold back the GFX ring's
// end-of-pipe RELEASE_MEM? (The third title on the 2026-11-26 pin boot stalled in the first frame in which index 0
// stood in a poll: from then none of the frame's GFX end-of-pipe releases landed; with indices 1-3 polling they
// landed in 2-4 ms.) pinwait (section 11.4) tested a waiting compute queue against its compute neighbours only.
//
// Per waiting set W (one index 0..6, or 0,1,2,3 at once):
//   A_i, compute ring index i (patch 0001 compute_pin=1): WAIT_REG_MEM L == 1 (as pinwait's A), then WRITE_DATA D_i = 1
//   20 ms later G, GFX ring: [optional: one dispatch of s_endpgm] RELEASE_MEM M = 1 with BOTTOM_OF_PIPE_TS index 5, in
//   the form --form mc (DATA_SEL 1, DST_SEL 0 memory) or l2 (the title's: dword 1 0x528, dword 2 0x40010000, DATA_SEL
//   2 64-bit, DST_SEL 1 TC/L2), then WRITE_DATA G = 1 (the CP got past the release).
//   CPU: polls M for 50 ms (the test's bound) and on to 500 ms (to tell late from never) while every A still waits;
//   then writes L = 1; every A must end within 1 s.
// Safety (pinwait's rule, no wait outlives the test): the labels are mapped AMDGPU_VM_MTYPE_UC, so the CPU's write
// of L is seen by a polling queue (section 19, arm 1 against arm 5). If an A has not ended 1 s after it, job C on a
// compute index NOT in W writes L = 1 from the GPU (WRITE_DATA, memory, WR_CONFIRM; pinwait showed a waiting queue
// does not block its compute neighbours). Every job is then waited for at most 2 s more: under 4 s per set, far
// under lockup_timeout 10 s. A job not done after that is STUCK (exit 3, stop: R55).
// The dispatch (--dispatch) is IGT's gfx10 compute state on the GFX ring (CONTEXT_CONTROL first, as IGT's
// amdgpu_dispatch_init for AMDGPU_HW_IP_GFX; igt-gpu-tools 9d4b6ef, MIT) and one workgroup of s_endpgm (0xbf810000,
// IGT amd_shaders.c). Packets: nvd.h (PACKET3 :48-52, DISPATCH_DIRECT :61, RELEASE_MEM :354-390, SET_SH_REG :525);
// CONTEXT_CONTROL 0x28 (IGT amd_PM4.h).
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o eopwait eopwait.c /usr/lib64/libdrm_amdgpu.so.1
// Run:   ./eopwait                                 dry: prints the IBs; refuses unless compute_pin=1
//        ./eopwait --submit --set all              index 0..6 one at a time, then 0,1,2,3 together
//        ./eopwait --submit --set 0 [--form l2] [--dispatch]
// Exit: 0 every set: M landed within 50 ms while A waited; 1 at least one set: M late or not while A waited (the
//       finding; the CPU then released A); 2 refused; 3 STUCK.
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
#define PKT3C(op, n) (PKT3(op, n) | (1u << 1))                                     /* nvd.h:52 */
enum { S_L = 0, S_M = 64, S_G = 128, S_D = 192 }; /* label dwords, 256-byte slots; D_i at S_D + 32 * i (UC: no line sharing) */
enum { IB_A = 0, IB_G = 8192, IB_C = 12288 };     /* dword offsets of the IBs; A_i at IB_A + 256 * i */
#define NRMAX 16 /* compute indices the test can use (patch 0003 at num_kcq=11 gives 10) */
static int nring = 7; /* normal-priority indices: popcount(available_rings) - 1, at most NRMAX */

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
static uint32_t g_wctl = (3u << 0) | (1u << 4), g_wpoll = 0x10u; /* the A's wait: equal, memory, wait, ME; poll 0x10 */
static uint32_t g_acq[7] = {0x86007fc0u, 0xfffffffeu, 0x00000000u, 0x00000001u, 0x00000000u, 0x0000000au, 0x0000c3e1u};
static uint32_t g_rel1 = 0x00000528u, g_rel2_l2 = 0x40010000u;
static uint32_t acquire(uint32_t *p) { /* ACQUIRE_MEM (nvd.h:447-489): COHER_CNTL, SIZE, SIZE_HI, BASE, BASE_HI, POLL, GCR_CNTL */
    p[0] = PKT3(0x58, 6);
    for (int i = 0; i < 7; ++i) p[1 + i] = g_acq[i];
    return 8;
}
static uint32_t wait_eq_ctl(uint32_t *p, uint64_t va, uint32_t ref, uint32_t ctl, uint32_t poll) {
    p[0] = PKT3(0x3C, 5);
    p[1] = ctl;
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = poll;
    return 7;
}
static uint32_t wait_eq(uint32_t *p, uint64_t va, uint32_t ref) {
    p[0] = PKT3(0x3C, 5);
    p[1] = (3u << 0) | (1u << 4); /* equal, memory, wait, ME */
    p[2] = (uint32_t)va;
    p[3] = (uint32_t)(va >> 32);
    p[4] = ref;
    p[5] = 0xffffffffu;
    p[6] = 0x10u;
    return 7;
}
static uint32_t release(uint32_t *p, int l2, uint64_t va) {
    p[0] = PKT3(0x49, 6);
    p[1] = g_rel1; /* BOTTOM_OF_PIPE_TS, index 5 (the title's dword 1; --relw) */
    p[2] = l2 ? g_rel2_l2 : (1u << 29); /* l2: the title's dword 2 (--relw); mc: DATA_SEL 1, DST_SEL 0, INT_SEL 0 */
    p[3] = (uint32_t)va;
    p[4] = (uint32_t)(va >> 32);
    p[5] = 1;
    p[6] = 0;
    p[7] = 0;
    return 8;
}
static uint32_t dispatch(uint32_t *p, uint64_t shader_va, uint64_t user_va) { /* IGT's gfx10 state on the GFX ring, 1 group */
    uint32_t n = 0;
    p[n++] = PKT3(0x28, 1); p[n++] = 0x80000000u; p[n++] = 0x80000000u; /* CONTEXT_CONTROL */
    p[n++] = PKT3C(0x76, 3); p[n++] = 0x204; p[n++] = 0; p[n++] = 0; p[n++] = 0;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x218; p[n++] = 0;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x22a; p[n++] = 0;
    p[n++] = PKT3C(0x9B, 2); p[n++] = 0x30000216; p[n++] = 0xffffffffu; p[n++] = 0xffffffffu;
    p[n++] = PKT3C(0x9B, 2); p[n++] = 0x219; p[n++] = 0xffffffffu; p[n++] = 0xffffffffu;
    p[n++] = PKT3C(0x76, 2); p[n++] = 0x20c; p[n++] = (uint32_t)(shader_va >> 8); p[n++] = (uint32_t)(shader_va >> 40);
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x212; p[n++] = 0x000C0041u;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x213; p[n++] = 0x00000090u;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x207; p[n++] = 0x40;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x208; p[n++] = 1;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x209; p[n++] = 1;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x228; p[n++] = 0;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x215; p[n++] = 0;
    /* eopwait4: COMPUTE_USER_DATA_0/1 (mmCOMPUTE_USER_DATA_0 0x1be0, gc_10_1_0_offset.h:4643; RSRC2 0x90 above loads 8
       user SGPRs, USER_SGPR at bits 5:1, gc_10_1_0_sh_mask.h:17168) = F's VA in s[0:1] */
    p[n++] = PKT3C(0x76, 2); p[n++] = 0x240; p[n++] = (uint32_t)user_va; p[n++] = (uint32_t)(user_va >> 32);
    p[n++] = PKT3C(0x15, 3); p[n++] = 1; p[n++] = 1; p[n++] = 1; p[n++] = 1;
    return n;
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
static int buf_make(amdgpu_device_handle dev, uint64_t size, uint32_t heap, uint64_t bflags, uint64_t mtype, struct buf *b) {
    struct amdgpu_bo_alloc_request req;
    memset(&req, 0, sizeof req);
    req.alloc_size = size;
    req.phys_alignment = 4096;
    req.preferred_heap = heap;
    req.flags = bflags;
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
static int submit(uint32_t ip, uint32_t ring, uint64_t va, uint32_t ndw, uint64_t *seq) {
    if (raw_mode) {
        struct drm_amdgpu_cs_chunk_ib ibc;
        struct drm_amdgpu_cs_chunk ch;
        uint64_t chp;
        union drm_amdgpu_cs cs;
        memset(&ibc, 0, sizeof ibc);
        memset(&ch, 0, sizeof ch);
        memset(&cs, 0, sizeof cs);
        ibc.ip_type = ip;
        ibc.ring = ring;
        ibc.va_start = va;
        ibc.ib_bytes = ndw * 4;
        ch.chunk_id = AMDGPU_CHUNK_ID_IB;
        ch.length_dw = sizeof ibc / 4;
        ch.chunk_data = (uint64_t)(uintptr_t)&ibc;
        chp = (uint64_t)(uintptr_t)&ch;
        cs.in.ctx_id = raw_ctx;
        cs.in.bo_list_handle = raw_list;
        cs.in.num_chunks = 1;
        cs.in.chunks = (uint64_t)(uintptr_t)&chp;
        const int e = xioctl(dfd, DRM_IOCTL_AMDGPU_CS, &cs);
        *seq = e ? 0 : cs.out.handle;
        return e;
    }
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = va;
    ib.size = ndw;
    req.ip_type = ip;
    req.ring = ring;
    req.resources = list;
    req.number_of_ibs = 1;
    req.ibs = &ib;
    int r = amdgpu_cs_submit(ctx, 0, &req, 1);
    *seq = req.seq_no;
    return r;
}
static int done(uint32_t ip, uint32_t ring, uint64_t seq, uint64_t ns) {
    if (raw_mode) {
        union drm_amdgpu_wait_cs w;
        memset(&w, 0, sizeof w);
        w.in.handle = seq;
        w.in.ip_type = ip;
        w.in.ring = ring;
        w.in.ctx_id = raw_ctx;
        if (ns) { /* absolute CLOCK_MONOTONIC time, as libdrm's amdgpu_cs_calculate_timeout */
            struct timespec t;
            clock_gettime(CLOCK_MONOTONIC, &t);
            w.in.timeout = (uint64_t)t.tv_sec * 1000000000ull + (uint64_t)t.tv_nsec + ns;
        }
        if (xioctl(dfd, DRM_IOCTL_AMDGPU_WAIT_CS, &w)) return -1;
        return w.out.status == 0; /* 1 = still busy at the timeout (amdgpu_cs_wait_ioctl) */
    }
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = ip;
    f.ring = ring;
    f.fence = seq;
    if (amdgpu_cs_query_fence_status(&f, ns, 0, &expired)) return -1;
    return expired != 0;
}
static void dump(const char *name, const uint32_t *p, uint32_t n) {
    printf("  %s (%u dwords):", name, n);
    for (uint32_t i = 0; i < n; ++i) printf("%s%08x", i % 8 ? " " : "\n    ", p[i]);
    printf("\n");
}

int main(int argc, char **argv) {
    int submit_flag = 0, l2 = 1, disp = 0, force_raw = 0, acq = 1, gwait = 0;
    const char *set = "all", *ks = NULL, *shader = NULL, *fmt = "uc";
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) submit_flag = 1;
        else if (!strcmp(argv[i], "--dispatch")) disp = 1;
        else if (!strcmp(argv[i], "--form") && i + 1 < argc) { ++i; if (!strcmp(argv[i], "l2")) l2 = 1; else if (strcmp(argv[i], "mc")) { fprintf(stderr, "--form mc|l2\n"); return 2; } }
        else if (!strcmp(argv[i], "--set") && i + 1 < argc) set = argv[++i];
        else if (!strcmp(argv[i], "--raw")) force_raw = 1;
        else if (!strcmp(argv[i], "--no-acq")) acq = 0;
        else if (!strcmp(argv[i], "--shader") && i + 1 < argc) shader = argv[++i];
        else if (!strcmp(argv[i], "--fmtype") && i + 1 < argc) fmt = argv[++i];
        else if (!strcmp(argv[i], "--gwait")) gwait = 1;
        else if (!strcmp(argv[i], "--ks") && i + 1 < argc) ks = argv[++i];
        else if (!strcmp(argv[i], "--wctl") && i + 1 < argc) g_wctl = (uint32_t)strtoul(argv[++i], NULL, 16);
        else if (!strcmp(argv[i], "--wpoll") && i + 1 < argc) g_wpoll = (uint32_t)strtoul(argv[++i], NULL, 16);
        else if (!strcmp(argv[i], "--relw") && i + 1 < argc) {
            char *e;
            g_rel1 = (uint32_t)strtoul(argv[++i], &e, 16);
            if (*e != ',') { fprintf(stderr, "--relw D1,D2 (hex)\n"); return 2; }
            g_rel2_l2 = (uint32_t)strtoul(e + 1, NULL, 16);
        } else if (!strcmp(argv[i], "--acqdw") && i + 1 < argc) {
            const char *q = argv[++i];
            for (int k = 0; k < 7; ++k) {
                char *e;
                g_acq[k] = (uint32_t)strtoul(q, &e, 16);
                if (k < 6 && *e != ',') { fprintf(stderr, "--acqdw D1,...,D7 (hex, ACQUIRE_MEM dwords 1-7)\n"); return 2; }
                q = e + 1;
            }
        }
        else { fprintf(stderr, "usage: %s [--submit] [--ks 1,2,3,4,5 | --set ...] [--form l2|mc] [--no-acq] [--gwait] [--dispatch [--shader FILE] [--fmtype uc|nc|cc|default]] [--acqdw D1..D7] [--relw D1,D2] [--wctl CTL] [--wpoll P] [--raw]\n", argv[0]); return 2; }
    }
    char pin[8] = {0};
    FILE *pf = fopen("/sys/module/amdgpu/parameters/compute_pin", "r");
    if (pf) { if (!fgets(pin, sizeof pin, pf)) pin[0] = 0; fclose(pf); }
    printf("eopwait3: set %s, form %s%s, compute_pin %s", set, l2 ? "l2 (title: 0x528, 0x40010000)" : "mc (0x528, 0x20000000)",
           disp ? ", with a dispatch before the release" : "", pf ? pin : "absent\n");
    if (pin[0] != '1') { printf("eopwait3: REFUSED: needs compute_pin=1 (the pinned indices name fixed queues)\n"); return 2; }
    int fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("renderD128"); return 2; }
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (amdgpu_device_initialize(fd, &maj, &min, &dev)) { printf("eopwait3: REFUSED: device init\n"); return 2; }
    struct drm_amdgpu_info_hw_ip hw;
    memset(&hw, 0, sizeof hw);
    if (amdgpu_query_hw_ip_info(dev, AMDGPU_HW_IP_COMPUTE, 0, &hw) || __builtin_popcount(hw.available_rings) < 8) {
        printf("eopwait3: REFUSED: compute available_rings 0x%x: fewer than 8 rings\n", hw.available_rings);
        return 2;
    }
    dfd = fd;
    nring = __builtin_popcount(hw.available_rings) - 1;
    if (nring > NRMAX) nring = NRMAX;
    raw_mode = force_raw || nring + 1 > 8;
    printf("eopwait3: %d normal-priority indices; submit path: %s\n", nring,
           raw_mode ? "raw ioctls DRM_AMDGPU_CS / DRM_AMDGPU_WAIT_CS (libdrm refuses rings above 7)" : "libdrm");
    /* the sets: "all" = each index alone, then 0,1,2,3 together; "multi" = 0,1,2,3; "N" or "N,N,..." */
    unsigned sets[NRMAX + 1];
    int nsets = 0;
    if (ks) { /* eopwait3: k waiting indices 0..k-1 for each k in the list */
        const char *q = ks;
        while (*q && nsets < NRMAX) {
            char *e;
            const long k = strtol(q, &e, 10);
            if (e == q || k < 1 || k >= nring) { fprintf(stderr, "--ks: k must be 1..%d\n", nring - 1); return 2; }
            sets[nsets++] = (1u << k) - 1u;
            q = *e == ',' ? e + 1 : e;
            if (*e && *e != ',') { fprintf(stderr, "--ks: %s\n", ks); return 2; }
        }
    } else if (!strcmp(set, "all")) { for (int i = 0; i < nring; ++i) sets[nsets++] = 1u << i; sets[nsets++] = 0xfu; }
    else if (!strcmp(set, "multi")) sets[nsets++] = 0xfu;
    else {
        unsigned m = 0;
        const char *q = set;
        while (*q) {
            char *e;
            const long v = strtol(q, &e, 10);
            if (e == q || v < 0 || v >= nring) { fprintf(stderr, "--set: '%s' names an index outside 0..%d\n", set, nring - 1); return 2; }
            m |= 1u << v;
            q = *e == ',' ? e + 1 : e;
            if (*e && *e != ',') { fprintf(stderr, "--set: '%s'\n", set); return 2; }
        }
        if (m == (1u << nring) - 1) { fprintf(stderr, "--set: leave one index free for the last-resort release\n"); return 2; }
        sets[nsets++] = m;
    }
    uint64_t fm = AMDGPU_VM_MTYPE_UC;
    if (!strcmp(fmt, "nc")) fm = AMDGPU_VM_MTYPE_NC;
    else if (!strcmp(fmt, "cc")) fm = AMDGPU_VM_MTYPE_CC;
    else if (!strcmp(fmt, "default")) fm = AMDGPU_VM_MTYPE_DEFAULT;
    else if (strcmp(fmt, "uc")) { fprintf(stderr, "--fmtype uc|nc|cc|default\n"); return 2; }
    if (shader && !disp) { fprintf(stderr, "--shader needs --dispatch\n"); return 2; }
    struct buf lab, ibb, shb, fb;
    if (buf_make(dev, 4096, AMDGPU_GEM_DOMAIN_GTT, 0, AMDGPU_VM_MTYPE_UC, &lab) ||
        buf_make(dev, 65536, AMDGPU_GEM_DOMAIN_GTT, 0, 0, &ibb) ||
        buf_make(dev, 4096, AMDGPU_GEM_DOMAIN_VRAM, AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED, 0, &shb) ||
        buf_make(dev, 4096, AMDGPU_GEM_DOMAIN_GTT, 0, fm, &fb)) {
        printf("eopwait3: REFUSED: buffers\n");
        return 2;
    }
    ((uint32_t *)shb.cpu)[0] = 0xbf810000u; /* s_endpgm */
    if (shader) {
        FILE *sf = fopen(shader, "rb");
        if (!sf) { perror(shader); return 2; }
        const size_t got = fread(shb.cpu, 1, 4096, sf);
        fclose(sf);
        if (got < 4 || (got & 3u)) { printf("eopwait4: REFUSED: shader %s: %zu bytes\n", shader, got); return 2; }
        printf("eopwait4: shader %s, %zu bytes:", shader, got);
        for (size_t k = 0; k < got / 4; ++k) printf(" %08x", ((uint32_t *)shb.cpu)[k]);
        printf("\neopwait4: F %#" PRIx64 " (4 KiB GTT, MTYPE %s) in s[0:1]\n", fb.va, fmt);
    }
    volatile uint32_t *L = (volatile uint32_t *)lab.cpu;
    uint32_t *ib = (uint32_t *)ibb.cpu;
    const uint64_t vaL = lab.va + 4 * S_L, vaM = lab.va + 4 * S_M, vaG = lab.va + 4 * S_G;
    uint32_t na[NRMAX], ng = 0;
    for (int i = 0; i < nring; ++i) {
        uint32_t *p = ib + IB_A + 256 * i, n = 0;
        n += wait_eq_ctl(p + n, vaL, 1, g_wctl, g_wpoll);
        n += write_data(p + n, lab.va + 4 * (S_D + 32 * i), 1);
        na[i] = pad(p, n);
    }
    if (disp) ng += dispatch(ib + IB_G + ng, shb.va, fb.va);
    if (acq) ng += acquire(ib + IB_G + ng);
    ng += release(ib + IB_G + ng, l2, vaM);
    if (gwait) ng += wait_eq(ib + IB_G + ng, lab.va + 4 * (S_D + 32 * 0), 1); /* the label A_0 writes after its wait */
    ng += write_data(ib + IB_G + ng, vaG, 1);
    ng = pad(ib + IB_G, ng);
    uint32_t nc = pad(ib + IB_C, write_data(ib + IB_C, vaL, 1));
    printf("eopwait3: labels (UC) L %#" PRIx64 " M %#" PRIx64 " G %#" PRIx64 " D_i %#" PRIx64 "+0x100*i; IBs at %#" PRIx64 "\n",
           vaL, vaM, vaG, lab.va + 4 * S_D, ibb.va);
    dump("A_0 (compute index i; A_i differs only in D_i)", ib + IB_A, na[0]);
    dump("G (GFX ring)", ib + IB_G, ng);
    dump("C (compute, an index not waiting; last-resort release of L)", ib + IB_C, nc);
    if (!submit_flag) { printf("eopwait3: dry run (no --submit): nothing submitted\n"); return 0; }

    amdgpu_bo_handle bos[4] = {lab.bo, ibb.bo, shb.bo, fb.bo};
    if (raw_mode) {
        const int e = raw_setup(bos, 4);
        if (e) { printf("eopwait3: REFUSED: raw context/BO list: %d (%s)\n", e, strerror(-e)); return 2; }
    } else if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 4, bos, NULL, &list)) { printf("eopwait3: REFUSED: context\n"); return 2; }
    int rc = 0;
    for (int s = 0; s < nsets; ++s) {
        const unsigned W = sets[s];
        memset((void *)L, 0, 4096);
        __sync_synchronize();
        uint64_t sa[NRMAX] = {0}, sg = 0, sc = 0;
        int c_idx = -1;
        for (int i = nring - 1; i >= 0; --i) if (!(W & (1u << i))) { c_idx = i; break; }
        char wl[64] = "";
        for (int i = 0; i < nring; ++i) if (W & (1u << i)) { size_t k = strlen(wl); snprintf(wl + k, sizeof wl - k, "%s%d", k ? "," : "", i); }
        const double t0 = now_ms();
        int bad = 0, st = 0;
        for (int i = 0; i < nring; ++i)
            if ((W & (1u << i)) && submit(AMDGPU_HW_IP_COMPUTE, (uint32_t)i, ibb.va + 4 * (IB_A + 256 * i), na[i], &sa[i])) bad = 1;
        usleep(20000);
        int waiting = 1;
        for (int i = 0; i < nring; ++i) if ((W & (1u << i)) && done(AMDGPU_HW_IP_COMPUTE, (uint32_t)i, sa[i], 0) != 0) waiting = 0;
        if (bad || !waiting) {
            printf("eopwait3: set [%s]: %s; the CPU releases L\n", wl, bad ? "an A submit failed" : "an A did not wait (L read as 1?)");
            L[S_L] = 1;
            __sync_synchronize();
            st = 3;
        }
        double t_m = -1, t_g = -1;
        int a_while = 1;
        if (!st && submit(AMDGPU_HW_IP_GFX, 0, ibb.va + 4 * IB_G, ng, &sg)) { printf("eopwait3: submit G failed\n"); L[S_L] = 1; st = 3; }
        const double tg = now_ms();
        while (!st && now_ms() - tg < 500.0) {
            if (t_m < 0 && L[S_M] == 1) t_m = now_ms() - tg;
            if (t_g < 0 && L[S_G] == 1) t_g = now_ms() - tg;
            if (t_m >= 0 && t_g >= 0) break;
            usleep(50);
        }
        for (int i = 0; i < nring; ++i) if ((W & (1u << i)) && done(AMDGPU_HW_IP_COMPUTE, (uint32_t)i, sa[i], 0) != 0) a_while = 0;
        /* release: the CPU (UC label), then if needed a GPU write on an index that does not wait */
        L[S_L] = 1;
        __sync_synchronize();
        const double tr = now_ms();
        int a_ok = 1, used_c = 0;
        for (int i = 0; i < nring; ++i) if ((W & (1u << i)) && done(AMDGPU_HW_IP_COMPUTE, (uint32_t)i, sa[i], 1000000000ull) != 1) a_ok = 0;
        if (!a_ok && c_idx >= 0) {
            used_c = 1;
            if (!submit(AMDGPU_HW_IP_COMPUTE, (uint32_t)c_idx, ibb.va + 4 * IB_C, nc, &sc)) done(AMDGPU_HW_IP_COMPUTE, (uint32_t)c_idx, sc, 1000000000ull);
            a_ok = 1;
            for (int i = 0; i < nring; ++i) if ((W & (1u << i)) && done(AMDGPU_HW_IP_COMPUTE, (uint32_t)i, sa[i], 1000000000ull) != 1) a_ok = 0;
        }
        const int g_ok = sg ? done(AMDGPU_HW_IP_GFX, 0, sg, 2000000000ull) == 1 : 0;
        if (t_m < 0 && L[S_M] == 1) t_m = 1e9; /* landed only after the release */
        const double t_after = now_ms() - tr;
        if (!a_ok || !g_ok) st = 3;
        const char *verdict = !a_ok || !g_ok ? "STUCK" : t_m >= 0 && t_m <= 50.0 && a_while ? "LANDED" :
                              t_m >= 0 && t_m < 1e9 ? "LATE" : "NOT WHILE A WAITED";
        if (st) rc = 3;
        else if (strcmp(verdict, "LANDED") && rc == 0) rc = 1;
        printf("eopwait3: set [%s] form %s%s: M %s", wl, l2 ? "l2" : "mc", disp ? "+dispatch" : "",
               t_m < 0 ? "never" : t_m >= 1e9 ? "only after the release" : "");
        if (t_m >= 0 && t_m < 1e9) printf("after %.2f ms", t_m);
        printf("; G past the release %s", t_g < 0 ? "no (within 500 ms)" : "");
        if (t_g >= 0) printf("after %.2f ms", t_g);
        printf("; A still waiting then: %s; A released %s%.1f ms after; G fence %s; total %.0f ms -> %s\n",
               a_while ? "yes" : "NO", used_c ? "(by C, GPU) " : "", t_after, g_ok ? "done" : "NOT done", now_ms() - t0, verdict);
        if (shader) printf("eopwait4: F[0] after the set: %#010x (0x3f800000 = the fmax was done)\n", ((volatile uint32_t *)fb.cpu)[0]);
        if (st) { printf("eopwait3: STUCK: stop (R55), no further run on this boot\n"); break; }
    }
    printf("eopwait3: RESULT %s\n", rc == 0 ? "PASS: every M landed within 50 ms while the compute queue(s) waited" :
                                   rc == 1 ? "FINDING: at least one set's GFX release did not land while a compute queue waited (see above)" :
                                             "STUCK");
    if (!raw_mode) {
        amdgpu_bo_list_destroy(list);
        amdgpu_cs_ctx_free(ctx);
    }
    return rc;
}
