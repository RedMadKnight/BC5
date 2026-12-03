# Kit mca2, part p5: the mapping list from the kept index (audit proposal 5)

Word: `BC5_MCA_MAPS_INDEX` (off unless exactly `1`). Compare word: `BC5_MCA_CHECK=1`. Prepared 2026-12-01 on the
laptop; nothing was run on the box, no source was edited, nothing is committed.
Unit: `src/libs/bc5LleAgc.cpp`, LF, md5 `49237a33ba243ba855af4040a077eba8` ("U:" below). Backend: `backend/src/direct.cpp`
md5 `c666fb632c078059daae2e9d3e108ece` ("D:"), `backend/include/bc5/mapping_index.hpp` md5 `39952c48...` ("X:").

**Result in one paragraph.** Of the two sites, one is cut and one is left out. `heap_guards_apply` (U:5559-5560) no
longer copies the whole mapping list and no longer sorts it: it takes one snapshot of the kept index and
`scratch_fill` walks that snapshot together with the zero pieces the pass adds. `sync_mappings` (U:4513, 4528) is
**not changed**: its copy is not the same data in the sense that matters there (the order of the copy decides the
order of its unmaps), it has no sort to save, and it needs a private list it can append to anyway.

## (a) Closed-register check

Searched `experiments/*/README.md` and `docs/HANDOFF.md` for `heap_guards_apply`, `learned_apply` (its name before
exp 0442), `have_insert`, `scratch_fill`, `sorted_mappings`, `mappings()`.

