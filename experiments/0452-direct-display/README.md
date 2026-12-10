# Experiment 0452: direct display (ADR 0017 way 1) in the emulator

**Status:** in progress (2026-12-07). Laptop parts written; nothing has run on the box yet.

## Question

Can BC5 show each guest flip by handing the title's own display buffer to KWin as a linux-dmabuf
`wl_buffer`, so that a fullscreen KWin scans it out directly (`zero_copy`), with no per-flip
`PrepareFrame` copy and no Vulkan in the frame's path? And do the three working titles run clean
with it, on both builds?

The maintainer wants this deployed because it removes needless copying and matches how the console
displays frames, even if it fixes no current bug (2026-12-07).

## Design (what is built, and why so)

The presenter module from exp 0443 §33.52 (`backend/src/display/`, commit 4ba79cd1, never on a
branch before) is brought onto this branch unchanged, with its harness `display-min` and its tests.
The emulator side is new:

- **The buffer: no new memory and no copy.** Guest display buffers live in the direct memfd, or in
  the private one, which the GPU already reads as udmabuf imports. `bc5_wl452_dmabuf` (in
  `bc5LleAgc.cpp`, `src/bc5LleAgc-wl452.inc`) makes a udmabuf of its own over the view's file range
  that holds the surface. The surface's offset in it goes to `zwp_linux_buffer_params_v1.add`. This
  answers the blocker of exp 0451's note: the userptr question does not arise, because a udmabuf
  is a dma-buf and needs no GEM BO for scanout. Whether KWin scans out a udmabuf is slot A's
  question.
- **The glue:** `src/bc5/wl_present.hpp` (in the patch tree), included by `videoOut.cpp` only.
  - Switch: `KYTY_BC5_WL_PRESENT`, off unless `1`.
  - The presenter is a subsurface of SDL's Wayland surface, sized to the window, made at the first
    flip. The fourcc comes from the registration group's pixel format. The modifier is GFX10
    64K_R_X (tile mode 27); a modifier is used only if KWin's feedback lists it.
- **Flip:** `FlipQueue::Prepare` skips `PrepareFrame` for a plain surface that has a `wl_buffer`.
  `FlipQueue::Flip` commits instead of presenting. The flip stays `Presenting` until
  `FlipQueue::Wl452Done`, which the presenter calls from `presented` (or at once on `discarded`).
  That call pops the flip, sets the flip status with the `presented` time in the guest's time base,
  and raises the guest's flip event.
- **Pacing:** while the compositor shows BC5's buffers, the present thread wakes on the display's
  grid, at V(n) − D − M, instead of the free host timer. The vblank and pre-vblank events then come
  from the display's vblanks.
- **Frame log:** `KYTY_BC5_WL_FRAME_LOG=<path>`. The presenter writes one row per `presented`
  frame, in MangoHud's per-frame CSV columns, plus `zero_copy`. Lean keeps it: it is the
  measurement that replaces MangoHud's log, which no longer sees game frames.
- **Fallbacks (ADR 0017 decision 7), all at run time, never per title:**

  | Case | What happens |
  |---|---|
  | No Wayland window from SDL, or a required protocol missing | The Vulkan presenter for the whole run |
  | A surface that is compressed at its flip, has no fourcc here, or that KWin refuses or does not list | That flip goes through Vulkan, after the subsurface is hidden |
  | The menu, the IME refresh or blank frames | Shown through Vulkan, with the subsurface hidden |
  | A failed commit or a dead connection | The Vulkan presenter for the rest of the run |

- **Build:**
  - `kit/build_wl452.sh` builds `libbc5_display_wl.a`. The protocol symbols are renamed `bc5wl_*`
    through a forced include, so they cannot collide with SDL2-static's own generated copies.
  - The emulator links it when configured with `KYTY_BC5_WL_LIBS="<lib>;/usr/lib64/libwayland-client.so.0"`.
  - `src/apply_wl452.py TREE` applies the emulator edits to a tree. Each edit must match exactly
    once, or nothing is written.

### Option C (tag vc452, added 2026-12-07 after R2)

- `backend/include/bc5/display/vram_copy.hpp`, `backend/src/display/vram_copy.cpp`: `bc5::display::VramCopy`, its own
  render-node fd, amdgpu device handle and context (its own VM; nothing shared with the emulator's rings, locks or BO
  lists). A source is the frame's udmabuf, imported once; a destination is a VRAM BO (`NO_CPU_ACCESS`), exported as a
  dma-buf for KWin. `copy()` submits one SDMA IB on `AMDGPU_HW_IP_DMA` ring 0: `COPY_LINEAR` packets of at most
  4 MiB, padded with NOPs to 8 dwords (sources in the header), and waits for the fence on the CPU. The byte layout is
  copied as it is, so the destination keeps the modifier and pitch.
