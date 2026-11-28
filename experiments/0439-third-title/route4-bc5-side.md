# Route 4, the BC5 side: guest memory served by the driver's fault path (design note)

Exp 0439, 2026-11-26. **Nothing built or run.** The top session's order: prepare the BC5 side on the laptop and build it
only after exp 0443's `lazywr` has passed on the box (exp 0443 README §20-21: patch 0004, the `bc5_gfx10_xnack` module
parameter, loader v3.4, `kit/lazywr.c`).

## Why

No rule read from the command stream (R1, b', b, b0), no map-call fact (both titles map their big views 0xf3), and no
memory budget separates the third title's needed views from the first title's empty ones. A chunk's state is known only
at the GPU's write (README, "v7.1 three classes" and the budget costing). Route 4 lets the driver commit memory at that
write.

## What the driver gives (exp 0443 §20.2-20.3, source K = v7.3.5-ogc2 `e330c7ba`)

- **The handover:** a process opens `/dev/kfd` and hands KFD its render-node VM (`AMDKFD_IOC_ACQUIRE_VM`). Faults in that VM then go to SVM (`svm_range_restore_pages`).
- **No registration:** SVM creates an "unregistered" range from the CPU's VMA at the faulting address, at GPU VA = CPU VA. That is how BC5 already maps guest memory (wt0439 `backend/src/direct.cpp`, the userptr map at the CPU address).
- **The switch:** XNACK must be on (`AMDKFD_IOC_SET_XNACK_MODE` 1). On this chip that needs `noretry=0` plus patch 0004's `bc5_gfx10_xnack=1`. On a stock module the ioctl refuses (lazywr's `control` arm: "XNACK refused", 21.7).
- **A range is one or the other:** BO-mapped or SVM-covered, never both (§20.3). SVM refuses a fault inside a BO mapping (`kfd_svm.c:2886-2966`, §21.4), and its invalidation would clear a BO's PTEs.

## The one run-time test

At `Device` creation, before the first BO is mapped (lazywr does its setup in the same order, 21.4):

1. Open `/dev/kfd`.
2. Find the KFD node whose `drm_render_minor` matches BC5's render fd. On the box that is node 1, gpu_id 13480 (21.4).
3. Call `AMDKFD_IOC_GET_VERSION`, then `AMDKFD_IOC_ACQUIRE_VM` with the render fd.
4. Query `AMDKFD_IOC_SET_XNACK_MODE`, then set it to 1.
5. **Success** = `g_svm = true`, journalled once: "route 4: the driver serves GPU faults (XNACK on, VM acquired)".
6. **Any refusal** = `g_svm = false`: close `/dev/kfd` and run exactly as today. This covers a missing `/dev/kfd`, no matching node, ACQUIRE_VM failing, or SET_XNACK_MODE refused (stock module, `noretry=1`).

The same binary therefore runs on a stock kernel as today. One word, `BC5_ROUTE4=0`, skips the probe for an A/B on the route-4 boot; there is no other switch.

TODO(verify): whether `ACQUIRE_VM` must precede every BO mapping of that VM. lazywr does it first. `amdgpu_vm_make_compute` checks a clean root only for the ATS case (to read).

## What `g_svm` switches off (patch 0001 sites, `backend/kytyplus-patches/0001-bc5-lle-agc.patch`)

| Today | With `g_svm` | Where |
|---|---|---|
| The read-only zero cover over unimported direct memory (k1r412, `BC5_GUARD_K1R`, `g_k1r_fd`) | Not created. Lazy ranges get no DRM mapping at all; a GPU read faults and SVM maps zeros (§20.3, TODO(verify)). | `k1r412` block, `g_k1r_fd` (patch ~39923) |
| Lazy import of a 2 MiB chunk when it holds data (by-data: `direct_sync_one`'s scan, merges and the lazy release) | Not done for direct memory. The CPU's writes populate CPU pages; the GPU faults them in. | `ls415_import` and its callers (~37830), the guard's `guard0412_imported` (~41963) |
| EAGER (heaps imported whole: `direct_eager_name`, `BC5_DIRECT_EAGER_NAMES`, exp 0421's FileSystem heap) | Off. Nothing is imported ahead. | `direct_eager_name` (~38171), exp 0421 (~38192) |
| Lazy names (`direct_lazy_name`) and the lists exp 0446 tests | Moot for direct memory. | ~38095 |
| Imports named by the command stream: k1f412 operands, dt412 descriptors, ud434 inline V# targets, tg439, pm439 promotion | Off: nothing to import. Their scans stay as diagnostics where switched on. | `k1f412_pass` (~42640), `dt412_pass` (~42810), ud434 (~42600) |
| BO-list sizing and the GTT cap (`-ENOMEM` at 6.8 GiB, run 96) | SVM pages are not BOs. TODO(verify) how they count against GTT (`ttm.pages_limit`) on this APU. | the CS path's BO list |

## What stays a BO

- BC5's own memory: rings, IBs in host memory, labels, scratch (`g_scratch_fd`), the K1r zero buffer (unused under `g_svm`).
- Guest memory a host API needs as a BO: the present path's surfaces where they are exported to the host's Vulkan, and any range the backend shares by dma-buf.
  - These are imported as today at registration, and their ranges are excluded from the SVM area.
  - The rule: before such an import, no GPU access may have faulted the range in through SVM. If one has, the range is first unmapped from SVM: `AMDKFD_IOC_SVM` with `KFD_IOCTL_SVM_OP_SET_ATTR` and the no-access attribute. TODO(verify) the exact attribute. Otherwise the import waits until the SVM range is gone.
  - The video-out buffer registration is the one call site.
- Flexible and private memory: not GPU-mapped today; nothing changes.

## Size of the change

| Part | Lines (estimate) |
|---|---|
| Backend `Device`: the probe (`/dev/kfd`, topology read from sysfs, three ioctls), `svm_on()`, the journal line | ~150 |
| Host patch: `g_svm` early-outs at the import, cover and eager sites | ~15 sites x 2-5 lines, ~60 |
| Present-surface exclusion, the SVM unmap before a BO import | ~60 |
| A capability line in the fault record and the frame counter | ~20 |
| **Total** | **~300**, no new dependency (the KFD ioctls come from `linux/kfd_ioctl.h`, as lazywr uses) |

Lean and normal both carry it: it is behaviour, not a diagnostic.

## How it is tested (after lazywr passes, in exp 0443 §21.5's order)

1. **On the stock boot:** the probe refuses and the binary runs as today. One lean A/B on the first title and one start of the third title with its private words. Expected: no change, journal line "route 4 refused: <reason>".
2. **On the route-4 boot**, a log-and-compare run, no play (§21.5): the third title's start twice, `BC5_ROUTE4=0` (EAGER words) against route 4. Compare frames and the labels its queues wait on (census, lp439). Record committed memory over time (memsample), served faults (kernel counters, journal), and the first frame time.
3. **The first title, its own start, on route 4:** committed memory must stay at or below today's (it imports by data today); the 12 GB its views offer must not be committed.
4. **Stop rules:** any GPU kernel line ends the boot (R55); replay safety of console shaders is the open risk (§20.4); a mismatch in the compare run stops route 4 for titles.

## Open points carried from exp 0443 (TODO(verify))

- Replay safety of the console's shaders under XNACK.
- The cost of one served fault and of a level load's hundreds (0.1-1 ms per chunk is a guess).
- Whether a read fault maps the zero page without allocating.
- How SVM pages count against the GTT limit on this APU.
- `noretry=0` is global for one boot: other DRM clients' faults retry against the dummy page.
