# Kit mca2, part p6: a pending compute buffer is asked once (word `BC5_MCA_ACB_ONCE`)

## Bake 0448f (b) (2026-12-02, unit 3ac8bbf4, 23,539 lines)

Line numbers in this section are 3ac8bbf4's. Laptop only; the older sections below keep 49237a33's numbering.

**What failed and why.** Both patchers stopped at their first `acb_ready` anchor,
`\tstd::vector<uint64_t> written;\n\tfor (uint32_t i = 0; i < num_dwords;) {\n`, found twice: once in `acb_ready`
(10304-10305) and once in exp 0439's `rr439_waits` (18123-18125, the job record's decoder of a stream's waits, called
from `rr439_submit` at submit time). Every other anchor and asserted fact still held once. Fixed by pinning the anchor
with the two lines in front of it (`... done = e.done;\n\t}\n`, 10302-10303), unique in both units.

**Each thing the cut touches, classed.**

| What | 3ac8bbf4 | Class | Note |
|---|---|---|---|
| include after `env_rule.hpp` | 2 | a | |
| poll: `for (uint32_t k = 0; k < pending && ready;)` / `Direct::acb_ready(` | 2860 / 2867 | a | poll text identical to 9102ff4e (2856-2871) |
| `s.count += take;` (served count) | 2920 | a | still the only writer; the poll is still the only consumer of guest queues (`g_queues` / `ring_base` / `doorbell_page` uses unchanged, 2796-2841, 22453-22468) |
| `g_acb_heads` | 8690; uses 10301, 10376-10385, 14674-14678 | a | every line naming it is text-identical to 9102ff4e |
| `w428_queue_ring` (`e.n++`, 256) | 9361-9389 (9366) | a | function text-identical |
| `w428_mec_ok` / `w428_mec_refusal` / `g_w428_mec_moved++` | 9391 / 9401-9423 / 9420 | a | text-identical |
| `compute_ring_refusal` (backend) | `be-f policy.cpp` 224-279 | a | be-f's only change (723-731, tag uc439) is in `filter()`, not in `refusal_in` |
| `acb_ring`: ring choice in front of the refusal | 10106-10108 | **d** | NEW: `pl439_ring_for(t_queue_idx, rings, ib, n)` (9704-9760) is asked first; `w428_queue_ring()` only when it declines (`else`, 10107) |
| `acb_ring`: the two refusal lines | 10109-10110 | a | the lambda wraps them exactly as before; the `endswith` check still holds (the w428 line still stands right in front) |
| `acb_wait_unready` | 10262-10296 | **d** | NEW first test `xq_keeps("acb", label, ring)` (10263, exp 0439 tag xq439) |
| `acb_ready` (whole) | 10298-10396 | a | text-identical to 9102ff4e; only the anchor moved (see above) |
| `acb_ready`'s write/wait tests (`WR`), wait test, tail walk (md5 pinned) | 10314-10321, 10322, 10346-10361 | a | |
| submit's "ring" branch, `acb_ring(t, tn)` | 14661-14705 (14683) | a | identical; new lines in `submit` in front of it (`EfAtEnd`, `wl_note`, `ef_scan`) are for `dcb` only |
| (c) obsolete | none | | |

**The (d) items, covered and proven.**

1. `pl439_ring_for` (9704) in `acb_ring`. It is per call by nature: it reads the job table under `g_pl_mu` and the
   clock, may hold up to 2 s, writes `t_pl_w` (read by `pl439_submit`, 9643) and `g_pl_reserved[queue]` (9754), and
   walks the buffer plus its chained pieces against the live mappings (`pl439_carries` 9670-9702, `covered_sorted`,
   `c105_collect`). The cut does NOT keep it: the whole of `acb_ring` in front of the refusal lines still runs on every
   call, so premise (1) holds in both forms: `w428_queue_ring` is called on exactly the calls it is called on today
   (now: those where the placement declines). The kept answer is still only the refusal reason, which reads only the
   buffer (no `mapped` callback) and `w428_mec_ok` (read once). The ring returned on a refused acb is `kGfxRing` both
   ways. Both patchers now assert `acb_ring`'s ring choice is in one of the two known forms (fact 7: 9102ff4e's
   w428-only head with no `pl439_ring_for` in the unit, or 3ac8bbf4's head with exactly one caller of it).
   Stand-in: `pl439_ring_for` is stood in (an event per call; declines on every third call of a queue and on odd
   buffers, so both branches run). Mutation by hand on the patched 3ac8bbf4: making the placement skip when the word is
   on (`w428_rings() > 1 && !bc5::p6::on() ? pl439_ring_for(`) changes the stand-in's hash (word off 25ab7b175347791f,
   on 72ba9433ceb0eaa7), so a cut that kept the placement would be caught. A unit whose `acb_ring` lost the `else` is
   refused by both patchers ("acb_ring's ring choice is in neither known form").
