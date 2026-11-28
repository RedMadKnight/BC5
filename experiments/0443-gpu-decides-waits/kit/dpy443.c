// SPDX-License-Identifier: GPL-2.0
// BC5 exp 0443, section 33.46: the flip without Vulkan, first step (README 33.45, way 1), title-free.
// A Wayland client of the running compositor using libwayland-client and libdrm_amdgpu only (no Vulkan, no EGL).
//   default (list): the globals and versions; zwp_linux_dmabuf_v1's default feedback (main device, every tranche with
//     its flags, SCANOUT marked, formats as fourcc + modifier); wp_presentation's clock; the presence and version of
//     wp_linux_drm_syncobj_manager_v1, wp_fifo_manager_v1, wp_commit_timing_manager_v1, wp_tearing_control_manager_v1,
//     wp_drm_lease_device_v1, xdg_wm_base. Nothing is shown on screen, no GPU work.
//   --show: a fullscreen xdg_toplevel; two amdgpu BOs of the configured size, XRGB8888 LINEAR (or --modifier), filled
//     from the CPU with a generated pattern only: two nearly equal dim greys (0x101010, 0x121212, so the alternation
//     does not flicker in front of whoever sits at the box) and a small marker in the top-left corner (a 24x24 square
//     at 0x404040, left in one buffer and right in the other, so a stuck frame can be told apart in a photo);
//     wrapped by linux-dmabuf; Esc or a mouse click closes the window (it also ends by itself); then
//       phase A: --frames N commits paced by wl_surface.frame callbacks, each with wp_presentation feedback
//       phase B: for each T in 8 4 2 1 0.5 ms, --trials M commits each placed T ms before a predicted vblank
//                (last presented + 2 refreshes); a hit = presented within half a refresh of the target
//     prints the refresh period, the share of zero_copy (direct scanout), the jitter of `presented` against seq, the
//     hit rate per T and the deadline (the smallest T with at least 90 % hits).
//   No command submission: the buffers are filled by the CPU (CLAUDE.md rule 5 does not apply; --show is still off by
//   default). Needs WAYLAND_DISPLAY; if unset, the first wayland-* socket in XDG_RUNTIME_DIR is used.
//   --size WxH (README 33.51): the two buffers are WxH and wp_viewporter scales them to the fullscreen size (does KWin scan
//     out a scaled buffer, or composite it).
//   --subsurface (33.51): the dmabufs go on a desynchronised wl_subsurface that covers a fullscreen toplevel whose own
//     buffer is one black dmabuf, attached once (does KWin still scan out the child).
//   --timer [--rr PRIO] [--samples N] (33.51): no Wayland, no GPU: clock_nanosleep (TIMER_ABSTIME, CLOCK_MONOTONIC) to
//     1 ms before each point of a 60 Hz grid, the lateness distribution; --rr asks rtkit (busctl) for SCHED_RR at PRIO
//     with RLIMIT_RTTIME soft 20 ms, hard 200 ms (the patch's exp 0429 R values); run it through systemd-run --user --scope
//     so that rtkit's polkit check passes (LESSONS R65).
//   --format xr24|xb24|xr30|xb30 (33.52): the buffers' DRM fourcc; xb30 is the third title's 0x8100000022000000
//     (A2B10G10R10, R in the low bits), xb24 its 0x8000000022000000 (R8G8B8A8); the greys are the same in every format.
//   --domain udmabuf (33.52): the buffers are a memfd's pages turned into a dma-buf by /dev/udmabuf, BC5's own path for
//     guest direct memory (backend direct.cpp import_memfd); filled by the CPU, flushed with clflush before the hand-over.
// Protocols (wayland-protocols): stable/presentation-time, stable/xdg-shell, unstable/linux-dmabuf (v4 feedback),
// stable/viewporter.
// Build: see kit/x443d.sh (wayland-scanner client headers + private code, then gcc with -lwayland-client).
#define _GNU_SOURCE
#include "linux-dmabuf-unstable-v1-client-protocol.h"
#include "presentation-time-client-protocol.h"
#include "viewporter-client-protocol.h"
#include "xdg-shell-client-protocol.h"
#include <amdgpu.h>
#include <amdgpu_drm.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <math.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <x86intrin.h>
#if __has_include(<linux/udmabuf.h>)
#include <linux/udmabuf.h>
#else /* the UAPI of include/uapi/linux/udmabuf.h, for a host without kernel headers */
#include <linux/ioctl.h>
#include <linux/types.h>
#define UDMABUF_FLAGS_CLOEXEC 0x01
struct udmabuf_create { __u32 memfd; __u32 flags; __u64 offset; __u64 size; };
#define UDMABUF_CREATE _IOW('u', 0x42, struct udmabuf_create)
#endif
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/stat.h>
#include <sys/sysmacros.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>

#define FOURCC(a, b, c, d) ((uint32_t)(a) | ((uint32_t)(b) << 8) | ((uint32_t)(c) << 16) | ((uint32_t)(d) << 24))
#define FMT_XRGB8888 FOURCC('X', 'R', '2', '4')
#define FMT_XBGR8888 FOURCC('X', 'B', '2', '4')
#define FMT_XRGB2101010 FOURCC('X', 'R', '3', '0')
#define FMT_XBGR2101010 FOURCC('X', 'B', '3', '0')
#define MOD_LINEAR 0ull

static struct wl_compositor *compositor;
static struct xdg_wm_base *wm;
static struct zwp_linux_dmabuf_v1 *dmabuf;
static uint32_t dmabuf_ver;
static struct wp_presentation *presentation;
static struct wl_seat *seat;
static struct wp_viewporter *viewporter;
static struct wl_subcompositor *subcomp;
static uint32_t pres_clock = 0xffffffffu;

