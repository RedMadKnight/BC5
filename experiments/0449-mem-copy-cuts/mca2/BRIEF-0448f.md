# Kit mca2: re-anchoring a part onto bake 0448f (b) — brief (2026-12-02)

Read `<laptop-work>\notes\mca2\BRIEF.md` first (the original brief: limits, rules, compare word, the
two forms, the tools on this laptop). Everything there still holds. Then read your part's folder in full
(`NOTES-<part>.md`, the header(s), the test, both patchers, the stand-in, the dry run) — you are changing that part.

## What changed

The shared tree moves today to bake 0448f (b): exp 0439's private build (priv113) merged into the shared unit, the
ten-ring path, "every stand-in rewritten". Your part's patchers were written against the unit 49237a33 and still
applied up to bake 0448d (unit 9102ff4e). On the new unit they stop at an assertion.

- The new unit, LF, md5 3ac8bbf4, 23,539 lines (was 17,224):
  `<laptop-scratch>\unit-f\src\libs\bc5LleAgc.cpp`
  with its headers in `...\unit-f\src\bc5\` (26, five of them new: f4p0439, sr0439b, sr0439c, tc0439, vf0439).
- The previous unit (bake 0448d, 9102ff4e) for comparison: `...\scratchpad\unit-d\src\libs\bc5LleAgc.cpp`.
- The new backend (main's with bake 0448f's changed and new files): `...\scratchpad\be-f\` (`src\direct.cpp`
  2fb13fe4, `src\policy.cpp` 85aa4072 — CHANGED, `src\state_stack.cpp` 9a6010af, `include\bc5\direct.hpp` 5dcd5164,
  new `include\bc5\cs0439.hpp`, `dk0439.hpp`, `sr0439c.hpp`). The repo's own backend (`<laptop-work>\bc5\backend`)
  is the 0448d one. `be-f\include\bc5\cs0439.hpp` needs POSIX headers; on this laptop add
  `-I <laptop-work>\notes\mca1\kit\posix-stub` (stand-ins for `sys/mman.h` and `unistd.h`; never on the box).
- The bake's patch for reference: `<laptop-work>\notes\e448\bake0448fb-kit\0007-bc5-bake0448f-b.patch`
  and its README. Do not touch that folder.

## Your task

1. Find out why each anchor or asserted fact fails on 3ac8bbf4, by reading the new code around it. Then decide, with
   file:line of the new unit, for each thing your part cuts: (a) still there, same meaning: re-anchor; (b) still there
   but changed so that the cut must change (say how and change it); (c) gone or rewritten so that the cut is obsolete
   (say so; no patch for it); (d) new code on the same path that the cut's premise must now cover (for example new
   readers or writers of the same data between the walks you replace, new callers, new threads, new kinds of buffers):
   cover it or fall back for it, and prove it.
2. Make BOTH patchers (`mk<part>.py`, `mk<part>_final.py`) apply to 3ac8bbf4 AND still to 9102ff4e (anchors, not hashes;
   where two forms of the code exist, accept either and assert one of them is there). Keep every safeguard (exactly-once
   anchors, refusal on a second run, `#if` balance, LF/CRLF kept).
3. Re-run your part's own tests: the header test (if the header changed) and the stand-in, now cut from the PATCHED
   3ac8bbf4 unit and compiled against `be-f` where it links backend code; normal and lean; word off / on / on +
   `BC5_MCA_CHECK=1`; one hash, DIFFERENCES 0; the final form gives the same hash. Then also on 9102ff4e (nothing lost).
   Mutation check by hand once on the new code: the test must fail when a new guard you add is removed.
4. Update `dryrun_<part>.sh` so that it runs on either unit, and keep its output for 3ac8bbf4 as
   `dryrun-<part>-laptop-3ac8bbf4.txt`. Update `NOTES-<part>.md` with a new top section "Bake 0448f (b)" (what failed and
   why, classes a-d with lines, what you changed, the new counts of what goes and what stays, what you could not verify).
5. Write only inside your part's folder (and a `work\` subfolder you delete at the end). No ssh, no git changes, no edits
   to sources outside your folder.

## Your final reply

The folder; for each failed anchor its class (a-d) and the line in 3ac8bbf4; what changed in the cut; the dry-run lines
(hashes) on 3ac8bbf4 and on 9102ff4e; md5 of the patched units (test form and final form) on 3ac8bbf4 when your part is
applied ALONE to it; what you could not verify. Say plainly if the part should be dropped on 0448f.
