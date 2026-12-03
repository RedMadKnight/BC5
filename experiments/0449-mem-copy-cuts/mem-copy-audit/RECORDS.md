# Memory copies and scans: the records (step 1)

Read-only audit of 2026-11-30, laptop only. Sources: the 446 experiment READMEs, `docs/HANDOFF.md`, the ADRs,
`docs/console-vs-host.md`, the patches README. Main checkout at `f6f7604a` (bake 0448a).

## How to read this file

- The full tables are in `parts/` (1,443 rows in all). This file is the index and the rows that carry the audit.
- Numbers are quoted as recorded. Nothing was computed or re-measured.
- **Lean column:** the project counts performance only from lean builds. Almost every cost split below is from a
  normal build. The few lean rows are marked. Lean builds exist since exp 0177 (`KYTY_BC5_LEAN`).
- Rows from sub-agents' reads were spot-checked at the source line where the row says "checked"; the others are as
  the sub-agent copied them.

| Part file | Range | Rows | Register entries | Coverage limit |
|---|---|---|---|---|
| `parts/records-0001-0200.md` | exp 0001-0200 (no 0161) | 162 | 41 | keyword extract; full text only for 14 cost-heavy READMEs |
| `parts/records-0201-0340.md` | exp 0201-0340 | 123 | 17 | keyword hits plus context |
| `parts/records-0341-0411.md` | exp 0341-0409 (0410, 0411 do not exist) | 165 | 27 | 0380, 0381, 0401, 0408 at hit lines only |
| `parts/records-0412-0448.md` | exp 0412-0448 | 434 | about 40 | 0432, 0436, 0437 in full; 0412, 0415, 0438, 0439, 0443, 0448 by hits |
| `parts/records-handoff.md` | HANDOFF, ADRs, docs | 559 | 202 closed approaches; 18 mechanisms with their reason | table 3 has duplicates |

## A. The submit path: what one frame costs

| Source | What was measured | Number | Build, title form | Lean? |
|---|---|---|---|---|
| 0162 l.44-47 | submissions and dwords; game thread in the host | "4,000-5,000 submissions a second (130 a frame ...), 5-6 M dwords/s"; "12-13.6 ms inside the host (prepare 6-7: filter 1.1-1.3, nested copies 0.8-1.0, copy 0.3, tracker 0.4; cs 4.5-5.1)" | second title, gameplay, one ring | no |
| 0432 l.406-415 (checked) | per frame, under the device mutex | jobs "31.5 (23.3 acb of ~1,270 dwords, 8.2 dcb of ~10,000)"; lock held "18.4 ms", lock wait "7.6 ms"; dcb "probe / syncs / device call" "1.20 / 3.14 / 4.40 (2.25, 0.04, 1.81) ms"; by part "kernel submit 4.8 ms a frame", "syncs 6.3 ms", "backend's prepare 2.9 ms", "probe 1.3 ms" | second title, shared normal `0de9349b`, run d432S7 | no |
| 0432 l.476-483 | per dcb submission | mutex wait "0.42" ms; under the mutex "1.19" ms; "kernel submit / prepare / sync / probe 0.23 / 0.28 / 0.36 / 0.13" | same | no |
| 0438 l.1400-1403 | per frame, typical 15-40 ms frames | interval "21.9", inside "5.7 (1.3 / 2.0 / 2.0)" (sync / prepare / cs), at the flip "5.3" | second title, shared normal `f345db74`, RT on, 4 rings | no |
| 0438 l.537-543 | bc5-ring thread, six runs of 360-420 s | "prep-direct-sync 16.8-21.8 s; prep-filter 8.5-10.6 s; prep-pre 3.3-4.3 s; ... prep-hints 0.6-0.8 s"; "dev-mutex 37-46 s, backend+ioctl 58-72 s" | second title, normal | no |
| 0438 l.2048-2051 (checked) | host share of a frame, perf | "In short frames the host's share is ~3.4 ms. Its top symbols: `submit_now`, `full_state::Tracker::emit_prefix` / `apply_level`, and `__memmove_avx_unaligned_erms`"; long frames "only to ~5.5 ms" | second title, lean `90cc275a` | **yes** |
| 0437 l.67-76 | 128-submission windows, three runs incl. a 57-minute play | "probe 27.7 / 38.3 / 117.5 s"; "views 10.9 / 25.3 / 128.1 s"; "maps 5.9 / 13.5 / 74.5 s"; "anonymous sync 11.3 / 12.5 / 61.8 s"; hints "18.3 / 25.2 / 41.1 s" | second title, normal (0432 build 5 code) | no |
| 0437 l.79-80 | view list rebuilds | "86,004 rebuilds in 3,035 s of play, 28 a second" over "29,172 views" | second title, normal | no |
| 0360 l.253 / 0367 l.25, 96 | the full-state prefix | "`emit_prefix` 27.5 %: ... a byte-by-byte scan of 28,672 register slots"; "~1,150 dwords" per drawing dcb; "~14 ms/s" of the render thread | second title, fight, one ring | no |
| 0061 | the filter | "6.4 -> 1.8 ms a frame" at about 355,000 dwords a frame | second title | no |
| 0346 l.206-217 | mapping list copy per job | "~19,400 userptr and shared mappings" copied and sorted "~118,000 times in 600 s"; filter "0.47 ms" -> "1.70 ms" per frame; fixed by the lazy table | second title | no |
| 0259 l.101 | timeout probe copy of each buffer | "about 11 MB/s of memcpy at S6N's 2.8 M dwords/s" (an estimate) | second title | no |
| 0406 l.73 | the same probe | "every async job copies its whole submitted IB and offset list into heap vectors ... at ~965 submissions/s; IBs up to 1.67 M dwords" | "Not measured." | no |
| 0439 l.5364 | syscalls per frame | "~75 futex ..., ~55 fstat (the direct sync's memfd st_blocks check, two kinds per submit), ~27 ioctl (the submits): ~1 ms a frame" | third title, lean, pinned run | **yes** |