/* ---- the registry ---- */
static const char *watched[] = {"zwp_linux_dmabuf_v1", "wp_presentation", "wp_linux_drm_syncobj_manager_v1", "wp_fifo_manager_v1",
                                "wp_commit_timing_manager_v1", "wp_tearing_control_manager_v1", "wp_drm_lease_device_v1",
                                "xdg_wm_base", "wl_compositor", "wp_viewporter", "wl_subcompositor"};
static uint32_t watched_ver[sizeof watched / sizeof *watched];
static int show_all = 1;
static void reg_global(void *d, struct wl_registry *r, uint32_t name, const char *iface, uint32_t ver) {
    (void)d;
    if (show_all) printf("dpy443: global %3u %-48s v%u\n", name, iface, ver);
    for (size_t i = 0; i < sizeof watched / sizeof *watched; ++i)
        if (!strcmp(iface, watched[i]) && ver > watched_ver[i]) watched_ver[i] = ver;
    if (!strcmp(iface, "wl_compositor")) compositor = wl_registry_bind(r, name, &wl_compositor_interface, ver < 4 ? ver : 4);
    else if (!strcmp(iface, "xdg_wm_base")) wm = wl_registry_bind(r, name, &xdg_wm_base_interface, 1);
    else if (!strcmp(iface, "zwp_linux_dmabuf_v1") && ver >= 4) {
        dmabuf_ver = ver < 5 ? ver : 5;
        dmabuf = wl_registry_bind(r, name, &zwp_linux_dmabuf_v1_interface, dmabuf_ver);
    } else if (!strcmp(iface, "wp_presentation")) presentation = wl_registry_bind(r, name, &wp_presentation_interface, 1);
    else if (!strcmp(iface, "wl_seat") && !seat) seat = wl_registry_bind(r, name, &wl_seat_interface, 1);
    else if (!strcmp(iface, "wp_viewporter")) viewporter = wl_registry_bind(r, name, &wp_viewporter_interface, 1);
    else if (!strcmp(iface, "wl_subcompositor")) subcomp = wl_registry_bind(r, name, &wl_subcompositor_interface, 1);
}
static void reg_remove(void *d, struct wl_registry *r, uint32_t name) { (void)d; (void)r; (void)name; }
static const struct wl_registry_listener reg_l = {reg_global, reg_remove};

static void pres_clock_id(void *d, struct wp_presentation *p, uint32_t clk) { (void)d; (void)p; pres_clock = clk; }
static const struct wp_presentation_listener pres_l = {pres_clock_id};

/* ---- linux-dmabuf default feedback ---- */
struct fmtmod { uint32_t format, pad; uint64_t modifier; };
static struct fmtmod *table;
static size_t table_n;
static uint32_t tr_flags;
static int tr_index;
static int fb_done;
static int have_scanout_xr24_linear, have_any_xr24_linear;
static uint64_t want_mod = MOD_LINEAR;
static uint32_t want_fmt = FMT_XRGB8888;
static int scanout_has_want, any_has_want;
static void fmt_name(uint32_t f, char *o) {
    for (int i = 0; i < 4; ++i) { const char c = (char)((f >> (8 * i)) & 0xff); o[i] = c >= 32 && c < 127 ? c : '?'; }
    o[4] = 0;
}
static void fb_done_ev(void *d, struct zwp_linux_dmabuf_feedback_v1 *f) { (void)d; (void)f; fb_done = 1; printf("dpy443: dmabuf feedback done\n"); }
static void fb_table(void *d, struct zwp_linux_dmabuf_feedback_v1 *f, int32_t fd, uint32_t size) {
    (void)d; (void)f;
    void *m = mmap(NULL, size, PROT_READ, MAP_PRIVATE, fd, 0);
    close(fd);
    if (m == MAP_FAILED) { printf("dpy443: format table mmap failed\n"); return; }
    table = m;
    table_n = size / sizeof *table;
    printf("dpy443: dmabuf format table: %zu (format, modifier) pairs\n", table_n);
}
static void print_dev(const char *what, struct wl_array *a) {
    dev_t dev = 0;
    if (a->size >= sizeof dev) memcpy(&dev, a->data, sizeof dev);
    printf("dpy443: dmabuf %s: %u:%u\n", what, major(dev), minor(dev));
}
static void fb_main(void *d, struct zwp_linux_dmabuf_feedback_v1 *f, struct wl_array *dev) { (void)d; (void)f; print_dev("main device", dev); }
static uint16_t tr_ix[65536];
static size_t tr_n;
/* a tranche is printed at tranche_done: its flags and formats may come in either order before it */
static void fb_tr_done(void *d, struct zwp_linux_dmabuf_feedback_v1 *f) {
    (void)d; (void)f;
    const int scan = (tr_flags & ZWP_LINUX_DMABUF_FEEDBACK_V1_TRANCHE_FLAGS_SCANOUT) != 0;
    printf("dpy443: tranche %d%s (flags 0x%x): %zu entries\n", tr_index, scan ? " SCANOUT" : "", tr_flags, tr_n);
    for (size_t i = 0; i < tr_n; ++i) {
        if (!table || tr_ix[i] >= table_n) continue;
        char nm[5];
        fmt_name(table[tr_ix[i]].format, nm);
        printf("dpy443:   tranche %d%s %s 0x%016" PRIx64 "\n", tr_index, scan ? " SCANOUT" : "", nm, table[tr_ix[i]].modifier);
        if (table[tr_ix[i]].format == FMT_XRGB8888 && table[tr_ix[i]].modifier == MOD_LINEAR) {
            have_any_xr24_linear = 1;
            if (scan) have_scanout_xr24_linear = 1;
        }
        if (scan && table[tr_ix[i]].format == want_fmt && table[tr_ix[i]].modifier == want_mod) scanout_has_want = 1;
        if (table[tr_ix[i]].format == want_fmt && table[tr_ix[i]].modifier == want_mod) any_has_want = 1;
    }
    ++tr_index;
    tr_flags = 0;
    tr_n = 0;
}
static void fb_tr_target(void *d, struct zwp_linux_dmabuf_feedback_v1 *f, struct wl_array *dev) {
    (void)d; (void)f;
    char w[64];
    snprintf(w, sizeof w, "tranche %d target device", tr_index);
    print_dev(w, dev);
}
static void fb_tr_formats(void *d, struct zwp_linux_dmabuf_feedback_v1 *f, struct wl_array *idx) {
    (void)d; (void)f;
    const uint16_t *ix = idx->data;
    const size_t n = idx->size / sizeof *ix;
    for (size_t i = 0; i < n && tr_n < sizeof tr_ix / sizeof *tr_ix; ++i) tr_ix[tr_n++] = ix[i];
}
static void fb_tr_flags(void *d, struct zwp_linux_dmabuf_feedback_v1 *f, uint32_t flags) { (void)d; (void)f; tr_flags = flags; }
static const struct zwp_linux_dmabuf_feedback_v1_listener fb_l = {
    .done = fb_done_ev, .format_table = fb_table, .main_device = fb_main, .tranche_done = fb_tr_done,
    .tranche_target_device = fb_tr_target, .tranche_formats = fb_tr_formats, .tranche_flags = fb_tr_flags};

