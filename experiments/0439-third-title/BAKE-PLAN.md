# Exp 0439: bake plan for the fixes of 11-27 (a plan for decision, not a start)

The shared builds change only on the top session's and the maintainer's word. This file says what would go in, in what
form, on what evidence, what is unproven, and which check runs the bake needs. Sources: this experiment's README (sections
of 11-27), the kit `k439/` (mk*.py, z*.sh), the fault records named there.

## Base and undo

- **Base**: the kit applies onto shared patch `8a9ed0cf` (`k439/slot439cs.sh`, BASE_PINS: normal `fd8e44e1`, lean
  `1e47486a`, archive `ba25f31c`; the host-native shared builds of 11-24). CLAUDE.md's text still names `0fede35d`
  (11-21). TODO(verify) at bake time: read the box's live patch hash (`md5sum` of the shared
  `0001-bc5-lle-agc.patch`, the two binaries and the archive) and rebase the candidate onto it if it moved.
- **The candidate**: a new patch, `0001-bc5-lle-agc.patch` = base + the items under "In" below as their own clean code
  (not the kit's mk*.py chain, which carries every census and diagnosis of the experiment). Its hash is named when it is
  built; none exists yet.
- **Undo**: `bake/undo0439t.sh`, as the earlier bakes did it (exp 0438's `undo0438o.sh`): copy back the previous patch,
  the normal and lean binaries and the archive kept as `*.before-0439t`, md5-checked, then the shortcut smoke.

## In

### 1. The GPU's timestamps are never overwritten from the CPU (TS_KEEP's behaviour), no word

- **What**: in a soft-CP replay of a dcb with no GPU marks, a RELEASE_MEM / EVENT_WRITE_EOP with DATA_SEL 3 (the GPU
  clock) writes nothing on the CPU. On the console the GPU is the only writer of those words.
- **Evidence**:
  - **Third title, stock, normal (ts110)**: the frame's six GPU timestamps span 26.6-29.0 ms; the replay overwrote them
    with host-clock values spanning 5-7 ms (Performance and Quality).
  - **Third title, stock, lean, Performance**: 15.91 -> 20.11 flips/s (priv111), and 15.53 (TS_KEEP=0) against
    20.64-21.56 in one build (priv112-113).
  - **Third title, pinned, lean, Performance**: 22.3 -> 28.07 (priv111), then 28.05-30.33 over 18 runs (priv112-113).
  - **Third title, internal resolution (sc113)**: with the host clock, a fixed 1920x1080; with its own times, a dynamic
    2432x1368-2560x1440.
  - **First title**: no change measurable (lean within noise of the shared build).
  - **Second title**: it writes GPU timestamps in about 3 replays per 10 s, and the GPU-written words read 0: nothing for
    this item to act on.
- **Unproven**: any title that reads a CPU-written timestamp because the GPU skipped the packet. Not seen: this item acts
  only where the GPU already ran the release (no-marks replay of a submitted dcb).
- **Form**: no word. It is console behaviour. Remove `BC5_0439_TS_KEEP` with its census (ts110, ts111 counters).

### 2. A replay of a buffer the GPU ran neither waits nor writes guest memory (HOST_ONLY's behaviour)

- **What**: in a soft-CP replay of a dcb with no GPU marks:
  - no CPU wait (WAIT_REG_MEM, WAIT_REG_MEM64);
  - no guest write (WRITE_DATA, COPY_DATA to memory, ATOMIC_MEM, the data of RELEASE_MEM / EVENT_WRITE_EOP);
  - writes to host addresses (BC5's own EOP / flip words) are kept, and the EOP events still fire.
  This subsumes item 1.
- **Evidence**:
  - **The mid-run stall** (third title, pinned; LUt3, LUu11, 143305): a late no-marks replay, after a CPU wait gave up,
    wrote frame D's label values over frame D+1's (0x2000008000 0x137d -> 0x137c). It is closed by this item: 0 stalls
    in 18 pinned runs of 180 s (priv112-113), against a base rate of about 1 in 6.
  - **The Ray Tracing page fault** (third title): stock, default arm: 387 timed-out soft-CP waits, all in no-marks dcb
    replays, then a fault at 108 s. With this item: 0 timeouts and no fault in three runs (2 x 240 s normal, 1 x 180 s
    lean). Pinned with this item: to run (the top session's plan for his mode).
  - **Video-out**: REPLAY_OBSERVE (every write skipped, host ones too) made the title exit (textureCache.cpp:1247). This
    item keeps the one host page those replays write, and never exited on stock (zp112, zp113: 9 runs).
  - **First title**: within noise. **Second title**: disk-confounded (NAS streaming with a capped cache), no verdict yet.
- **Unproven**:
  - the second title's lean speed, which waits for the warm-cache rerun;
  - the guest-address bound (`kRo112GuestTop` = 1 TiB) is a constant: TODO(verify) it against the guest memory map, or
    replace it with the mapping index lookup (the right form for the bake);
  - the replays WITH marks (compute-queue ring slices, mw113's six labels) still wait and write on the CPU; not covered
    by this item (priv115's census is to decide it).
- **Form, argued**: on by default with an off-switch word for one round, `BC5_0439_REPLAY_HOST_ONLY=0`.
  - Why the word: the second title is not yet measured clean, and the item changes every title's replays. One round lets
    the maintainer turn it off without a rebuild if a title breaks.
  - Why not a permanent word: the behaviour is the console's (the GPU is the only writer). The word goes at the next
    bake, with the guest-bound constant replaced by the mapping lookup.

## Not in this bake (they stay private until the ten-ring layout is ported)

- **ex113** (the exit drain's ladder writes also go to the GPU) and **dp113** (the present waits for the flip's
  decompress) only act in the pinned layout:
  - pl439's exit drain arms only when p443_pinned();
  - dca439, whose race dp113 closes, is on only when pinned.
  The shared builds carry neither the drain nor dca439, so these two have nothing to act on there.
  - **Evidence**: pinned exits 12 of 12 clean with ex113 (zx113, 10th boot); stock exits 8 of 8; no exit 65 in 6 + 12
    pinned runs with dp113.
  - They go in together with the pinned layout (p443, XQ_GFX / XQ_ACB / XQ_RING, pl439, dca439). That is a separate,
    larger bake.
- **c105** (one chain walk per submit, with the live-snapshot key): 1,048,576 cache hits checked, 0 mismatches. It caches
  the walk the pinned path and the censuses use. TODO(verify) whether any shared code path calls the walk on every submit
  today; if one does, it is a speed item for its own bake, measured alone.

## Out (their code removed from the candidate, lean and normal)

| Item | Why |
|---|---|
| REL_MEM (rm439) | no effect on the stall (LUu11); a no-op for GPU pollers |
| REL_POL (rp107) | refuted: LUpol1 stalled 4.67 s in |
| MTYPE (blanket CC / UC) | ~1.8x per CP pair (exp 0443 mtcost), stall 1 and half the rate with UC |
| LABEL_UC | the UC mapping caused stall 1 and halved the rate |
| REPLAY_OBSERVE (ro110) | breaks the video-out read; superseded by item 2 |
| TS_KEEP word | becomes item 1 with no word |
| every census and timeline | ts110, sc110-113, mw113, cw114, eo110/113/114/115, c109, a109, cw107, tl108, dp114, the pl439 job record's diagnostics (lean keeps nothing: rule of 11-15) |
| the experiment's catchers | fo439, fl439, rb439, sr439*, pw439, ph439, dt439 and their dumps |

## Check runs the bake needs (lean and normal; the candidate against the live shared build; mode named per run)

1. **First title**: the scripted route (first-title route form, a save copy). 2 lean + 1 normal per build, 200 s; a window-close
   exit and a SIGTERM exit each.
2. **Second title**: from the NAS package on a warm local cache.
   - Read the shared mount's cache cap from its log, and run one warming pass.
   - Then PL, SL, SL, PL in lean, 480 s, slot 4 (72 %, the 60-fps mode, flip rate 0), with nfs439 (fixed) beside the
     fps. A normal run with RT on.
   - Accept only if the read volume per pair is matched (no "dropped" mount lines after warming).
3. **Third title**: Performance, Quality and Ray Tracing, each from its mode copy. 2 lean + 1 normal per mode, 180 s, on
   stock (the shared builds are stock-layout). Soft-CP timeouts and faults counted; exits by window close and SIGTERM.
4. **All**: R55 stops a series. The audio replug check is not needed (no audio or pad code changes).

## What the maintainer gets meanwhile

His test shortcut runs priv113 lean (1fcd9d27) with item 2's word on, on stock and on the ten-ring module. The shared
shortcuts stay unchanged until this plan is decided.