| Record | What it did | Verdict, quoted | Is p5 a rerun? |
|---|---|---|---|
| exp 0037 (`sorted_mappings()` introduced) | "every submission copied and sorted the list on the ring thread"; the device keeps it sorted per change | "Passed for speed: a frame of the first 3D scene went from 147 ms to 39 ms" | No. It removed the per-submission copy + sort in `submit_one`; the one in the learned pass (today's `heap_guards_apply`) stayed |
| exp 0156, item E | "The pass keeps its mapping list sorted (`have_insert`), so `scratch_fill` needs no sort per window" | "its few fps were the host's ... With the three removed the card delivers four times the frames (21 -> 86 in its first six seconds)" | No. It removed the sort per window and kept one copy + sort per pass; p5 removes that last one. p5 keeps exp 0156's walk statement for statement |
| exp 0110 (`sorted_mappings()` without the mutex) | a lock-free read of the kept list | "Failed: no measurable gain, within run-to-run noise. Because the change adds a lock-free path to the device's mapping state, it was reverted." | No. p5 adds no lock-free path: it calls `sorted_mappings()` as over 30 other places of the unit do, under the same two locks |
| exp 0170 / F225 | `shared_maps` kept sorted, BO list by binary search | "The BO list cost the submitting thread 2-3.5 ms a frame walking every mapping" (fixed) | No (backend's BO list) |
| exp 0412, candidate 7 (`BC5_GUARD_APPLY=incremental`: "only for windows that overlap the ranges that changed, with the sorted mapping list kept between calls") | **not built** | "The incremental `learned_apply` (7 in full) is a rewrite of fault-critical code that the laptop cannot run." Only its simple form `BC5_GUARD_APPLY_MIN_MS` exists (U:5446) | Not a rerun: p5 is not incremental. Every pass still looks at every eager heap; only where the sorted list comes from changes |
| exp 0438 A2 (the index itself) | `sorted_mappings()` as an edited chunked index | deployed 2026-11-21 (bake438b); lean A/B on the first title "58.06-59.15 against 58.28-58.63 flips/s", "no cost shown"; "the second title's gain is unmeasured" | No. p5 is a new reader of A2's index |

No record tried this cut. Nothing here was rejected before, neither for "no gain" nor for behaviour.

## (b) Every line touched (original line numbers, U:)

Test form (`mkp5.py`, 23 lines carry `// kit mca2 (p5)`):

| U: line | Change |
|---|---|
| after 58 | `#include "bc5/mca2_p5.hpp"` |
| 4789 | before it the alias `p5_view`; `scratch_fill` gets a fourth, defaulted parameter `p5_view* p5v = nullptr` |
| before 4800 | three lines: `p5_new` (view given and CHECK off); the holes from the view; `else` in front of today's block 4800-4810, which is not touched |
| after 4810 | CHECK: the same walk over the view, compared with the pieces the old block made |
| 4846 | `have_insert(have, {pa, n});` becomes two lines: the view gets the piece; the old list gets it only when it is the one read |
| 5559-5560 | the copy and the sort stay as text inside `if (!p5_on || check()) { ... }`; in front: `p5_on`, the view, ONE `sorted_mappings()` when the word is on; behind: CHECK's compare of snapshot and copy |
| 5582 | the call passes `p5_on ? &p5v : nullptr` |
| after 5585 | CHECK: both lists compared at the end of the pass |
| 5588 | the journal line's count: the view's size when it was the list read |

After acceptance (`mkp5_final.py`, on the original; the unit loses 12 lines, 7 lines name the kit):

| U: line | Change |
|---|---|
| after 58 | the include |
| 4749-4753 | `have_insert` and its comment go; the alias `HaveView` and a two-line comment take their place |
| 4789 | `scratch_fill(uint64_t lo, uint64_t hi, HaveView& have)` |
| 4800-4810 | the eleven lines of the walk become one call of `bc5::mca2p5::holes` |
| 4846 | `have.insert({pa, n});` |
| 5559-5560 | `HaveView have {g_dev->sorted_mappings(), {}};` |

5582 and 5588 need no change in the final form (`have` keeps its name and has `size()`).
**Where the final form is not less code:** the unit is 12 lines shorter, but the final header is 65 lines (the view
with its merged order and the walk), so the tree grows by 53 lines. The old loop ran over one vector; the new one
runs over (snapshot, added pieces), and that merge is the extra text.

## What was established by reading, before any code

**1. What `Device::mappings()` returns against what the index holds.**
- `mappings()` (D:929-935): under the device's own mutex, a new vector: every userptr `{va, size, readonly, false}`
  in the order the userptrs were made (`push_back` D:902, `erase` D:916), then every shared mapping
  `{va, size, readonly, true}` in address order (D:1054-1056). Four fields; `Mapping` has no others (direct.hpp 75-80).
- The index (X:12-13, 132-134): the same four fields, ordered by `va`, at one `va` shared before userptr, a new entry
  after equal ones.
- Same set: every edit of the two lists edits the index or drops it. `map_userptr` D:902-903, `unmap_userptr`
  D:915-916, `map_shared` D:1056-1057, `unmap_shared` D:1084-1085, `free_shared` D:1106-1107 (`sorted = nullptr`, the
  next call rebuilds). There is no other `push_back` / `insert` / `erase` / `resize` on the two lists (`mkp5.py`
  asserts this when it is given the backend directory). `index_erase` removes the first entry equal in all four
  fields (X:183), so the multiset stays that of the lists.
- **The word `BC5_DIRECT_0438_A2`** (D:223): on unless exactly `0`. With it off, or after a drop, `sorted_mappings()`
  rebuilds by merge when the list generation moved (D:971-993) and hands that out. So the index is current in every
  configuration and **the cut needs no fallback to the old path**; the summary line says "fell back 0" for that
  reason. One cost to know with A2 **off** only: a pass that maps a zero piece moves the generation after the
  snapshot, so the next reader of that submission (U:14820) merges once more than today.

**2. Every use of the list after the copy.**
- `heap_guards_apply`: the sort (5560), `scratch_fill(end, end + guard, have)` (5582), `have.size()` in the journal
  line (5588). Nothing else (`mkp5.py` asserts the count of `have` in the function).
- `scratch_fill(…, std::vector<Mapping>& have)` (4789): the sorted walk 4801-4809 reads `va` and `size` only; 4846
  `have_insert(have, {pa, n})` **writes** the list. So the helper needs a list it can insert into: an immutable
  snapshot alone cannot serve. The kit's answer is a view: the snapshot plus a small vector of the pieces the pass
  added (at most a few per guard), walked merged in address order. The copy goes as well as the sort. The other
  honest form, "copy the snapshot into a vector, no sort", was the fallback design; it is what `test_p5.cpp` calls
  `stable` and is held against the view entry for entry.
- **Order among equal addresses.** `std::sort` (5560) is not stable; the index puts shared first. Equal addresses can
  exist: inside a PRT window a map is made with `AMDGPU_VA_OP_REPLACE` (D:96-97), which does not refuse an occupied
  address, and the device does not check (D:1053 "after any equal address"). The walk's result does not depend on
  that order: each entry at one address can only raise `cur`, and only the first can open a piece. This holds as
  long as no entry's `va + size` passes 2^64; `test_p5.cpp` shows both sides (0 differences over 75,531 runs of
  equal addresses without such an entry; 20 walks where the order mattered with one). The device cannot hold such an
  entry (it adds one only after the kernel mapped it, D:1045-1056, D:882-902; a shared map is also bound by its BO's
  size, D:1044). That last point is reasoned, not read in the kernel: see (f).
- `sync_mappings`: see "Left out" below.

**3. Maps and unmaps while iterating.**
- `heap_guards_apply` unmaps in its release loop 5549-5557 **before** the copy, and maps zero pieces inside
  `scratch_fill` **after** each walk is complete (the pieces are computed first, 4799-4822, then mapped, 4824-4850).
  The old copy was taken at 5559, after the releases: the snapshot is taken at the same place, once. (The task text
  said "before the function's first edit"; the exact rule is "where the copy was", which is after the releases and
  before the first map.) The device's later edits make new index objects and leave the held one as it was (X:6-8),
  exactly as they left the old copy alone; the pass's own pieces reach the view through `insert`, as they reached
  the copy through `have_insert`.

**4. Locks.** `heap_guards_apply` has one caller, `submit_now` at U:14709, which holds the host's `g_dev_mutex`
(taken at U:14602) and, since exp 0436, its ring's mutex. Every map and unmap call of the unit is reached from
there (U:3584-4258 `direct_sync_one`, 4520/4626 `sync_mappings`, 4782/4831 the scratch pieces, 5758 `hint_targets`;
`direct_sync_one` is called from `direct_sync` U:14688 and `direct_force` U:4318, both under the same lock), so no
map or unmap can run between the old copy and the snapshot. Both `mappings()` and `sorted_mappings()` take the
backend's own mutex inside (D:930, D:938): same lock order as today, held shorter (a pointer copy, not n entries).
The compare word does not rely on this: it asks for the index again after the copy and counts the pass as "moved",
not compared, if the device handed out another object.

## Left out: `sync_mappings` (U:4513 and 4528), with the reason

- **The order of the copy is behaviour there.** Pass 1 (4515-4526) walks the copy and, for each stale userptr, calls
  `wait_jobs()`, journals and calls `g_dev->unmap_userptr(m.va)`. The copy lists userptrs in the order they were made
  (D:932); the index lists them by address (X:132-134) and cannot give the first order back. Reading the index would
  change the order of the unmap ioctls and of the journal lines. The brief's rule is that nothing may change WHEN
  anything is unmapped; the end state would be the same, the order would not.
- **A private list is needed anyway.** Pass 2 appends to the copy (`have.push_back({pa, pb - pa})`, 4631) and reads
  it linearly (`already` 4533, the piece subtraction 4609); after removals the copy is taken again (4528).
- **There is no sort to save.** The site is a plain copy of n entries per anonymous walk (at most every 50 ms, in the
  usual configuration once a second, 4456-4467), next to a `/proc/self/maps` parse and `mincore` over every VMA.
  Replacing it by a copy out of the index would cost the same n entries.
So for this site the audit's "duplicate" is not a duplicate that can go under the rule. Nothing prevents a bug here
in the sense of the brief (no experiment says the copy must be fresh for a reason beyond the above); it is simply
not provably identical and gains nothing.

Not in this part's task, seen while reading: two more `mappings()` copies, U:5745 (`hint_targets`, per hint in an
anonymous VMA) and U:11077; U:14780 only with the shader dump.