- Glue (`src/bc5/wl_present.hpp`): `KYTY_BC5_WL_COPY=1` with `KYTY_BC5_WL_PRESENT=1`. One pool of three VRAM BOs per
  geometry (fourcc, size, pitch), at most 160 MiB of VRAM in all (the carve-out is 512 MiB, D8; a 4K XB30 frame is
  31.9 MiB, so a pool is 95.6 MiB). A BO is held from its commit to its `wl_buffer.release`. Each flip: a free BO
  (up to 20 ms wait), the copy, then the commit of that BO. Fallbacks to way A (the udmabuf itself): no copier, a
  failed import, no VRAM for a pool, no free BO in 20 ms, a failed or timed-out copy (the copier is then off for the
  run). `KYTY_BC5_WL_COPY_LOG=1` prints the copy's GPU wait every 600 copies.
- display-min `--copy --submit` runs the same path title-free (the two udmabufs are sources, two VRAM BOs are shown),
  and prints the copies' wait times (`COPY` line). It submits only with `--submit` (CLAUDE.md rule 5).
- Unit test (no submission): `backend/tests/display_vram_copy_test.cpp`, the IB layout.

## Setup

Per series in `RUNS.md`: box clock, kernel, module, build pins.

- Private builds: `kit/emu_wl452.sh` on kit u1's own build root (`~/bc5-work/exp0451/d/priv451u1/src/kyty`, its 27
  units recompiled as u1's chain did, the two edited ones with wl452 and vc452), linked with the shared build
  directory's other objects, the shared backend archive `26d34fd0`, the presenter archive and libwayland-client.
  The first try with only the two edited units did not link: the shared build directory's objects are from 11-24,
  older than u1 (`Bc5FlexRelease0450`, `bc5_mg439_direct` missing).
- `SDL_syswm.h` declares `info.wl` only under `SDL_VIDEO_DRIVER_WAYLAND`, which the emulator's include path does not
  define. `wl_present.hpp` defines it before the include (the union is padded to 64 bytes; the library is built with
  Wayland).

## Result

### R1. KWin does not scan out a udmabuf: exp 0443's slot of 2026-11-28, read here for the first time (laptop, 2026-12-07)

**Source.** Exp 0443's slot ran on 2026-11-28 at 19:55-19:56 on the stock module, with 0 GPU kernel lines. Its
files were committed on branches exp/0448 and exp/0451 under
`experiments/0443-gpu-decides-waits/raw/dpy-slot4-20261128/`, but no reading was written. The box copies are in
`~/bc5-work/exp0443/dpy-20261127/slot4-*`. Read on 2026-12-07 with the top session's GO for reads.

**What it shows.** Every case is 3840x2160 XB30, modifier GFX10 64K_R_X (tile 27), scaled to the 1080p mode:

| Case | Domain | zero_copy | Latch deadline |
|---|---|---|---|
| dpy443 show4 | VRAM | 88 % (direct from the 15th frame) | 0.8 ms |
| dpy443 show5 | udmabuf | **0 %** | 4.0 ms |
| dpy443 show6 | XR24 linear subsurface | 88 % | 0.7 ms |
| display-min m-show, m-sync, m-stall | udmabuf | **0 %** | 3.70 ms |

- After show5, KWin's feedback put the buffer's own pair (XB30, tile 27) in a SCANOUT tranche. That is KWin
  asking for a reallocation: it could not scan out the buffer it had.
- display-min itself works. 300 of 300 frames were shown, 299 on time, with none discarded, held or refused, in all
  three cases. `--sync` and `--stall-every 30` change nothing. Only the scanout fails.
- So the presenter is sound. A scaled 4K tile-27 surface does scan out, from VRAM. A udmabuf is composited.

**Why, from the kernel's source** (torvalds/linux master, read 2026-12-07; the Bazzite ogc kernel may differ,
TODO(verify) on its tree):
- `amdgpu_display_supported_domains()` (`amdgpu_display.c`) adds `AMDGPU_GEM_DOMAIN_GTT` only for a BO whose
  flags include `AMDGPU_GEM_CREATE_CPU_GTT_USWC` (and `amdgpu_bo_support_uswc`, `dc_enabled`, `gpu_vm_support`).
  This was read verbatim.
- `amdgpu_dma_buf_create_obj()` (`amdgpu_dma_buf.c`) gives an imported dma-buf flags 0, unless its exporter is
  amdgpu itself. So a udmabuf import never carries USWC, and its supported domains are VRAM only. This was read
  verbatim.
