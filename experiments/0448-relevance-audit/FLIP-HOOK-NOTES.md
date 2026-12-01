# 0448: the flip path of the shared tree, for the direct-display test build (2026-11-28)

**For exp 0443** (its record's section 33.56): where a presenter that shows the frame without Vulkan can hook into
BC5's video-out flip, by a per-flip GPU copy into a buffer pair BC5 owns. Reading only; nothing built or run.

- **Tree:** the live shared tree, KytyPlus `f266548` + series 0001-0003 (tree diff `5440a94c`). Line numbers are of
  that tree: `AGC` = `src/libs/bc5LleAgc.cpp` (md5 `b479b513`), `VO` = `src/graphics/presentation/videoOut.cpp`,
  `SW` = `src/graphics/presentation/window/swapchain.cpp`, `WIN` = `.../window/window.cpp`, `BC` =
  `src/graphics/host_gpu/renderer/cache/bufferCache.cpp`, `TC` = `.../cache/textureCache.cpp`, `GR` =
  `src/graphics/guest_gpu/graphicsRun.cpp`, `EQ` = `src/kernel/eventQueue.cpp`; `D` = `backend/src/direct.cpp`,
  `DH` = `backend/include/bc5/direct.hpp` on main.
- **Marks:** `v` read by this session, `s` read by a sub-agent only, `u` unverified.

## 1. The flip hook

**BC5's entry** (v): the title's flip arrives as `SubmitEopFlip(handle, index, flip_mode, flip_arg, unk)` at
AGC:17241-17361. It is "treated as a CPU flip" (AGC:17239-17240): in direct mode every flip reaches the host as a
plain `VideoOutSubmitFlip`. In order:

| Step | Where | What |
|---|---|---|
| a | AGC:17249 | `dc439_flip(index)`: a compressed display surface is decompressed in place (section 2) |
| b | AGC:17255 | `defer` = `BC5_DIRECT_FLIP_DEFER` on and the asynchronous mode. The word comes from the launcher's run environment, not from the emulator's defaults |
| c, not deferred | AGC:17258 | `drain()`: the calling thread polls every 50 us until every completion queue is empty (AGC:14352-14358): every job's fence waited for and every posted replay run |
| c, not deferred | AGC:17308 | `VideoOutSubmitFlip` on the title's thread |
| c, not deferred | AGC:17321-17359 | the buffer's flip label `g_labels[index]` is cleared by the thread `bc5-fliplabel` once `Bc5VideoOutWaitFlipDone` returns (the flip presented), or at once when the submit failed |
| d, deferred | AGC:17262-17305 | `g_flip_pending[index]++`; the flip is `post()`ed behind the frame's jobs, so the completion thread calls `VideoOutSubmitFlip` after their fences; the thread `bc5-flipdone` clears the label once `Bc5VideoOutWaitFlipCopied` returns (the buffer read into the presenter's frame) and lowers the pending count |

The flip labels are a host array, `g_labels`, handed to the title by `GetBufferLabelAddress` (AGC:17226-17237).

**The host's flip queue** (s; key lines v):

- `VideoOutSubmitFlip` VO:1615-1632 reserves a request (`ReserveFlipRequest` VO:548-570: handle, `flip_mode` 1 to 4
  checked and then dropped, index -2 to 15, the buffer registered) and hands it to the GPU thread; it returns at once.
  The queue is `FlipQueue` VO:199-245: one mutex, 16 requests at most, states Reserved, Recording, Ready, Presenting.
