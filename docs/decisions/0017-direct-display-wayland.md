# ADR 0017 — The frame on screen without Vulkan: a Wayland dmabuf client of KWin (direct scanout)

**Status:** proposed (2026-11-27, exp 0443 §33.45-§33.50). The way is the maintainer's direction. The presenter module is written but not yet built on the box: `backend/src/display/`, the harness `display-min`, and the integration note for exp 0439 (exp 0443 §33.52). Nothing is wired into the emulator and nothing in the shortcuts changes.

## Context

- **Today:** BC5 shows each guest flip through the SDL window's Vulkan FIFO swapchain. The steps:
  - The patch's present thread ("kyty-present", `videoOut.cpp`) runs a free host timer at the configured vblank rate.
  - At each tick it presents one due flip: `Presenter::PrepareFrame` re-reads guest memory into a Vulkan image, then `Presenter::Present` presents it.
  - It raises the guest's vblank events from that tick, not from the display.
- **The maintainer's target (11-26):** the frame is displayed directly, with no Vulkan in its path, on this hardware and Linux only.
- **Measured on the box, KWin 6.8.3, stock kernel, 1920x1080 at 60 Hz** (exp 0443 §33.47-§33.50, the `dpy443` test client):
  - **Protocols:** linux-dmabuf v6, presentation-time v2 on CLOCK_MONOTONIC, drm-syncobj v1, fifo v1, tearing-control, drm-lease. There is no commit-timing.
  - **Direct scanout:** KWin scans out a fullscreen client's dmabuf directly (`zero_copy` from the 15th frame on). It does so for XR24 LINEAR in VRAM, XR24 LINEAR in GTT, and XR24 GFX10 64K_R_X (pipe-XOR 4, no DCC, the display buffer's tile layout if tile 27 = `SW_64KB_R_X`). No feedback tranche is flagged SCANOUT.
  - **Latch deadline:** 0.7-0.8 ms before the vblank with direct scanout. Composited, it is more than 3.7 ms.
  - **`presented` times** lie on the vblank grid to 1 µs (KWin passes µs). `seq` is always 0.

## Decision (proposed)

1. **The present.**
   - The present thread commits the due flip's buffer on BC5's own `wl_surface`: a subsurface of the SDL window, or the toplevel itself if a subsurface is not scanned out.
   - It replaces `Presenter::PrepareFrame`/`Present`. `FlipQueue`, its depth, its states and the flip rate stay.
2. **The buffer.**
   - Each registered guest display buffer is wrapped once in a `wl_buffer` through `zwp_linux_buffer_params_v1.create`.
   - It is backed by the dma-buf BC5 already has for guest direct memory: the direct memfd's udmabuf chunk that holds the surface, at the surface's offset (`direct.cpp` `import_memfd`). It is never a userptr BO, which amdgpu does not export.
   - The fourcc comes from the guest's pixel format, chosen at run time from the flip's registration group. The third title uses 0x8100000022000000 = A2B10G10R10 = XB30, and 0x8000000022000000 = R8G8B8A8 sRGB = XB24 (exp 0443 §33.50 addendum).
   - The modifier is GFX10 64K_R_X from the video-out tile mode 27, without DCC. The title's DCC is 256_64_64, which KWin's only DCC modifier (independent 128 B) does not match, so dc439 decompresses before the hand-over, as today.
   - A 3840x2160 buffer on the 1080p mode is scaled by `wp_viewporter`.
   - A modifier is used only if KWin's feedback lists it, which is checked at run time.
3. **Sync.**
   - The acquire point is a timeline point made from the kernel fence of the submission that carries the flip's dcb. No CPU waits for the render.
   - The release point is checked against the guest's buffer-free order.
4. **Pacing**, without commit-timing.
   - The vblank grid is `V(s)`, anchored at each `presented` and counted from the time.
   - The commit for target `V(n)` is made in the window [`V(n-1)`, `V(n)` - D - M], with fifo. D comes from the run's own feedback (0.8 ms measured for direct scanout) and M is about 0.2 ms.
   - A late flip shows at `n+1`, as on the console.