2. `xq_keeps` inside `acb_wait_unready` (10263). It depends on the ring of THIS call and on `t_queue_idx`
   (`pq439_hold_q`), so it must run per poll: it does, because every listed wait is still tested by
   `acb_wait_unready` on every poll, in the same order and with the same `ring`. When it lets every wait pass (pinned
   rings with XQ_ACB), today's `acb_ready` walks the whole buffer on every poll; with the cut the poll goes straight
   through the kept list, the same calls. The stand-in keeps its own `acb_wait_unready` (unchanged from before).

**Premises re-checked on 3ac8bbf4.**
- (1) per call: above. `acb_ready(` 3 / `acb_ring(` 3 / `"ring");` 3 / `compute_ring_refusal(` 2 / `g_w428_mec_moved++` 1:
  the patchers' counts hold.
- (2) a pending acb's dwords do not change between first poll and submit: still not provable by reading. Looked for
  new writers into a guest buffer: the only `const_cast` writes (20290, 22148) exist in 9102ff4e too; the new
  `set_gpu_executed` call (10169, `submit_segment`) records host-side marks (`t_gpu_done`, 1982-1988), not buffer
  dwords. `BUFFERS CHANGED` on a real run is still the only proof.
- (3) keys and invalidation: no new place adds, removes, splits, re-heads or re-rings a pending acb: `g_acb_heads`,
  `t_unready`, `g_unready_writes`, `g_unready_label`, `g_w428_qring`, `g_comp_refused` lines are text-identical; no
  new "ring" submit; no new consumer of guest queues. New READERS of an acb's dwords on 3ac8bbf4 (`pl439_carries`
  inside `acb_ring` per call; `rr439_waits`, `pl439_submit`'s copy `j.ibc` (9645), `a109_submit` at submit time,
  20901-20908) each read the buffer themselves; none reads anything `acb_ready`'s skipped walks or the skipped
  refusal call produce. A device reopen still invalidates nothing kept.

