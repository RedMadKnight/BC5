// BC5 exp 0452 (tag wl452): ADR 0017 way 1, the guest's display buffer handed to the compositor as
// a linux-dmabuf wl_buffer, so a fullscreen KWin scans it out directly: no per-flip PrepareFrame
// copy and no Vulkan in the frame's path. The presenter itself is the backend's
// bc5::display::WlPresenter (backend/src/display/); this header is the glue for videoOut.cpp.
//
// Switch: KYTY_BC5_WL_PRESENT, off unless "1", read once (new code stays behind a switch until it is
// accepted). Built in only when the emulator is configured with KYTY_BC5_WL_LIBS (the presenter's
// archive and libwayland-client), which defines BC5_WL_PRESENT_BUILD; otherwise every call is a stub
// and the Vulkan presenter is the only path.
//
// Fallbacks (ADR 0017 decision 7), all decided at run time from what the flip and the compositor
// offer, never per title:
//   - no Wayland window from SDL, or a required protocol missing: the presenter is not created and
//     every flip takes the Vulkan path, as without the switch;
//   - a surface whose (fourcc, modifier) the compositor does not list or whose wl_buffer it refuses,
//     a surface still compressed at its flip, or a pixel format with no fourcc here: that flip takes
//     the Vulkan path (the subsurface is hidden first, so the Vulkan frame is what shows);
//   - a commit that fails, or a dead connection: the presenter is dropped for the rest of the run.
//
// The frame log (ADR 0017 decision 6, the precondition for lean performance numbers) is written by
// the presenter from `presented`, one row per shown frame, in MangoHud's per-frame CSV columns:
// KYTY_BC5_WL_FRAME_LOG=<path> (a value ending in '/' is a directory: wl452-frames-<pid>.csv in it). It is a measurement like MangoHud's log, so the lean build keeps it.
//
// Option C (tag vc452, exp 0452 R2: the BC-250's display hub reads only VRAM, so a udmabuf is always
// composited): KYTY_BC5_WL_COPY=1, with KYTY_BC5_WL_PRESENT=1, off unless "1". Each flip the GPU's SDMA
// engine copies the guest's display buffer (its udmabuf, imported once into bc5::display::VramCopy's
// own amdgpu context) into a VRAM BO of a pool of three per geometry, the CPU waits for the copy, and
// that BO is the wl_buffer the compositor gets, so it can scan it out. The byte layout is copied as
// it is (same modifier and pitch). Fallbacks, at run time: no copier, a failed import or a full
// carve-out (the pool is capped at kVramCap) gives that surface way A (the udmabuf itself); a failed
// or timed-out copy breaks the copier and every later flip goes way A. A pool with every BO still
// held by the compositor waits up to 20 ms for a release, then that flip goes way A.
// KYTY_BC5_WL_COPY_LOG=1 prints each interval's copy times (wait = submit's return to the fence).
//
// The latch rule (tag wl452l, 2026-12-07, after the first title ran at 20 (A) and 30 (C) flips/s against
// 56.6 on the Vulkan path): KYTY_BC5_WL_LATCH=1, with KYTY_BC5_WL_PRESENT=1, off unless "1". Without it a
// direct-display flip completes at its `presented` and holds the flip queue's front until then, so the
// next flip is committed only after the display showed this one (2 refreshes a frame on scanout, 3
// composited). With it a committed flip leaves the queue's front at once (videoOut keeps it, still
// counted as pending, until it completes), and flip N completes as a console's flip does, at the vblank
// that latches its buffer: when the compositor releases the buffer of flip N-1 (it no longer reads it,
// so the title may write it again), or at N's own `presented` if that comes first (the first flip, or
// N-1 on the same buffer), or when N is discarded. Never at the commit: the buffer still on screen
// must not be handed back. Completions keep the commit order.
//
// The copied rule (tag wc452, 2026-12-07): KYTY_BC5_WL_WAITCOPY=1, with KYTY_BC5_WL_PRESENT=1, off unless "1". The
// guest learns that it may render into a display buffer again from FlipQueue::WaitCopied (bc5-flipdone clears the
// flip label after it). On the Vulkan path the buffer is copied inside Prepare, so a prepared flip is "copied"; under
// way 1 the compositor reads the guest's buffer itself (way A) or SDMA copies it at the commit (option C), so a
// prepared flip is not. With the word, videoOut holds each direct-display flip's buffer from its Prepare until this
// header says the hardware can no longer read it, as a console frees a display buffer: way A at that buffer's
// wl_buffer.release (a release of the buffer still attached frees only the older flips on it), option C at the end
// of its SDMA copy, and at once for a flip whose commit failed or when the presenter is dropped.
#pragma once

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>