- Framebuffer creation then refuses an imported BO without the GTT domain ("Cannot create framebuffer from
  imported dma_buf"). This was read from a summary of the truncated file, not verbatim: TODO(verify).
- KWin's direct-scanout attempt fails, and it composites.

**Consequence for the design.** The udmabuf hand-over of ADR 0017 decision 2 gives a composited frame, not a
scanout.
- It still removes the per-flip CPU `PrepareFrame` copy (33 MB a 4K frame) and Vulkan from BC5's path. KWin's
  composite pass, a GPU read and scale, remains, and the latch deadline is 3.7-4.0 ms instead of 0.8 ms.
- True direct scanout (`zero_copy`) needs the display buffer to be an amdgpu-native BO: VRAM, or GTT created with
  `AMDGPU_GEM_CREATE_CPU_GTT_USWC`. That means backing the registered display ranges of guest memory with such BOs,
  which is the memory-model question that exp 0451's note named.

**Decision (top, 2026-12-07).** Way 1 composited now; the done criterion is "composited, logged". Not a native-BO
memory change (B), not a BC5 GPU copy (C); instead (D): module patch 0012 letting a udmabuf import pass
`amdgpu_display_supported_domains` for GTT scanout.

### R2. (D) cannot work on this display block: no GTT scanout on DCN 2.0.1 at all (laptop, 2026-12-07)

Read in OpenGamingCollective/linux tag v7.3.5-ogc3 (the box's 7.3.5-ogc3.1), md5 of the file read in brackets.

1. The box's display block is DMU/DCN 2.0.3 (exp 0443 slot 5 run.out: `sg_display=-1, DMU 2.0.3`).
2. `amdgpu_dm.c` (20e5a2ad) `amdgpu_dm_init`: for `IP_VERSION(2, 0, 3)` `gpu_vm_support = (amdgpu_sg_display == 1)`;
   every other APU gets it with the default -1. So on the box `mode_info.gpu_vm_support` is false and
   `amdgpu_display_supported_domains` (`amdgpu_display.c`, 048e487a) never adds GTT, for any BO, USWC or not.
3. Setting `sg_display=1` would not help: `dc_setup_system_context` (`dc_vm_helper.c`) does nothing without
   `hwss.init_sys_ctx`, and the DCN 2.0.1 sequencer (`hwss/dcn201/dcn201_init.c`, 11f23c14) has none (DCN 2.0's
   `dcn20_init.c` has `dcn20_init_sys_ctx`); its hub (`hubbub/dcn201/dcn201_hubbub.c`, ee6678bc) sets
   `.init_dchub_sys_ctx = NULL, .init_vm_ctx = NULL`. The display hub's page tables and AGP aperture are never
   programmed, so it can read only frame-buffer (VRAM) addresses. That is why upstream keeps S/G display off there.
4. The two shapes of 0012 asked for, checked anyway:
   - CPU_GTT_USWC on imports (`amdgpu_dma_buf_create_obj`, e65adceb): changes every import's TTM caching to
     write-combined (`amdgpu_ttm.c` 1212), which drops `AMDGPU_PTE_SNOOPED` (1453). BC5's own guest-memory memfd
     imports are udmabuf imports too, so the GPU would read guest memory the CPU writes cacheably without
     snooping. That breaks coherency for all of guest memory, not only the display buffer. Rejected.
   - Relaxing the domain check: the smaller one (one condition in `amdgpu_display_supported_domains`; pin and
     fb_create follow, since `amdgpu_bo_pin` pins imports to GTT). The scanout stays snooped (cached TTM), so it
     is coherent whoever writes. But by point 3 the display hub cannot translate a GART address, so the plane
     would read the wrong memory.
5. Coherency, as asked: the display buffer is written by the GPU (render, dc439 decompress) through BC5's
   snooped import. The CPU writes one when guest code writes its own render target or display memory through
   its cacheable mapping (it is CPU-writable, and the kytyplus 0001 patch makes even read views writable). The
   emulator's flip path only reads it (`PrepareFrame`'s copy). Under a snooped scanout none of these matters;
   under a non-snooped one (the USWC shape) guest CPU writes could be stale on screen.

**Consequence.** True scanout on the BC-250 needs the frame in VRAM. Two ways remain:
- (B) back the display ranges with VRAM BOs, the memory-model change;
- (C) one GPU copy per flip into a VRAM BO, about 0.1 ms of GPU for 33 MB at 4K, against KWin's composite of
  the same size.

A kernel route would be porting DCN 2.0's system-context setup to DCN 2.0.1 (registers exist:
`HUBBUB_VM_REG_LIST` in `dcn201_hubbub.h`). That is undocumented hardware ground, not a one-condition patch.

## Verdict

None yet.
