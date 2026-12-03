# Kit mca2: proposals 2, 5, 6 and 8 of the memory-copy audit

Prepared 2026-12-01 on the laptop. Nothing was run on the box, no shared build was touched, nothing is committed.
Source: `notes/mem-copy-audit/PLAN.md`; model: kit `notes/mca1`. Each part was built by a sub-agent from
`BRIEF.md` and then checked by me: I ran every part's dry run myself, applied all patchers together to one copy of
the unit in both forms, and read the combined diff of the test form (134 lines added, 6 changed). I did not re-read
every header line by line; each part's `NOTES-<part>.md` says what its author read and did not.

## Acceptance (the maintainer's rule of 2026-12-01)

As kit mca1's README: (1) same bytes: `BC5_MCA_CHECK=1` with the cut's word on shows `DIFFERENCES 0` on all three
titles and the cut's own counter is not 0; (2) no fault; (3) no lean regression beyond noise; (4) simpler, and it
reads or writes less. After acceptance the after-acceptance form is baked: no word, no compare word, old path gone.
For part p6 point (1) has one more line: `BUFFERS CHANGED 0`.

## The parts

| Part | Proposal | Word (OFF unless exactly "1") | What goes | Header in `src/bc5/` |
|---|---|---|---|---|
| `p2` | 2, the light-buffer probe | `BC5_MCA_PROBE_WALK` | the throwaway filter pass and its vector for every light buffer (1 full read and 2 full writes of the buffer, 1 allocation), and the second operand walk when something was dropped | `mca2_p2.hpp` |
| `p5` | 5, the mapping list from the kept index | `BC5_MCA_MAPS_INDEX` | in `heap_guards_apply`: the copy of the whole device mapping list (n x 24 bytes, n about 17,000-21,500) and its sort, per layout change | `mca2_p5.hpp` |
| `p6` | 6, pending compute buffers decided once | `BC5_MCA_ACB_ONCE` | per later poll of a pending acb: the refusal walk, the whole-buffer copy of an acb with an indirect dispatch, the wait-finding walk and the tail walk; the same refusal work again at submit | `acb_once.hpp` |
| `p8` | 8, one packet index per buffer | `BC5_MCA_PKT_INDEX` | per buffer on the submitting thread: 3 of 4 header walks of a dcb (2 of 3 for cc/hib and acb parts) and `ib_has_draw`'s partial walk | `mca2_p8.hpp` |

The compare word is `BC5_MCA_CHECK=1` for all parts, as in mca1: the old code runs too, the old result is used,
differences are counted per kind and the first 16 printed; each part prints its own summary line
`bc5-direct: mca2 <part> ...`. All words are read with plain `getenv`, so lean and normal both read them; none is
keyed to a title; nothing is kept between runs (p6 and p8 keep data only while a buffer is pending or being split).

## Proposal 8, said plainly

Of the unit's 14 full walks and 2 partial walks of one drawing graphics buffer:

- **3 full walks and 1 partial walk go** with this kit (14 + 2 becomes 11 + 1): `submit_split`'s loop no longer
  visits every packet, `ib_cond_past_end` and `f10_note` read the index, `ib_has_draw` reads a flag. `piece_check`'s
  wait scan becomes the one walk that builds the index.
- **4 full walks and 1 partial could go later**, each after a named restructuring that was not attempted:
  `register_label_writes`, `ho430::job_submitted` and the first `ib_chain::collect` read the chain's copy, possibly on
  another thread, and need offsets carried per chain segment and an answer for host prefixes; the heavy scan's length
  rule differs from the builder's in two places. The second `collect` (after the kernel call) is not a plain
  duplicate: it re-reads guest pieces against a newer mapping snapshot.
