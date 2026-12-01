// BC5 exp 0448 (tag xm448), 2026-12-01: a stand-alone test of "the allocation is the GPU object" (GEM objects first,
// the CPU view second), for kit/XMEM-COMPARISON.md. No emulator, no title, no file of anyone's: raw ioctls on the
// render node. Written on the laptop; NOT run. It answers, on this box and kernel:
//   1. when the pages of a GTT object are committed (at creation, at the CPU's first touch, or at a submission), for
//      objects that are always valid in the VM and for objects that are listed per submission;
//   2. what a submission costs with N objects listed against N always-valid objects (the CS ioctl's time);
//   3. what a CPU mapping of such an object cannot do that a memfd mapping can (the calls a guest runtime makes on
//      its memory): read() into it, O_DIRECT read into it, process_vm_readv, a shared futex, mprotect, a partial
//      unmap and a map of another object in the hole, the soft-dirty bit.
// Build: cc -O2 -Wall -Wextra -o xmemtest448 xmemtest448.c   (needs <libdrm/amdgpu_drm.h>, <libdrm/drm.h>; no libdrm link)
// Run:   ./xmemtest448 --plan                          prints what it would do; opens nothing
//        ./xmemtest448 [--objects N] [--mib M] [--listed]            everything except the submissions
//        ./xmemtest448 [...] --submit [--rounds R]     also R empty submissions on the GFX ring (repository rule 5:
//                                                      a submission only behind --submit)
// --listed: the objects are created WITHOUT the always-valid flag and are listed in each submission's buffer list.
// Layouts and numbers come from the kernel's uapi header at compile time (include/uapi/drm/amdgpu_drm.h); the one
// packet word used is Mesa's type-3 NOP pad, src/amd/common/sid.h "PKT3_NOP_PAD" = PKT3(PKT3_NOP, 0x3fff, 0)
// (0xffff1000): TODO(verify) the value against that header on the box before the first --submit.
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <libdrm/amdgpu_drm.h>
#include <libdrm/drm.h>
#include <linux/futex.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <time.h>
#include <unistd.h>

static int    g_fd = -1;
static double now_ms(void) {
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return (double)t.tv_sec * 1e3 + (double)t.tv_nsec / 1e6;
}
static long long meminfo_kb(const char* key) {
	FILE* f = fopen("/proc/meminfo", "r");
	if (!f) return -1;
	char      line[256];
	long long v = -1;
	size_t    n = strlen(key);
	while (fgets(line, sizeof(line), f))
		if (!strncmp(line, key, n) && line[n] == ':') sscanf(line + n + 1, "%lld", &v);
	fclose(f);
	return v;
}
static long long sysfs_ll(const char* leaf) {
	char path[128];
	for (int card = 0; card < 4; card++) {
		snprintf(path, sizeof(path), "/sys/class/drm/card%d/device/%s", card, leaf);
		FILE* f = fopen(path, "r");
		if (!f) continue;
		long long v = -1;
		if (fscanf(f, "%lld", &v) != 1) v = -1;
		fclose(f);
		return v;
	}
	return -1;
}
static void measure(const char* what) {
	printf("xm448: %-46s MemAvailable %7lld MiB  Shmem %7lld MiB  gtt_used %7lld MiB  vram_used %5lld MiB\n", what, meminfo_kb("MemAvailable") / 1024, meminfo_kb("Shmem") / 1024,
	       sysfs_ll("mem_info_gtt_used") / 1048576, sysfs_ll("mem_info_vram_used") / 1048576);
	fflush(stdout);
}
static int xioctl(unsigned long req, void* arg, const char* what) {
	int r;
	do r = ioctl(g_fd, req, arg);
	while (r == -1 && (errno == EINTR || errno == EAGAIN));
	if (r != 0) printf("xm448: %s FAILED: %s\n", what, strerror(errno));
	return r;
}
static int va_op(uint32_t handle, uint32_t op, uint64_t va, uint64_t size) {
	struct drm_amdgpu_gem_va a;
	memset(&a, 0, sizeof(a));
	a.handle     = handle;
	a.operation  = op;
	a.flags      = AMDGPU_VM_PAGE_READABLE | AMDGPU_VM_PAGE_WRITEABLE;
	a.va_address = va;
	a.map_size   = size;
	return xioctl(DRM_IOCTL_AMDGPU_GEM_VA, &a, "GEM_VA");
}
static uint32_t gem_create(uint64_t size, uint64_t flags) {
	union drm_amdgpu_gem_create c;
	memset(&c, 0, sizeof(c));
	c.in.bo_size      = size;
	c.in.alignment    = 4096;
	c.in.domains      = AMDGPU_GEM_DOMAIN_GTT;
	c.in.domain_flags = flags;
	return xioctl(DRM_IOCTL_AMDGPU_GEM_CREATE, &c, "GEM_CREATE") == 0 ? c.out.handle : 0;
}
static void* gem_map(uint32_t handle, void* at, uint64_t size) {
	union drm_amdgpu_gem_mmap m;
	memset(&m, 0, sizeof(m));
	m.in.handle = handle;
	if (xioctl(DRM_IOCTL_AMDGPU_GEM_MMAP, &m, "GEM_MMAP") != 0) return MAP_FAILED;
	return mmap(at, size, PROT_READ | PROT_WRITE, MAP_SHARED | (at ? MAP_FIXED : 0), g_fd, (off_t)m.out.addr_ptr);
}
static void gem_close(uint32_t handle) {
	struct drm_gem_close c;
	memset(&c, 0, sizeof(c));
	c.handle = handle;
	ioctl(g_fd, DRM_IOCTL_GEM_CLOSE, &c);
}