5. **Events.**
   - The guest's flip event carries `presented.t` in the guest's time base.
   - The vblank and pre-vblank events come from `V(s)`.
   - A `discarded` frame keeps its flip, which is reported at the next `presented`.
6. **Vulkan stays in the process for now; the frame log is a precondition.**
   - The emulator's menu and settings overlay stay ImGui on Vulkan, on SDL's surface above the game's. They present only while the menu is open, and KWin then composites.
   - MangoHud stays a Vulkan layer in the process. It sees no game frames, so its overlay and log lose them.
   - So way 1 takes Vulkan out of the frame's path, not out of the process.
   - **Precondition for way 1 replacing the shared builds' present:** BC5's own frame log from `presented` (a time per shown frame, `zero_copy`, in MangoHud's CSV columns). The lean performance numbers come from that log.
   - **"No Vulkan at all"** (a software menu into `wl_shm`, and no MangoHud) is a later step with its own decision.
7. **Fallbacks**, all chosen at run time and never per title.
   - **Buffer refused** (`failed`): BC5's own compute copy into a LINEAR GTT BO.
   - **Composited while fullscreen:** accepted and logged.
   - **A required protocol missing:** today's Vulkan presenter, until way 1 has run on both titles. Then it is removed.
8. **Windowed mode.** The window is composited by KWin (one pass, KWin's), with no Vulkan in BC5. The scale is set by `wp_viewporter`.

## Consequences

- **Removed from the frame's path:** Vulkan, the per-flip `PrepareFrame` copy, and the host-timer vblank. The flip event is timed from the display.
- **Latency, by inference:** a mean of about 9.5 ms flip-to-light with way 1, against about 18.5 ms today (§33.49).
  - Today's chain is measured in exp 0439's timeline, on the pinned layout: EOP marker to present start is 8 ms mean, uniform over 0-15 ms; present to event is 0.8 ms.
  - KWin's latch after the present is not in that timeline. The 18.5 ms adds it by inference: up to one refresh, plus D.
  - Way 1's 9.5 ms is the measured D = 0.8 ms plus M, plus a uniform wait to the next vblank. It is also an inference until BC5 runs it.
- **Lost:** MangoHud's overlay and log for game frames. The replacement log is required first (decision 6).
- **New dependencies:** none beyond libwayland-client and libdrm, both already on the host. The protocol XMLs are generated at build time (exp 0443 `kit/x443d.sh`, from the GNOME flatpak runtime until a wayland-protocols package is present; the maintainer's word for any package).
- **Open before code** (exp 0443 §33.50 (3) and its addendum):
  - **Answered for the third title** (exp 0439): 3840x2160; XB30 and XB24 groups; tile 27; DCC 256_64_64, decompressed by dc439; guest direct memory, which by the source is udmabuf-backed. Still to answer for the first and second titles.
  - **At run time:** that the surface's address lies in a direct-memfd view (a shared map, not a userptr map).
  - **To measure:**
    - whether KWin scans out a udmabuf dma-buf at all, which is the real backing;
    - a 3840x2160 XB30 tile-27 buffer scaled to the 1080p mode (scaled scanout or composited), in VRAM and as udmabuf;
    - the subsurface case;
    - the present thread's sleep overshoot, with SCHED_OTHER and with rtkit RR.
  - **Then the cost:** if a scaled 4K buffer is composited, way 1 costs one KWin pass, still without today's 33 MB per-flip CPU copy and without Vulkan.

## Alternatives

- **Direct KMS in a play-only session (way 3):** lowest latency, but it gives up the desktop during play. Kept for later, if the 0.8 ms latch shows in measurements.
- **A DRM lease:** for non-desktop outputs only. Not proposed.
- **Keeping Vulkan with a better present mode:** does not meet the target.