- **6 full walks stay**, each for a named reason:
  - the tracker apply (unit 10627): it is the state tracking itself, F204 ("a register-state prefix in front of the
    title's drawing buffers removes it");
  - `k1f412_pass`: exp 0412 K1f and exp 0434, it imports what the buffer names, against the live mapping index;
  - `hint_targets`: it reads the register tables at submit on purpose (unit 14610-14612, run 29: "52 unmapped
    operands in the first frame DCB");
  - `fp439::walk`: F249, the flat-aperture program fix;
  - the indirect/program walk: exp 0038/0052/0054, live arguments and the drop list;
  - `SoftCp::execute`: after the fence, live labels and the COND_EXEC flag, its own length rule (ADR 0005 §3).
- No walk on the submitting thread turned out to be a hidden bug guard.

The label writes are **not one list**: `submit_split`, `f10_note`, `register_label_writes` and `ho430::at_wait` each
use a different length condition. So the index holds offsets only and every reader keeps its own per-packet test.

## What each part's author found that changes the audit's design

- **p5:** only `heap_guards_apply` is cut. `sync_mappings` (unit 4513) is left: its first pass unmaps stale mappings
  in the order of the copy (creation order), which the address-sorted index cannot give back, so the order of unmap
  calls would change; and it appends to its private list anyway.
- **p6:** the ring INDEX is not kept, only the refusal reason. `w428_queue_ring` counts its calls and moves a busy
  guest queue at the 256th (unit 6547-6559, exp 0428 iteration 2), and the polls are among the counted calls: asking
  less often would move queues later. That call stays per poll.
- **p2:** `memory_operands` + `mapped` alone is NOT the filter probe's predicate (it differed in 1,130 of 240,000
  streams: the filter never reaches the mapped test for waits, GDS copies and packets the table drops). The walk
  applies the filter's own per-packet rule through the backend's public functions; no backend patch.
- **p8:** see above; also audit/mca1's mention of a chain "NOP-ing of a COND_EXEC tail" does not exist in the lines
  read.

## After-acceptance forms, with the line counts said plainly

`bash apply_mca2.sh final <unit dir>` on the ORIGINAL unit. With kit mca1's unit patcher and all four parts the unit
has 17,235 lines, the same count as today (mca1 +10, p2 -14, p5 -12, p6 -6, p8 +22), and four new headers.

| Part | Unit lines | Header (lines) | Fewer reads/writes? | Less code? |
|---|---|---|---|---|
| p2 | -14 | `mca2_p2.hpp` 103 (56 of code) | yes | **no** (about +40 of code) |
| p5 | -12 | `mca2_p5.hpp` 65 | yes | **no** (+53) |
| p6 | -6 | `acb_once.hpp` 205 | yes, per poll | **no** (about +200) |
| p8 | +22 | `mca2_p8.hpp` (the test header, trimmed by a define) | yes | **no**: "fewer walks, not less code"; `ib_cond_past_end`, `f10_note`, `ib_has_draw` and `submit_split`'s loop body stay for host-built buffers |

**None of the four final forms is less code than today.** Each reads, walks or copies less. If "uproszczenie" in the
maintainer's rule means fewer lines, these four meet only its second half; that is his reading to make, and p6
(the largest addition for a per-poll saving nobody has counted on a title) is the one I would ask him about first.

## Checks made on the laptop

`bash dryrun_all.sh <unit dir> <backend dir> <mca1 kit dir> <new work dir>`; output `dryrun-all-laptop.txt`: **PASS**.
VS clang++ 22, `-std=c++20 -Wall -Wextra -Werror`, each changed block compiled alone as normal and as lean.

| Part | Header test against copies of the old code | Stand-in on blocks cut from the patched unit | Mutation check (by hand) |
|---|---|---|---|
| p2 | 240,000 streams through the real `policy::filter` + 240,000 with random tables and options | 120,000 buffers; word off / on / on + check and the final form: one hash `f1fee98a5147e7e5`; DIFFERENCES 0 | 7 mutations fail the test; one passed until the generator was widened |
| p5 | 3,000 rounds, 993,943 mappings, on the backend's real `mapping_index.hpp` | 550 passes; one hash `d719553f0028431b` in every form; list copies 442,982 entries off, 0 on | 2 mutations fail; the compare word reports 307 differences for one |
| p6 | 600,000 walks, 864,885 ring questions | 332,640 acbs; one hash per `MEC_INDIRECT` setting in every form; CHANGED 0, DIFFERENCES 0 | 2 mutations fail |
| p8 | 400,000 streams, 2,341,230 pieces; 1,551,763 arbitrary pieces refused | 59,314 buffers; one hash `01e47a787f2ba116` in every form; 312,709 reader calls compared, DIFFERENCES 0 | 2 mutations fail |
| together | - | all test forms on one unit (with mca1's): md5 `dbe70c04797abc51f556552d05a83639`; all final forms: `4331b8462abbf6416e47a913fe60a639`; a second application refused | - |

## What is NOT verified (read before queueing)

- **No whole compile.** The unit builds only on the box. Each part compiled its own changed blocks between stand-ins;
  the four parts were never compiled in one translation unit, and never with GCC. The `#include` lines were never
  compiled in their place.
- **No real title stream and no timing.** Every stream is generated.
- **p6's premise is unproven:** that a pending acb's dwords do not change between its first poll and its submit.
  With the cut on and the compare word off nothing guards it. Only a normal run per title with
  `BC5_MCA_ACB_ONCE=1 BC5_MCA_CHECK=1` and `BUFFERS CHANGED 0` settles it; a non-zero count ends p6.
- **p8's assumption:** the title does not rewrite the buffer it is submitting during one `submit_split` call (which
  can sleep at a wait). Today's walks rest on the same thing among themselves; the compare word shows it.
- **p2:** the box's `policy.cpp` and table were not read; dry-run step 1 against them decides. With the walk on, a
  light buffer is seen once instead of twice by the CONTEXT_REG_RMW count and the register catcher (diagnostics).
- **Box sources:** anchors are checked against unit `49237a33` (LF) and the laptop's backend at main f6f7604a only.
- **Close-time summary lines** are not wired into the unit for p2, p5, p6; they print periodically in the normal
  build. Counts work in lean.
- Closed register: each `NOTES-<part>.md` starts with it. No part is a rerun: p2 and the tracker-copy were named and
  "not built" (exp 0432); p5, p6 and p8 have no earlier attempt.

## Order on the box (the top session's)

1. Whole compile, normal and lean, of the test forms (mca1 + mca2 together or one part at a time).
2. One normal run per title with all words and `BC5_MCA_CHECK=1`: every summary line `DIFFERENCES 0`, p6
   `BUFFERS CHANGED 0`, every "took" counter above 0.
3. Lean runs with the words on, no compare word: no fault, flips/s inside the noise.
4. Bake the final forms part by part (each is independent of the others).

## Files

`BRIEF.md` (what each part was asked to do), `apply_mca2.sh`, `dryrun_all.sh`, `dryrun-all-laptop.txt`, `MD5S.txt`,
and per part `p<N>/`: header(s), `test_p<N>.cpp`, `mkp<N>.py`, `mkp<N>_final.py`, `standin_p<N>.py`,
`dryrun_p<N>.sh`, `dryrun-p<N>-laptop.txt`, `NOTES-p<N>.md`.

## Added 2026-12-01 (for the box)

- `apply_mca2.sh final` and the chain now install p8's header WITHOUT its test block (`p8/mkp8_final_hdr.py`: 452 ->
  195 lines; it preprocesses to the same text as the full header with `BC5_MCA2_P8_FINAL` defined, checked with the
  compiler), so the baked tree holds no kit word.
- Both kits apply to the unit after bake 0448b (787ab0d3): `dryrun-all-laptop-787ab0d3.txt`. No anchor lies near the
  bake's block.
- The chain, the bake kit and their stand-in dry runs are in `notes/mcabox/`.
- The maintainer on "less code?": the cuts need not shrink the code, they must lower the reads and writes. The
  line counts above stay as a record; they are not a criterion.