There is **no record of the filter / tracker / copy split of an ordinary frame on a lean build of today's code**.
The only numeric split after exp 0162 is one anomalous frame (0432 l.183: "copy 1063.8", a slot resize).

## B. Mapping upkeep (sync, views, mapping list)

| Source | What | Number | Build, title | Lean? |
|---|---|---|---|---|
| 0016 l.782 | kernel walking userptr pages | CS ioctl "27.8 ms" per submission; "127 s of the run's 223 s" | first title, userptr era | no |
| 0037 l.23-34 | sync per frame | "34 -> 8 ms a frame"; "11,500 views ... rebuilt ... on every sync: 51 ms of every 128 submissions" | second title | no |
| 0103 | forced sync walk for a light buffer | "9.0-9.8 ms a frame", "0.2 ms with the knob" | second title | no |
| 0109 | mapping list copies | "12,000 mappings about 120 times a frame; menu 37 -> 49 fps once removed" | second title | no |
| 0167 l.43 | range table | "~14,000 ranges", three full copies and sorts per AMM map | second title | no |
| 0169 l.22-33 | direct sync | "11.1 s of 100 s of gameplay"; "169 rebuilds of ~26 ms" against ~17,000 mappings; after "4,497 -> 295 ms" | second title | no |
| 0288 l.63 | direct syncs in a play | "180 s of the 1,742-s session on the game thread" | second title, normal | no |
| 0438 l.1025 | direct sync full passes by part, t 420 s | "views 12.75 s, scan 7.78 s, merge 2.57 s, drain 0.11 s, maps 16.12 s"; "464,199 fast and 9,292 full passes" | second title, normal | no |
| 0438 l.2295-2304 (checked) | copies of 256 KiB or more, by thread | "366,421 copies"; game-main "213,154 ≈ 350 GB" (host range tables, "not guest data"); bc5-ring "58,549 ≈ 40 GB" (`sorted_mappings()` 52,935); bc5-chainwd "34,837 ≈ 44 GB"; kyty-gpu "12,309 ≈ 51 GB" (3-7 MiB uploads) | second title, shared lean `d3485ed4` with a recording shim, his scene, RT on | **yes** (diagnosis) |
| 0415 / 0432 | `/proc/self/maps` walk | "41-43 ms a walk", "82-85 a minute", "finds nothing"; with item W "149 walks against about 500; anon sync 880 against 3,174 ms" | second title, normal | no |

Note on the 0438 copy record: it predates the A1 / A1P / A2 bake of the same evening (range tables as maps,
`sorted_mappings` as a chunked index). No record repeats the shim after it.

## C. Bulk data: frame, uploads, files

| Source | What | Number | Build, title | Lean? |
|---|---|---|---|---|
| 0351 l.24-30 (checked) | presenter per flip | buffer "33,423,360 bytes"; "The preparation takes 2.01 ms per flip"; "`ResolveSurface`, the read and detile, is 1.42 ms" | second title, 3840x2160 | no |
| 0249 / 0252 l.46-50 | tiler scratch | pool off: "9,216" buffers, "195 GiB allocated and freed in ... 300 s"; pool on: "3" buffers, "99.97 % reused" | second title | not stated |
| 0122 l.62-68 | DMA snapshot | per-slot: "28,748 (7.9 GB)" per run; shared ring: "6,222 (178 MiB)" | second title, menu | no |
| 0448 row 24 | DMA snapshot today | "A memcpy of about 720 KiB twice a frame (F146)" | from F146, not re-measured | no |
| 0330 l.263 | package reads in 194 s | mount read "36,335 MiB" for "20,424 MiB" asked; ratio "1.80" -> "0.99 / 0.93" (0331) | second title | no |

