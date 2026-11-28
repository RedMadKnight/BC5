// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 21: GPU writes into memory nobody has populated yet, served by KFD's SVM retry-fault path
// (README 20). Needs the 0004 module booted with noretry=0 bc5_gfx10_xnack=1 (pin-once v3.4); on any other boot
// SET_XNACK_MODE is refused, which is arm "control".
//
// Setup, every arm: open the render node and /dev/kfd; AMDKFD_IOC_ACQUIRE_VM hands the render node's VM to KFD
// (amdgpu_vm_make_compute, its faults then go to svm_range_restore_pages); AMDKFD_IOC_SET_XNACK_MODE 1. The lazy
// memory is an ordinary anonymous mmap (or a memfd mapped twice), never imported as a BO and never mapped in the
// DRM VM: the GPU reaches it at its CPU address (GPU VA = CPU VA, as BC5 maps guest memory), and SVM creates an
// "unregistered" range from the VMA on the first fault (kfd_svm.c svm_range_create_unregistered_range: it refuses
// an address inside a DRM BO mapping, so the lazy area stays disjoint from every BO here).
//
// The GPU work is IGT's gfx10 compute path (igt-gpu-tools 9d4b6ef, MIT; lib/amdgpu/amd_shaders.c, compute_utils/
// amd_dispatch_helpers.c and amd_dispatch.c): bufferclear_cs_shader_gfx10 (buffer_store_format_xyzw of s[4:7]
// through the descriptor s[0:3]: a shader store through the texture cache, the client of the third title's fault)
// and buffercopy_cs_shader_gfx10 (load through s[0:3], store through s[4:7]). Descriptor words as IGT's gfx10
// memset: base lo, base hi | 0x100000 (stride 16), 0x400 records, 0x1104bfac. One workgroup of 64 threads writes
// 64 x 16 bytes = 1 KiB; --groups N writes N KiB.
//
// Arms (--arm):
//   control  stock boot: SET_XNACK_MODE 1 must be refused (EPERM); no GPU job.
//   one      (a) one store into an untouched 2 MiB chunk: data seen by the CPU after the fence, the process's
//            anonymous memory grows by one granule only, submit-to-fence time.
//   readfirst (b) a copy job loads from an untouched chunk (read fault) into a BO, then a store job writes the chunk:
//            the copy must read zeros, the read alone must not commit memory (TODO(verify) in README 20.3), the
//            store must land.
//   many     (c) one IB of --chunks N (default 256) dispatches, each storing into its own untouched chunk: total
//            time and memory committed.
//   alias    (f) a memfd mapped twice (the titles alias direct memory): the GPU stores through mapping A, the CPU
//            reads through mapping B; then the GPU stores through B and the CPU reads through A.
//   timing   (g) --n N (default 32) jobs in series, each storing into a new untouched chunk, against N jobs
//            storing into one already-populated chunk: the mean difference is the cost of a served fault.
//   novma    (d) a store to a chunk that was unmapped (no VMA): SVM must refuse, the kernel then forces a no-retry
//            fault (amdgpu_vm.c:3064-3069), the job must still complete and nothing may hang. It leaves a kernel
//            page-fault line, so the runner runs it LAST.
// Safety: every job is waited for at most 5 s; a job not done by then is STUCK (exit 3: stop, R55). The lockup
// timeout is 10 s. Without --submit it does the KFD setup, prints the IBs and stops before any GPU job.
// Build: gcc -O2 -Wall -Wextra -std=gnu11 -isystem <libdrm headers> -o lazywr lazywr.c /usr/lib64/libdrm_amdgpu.so.1
//        (linux/kfd_ioctl.h from the host's kernel headers, MIT)
// Exit: 0 PASS, 1 FAIL (a check failed; the result line says which), 2 refused / setup failed, 3 STUCK.
#define _GNU_SOURCE
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <linux/kfd_ioctl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <time.h>
#include <unistd.h>

#define PKT3(op, n) ((3u << 30) | (((op) & 0xffu) << 8) | (((n) & 0x3fffu) << 16)) /* nvd.h:48-50 */
#define PKT3C(op, n) (PKT3(op, n) | (1u << 1))                                     /* nvd.h:52 */
#define CHUNK (2ull << 20)
#define VAL_A 0x22222222u
#define VAL_B 0x5a5a5a5au