## (c) What is kept between walks, and what invalidates it

- **Between passes: nothing.** No state of the kit outlives a call of `heap_guards_apply` (the counters of the test
  form aside). Nothing is learned, nothing is keyed to a title, no file.
- **Within one pass:** one `std::shared_ptr<const MappingIndex>` (the snapshot) and the vector of the zero pieces
  this pass mapped. It is the old copy's lifetime exactly: taken at 5559, dropped at the function's end.
- **What invalidates the snapshot:** nothing can change it (it is immutable). A map or unmap on the device gives the
  device a new index; the pass keeps reading the one it took, as the old code kept reading its copy. The pass's own
  maps are added to the view by hand, as before.
- The device's kept index itself is exp 0438 A2's, unchanged by this kit.

## (d) Reads, walks and copies: what goes, what stays

n = entries of the device's list (the audit: about 17,000-21,500 on the second title); g = guards mapped in the
pass (eager heaps of 32 MiB or more whose end has no guest range); z = zero pieces mapped in the pass.
Per full pass of `heap_guards_apply`, i.e. **per layout change** seen at a submission (with `BC5_GUARD_APPLY_MIN_MS`
set, at most one per that time):

| | Today | With the cut |
|---|---|---|
| copy of the list (`mappings()`, under the backend mutex) | 1: n entries of 24 bytes (408-516 KB) written, plus the vector's growth copies (no `reserve`, D:931) | **0** |
| sort of the copy | 1: about n·log2(n) comparisons (about 240,000-310,000) with their moves | **0** |
| snapshot (`sorted_mappings()`: backend mutex, one shared pointer) | 0 | 1 |
| walk of the sorted list in `scratch_fill` | g, each from the list's start to the window's end | g, the same entries in the same order (**stays**) |
| insert of a zero piece into the list | z, each shifting the vector's tail (up to n entries) | z, each into a vector of at most z entries |
| CHECK only | - | the old copy + sort, 1 snapshot more, 2 full compares of n, g second walks |

