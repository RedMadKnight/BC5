# gf439: the first title on x439gf (11-28 22:11-22:29, boot c3268e4b, stock; privgf lean / normal from the chain's build)

The build: archive 38d40d30 (0 errors, 0 warnings), normal 5ede0a08. Switch words: 661 -> 665 by the old count, 244 -> 248
debug-stripped. The four gained: FIRST_WRITE, GF_WIDE, K1R_FORCED, PIECE_WAITS.

## The check failed: the first title promotes nine views (decision a), +3.6 GiB GTT, at the memory wall

| Run | Build | flips/s | max frame | free memory: mean / min / s under 500 MiB | GTT max |
|---|---|---|---|---|---|
| first-SL1 | shared lean 17cfa2a2 | 59.15 | 66.8 ms | 5101 / 2642 / 0 | 8910 MiB |
| first-PL2 | privgf lean | 41.71 | 7501 ms | 1728 / 165 / 107 | 12520 MiB |
| first-PL3 | privgf lean | 40.03 | 6067 ms | 1786 / 192 / 97 | 12526 MiB |
| first-SL4 | shared lean | 58.40 | - | - | - |
| first-PN | privgf normal 5ede0a08 | - | - | 1772 / 194 / 104 | 12515 MiB |

GTT passes 9.5 GiB 11 s after each privgf run's start, well before the save load at about 40 s.

**What promoted, from the normal run's journal (capture play-20261128-2225).** All nine promotions were by wide spans
(decision a); none came from detection. The detector found no GPU-first chunk in 192 s, as on 11-26.

| Time | View | Size | Newly forced |
|---|---|---|---|
| 2.107 s | 0x1000000000 | 3232 MiB | 3230 MiB |
| 2.153 s | 0x400000000 | 184 MiB | 166 MiB |
| 2.373 s | 0x500000000 | 2172 MiB | 1168 MiB |
| 3.612 s | 0x10ca000000 | 4608 MiB | 4604 MiB |
| 31.234 s | 0x336430000 | 1147 MiB | 1128 MiB |
| 56.464 s | 0x3018c0000 | 285 MiB | 262 MiB |
| 66.954 s | 0x600000000 | 128 MiB | 116 MiB |
| 77.030 s | 0x3393d0000 | 1100 MiB | 0 |
| 81.311 s | 0x33b388000 | 1068 MiB | 0 |

- **Newly forced in all:** 10,674 MiB. GTT rose about 3.6 GiB, so most of it was already imported by data.
- **The detector's cost** (normal build, 192 s): 376 scans, 77,664 SEEK_DATA calls, 3,149,024 pagemap pages, 3,710 ms in
  all. 3,658 ms of that falls in the first 122 s: the first scans read the pages of the 6,163 chunks holding data. Each
  later scan costs about 0.3 ms.
- **The lean build says nothing of these promotions:** the wide-span path writes only to the journal, which lean does
  not have. A defect of its own: every promotion must print one stderr line in both builds.

**The wide spans.** 983 lines in 200 s; 152 of them (131 distinct) lie in a promoted view.
- Most start at addresses under no guest view (0xac00000000, 0xf000000000, 0xd000000000, ...) and import nothing.
  These are data words that pass dt412's pair rule.
- Their sizes are 256 MiB, the cap: a V# whose stride x num_records is larger, typically a raw buffer with an unbounded
  record count. A few are real mid-size spans (74 MiB, 156 MiB).
- The union of the wide spans inside each promoted view: 0x1000000000 1,779 MiB, 0x10ca000000 2,996 MiB, 0x500000000
  1,162 MiB, 0x336430000 299 MiB, 0x400000000 184 MiB. In all 6,421 MiB.

## What the rule must become (read from these data)

- **(b), the span imported up to its cap, is ruled out on this title:** the union is 6.4 GiB, against 3.6 GiB for
  whole-view promotion.
- **Narrowing a V# by its format and record fields does not work for these:** the record count is the unbounded value,
  so the span is not known from the descriptor.
- **The form that keeps the first title at the shared build's memory:** a wide span only ARMS its view; nothing is
  imported for it.
  - The run's promotion still needs a GPU-first chunk found by the detector, and the first title never has one.
  - The scan of an armed view can run faster, for example every 0.1 s in armed views only. Its cost after the start is
    small (about 0.3 ms a scan).
  - Its risk is PM1's: on the third title, a GPU write into a chunk named only by a wide span, before the detector has
    found any GPU-first chunk, faults.
  - In ZP2 (11-26) the third title's first GPU-first chunk was detected at 3.07 s at 1-s sampling. PM1 faulted at
    2.745 s, with the detector armed at 1.0 s and scanning every 0.5 s. Whether a 0.1 s scan from the process start
    finds it first is the open question; only a run answers it.
- **What answers it:** x439gf's own third-title part, now running with (a), shows whether the third title runs clean at
  all with first-write imports. The next form (arming only) then needs one third-title run in Performance from the
  plain path, with the black box, and the first title's S P P S.