/* ---- the window ---- */
static int cfg_w, cfg_h, configured, closed;
static void wm_ping(void *d, struct xdg_wm_base *b, uint32_t s) { (void)d; xdg_wm_base_pong(b, s); }
static const struct xdg_wm_base_listener wm_l = {wm_ping};
static void xs_configure(void *d, struct xdg_surface *s, uint32_t serial) { (void)d; xdg_surface_ack_configure(s, serial); configured = 1; }
static const struct xdg_surface_listener xs_l = {xs_configure};
static void tl_configure(void *d, struct xdg_toplevel *t, int32_t w, int32_t h, struct wl_array *st) {
    (void)d; (void)t; (void)st;
    if (w > 0 && h > 0) { cfg_w = w; cfg_h = h; }
}
static void tl_close(void *d, struct xdg_toplevel *t) { (void)d; (void)t; closed = 1; }
/* xdg_wm_base is bound at version 1: configure_bounds (v4) and wm_capabilities (v5) are never sent */
static const struct xdg_toplevel_listener tl_l = {.configure = tl_configure, .close = tl_close};

/* ---- the way out: Esc or a mouse click (wl_seat bound at version 1: only the v1 events are sent) ---- */
static int user_closed;
static void kb_keymap(void *d, struct wl_keyboard *k, uint32_t f, int32_t fd, uint32_t sz) { (void)d; (void)k; (void)f; (void)sz; close(fd); }
static void kb_enter(void *d, struct wl_keyboard *k, uint32_t s, struct wl_surface *w, struct wl_array *a) { (void)d; (void)k; (void)s; (void)w; (void)a; }
static void kb_leave(void *d, struct wl_keyboard *k, uint32_t s, struct wl_surface *w) { (void)d; (void)k; (void)s; (void)w; }
static void kb_key(void *d, struct wl_keyboard *k, uint32_t s, uint32_t t, uint32_t key, uint32_t st) {
    (void)d; (void)k; (void)s; (void)t;
    if (key == 1 /* evdev KEY_ESC, linux/input-event-codes.h */ && st == WL_KEYBOARD_KEY_STATE_PRESSED) user_closed = closed = 1;
}
static void kb_mods(void *d, struct wl_keyboard *k, uint32_t s, uint32_t a, uint32_t b, uint32_t c, uint32_t g) { (void)d; (void)k; (void)s; (void)a; (void)b; (void)c; (void)g; }
static const struct wl_keyboard_listener kb_l = {.keymap = kb_keymap, .enter = kb_enter, .leave = kb_leave, .key = kb_key, .modifiers = kb_mods};
static void pt_enter(void *d, struct wl_pointer *p, uint32_t s, struct wl_surface *w, wl_fixed_t x, wl_fixed_t y) { (void)d; (void)p; (void)s; (void)w; (void)x; (void)y; }
static void pt_leave(void *d, struct wl_pointer *p, uint32_t s, struct wl_surface *w) { (void)d; (void)p; (void)s; (void)w; }
static void pt_motion(void *d, struct wl_pointer *p, uint32_t t, wl_fixed_t x, wl_fixed_t y) { (void)d; (void)p; (void)t; (void)x; (void)y; }
static void pt_button(void *d, struct wl_pointer *p, uint32_t s, uint32_t t, uint32_t b, uint32_t st) {
    (void)d; (void)p; (void)s; (void)t; (void)b;
    if (st == WL_POINTER_BUTTON_STATE_PRESSED) user_closed = closed = 1;
}
static void pt_axis(void *d, struct wl_pointer *p, uint32_t t, uint32_t a, wl_fixed_t v) { (void)d; (void)p; (void)t; (void)a; (void)v; }
static const struct wl_pointer_listener pt_l = {.enter = pt_enter, .leave = pt_leave, .motion = pt_motion, .button = pt_button, .axis = pt_axis};