#if defined(BC5_WL_PRESENT_BUILD)
#include "SDL.h"
// SDL_syswm.h declares SDL_SysWMinfo::info.wl only under SDL_VIDEO_DRIVER_WAYLAND, which the emulator's
// include path (3rdparty/SDL2/include, without the build's generated config) does not define. The library
// is built with SDL_WAYLAND=ON, and the info union is padded to a fixed 64 bytes (Uint8 dummy[64],
// SDL_syswm.h), so declaring the member here changes no layout. This header is videoOut.cpp's first include.
#if !defined(SDL_VIDEO_DRIVER_WAYLAND)
#define SDL_VIDEO_DRIVER_WAYLAND 1
#endif
#include "SDL_syswm.h"
#include "bc5/display/vram_copy.hpp"
#include "bc5/display/wl_presenter.hpp"

#include <atomic>
#include <chrono>
#include <ctime>
#include <map>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <tuple>
#include <unistd.h>
#include <vector>
#endif

// bc5LleAgc.cpp (tag wl452): a dma-buf of its own over the guest memory file that backs [va, va + size)
// (a udmabuf over the direct or private memfd, the same pages the GPU already uses; no new memory and
// no copy). Returns the fd (the caller owns it) and the image's offset in it, or -1 when the range is
// not wholly inside one view of a guest memory file.
extern "C" int bc5_wl452_dmabuf(uint64_t va, uint64_t size, uint32_t* offset_in_buf);

