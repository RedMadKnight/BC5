# 0450 — lost fixes and re-found classes: an audit of the whole history

**Question.** The maintainer, 2026-12-04: we keep re-finding old bugs under new names, and fixes seem to have been
dropped along the way. (1) How many fixes did we remove by accident: a fix that once held a bug class shut, was taken
out by a refactor, a bake, a cleanup, a relevance audit or a removal list, and whose class then came back? (2) How
many times did we test a bug as a "new class" while it already existed under another F-number? (3) How do we put the
lost fixes back, and how do we stop doing this?

**Setup.** Laptop only: no box access, nothing pushed. Branch `exp/0450-lost-fixes-audit` from main `852b2ea8`
(2026-12-04). Sources read:
- the main history: 2,725 commits, 2026-09-28 to 2026-12-04;
- the 503 commits whose message names a removal, bake, cleanup, fold or revert;
- every diff under `backend/` that deletes a `getenv` or a `BC5_`/`KYTY_` word, and the history of
  `backend/kytyplus-patches/series`;
- `docs/HANDOFF.md`: 839 F-rows, read row by row;
- `experiments/*/README.md`, mainly 0262-0449;
- `experiments/0448-relevance-audit/` with its history map (commit `d0c7c67f`, on the 0448 branch, not on main);
- the private notes, read-only.

Method:
- **Classes were matched by fingerprints, not by names.** An index of every hex value of 8 or more digits shared by
  two or more F-rows gave 145 shared fingerprints. The ones that matter are:
  - slot words `0x12004bXXc8` / `0x12004bXX38`, stepping by 0x400;
  - owner values `0x9076d6d8c` / `0x907616589`;
  - BVH programs `0x909936c00`, `0x909939400`, `0x909939900`;
  - fault pages, GRBM status words such as `0xa0407028`, and the symptom.
  
  Heap addresses (`0x11d0…`) recur as context and were not used as evidence.
- **Each removal was checked twice:** the class it held was searched for in later rows, and the current source was
  checked (the patch series net of later removals, and `backend/src`), not the docs.
- **The work was split across four read-only readers** (Sep–Oct, Nov 1–20 and Nov 21–Dec 4 for removals, plus one for
  duplicate rows). Their claims were spot-checked: commit hashes resolved, F3 absent, `set_ring_deps` without a
  caller, and F949/F948/F395 citing none of their ancestors.
- The readers' full tables, with every removal checked, are in `raw/` (three removal slices and the duplicate
  classes).

## Result

### Question 1: fixes removed by accident whose class came back

About 50 removals of fix-like switches or paths were checked: Sep–Oct 15, Nov 1–20 15, Nov 21–Dec 4 22. On top of
those, about 110 names were folded or dropped as neutral in the cleanups of 11-01, 11-02 and 11-15 (spot-checked).

**5 fixes were removed by accident and their class came back.**
- **3 are still missing today:** F3, RING_DEPS and the held tail. The held tail has a successor only in the shared
  build's kit, not in the series on main.
- **2 were caught at once and restored the same day:** rl448 and nb448, both F949.

