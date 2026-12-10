// BC5 exp 0451 (tag rw451): does the BC-250's CP (gfx1013) run PACKET3_REWIND (0x59) natively?
// SPDX-License-Identifier: GPL-2.0
//
// Standalone, libdrm_amdgpu only. Without --submit it prints the IBs it would send and exits (CLAUDE.md rule 5).
// With --submit it runs, on one ring (--ip gfx|compute, --ring N), these cases, each in a fresh context and buffer:
//   base   REWIND with VALID set at the submit: WRITE_DATA A=1; REWIND(valid); WRITE_DATA B=1; WRITE_DATA C=1.
//          The control: everything lands at once.
//   hold   VALID clear at the submit, the tail already there (B=1). After --hold-ms: A, B, C and the fence are read
//          (a CP that waits has written A only). Then the CPU changes the tail's value to 2 and sets VALID. B=2 means
//          the tail was fetched fresh after VALID; B=1 means the CP ran words it had fetched before.
//   late   VALID clear, the tail a 5-dword NOP placeholder at the submit. After --hold-ms the CPU writes a
//          WRITE_DATA B=3 over the placeholder (body first, header last) and sets VALID. B=3 means words written after
//          the submit ran; B=0 with C=1 means the CP ran the stale NOP.
//   never  VALID clear and never set. The fence is waited for --never-s seconds (default 15, past the kernel's
//          lockup_timeout of 10 s on this box), then A, B, C, the fence's answer and the context's reset state are
//          printed. Expect a ring timeout and a reset in the kernel log if the CP holds.
// --uswc allocates the buffer with AMDGPU_GEM_CREATE_CPU_GTT_USWC (write-combined on the CPU, not snooped).
// --uc (= --mtype uc) maps it on the GPU with AMDGPU_VM_MTYPE_UC; --mtype cc|wc|nc picks another MTYPE (gmc_v10_0_get_vm_pte: the default is MTYPE_NC, cached in GL2,
// so a CP re-read of VALID could hit a stale GL2 line; UC reads memory each time).
// --cases picks and orders them (default base,hold,late; never only when named).
// --ib2 call|chain (u71, 2026-12-08): the case's IB is not submitted itself. call: the submitted IB1 calls it with
//   INDIRECT_BUFFER (the REWIND sits in an IB2). chain: the IB1 calls an 8-dword IB2 that CHAINs to it (rn451's shape:
//   a copied piece chaining to the title's REWIND). Either way the IB1 then writes E=1 (slot at 192): E=1 means the CP
//   came back from the IB2.
// Packet layouts: REWIND, PAL gfx9_plus_merged_f32_pfp_pm4_packets.h PM4_PFP_REWIND (valid bit 31) and
// gfx9_plus_merged_f32_mec_pm4_packets.h PM4_MEC_REWIND; WRITE_DATA 0x37 with DST_SEL 5 (memory) and WR_CONFIRM,
// Mesa src/amd/common/sid.h; padding 0xffff1000 as Mesa pads IBs.
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <emmintrin.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define PKT3(op, cnt) (0xC0000000u | ((uint32_t)(cnt) << 16) | ((uint32_t)(op) << 8))
#define OP_NOP 0x10
#define OP_WRITE_DATA 0x37
#define OP_REWIND 0x59
#define NOP_PAD 0xffff1000u
#define BO_SIZE 65536u
#define IB_OFF 4096u /* bytes; data slots A, B, C at 0, 64, 128 */
#define ROOT_OFF 8192u /* --ib2: the IB1 */
#define MID_OFF 12288u /* --ib2 chain: the IB2 that chains */
#define OP_IB 0x3f