static const uint32_t bufferclear_gfx10[] = {0xD7460004, 0x04010C08, 0x7E000204, 0x7E020205,
                                              0x7E040206, 0x7E060207, 0xE01C2000, 0x80000004, 0xBF810000};
static const uint32_t buffercopy_gfx10[] = {0xD7460001, 0x04010C08, 0xE00C2000, 0x80000201,
                                             0xBF8C3F70, 0xE01C2000, 0x80010201, 0xBF810000};

static double now_us(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e6 + t.tv_nsec / 1e3;
}
static long anon_kib(void) { /* the process's anonymous memory (smaps_rollup), KiB */
    FILE *f = fopen("/proc/self/smaps_rollup", "r");
    char l[256];
    long v = -1;
    if (!f) return -1;
    while (fgets(l, sizeof l, f))
        if (!strncmp(l, "Anonymous:", 10)) { v = strtol(l + 10, NULL, 10); break; }
    fclose(f);
    return v;
}
static long shmem_kib(void) { /* the process's resident shared memory (memfd pages), KiB */
    FILE *f = fopen("/proc/self/status", "r");
    char l[256];
    long v = -1;
    if (!f) return -1;
    while (fgets(l, sizeof l, f))
        if (!strncmp(l, "RssShmem:", 9)) { v = strtol(l + 9, NULL, 10); break; }
    fclose(f);
    return v;
}

struct buf {
    amdgpu_bo_handle bo;
    amdgpu_va_handle vah;
    uint64_t va;
    void *cpu;
};
static int buf_make(amdgpu_device_handle dev, uint64_t size, uint32_t heap, uint64_t flags, struct buf *b) {
    struct amdgpu_bo_alloc_request req;
    memset(&req, 0, sizeof req);
    req.alloc_size = size;
    req.phys_alignment = 4096;
    req.preferred_heap = heap;
    req.flags = flags;
    if (amdgpu_bo_alloc(dev, &req, &b->bo)) return -1;
    if (amdgpu_bo_cpu_map(b->bo, &b->cpu)) return -1;
    if (amdgpu_va_range_alloc(dev, amdgpu_gpu_va_range_general, size, 4096, 0, &b->va, &b->vah, 0)) return -1;
    if (amdgpu_bo_va_op(b->bo, 0, size, b->va, 0, AMDGPU_VA_OP_MAP)) return -1;
    memset(b->cpu, 0, size);
    return 0;
}