// What a guest runtime does with its memory, tried on one mapped object. Prints one line per call.
static void cpu_calls(uint8_t* p, uint64_t size, uint32_t other, uint64_t osize) {
	char tmpl[] = "/var/tmp/xm448-XXXXXX";
	int  tf     = mkstemp(tmpl);
	if (tf >= 0) {
		static char block[8192];
		memset(block, 0x5a, sizeof(block));
		if (write(tf, block, sizeof(block)) != (ssize_t)sizeof(block)) printf("xm448: temp file write: %s\n", strerror(errno));
		fsync(tf);
		ssize_t r = pread(tf, p, 4096, 0);
		printf("xm448: calls: pread() of a file into the object: %s (first byte 0x%02x)\n", r == 4096 ? "ok" : strerror(errno), p[0]);
		int df = open(tmpl, O_RDONLY | O_DIRECT);
		if (df >= 0) {
			r = pread(df, p + 4096, 4096, 0);
			printf("xm448: calls: O_DIRECT pread() into the object: %s\n", r == 4096 ? "ok" : strerror(errno));
			close(df);
		} else {
			printf("xm448: calls: O_DIRECT open: %s\n", strerror(errno));
		}
		close(tf);
		unlink(tmpl);
	}
	char         buf[64];
	struct iovec l = {buf, sizeof(buf)}, rm = {p, sizeof(buf)};
	ssize_t      v = process_vm_readv(getpid(), &l, 1, &rm, 1, 0);
	printf("xm448: calls: process_vm_readv of the object: %s\n", v == (ssize_t)sizeof(buf) ? "ok" : strerror(errno));
	struct timespec to = {0, 20 * 1000 * 1000};
	uint32_t*       fu = (uint32_t*)(p + 8192);
	*fu                = 1;
	long fr            = syscall(SYS_futex, fu, FUTEX_WAIT, 1, &to, NULL, 0); // a SHARED futex: the key needs the page
	printf("xm448: calls: shared futex wait on the object: %s (a timeout is the good answer)\n", fr == -1 ? strerror(errno) : "woken");
	fr = syscall(SYS_futex, fu, FUTEX_WAIT | FUTEX_PRIVATE_FLAG, 1, &to, NULL, 0);
	printf("xm448: calls: private futex wait on the object: %s\n", fr == -1 ? strerror(errno) : "woken");
	printf("xm448: calls: mprotect read-only: %s\n", mprotect(p, 65536, PROT_READ) == 0 ? "ok" : strerror(errno));
	printf("xm448: calls: mprotect back: %s\n", mprotect(p, 65536, PROT_READ | PROT_WRITE) == 0 ? "ok" : strerror(errno));
	printf("xm448: calls: madvise DONTNEED: %s\n", madvise(p, 65536, MADV_DONTNEED) == 0 ? "accepted" : strerror(errno));
	printf("xm448: calls: after it the first byte is 0x%02x (0x5a: the object's own page stayed)\n", p[0]);
	// the soft-dirty bit: bit 55 of a pagemap entry (Documentation/admin-guide/mm/soft-dirty.rst)
	int cr = open("/proc/self/clear_refs", O_WRONLY), pm = open("/proc/self/pagemap", O_RDONLY);
	if (cr >= 0 && pm >= 0) {
		if (write(cr, "4", 1) != 1) printf("xm448: clear_refs: %s\n", strerror(errno));
		uint64_t e0 = 0, e1 = 0;
		off_t    o  = (off_t)(((uintptr_t)p + 16384) / 4096 * 8);
		if (pread(pm, &e0, 8, o) != 8) e0 = ~0ull;
		p[16384] = 7;
		if (pread(pm, &e1, 8, o) != 8) e1 = ~0ull;
		printf("xm448: calls: soft-dirty of a page: after clear %d, after a write %d (0 then 1: it is tracked)\n", (int)((e0 >> 55) & 1), (int)((e1 >> 55) & 1));
	}
	if (cr >= 0) close(cr);
	if (pm >= 0) close(pm);
	// a partial unmap, and another object mapped into the hole
	uint64_t half = size / 2;
	printf("xm448: calls: munmap of the object's second half: %s\n", munmap(p + half, half) == 0 ? "ok" : strerror(errno));
	if (other != 0 && osize >= half) {
		void* q = gem_map(other, p + half, half);
		printf("xm448: calls: another object's first half mapped into the hole: %s\n", q == (void*)(p + half) ? "ok" : strerror(errno));
	}
}

