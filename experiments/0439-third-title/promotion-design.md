# Run-time promotion of a view: design (exp 0439, 11-26)

The maintainer's rule of 11-26: the emulator decides at run time, from what the running game does; no title rows, no per-game
name lists, nothing stored or learned between runs.

## The rule

1. **Every title starts lazy**, as the first title runs today: a chunk of direct memory is imported for the GPU when the CPU has
   given it data (by-data import), and the **named-target import is always on**:
   - colour and depth targets and their metadata set through context registers (tg439's set);
   - packet destinations (`policy::memory_operands`: DMA_DATA, COPY_DATA, WRITE_DATA, RELEASE_MEM ...);
   - inline user-data V#s (ud434, already in the shared builds);
   - the T# and V# descriptors behind a user-data pointer that pass a real validity test (dt439 images, with the
     K1r cover fix `K1R_FORCED`).
2. **Detection, in the running process:** a chunk imported by rule 1 while it held no file data (a "virgin import"), and
   later holding data that no CPU write put there, was written first by the GPU. The test is the sampler's (pagemap
   soft-dirty bit 55 clear on every page, file data present), run only on virgin imports, at their job's completion or at a
   low rate (a few per second). No page contents are read.
3. **Promotion:** on the first such detection in a view, the view is promoted: from then on its chunks are imported when
   mapped (as EAGER does for the view now). Nothing outside the view changes; nothing is kept after the run.

A "view" is the title's own mapping call (one sceKernelMapDirectMemory / flexible map: the `DView` BC5 already builds from
it), not BC5's 2 MiB chunking.

## What the data says (stock, log-only runs of 11-26)

| title | GPU-first chunks (all-zero at the 1-s baseline, then GPU-written) | first ones | named by rule 1 in time | when a view would promote |
|---|---|---|---|---|
| third title (ZL6/ZL7, 120 s) | 1,071-1,103 chunks, ~2.2 GB | 39 chunks at ~3 s, all colour targets | the first GPU-first chunk of each view is named in time: anon 0x5000000000 (3.4 GB) first at 3.06 s (0x5005000000, a narrow descriptor named at 1.51 s), 0 unnamed before it; anon 0x2000000000 (618 MiB) first at 30.06 s (0x2002800000, named at 1.47 s), 0 unnamed before it | 0x5000000000 at ~3 s, 0x2000000000 at ~30 s |
| the first title (zla5, 150 s) | 0 at every pass (2,035 cpu-first chunks) | none | n/a | never: pays nothing |
| second title (x446gwD, 138 s, its eager lists on) | 2,232 chunks (~4.4 GB) in 3,603 all-zero chunks | 23 by the 2-s pass (taken at 5.9 s: the baseline took 4.9 s), in 0x1100000000-0x11bfffffff; the bulk at 60-120 s across 0x1040000000-0x1280000000 | not measured (no named set in that run) | the views of 0x1100-0x11bf.. by ~6 s at the latest; the others by ~60 s |

Memory over time (the cost of the rule, from these numbers):
- **third title:** before ~3 s only the named targets (39 colour-target chunks, 78 MiB, plus by-data); at ~3 s the 3.4-GB view
  is promoted and its mapped chunks imported (as EAGER now: ~3.4 GB); at ~30 s the 618-MiB view. Total about what EAGER
  costs today, reached a few seconds later.
- **the first title:** by-data import only, as the shared builds (no promotion). Its 12.4 GB under EAGER is not paid.
- **second title:** its eager views promote by the 2-s/60-s points; whether its 17 named heaps are exactly the promoted views
  is open until a run records views against promotions (below).

## Where it can fail, and how it shows

1. **A GPU-first write to a destination rule 1 does not name, before the view is promoted.** The import is missing, the
   write hits the K1r read-only cover or no mapping: a K1/K6 fault. Mitigation: none in the rule; the record must say
   "GPU-first write outside the named set before promotion" with the address, its view and the time. For the third title
   the data shows none (0 unnamed before the first named GPU-first chunk in each view, at the sampler's resolution).
   The sampler cannot see writes before its 1-s baseline: the log-only build must check from the first submit.
2. **Detection delay.** Between the GPU-first write and its detection, a second, unnamed GPU-first write in the same view
   faults. Bound: detection at the job's completion (the job's fence) is microseconds to milliseconds after the write;
   the third title's next unnamed write in that view came ~27 s later (the level load).
