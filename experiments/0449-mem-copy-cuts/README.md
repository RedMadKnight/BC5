# 0449 — mem-copy-cuts

**Question.** Where does BC5 copy or scan the same memory more than once, and which of those passes can be cut so
that the same bytes reach the GPU with fewer reads and writes, with no fault and no lean regression?

**Setup.** BC-250 box, ten-ring amdgpu module (compute_pin=1). The cuts are each behind a word, off unless "1", with
the compare word `BC5_MCA_CHECK=1`. Under that word the old path also runs, the two results are compared, the old
result is the one used, and each part prints `DIFFERENCES n`.

| Cut | Word |
|---|---|
| 1 | none: a lean compile-out |
| 3 | `BC5_MCA_ONE_COPY` |
| 4 | `BC5_MCA_SURVEY` |
| 7 | `BC5_MCA_PREFIX_FAST` |
| p2 | `BC5_MCA_PROBE_WALK` |
| p5 | `BC5_MCA_MAPS_INDEX` |
| p6 | `BC5_MCA_ACB_ONCE` (dropped) |
| p8 | `BC5_MCA_PKT_INDEX` |

Folders:
- `mem-copy-audit/`: the read-only audit (RECORDS, PASSES, PLAN with the acceptance rule).
- `mca1/`: kit mca1, cuts 1, 3, 4 and 7, with the unit and backend patchers, the header, tests and laptop dry runs.
- `mca2/`: kit mca2, parts p2, p5, p6 and p8, each with a header, test, patchers, a stand-in and a dry run.
- `mcabox/`: the box side.
  - `mcachain.sh` (the chain) does the build, the backend tests and the per-title steps. Each title gets one `<t>-cmp`
    normal run with every word of the batch plus the compare word, then lean `<t>-offK`/`<t>-onK` pairs
    (`MCA_PAIRS`, `MCA_PAIRS_<t>`) and an optional `<t>-base` run with no word. It also handles R55, the 60 MiB
    memory floor and the screenshots.
  - `swapmca.sh` and `undomca.sh`: the bake kit.
  - `standin/`: the laptop stand-ins.

Batches run with `MCA_BATCH`: 1 = `1 3 4 7`, 2 = `1 3 4 7 p8`, 3 = `1 3 4 7 p8 p2 p5`.

**Result.** 2026-12-02. The runs' outputs are on the box under `~/bc5-work/mca/raw-test*`. The screenshots are under
`~/bc5-data/priv/mca-shots/` on the box, private and not in git.

Batch 1 on bake 0448d (unit 9102ff4e → 151d36fa), second and third titles, 10 steps clean:
- mca1 `DIFFERENCES 0` in every sub-count:
  - third title: 81,920 jobs;
  - second title: 344,064 jobs;
  - no fallback to the old copy.
- Lean flips/s:
  - third title: off 23.84 / 25.37, on 25.48 / 25.50 (+3.6 %);
  - second title: off 34.20 / 32.86, on 30.78 / 32.75 (−5.3 %, beyond the off spread with 2+2 runs: unsettled).

Batch 2 with p6 on bake 0448f (unit b2d352b5 = 3ac8bbf4 plus exp 0448's fp448/gw448/cs448c lines):
- Third title clean. Lean +0.4 %.
- Second title's compare run:
  - p6 reported `BUFFERS CHANGED 104`: the guest rewrote compute ACBs on queue 0 while p6 kept their answer.
  - Then a comp_1.1.0 → gfx ring timeout at 80 s.
- A baseline of the second title with every word off (`t2-base`) hung the same way at 18 s. The hang is 0448f's
  (handed to exp 0448), not the cuts'.
- **p6 is dropped for good**: its premise is false. The chain refuses it.

Batch 2 = `1 3 4 7 p8` on bake 0448f, third title only (unit → e437e058). 5 steps clean:
- `DIFFERENCES 0` for mca1 (45,056 jobs) and p8 (122,880 calls).
- Lean off 29.69 / 29.85, on 29.81 / 30.38 (+1.09 %).

Batch 3 = `1 3 4 7 p8 p2 p5` on bake 0448f, third title only (unit → ddf72c10). 5 steps clean:
- `DIFFERENCES 0` for mca1, p8, p5 (64 passes, 184 hole walks) and p2.
- p2 saw only one probe in the run: a thin sample.
- Lean off 28.15 / 29.73, on 28.79 / 29.55 (+0.79 %).
- Memory the same with the cuts off and on.

The maintainer looked at four screenshots (third title, batch 2; second title, batch 1) and judged them clean.

**Verdict.** Inconclusive overall; per cut:
- **Passed on the third title (0448f):** 1, 3, 4, 7, p8 and p5.
- **p2:** passed, on a thin sample.
- **Batch 1 on the second title (0448d):** byte-identical, with an unsettled lean −5.3 % from two runs each.
- **p6:** failed (dropped).
- **The second title on 0448f:** not tested until exp 0448 fixes the comp_1.1.0 hang there.