- Thread `kyty-gpu` (GR:823-825, 1777-1791) runs **Prepare** (VO:999-1128: reads the guest surface and records the
  copies into the presenter's frame) and **Complete** (VO:1144-1158: state Ready).
- Thread `kyty-present` (VO:836-910) ticks at a **software vblank**: the performance counter divided by the configured
  vblank frequency (default 60; VO:856-857), not the display's vsync. Per tick: the pre-vblank event, `Flip(0)`, then
  the vblank count, times and event (VO:797-834, 869-905).
- **Flip rate** (v): `IsFlipDueLocked` VO:527-534: with rate r a flip is due when the vblank count is a multiple of
  r + 1; a flip that is not due stays at the front. At most one flip per tick.
- **The flip event and the counters** (v): in `FlipQueue::Flip`, AFTER `m_presenter.Present()` returned (VO:1257):
  count, process time, the request's submit time, `flipArg`, `currentBuffer`, `flipPendingNum` (VO:1259-1276), then
  the flip event with `flip_arg` as its payload (VO:1277) and the three condition signals (VO:1280-1281).
  The port's mutex is held from VO:1240 to VO:1283, that is **across the whole Vulkan present**.
- Event data (s): bits 0-11 a time stamp, 12-15 a count that saturates at 15, 16-63 the payload (VO:314-326); one
  event per kind, updated in place while unread (VO:342).

## 2. The registered buffers

- **Where** (s): `VideoOutRegisterBuffers2` VO:1413-1513 stores `buffers[index] = {set, data address, metadata
  address}` and `groups[set] = {attribute, category}` (VO:156-176, 195-196), 16 buffers and 4 sets, under the port's
  mutex. Index to surface: VO:1049-1061.
- **Attribute** (s): `VideoOutBufferAttribute2` VO:97-110: tiling mode, aspect ratio, width, height, pitch in pixels,
  option, pixel format, the two DCC fields.
- **What the host accepts** (v): `BufferAttributeGroup::ImageInfo` VO:572-625 ends the process unless the tiling mode
  is 0, the pitch in pixels is 0 and the aspect ratio is 0, width and height are 1 to 16,384 and the option is 0 or
  strict colorimetry (VO:576-585). So neither pitch nor tile mode comes from the title: the tile mode is always taken
  as the render-target mode (VO:590-591), and pitch and total size are computed from the format and extent
  (`TileGetTexturePitch`, `TileGetTextureTotalSize`; VO:592-596, alignment 65,536). A presenter needs the same two
  helpers, or the values they return, for the copy's source layout.
- **GPU VA.** Guest memory is mapped for the GPU at the guest's own addresses (ADR 0006), so the surface's GPU VA is its
  `data_address`; whether a given surface is mapped at a given moment is the mapping index's answer
  (`covered_sorted`, AGC:4706), not a constant.
- **Compressed surfaces** (v): a set of category 1 with metadata is DCC. At registration the host calls
  `bc5_dc439_register(index, data, metadata, width, height, ...)` (VO:1506-1509; AGC:17471-17486). BC5 follows the GFX
  ring's context registers over every GFX job and remembers the colour-target block whose base is that surface
  (`dc439_track`, AGC:16032-16063). At the title's flip (`dc439_flip`, AGC:16066-16138): the key bytes are read on the
  CPU first (all 0xFF, or all 0x00 over an all-zero surface: plain, no pass); else `drain()`, one host-built GFX job
  that decompresses in place (`bc5/dc0439.hpp`; its two programs live in the last MiB of the device's code area,
  AGC:16105-16119), `drain()` again (AGC:16122-16125). The present then asks `bc5_dc439_plain(data)` and reads the
  surface as plain bytes (VO:1088-1092; AGC:17487-17495). Several indices can share one buffer; the index flipped last
  decides (AGC:17490-17493). On by default (`BC5_DIRECT_DCC_PRESENT=2`).
  A compressed surface that was NOT decompressed would end the process in the texture cache's check (TC:1241-1249; s,
  an inference from the code).

## 3. The fence of the last job that wrote the buffer

**There is no record of which job wrote a display buffer.** What exists (v):

- **A job's identity:** a submission returns `SubmitResult` with `seq_no`, `ring` and `pending` (DH:26-48); the
  completion thread waits for it with `Device::finish(seq_no, slot, timeout)` (DH:181; AGC:14218).
- **A kernel-side dependency without a CPU wait:** `Device::add_next_submit_dependency(ring, seq_no)` (DH:212-215;
  D:1208-1210, used at D:1785-1788): the next submit of the calling thread starts only after the named job on the
  named ring has finished. At most 8 are kept; the list is per thread and consumed by that submit. Its one user today
  is the cross-queue fix (AGC:8975).
- **The last sequence number per ring** is kept inside the backend (`last_seq` for GFX, `last_seq_comp[ring]`, D:491,
  1815) and is not exposed; `wait_idle` uses it (D:1878-1888).