3. **A wrong promotion** (a view promoted that the title did not need whole) costs memory only, never a fault.
4. **A CPU write to a chunk after the GPU's** makes the soft-dirty test see a CPU write and miss the detection: the view is
   promoted later (at its next virgin import) or not at all; the failure is then case 1.
5. **Soft-dirty availability:** needs CONFIG_MEM_SOFT_DIRTY (the probe at start-up says so; the sampler's probe passed on
   this kernel). If the probe fails, promotion is impossible: the run must say so and fall back to importing every view
   that a GPU-writable map call creates (EAGER).
6. **Write of zeros by the GPU into a virgin chunk** leaves no data to see: invisible, and harmless only if the next
   non-zero write is also named or comes after promotion.

## exp 0446's three questions

1. *Does promotion select the second title's 17 eager heaps without the list, whole view or chunks?* Whole view, on the
   first detection in it. Whether the promoted set equals the 17 heaps is measurable in the log-only build (it prints each
   promotion with the view's name), not yet known.
2. *What selects the lazy ones (Wwise, SoundAlloc, UIStringAlloc)?* Under this rule a view is never imported whole unless
   promoted; a CPU-only view is never named by a job and never GPU-written first, so it stays lazy with no list. CPU-only
   protection at the map call is an extra signal, not needed for the rule.
3. *the first title's memory?* the first title promotes nothing (0 GPU-first chunks in 150 s), so it stays at the shared build's by-data cost.

## Next

A log-only build: rule 1 as a set (no imports), detection on virgin imports at job completion, and a journal line per would-be
promotion (view name, va, size, time, the chunk) plus every GPU-first write found outside the named set before its view's
promotion (the list that must be empty). Then, on the top session's word, the EAGER-off start with the rule live.
B (declared shader resources) is the fallback for whatever the list holds.

## The log-only result (ZP1, priv82 normal `fc5948da`, 11-26 08:35, 150 s, EAGER on, clean)

- Would-be promotions: view "anon" 0x5000000000 (3.4 GB) at 3.17 s (first GPU-first chunk 0x5002200000, named at
  1.53 s); view "anon" 0x2000000000 (618 MiB) at 35.07 s (0x2002800000, named at 1.49 s).
- **GPU-first writes outside the named set before their view's promotion: 45 chunks (90 MiB)**, all in view
  0x2000000000, first seen at the 30-s pass (0x2016200000 ... ~0x201be00000, contiguous, never named): per-view
  promotion would fault there in an EAGER-off start.
- Refinement proposed: promotion per run (the first GPU-first detection in any view promotes every GPU-writable direct
  view of this run). For the third title it falls at 3.2 s, before every unnamed GPU-first write of this run; the first title never
  detects one; the second title's first GPU-first chunks came by ~6 s.

## ZP2 and the live start PM1 (11-26)

- **ZP2** (priv83 `26b00840`, log-only, per-run promotion, EAGER on, 150 s, clean): promotion at 3.07 s; GPU-first chunks
  outside the named set before it: 0. Commit figures at 121.5 s: per view 3,412 MiB; per run, every direct view 10,235 MiB
  (29,288 views); per run, only views with a named target 4,984 MiB (EAGER's eager views ~4.1 GB).
- **PM1** (priv84 normal `9c75763f`, `k439/mkpm439.py`, `BC5_0439_PROMOTE=1`, EAGER off, named targets imported with spans
  under 64 MiB, K1R_FORCED; 10:14:50): **K1w at 2.745 s**: a GPU write at 0x50cd691000 into the K1r read-only cover
  (PERMISSION_FAULTS 0x4; the chunk never CPU-written, not imported; fault record `20261126-101456`). The detector (armed at
  1.007 s, 2,435 chunks) had not detected a GPU-first chunk yet: no promotion before the fault. Then gfx_0.0.0 timeouts,
  a failed ring reset and bc5-gpu-watch's kernel crash; reboot 10:15:45.
- Why ZP2 did not show it: in ZP2 that chunk was named only by a capped wide range (0x50bf87a000 + 256 MiB at 1.57 s; the
  live form does not import those) and never appeared as GPU-first, because under EAGER it already held data at the 1-s
  baseline (written before the baseline): limit 1 decided the run. "List empty" judged on a set blind to the first second
  was not a sufficient condition.
- Options (none taken): arm the detection from before the title runs (soft-dirty cleared at static initialisation); treat
  a capped wide span as a promotion of its view; B, the shader's declared resources.