namespace wl452 {

struct Surface {
	uint64_t va, size;
	uint32_t width, height;
	uint32_t pitch_bytes;
	uint64_t guest_pixel_format; // the registration group's raw video-out pixel format
};

// Called on the presenter's event thread, in flip order, once per committed flip: shown, or
// discarded by the compositor (reported at once; the flip is done for the guest either way).
using Done = void (*)(uint64_t flip_id, int64_t presented_ns, bool shown);

inline bool on() {
#if defined(BC5_WL_PRESENT_BUILD)
	static const bool v = [] {
		const char* e = std::getenv("KYTY_BC5_WL_PRESENT");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
#else
	return false;
#endif
}

// The DRM fourcc of a video-out pixel format (exp 0443 §33.50 addendum), 0 when there is none here.
inline uint32_t fourcc_of(uint64_t guest_pixel_format) {
#if defined(BC5_WL_PRESENT_BUILD)
	switch (guest_pixel_format) {
		case 0x8100000022000000ull: return bc5::display::kXBGR2101010;
		case 0x8000000022000000ull: return bc5::display::kXBGR8888;
		case 0x8100000000000000ull: return bc5::display::kXRGB2101010;
		case 0x8000000000000000ull: return bc5::display::kXRGB8888;
		default: return 0;
	}
#else
	(void)guest_pixel_format;
	return 0;
#endif
}

inline bool copy_on() {
#if defined(BC5_WL_PRESENT_BUILD)
	static const bool v = [] {
		const char* e = std::getenv("KYTY_BC5_WL_COPY");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
#else
	return false;
#endif
}

// tag wc452: the copied rule (above); videoOut holds a direct-display flip's buffer until Copied says so.
inline bool waitcopy() {
#if defined(BC5_WL_PRESENT_BUILD)
	static const bool v = [] {
		const char* e = std::getenv("KYTY_BC5_WL_WAITCOPY");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
#else
	return false;
#endif
}
// Called when the hardware can no longer read a flip's guest buffer (wc452), on the presenting or the event thread.
using Copied = void (*)(uint64_t flip_id);

// tag wl452l: the latch rule (above); videoOut asks it to move a committed flip off the queue's front.
inline bool latch() {
#if defined(BC5_WL_PRESENT_BUILD)
	static const bool v = [] {
		const char* e = std::getenv("KYTY_BC5_WL_LATCH");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
#else
	return false;
#endif
}

#if defined(BC5_WL_PRESENT_BUILD)
// Option C: a handle buffer() returns for a copied surface is kCopyBase + its index in State::srcs.
constexpr int      kCopyBase = 1 << 20;
constexpr uint64_t kVramCap  = 160ull << 20; // the pools' VRAM at most (the carve-out is 512 MiB, D8)
constexpr int      kPoolSize = 3;

struct Dst {
	uint32_t          copy_id;     // VramCopy's
	int               wl_id;       // the presenter's
	std::atomic<bool> held {false}; // between its commit and its wl_buffer.release
};
struct Pool {
	std::vector<std::unique_ptr<Dst>> dst;
	bool                              failed = false; // no VRAM for it: its surfaces go way A
};
struct Src {
	uint32_t copy_id = 0; // the source import, 0: none (way A)
	int      a_id    = -1; // its way-A wl_buffer, made on first need
	uint64_t off = 0, bytes = 0;
	uint64_t va = 0, size = 0; // to make the way-A buffer
	std::tuple<uint32_t, uint32_t, uint32_t, uint32_t> geo; // (fourcc, w, h, stride)
};

struct State {
	std::mutex                                       m; // creation, buffer table, drop
	std::unique_ptr<bc5::display::WlPresenter>       p;
	bool                                             tried = false;
	std::atomic<bool>                                dead {false};
	std::atomic<Done>                                done {nullptr};
	std::map<std::tuple<uint64_t, uint32_t, uint32_t, uint32_t, uint32_t>, int> bufs; // (va, fourcc, w, h, stride) -> id, -1 refused
	std::atomic<bool>                                shown {false};
	std::atomic<uint64_t>                            n_commit {0}, n_zero_copy {0}, n_composited {0}, n_discarded {0}, n_fallback {0};
	// option C
	std::unique_ptr<bc5::display::VramCopy>          vc;
	bool                                             vc_tried = false;
	std::vector<std::unique_ptr<Src>>                srcs; // stable elements: c_prepare reads one without s.m
	std::map<std::tuple<uint32_t, uint32_t, uint32_t, uint32_t>, Pool> pools;
	// presenter id -> pool entry, read by the release callback on the event thread without s.m (add_buffer,
	// called under s.m, waits for that thread; ids are small and never reused)
	std::atomic<Dst*>                                by_wl[1024] {};
	std::atomic<uint64_t>                            n_copied {0}, n_copy_a {0}, n_pool_wait {0};
	double                                           cw_sum = 0, cw_max = 0; // copy wait, this interval
	uint64_t                                         cw_n   = 0;
	// the latch rule (wl452l): committed flips not yet complete, in commit order, each with the buffer of
	// the flip before it (-1: none, or the same buffer; then only its `presented` completes it)
	std::mutex                                       lm;
	std::vector<std::pair<uint64_t, int64_t>>        lq;
	int64_t                                          last_buf = -1;
	std::atomic<uint64_t>                            n_by_release {0}, n_by_presented {0};
	// the copied rule (wc452), under lm: way-A flips whose guest buffer the compositor may still read, per wl_buffer,
	// in commit order; the buffer committed last
	std::atomic<Copied>                              copied {nullptr};
	std::map<int64_t, std::vector<uint64_t>>         wc_held;
	int64_t                                          wc_last = -1;
	std::atomic<uint64_t>                            n_wc_release {0}, n_wc_copy {0};
	std::atomic<uint64_t>                            n_surf {0}; // guest display buffers wrapped (the title's buffer count)
};
inline State& st() {
	static State s;
	return s;
}

inline void say(const char* fmt, const char* a = "", const char* b = "") {
	std::fprintf(stderr, "[bc5] exp 0452 (tag wl452): ");
	std::fprintf(stderr, fmt, a, b);
	std::fprintf(stderr, "\n");
}

// SDL's main window (the emulator has one): the first window id that exists.
inline SDL_Window* sdl_window() {
	for (uint32_t id = 1; id < 16; id++) {
		if (SDL_Window* w = SDL_GetWindowFromID(id); w != nullptr) return w;
	}
	return nullptr;
}

inline int64_t mono_ns() {
	struct timespec ts {};
	clock_gettime(CLOCK_MONOTONIC, &ts);
	return static_cast<int64_t>(ts.tv_sec) * 1000000000 + ts.tv_nsec;
}

// The latch rule (wl452l): completes, in commit order, every waiting flip up to and including the first
// one `hit` matches (a later flip latched means every earlier one did); nothing when none matches (that
// flip completed before). Done is called outside lm, on the event thread, as before.
// front_only: a release completes only the oldest waiting flip. A release that comes after its flip was
// already completed by `presented` would otherwise match a later flip on the same buffer and complete it
// before its latch; a front that does not match is left to its own `presented` (never early, at worst
// one refresh late).
template <typename Hit>
inline void latch_complete(State& s, Hit hit, int64_t t_ns, bool shown, std::atomic<uint64_t>& counter, bool front_only = false) {
	std::vector<uint64_t> ids;
	{
		std::lock_guard lk(s.lm);
		size_t k = 0;
		while (k < s.lq.size() && !hit(s.lq[k]) && !front_only) k++;
		if (front_only && (s.lq.empty() || !hit(s.lq[0]))) return;
		if (k == s.lq.size()) return;
		for (size_t i = 0; i <= k; i++) ids.push_back(s.lq[i].first);
		s.lq.erase(s.lq.begin(), s.lq.begin() + static_cast<std::ptrdiff_t>(k + 1));
	}
	counter += ids.size();
	if (Done d = s.done.load(); d != nullptr)
		for (const uint64_t id: ids) d(id, t_ns, shown);
}

inline void on_presented(const bc5::display::PresentEvent& e) {
	State& s = st();
	if (e.shown) {
		s.n_commit++;
		(e.zero_copy ? s.n_zero_copy : s.n_composited)++;
		const uint64_t n = s.n_commit.load();
		if (n == 1 || n == 60 || n == 600 || (n % 3600) == 0) {
			std::fprintf(stderr,
			             "[bc5] exp 0452 (tag wl452): presented %llu: zero_copy %llu, composited %llu, discarded %llu, Vulkan fallback flips %llu; this frame %s, vblank %lld, %s; "
			             "option C: copied %llu, way-A flips %llu, pool waits %llu\n",
			             static_cast<unsigned long long>(n), static_cast<unsigned long long>(s.n_zero_copy.load()),
			             static_cast<unsigned long long>(s.n_composited.load()), static_cast<unsigned long long>(s.n_discarded.load()),
			             static_cast<unsigned long long>(s.n_fallback.load()), e.zero_copy ? "zero_copy" : "composited",
			             static_cast<long long>(e.vblank), e.late ? "late" : "on its window", static_cast<unsigned long long>(s.n_copied.load()),
			             static_cast<unsigned long long>(s.n_copy_a.load()), static_cast<unsigned long long>(s.n_pool_wait.load()));
			std::fprintf(stderr, "[bc5] exp 0452 (tag wc452): guest display buffers %llu; copied rule %s: freed by release %llu, by SDMA copy %llu\n",
			             static_cast<unsigned long long>(s.n_surf.load()), waitcopy() ? "on" : "off", static_cast<unsigned long long>(s.n_wc_release.load()),
			             static_cast<unsigned long long>(s.n_wc_copy.load()));
			if (latch())
				std::fprintf(stderr, "[bc5] exp 0452 (tag wl452l): latch rule: flips completed by the previous buffer's release %llu, by their own presented %llu\n",
				             static_cast<unsigned long long>(s.n_by_release.load()), static_cast<unsigned long long>(s.n_by_presented.load()));
		}
	}
	// a discarded flip was already completed by on_discarded; its later report changes nothing
	if (!e.shown) return;
	if (latch()) { // wl452l: shown, so latched: done now unless its predecessor's release did it
		latch_complete(s, [&e](const std::pair<uint64_t, int64_t>& q) { return q.first == e.flip_id; }, e.presented_ns, true, s.n_by_presented);
		return;
	}
	if (Done d = s.done.load(); d != nullptr) d(e.flip_id, e.presented_ns, true);
}

inline void on_released(uint32_t buffer) {
	if (buffer < 1024) {
		if (Dst* d = st().by_wl[buffer].load(); d != nullptr) d->held = false;
	}
	// wc452: the compositor no longer reads this buffer: its way-A flips are free for the guest, except the newest one
	// when the buffer is still the attached one (that release is for an older attach)
	if (waitcopy()) {
		State&                s = st();
		std::vector<uint64_t> ids;
		{
			std::lock_guard lk(s.lm);
			if (auto it = s.wc_held.find(static_cast<int64_t>(buffer)); it != s.wc_held.end() && !it->second.empty()) {
				const bool keep_last = s.wc_last == static_cast<int64_t>(buffer);
				const size_t n = it->second.size() - (keep_last ? 1 : 0);
				ids.assign(it->second.begin(), it->second.begin() + static_cast<std::ptrdiff_t>(n));
				it->second.erase(it->second.begin(), it->second.begin() + static_cast<std::ptrdiff_t>(n));
			}
		}
		s.n_wc_release += ids.size();
		if (Copied c = s.copied.load(); c != nullptr)
			for (const uint64_t id: ids) c(id);
	}
	// wl452l: the compositor let go of the buffer of flip N-1, so flip N is latched
	if (latch()) {
		State& s = st();
		latch_complete(s, [buffer](const std::pair<uint64_t, int64_t>& q) { return q.second == static_cast<int64_t>(buffer); }, mono_ns(), true, s.n_by_release, true);
	}
}

inline void on_discarded(uint64_t flip_id) {
	State& s = st();
	s.n_discarded++;
	if (latch()) { // wl452l: a discarded flip is done for the guest, and so is every one before it
		latch_complete(s, [flip_id](const std::pair<uint64_t, int64_t>& q) { return q.first == flip_id; }, mono_ns(), false, s.n_by_presented);
		return;
	}
	if (Done d = s.done.load(); d != nullptr) d(flip_id, mono_ns(), false);
}

// Creates the presenter on first use; false: the Vulkan path for this flip and, if it failed, for good.
inline bool ensure_locked(State& s) {
	if (s.p) return !s.dead.load();
	if (s.tried) return false;
	s.tried = true;
	SDL_Window* w = sdl_window();
	SDL_SysWMinfo info;
	SDL_VERSION(&info.version);
	if (w == nullptr || SDL_GetWindowWMInfo(w, &info) != SDL_TRUE || info.subsystem != SDL_SYSWM_WAYLAND) {
		say("SDL's window is not a Wayland surface (%s): the Vulkan presenter stays", w == nullptr ? "no window" : "not Wayland");
		return false;
	}
	int ww = 0, wh = 0;
	SDL_GetWindowSizeInPixels(w, &ww, &wh);
	bc5::display::Config cfg;
	cfg.display            = info.info.wl.display;
	cfg.surface            = info.info.wl.surface;
	cfg.mode               = bc5::display::SurfaceMode::Subsurface;
	cfg.commit_parent_once = true;
	cfg.dest_width         = ww;
	cfg.dest_height        = wh;
	static std::string log_path;
	if (const char* e = std::getenv("KYTY_BC5_WL_FRAME_LOG"); e != nullptr && e[0] != 0) {
		log_path = e;
		// a directory (ending in '/'): one file per process, so a series' runs share one word
		if (log_path.back() == '/') log_path += "wl452-frames-" + std::to_string(static_cast<long>(getpid())) + ".csv";
	}
	cfg.frame_log        = log_path.empty() ? nullptr : log_path.c_str();
	cfg.frame_log_system = "BC5 direct display (exp 0452)";
	bc5::display::Callbacks cb;
	cb.presented = on_presented;
	cb.discarded = on_discarded;
	cb.released  = on_released;
	std::string why;
	s.p = bc5::display::WlPresenter::create(cfg, std::move(cb), &why);
	if (!s.p) {
		say("presenter not created (%s): the Vulkan presenter stays", why.c_str());
		return false;
	}
	const auto c = s.p->capabilities();
	std::fprintf(stderr,
	             "[bc5] exp 0452 (tag wl452): presenter up: subsurface of SDL's window, destination %dx%d; dmabuf v%u, %zu format pairs, viewporter %d, fifo %d, syncobj %d; frame log %s\n",
	             ww, wh, c.dmabuf_version, c.format_pairs, c.viewporter ? 1 : 0, c.fifo ? 1 : 0, c.syncobj ? 1 : 0,
	             log_path.empty() ? "off" : log_path.c_str());
	return true;
}

// Option C's copier, made on first use under s.m; nullptr: way A.
inline bc5::display::VramCopy* copier_locked(State& s) {
	if (!copy_on()) return nullptr;
	if (!s.vc_tried) {
		s.vc_tried = true;
		std::string why;
		s.vc = bc5::display::VramCopy::create(nullptr, &why);
		if (s.vc) say("option C on: frames are copied by SDMA into VRAM BOs (pools of %s, at most 160 MiB)", "3");
		else say("option C: no copier (%s): way A", why.c_str());
	}
	return s.vc && !s.vc->broken() ? s.vc.get() : nullptr;
}

// The way-A wl_buffer of a surface (the udmabuf itself), made on first need under s.m; -1: Vulkan path.
inline int a_buffer_locked(State& s, uint64_t va, uint64_t size, uint32_t fcc, uint32_t w, uint32_t h, uint32_t stride) {
	uint32_t  off = 0;
	const int fd  = bc5_wl452_dmabuf(va, size, &off);
	if (fd < 0) return -1;
	bc5::display::Dmabuf b {fd, fcc, bc5::display::kModGfx10_64KRX, w, h, off, stride};
	std::string          why;
	const int            id = s.p->add_buffer(b, &why);
	close(fd);
	return id;
}

// Option C: a surface's source import and its geometry's pool; the handle, or -1 for way A.
inline int c_buffer_locked(State& s, bc5::display::VramCopy* vc, const Surface& sf, uint32_t fcc, const char* what) {
	const auto geo  = std::make_tuple(fcc, sf.width, sf.height, sf.pitch_bytes);
	Pool&      pool = s.pools[geo];
	if (pool.failed) return -1;
	uint32_t  off = 0;
	const int fd  = bc5_wl452_dmabuf(sf.va, sf.size, &off);
	if (fd < 0) return -1;
	std::string    why;
	const uint32_t src = vc->import_source(fd, off + sf.size, &why);
	close(fd);
	if (src == 0) {
		say("surface %s: option C import failed (%s): way A", what, why.c_str());
		return -1;
	}
	if (pool.dst.empty()) {
		for (int k = 0; k < kPoolSize; k++) {
			if (vc->vram_bytes() + sf.size > kVramCap) break;
			const uint32_t dc = vc->alloc_vram(sf.size, &why);
			if (dc == 0) break;
			const int dfd = vc->export_fd(dc, &why);
			int       wid = -1;
			if (dfd >= 0) {
				bc5::display::Dmabuf b {dfd, fcc, bc5::display::kModGfx10_64KRX, sf.width, sf.height, 0, sf.pitch_bytes};
				wid = s.p->add_buffer(b, &why);
				close(dfd);
			}
			if (wid < 0 || wid >= 1024) {
				vc->release(dc);
				break;
			}
			auto d     = std::make_unique<Dst>();
			d->copy_id = dc;
			d->wl_id   = wid;
			s.by_wl[wid] = d.get();
			pool.dst.push_back(std::move(d));
		}
		if (pool.dst.size() < 2) {
			pool.failed = true;
			say("surface %s: option C has no VRAM pool (%s): way A", what, why.c_str());
			vc->release(src);
			return -1;
		}
		char n[64];
		std::snprintf(n, sizeof n, "%zu BOs, VRAM in pools %.1f MiB", pool.dst.size(), static_cast<double>(vc->vram_bytes()) / 1048576.0);
		say("surface %s: option C pool made: %s", what, n);
	}
	auto x     = std::make_unique<Src>();
	x->copy_id = src;
	x->off     = off;
	x->bytes   = sf.size;
	x->va      = sf.va;
	x->size    = sf.size;
	x->geo     = geo;
	s.srcs.push_back(std::move(x));
	return kCopyBase + static_cast<int>(s.srcs.size() - 1);
}

inline void drop(const char* why) {
	State& s = st();
	if (!s.dead.exchange(true)) say("presenter dropped for the rest of the run (%s): the Vulkan presenter takes over", why);
	if (waitcopy()) { // wc452: nothing reads the guest's buffers any more
		std::vector<uint64_t> ids;
		{
			std::lock_guard lk(s.lm);
			for (auto& [b, v]: s.wc_held) ids.insert(ids.end(), v.begin(), v.end());
			s.wc_held.clear();
		}
		if (Copied c = s.copied.load(); c != nullptr)
			for (const uint64_t id: ids) c(id);
	}
	// wl452l: no release or `presented` comes any more: the waiting flips complete now, unshown (called
	// from commit, on the presenting thread, with no video-out lock held)
	if (latch()) {
		uint64_t last = 0;
		{
			std::lock_guard lk(s.lm);
			if (s.lq.empty()) return;
			last = s.lq.back().first;
		}
		latch_complete(s, [last](const std::pair<uint64_t, int64_t>& q) { return q.first == last; }, mono_ns(), false, s.n_by_presented);
	}
}
#endif

inline void set_done(Done d) {
#if defined(BC5_WL_PRESENT_BUILD)
	st().done = d;
#else
	(void)d;
#endif
}

inline void set_copied(Copied c) { // wc452
#if defined(BC5_WL_PRESENT_BUILD)
	st().copied = c;
#else
	(void)c;
#endif
}

// The wl_buffer for this surface, made once per (address, format, size); -1: this flip goes the Vulkan way.
inline int buffer(const Surface& sf) {
#if defined(BC5_WL_PRESENT_BUILD)
	if (!on()) return -1;
	State&             s = st();
	std::lock_guard    lk(s.m);
	if (!ensure_locked(s)) return -1;
	const uint32_t fcc = fourcc_of(sf.guest_pixel_format);
	if (fcc == 0) {
		static bool said = false;
		if (!said) {
			said = true;
			char f[32];
			std::snprintf(f, sizeof f, "0x%016llx", static_cast<unsigned long long>(sf.guest_pixel_format));
			say("pixel format %s has no fourcc here: its flips take the Vulkan path", f);
		}
		return -1;
	}
	const auto key = std::make_tuple(sf.va, fcc, sf.width, sf.height, sf.pitch_bytes);
	if (auto it = s.bufs.find(key); it != s.bufs.end()) return it->second;
	int      id  = -1;
	uint32_t off = 0;
	char      what[192];
	std::snprintf(what, sizeof what, "0x%llx %ux%u stride %u fourcc %.4s modifier 0x%016llx", static_cast<unsigned long long>(sf.va), sf.width,
	              sf.height, sf.pitch_bytes, reinterpret_cast<const char*>(&fcc), static_cast<unsigned long long>(bc5::display::kModGfx10_64KRX));
	if (bc5::display::VramCopy* vc = copier_locked(s); vc != nullptr) { // option C (tag vc452)
		if (const int h = c_buffer_locked(s, vc, sf, fcc, what); h >= 0) {
			s.bufs[key] = h;
			s.n_surf++;
			return h;
		}
	}
	const int fd = bc5_wl452_dmabuf(sf.va, sf.size, &off);
	if (fd < 0) {
		say("surface %s: not inside one view of a guest memory file, its flips take the Vulkan path", what);
	} else {
		bc5::display::Dmabuf b {fd, fcc, bc5::display::kModGfx10_64KRX, sf.width, sf.height, off, sf.pitch_bytes};
		std::string why;
		id = s.p->add_buffer(b, &why);
		close(fd); // the compositor and the wl_buffer keep their own references
		if (id < 0) say("surface %s refused (%s): its flips take the Vulkan path", what, why.c_str());
		else {
			say("surface %s wrapped as a wl_buffer%s", what, "");
			s.n_surf++;
		}
	}
	s.bufs[key] = id;
	return id;
#else
	(void)sf;
	return -1;
#endif
}

// Paces and commits one flip (blocks until its window opens). false: the presenter is gone; the caller
// completes the flip itself.
#if defined(BC5_WL_PRESENT_BUILD)
// Option C: copies the surface into a free VRAM BO of its pool and returns that BO's presenter id; or its
// way-A id (made on first need) when no BO frees up in 20 ms or the copier is broken; -1: none at all.
inline int c_prepare(State& s, int handle) {
	Src*                     x  = nullptr;
	Pool*                    pl = nullptr;
	bc5::display::VramCopy*  vc = nullptr;
	{
		std::lock_guard lk(s.m);
		const size_t    i = static_cast<size_t>(handle - kCopyBase);
		if (i >= s.srcs.size()) return -1;
		x  = s.srcs[i].get(); // srcs only grows under s.m; a_id is written under s.m
		pl = &s.pools[x->geo];
		vc = s.vc && !s.vc->broken() ? s.vc.get() : nullptr;
	}
	Dst* d = nullptr;
	if (vc != nullptr) {
		const auto until = std::chrono::steady_clock::now() + std::chrono::milliseconds(20);
		for (bool waited = false;; waited = true) {
			for (auto& c: pl->dst)
				if (!c->held.load()) {
					d = c.get();
					break;
				}
			if (d != nullptr || std::chrono::steady_clock::now() >= until) break;
			if (!waited) s.n_pool_wait++;
			std::this_thread::sleep_for(std::chrono::microseconds(200));
		}
	}
	if (d != nullptr) {
		const bc5::display::CopyResult r = vc->copy(x->copy_id, x->off, d->copy_id, 0, x->bytes, 500'000'000ull);
		if (r.ok) {
			d->held = true;
			s.n_copied++;
			std::lock_guard lk(s.m);
			s.cw_sum += r.wait_ms;
			s.cw_n++;
			if (r.wait_ms > s.cw_max) s.cw_max = r.wait_ms;
			if (s.cw_n == 600) {
				static const bool log = [] {
					const char* e = std::getenv("KYTY_BC5_WL_COPY_LOG");
					return e != nullptr && e[0] == '1';
				}();
				if (log) std::fprintf(stderr, "[bc5] exp 0452 (tag vc452): 600 copies of %llu bytes: GPU wait mean %.3f ms, max %.3f ms\n",
				                      static_cast<unsigned long long>(x->bytes), s.cw_sum / 600.0, s.cw_max);
				s.cw_sum = 0;
				s.cw_max = 0;
				s.cw_n   = 0;
			}
			return d->wl_id;
		}
		say("option C copy failed (%s): way A for the rest of the run", r.error.c_str());
	}
	s.n_copy_a++;
	std::lock_guard lk(s.m);
	if (x->a_id < 0) x->a_id = a_buffer_locked(s, x->va, x->size, std::get<0>(x->geo), std::get<1>(x->geo), std::get<2>(x->geo), std::get<3>(x->geo));
	return x->a_id;
}
#endif

inline bool commit(int buf, uint64_t flip_id) {
#if defined(BC5_WL_PRESENT_BUILD)
	State& s = st();
	if (s.dead.load() || !s.p) return false;
	bool copied_now = false; // wc452: option C's SDMA copy of the guest buffer has ended
	if (buf >= kCopyBase) { // option C (tag vc452)
		buf = c_prepare(s, buf);
		if (buf < 0) return false; // the caller completes the flip itself (as a failed commit)
		copied_now = buf < 1024 && s.by_wl[buf].load() != nullptr; // a pool BO, not the way-A fallback
	}
	std::vector<uint64_t> wc_free; // wc452: flips the compositor can no longer read from
	if (waitcopy()) {
		std::lock_guard lk(s.lm);
		auto& held = s.wc_held[buf];
		// the same buffer attached again while still attached: its older flips are superseded by this one (no release
		// comes for an attach that is replaced by the same buffer)
		if (s.wc_last == buf && !held.empty()) {
			wc_free = held;
			held.clear();
		}
		if (!copied_now) held.push_back(flip_id); // way A: held until the compositor releases the buffer
		s.wc_last = buf;
	}
	if (waitcopy() && copied_now) {
		s.n_wc_copy++;
		wc_free.push_back(flip_id);
	}
	if (Copied c = s.copied.load(); c != nullptr)
		for (const uint64_t id: wc_free) c(id);
	if (latch()) { // wl452l: waiting before the commit, so the predecessor's release cannot come first
		std::lock_guard lk(s.lm);
		s.lq.emplace_back(flip_id, s.last_buf != buf ? s.last_buf : -1);
		s.last_buf = buf;
	}
	const auto r = s.p->commit(static_cast<uint32_t>(buf), nullptr, bc5::display::kNext, flip_id);
	if (!r.ok) {
		if (latch()) { // the caller completes this flip itself
			std::lock_guard lk(s.lm);
			if (!s.lq.empty() && s.lq.back().first == flip_id) s.lq.pop_back();
		}
		if (waitcopy()) { // wc452: not attached; videoOut frees its hold on a failed commit
			std::lock_guard lk(s.lm);
			if (auto it = s.wc_held.find(buf); it != s.wc_held.end() && !it->second.empty() && it->second.back() == flip_id) it->second.pop_back();
		}
		drop(r.error.c_str());
		return false;
	}
	s.shown = true;
	return true;
#else
	(void)buf;
	(void)flip_id;
	return false;
#endif
}

// The Vulkan path is about to show something (the menu, a fallback flip, a blank frame): take the
// subsurface off so it does not cover it.
inline void hide() {
#if defined(BC5_WL_PRESENT_BUILD)
	State& s = st();
	if (s.shown.exchange(false) && s.p && !s.dead.load()) s.p->hide();
#endif
}

inline void count_fallback() {
#if defined(BC5_WL_PRESENT_BUILD)
	st().n_fallback++;
#endif
}

// The present thread's next wake on the display's grid (ADR 0017 decisions 4 and 5): the close of
// the next commit window, V(n) - D - M, so the vblank events and the flip come from the display's
// vblanks and not from a free host timer. 0: no grid (the host timer stays), e.g. before the first
// `presented`, while the Vulkan path shows, or without the presenter.
inline int64_t next_wake_ns(int64_t now_ns) {
#if defined(BC5_WL_PRESENT_BUILD)
	State& s = st();
	if (!s.shown.load() || s.dead.load() || !s.p) return 0;
	const bc5::display::Grid g = s.p->grid();
	if (!g.valid) return 0;
	const int64_t lead = s.p->deadline_ns() + 200'000; // D + M (Config::margin_ns)
	int64_t       n    = bc5::display::vblank_index(g, now_ns + lead) + 1;
	int64_t       t    = bc5::display::vblank_time(g, n) - lead;
	while (t <= now_ns) t = bc5::display::vblank_time(g, ++n) - lead;
	return t;
#else
	(void)now_ns;
	return 0;
#endif
}

inline bool usable() {
#if defined(BC5_WL_PRESENT_BUILD)
	return on() && !st().dead.load();
#else
	return false;
#endif
}

} // namespace wl452