/* IGT's gfx10 compute state (amdgpu_dispatch_init / _write_cumask / _write2hw for version 10) */
static uint32_t state(uint32_t *p, uint64_t shader_va) {
    uint32_t n = 0;
    p[n++] = PKT3C(0x76, 3); p[n++] = 0x204; p[n++] = 0; p[n++] = 0; p[n++] = 0; /* COMPUTE_START_X..Z */
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x218; p[n++] = 0;                         /* COMPUTE_TMPRING_SIZE */
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x22a; p[n++] = 0;                         /* COMPUTE_SHADER_CHKSUM */
    p[n++] = PKT3C(0x9B, 2); p[n++] = 0x30000216; p[n++] = 0xffffffffu; p[n++] = 0xffffffffu; /* CU masks SE0-1 */
    p[n++] = PKT3C(0x9B, 2); p[n++] = 0x219; p[n++] = 0xffffffffu; p[n++] = 0xffffffffu;      /* SE2-3 */
    p[n++] = PKT3C(0x76, 2); p[n++] = 0x20c; p[n++] = (uint32_t)(shader_va >> 8); p[n++] = (uint32_t)(shader_va >> 40);
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x212; p[n++] = 0x000C0041u; /* COMPUTE_PGM_RSRC1 */
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x213; p[n++] = 0x00000090u; /* COMPUTE_PGM_RSRC2: 8 user SGPRs, TGID_X */
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x207; p[n++] = 0x40;        /* COMPUTE_NUM_THREAD_X */
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x208; p[n++] = 1;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x209; p[n++] = 1;
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x228; p[n++] = 0;           /* COMPUTE_PGM_RSRC3 */
    p[n++] = PKT3C(0x76, 1); p[n++] = 0x215; p[n++] = 0;           /* COMPUTE_RESOURCE_LIMITS */
    return n;
}
static void vsharp(uint32_t *w, uint64_t base) { /* IGT's gfx10 memset descriptor */
    w[0] = (uint32_t)base;
    w[1] = (uint32_t)(base >> 32) | 0x100000u;
    w[2] = 0x400;
    w[3] = 0x1104bfacu;
}
/* a store of `val` into [dst, dst + groups KiB) with the bufferclear shader */
static uint32_t store_job(uint32_t *p, uint64_t dst, uint32_t val, uint32_t groups) {
    uint32_t n = 0;
    p[n++] = PKT3C(0x76, 4); p[n++] = 0x240; vsharp(p + n, dst); n += 4;
    p[n++] = PKT3C(0x76, 4); p[n++] = 0x244; p[n++] = val; p[n++] = val; p[n++] = val; p[n++] = val;
    p[n++] = PKT3C(0x15, 3); p[n++] = groups; p[n++] = 1; p[n++] = 1; p[n++] = 1; /* DISPATCH_DIRECT */
    return n;
}
static uint32_t copy_job(uint32_t *p, uint64_t src, uint64_t dst, uint32_t groups) {
    uint32_t n = 0;
    p[n++] = PKT3C(0x76, 8); p[n++] = 0x240; vsharp(p + n, src); n += 4; vsharp(p + n, dst); n += 4;
    p[n++] = PKT3C(0x15, 3); p[n++] = groups; p[n++] = 1; p[n++] = 1; p[n++] = 1;
    return n;
}
static uint32_t pad(uint32_t *p, uint32_t n) {
    while (n & 7u) p[n++] = 0xffff1000u;
    return n;
}

static amdgpu_device_handle dev;
static amdgpu_context_handle ctx;
static amdgpu_bo_list_handle list;
static struct buf ibb, shb, outb;
static int submit_flag, print_ib = 1;