/* ---- presentation feedback per commit ---- */
struct rec { int got, discarded; uint64_t t_ns, seq, c_ns; uint32_t refresh, flags; };
static void pf_sync(void *d, struct wp_presentation_feedback *f, struct wl_output *o) { (void)d; (void)f; (void)o; }
static void pf_presented(void *d, struct wp_presentation_feedback *f, uint32_t sh, uint32_t sl, uint32_t ns, uint32_t refresh,
                         uint32_t qh, uint32_t ql, uint32_t flags) {
    struct rec *r = d;
    r->t_ns = (((uint64_t)sh << 32) | sl) * 1000000000ull + ns;
    r->seq = ((uint64_t)qh << 32) | ql;
    r->refresh = refresh;
    r->flags = flags;
    r->got = 1;
    wp_presentation_feedback_destroy(f);
}
static void pf_discarded(void *d, struct wp_presentation_feedback *f) {
    struct rec *r = d;
    r->discarded = 1;
    r->got = 1;
    wp_presentation_feedback_destroy(f);
}
static const struct wp_presentation_feedback_listener pf_l = {.sync_output = pf_sync, .presented = pf_presented, .discarded = pf_discarded};
static int frame_done;
static void cb_done(void *d, struct wl_callback *cb, uint32_t t) { (void)d; (void)t; frame_done = 1; wl_callback_destroy(cb); }
static const struct wl_callback_listener cb_l = {cb_done};
static int released[3] = {1, 1, 1};
static void buf_release(void *d, struct wl_buffer *b) { (void)b; released[(intptr_t)d] = 1; }
static const struct wl_buffer_listener buf_l = {buf_release};

static uint64_t now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ull + (uint64_t)t.tv_nsec;
}
static void sleep_until(uint64_t ns) {
    struct timespec t = {(time_t)(ns / 1000000000ull), (long)(ns % 1000000000ull)};
    while (clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL) == EINTR) {}
}

static void find_socket(void) {
    if (getenv("WAYLAND_DISPLAY")) return;
    const char *rd = getenv("XDG_RUNTIME_DIR");
    if (!rd) return;
    DIR *dir = opendir(rd);
    if (!dir) return;
    struct dirent *e;
    while ((e = readdir(dir))) {
        if (strncmp(e->d_name, "wayland-", 8) || strstr(e->d_name, ".lock")) continue;
        setenv("WAYLAND_DISPLAY", e->d_name, 1);
        printf("dpy443: WAYLAND_DISPLAY unset: using %s/%s\n", rd, e->d_name);
        break;
    }
    closedir(dir);
}

/* ---- --timer: the present thread's sleep overshoot, title-free ---- */
static int cmp_i64(const void *a, const void *b) {
    const int64_t x = *(const int64_t *)a, y = *(const int64_t *)b;
    return x < y ? -1 : x > y;
}
static int run_timer(int samples, int rr) {
    const pid_t tid = (pid_t)syscall(SYS_gettid);
    if (rr) {
        struct rlimit rl = {20000, 200000}; /* us: the patch's exp 0429 R kSoftUs / kHardUs; rtkit wants a hard limit */
        if (setrlimit(RLIMIT_RTTIME, &rl)) printf("dpy443: setrlimit RLIMIT_RTTIME failed: %s\n", strerror(errno));
        char cmd[256];
        snprintf(cmd, sizeof cmd,
                 "busctl --system call org.freedesktop.RealtimeKit1 /org/freedesktop/RealtimeKit1 org.freedesktop.RealtimeKit1 "
                 "MakeThreadRealtimeWithPID ttu %d %d %d",
                 (int)getpid(), (int)tid, rr);
        const int rc = system(cmd);
        printf("dpy443: rtkit request (prio %d) rc %d\n", rr, rc);
    }
    struct sched_param sp;
    const int pol = sched_getscheduler(0);
    sched_getparam(0, &sp);
    printf("dpy443: timer thread %d: policy %s prio %d\n", (int)tid, pol == SCHED_RR ? "SCHED_RR" : pol == SCHED_FIFO ? "SCHED_FIFO" : pol == SCHED_OTHER ? "SCHED_OTHER" : "other", sp.sched_priority);
    if (rr && pol != SCHED_RR) { printf("dpy443: REFUSED: --rr asked, the thread is not SCHED_RR (run through systemd-run --user --scope)\n"); return 2; }
    int64_t *late = calloc((size_t)samples, sizeof *late);
    if (!late) return 2;
    const uint64_t R = 16666667ull, lead = 1000000ull;
    const uint64_t t0 = (now_ns() / R + 2) * R;
    for (int k = 0; k < samples; ++k) {
        const uint64_t target = t0 + (uint64_t)k * R - lead;
        sleep_until(target);
        late[k] = (int64_t)(now_ns() - target);
    }
    qsort(late, (size_t)samples, sizeof *late, cmp_i64);
    double sum = 0;
    for (int k = 0; k < samples; ++k) sum += (double)late[k];
    int n50 = 0, n100 = 0, n200 = 0, n500 = 0;
    for (int k = 0; k < samples; ++k) {
        n50 += late[k] > 50000; n100 += late[k] > 100000; n200 += late[k] > 200000; n500 += late[k] > 500000;
    }
    printf("dpy443: TIMER %d samples, lead 1.0 ms before a 60 Hz grid, lateness us: min %.1f median %.1f mean %.1f p90 %.1f p99 %.1f p99.9 %.1f max %.1f\n",
           samples, late[0] / 1e3, late[samples / 2] / 1e3, sum / samples / 1e3, late[samples * 9 / 10] / 1e3,
           late[samples * 99 / 100] / 1e3, late[(int)((long)samples * 999 / 1000)] / 1e3, late[samples - 1] / 1e3);
    printf("dpy443: TIMER later than 50 us: %d, 100 us: %d, 200 us: %d, 500 us: %d (of %d)\n", n50, n100, n200, n500, samples);
    free(late);
    return 0;
}