## D. Scans, searches and diagnostics

| Source | What | Number | Build | Lean? |
|---|---|---|---|---|
| 0022 l.35 | crash journal and dumps | "80.9" ms of a 167 ms frame; "842,600 files, 5.6 GB" | first title, normal | no |
| 0288 l.86 / 0439 | `BC5_DIRECT_BREAKDOWN` SEEK_DATA walk | "25-80 s per pass on the game thread"; 0439: "2,420 s of run a's 2,600 s in gaps" | diagnostic | no |
| 0380 l.1327 | flight-recorder scan via `process_vm_readv` + `mincore` | "11,347.8 MiB resident ... 21,540 mappings ... in 8.92 s"; "18 flips" in that 10 s against 387-410 | private normal | no |
| 0381 l.924 | dispatch journal left on | "1,919 s, not 120 s"; "38 GB journal" | normal | no |
| 0412 | search by value before submit | "3.3-3.4 s of the submitting thread in 41 s, about 790,000 table reads" | private normal | no |
| 0379 l.163 | zero scan of two eager heaps | "0.46-0.66 s" and "0.91-1.15 s" per scan; canary "Every 50 ms" | private, RT on | no |
| 0288 l.160 | journal, normal against lean | "98 MB + 0.19 MB" against "0.06 MB log, no journal"; swap-out "309 MiB" against "30 MiB" | both | both |
| 0448 rows 8, 25 | diagnostics inside lean | "about 500-570 [lines] sit inside `#ifndef BC5_LEAN`; the rest is gated at run time"; backend "has no lean form"; "About 20 `now_ms()` reads per submit in D and about 10 clock reads per submit in AGC" | code read | n/a |

## E. Closed register: attempts to remove or merge a copy, walk, scan or poll

Only entries that bear on the proposals in `PLAN.md`. The full registers are in the part files.

| Exp | What was tried | Verdict, quoted | State |
|---|---|---|---|
| 0346 | mapping table copied per job made lazy | kept, clean | integrated |
| 0367 (F483) | C1: `emit_prefix` without the byte scan, byte-identical | "-80 %" of its samples, "No measurable frame-rate gain."; "kept as a candidate for later" | not integrated (the scan is still at `full_state.hpp:104-108`) |
| 0367 / 0406 | C2: no tracker copy in `piece_check` | "It is not built."; "about 6 µs per dcb" | not built |
| 0379, 0412 | zero-page skip | F818 "unsound by design" | closed, removed in exp 0442 |
| 0412 | K1r cover pass by binary search | "want" 18.8-20.3 ms -> about 3 ms | kept |
| 0415 | S2 kept view list | "saves nothing as built" | off |
| 0415 | S5 anonymous walk on a thread | under-mutex 2.9-3.3 s -> 0 | returned as 0432 W, kept |
| 0432 | A `ANON_EVENTS` (events instead of the walk) | "a regression" (10.6-11.2 flips/s) | off |
| 0432 | V `VIEWS_KEPT` | "still slower than off" | off |
| 0432 | X `MAPS_DIFF` | never taken: "by diff 0, the old way 5,122" (`k1r` on) | off, untested in play |
| 0432 | M merge instead of sort; D; S/P; W | maps "3,490 -> 1,683 / 1,443 ms" | kept |
| 0432 | throwaway probe pass, duplicate table read, `emit_prefix` cut, tracker copy | named in the inventory, "not built" | open, never tried |
| 0436 | kernel submit outside the device mutex | route "+9 %, no overlap"; scene "no gain" | baked |
| 0437 | vg437: view list keyed on a direct-ranges generation | laptop test only; one run "view builds 14076 against 15158" | candidate, unmeasured |
| 0438 | u438: `k1f412` walk outside the mutex | "does not show at the frame level" | not baked |
| 0438 | e438 build 11: incremental views and maps | "refuted" (views 24-29 against 11-12 s) | closed |
| 0438 | build 12: in-place mapping index | "about 1 s per 420 s saved" | closed |
| 0438 | A1 / A1P / A2 | lean first-title A/B overlapping; second-title gain "unmeasured" | baked |
| 0442 | bake 1c cost fixes (`GC_NOCOPY`, `CS_SKIP`, `SNAP_GROW`) | first lean run "failed and was undone"; 1c+1d deployed afterwards | baked |
| 0448 | DMA snapshot, flat chain copy, soft-CP replay waits | "suspect", each with its own proving run | owned by exp 0448 |
| 0351 | removal of the presenter's range invalidation | parked (0.49 ms) | parked |
| ADR 0017 / D32 | direct display | "proposed, nothing wired in"; D32: the target | decided, not built |
