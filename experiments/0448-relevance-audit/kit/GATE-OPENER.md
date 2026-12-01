# Who opens the `..c8` gate: what the write watch showed, and the plan (2026-11-30; a plan, no code)

Follows `CUT-W.md`, section "The wait that ended the smoke". Inputs: the write-watch run of 2026-11-30 (second title,
normal build with the three census patchers, 480 s, exit 0, no GPU line, no fault), its three summaries, the stall
event of 2026-11-29 08:58 as the top session read it on the box (the event was not read here), and the two packet
lists of the stock hang of 2026-11-29 00:00.

## What the watch run shows

One submit-path wait of 5 ms or more was written out: on `0x12004b53c8`, by a consumer thread, 6.7 ms, satisfied, "no
writer during it" in the waits census.

| Observation | Reading |
|---|---|
| The one store to `..53c8` in the window is by the title's render thread, 3.779 ms BEFORE the wait began, and it leaves `0x9076d6d8c` | That value is the acb family's token (`CUT-W.md`). The render thread ARMS the gate. It is not the release |
| The render thread's stores that leave 0, between -4.07 and -3.12 ms, go to offsets `..d8`, `..f0`, `..68`, `..80` of nine objects 0x400 apart; none to a `..c8` or `..38` address | Arming again: `..54f0` is the slot the acb's own end writes a timestamp to (acb dword 888), so these zeroes reset the objects' result slots before the jobs go out |
| From the wait's start to its end no store to any watched page was recorded, by any thread | The label went from the token to 0 without a CPU store through the watched mapping |
| The waiting thread stored nothing | As expected of a held thread |