/* run one IB on compute ring 0: returns submit-to-fence us, -1 on STUCK (5 s), -2 on submit error */
static double run(uint32_t ndw, const char *name) {
    if (print_ib) {
        uint32_t *p = (uint32_t *)ibb.cpu;
        printf("  IB %s (%u dwords):", name, ndw);
        for (uint32_t i = 0; i < ndw && i < 96; ++i) printf("%s%08x", i % 8 ? " " : "\n    ", p[i]);
        printf("%s\n", ndw > 96 ? "\n    ..." : "");
    }
    if (!submit_flag) return 0;
    struct amdgpu_cs_ib_info ib;
    struct amdgpu_cs_request req;
    memset(&ib, 0, sizeof ib);
    memset(&req, 0, sizeof req);
    ib.ib_mc_address = ibb.va;
    ib.size = ndw;
    req.ip_type = AMDGPU_HW_IP_COMPUTE;
    req.resources = list;
    req.number_of_ibs = 1;
    req.ibs = &ib;
    const double t0 = now_us();
    if (amdgpu_cs_submit(ctx, 0, &req, 1)) return -2;
    struct amdgpu_cs_fence f;
    uint32_t expired = 0;
    memset(&f, 0, sizeof f);
    f.context = ctx;
    f.ip_type = AMDGPU_HW_IP_COMPUTE;
    f.fence = req.seq_no;
    if (amdgpu_cs_query_fence_status(&f, 5000000000ull, 0, &expired) || !expired) return -1;
    return now_us() - t0;
}
static int check(const volatile uint32_t *p, uint32_t ndw, uint32_t val, const char *what) {
    for (uint32_t i = 0; i < ndw; ++i)
        if (p[i] != val) {
            printf("lazywr: %s: dword %u is %08x, expected %08x\n", what, i, p[i], val);
            return 0;
        }
    return 1;
}
static void *lazy_map(uint64_t bytes) { /* an untouched anonymous range, 2 MiB aligned */
    uint8_t *m = mmap(NULL, bytes + CHUNK, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (m == MAP_FAILED) return NULL;
    uint8_t *a = (uint8_t *)(((uintptr_t)m + CHUNK - 1) & ~(uintptr_t)(CHUNK - 1));
    return a;
}

static int kfd_setup(int rfd, int *kfd_out) {
    struct stat st;
    if (fstat(rfd, &st)) return -1;
    const unsigned minor_want = minor(st.st_rdev);
    uint32_t gpu_id = 0;
    DIR *d = opendir("/sys/class/kfd/kfd/topology/nodes");
    struct dirent *e;
    while (d && (e = readdir(d))) {
        char path[512], line[256];
        unsigned minor_got = 0, id = 0;
        snprintf(path, sizeof path, "/sys/class/kfd/kfd/topology/nodes/%s/properties", e->d_name);
        FILE *f = fopen(path, "r");
        if (!f) continue;
        while (fgets(line, sizeof line, f)) sscanf(line, "drm_render_minor %u", &minor_got);
        fclose(f);
        snprintf(path, sizeof path, "/sys/class/kfd/kfd/topology/nodes/%s/gpu_id", e->d_name);
        f = fopen(path, "r");
        if (f) { if (fscanf(f, "%u", &id) != 1) id = 0; fclose(f); }
        if (id && minor_got == minor_want) gpu_id = id;
    }
    if (d) closedir(d);
    if (!gpu_id) { printf("lazywr: REFUSED: no KFD node for render minor %u\n", minor_want); return -1; }
    int kfd = open("/dev/kfd", O_RDWR | O_CLOEXEC);
    if (kfd < 0) { perror("lazywr: /dev/kfd"); return -1; }
    struct kfd_ioctl_get_version_args ver;
    memset(&ver, 0, sizeof ver);
    if (ioctl(kfd, AMDKFD_IOC_GET_VERSION, &ver)) { perror("lazywr: GET_VERSION"); return -1; }
    struct kfd_ioctl_acquire_vm_args av = {.drm_fd = (uint32_t)rfd, .gpu_id = gpu_id};
    if (ioctl(kfd, AMDKFD_IOC_ACQUIRE_VM, &av)) { perror("lazywr: ACQUIRE_VM"); return -1; }
    struct kfd_ioctl_set_xnack_mode_args xq = {.xnack_enabled = -1};
    if (ioctl(kfd, AMDKFD_IOC_SET_XNACK_MODE, &xq)) { perror("lazywr: SET_XNACK_MODE query"); return -1; }
    printf("lazywr: KFD %u.%u, gpu_id %u, render minor %u, VM acquired, XNACK before: %d\n", ver.major_version,
           ver.minor_version, gpu_id, minor_want, xq.xnack_enabled);
    struct kfd_ioctl_set_xnack_mode_args xs = {.xnack_enabled = 1};
    if (ioctl(kfd, AMDKFD_IOC_SET_XNACK_MODE, &xs)) {
        printf("lazywr: SET_XNACK_MODE 1 refused: %s\n", strerror(errno));
        return 1;
    }
    xq.xnack_enabled = -1;
    ioctl(kfd, AMDKFD_IOC_SET_XNACK_MODE, &xq);
    printf("lazywr: XNACK now %d\n", xq.xnack_enabled);
    *kfd_out = kfd;
    return 0;
}

int main(int argc, char **argv) {
    const char *arm = NULL;
    uint32_t chunks = 256, nser = 32, groups = 1;
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) submit_flag = 1;
        else if (!strcmp(argv[i], "--arm") && i + 1 < argc) arm = argv[++i];
        else if (!strcmp(argv[i], "--chunks") && i + 1 < argc) chunks = (uint32_t)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--n") && i + 1 < argc) nser = (uint32_t)strtoul(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--groups") && i + 1 < argc) groups = (uint32_t)strtoul(argv[++i], NULL, 0);
        else { arm = NULL; break; }
    }
    const char *arms[] = {"control", "one", "readfirst", "many", "alias", "timing", "novma"};
    int known = 0;
    for (unsigned i = 0; arm && i < sizeof arms / sizeof *arms; ++i) known |= !strcmp(arm, arms[i]);
    if (!known || chunks < 1 || chunks > 512 || nser < 1 || nser > 256 || groups < 1 || groups > 64) {
        fprintf(stderr, "usage: %s --arm control|one|readfirst|many|alias|timing|novma [--chunks 1-512] [--n 1-256] [--groups 1-64] [--submit]\n", argv[0]);
        return 2;
    }
    int rfd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    if (rfd < 0) { perror("lazywr: renderD128"); return 2; }
    uint32_t maj, min;
    if (amdgpu_device_initialize(rfd, &maj, &min, &dev)) { printf("lazywr: REFUSED: device init\n"); return 2; }
    int kfd = -1;
    const int ks = kfd_setup(rfd, &kfd); /* before any BO is mapped in the VM */
    if (!strcmp(arm, "control")) {
        printf("lazywr: RESULT %s (arm control)\n", ks == 1 ? "PASS: XNACK refused, as on a boot without 0004"
                                                       : ks == 0 ? "FAIL: XNACK accepted (is this the 0004 boot?)"
                                                                 : "REFUSED: KFD setup failed");
        return ks == 1 ? 0 : ks == 0 ? 1 : 2;
    }
    if (ks < 0 || (ks != 0 && submit_flag)) { printf("lazywr: REFUSED: XNACK is not on: this arm needs the 0004 boot\n"); return 2; }
    if (ks != 0) printf("lazywr: XNACK off: dry run only (prints the IB)\n");
    if (buf_make(dev, 1 << 20, AMDGPU_GEM_DOMAIN_GTT, 0, &ibb) ||
        buf_make(dev, 4096, AMDGPU_GEM_DOMAIN_VRAM, AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED, &shb) ||
        buf_make(dev, 1 << 20, AMDGPU_GEM_DOMAIN_GTT, 0, &outb)) {
        printf("lazywr: REFUSED: buffers\n");
        return 2;
    }
    memcpy(shb.cpu, bufferclear_gfx10, sizeof bufferclear_gfx10);
    memcpy((uint8_t *)shb.cpu + 256, buffercopy_gfx10, sizeof buffercopy_gfx10);
    const uint64_t sh_clear = shb.va, sh_copy = shb.va + 256;
    amdgpu_bo_handle bos[3] = {ibb.bo, shb.bo, outb.bo};
    if (amdgpu_cs_ctx_create(dev, &ctx) || amdgpu_bo_list_create(dev, 3, bos, NULL, &list)) {
        printf("lazywr: REFUSED: context\n");
        return 2;
    }
    uint32_t *ib = (uint32_t *)ibb.cpu;
    const uint32_t kib = groups;           /* KiB written per store job */
    const uint32_t dws = kib * 256;        /* dwords written per store job */
    int rc = 0;
    char res[256] = "";
    printf("lazywr: arm %s, %s; IB BO %#" PRIx64 ", shaders %#" PRIx64 ", out BO %#" PRIx64 "\n", arm,
           submit_flag ? "SUBMIT" : "dry run (no GPU job)", ibb.va, shb.va, outb.va);

    if (!strcmp(arm, "one")) {
        volatile uint32_t *L = lazy_map(CHUNK);
        if (!L) return 2;
        const long a0 = anon_kib();
        uint32_t n = state(ib, sh_clear);
        n += store_job(ib + n, (uint64_t)(uintptr_t)L, VAL_A, groups);
        const double t = run(pad(ib, n), "store into untouched chunk");
        if (!submit_flag) goto dry;
        if (t < 0) { rc = 3; snprintf(res, sizeof res, "STUCK or submit error (%.0f)", t); goto out; }
        const long a1 = anon_kib();
        const int ok = check(L, dws, VAL_A, "the chunk");
        printf("lazywr: lazy chunk at %p; store job %.0f us; anonymous memory %+ld KiB\n", (void *)L, t, a1 - a0);
        rc = ok ? 0 : 1;
        snprintf(res, sizeof res, "%s: %u KiB stored at an untouched address in %.0f us, %+ld KiB committed", ok ? "PASS" : "FAIL", kib, t, a1 - a0);
    } else if (!strcmp(arm, "readfirst")) {
        volatile uint32_t *L = lazy_map(CHUNK);
        if (!L) return 2;
        memset(outb.cpu, 0xee, kib * 1024);
        const long a0 = anon_kib();
        uint32_t n = state(ib, sh_copy);
        n += copy_job(ib + n, (uint64_t)(uintptr_t)L, outb.va, groups);
        const double t1 = run(pad(ib, n), "copy from an untouched chunk into a BO");
        if (!submit_flag) goto dry;
        if (t1 < 0) { rc = 3; snprintf(res, sizeof res, "STUCK in the read job"); goto out; }
        const long a1 = anon_kib();
        const int zeros = check((volatile uint32_t *)outb.cpu, dws, 0, "the copy (expect zeros)");
        n = state(ib, sh_clear);
        n += store_job(ib + n, (uint64_t)(uintptr_t)L, VAL_A, groups);
        const double t2 = run(pad(ib, n), "then a store into the same chunk");
        if (t2 < 0) { rc = 3; snprintf(res, sizeof res, "STUCK in the store after the read"); goto out; }
        const long a2 = anon_kib();
        const int ok = check(L, dws, VAL_A, "the chunk after the store");
        printf("lazywr: read job %.0f us (+%ld KiB), store job %.0f us (+%ld KiB)\n", t1, a1 - a0, t2, a2 - a1);
        rc = zeros && ok ? 0 : 1;
        snprintf(res, sizeof res, "%s: read %s (%+ld KiB committed by the read), store %s (%+ld KiB)",
                 rc ? "FAIL" : "PASS", zeros ? "zeros" : "NOT zeros", a1 - a0, ok ? "landed" : "MISSING", a2 - a1);
    } else if (!strcmp(arm, "many")) {
        uint8_t *L = lazy_map(CHUNK * chunks);
        if (!L) return 2;
        const long a0 = anon_kib();
        uint32_t n = state(ib, sh_clear);
        for (uint32_t k = 0; k < chunks; ++k) n += store_job(ib + n, (uint64_t)(uintptr_t)(L + k * CHUNK), VAL_A + k, 1);
        const double t = run(pad(ib, n), "one store into each of N untouched chunks");
        if (!submit_flag) goto dry;
        if (t < 0) { rc = 3; snprintf(res, sizeof res, "STUCK"); goto out; }
        const long a1 = anon_kib();
        uint32_t bad = 0;
        for (uint32_t k = 0; k < chunks; ++k) bad += !check((volatile uint32_t *)(L + k * CHUNK), 256, VAL_A + k, "a chunk");
        rc = bad ? 1 : 0;
        snprintf(res, sizeof res, "%s: %u chunks in %.0f us (%.0f us each), %u wrong, %+ld KiB committed (%.0f KiB per chunk)",
                 rc ? "FAIL" : "PASS", chunks, t, t / chunks, bad, a1 - a0, (double)(a1 - a0) / chunks);
    } else if (!strcmp(arm, "alias")) {
        int mfd = memfd_create("lazywr-alias", MFD_CLOEXEC);
        if (mfd < 0 || ftruncate(mfd, (off_t)(2 * CHUNK))) { perror("lazywr: memfd"); return 2; }
        uint8_t *ra = mmap(NULL, 4 * CHUNK, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
        if (ra == MAP_FAILED) return 2;
        uint8_t *A = (uint8_t *)(((uintptr_t)ra + CHUNK - 1) & ~(uintptr_t)(CHUNK - 1));
        uint8_t *B = A + CHUNK;
        if (mmap(A, CHUNK, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_FIXED, mfd, 0) == MAP_FAILED ||
            mmap(B, CHUNK, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_FIXED, mfd, 0) == MAP_FAILED) {
            perror("lazywr: alias maps");
            return 2;
        }
        const long s0 = shmem_kib();
        uint32_t n = state(ib, sh_clear);
        n += store_job(ib + n, (uint64_t)(uintptr_t)A, VAL_A, groups);
        const double t1 = run(pad(ib, n), "store through mapping A");
        if (!submit_flag) goto dry;
        if (t1 < 0) { rc = 3; snprintf(res, sizeof res, "STUCK (store through A)"); goto out; }
        const int okb = check((volatile uint32_t *)B, dws, VAL_A, "the CPU's read through B");
        n = state(ib, sh_clear);
        n += store_job(ib + n, (uint64_t)(uintptr_t)B, VAL_B, groups);
        const double t2 = run(pad(ib, n), "store through mapping B");
        if (t2 < 0) { rc = 3; snprintf(res, sizeof res, "STUCK (store through B)"); goto out; }
        const int oka = check((volatile uint32_t *)A, dws, VAL_B, "the CPU's read through A");
        const long s1 = shmem_kib();
        printf("lazywr: A %p B %p (one memfd page set); jobs %.0f and %.0f us; shared memory %+ld KiB\n", (void *)A, (void *)B, t1, t2, s1 - s0);
        rc = okb && oka ? 0 : 1;
        snprintf(res, sizeof res, "%s: GPU via A -> CPU via B %s; GPU via B -> CPU via A %s", rc ? "FAIL" : "PASS",
                 okb ? "seen" : "NOT SEEN", oka ? "seen" : "NOT SEEN");
    } else if (!strcmp(arm, "timing")) {
        uint8_t *L = lazy_map(CHUNK * (nser + 1));
        if (!L) return 2;
        double tf = 0, tw = 0, tf_max = 0;
        print_ib = 0;
        for (uint32_t k = 0; k <= nser && submit_flag; ++k) { /* k = 0 warms the populated chunk */
            uint32_t n = state(ib, sh_clear);
            n += store_job(ib + n, (uint64_t)(uintptr_t)(L + k * CHUNK), VAL_A + k, 1);
            const double t = run(pad(ib, n), "");
            if (t < 0) { rc = 3; snprintf(res, sizeof res, "STUCK at fault job %u", k); goto out; }
            if (k) { tf += t; if (t > tf_max) tf_max = t; }
        }
        for (uint32_t k = 0; k < nser && submit_flag; ++k) {
            uint32_t n = state(ib, sh_clear);
            n += store_job(ib + n, (uint64_t)(uintptr_t)L, VAL_B, 1);
            const double t = run(pad(ib, n), "");
            if (t < 0) { rc = 3; snprintf(res, sizeof res, "STUCK at warm job %u", k); goto out; }
            tw += t;
        }
        if (!submit_flag) {
            print_ib = 1;
            uint32_t n = state(ib, sh_clear);
            n += store_job(ib + n, (uint64_t)(uintptr_t)L, VAL_A, 1);
            run(pad(ib, n), "one timing job (each job stores 1 KiB into its own chunk)");
            goto dry;
        }
        uint32_t bad = 0;
        for (uint32_t k = 1; k <= nser; ++k) bad += !check((volatile uint32_t *)(L + k * CHUNK), 256, VAL_A + k, "a timing chunk");
        rc = bad ? 1 : 0;
        snprintf(res, sizeof res, "%s: %u jobs into untouched chunks %.0f us each (max %.0f), %u jobs into a populated chunk %.0f us each: a served fault costs ~%.0f us; %u wrong",
                 rc ? "FAIL" : "PASS", nser, tf / nser, tf_max, nser, tw / nser, (tf - tw) / nser, bad);
    } else if (!strcmp(arm, "novma")) {
        uint8_t *L = lazy_map(CHUNK);
        if (!L) return 2;
        munmap(L, CHUNK); /* no VMA here any more */
        uint32_t n = state(ib, sh_clear);
        n += store_job(ib + n, (uint64_t)(uintptr_t)L, VAL_A, groups);
        const double t = run(pad(ib, n), "store to an address with no VMA");
        if (!submit_flag) goto dry;
        if (t < 0) { rc = 3; snprintf(res, sizeof res, "STUCK: an unservable fault hung the job"); goto out; }
        rc = 0;
        snprintf(res, sizeof res, "PASS: the job completed in %.0f us although its store could not be served (expect one kernel page-fault line)", t);
    }
out:
    printf("lazywr: RESULT %s (arm %s)\n", res, arm);
    amdgpu_bo_list_destroy(list);
    amdgpu_cs_ctx_free(ctx);
    close(kfd);
    return rc;
dry:
    printf("lazywr: dry run (no --submit): KFD set up, IB printed, nothing submitted\n");
    close(kfd);
    return 0;
}