| # | Fix (switch) | Added | Removed (commit, date, why) | Class it held | Came back as | In the code now (source) | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | **exp 0430 F3, the stale-label preset**: at the writer's submit, a label that reads 0 is set to busy (`BC5_DIRECT_XQ_ACQUIRE`) | `49996e12`, `c31efc1e` (11-17) | bake d1388db0, merged in `747b69d4` (11-18, F859). Reason: "no tested run had it". The F10-F18 arms had all run with F3 off, while the shared build that had it showed none of the class. | F848, F849, F852, F853 (an acb's `== 0` wait on a +0x3c8 slot passes on a stale 0; `0x909936c00` dispatches on junk grids) | **F865** (11-20, u436sS3: five waits on `0x12004b4bc8..5bc8` dropped as met, grids of 1.8e19). The **12-03/04 junk read** (kitRi 143842, kitRx 012521, kitS1 102341). | Absent: no `XQ_` word, no preset code. F4 (`add_next_submit_dependency`, `backend/src/direct.cpp:1781`) and F10/F16/F18 (`ho430`) are present. | **LOST** |
| 2 | **Ring order across kernel rings** (`BC5_DIRECT_RING_DEPS=dcb`): a GFX job that dispatches starts after the compute rings' last jobs | `5a456258` (10-15, exp 0129); proven by exps 0321/0322 (F385/F386: 7 × 600 s clean against 11 hangs in 11 runs; the cost is within noise) | exp 0419 candidate G `c4e8b1b1`, on main as `a2468923` (11-15). Reason: "dead on one ring". That was true on 11-15. Way 2 put the acbs back on compute rings the next day (11-16, F846). | F332, F337, F338, F340, F371, F373, F375 (the acb's only wait on `0x12004b4fc8` met; a BVH build of `0x909939400`/`0x909936c00` that never ends) | **F848** that same night (11-16 21:38), then F852, F853, F858, F865 and the 12-03/04 junk read, all with the same label and program | Mechanism present but never called: `backend/src/direct.cpp:1772` reads `ring_deps_`; `set_ring_deps` (`backend/include/bc5/direct.hpp:220`) has no caller in the series. The fence array is sized for `kComputeRings = 4` (`direct.hpp:24`) while the layout has 10 rings. | **LOST** (partial holder: F399 hung with it on, so F3 is needed beside it) |
| 3 | **ADR 0013's held tail** (`BC5_DIRECT_HOLD_TAIL`): at an unmet game-thread wait, keep the wait for the GPU and hold the chain until its writer runs | `52b4920a` (10-24, on by default, F312) | The switch was folded on in `a8324c8b` (11-02). The producer (holder thread, `hold_keep_wait`) was deleted in `c4e8b1b1`/`a2468923` (11-15). Reason: "nothing could hold a chain on one ring". | F312 (given-up game-thread waits, long gaps); F262 family | **F859's play** (11-18: 39 waits given up on `0x12004b3c38`, `…5438`, `…7838`, filed as "an older, separate open bug"); the given-up wait beside F865; **F946** (12-02..04) on ten rings | Only remnants: patch 0001 lines 44837-45061 (`HoldCond`, `hold_release`). Its successor for the hang form, F951's `BC5_0448_SUBMIT_GATE`, is in the shared build's kit chain (kitRy, `mkr448y.py`/`mkfry.py`), not in the series on main. | **LOST** (partial; successor pending on main) |
| 4 | **Data releases to memory, not L2** (rm448's default) | 0448 line, bake (k) (12-03) | rl448, kitRm `85eea98b` (12-03), on by default as a candidate fix | F579 (owner value read back from L2) | **F949** at once (records 204612, 210014, 212023, 220810, 223029) | Restored as the default by kitRw `3484bbda` (`BC5_0448_REL_L2=1` keeps TC_L2) | LOST, then **restored** the same day |
| 5 | **The wait layer's time bounds** | old | nb448, kitRd/kitRe (12-03): no timed give-up, by rule | F262/F263 form, F946 | **F949** | Restored as the default by kitRv `01305809` (`BC5_0448_NO_BOUNDS` names the bounds to remove) | LOST, then **restored**. The bounds mask the re-arm race; they are not a fix of it. |

Not counted, but they belong on the same list:
- **The exit ladder:** replaced by ex448 in `7150d5e2` (12-02). Its class is open again on the successor (F950, F947).
  It is not counted as a loss because the successor is the faithful direction and is being finished (kitRx, kitS0).
- **GPU_CHECK_PRODUCT:** its row was dropped by cut T in `f6f7604a` (11-29). The junk grids came back, but F848 had
  the same grids on 11-16 with the row on, so this guard never held the class shut. F3 did.
- **mw439:** the fix for F881 existed in exp 0439's private build, but not in the shared normal build when F920 hit
  (11-24). This is a fix never carried over, not one removed.
- **Candidates removed before their deciding run:** ARGS_WB and ARGS_FLUSH (exp 0419 G). They were candidates, not
  fixes.
- **PIECES_FULL** (F137, the water's given-up waits): its word left in `a8324c8b` (11-02), but the piece code is still
  in the series (`full_prefix`, `piece_check`). The verdict is folded, not lost.

By period: Sep–Oct 0 lost (8 removed-OK, 7 replaced); Nov 1–20 3 lost (9 replaced, 2 removed-OK, 1 unclear:
`KYTY_BC5_SEMA_TARGETED_WAKE`, never measured on its target F451); Nov 21–Dec 4 2 lost and restored (9 removed-OK,
8 replaced, 1 unclear: the 0438 acb gate's role now that waits stay on the GPU). **Every loss still open dates from
one window, 11-15 to 11-18:** two "dead on one ring" deletions one day before way 2 brought the rings back, and one
bake that dropped the switch no arm had tested.

### Question 2: a bug tested as a "new class" while it already had an F-number

Counting rules:
- **Strict re-discovery:** a new row with no link to the earlier one, neither in the row nor in its experiment at the
  time.
- **Partial:** the row has no link, but its experiment does.
- **Acknowledged:** the row says the old class came back.

| Cluster (fingerprint) | First rows | Re-found as new | Kind | A fix of the first rows removed in between | Test series spent on the duplicate |
|---|---|---|---|---|---|
| **A. Slot stand-off.** A dcb `== 0` on a +0x038 slot (`0x12004b3c38`, `…4438`, `…4c38`, `…5438`, `…7838`) reads `0x907616589`; an acb `== 0` on a +0x3c8 slot (`0x12004b4fc8`, `…53c8`, `…77c8`) reads `0x9076d6d8c`; each is the other's writer. | F262, F263, F279, F282, F283 (10-21..22); F322, F336, F339 (10-24); F866's k438b cycle on `…77c8`/`…7838` (11-20) | **F946** (12-02, "the second title's slot handshake"; cites only F951) and **F949** (12-04; blames rl448/TC_L2 for the records F946 explains; cites neither F946 nor F262) | 2 strict | The 8-ms give-up `BC5_DIRECT_DCB_WAIT_MS` hid it and was removed by r438 (F867, 11-21) and exp 0443 (waits kept for the GPU). The held tail was removed on 11-15 (#3 above). | Exp 0448 kitRu, kitRv, kitRw (the REL_L2 and NO_BOUNDS A/B), kitRx, kitS0, the slot traces, kitS1; before that exps 0219-0227, 0255-0275 and 0438 (k438, k438b) |
| **B. Stale-0 slot wait, then the BVH chain on junk grids.** The acb `== 0` on `0x12004b4fc8` (or `…4bc8`-`…5bc8`) is met on a stale 0; `0x909939400`/`0x909936c00`/`0x909939900` run indirect dispatches on junk grids. | F322 (the re-arm mechanism) and F332 (10-24) | **F395** (10-26; links to "the F350 family", the lake row, which is the wrong link); F399 and F403 (partial: exp 0334 ties them to F332, but "the F403 class" then stood alone for about a month, cited by about 38 experiment READMEs); F848 (partial: exp 0430 names "the F403 family", but the row presents the stale-0 cause as new); the 12-03/04 junk read (partial, and never given an F-row) | 1 strict, 3 partial rows + 1 unnamed class | RING_DEPS (#2, 11-15); F3 (#1, 11-18); one ring and the product guard were dropped for way 2 (11-16) | F395-F403 line: exps 0330-0381, 0401-0412, 0419, 0428. F848 line: 0430, 0432, 0436, 0437, 0438, 0443. Junk read: 0448 kitRi, kitRx, kitS1. |
| **C. Kernel hold behind a page-table update.** CP on a WAIT_REG_MEM64 with no waves; a GPU unmap **or replace** with a job of the VM in flight. | F918 (3) (11-23: "… and a replace"), F942 (12-02) | **F948** (12-03/04; cites F4 and F949, not F918 or F942) | 1 strict | F942's own fix (unmaps as REPLACEs) made the trigger that F918 (3) had named | Exp 0448 kitRm, kitRo, kitRr, kitRt, and the bounds, flip-wait, memory and F4 arms ruled out on the way |

**Counts:**
- **4 strict re-discoveries** (F946, F949, F395, F948) in **3 clusters**.
- **4 partial:** F399, F403, F848, and the unnamed 12-03/04 junk read.
- **26 acknowledged recurrences:** F322, F336, F339, F371, F378, F416, F476, F506, F553, F558, F564, F568, F618, F660,
  F663, F677, F813, F847, F852, F853, F858, F865, F866, F870, F893, F908.
- A fix of the first rows was removed in between in 2 of the 3 clusters (A and B).
- The strict count is a lower bound: rows that share only a symptom, and no address, were checked only where they
  touched these clusters.
- **F92** (10-09) is **not** the 12-04 junk read. Its addresses are valid 40-bit heap addresses with a junk top byte,
  and it has no slot wait and no `0x909936c00`. **F403** is the junk read's likely ancestor, counted in cluster B.

### Question 3, part 1: the restore plan

The plan for the exp 0448 session is in [`RESTORE-PLAN.md`](RESTORE-PLAN.md): one kit (kitS2), every item behind its
own word, built and tested together ("fixes first, then test"). In order:
1. F3 back, first exactly as in `49996e12`, then in its writer-keyed form.
2. RING_DEPS back, sized for ten rings and guarded against the stand-off cycle.
3. A give-up counter that decides whether the held tail still has work to do now that waits are kept for the GPU and
   the submit gate is in.
4. The two catchers the 0448 history map asked for.
5. kitRy's fixes folded into the patch series on main, so that the source of the shared build is the one that is
   checked.

### Question 3, part 2: prevention

What went wrong, from the five losses and the four strict re-discoveries:
- **(a) A removal reason that described the layout, not the class.** "Dead on one ring" (#2, #3) stopped being true
  the next day.
- **(b) A bake that judged a switch by which arms had run it.** "No tested run had it" (#1): the arms were all F3-off
  variants, so no run tested whether F3 was needed.
- **(c) A new F-row named before a fingerprint search.** F946, F949 and F948 carried exactly the addresses of rows that
  a grep finds (`tools/scripts/f-row-fingerprints.py --slots 0x12004b77c8 0x9076d6d8c` lists F282, F322, F336, F339,
  F853, F866 at once).
- **(d) A fix that lives only in a kit chain, or a private build.** F951, F948's VA_SAME and F950's exit fix are in the
  shared build through 0448's `mk*.py` chain, not in `backend/kytyplus-patches/series` (D19 says main holds what the
  shared build is built from). mw439 was in a private build only (F920).

Proposed, with first drafts in this branch:
1. **The fixes ledger, `docs/FIXES-LEDGER.md` (new, first draft).** One row per class: its fingerprint, the fix that
   holds it, the fix's markers, and a status: ACTIVE, PENDING (kit only), LOST or RETIRED. Draft content: 18 class rows
   (11 ACTIVE, 4 PENDING, 3 LOST) and 2 RETIRED rows.
2. **A check, `tools/scripts/fixes-ledger-check.py` (new), and a CI job `fixes-ledger` in `.github/workflows/ci.yml`.**
   - An ACTIVE row whose marker is not in the series fails the check. The series is counted net: lines added minus
     lines removed, applied in `series` order. `backend/src` and, with `--tree`, an applied KytyPlus tree count too.
   - A RETIRED row with no "Retired by" entry fails the check.
   - LOST and PENDING rows are listed but do not fail it.
   - Verified here: the draft passes (20 rows, 0 failed). A copy with one marker renamed and one "Retired by" emptied
     fails with exit 1 and names both rows.
3. **A removal checklist:** for every bake list, cleanup, relevance-audit cut and "dead code" cut. Every item, in the
   commit that removes it:
   - name the ledger rows whose markers it touches;
   - grep the class's fingerprints in HANDOFF and in the experiments of the last two weeks;
   - check the stated reason against **today's** ring layout and titles (a "dead on one ring" or "unused by our titles"
     reason is void once the layout or title list changes; the project rules already say fixes are universal);
   - **run the class's original repro with the fix off**, on the current layout, to the first failure. "No tested run
     had it" is not a run with it off.
   - Then change the ledger row (RETIRED with the proving run, or a successor's markers) in the same commit. A removal
     with no proving run stays a switch, default on, until it has one.
4. **A new F-row rule:**
   - Before a finding gets a new F-number, run `tools/scripts/f-row-fingerprints.py` (new) with its label, owner,
     program, fault and status values; use `--slots` for slot words.
   - A hit means the finding goes under the old row (a dated "seen again" pointer, and the ledger row's "Seen again"
     column). A new number is given only when the fingerprints differ or the mechanism is shown to differ.
   - The new row says which rows it was checked against. This puts the memory rule of 12-04 into a tool.
5. **Kit fixes reach the series on main in the swap's commit,** so the check sees the shared build's real source.
   Until then a PENDING row is a warning to fold. The same holds for a fix proven in a private build (mw439's case).
6. **Pointers both ways:** when a class returns, the old row gets a dated pointer to the new record, as `d0c7c67f`
   did for F262/F283/F848/F852/F866/F946 on the 0448 branch.

## Verdict

**Passed (the audit answers its three questions).**
1. **5 fixes were removed by accident and their class came back.** 3 are still missing today:
   - exp 0430's F3 stale-label preset;
   - the RING_DEPS ring order;
   - ADR 0013's held tail, whose successor F951 is in the shared build's kit only.
   
   2 were restored the same day: the release to memory and the time bounds, both F949. The three open ones were all
   removed between 11-15 and 11-18, each for a reason that described the moment, not the class.
2. **4 F-rows tested a known bug as a new class** (F946, F949, F395, F948; 3 clusters), plus 4 partial cases (F399,
   F403, F848, the unnamed 12-03/04 junk read), against 26 rows that said they were an old class returning.
3. **The restore plan is `RESTORE-PLAN.md`, one kit with one word per item, for exp 0448.** The prevention drafts are
   in this branch: the ledger, its check with a CI job, the fingerprint search, the removal checklist and the new F-row
   rule.

None of it is tested on the box. Whether F3 and RING_DEPS hold the junk read and the stand-off on the current
ten-ring build is the kit's question. `TODO(verify)`:
- whether the 0438 acb gate still runs now that waits stay on the GPU;
- whether any game-thread wait is still given up on the current build (item 3 of the plan).