- **What the flip does today instead:** `drain()` (everything, on the calling thread) or the deferred `post()` (behind
  everything, on the completion thread).

**What a copy job can rely on:**

- **Ring order.** A copy submitted on the GFX ring after the frame's last draw buffer runs after it: the order inside
  one ring is the order of submission. No fence is needed for writers on the GFX ring. The frame's draw buffers are held
  in the thread's chain, so the chain must be flushed first (`chain_flush`, as the decompress path does through
  `drain()`, AGC:14353-14354).
- **Writers on compute rings.** Compute buffers run on up to four compute rings since way 2 (section 5). If a compute
  job writes the display surface, ring order does not cover it; then the copy needs
  `add_next_submit_dependency(ring, seq)` for each compute ring's last job, which the backend can add itself (its
  `ring_deps_` path does exactly that for a mask, D:1776-1783, but nothing sets the mask: `set_ring_deps` has no
  caller). Whether any title writes its display surface from a compute queue: u.
- **The decompress first.** For a compressed surface the copy must follow the decompress job; both are host jobs on
  the GFX ring, so ring order gives that too once the decompress no longer drains.

## 4. How today's frame reaches the screen

(s for the Vulkan side; the branch points v.)

| # | Step | Where | Thread |
|---|---|---|---|
| 1 | In direct mode the cached image is invalidated so that guest memory is read again; a compressed surface reported plain loses its metadata | VO:1080-1092 | kyty-gpu |
| 2 | `PrepareFrame`: a frame from the pool (waits for a free frame and for that frame's last present fence) | SW:943-989, 129-151 | kyty-gpu |
| 3 | **CPU copy of the whole surface** into a staging buffer (`TryReadBacking`; the size is the surface's total size: about 33 MB for 3840x2160 at 4 bytes, by arithmetic; the staging ring is 96 MiB) | BC:607-723 (the copy 693-699), BC:256 | kyty-gpu |
| 4 | Detile on the GPU by compute dispatches from the staging buffer, an optional channel swap, upload into the cache image | TC:993-1025; `renderer/image/tiler.cpp:515-529` | kyty-gpu (recorded) |
| 5 | Copy of the cache image into the frame's own image | SW:307-322 | kyty-gpu (recorded) |
| 6 | The request gets its frame, state Ready after the recording was submitted (not after the GPU finished it) | VO:1127-1128, 1144-1158 | kyty-gpu |
| 7 | At a software vblank, if the flip is due: acquire the next swapchain image (no time limit), wait for the frame's fence, blit the frame to the swapchain image scaled to the window (or the upscaler path), the overlay pass, submit, present | SW:1037-1112, 688-693, 728-937 | kyty-present |
| 8 | Counters, the flip event, the signals | VO:1259-1283 | kyty-present |

The swapchain is forced to FIFO on an integrated GPU (SW:509-527), so step 7 can block on the compositor; with the
port's mutex held across it, the flip event, the vblank events (the same thread) and every call that takes that
mutex stall with it.

**Where a switch can branch off:**

- **In Prepare, VO:1079-1094** (v): steps 1 to 5 exist only for the Vulkan picture. The GPU copy into the owned buffer
  pair replaces them. Constraint: the request must still get a non-null frame object (checked at VO:1123-1127 and
  1149, used at 1257), so the switch needs a stand-in frame or those checks relaxed.
- **In Flip, VO:1257** (v): `m_presenter.Present(*r.frame)` is the only Vulkan call there; the other presenter's
  commit belongs at that point.
- **Must still run for the title:** the reserve, the state changes of the request, the present thread's tick with
  its pre-vblank and vblank events, the due test, the counter block, the flip event and the three signals
  (VO:912-941, 1006-1034, 1110-1158, 869-905, 1241, 1259-1283).
- **Lost when Present is bypassed** (s): the first-present window show, the settings overlay and the pause banner,
  the paused-frame re-presents, the window-title frame rate.

## 5. Which ring a copy job may go on

- **The rule in code** (v): `job_ring(kind)` AGC:6703-6705: a kind that starts with "acb" goes to the thread's
  compute ring, everything else to the GFX ring (`kGfxRing`, DH:23). Way 2 gives the title's compute buffers up to
  four compute rings, one per busy guest queue (`BC5_DIRECT_ACB_RINGS=4`; `kComputeRings = 4`, DH:24).
- **Host jobs go on the GFX ring.** The decompress is submitted with `submit_now(..., "dc439", kGfxRing, nullptr)`
  (AGC:16124). A per-flip copy belongs there for the same reason: it must follow the frame's draw buffers, and the GFX
  ring carries nothing but the title's draw buffers and host jobs (ADR 0009; exp 0428). A compute ring is a guest
  queue's own under way 2 and under the ten-ring test module: a host job there sits between a guest queue's jobs.
- **Cost of the GFX ring:** the copy is one more job in the title's own queue, behind the frame's last draw buffer.
  On the GFX ring a zero-byte wait for CP DMA ends every job (D:1456-1460), so a copy by DMA_DATA is finished when
  its fence signals; a copy by a draw or a compute dispatch has no such question.

## 6. What in this path is on its way out (do not build on it)

| Thing | Where | State in the audit | For the presenter |
|---|---|---|---|
| The flip treated as a CPU flip, with `drain()` on the title's thread | AGC:17239-17258 | README row 13: three flip forms, one should stay: the flip that completes at the title's marker | Hook the copy to the flip REQUEST's content (index, buffer), not to the drain. The request will move from "after a drain" to "behind the marker's job" |
| `BC5_DIRECT_FLIP_DEFER`, set per title by the launchers | AGC:17255; the launcher templates | README row 13, `PROPOSALS.md`: a per-title launcher switch, to go | Both branches (AGC:17262 and 17307) reach `VideoOutSubmitFlip`; a hook below that call serves both |
| Flip labels cleared from the CPU, and the label waits served on the CPU with a 100-ms bound | AGC:17293, 17331, 17349; AGC:9684-9715, 15101-15118 | README rows 11, 13; `E-RESULTS.md`: 7,896 CPU clears in 480 s on the second title | The presenter decides WHEN a buffer is free again. Today that moment is "copied into the frame" (deferred) or "presented" (not deferred). Keep it one event the label reset can follow; with the copy on the GPU it is the copy job's fence |
| The decompress with two drains on the title's thread | AGC:16122-16125 | `KIT-AUDIT.md`: to become a GPU job behind the marker's job, with post, copy and clear behind that job's fence | The copy job is the natural next job behind the decompress on the GFX ring: one chain of host jobs, no drain |
| A host job submitted outside a chain leaves a mark entry in the thread's replay marks | AGC:16124 with `chain == nullptr`; AGC:15857 | `KIT-AUDIT.md`, `HANDOFF` F938; exp 0439's marks fix is in test | A per-flip copy job submitted the same way adds one more such entry per frame. Submit it so that it leaves no mark (it is not a title buffer and has no replay), or clear its entry |
| The CPU copy of the surface, the detile and the image copy | BC:693-699; TC:993-1025; SW:307-322 | The path the direct display replaces (README section D, row 41) | Bypass at VO:1079-1094 |
| The port's mutex held across the present | VO:1240-1283 | Not in the audit until now | A presenter that blocks at this point stalls the title's flip event and vblank as the Vulkan one does. The commit should not be waited for under that mutex |
| The software vblank | VO:856-857 | Not in the audit | The title's vblank is a 60-Hz timer unrelated to the display. A direct presenter knows the display's real vblank; whether the title's vblank should follow it is a decision, not a detail |
| `kComputeRings = 4` hard-wired | DH:24 | README, section B; the pinned layout's port | Nothing for the copy (GFX ring), but the dependency array in the backend is sized by it |

## Unverified

- Whether any title writes its display surface from a compute queue (it decides whether ring order is enough).
- Whether the per-flip garbage-collector run on the GPU thread (GR:824) is needed in direct mode.
- Whether a Wayland surface blocks the present when the window is hidden (the code does not decide it).
- The Vulkan side's line numbers were read by a sub-agent; this session read VO:527-534, 576-592, 1078-1094,
  1238-1284, all of AGC:17212-17384 and 15994-16138, AGC:6703-6705, DH:22-48, 205-216 and D:1208-1210, 1776-1788.
- Line numbers are of the live tree; the next bake that changes patch 0001 moves `AGC`.