**So the run does not show the render thread opening the gate. It shows the render thread arming it, and the release
arriving by a path that does not fault the page.** That is the second candidate of `CUT-W.md`: a write BC5 does not
register (the census's "no writer during it" says the same from the other side).

What the watch cannot see, so that "not a CPU store" is a strong pointer and not a proof:

- a GPU write (no CPU page fault at all): the pointer's own content;
- a host write through another mapping of the same memory (the heap is file-backed: a second view would not be protected);
- a store by a second thread during the one instruction another thread is single-stepped with the page open;
- a write done by the kernel on a thread's behalf (it fails or bypasses, it does not fault).

One instance only. The 118 other stores were not classified by address family in the summary.

## Which GPU write it can be

The pending-write table is filled by scans that know four packets: WRITE_DATA (0x37), RELEASE_MEM (0x49),
EVENT_WRITE_EOP (0x47) and ATOMIC_MEM (0x1e) (the unit's `hold_note_writes` and the scans it names; the `label_of` list in
`backend/src/policy.cpp` has the same four). Packets that write memory and are not in that list:

| Packet | Seen in the hung buffers | Note |
|---|---|---|
| EVENT_WRITE (0x46) with an address | 16 in the dcb of 7552 dwords, all at `0x120041d...` | Not the label table's range in that buffer; the packet kind is unregistered all the same |
| DMA_DATA (0x50) to memory | 1 in the acb of 991 dwords, to `0x12004bbb00` | Same heap, 0x6700 above the label table |
| COPY_DATA (0x40) to memory | not in the two lists (the lister kept packets with a heap address only) | TODO(verify): the lister's coverage of COPY_DATA's destination |
| A write inside a chained piece or a buffer the scan is not given | unknown | The known gap of the scan |

Neither hung buffer of 00:00 holds a write to a `..c8` address: the opener is a third buffer, one that was not among
the two that timed out.

## What this means for the two events

**03:13 (the give-up record) and the stock hangs:** the dcb waits on `..5438`; its writer is the acb, which waits on
`..53c8`; the opener of `..53c8` is a GPU write of a third buffer that BC5 does not register. With no registered
writer the acb gate has nothing to order itself after, and the dcb's wait sees "no writer came".

**08:58 (gfx and one compute ring each two fences behind, gfx in a WAIT_REG_MEM poll loop, a gfx buffer of 8992
dwords that BC5 built):** the question changes from "which host call holds the render thread" to "where is the
opener's buffer". Three places, in the order of what they would mean:

1. **Behind the waiter on the same ring.** gfx executes in order. If the opener is a gfx buffer submitted after the
   waiting one, or a later part of the same 8992-dword buffer BC5 put together, the ring waits for itself through the
   compute job: gfx waits `..38`, compute waits `..c8`, the release of `..c8` sits behind the gfx wait. No CPU thread
   is part of it, which fits a hang that only a reset ends. On the console this order cannot deadlock if the two
   buffers run on different queues or in the other order; so the defect would be where BC5 orders or merges them
   (the unregistered write is exactly what lets it do so without seeing the dependency).
2. **Not submitted yet, and its submitter held by the host.** The earlier first candidate, one step removed: the
   thread that would submit the opener's buffer is in a host wait on the gfx job.
3. **Already executed, before the token was stored** (the arm came after the release it was meant to precede). Then
   the label is never released again: a race of the host's own timing.

The fix differs: (1) registration of the missing write kind, after which the existing order rule holds the waiter
back; (2) the lane of `DEADLOCK-TEST.md`; (3) the order of the title's own stores against submits, which the host
must not change.

## The plan

**Step 0, reads on the box of the watch run's raw lines (no run, addresses and values only):**

- every store to a `..c8` or `..38` address among the 120: thread, value, time. If any leaves 0, this note's main
  reading is wrong and the opener is that thread;
- the two stores by host threads (the cq0 lane and the flip-label thread): address and value. They show whether a
  host replay of a GPU write is seen by the watch at all;
- the nine census lines in full: which label each wait was on, and for the three queue holds the writer that came
  410 to 898 ms later.

**Step 1, a census addition (normal build only, one switch, about 60 lines; the next census chain):**

- at each scan of a submitted buffer, and of each chained piece, for EVERY packet that can write memory (the four
  registered ones, EVENT_WRITE with an address, DMA_DATA and COPY_DATA to memory): if the destination lies in a
  watched page, one line with the buffer's kind and size, the guest queue, the ring, the submit's order number, the
  dword offset, the opcode, the address, and whether the write went into the pending-write table;
- at the acb gate and at a dcb wait's start: the label's value (already planned in `CUT-W.md`, step 2).

A run of the usual route then names the opener's packet and buffer on the first wait, hang or no hang. If its opcode
is one of the unregistered kinds, the fix is the registration and nothing else is needed.

**Step 2, at a stall (the same build, so that a hang is read instead of lost):**

- in the record written at the 2-s limit and in the fault record: for each job not yet signalled, per ring and in
  submit order, its waits (address, value seen) and its writes to watched pages with their dword offsets. Three such
  lines decide between places 1, 2 and 3 above;
- one stack sample of every thread of the title at that moment with exp 0439's stack tooling, the render thread
  first. It costs nothing more and it is what refutes or shows place 2: a render thread inside a host wait on a gfx
  fence, against a render thread in the title's own code or idle;
- the stall sampler on the box saves no buffer content and no compute queue state (version 0377: 50 registers). A
  hang on a lean build therefore stays unidentifiable; only a normal build with this census can name it. Extending
  the sampler by the waiting packet's poll address is the top session's tool to change, not this experiment's.

**Step 3, only if step 1 shows the opener registered and in order:** the watch's blind spots above, starting with a
second mapping of the label heap.

**Not planned:** a longer time bound, a retry, or a reset as a way out. A build before step 0's answer.

## Not checked

The stall event's files (on the box). Whether the 8992-dword gfx buffer of 08:58 holds a wait on `..38` at all: the
sampler kept no content. Whether the es cut changes any of this: one hang in one run against two in about 35 stock
runs separates nothing.

## Step 0, read on the box by the top session (2026-11-30)

- All 20 stores to a `..c8` or `..38` address are by the render thread, in two bursts of 10 some 56 ms apart, and
  every one leaves the family's token. None leaves 0. The arming reading holds; no CPU thread releases these labels.
- The two host-thread stores are to a host page that shares the watch, not to the label heap.
- The waits census's line for the 6.7-ms wait: no writer during it, the last writer of that label registered
  0.9 ms BEFORE the wait began, submitted by another thread. **So the opener of `..53c8` in this instance is a GPU
  write of a buffer the host did register**, and "unregistered" in the sections above is too strong: the opener is a
  third buffer, registered at least sometimes. Whether always, on which ring, and where it stands against the
  waiter, is what step 1 reads.
- The three queue holds on `..4fc8` saw their last writer 137 to 192 ms before the hold and the next one 214 to
  898 ms after it began: the gate's writer is submitted late by a wide margin, in a run that did not hang.

Step 1 is built: `../census/mkgw448.py`, `gwsum448.py`, `dechain448v6.sh` (`../census/README.md`, last section).

## Step 1 ran (2026-11-30): the handshake is whole and registered; the plan from here

The writers census ran on the second title (normal build of the four patchers, 480 s, exit 0, no GPU line, no
fault, no hang): 52,909 packets on six pages, 127 kinds, 29 waited addresses.

**What it shows.**

| Finding | From |
|---|---|
| Every `..c8` gate is released by a RELEASE_MEM (DATA_SEL 2) of a **dcb**, executed and registered | section 1, all 13 `..c8` addresses with a write |
| Every `..38` label is released by a RELEASE_MEM of an **acb on a compute ring**, executed and registered | section 1, all 14 `..38` addresses |
| So the object is a two-way handshake: a draw buffer opens the gate of a compute job, the compute job's end opens the label a draw buffer waits on. Nothing in it is unregistered, dropped or written by another packet kind | sections 1 and 3 |
| The compute buffer is often submitted BEFORE the draw buffer that opens its gate: 9 to 13 submits and 28 to 35 ms earlier, in more than a hundred cases | section 2, "the first write after a wait that had none" |
| One gate (`..37c8`) is waited four times for each release | 3568 waits, 892 releases |

**What it does not show (three lines of the summary that look like leads and are not).**

- The 1172 RELEASE_MEM "NOT EXECUTED, not registered, on a waited address" are at `0x7fd7aac45000` and `..008`: a
  host address, not the title's heap. It is the page of the host's own label that shares the watch (the two
  host-thread stores of the watch run were to the same kind of page). Waits and releases there are served by the
  host's CPU by design.
- "NO write since the wait before it" x1663 on `..7c8`: the summary pairs one release with one wait, and that gate
  has four waits per release. A fault of `gwsum448.py`, not of the run.
- `0x12004b73c8`, one wait and no write: a page listed late; the table is the last 60-s one, the release can lie
  after it. Open, one instance.
- The 16,752 RELEASE_MEM with DATA_SEL 3, executed and not registered, are on no waited address.

**So "a write the host does not know" is refuted for this object.** What remains for the hang is the ORDER of a
handshake whose four steps come from two rings and one CPU thread:

1. the title's render thread arms both labels (stores the tokens);
2. a dcb on gfx releases the gate `..c8`;
3. the acb on a compute ring passes its wait on `..c8`, runs, and releases `..38`;
4. a dcb on gfx passes its wait on `..38`.

At 08:58 gfx stood in a wait and one compute ring stood too. With this handshake that is: step 4's dcb is on the
hardware, step 3's acb still waits on its gate, and step 2's release is not going to execute. Three ways there:

| | How | What would show it |
|---|---|---|
| H1, the arm of the next cycle lands between a release and a late wait | The dcb's release of cycle N executes; the acb of cycle N is not yet waiting on the GPU (it was submitted or let through late); the render thread arms cycle N+1; the acb now finds the token and waits for the release of cycle N+1, which is queued on gfx behind the dcb that waits for this very acb | For the stuck acb: its wait began after an arm that followed the last executed release of its gate |
| H2, the host puts the releasing dcb behind the waiting dcb | The title submits step 2 before step 4 and the host's deferral, merge or split reverses them on the ring | Submit numbers against kernel sequence numbers on gfx, for the two dcbs |
| H3, the host's own hold makes the acb late | The deferred-queue hold of the watch run (three holds on `..4fc8`, their writer 214 to 898 ms after the hold began) is a host mechanism that keeps a compute buffer back by more than a cycle; it is what makes H1's lateness | A hold of that queue in the cycle before the stall |

On the console the acb waits ON THE GPU from the moment it is submitted: the release is seen when it executes, and
a later arm cannot undo a wait that has passed. A host that holds the buffer and looks at the label's value later
reads a level where the console saw an edge. If H1 with H3 is the case, the faithful rule is: a held compute
buffer's wait is satisfied by the first registered release of its label that is submitted after the buffer was
queued, whatever the label reads afterwards. Universal, decided at run time, no clock. **A direction, not a fix to
write yet: the run above did not hang and none of H1 to H3 is shown.**

**The plan.**

- **Step A, no run, a read of this run's raw lines on the box** (`gw-second.lines.zst`; a small script of mine,
  `gwseq448.py`, addresses, counts and times only): for each gate, the cycles in time order, release submits against
  wait submits. Wanted: the spread of "wait submitted before or after its release", and every cycle whose counts are
  off (a release with no wait until the next release; a wait that falls after two releases). Such cycles are the
  near-misses of H1; if there are none in 900 cycles the hang needs something rarer and step B must run long.