Stand-in numbers (generated devices, not a title): 452 passes, 442,982 entries copied with the word off, 0 with it
on, 452 snapshots; 1,022 zero pieces.

What stays, and why:
- **The walk per guard** (g per pass). It is the result itself. It could start by binary search only if the list
  were known to be disjoint, which it is not (equal addresses under PRT replace, above); not part of this cut.
- **The release loop** 5549-5557 and the per-view `Bc5GuestRangesIn` calls: untouched; they are the rule of exp 0037
  (the 2 MiB zero guard behind each eager heap; GPU reads "up to 64 KiB past the end of the title's GPU heaps", four
  faults, U:5569-5572) and exp 0160 / F208 (the retry above the kernel's reserved bottom, U:4832-4836).
- **`sync_mappings`' copies** (1 per anonymous walk at 4513, 1 more at 4528 when it removed something): left out,
  reasons above.

Per buffer and per poll: nothing changes (this part touches no command-buffer walk and no ring poll).

## (e) What the compare word compares

With `BC5_MCA_MAPS_INDEX=1 BC5_MCA_CHECK=1` the old copy + sort is made as today and **is the list used**
(`scratch_fill` reads it, the journal line counts it). In the same pass:
1. **snapshot**: the kept index, read in its order, against the sorted copy: same length, the same address at every
   position, and inside each run of one address the same (size, readonly, shared) entries in any order. If the
   device hands out another index object after the copy than before it, the pass is counted as "moved" and not
   compared.
2. **holes**: for every guard, the pieces the old block made against the pieces the view's walk makes, exactly.
3. **end of pass**: the view (snapshot + added pieces) against the old list with its `have_insert`s, as in 1.
Counts per kind, the first 16 differences on stderr, and the line
`bc5-direct: mca2 p5 <when>: ... the kept index was the list used N (fell back ... 0), the old copy was the list
used N (CHECK); hole walks compared N; list moved under the compare N; DIFFERENCES N (snapshot, holes, end of pass)`
after the 1st, 64th and 1,024th pass and every 4,096 passes (normal build only), and whenever the caller invokes
`bc5::mca2p5::summary("...")` (both builds; nothing in the unit calls it at close yet). The comparison itself runs
in lean and normal alike. Never set the compare word in a measured run.

## Dry run (laptop, 2026-12-01): `dryrun-p5-laptop.txt`, PASS

VS clang++ 22 (msvc target), `-std=c++20 -Wall -Wextra -Werror` on every compile.

| Step | What | Result |
|---|---|---|
| 1 | header against word-for-word copies of `mappings()`, copy + `std::sort`, the walk and `have_insert`, on the backend's real index: 3,000 rounds, 993,943 mappings, 198 rounds with several chunks, 3,324 index drops, 13,664 walks, 77,029 inserts | PASS |
| 2 | `mkp5.py` on a copy, backend facts asserted; second run; CRLF copy | `49237a33` -> `acf6e674`; refused; same text |
| 3 | `mkp5_final.py` on the original; second run; on the test form; CRLF copy | `49237a33` -> `520d6a35`, 17,235 -> 17,223 lines; refused twice; same text; no word read |
| 4 | test form's `scratch_release`, `scratch_fill`, `heap_guards_apply` cut out whole, normal and lean: off / on / on + CHECK / word set to "yes" | one hash `d719553f0028431b` (8 runs), DIFFERENCES 0, 931 walks compared, list copies 452 -> 0 |
| 5 | final form's same functions, normal and lean | the same hash, list copies 0 |

Mutation check, by hand: with the walk's `if (m.va + m.size > cur)` test removed from the header, step 1 fails
(6,342 failures), the stand-in's hash with the word on changes, and with the compare word it stays the old hash and
reports DIFFERENCES 307 (holes); with the merge order of the view broken, step 1 fails (4,854). So the test, the
hash and the compare word can each fail.

## (f) What I could not verify

- **No whole compile of the unit** (box only), and none with GCC. Compiled here, text unchanged: `have_insert`,
  `scratch_release`, `scratch_fill` and `heap_guards_apply` whole, in both forms, normal and lean. **Never compiled:**
  the inserted `#include` line in its place among the unit's includes.
- GCC's warnings on the box (for instance on the `else` line in front of the kept block, or on `{pa, n}` passed to
  `View::insert`): clang 22 accepts all of it under `-Wall -Wextra -Werror`.
- **The box's unit and backend** were not read (no box access): anchors and facts are checked against the unit
  `49237a33` and the laptop's `direct.cpp` `c666fb63`. `mkp5.py` re-checks them wherever it is run.
- That **no mapping's `va + size` passes 2^64** in the device's list: reasoned from the map paths, not read in the
  kernel's VA checks. If one existed, the order among entries at its address could change the pieces; the compare
  word's "holes" count would show it.
- That **equal addresses really occur** on a title (they can under PRT replace; no run was looked at). The cut is
  correct either way.
- The lock claim rests on reading the callers listed in point 4; I did not follow every caller of `hint_targets`
  and `direct_force` up to `submit_now` line by line. The compare word's "moved" count measures it on a real run.
- **No real title, no timing.** The size of the saving on the box is unknown: how many layout changes a second
  (audit Q5) and whether these copies still show after the A2 bake (Q4) are open. Under the new acceptance rule that
  does not block the cut.
- The first proof on the box is one normal run per title with `BC5_MCA_MAPS_INDEX=1 BC5_MCA_CHECK=1` and
  `DIFFERENCES 0`, `list moved 0` in the summary line.
