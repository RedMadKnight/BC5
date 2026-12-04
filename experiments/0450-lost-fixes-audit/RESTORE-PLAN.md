# 0450 restore plan: kitS2, for the exp 0448 session to build

**Rules followed:**
- "Fixes first, then test": every item goes into one private kit, each behind its own word, and the kit is tested
  once it is complete.
- "A removed fix that worked is restored first and replaced faithfully later": each lost fix comes back in the form
  that held its class, with the faithful form as a second value of the same word.
- Universal, never per-title; nothing learned across runs. A label set built during a run from the run's own packets
  is run-time detection.

**Base.** The shared build's chain, kitRy (or kitS1 if it is swapped first). The kit sits beside F951's submit gate and
does not replace it: the gate holds the "GPU frees before the CPU re-arm" side of the slot race, and items 1 and 2 hold
the "acb waits before the CPU re-arm" side (the history map of `d0c7c67f`, on the 0448 branch).

Words take "0" to turn an item off per run, with no build, as the 0448 kits do. In lean, catchers are compiled out.

## 1. F3 back: the stale-label preset (`BC5_0448_XQ_PRESET`, default 1)

**Class.** F848, F852, F853, F858, F865, and the 12-03/04 junk read. An acb's `== 0` wait on a +0x3c8 slot word
(`0x12004b33c8` + n·0x400) meets the previous use's 0; the BVH chain (`0x909939400`, `0x909936c00`, `0x909939900`) then
runs indirect dispatches on junk grids (records 143842, 012521, 102341).

**Value 1: as it was.** Take exp 0430's F3 unchanged from commit `49996e12`. It sits in patch 0001's `ho430` block:
- `f3_on()`;
- the cross-queue label set filled where `func == 3` waits are seen;
- `f3_before_submit(ib, num_dwords, drops, ring, kind, maps)`, called before the kernel call;
- the `preset_at` map with the "wait met a preset before its release" guard;
- the counters `kF3Preset`, `kF3Refused`, `kF3NotStale`, `kF3First` and `kF3Met`, kept in normal only.

Put it in the current `ho430` block, which F10/F16/F18 still use (`ho430` is present in the series). The busy value,
the refusal cases and the release scan are F3's own. Do not change them in this value.

Keep the "first seen" case (`kF3First`), where a label not yet in the set goes to F2's path. F2's CPU wait is gone
since F859, so for value 1 count that case only. If it fires in the test, it is the open question below.

**Value 2: F3', the writer-keyed form (the faithful candidate).** At a job's submit, before its kernel call:
1. Scan the job's packets for 64-bit releases of 0: RELEASE_MEM with DATA_SEL 1/2 and data 0, or WRITE_DATA of 0.
2. For each such label that reads 0 now, write the busy value first.

This needs no set built from earlier met waits, so it covers every slot from the first frame (F853's case). It is
the 0448 history map's proposal.

**Open (not covered by either value):** F852's order, where the waiter was submitted 11 jobs before its writer.
- Catcher, normal only: at the waiter's submit, count `== 0` waits whose label reads 0 and that no release seen so far
  in this frame (in a submitted or a pending job) explains. Journal the label, the ring and the frame.
- If it fires, the next kit decides between a check at the waiter's submit and keeping the title's submit order
  across rings (item 2).

## 2. RING_DEPS back: the ring order for dispatching dcbs (`BC5_0450_RING_DEPS`, default `dcb`)

**Class.** F332, F337, F338, F340, F371, F373, F375 (proven by F385/F386: 7 × 600 s clean against 11 of 11 hangs). It
was removed on 11-15 as "dead on one ring", one day before way 2 put the acbs back on compute rings.

**Code.** The mechanism is still in `backend/src/direct.cpp:1772` (`ring_deps_`, mask 2 = GFX after compute), and
`set_ring_deps` is in `backend/include/bc5/direct.hpp:220`. Nothing calls it.
1. Size `deps[]` and the loop for the real number of compute rings, ten on the pinned layout (`kComputeRings = 4` today,
   `direct.hpp:24`). The array is `kComputeRings + kMaxNextDeps`, so a ten-ring loop overruns it as written.
2. Bring back F386's `dcb` form: only GFX jobs that carry a dispatch take the dependency.
3. Call `set_ring_deps(2)` at device start when the word is `dcb`. Value `all` gives every GFX job the dependency,
   value `0` turns it off.

**Guard against a new stand-off** (required). F946's acb waits on a +0x3c8 slot that the frame's last dcb frees. If that
dcb depends on the acb's fence, the kernel and the GPU wait on each other.
- So a GFX job does not take a dependency on a compute ring whose last job holds an unmet `== 0` wait on a label this
  GFX job releases to 0. Use the same release scan as item 1, value 2.
- Count each skip (normal only).
- cy448's cycle release (`BC5_0448_CYCLE_RELEASE`) stays on as the backstop and is counted. If it fires with
  RING_DEPS on, that is a defect of this item.

**Note.** F399 hung with RING_DEPS on, so RING_DEPS alone does not hold the class. Items 1 and 2 are meant together.

## 3. The held tail: measure first (`BC5_0450_GIVEUP_COUNT`, normal only, on)

**Class.** F312: game-thread waits given up, and long gaps. 39 give-ups were counted in F859's play (11-18), on
`0x12004b3c38`, `…5438` and `…7838`.

**Successor already in the build.** Waits are kept for the GPU (exp 0443), with no give-up path, and the F951 submit
gate is in. The held tail's producer cannot come back as it was: it relied on the two-ring path, which is gone.

**Catcher.** One journal line every 10 s with:
- the game-thread waits that ended without the label met (given up, dropped, or released by a bound), per label;
- the wait layer's time bounds that fired (nb448's letters w c s e l f p i, counted, not removed).