int main(int argc, char** argv) {
	uint64_t objects = 1024, mib = 2, rounds = 200;
	int      listed = 0, submit = 0, plan = 0;
	for (int i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--objects") && i + 1 < argc) objects = strtoull(argv[++i], NULL, 0);
		else if (!strcmp(argv[i], "--mib") && i + 1 < argc) mib = strtoull(argv[++i], NULL, 0);
		else if (!strcmp(argv[i], "--rounds") && i + 1 < argc) rounds = strtoull(argv[++i], NULL, 0);
		else if (!strcmp(argv[i], "--listed")) listed = 1;
		else if (!strcmp(argv[i], "--submit")) submit = 1;
		else if (!strcmp(argv[i], "--plan")) plan = 1;
		else {
			printf("usage: xmemtest448 [--plan] [--objects N] [--mib M] [--listed] [--submit [--rounds R]]\n");
			return 2;
		}
	}
	const uint64_t osize = mib << 20, total = objects * osize;
	if (objects == 0 || objects > 16384 || mib == 0 || mib > 64 || total > (8ull << 30)) {
		printf("xm448: refused: at most 16384 objects of at most 64 MiB and 8 GiB in all\n");
		return 2;
	}
	printf("xm448: %llu objects of %llu MiB (%llu MiB), %s; %s\n", (unsigned long long)objects, (unsigned long long)mib, (unsigned long long)(total >> 20),
	       listed ? "listed per submission (no always-valid flag)" : "always valid in the VM (no buffer list)", submit ? "with submissions" : "no submission (--submit not given)");
	if (plan) {
		printf("xm448: plan: open the render node; create the objects (GTT, CPU access, explicit sync%s); measure;\n"
		       "       map each for the CPU in one window; measure; write every page of the first quarter; measure;\n"
		       "       map each into one GPU address range; measure; try the CPU calls on the last object;\n"
		       "       %s; free everything; measure.\n",
		       listed ? "" : ", always valid", submit ? "submit empty buffers and time the call, then measure" : "no submission");
		return 0;
	}
	if ((uint64_t)meminfo_kb("MemAvailable") / 1024 < (total >> 20) + 2048) {
		printf("xm448: refused: MemAvailable is under the test's size plus 2 GiB\n");
		return 1;
	}
	g_fd = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
	if (g_fd < 0) {
		printf("xm448: open /dev/dri/renderD128: %s\n", strerror(errno));
		return 1;
	}
	struct drm_amdgpu_info_device dev;
	struct drm_amdgpu_info        info;
	memset(&dev, 0, sizeof(dev));
	memset(&info, 0, sizeof(info));
	info.return_pointer = (uintptr_t)&dev;
	info.return_size    = sizeof(dev);
	info.query          = AMDGPU_INFO_DEV_INFO;
	if (xioctl(DRM_IOCTL_AMDGPU_INFO, &info, "INFO") != 0) return 1;
	// a GPU address range of our own, far above anything a fresh file descriptor has mapped: 64 GiB over the start
	const uint64_t va0 = (dev.virtual_address_offset + (64ull << 30) + (osize - 1)) & ~(osize - 1), ib_va = va0 - (1ull << 20);
	printf("xm448: GPU addresses from 0x%llx (the device's range 0x%llx to 0x%llx)\n", (unsigned long long)va0, (unsigned long long)dev.virtual_address_offset,
	       (unsigned long long)dev.virtual_address_max);
	if (va0 + total >= dev.virtual_address_max) {
		printf("xm448: refused: the range does not fit\n");
		return 1;
	}
	measure("before");
	uint32_t*      h     = calloc(objects, sizeof(uint32_t));
	uint8_t*       win   = mmap(NULL, total, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
	const uint64_t flags = AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED | AMDGPU_GEM_CREATE_EXPLICIT_SYNC | (listed ? 0 : AMDGPU_GEM_CREATE_VM_ALWAYS_VALID);
	if (!h || win == MAP_FAILED) return 1;
	double   t0 = now_ms();
	uint64_t n  = 0;
	for (; n < objects; n++)
		if ((h[n] = gem_create(osize, flags)) == 0) break;
	printf("xm448: created %llu of %llu objects in %.1f ms\n", (unsigned long long)n, (unsigned long long)objects, now_ms() - t0);
	measure("after the creation");
	int ok = n == objects;
	t0     = now_ms();
	for (uint64_t i = 0; ok && i < objects; i++) ok = gem_map(h[i], win + i * osize, osize) != MAP_FAILED;
	printf("xm448: CPU maps %s in %.1f ms\n", ok ? "made" : "FAILED", now_ms() - t0);
	measure("after the CPU maps");
	if (ok) {
		for (uint64_t off = 0; off < total / 4; off += 4096) win[off] = (uint8_t)(off >> 12);
		measure("after the CPU wrote a quarter");
	}
	t0 = now_ms();
	for (uint64_t i = 0; ok && i < objects; i++) ok = va_op(h[i], AMDGPU_VA_OP_MAP, va0 + i * osize, osize) == 0;
	printf("xm448: GPU maps %s in %.1f ms\n", ok ? "made" : "FAILED", now_ms() - t0);
	measure("after the GPU maps");
	if (ok && submit) {
		union drm_amdgpu_ctx ctx;
		memset(&ctx, 0, sizeof(ctx));
		ctx.in.op   = AMDGPU_CTX_OP_ALLOC_CTX;
		uint32_t ib = gem_create(4096, AMDGPU_GEM_CREATE_CPU_ACCESS_REQUIRED | (listed ? 0 : AMDGPU_GEM_CREATE_VM_ALWAYS_VALID));
		uint32_t* w = ib ? gem_map(ib, NULL, 4096) : MAP_FAILED;
		if (xioctl(DRM_IOCTL_AMDGPU_CTX, &ctx, "CTX alloc") == 0 && ib != 0 && w != MAP_FAILED && va_op(ib, AMDGPU_VA_OP_MAP, ib_va, 4096) == 0) {
			for (int k = 0; k < 16; k++) w[k] = 0xffff1000u; // the NOP pad word, see the header's TODO(verify)
			struct drm_amdgpu_bo_list_entry* ent = calloc(objects + 1, sizeof(*ent));
			for (uint64_t i = 0; i < objects; i++) ent[i].bo_handle = h[i];
			ent[objects].bo_handle = ib;
			double   sum = 0, worst = 0, first = 0;
			uint64_t done = 0;
			for (uint64_t r = 0; r < rounds; r++) {
				struct drm_amdgpu_cs_chunk_ib cib;
				struct drm_amdgpu_bo_list_in  bl;
				struct drm_amdgpu_cs_chunk    ch[2];
				uint64_t                      ptrs[2];
				union drm_amdgpu_cs           cs;
				memset(&cib, 0, sizeof(cib));
				memset(&bl, 0, sizeof(bl));
				memset(ch, 0, sizeof(ch));
				memset(&cs, 0, sizeof(cs));
				cib.va_start     = ib_va;
				cib.ib_bytes     = 16 * 4;
				cib.ip_type      = AMDGPU_HW_IP_GFX;
				ch[0].chunk_id   = AMDGPU_CHUNK_ID_IB;
				ch[0].length_dw  = sizeof(cib) / 4;
				ch[0].chunk_data = (uintptr_t)&cib;
				ptrs[0]          = (uintptr_t)&ch[0];
				cs.in.num_chunks = 1;
				if (listed) {
					bl.operation     = ~0u;
					bl.list_handle   = ~0u;
					bl.bo_number     = (uint32_t)(objects + 1);
					bl.bo_info_size  = sizeof(*ent);
					bl.bo_info_ptr   = (uintptr_t)ent;
					ch[1].chunk_id   = AMDGPU_CHUNK_ID_BO_HANDLES;
					ch[1].length_dw  = sizeof(bl) / 4;
					ch[1].chunk_data = (uintptr_t)&bl;
					ptrs[1]          = (uintptr_t)&ch[1];
					cs.in.num_chunks = 2;
				}
				cs.in.ctx_id = ctx.out.alloc.ctx_id;
				cs.in.chunks = (uintptr_t)ptrs;
				double a     = now_ms();
				if (xioctl(DRM_IOCTL_AMDGPU_CS, &cs, "CS") != 0) break;
				double d = now_ms() - a;
				union drm_amdgpu_wait_cs wc;
				memset(&wc, 0, sizeof(wc));
				wc.in.handle  = cs.out.handle;
				wc.in.timeout = 2000000000ull; // relative, ns: TODO(verify) the unit against the header's comment
				wc.in.ip_type = AMDGPU_HW_IP_GFX;
				wc.in.ctx_id  = ctx.out.alloc.ctx_id;
				if (xioctl(DRM_IOCTL_AMDGPU_WAIT_CS, &wc, "WAIT_CS") != 0 || wc.out.status != 0) {
					printf("xm448: submission %llu did not finish in time: stopping\n", (unsigned long long)r);
					break;
				}
				if (r == 0) {
					first = d;
					measure("after the first submission");
				} else {
					sum += d;
					if (d > worst) worst = d;
				}
				done++;
			}
			printf("xm448: %llu submissions (%s): the first %.3f ms; the others mean %.3f ms, worst %.3f ms\n", (unsigned long long)done, listed ? "every object listed" : "nothing listed",
			       first, done > 1 ? sum / (double)(done - 1) : 0.0, worst);
			measure("after the submissions");
			free(ent);
		} else {
			printf("xm448: no context or no command buffer: no submission\n");
		}
		if (ib) {
			va_op(ib, AMDGPU_VA_OP_UNMAP, ib_va, 4096);
			gem_close(ib);
		}
	}
	if (ok && objects >= 2) cpu_calls(win + (objects - 1) * osize, osize, h[objects - 2], osize);
	sleep(5);
	measure("5 s later, nothing touched");
	for (uint64_t i = 0; i < n; i++) {
		va_op(h[i], AMDGPU_VA_OP_UNMAP, va0 + i * osize, osize); // an object that was not mapped fails here and is closed anyway
		gem_close(h[i]);
	}
	munmap(win, total);
	close(g_fd);
	sleep(1);
	measure("after everything was freed");
	return ok ? 0 : 1;
}