**What changed in the kit.** `mkp6.py` and `mkp6_final.py`: the loop anchor pinned with `done = e.done;\n\t}\n`; fact 7
added (two forms). `standin_p6.py`: B1 cut in two pieces (`w428_mec_ok` .. `t_ring`, then `acb_ring` alone; 3ac8bbf4
has ~670 lines of exp 0439's job table between them), and a stand-in for `pl439_ring_for` when the unit has it.
`dryrun_p6.sh`: prints the unit md5, line count, the `acb_ring` form and the backend's `policy.cpp` md5; fails if the
unit asks `pl439_ring_for` and the stand-in did not stand it in. Headers `p6.hpp` (db68ee24...) and `p6_final.hpp`
(61c65ae6...) and `test_p6.cpp` unchanged; inserted lines still 23 (test form), final form still -6 lines.

**Counts on 3ac8bbf4.** What goes is as in (d) below, per pending acb: every later poll 0 refusal walks / 0 copies /
0 wait-list walks, and 0 at its submit when the poll asked about it. What stays, new on 3ac8bbf4: with exp 0439's
placement on (`pl439_on()`: pinned rings and XQ_GFX or XQ_ACB), `pl439_carries` walks the buffer and its chained
pieces on EVERY `acb_ring` call (each poll and the submit). It is not cut: its answer depends on the live mappings and
on the chained pieces, which this cut's premise does not cover.

**Dry run (laptop, clang 22).** 3ac8bbf4 with `BACKEND=be-f`: PASS, output `dryrun-p6-laptop-3ac8bbf4.txt`; hashes
MEC_INDIRECT=1 `e66dbce76959203b`, MEC_INDIRECT=0 `25ab7b175347791f` (one hash over off / on / on + check / final,
normal and lean), DIFFERENCES 0, CHANGED 0. 9102ff4e with the repo's (0448d) backend: PASS, hashes `f744afc2b11a0e11` /
`72ba9433ceb0eaa7`, the same as the 49237a33 run below (nothing lost). md5 of p6 applied alone to 3ac8bbf4: test form
`d5741de43f72d7cd833725103472076b`, final form `f3af207b6ac1ddc89db3309edb0d4e02` (23,533 lines, -6). On 9102ff4e:
`7517eba1a039ecd892e47e5324430342` / `255765562e716ed678421f66558b78c5`.

**Not verified (in addition to (f) below).** The whole 3ac8bbf4 unit never compiled (box only); `pl439_ring_for`,
`pl439_carries`, `xq_keeps` were read, not compiled (stood in or outside the cut blocks). No run with exp 0439's
placement on; the premise (2) is still open until a normal run per title with both words prints `BUFFERS CHANGED 0`.
`be-f`'s `cs0439.hpp` was not needed (policy.cpp and reg_catch.cpp do not include it), so the posix-stub was not used.
The part need not be dropped on 0448f.

Prepared 2026-12-01 on the laptop from the unit `49237a33` (17,235 lines, LF). Nothing ran on the box, nothing is
committed, no source outside this folder was changed. Audit proposal 6 (`notes/mem-copy-audit/PLAN.md`, rows A1-A4, A6,
P1-P3).

## Result in short

- Both parts are delivered, with one change to the proposal: **the ring index is not kept, only the refusal reason.**
  `acb_ring` calls `w428_queue_ring()` (unit 6617), which counts its calls (`e.n++`, 6547) and moves a busy guest queue
  to its own ring at the 256th call, with `chain_flush(2)` and a 2 s `wait_idle` (6548-6559). The polls are among the
  calls it counts. Asking it less often would move queues later, which changes WHEN something is submitted and waited
  for. So it is still called once per `acb_ring` call, exactly as today; what is kept is the answer of the two lines
  behind it (6618-6619), which read nothing but the buffer and one word read once.
- (a) the reason of `compute_ring_refusal` + `w428_mec_refusal`: asked at the first poll, kept, read at later polls
  and at the submit. The whole-buffer copy (6584) is made once per pending acb, not once per poll and again at submit.
- (b) `acb_ready`: the buffer is walked once into a list of its waits (those no earlier packet of it writes) and a
  list of its label writes; later polls go straight to the listed waits and evaluate them with the unit's own
  unchanged code; the tail walk (6850-6864) is replaced by a read of the kept list.
- No walk was found that is repeated on purpose (section (d), "Looked for and not found").
- The premise (a pending buffer's dwords do not change between polls) is **not proven by reading**; the compare word
  counts it on a real run (`BUFFERS CHANGED n`). A non-zero count means the premise is false and the cut must not ship.

## (a) Closed-register check

Searched `bc5/experiments/*/README.md` (101 of them name an acb) and `bc5/docs/HANDOFF.md` for `acb_ready`, `acb_ring`,
`w428_mec_refusal`, `compute_ring_refusal`, `MEC_INDIRECT`, "ring poll", "per poll", "every poll", "each poll",
"pending acb", and for a walk / parse / scan made "once".

- **No experiment tried this cut.** No experiment README names any of the four functions; none has a Verdict on
  keeping an acb's answers between polls. So there is no Verdict to quote, and it is not a rerun.
- HANDOFF names `acb_ready` in F282, F878, F887 and F902. All four are about what the gate decides, none about its
  cost: F878 "can let a bc5-ring acb pass a wait on a stale label value while that label's writer is inside its
  submit_now"; F887 "bc5-ring's acb_ready holds an acb at an unmet wait and sends only the head ahead of that wait".
  They are the reason the wait TESTS stay evaluated on every poll (section (d)).
- Nearest cost work on the same path: exp 0438's `ngcount` (unit 6774, 6783: the two writer tests are skipped while
  no writer can be pending). It is deployed and untouched here.
- The audit itself (`PASSES.md` P2, P3; `parts/passes-unit-submit.md` A1-A4, A6) is the only earlier record.

## What I established by reading (the brief's five points)

Line numbers are the original unit's.

**1. Call graph and every input besides the buffer.**

```
queue_consumer_thread 1433 (thread "bc5-ring")
  per queue 1454 (t_queue_idx 1456), readiness loop 1496-1507
    Direct::acb_ready(ta, tn) 1503  [6801]           <- the only caller
      acb_ring 6802  [6614]
        compute_ring_env 6615 [6605]                  static, decided once (w428_rings 6514: getenv BC5_DIRECT_ACB_RINGS, once)
        w428_queue_ring 6617 [6542]                   g_w428_mu; g_w428_qring[t_queue_idx]: COUNTS ITS CALLS, moves the queue at 256
        policy::compute_ring_refusal 6618             the buffer only (see below)
        w428_mec_refusal 6619 [6582]                  the buffer; w428_mec_ok (getenv BC5_DIRECT_ACB_MEC_INDIRECT, once, 6573);
                                                      copy 6584, NOP walk 6585-6598, second refusal 6599; g_w428_mec_moved++ 6601 (normal)
        g_w428_refused[why]++ 6622-6625 (normal, g_w428_mu); g_comp_refused++ and a sampled journal line 6627-6628
      g_acb_heads 6804-6806                           `done`: dwords of this acb already submitted as a head
      walk 6808-6896, per memory wait:
        acb_wait_unready 6825 [6771]
          wait_satisfied 6359                         the wait packet's dwords; THE LABEL'S VALUE in guest memory
          ring_will_satisfy 9232                      g_plw under g_plw_mutex; on_game_thread; the ring
          inflight_ng_writer 9055, open_ng_writer 9090, g_ng_live (6774, 6783); ng438_note 6716 (clock, g_ng438_mu; normal)
          wd438_record 9129 (normal)
        wait trace 6826-6840 (journal, describe_pending: g_plw)
        t_unready 6841-6847 (the label's value again)
        tail walk 6850-6864 -> g_unready_writes under g_unready_mutex 6865-6866; g_unready_label 6868
        head 6869-6890: submit_segment 6875, chain_flush(6), g_acb_heads 6878-6888
  Direct::submit(slice, "ring") 1544 / 1546 / 1547  [10767]   <- the only "ring" submits
    walk of the slice 10774-10814
      g_acb_heads -> skip 10786-10793
      acb_ring(t, tn) 10795                            <- the second caller, same thread
      state_prefix / submit_split / acb_cs_track / acb_inherit_track 10796-10806
```

- `compute_ring_refusal` (backend `policy.cpp:276`, `refusal_in` 224-272) is called with no `mapped` callback, so
  it follows no INDIRECT_BUFFER target (`policy.cpp:252` needs `mapped`) and reads only the span it is given;
  `kMecIndirectCheckVerified` is a constant (219). `ib_chain::enabled()` is read (226) but only used together with
  `mapped`. So lines 6618-6619 are a function of the buffer's dwords and one word that is read once.
- Inputs that change between polls and therefore **stay evaluated per poll**: the queue's ring index
  (`w428_queue_ring`), `done` (`g_acb_heads`), label values, `g_plw`, the in-flight / open-chain writer tables,
  `g_ng_live`, the clock (only in `ng438_note` and the journal). None of them is kept.
- No function in the kept part reads the clock, a map, a table or per-queue state.

**2. Where a pending acb's identity lives.** Nowhere today: there is no queue-entry struct. The poll's `State`
(1437-1443) holds one queue's registration, `rptr`, `count` and the deferral times; a pending acb is only an
INDIRECT_BUFFER packet in the guest ring. `g_acb_heads` (6389-6396) is keyed by buffer address and dword count only.
The kit adds a `thread_local` list in its header (no global map), keyed by: guest queue index, the entry's absolute
dword position in that queue (`s.count`, the dwords the queue has served so far (1556), plus the offset `k` in the
pending slice: a 64-bit number that never repeats), the address of its packet in the guest ring, the buffer address
and the dword count. The poll passes the first three (two inserted lines, 1496 and 1503); the submit passes the packet
address (`ib + q`, 10795).

**3. What invalidates.**
- The acb leaves its queue at its submit: `leave()` right behind `acb_ring` at 10795.
- It leaves without reaching 10795 (`skip >= tn` 10794; `submit` returning early at 10770; the poll and the submit
  walking a type-0 dword differently, 1478-1483 against 10778): the next poll of that queue drops every entry in
  front of the served count (`poll()`), before any question is asked.
- The ring slot names another buffer or another round of the ring: the entry is dropped and made again (`take()`).
- **A ring move of the guest queue (6548-6552) invalidates nothing that is kept**, because the ring index is not kept.
- **A device reopen** (`recover_after_timeout` 11149, open at 2129): nothing kept depends on the device.
- Not covered by anything but the premise: the title rewriting a pending buffer.

**4. Is any of these walks repeated on purpose?** Looked for and not found. The comments at 1484-1491 (run 46,
experiment 0024), 6381-6405 (runs 73, 120), 6498-6531 (ADR 0009, exp 0428), 6565-6571 (exp 0428 step 2), 6703-6705 and
6770 (exp 0438), 6824 (experiment 0055) and 10773-10816 say that the WAITS are retried on the next poll and that a
head goes ahead of an unmet wait; none says the title rewrites a queued buffer or that the buffer is read again for
its content. The head/rest split (`g_acb_heads`, `done`, `skip`) changes no dword of the buffer: it only moves the
offset from which the waits count (`i >= done`, 6825) and from which the rest is submitted (10803); `done` is still
read on every poll.

**5. Thread and locks.** `acb_ready`, both `acb_ring` calls and the "ring" submit run on the queue consumer thread
only (the patchers assert the call counts). The kept list is `thread_local`, with no lock. Locks taken today are taken
as often as today: `g_w428_mu` in `w428_queue_ring` and around `g_w428_refused`, `g_plw_mutex` inside the wait tests,
`g_unready_mutex` around `g_unready_writes`.

## (b) Every line touched (original numbering)

Test form, `mkp6.py`: **23 inserted lines, no line changed, moved or re-indented**; each ends in `// kit mca2 (p6)`.

| Original line | What is inserted |
|---|---|
| after 1 | `#include "bc5/acb_once.hpp"` |
| before 1496 (`for (uint32_t k = 0; k < pending && ready;) {`) | `bc5::p6::poll(t_queue_idx, s.count);` |
| before 1503 (`if (ta != 0 && tn != 0 && !Direct::acb_ready(...`) | `bc5::p6::at(ring + off, k);` |
| before 6618 | 5 lines `#ifndef BC5_LEAN` / `p6_moved = &g_w428_mec_moved` / `#else` / `nullptr` / `#endif`; 1 line opening a lambda `p6_old` around 6618-6619 |
| after 6619 | `return why; };` and `const char* why = bc5::p6::why(ib, num_dwords, p6_old, p6_moved);` |
| after 6802 | 4 lines: `p6_k` (the entry or null), `p6_e` (drives the walk), `p6_c` (compare word), `p6_w` |
| after 6808 (loop top) | `if (p6_e != nullptr && !bc5::p6::next_wait(*p6_e, p6_w, i)) break;` |
| after 6824 | `if (p6_c != nullptr) bc5::p6::check_wait(...)` |
| after 6849 | `if (p6_e == nullptr) {` (the tail walk only without a list) |
| after 6864 | `} else bc5::p6::after_writes(*p6_e, i, after);` and `if (p6_c != nullptr) bc5::p6::check_after(...)` |
| before 6897 | `if (p6_c != nullptr) bc5::p6::check_end(*p6_c, p6_w);` |
| before 10795 | `bc5::p6::at_submit(t_queue_idx, ib + q);` |
| after 10795 | `bc5::p6::leave(t, tn);` |

With the word unset every header function returns at its first line (`on()` is false), `p6_e` and `p6_c` are null and
`bc5::p6::why` calls `p6_old()`, the two original lines.

After-acceptance form, `mkp6_final.py`, on the ORIGINAL unit: the same include, poll, `acb_ring` and submit lines
(13); in `acb_ready`: +2 after 6802; 6807-6808 (`written`, the `for`) become one `for` over the kept list; 6817-6822
(`dst_sel`, four write tests, `else if`) become one `if`; 6825 loses its `std::find(written...)`; 6850-6864 (the tail
walk, 15 lines, md5 pinned in the patcher with its first line) become one line. **Unit: 17,229 lines against 17,235
(-6).** Header: `p6_final.hpp`, 205 lines (the test form's `p6.hpp` has 379). **Said plainly: the unit gets 6 lines
shorter, but with its header the after-acceptance form is about 200 lines MORE code than today, not less.** What
gets smaller is the work per poll. `acb_ring`'s two refusal lines cannot go: they are still the first-poll question
and the question for an acb the poll never asked about (below).

## (c) What is kept between walks, and what invalidates it

Per pending acb (`bc5::p6::Entry`): the identity above; `why` (the reason or none) with `mec_moved` (whether
`w428_mec_refusal` counted the buffer as moved, so that `g_w428_mec_moved` still grows per question as today);
`waits`: offset and label address of each memory wait whose label no earlier packet of the buffer writes
(`acb_ready`'s rule: WRITE_DATA counts only with destination 1, 2 or 5); `writes`: offset and label address of every
label write by the tail walk's rule (WRITE_DATA with any destination). In the compare word's mode also a hash.

**Not kept, on purpose:** the wait's function, reference and mask. `wait_satisfied` and `ring_will_satisfy` take a
pointer to the packet and read them there (6360-6366, 9233-9234); `wd438_record` and the unready record take the same
pointer. Keeping copies would mean rewriting those callees or handing them a copied packet under another address.
A poll therefore still reads the 7 or 9 dwords of each wait it tests, from the guest buffer. This is a difference
from the proposal's "offset / label address / mask / reference / function".

Invalidation: section "3." above. Bounds: the test form keeps at most 64 entries (a 65th acb is asked the old way and
counted as `table full`); the final form has no bound of its own (entries are those of pending slices).

## (d) Reads, walks and copies that go, and those that stay

`n` = the acb's dwords; "indirect" = an acb whose only refusal is "indirect dispatch (MEC check unverified)" with
`BC5_DIRECT_ACB_MEC_INDIRECT` on (the default), the case of the copy.

| | Today | With the cut |
|---|---|---|
| First poll of an acb | 1 refusal walk (+ indirect: 1 copy of `n` dwords + 1 NOP walk + 1 refusal walk); 1 pass for the waits (walk to the wait + tail walk, or the whole buffer when ready) | the same refusal work, once; 1 whole walk (`parse`) |
| Every later poll while it waits (200 us to 1 ms apart, up to 10 s) | the same again: 1 refusal walk (+ 1 copy + 2 walks) + 1 pass for the waits | **0 walks, 0 copies**; the listed waits from `done` up to the first unmet one are tested (7 or 9 dwords read each); the labels behind it are copied from the kept list |
| Its submit | 1 refusal walk (+ 1 copy + 2 walks) | **0** when the poll asked about it; unchanged when it did not |
| Per `acb_ring` call | `w428_queue_ring` (mutex, count), the per-call counters | unchanged |

- An acb ready at its first poll: 3 walks -> 2 (indirect: 2 copies + 7 walks -> 1 copy + 4 walks).
- An acb that waits for N further polls: 3 + 2N walks -> 2 (indirect: (2 + N) copies and 7 + 4N walks -> 1 copy and 4
  walks).
- Per layout change: nothing (this cut does not touch mappings).
- An acb the poll never asked about is asked at its submit the old way. That happens when the 10-s release (1521-1526)
  takes the whole pending slice: the entries behind the unready one were never polled. In the stand-in, where releases
  are frequent by construction, that was 264,672 of 332,605 submits.

What stays, and why:

| Stays | Why (record) |
|---|---|
| `w428_queue_ring()` on every `acb_ring` call | it counts calls and moves the queue at 256 (unit 6527-6531, exp 0428 iteration 2: "a queue whose acb count reaches 256 is busy and moves ONCE"); fewer calls would move queues later |
| `g_w428_refused[why]++`, `g_comp_refused++` with its journal line, `g_w428_mec_moved` | per-call counters of exp 0428's line (tag w428c, 15477-15498); kept per call so that the line reads as today |
| every wait test on every poll (`acb_wait_unready`) | this is the gate: label values, pending writes (experiment 0055), writers in flight or in an open chain (exp 0438, F878, F879, F887) change between polls |
| the `g_acb_heads` lookup for `done` | a head submitted ahead of a wait moves it (runs 73, 120) |
| the unready record and `g_unready_writes` on every unready poll | run 118's diagnostic and run 123's cycle test read them (9618-9712); the list now comes from the kept writes |
| the wait packet's own dwords read from the buffer | see (c) |
| `submit`'s walk of the ring slice and its `g_acb_heads` / `skip` handling (10774-10814) | not part of this cut |

Looked for and not found: a walk repeated on purpose (point 4 above). No "duplicate" given to me turned out to be
needed; the one thing that had to stay is the ring-index call inside `acb_ring`, which the proposal counted as part
of "the ring answer".

## (e) What the compare word compares

`BC5_MCA_ACB_ONCE=1 BC5_MCA_CHECK=1` (both exactly "1", plain `getenv`, lean and normal). The OLD result is used
everywhere.

- **Ring reason** (`bad_why`): on every `acb_ring` call after the first of an acb, the two original lines run and
  their reason is compared with the kept one (both none, or the same text). The ring itself is not run twice: it comes
  from the one `w428_queue_ring()` call both ways, so equal reasons give equal rings. Calling `acb_ring` twice would
  itself change the queue counts.
- **Wait list** (`bad_wait`): the old walk runs whole; at every memory wait it meets, the kept list must name exactly
  that offset and label when no earlier packet writes the label, and must not name it otherwise; a listed wait the
  walk skips, and listed waits left over when the walk reaches the buffer's end, count as differences. The wait tests
  themselves run once (they have side effects), in the old walk's order; an equal list means the cut would have made
  the same calls in the same order, so the same decision.
- **Labels behind the wait** (`bad_after`): the old tail walk's vector against the one built from the kept list.
- **Content** (`BUFFERS CHANGED`): the buffer is hashed (FNV-1a over its dwords) when its entry is made at the first
  poll, at every later poll and at its submit; an acb whose hash changed is counted once. **This is the premise: any
  number but 0 means a pending buffer was rewritten and the cut is wrong for that title.**
- Counted per kind; the first 16 differences and changes are printed (normal build); the summary line
  `bc5-direct: mca2 p6 <when>: ... BUFFERS CHANGED n; DIFFERENCES n (ring reason, wait list, tail writes)` is printed
  by `bc5::p6::summary(when)`, by itself every 4,096 ring questions. In lean nothing is printed; the counts are in
  `bc5::p6::bad_total()` and `bc5::p6::changed_total()`.

## Dry run (laptop, clang 22, `-std=c++20 -Wall -Wextra -Werror`)

`bash dryrun_p6.sh <unit dir> <new work dir>`; output kept as `dryrun-p6-laptop.txt`. PASS.

| Step | What | Result |
|---|---|---|
| 1 | header against word-for-word copies of the old code, real `policy.cpp` linked | 600,000 walks compared (list against walk, with random `done`), 864,885 ring questions through a model of five queues with reused buffer and ring addresses; PASS with the cut on and with the compare word; a planted change is counted (changed 1, differences 2) |
| 2 | `mkp6.py` on a copy | applied; second run refused; a CRLF copy keeps CRLF and gets the same text |
| 3 | `mkp6_final.py` on a second copy of the original | applied (-6 lines); second run refused; run on the test form refused |
| 4 | four blocks cut from the patched unit between stand-ins, normal and lean | one hash over word off / on / on + check / final form, normal and lean, with `BC5_DIRECT_ACB_MEC_INDIRECT` 1 and 0; DIFFERENCES 0, CHANGED 0; with the word on 1,135,900 ring answers and 1,135,904 ready walks came from the kept answer |

Mutation check by hand (not part of the dry run): with `parse()` counting WRITE_DATA of any non-zero destination as
an own write, step 1 fails (7,111 failures); with the moved counter no longer bumped from the kept answer, step 1
fails ("the moved counter: 92876 against 210563"). So the test can fail.

md5: unit `49237a33ba243ba855af4040a077eba8` -> test form `6a794430cd101fe479fcc6d59cc69353`, final form
`cd6fa32c4f80792422afb5a39959c580`.

## (f) What I could NOT verify

1. **The premise.** That a queued compute buffer's dwords do not change between its first poll and its submit. It
   is read from no comment and proven by no test here. Only a normal run per title with both words and
   `BUFFERS CHANGED 0` settles it. With the cut on and the compare word off there is no guard: a rewritten buffer
   would be tested at its old wait offsets (the reads stay inside the buffer, so it is memory-safe, but the decision
   could differ from today's).
2. **The whole unit never compiled** (box only), and never with GCC. Compiled here, text unchanged, between
   stand-ins, as normal and as lean: original lines 6572-6630 (B1), 6801-6899 (B2), 10773-10817 (B3), 1492-1507 (B4),
   with the kit's lines in them. Never compiled: the `#include` at line 2 in its real place among the unit's headers;
   every line outside those four ranges (none is changed).
3. **Stand-ins that replace real code around the blocks:** `w428_queue_ring` (a model with a bound of 24 calls, no
   `chain_flush`, no `wait_idle`), `acb_wait_unready` (a plain compare of the label with the reference: no pending
   writes, no writer tables), `submit_segment`, `submit_split`, `state_prefix`, the poll's decision after the
   readiness loop (1508-1533, shortened: release after 30 polls, no clock). `wait_satisfied`, `ring_will_satisfy`,
   `wd438_record` were read, not compiled.
4. **No real title stream.** All buffers are generated. The stand-in is dominated by releases (264,672 of 332,605
   submits had no entry); in it no entry was ever dropped by the poll's prune or replaced (both paths ran only in
   step 1's model: 46,050 pruned, 0 replaced). The "replaced" branch of `take()` ran 0 times anywhere.
5. **The box's sources.** The unit is the given `49237a33`; the backend's `policy.cpp` is the laptop checkout's. The
   box's export was not read. `mkp6.py` has no md5 pin; it asserts its anchors and its facts in the file it patches.
6. **Threads by grep only:** that `acb_ready`, `acb_ring` and the "ring" submit have no caller off the ring thread
   is asserted from call counts in the text (1503, 6802, 10795, 1544-1547), not from a run.
7. **No close-time summary call was added to the unit** (no hook was inserted for it): the line appears every 4,096
   ring questions in the normal build; in lean the counts are only reachable from code.
8. `g_acb_heads` is keyed by buffer address and size alone (6805, 10787): if a title queues the same address and
   size twice while a head entry is alive, today's code already mixes them up. Seen while reading; not changed, not
   tested.
9. No timing, no measurement. No number in this file is a measurement of the cut.

## Files

`p6.hpp` (test form header, installed as `src/bc5/acb_once.hpp`), `p6_final.hpp` (after acceptance, installed under
the same name), `p6_gen.hpp` (generated buffers for the test and the stand-in), `test_p6.cpp`, `mkp6.py`,
`mkp6_final.py`, `standin_p6.py`, `dryrun_p6.sh`, `dryrun-p6-laptop.txt`, this file.