static double now_s(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static void flush(const volatile void *p, size_t n) {
    for (size_t o = 0; o < n; o += 64) _mm_clflush((const void *)((const char *)p + o));
    _mm_mfence();
}

struct T {
    amdgpu_device_handle dev;
    unsigned ip, ring;
    int submit, hold_ms, never_s, uswc;
    uint32_t mtype; /* 0: default; else AMDGPU_VM_MTYPE_* */
    int ib2;        /* 0: none; 1: call; 2: chain */
};

struct Case {
    amdgpu_context_handle ctx;
    amdgpu_bo_handle bo;
    amdgpu_va_handle vah;
    amdgpu_bo_list_handle list;
    uint64_t va;
    volatile uint32_t *cpu;
    uint32_t n;               /* IB dwords */
    uint32_t rw_at, tail_at;  /* dword index of REWIND's dword 1, and of the tail packet */
    uint64_t seq;
    uint64_t sub_va; uint32_t sub_n; /* the IB submitted (--ib2) */
};

static int wd(uint32_t *ib, uint32_t i, uint64_t va, uint32_t v) {
    ib[i++] = PKT3(OP_WRITE_DATA, 3);
    ib[i++] = (5u << 8) | (1u << 20); /* DST_SEL memory, WR_CONFIRM, ENGINE_SEL ME */
    ib[i++] = (uint32_t)va;
    ib[i++] = (uint32_t)(va >> 32);
    ib[i++] = v;
    return (int)i;
}

/* Fills the IB: WRITE_DATA A=1; REWIND(valid); tail (WRITE_DATA B=tail_v, or a 5-dword NOP if tail_v == 0); WRITE_DATA C=1. */
static void build(struct Case *c, uint32_t *ib, int valid, uint32_t tail_v) {
    uint32_t i = 0;
    i = (uint32_t)wd(ib, i, c->va + 0, 1);
    ib[i++] = PKT3(OP_REWIND, 0);
    c->rw_at = i;
    ib[i++] = valid ? 0x80000000u : 0u;
    c->tail_at = i;
    if (tail_v != 0) i = (uint32_t)wd(ib, i, c->va + 64, tail_v);
    else { ib[i++] = PKT3(OP_NOP, 3); ib[i++] = 0; ib[i++] = 0; ib[i++] = 0; ib[i++] = 0; }
    i = (uint32_t)wd(ib, i, c->va + 128, 1);
    while (i & 7u) ib[i++] = NOP_PAD;
    c->n = i;
}

static int setup(struct T *t, struct Case *c) {
    memset(c, 0, sizeof *c);
    int r = amdgpu_cs_ctx_create(t->dev, &c->ctx);
    if (r) { fprintf(stderr, "rw451: ctx_create %d\n", r); return r; }
    struct amdgpu_bo_alloc_request req = {.alloc_size = BO_SIZE, .phys_alignment = 4096, .preferred_heap = AMDGPU_GEM_DOMAIN_GTT, .flags = t->uswc ? AMDGPU_GEM_CREATE_CPU_GTT_USWC : 0};
    if ((r = amdgpu_bo_alloc(t->dev, &req, &c->bo))) { fprintf(stderr, "rw451: bo_alloc %d\n", r); return r; }
    void *p = NULL;
    if ((r = amdgpu_bo_cpu_map(c->bo, &p))) { fprintf(stderr, "rw451: cpu_map %d\n", r); return r; }
    c->cpu = (volatile uint32_t *)p;
    memset(p, 0, BO_SIZE);
    if ((r = amdgpu_va_range_alloc(t->dev, amdgpu_gpu_va_range_general, BO_SIZE, 4096, 0, &c->va, &c->vah, 0))) { fprintf(stderr, "rw451: va_range_alloc %d\n", r); return r; }
    if (t->mtype) r = amdgpu_bo_va_op_raw(t->dev, c->bo, 0, BO_SIZE, c->va, AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE | AMDGPU_VM_PAGE_EXECUTABLE | t->mtype, AMDGPU_VA_OP_MAP);
    else r = amdgpu_bo_va_op(c->bo, 0, BO_SIZE, c->va, 0, AMDGPU_VA_OP_MAP);
    if (r) { fprintf(stderr, "rw451: va_op map %d\n", r); return r; }
    if ((r = amdgpu_bo_list_create(t->dev, 1, &c->bo, NULL, &c->list))) { fprintf(stderr, "rw451: bo_list_create %d\n", r); return r; }
    return 0;
}

static void teardown(struct Case *c) {
    if (c->list) amdgpu_bo_list_destroy(c->list);
    if (c->va) amdgpu_bo_va_op(c->bo, 0, BO_SIZE, c->va, 0, AMDGPU_VA_OP_UNMAP);
    if (c->vah) amdgpu_va_range_free(c->vah);
    if (c->cpu) amdgpu_bo_cpu_unmap(c->bo);
    if (c->bo) amdgpu_bo_free(c->bo);
    if (c->ctx) amdgpu_cs_ctx_free(c->ctx);
}

static int submit(struct T *t, struct Case *c) {
    struct amdgpu_cs_ib_info ib = {.ib_mc_address = c->sub_va ? c->sub_va : c->va + IB_OFF, .size = c->sub_va ? c->sub_n : c->n};
    struct amdgpu_cs_request req = {.ip_type = t->ip, .ring = t->ring, .resources = c->list, .number_of_ibs = 1, .ibs = &ib};
    flush(c->cpu, BO_SIZE);
    int r = amdgpu_cs_submit(c->ctx, 0, &req, 1);
    c->seq = req.seq_no;
    return r;
}

/* 1 signalled, 0 not yet, <0 error */
static int fence(struct T *t, struct Case *c, uint64_t timeout_ns) {
    struct amdgpu_cs_fence f = {.context = c->ctx, .ip_type = t->ip, .ip_instance = 0, .ring = t->ring, .fence = c->seq};
    uint32_t expired = 0;
    int r = amdgpu_cs_query_fence_status(&f, timeout_ns, 0, &expired);
    return r ? r : (expired ? 1 : 0);
}

static void state(const char *ring, const char *cs, const char *when, struct Case *c, int f, double t) {
    flush(c->cpu, 256);
    printf("rw451: ring=%s case=%s %s t=%.3f A=%u B=%u C=%u E=%u fence=%d\n", ring, cs, when, t, c->cpu[0], c->cpu[16], c->cpu[32], c->cpu[48], f);
    fflush(stdout);
}

/* polls B (and the fence) until B changes from b0 or timeout; returns seconds waited, -1 on timeout */
static double poll_b(struct T *t, struct Case *c, uint32_t b0, double tmo) {
    (void)t;
    double t0 = now_s();
    for (;;) {
        _mm_clflush((const void *)&c->cpu[16]);
        _mm_mfence();
        if (c->cpu[16] != b0) return now_s() - t0;
        if (now_s() - t0 > tmo) return -1;
        struct timespec ts = {0, 100000}; /* 0.1 ms */
        nanosleep(&ts, NULL);
    }
}

static void dump(const char *cs, struct Case *c, const uint32_t *ib) {
    printf("rw451: case=%s IB %u dwords (REWIND dword 1 at %u, tail at %u):", cs, c->n, c->rw_at, c->tail_at);
    for (uint32_t i = 0; i < c->n; ++i) printf(" %08x", ib[i]);
    printf("\n");
}

static void run_case(struct T *t, const char *cs) {
    const char *ring = t->ip == AMDGPU_HW_IP_GFX ? "gfx" : "compute";
    struct Case c;
    uint32_t ibw[64];
    int is_base = !strcmp(cs, "base"), is_hold = !strcmp(cs, "hold"), is_late = !strcmp(cs, "late"), is_never = !strcmp(cs, "never");
    if (!is_base && !is_hold && !is_late && !is_never) { fprintf(stderr, "rw451: unknown case %s\n", cs); return; }
    if (!t->submit) {
        memset(&c, 0, sizeof c);
        c.va = 0x100000000ull;
        build(&c, ibw, is_base, is_late ? 0 : 1);
        dump(cs, &c, ibw);
        return;
    }
    if (setup(t, &c)) { teardown(&c); return; }
    build(&c, ibw, is_base, is_late ? 0 : 1);
    memcpy((void *)((char *)c.cpu + IB_OFF), ibw, c.n * 4);
    dump(cs, &c, ibw);
    if (t->ib2) { /* u71: the case's IB as an IB2, called or chained to */
        uint32_t rt[16], i = 0;
        const uint64_t tgt = t->ib2 == 1 ? c.va + IB_OFF : c.va + MID_OFF;
        const uint32_t tn = t->ib2 == 1 ? c.n : 8;
        if (t->ib2 == 2) {
            uint32_t mid[8], j = 0;
            mid[j++] = PKT3(OP_IB, 2);
            mid[j++] = (uint32_t)(c.va + IB_OFF);
            mid[j++] = (uint32_t)((c.va + IB_OFF) >> 32) & 0xffffu;
            mid[j++] = c.n | (1u << 20) | (1u << 23); /* CHAIN, VALID */
            while (j < 8) mid[j++] = NOP_PAD;
            memcpy((void *)((char *)c.cpu + MID_OFF), mid, sizeof mid);
        }
        rt[i++] = PKT3(OP_IB, 2);
        rt[i++] = (uint32_t)tgt;
        rt[i++] = (uint32_t)(tgt >> 32) & 0xffffu;
        rt[i++] = tn | (1u << 23); /* VALID, a call */
        i = (uint32_t)wd(rt, i, c.va + 192, 1);
        while (i & 7u) rt[i++] = NOP_PAD;
        memcpy((void *)((char *)c.cpu + ROOT_OFF), rt, i * 4);
        c.sub_va = c.va + ROOT_OFF, c.sub_n = i;
        printf("rw451: --ib2 %s: IB1 at +%u (%u dwords) -> %s\n", t->ib2 == 1 ? "call" : "chain", ROOT_OFF, i, t->ib2 == 1 ? "the case's IB as IB2" : "an IB2 that CHAINs to the case's IB");
    }
    volatile uint32_t *ib = (volatile uint32_t *)((char *)c.cpu + IB_OFF);
    double t0 = now_s();
    int r = submit(t, &c);
    printf("rw451: ring=%s case=%s submitted rc=%d seq=%llu\n", ring, cs, r, (unsigned long long)c.seq);
    if (r) { teardown(&c); return; }
    if (is_base) {
        int f = fence(t, &c, 2000000000ull);
        state(ring, cs, "after the fence", &c, f, now_s() - t0);
    } else if (is_hold || is_late) {
        struct timespec ts = {t->hold_ms / 1000, (t->hold_ms % 1000) * 1000000L};
        nanosleep(&ts, NULL);
        state(ring, cs, "before VALID", &c, fence(t, &c, 0), now_s() - t0);
        if (is_hold) {
            ib[c.tail_at + 4] = 2; /* the WRITE_DATA's value */
        } else {
            uint32_t w[5];
            wd(w, 0, c.va + 64, 3);
            for (int k = 4; k >= 1; --k) ib[c.tail_at + k] = w[k];
            flush(&ib[c.tail_at], 20);
            ib[c.tail_at] = w[0];
        }
        flush(&ib[c.tail_at], 20);
        double tv = now_s();
        ib[c.rw_at] = 0x80000000u;
        flush(&ib[c.rw_at], 4);
        double dt = poll_b(t, &c, 0, 2.0);
        int f = fence(t, &c, 2000000000ull);
        printf("rw451: ring=%s case=%s VALID set at t=%.3f; B changed %s%.6f s after it\n", ring, cs, tv - t0, dt < 0 ? "NOT within 2 s (" : "", dt);
        state(ring, cs, "after VALID", &c, f, now_s() - t0);
    } else {
        double tw = 0;
        int f = 0;
        while ((tw = now_s() - t0) < t->never_s) {
            f = fence(t, &c, 500000000ull);
            if (f != 0) break;
        }
        state(ring, cs, f == 1 ? "fence signalled" : f == 0 ? "fence still open" : "fence error", &c, f, now_s() - t0);
        uint64_t flags = 0;
        int rr = amdgpu_cs_query_reset_state2(c.ctx, &flags);
        printf("rw451: ring=%s case=never reset_state2 rc=%d flags=0x%llx (RESET %d, GUILTY %d)\n", ring, rr, (unsigned long long)flags,
               (int)!!(flags & AMDGPU_CTX_QUERY2_FLAGS_RESET), (int)!!(flags & AMDGPU_CTX_QUERY2_FLAGS_GUILTY));
    }
    fflush(stdout);
    teardown(&c);
}

int main(int argc, char **argv) {
    struct T t = {.ip = AMDGPU_HW_IP_GFX, .ring = 0, .submit = 0, .hold_ms = 200, .never_s = 15};
    const char *cases = "base,hold,late", *node = "/dev/dri/renderD128";
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--submit")) t.submit = 1;
        else if (!strcmp(argv[i], "--ip") && i + 1 < argc) { ++i; t.ip = !strcmp(argv[i], "compute") ? AMDGPU_HW_IP_COMPUTE : AMDGPU_HW_IP_GFX; }
        else if (!strcmp(argv[i], "--ring") && i + 1 < argc) t.ring = (unsigned)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--hold-ms") && i + 1 < argc) t.hold_ms = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--never-s") && i + 1 < argc) t.never_s = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--uswc")) t.uswc = 1;
        else if (!strcmp(argv[i], "--ib2") && i + 1 < argc) { ++i; t.ib2 = !strcmp(argv[i], "call") ? 1 : !strcmp(argv[i], "chain") ? 2 : 0; }
        else if (!strcmp(argv[i], "--uc")) t.mtype = AMDGPU_VM_MTYPE_UC;
        else if (!strcmp(argv[i], "--mtype") && i + 1 < argc) { ++i; t.mtype = !strcmp(argv[i], "uc") ? AMDGPU_VM_MTYPE_UC : !strcmp(argv[i], "cc") ? AMDGPU_VM_MTYPE_CC : !strcmp(argv[i], "wc") ? AMDGPU_VM_MTYPE_WC : !strcmp(argv[i], "nc") ? AMDGPU_VM_MTYPE_NC : 0; }
        else if (!strcmp(argv[i], "--cases") && i + 1 < argc) cases = argv[++i];
        else if (!strcmp(argv[i], "--node") && i + 1 < argc) node = argv[++i];
        else { fprintf(stderr, "usage: rw451 [--submit] [--uswc] [--uc | --mtype nc|uc|cc|wc] [--ip gfx|compute] [--ring N] [--hold-ms N] [--never-s N] [--cases base,hold,late,never] [--node PATH]\n"); return 2; }
    }
    if (t.submit) {
        int fd = open(node, O_RDWR | O_CLOEXEC);
        if (fd < 0) { perror("rw451: open"); return 1; }
        uint32_t maj = 0, min = 0;
        int r = amdgpu_device_initialize(fd, &maj, &min, &t.dev);
        if (r) { fprintf(stderr, "rw451: device_initialize %d\n", r); return 1; }
        printf("rw451: %s ring %u, hold %d ms, never %d s, cases %s, buffer %s%s (drm %u.%u)\n", t.ip == AMDGPU_HW_IP_GFX ? "gfx" : "compute", t.ring, t.hold_ms, t.never_s, cases,
               t.uswc ? "GTT USWC" : "GTT cached", t.mtype == AMDGPU_VM_MTYPE_UC ? ", GPU mapping MTYPE_UC" : t.mtype == AMDGPU_VM_MTYPE_CC ? ", GPU mapping MTYPE_CC" : t.mtype == AMDGPU_VM_MTYPE_WC ? ", GPU mapping MTYPE_WC" : t.mtype == AMDGPU_VM_MTYPE_NC ? ", GPU mapping MTYPE_NC (explicit)" : ", GPU mapping default (MTYPE_NC)", maj, min);
    } else {
        printf("rw451: dry run (no --submit): the IBs only\n");
    }
    char buf[256];
    snprintf(buf, sizeof buf, "%s", cases);
    for (char *s = strtok(buf, ","); s; s = strtok(NULL, ",")) run_case(&t, s);
    if (t.dev) amdgpu_device_deinitialize(t.dev);
    return 0;
}