**Decision rule** (for the 0448 session, from the kit's runs):
- **0 give-ups and 0 bounds fired** in the second title's runs: the ledger row L08 becomes RETIRED, with the run ids
  and successor F951 + exp 0443.
- **Otherwise:** the next kit brings back the hold in the way-2 path, as `BC5_0450_HOLD_TAIL`. The wait is kept for
  the GPU, the chain is held, and the title's thread submits the writer, with no 100-ms drop.

## 4. Catchers asked for by the 0448 history map

**`BC5_0448_SLOT_TRACE=1`** (exists). Shows, in order:
- a preset (item 1);
- a CPU arm;
- a GPU 0;
- a skipped RING_DEPS dependency (item 2).

**`BC5_0450_ARGS_COPY=1`**, normal only, off by default. For the MEC form of DISPATCH_INDIRECT: a per-dispatch copy of
the three grid dwords the CP read. A RELEASE_MEM of the argument buffer into a ring buffer of host-visible memory
works. The record then says at once whether a junk grid was read. GPU_CHECK_PRODUCT is not to be restored: F848 hit
these grids with it on.

## 5. Fold the shared build's fixes into the series on main (no runtime change)

kitRy's fixes reach the shared build through 0448's `mk*.py` chain, not through `backend/kytyplus-patches/series`:
- `BC5_0448_SUBMIT_GATE` (F951);
- `BC5_0448_VA_SAME` (F948) and `BC5_0448_VA_HOLD`;
- `BC5_0448_REL_L2` (F949);
- `BC5_0448_EXIT_QUEUED` and `BC5_0448_EXIT_REAP` (F950).

Fold them, plus kitS2 once it is swapped, into a patch in the series, update `TREE-DIFF`, and move the ledger rows L07,
L09, L10 and L18 from PENDING to ACTIVE in the same commit. `tools/scripts/fixes-ledger-check.py` must then pass with
no PENDING row left for them.

## Test (the 0448 rules: a title's first failure ends its runs; RT on; unique run tags)

1. **The second title, normal**, to the first failure, with SLOT_TRACE and ARGS_COPY on and all of items 1-3 at their
   defaults. Target: no F946 and no junk read in 8 runs. kitS0 had 2 F946 in 6 runs, and the junk read came about 1 in
   5 on kitRi/kitRx/kitS1.
2. **The second title, lean**, then the first and the third title, lean and normal: no regression against kitRy.
   - First title: 54-56 fps lean.
   - Third title: about 28.3 fps, colours as the reference.
3. **A/B arms, only after a clean step 1**, one word at a time:
   - `XQ_PRESET=0`, then `=2`;
   - `RING_DEPS=0`.
   
   They say which item holds what. The project's rule is that an item stays until a run with it off shows its class
   stays shut.
4. **Record per item:** preset counts, skipped dependencies, give-ups and bounds fired. Write the result in 0448's
   RUNS.md and the ledger rows L03, L06 and L08.