int main(int argc, char **argv) {
    int show = 0, frames = 120, trials = 20, subsurface = 0, timer = 0, rr = 0, samples = 1000, sw = 0, sh = 0;
    const char *domain = "vram";
    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--show")) show = 1;
        else if (!strcmp(argv[i], "--frames") && i + 1 < argc) frames = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--trials") && i + 1 < argc) trials = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--domain") && i + 1 < argc) domain = argv[++i];
        else if (!strcmp(argv[i], "--modifier") && i + 1 < argc) want_mod = strtoull(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--size") && i + 1 < argc) {
            if (sscanf(argv[++i], "%dx%d", &sw, &sh) != 2 || sw < 64 || sh < 64 || sw > 7680 || sh > 4320) { fprintf(stderr, "--size WxH, 64..7680 x 64..4320\n"); return 2; }
        } else if (!strcmp(argv[i], "--subsurface")) subsurface = 1;
        else if (!strcmp(argv[i], "--timer")) timer = 1;
        else if (!strcmp(argv[i], "--format") && i + 1 < argc) {
            const char *f = argv[++i];
            if (!strcmp(f, "xr24")) want_fmt = FMT_XRGB8888;
            else if (!strcmp(f, "xb24")) want_fmt = FMT_XBGR8888;
            else if (!strcmp(f, "xr30")) want_fmt = FMT_XRGB2101010;
            else if (!strcmp(f, "xb30")) want_fmt = FMT_XBGR2101010;
            else { fprintf(stderr, "--format xr24|xb24|xr30|xb30\n"); return 2; }
        }
        else if (!strcmp(argv[i], "--rr") && i + 1 < argc) rr = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--samples") && i + 1 < argc) samples = atoi(argv[++i]);
        else { fprintf(stderr, "usage: %s [--show [--size WxH] [--subsurface]] [--frames N] [--trials M] [--domain vram|gtt] [--modifier 0x...] | --timer [--rr 1..20] [--samples N]\n", argv[0]); return 2; }
    }
    if (timer) {
        if (rr < 0 || rr > 20 || samples < 100 || samples > 100000) { fprintf(stderr, "--rr 1..20, --samples 100..100000\n"); return 2; }
        return run_timer(samples, rr);
    }
    if (frames < 10 || frames > 3000 || trials < 1 || trials > 200 || (strcmp(domain, "vram") && strcmp(domain, "gtt") && strcmp(domain, "udmabuf"))) {
        fprintf(stderr, "--frames 10..3000, --trials 1..200, --domain vram|gtt|udmabuf\n");
        return 2;
    }
    find_socket();
    struct wl_display *dpy = wl_display_connect(NULL);
    if (!dpy) { printf("dpy443: REFUSED: no Wayland display (WAYLAND_DISPLAY %s)\n", getenv("WAYLAND_DISPLAY") ? getenv("WAYLAND_DISPLAY") : "unset"); return 2; }
    struct wl_registry *reg = wl_display_get_registry(dpy);
    wl_registry_add_listener(reg, &reg_l, NULL);
    wl_display_roundtrip(dpy);
    printf("dpy443: watched globals:");
    for (size_t i = 0; i < sizeof watched / sizeof *watched; ++i) printf(" %s=%s%u", watched[i], watched_ver[i] ? "v" : "absent", watched_ver[i]);
    printf("\n");
    if (presentation) { wp_presentation_add_listener(presentation, &pres_l, NULL); }
    if (dmabuf) {
        struct zwp_linux_dmabuf_feedback_v1 *fb = zwp_linux_dmabuf_v1_get_default_feedback(dmabuf);
        zwp_linux_dmabuf_feedback_v1_add_listener(fb, &fb_l, NULL);
    } else printf("dpy443: zwp_linux_dmabuf_v1 v4+ absent: no feedback\n");
    wl_display_roundtrip(dpy);
    wl_display_roundtrip(dpy);
    printf("dpy443: wp_presentation clock_id %u (%s)\n", pres_clock,
           pres_clock == CLOCK_MONOTONIC ? "CLOCK_MONOTONIC" : pres_clock == 0xffffffffu ? "not received" : "other");
    char wfn[5];
    fmt_name(want_fmt, wfn);
    printf("dpy443: XR24 LINEAR in a SCANOUT tranche: %s; in any tranche: %s; %s with modifier 0x%" PRIx64 " in a SCANOUT tranche: %s, in any tranche: %s\n",
           have_scanout_xr24_linear ? "yes" : "no", have_any_xr24_linear ? "yes" : "no", wfn, want_mod, scanout_has_want ? "yes" : "no",
           any_has_want ? "yes" : "no");
    if (!show) { printf("dpy443: list only (no --show): nothing shown\n"); wl_display_disconnect(dpy); return 0; }

    /* ---- --show ---- */
    if (!compositor || !wm || !dmabuf || !presentation || pres_clock != CLOCK_MONOTONIC) {
        printf("dpy443: REFUSED: needs wl_compositor, xdg_wm_base, linux-dmabuf v4, wp_presentation on CLOCK_MONOTONIC\n");
        return 2;
    }
    xdg_wm_base_add_listener(wm, &wm_l, NULL);
    if (seat) {
        wl_keyboard_add_listener(wl_seat_get_keyboard(seat), &kb_l, NULL);
        wl_pointer_add_listener(wl_seat_get_pointer(seat), &pt_l, NULL);
        printf("dpy443: Esc or a mouse click closes the window\n");
    } else printf("dpy443: no wl_seat: the window ends by itself only\n");
    struct wl_surface *surf = wl_compositor_create_surface(compositor);
    struct xdg_surface *xs = xdg_wm_base_get_xdg_surface(wm, surf);
    xdg_surface_add_listener(xs, &xs_l, NULL);
    struct xdg_toplevel *tl = xdg_surface_get_toplevel(xs);
    xdg_toplevel_add_listener(tl, &tl_l, NULL);
    xdg_toplevel_set_title(tl, "BC5 dpy443 test pattern");
    xdg_toplevel_set_fullscreen(tl, NULL);
    /* README 33.47: the default feedback carries no SCANOUT tranche on this KWin; a surface's own feedback does once the
       surface is a direct-scanout candidate: its updates are printed as they come (tranches numbered on from the default) */
    struct wl_surface *cs = surf; /* the surface that carries the dmabufs */
    struct wl_subsurface *sub = NULL;
    if (subsurface) {
        if (!subcomp) { printf("dpy443: REFUSED: --subsurface needs wl_subcompositor\n"); return 2; }
        cs = wl_compositor_create_surface(compositor);
        sub = wl_subcompositor_get_subsurface(subcomp, cs, surf);
        wl_subsurface_set_position(sub, 0, 0);
        wl_subsurface_set_desync(sub);
        printf("dpy443: subsurface mode: the dmabufs go on a desynchronised child of the toplevel\n");
    }
    if ((sw || sh) && !viewporter) { printf("dpy443: REFUSED: --size needs wp_viewporter\n"); return 2; }
    struct zwp_linux_dmabuf_feedback_v1 *sfb = zwp_linux_dmabuf_v1_get_surface_feedback(dmabuf, cs);
    zwp_linux_dmabuf_feedback_v1_add_listener(sfb, &fb_l, NULL);
    printf("dpy443: surface feedback requested (its tranches follow as they come)\n");
    wl_surface_commit(surf);
    while (!configured && wl_display_dispatch(dpy) >= 0) {}
    if (cfg_w <= 0 || cfg_h <= 0) { printf("dpy443: REFUSED: no fullscreen size configured\n"); return 2; }
    printf("dpy443: fullscreen %dx%d\n", cfg_w, cfg_h);
    int rfd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    uint32_t maj, min;
    amdgpu_device_handle dev;
    if (rfd < 0 || amdgpu_device_initialize(rfd, &maj, &min, &dev)) { printf("dpy443: REFUSED: amdgpu device\n"); return 2; }
    /* LINEAR: the pitch aligned to 256 bytes (TODO(verify): DC's pitch rule for linear scanout). A tiled modifier: the
       width and height padded to whole 64 KiB blocks, 128x128 px at 32 bpp, by inference from the block size; the CPU
       fill below is then linear bytes in a tiled layout, which shows as the same dim grey with the marker scattered
       (TODO(verify) the kernel's size check for AMD modifiers, amdgpu_display.c) */
    const int bw = sw ? sw : cfg_w, bh = sh ? sh : cfg_h;
    const int tiled = want_mod != MOD_LINEAR;
    struct wl_buffer *wb[3] = {NULL, NULL, NULL};
    uint32_t stride = 0, rows = 0;
    uint64_t size = 0;
    for (int b = 0; b < (subsurface ? 3 : 2); ++b) {
        /* buffers 0 and 1: the content, bw x bh, the chosen modifier; buffer 2 (subsurface mode): the parent's black
           LINEAR buffer at the fullscreen size */
        const int w = b < 2 ? bw : cfg_w, h = b < 2 ? bh : cfg_h, t = b < 2 && tiled;
        const uint64_t mod = b < 2 ? want_mod : MOD_LINEAR;
        const uint32_t st = t ? (((uint32_t)w + 127u) & ~127u) * 4u : ((uint32_t)w * 4u + 255u) & ~255u;
        const uint32_t rw = t ? (((uint32_t)h + 127u) & ~127u) : (uint32_t)h;
        const uint64_t sz = (uint64_t)st * (uint64_t)rw;
        if (b == 0) { stride = st; rows = rw; size = sz; }
        void *cpu;
        uint32_t fd;
        const int udma = b < 2 && !strcmp(domain, "udmabuf");
        const uint64_t usz = (sz + 4095u) & ~(uint64_t)4095u;
        if (udma) {
            /* BC5's path for guest direct memory: a memfd's pages, sealed against shrinking, as a dma-buf */
            const int mfd = memfd_create("dpy443", MFD_CLOEXEC | MFD_ALLOW_SEALING);
            if (mfd < 0 || ftruncate(mfd, (off_t)usz) || fcntl(mfd, F_ADD_SEALS, F_SEAL_SHRINK)) {
                printf("dpy443: REFUSED: memfd for buffer %d: %s\n", b, strerror(errno));
                return 2;
            }
            cpu = mmap(NULL, usz, PROT_READ | PROT_WRITE, MAP_SHARED, mfd, 0);
            const int ud = open("/dev/udmabuf", O_RDWR | O_CLOEXEC);
            struct udmabuf_create c = {.memfd = (uint32_t)mfd, .flags = UDMABUF_FLAGS_CLOEXEC, .offset = 0, .size = usz};
            const int dfd = ud >= 0 ? ioctl(ud, UDMABUF_CREATE, &c) : -1;
            if (cpu == MAP_FAILED || dfd < 0) {
                printf("dpy443: REFUSED: udmabuf for buffer %d: %s\n", b, strerror(errno));
                return 2;
            }
            close(ud);
            close(mfd); /* the mapping and the dma-buf keep the pages */
            fd = (uint32_t)dfd;
        } else {
            struct amdgpu_bo_alloc_request req;
            memset(&req, 0, sizeof req);
            req.alloc_size = sz;
            req.phys_alignment = 65536;
            req.preferred_heap = !strcmp(domain, "vram") ? AMDGPU_GEM_DOMAIN_VRAM : AMDGPU_GEM_DOMAIN_GTT;
            req.flags = AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED;
            amdgpu_bo_handle bo;
            if (amdgpu_bo_alloc(dev, &req, &bo) || amdgpu_bo_cpu_map(bo, &cpu) ||
                amdgpu_bo_export(bo, amdgpu_bo_handle_type_dma_buf_fd, &fd)) {
                printf("dpy443: REFUSED: buffer %d\n", b);
                return 2;
            }
        }
        /* dim greys (and black), a generated pattern only; a grey has equal channels, so the channel order does not matter */
        const int ten = b < 2 && (want_fmt == FMT_XRGB2101010 || want_fmt == FMT_XBGR2101010);
        const uint32_t g = b == 2 ? 0u : ten ? (b ? 0x48u : 0x40u) : (b ? 0x12u : 0x10u), mk = ten ? 0x100u : 0x40u;
        const uint32_t colour = ten ? (g << 20) | (g << 10) | g : (g << 16) | (g << 8) | g;
        const uint32_t marker = ten ? (mk << 20) | (mk << 10) | mk : (mk << 16) | (mk << 8) | mk;
        for (int y = 0; y < h; ++y) {
            uint32_t *row = (uint32_t *)((char *)cpu + (size_t)y * st);
            for (int x = 0; x < w; ++x) row[x] = colour;
            /* the marker: a 24x24 square at 0x404040, 16 px from the top-left corner, left in buffer 0, right in buffer 1 */
            if (b < 2 && y >= 16 && y < 40)
                for (int x = 16 + 24 * b; x < 40 + 24 * b && x < w; ++x) row[x] = marker;
        }
        if (udma) { /* the pages are cached CPU memory: write them back before the display reads them */
            for (uint64_t o = 0; o < usz; o += 64) _mm_clflush((char *)cpu + o);
            _mm_mfence();
        }
        struct zwp_linux_buffer_params_v1 *pa = zwp_linux_dmabuf_v1_create_params(dmabuf);
        zwp_linux_buffer_params_v1_add(pa, (int)fd, 0, 0, st, (uint32_t)(mod >> 32), (uint32_t)mod);
        wb[b] = zwp_linux_buffer_params_v1_create_immed(pa, w, h, b < 2 ? want_fmt : FMT_XRGB8888, 0);
        zwp_linux_buffer_params_v1_destroy(pa);
        wl_buffer_add_listener(wb[b], &buf_l, (void *)(intptr_t)b);
        close((int)fd);
    }
    printf("dpy443: two buffers %dx%d stride %u rows %u size %" PRIu64 ", %s modifier 0x%" PRIx64 ", %s\n", bw, bh, stride, rows,
           size, wfn, want_mod, domain);
    {   /* both surfaces opaque over their whole area */
        struct wl_region *rg = wl_compositor_create_region(compositor);
        wl_region_add(rg, 0, 0, cfg_w, cfg_h);
        wl_surface_set_opaque_region(surf, rg);
        if (cs != surf) wl_surface_set_opaque_region(cs, rg);
        wl_region_destroy(rg);
    }
    if (sw || sh) {
        struct wp_viewport *vp = wp_viewporter_get_viewport(viewporter, cs);
        wp_viewport_set_destination(vp, cfg_w, cfg_h);
        printf("dpy443: viewport: buffer %dx%d shown at %dx%d\n", bw, bh, cfg_w, cfg_h);
    }
    if (subsurface) {
        released[2] = 0;
        wl_surface_attach(surf, wb[2], 0, 0);
        wl_surface_damage_buffer(surf, 0, 0, cfg_w, cfg_h);
        wl_surface_commit(surf);
        wl_display_roundtrip(dpy);
        printf("dpy443: parent: one black %dx%d LINEAR buffer attached\n", cfg_w, cfg_h);
    }
    struct rec *ra = calloc((size_t)frames, sizeof *ra);
    if (!ra) return 2;
    /* phase A: frame callbacks */
    for (int i = 0; i < frames && !closed; ++i) {
        const int b = i & 1;
        while (!released[b] && !closed && wl_display_dispatch(dpy) >= 0) {}
        if (closed) break;
        released[b] = 0;
        wl_surface_attach(cs, wb[b], 0, 0);
        wl_surface_damage_buffer(cs, 0, 0, bw, bh);
        struct wp_presentation_feedback *pf = wp_presentation_feedback(presentation, cs);
        wp_presentation_feedback_add_listener(pf, &pf_l, &ra[i]);
        struct wl_callback *cb = wl_surface_frame(cs);
        frame_done = 0;
        wl_callback_add_listener(cb, &cb_l, NULL);
        ra[i].c_ns = now_ns();
        wl_surface_commit(cs);
        while (!frame_done && !closed && wl_display_dispatch(dpy) >= 0) {}
    }
    wl_display_roundtrip(dpy);
    wl_display_roundtrip(dpy);
    long got = 0, disc = 0, zc = 0;
    uint64_t t0 = 0, s0 = 0, refresh = 0, lastt = 0;
    double jmax = 0, jsum2 = 0, lsum = 0, lmin = 1e18, lmax = 0;
    long jn = 0, seq_steps = 0;
    for (int i = 0; i < frames; ++i)
        if (ra[i].got && !ra[i].discarded && ra[i].refresh) { refresh = ra[i].refresh; break; }
    /* one line per commit: the raw record, its vblank index n from the time (round((t - t0) / refresh)), the residual
       t - t0 - n * refresh, and commit-to-presented; the seq is printed raw, not used */
    for (int i = 0; i < frames; ++i) {
        if (!ra[i].got) { printf("dpy443: A %3d no feedback\n", i); continue; }
        if (ra[i].discarded) { ++disc; printf("dpy443: A %3d discarded\n", i); continue; }
        ++got;
        if (ra[i].flags & WP_PRESENTATION_FEEDBACK_KIND_ZERO_COPY) ++zc;
        if (!t0) { t0 = ra[i].t_ns; s0 = ra[i].seq; }
        long n = 0;
        double j = 0;
        if (refresh) {
            n = lround(((double)ra[i].t_ns - (double)t0) / (double)refresh);
            j = (double)ra[i].t_ns - (double)t0 - (double)n * (double)refresh;
            if (ra[i].t_ns != t0) {
                if (fabs(j) > jmax) jmax = fabs(j);
                jsum2 += j * j;
                ++jn;
            }
        }
        if (ra[i].seq != s0) ++seq_steps;
        const double lat = (double)ra[i].t_ns - (double)ra[i].c_ns;
        lsum += lat;
        if (lat < lmin) lmin = lat;
        if (lat > lmax) lmax = lat;
        printf("dpy443: A %3d t %" PRIu64 " seq %" PRIu64 " refresh %u flags 0x%x n %ld resid %+.1f us commit->presented %.3f ms\n", i,
               ra[i].t_ns, ra[i].seq, ra[i].refresh, ra[i].flags, n, j / 1e3, lat / 1e6);
        lastt = ra[i].t_ns;
    }
    printf("dpy443: seq: first %" PRIu64 ", records whose seq differs from the first: %ld of %ld\n", s0, seq_steps, got);
    printf("dpy443: phase A commit->presented: mean %.3f ms, min %.3f, max %.3f\n", got ? lsum / got / 1e6 : -1.0, lmin / 1e6,
           lmax / 1e6);
    printf("dpy443: phase A: %d commits, %ld presented, %ld discarded, %ld zero_copy (%.0f %%), refresh %.3f ms (%.3f Hz); flags of the first: 0x%x\n",
           frames, got, disc, zc, got ? 100.0 * zc / got : 0.0, refresh / 1e6, refresh ? 1e9 / refresh : 0.0, ra[0].flags);
    printf("dpy443: presented against t0 + n * refresh (n from the time): rms %.1f us, max %.1f us over %ld\n", jn ? sqrt(jsum2 / jn) / 1e3 : -1.0,
           jmax / 1e3, jn);
    /* phase B: a commit T ms before a predicted vblank */
    const double Ts[] = {8, 4, 2, 1.5, 1, 0.9, 0.8, 0.7, 0.6, 0.5};
    double deadline = -1;
    int bi = frames;
    for (size_t k = 0; k < sizeof Ts / sizeof *Ts && refresh && lastt && !closed; ++k) {
        int hits = 0, n = 0;
        for (int tr = 0; tr < trials && !closed; ++tr, ++bi) {
            const int b = bi & 1;
            while (!released[b] && !closed && wl_display_dispatch(dpy) >= 0) {}
            if (closed) break;
            released[b] = 0;
            uint64_t target = lastt + 2 * refresh;
            while (target < now_ns() + (uint64_t)(Ts[k] * 1e6) + 200000ull) target += refresh;
            sleep_until(target - (uint64_t)(Ts[k] * 1e6));
            static struct rec r; /* static: a feedback still pending when the window closes lands here, not on a dead stack */
            memset(&r, 0, sizeof r);
            wl_surface_attach(cs, wb[b], 0, 0);
            wl_surface_damage_buffer(cs, 0, 0, bw, bh);
            struct wp_presentation_feedback *pf = wp_presentation_feedback(presentation, cs);
            wp_presentation_feedback_add_listener(pf, &pf_l, &r);
            wl_surface_commit(cs);
            wl_display_flush(dpy);
            while (!r.got && !closed && wl_display_dispatch(dpy) >= 0) {}
            ++n;
            if (!r.discarded) {
                const double d = (double)r.t_ns - (double)target;
                if (fabs(d) < refresh / 2.0) ++hits;
                printf("dpy443: B T %.1f trial %2d flags 0x%x presented - target %+.1f us\n", Ts[k], tr, r.flags, d / 1e3);
                lastt = r.t_ns;
            } else printf("dpy443: B T %.1f trial %2d discarded\n", Ts[k], tr);
        }
        printf("dpy443: phase B: T %.1f ms before the vblank: %d of %d made it\n", Ts[k], hits, n);
        if (n && hits * 10 >= n * 9) deadline = Ts[k];
    }
    wl_display_roundtrip(dpy);
    printf("dpy443: after the run, %s modifier 0x%" PRIx64 " in a SCANOUT tranche of any feedback: %s\n", wfn, want_mod,
           scanout_has_want ? "yes" : "no");
    printf("dpy443: RESULT refresh %.3f ms, zero_copy %.0f %%, jitter rms %.1f us, deadline (smallest T with >= 90 %% hits) %s%.1f ms\n",
           refresh / 1e6, got ? 100.0 * zc / got : 0.0, jn ? sqrt(jsum2 / jn) / 1e3 : -1.0, deadline < 0 ? "none of the T: " : "",
           deadline < 0 ? 0.0 : deadline);
    if (closed) printf("dpy443: ended early: %s (the numbers above cover the commits made until then)\n",
                       user_closed ? "closed by Esc or a click" : "closed by the compositor");
    wl_display_disconnect(dpy);
    return 0;
}