- **Step B, census additions (normal only, the same switch):** (1) the arms: the watch's ring of stores written out
  with every 60-s table and at a tail, so that the tokens' times stand between the submits; (2) for each job that
  carries a release of, or an executed wait on, a watched label: one line when its fence is signalled; (3) at a
  queue hold and at a host-side pass of a gate wait: one line with the label and its value. Then each cycle reads
  arm, release submitted, release done, wait submitted, wait passed. `gwsum448.py` gets the pairing fault above
  fixed.
- **Step C, runs until a stall, on that build.** The usual route; about one stall in 17 stock runs so far. A stall
  on a normal build ends in the host's own record (the 00:00 stock hang did: the 2-s limit comes before the
  kernel's 10 s), and the census writes its last 4096 packets, the arms and the done lines into it. That one record
  names H1, H2 or H3. A lean stall names nothing (08:58).
- **Step D, only then, the fix, behind a switch in a private build with the census on.**

**Not planned:** a longer bound, a retry, a reset; a fix before step C's record.

## Steps A, B and the candidate rule are built (2026-11-30)

`../census/gwseq448.py` (step A), `mkgs448.py` and `dechain448v7.sh` (step B with the candidate rule behind
`BC5_0448_GATE_LATCH`, off by default); described with the rule's limits in `../census/README.md`, last section.

Reading the gate's code changed two things in the section above:

- The host gate (`acb_ready`) does not hold a buffer whose release is in flight: such a wait is kept for the GPU, as
  on the console. It reads the label's VALUE only when no registered write is pending. So H3 as written (a hold that
  makes the buffer late by a whole cycle) is weaker: the long holds of the watch run can simply be buffers the title
  submits before their release. What the level read can miss is narrower: a release that ends during a hold, with
  the label armed again before the gate's next look. The census's "latch" lines count exactly that, rule on or off.
- After the gate, a compute buffer's wait that is neither satisfied nor kept is waited for on the CPU for up to 2 s
  (the submit path's limit for an acb, 8 ms for a dcb on the game thread). The stock records' "2-s limit" is this
  wait, not the kernel's.

So the series of step C answers two questions at once: does the latch case occur at all (the count of latch lines
over the runs with the rule off), and does a stall still occur with the rule on. If no latch line is ever written
and a stall comes, H1 in this form is refuted and the stall's own record (held buffers, last packets, arms, job
ends) is what names the order.

## The first two runs of step C (2026-11-30): the latch lines are another case, the written-again case is at 0

Run 1 (rule off) and run 2 (rule on), 480 s each, both clean. 9 and 11 latch lines, all of one shape: a 241-dword
acb, its wait at dword 100, ring 1, on `..37c8`; the releasing dcb's job ended 0.5 to 1.3 ms after the hold began;
**the label reads 0 at that look.** So the wait is satisfied by its value and the gate holds it all the same. That
is not the compare and not a missed look: `acb_wait_unready` holds a wait that reads satisfied while a writer of its
label is taken or sits in an open chain and is not yet registered (exp 0438's two tests, on by default). The census
counted that as a latch case because its test was "a satisfying release ended during the hold and the gate still
says unready", whatever the reason.

- The case the rule was made for, the label WRITTEN AGAIN before the gate's next look, occurred 0 times in 20 latch
  lines of two runs.
- In run 2 the rule passed the 11 waits one look earlier than exp 0438's tests would have. The label read 0, so the
  console passes there too; but it is the rule overriding another rule's hold, which it was not written to do.
- `gwsum448.py` now splits the latch lines by what the label reads (what the release wrote, or something else) and
  lists the five longest holds.

The gap of 11 between holds begun and ended in run 2 is the counter: a pass removes the hold without a "hold ends"
line. The longest hold, about 1.06 s in both runs, is not yet read (label, and how it ended).

If the remaining runs keep the written-again count at 0, the rule is idle for H1 and H1 in this form is not the
stall's cause on this route; the rule then goes, and the series' value is its stall record, if one comes.

Read on the box for runs 1 and 2 (2026-11-30): the split shows 20 of 20 latch lines with the label reading what the
release wrote, none written again. The first latch's hold began on the token. The delay exp 0438's tests added
after the release, in run 1: 0.4 to 0.7 ms in eight of nine cases, 16.2 ms once: a perf note, not a finding. The
five longest holds of each run (up to 1063 ms, nearly all on `..4fc8`) all lie in one burst 55 to 68 s into the run,
before the route's keys, during the load, and all but one end by "a writer is in flight": the title submits those
compute buffers up to a second before the draw buffer that opens their gate; the host adds nothing there. The burst
is not at either stall point (222 s and 333 s into their runs). The line times are seconds since boot, not since the
run's start.

## The series' result and the candidate rule (2026-11-30)

Reported by the top session from the box: the v7 series is done, 12 of 12 runs clean (no stall, no GPU kernel line),
the rule off and on alternating, 480 s each, the normal census build. Latch lines per run with the rule off: 9, 2,
6, 6, 9, 15; with it on: 11, 7, 8, 7, 4, 6, every one of those 43 passed by the rule. In all 12 runs: 0 waits that
came a cycle late, and 0 latch lines on a label written again (runs 1 and 2 by the later split, runs 3 to 12 by the
summary's own field). The thread census named no give-up, cycle or missing writer.

Decision: `BC5_0448_GATE_LATCH` is dropped from the candidates.

- It never met the case it was made for (H1: the next cycle's arm between a release and a late wait). 0 of 90 latch
  lines, 0 late waits over 12 runs.
- Every one of its 43 passes was something else: a wait already satisfied by its label, held by exp 0438's two tests
  for a writer taken or open and not yet registered. Passing those is the override the rule's own limits named: it
  undoes a hold exp 0438 added against a real fault (F848's family), for a gain of 0.4 to 0.7 ms per case. That is
  a change in behaviour with no evidence behind it.
- So the rule is not kept "in case": on by default it would weaken exp 0438's gate, and off it is dead code.

What this does not show. The 12 runs had no stall, so they hold no record of one: H1 is not observed on this route,
not refuted as the cause of the 08:58 stall, and H2 and H3 are untouched. The census build itself may shift timing
(a diagnostic can hide a symptom as well as make one). The stall was seen on a lean build of the cut-2 block only
(2 of 2); the arms series (control, part e, part s, lean) is the next data on it.

What stays and what goes. The rule's code lives only in `census/mkgs448.py` of the private census build; nothing of
it is in a patch or a shared build, so nothing has to be removed from the tree. The census half of mkgs448 (holds,
job ends, latch lines with their split) stays as the catcher for a stall record: if an arm stalls and is repeated
on a normal build, that build is v7 with the rule's word left unset. A v8 without the rule's lines is not worth a
build of its own; it is cut when the patcher is next changed.

Left as notes, not work: exp 0438's tests delay a satisfied compute buffer by 0.4 to 0.7 ms, once 16.2 ms (perf);
the single wait on `..73c8` with no write in the lines is unexplained.
