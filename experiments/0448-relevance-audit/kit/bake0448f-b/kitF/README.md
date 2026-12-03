# Build F of bake 0448f (b): the kit for box step B1

Made on the laptop 2026-12-02 from the unit after `mkf12.py`, `mkf34.py`, `mkf7a.py`, `mkf5a.py`, `mkf7b.py`, `mkf7c.py`
(parts 1-7; part 6 needed no code) and the backend after `mkbe8.py` (part 8). Nothing here has been compiled yet.

| File | md5 (first 8) | What |
|---|---|---|
| `0007-bc5-bake0448f-b.patch` | `d5ba4c9b` | the tree's 8 changed files and 5 new headers against the shared tree after bake 0448d; unit `5cd18639` (was `2d2e28cb` in (a)); `src/bc5/pw0439.hpp` is no longer created (nothing includes it) |
| `be-changed/src/direct.cpp` | `2fb13fe4` | part 8: PIECE_WAITS=3 out; the counting busy probes and the pw439 lines only with `BC5_0448_BE_PROBES` (a backend build option, not set) |
| `be-changed/src/policy.cpp`, `state_stack.cpp`, `include/bc5/direct.hpp` | `85aa4072`, `9a6010af`, `5dcd5164` | as in (a) |
| `be-new/include/bc5/cs0439.hpp`, `dk0439.hpp`, `sr0439c.hpp` | `8c77f916`, `565f3d80`, `bae0ebee` | as in (a); `pw0439.hpp` dropped |
| `f4chainF.sh` | made by `../mkchainF.py` from (a)'s `f4chain448.sh` (`50f76b4f`) | (a)'s chain over F, in its own directories (`f4b`, `raw-f4b`, `d/priv448fb`; (a)'s `d/priv448f` stays as the reference); `F4448_BUILD_ONLY=1` = B1 |

On the box: the kit's files in `~/bc5-work/exp0448/bake0448fb-kit/` (the patch, `be-changed/`, `be-new/`), the script in
`~/bc5-work/exp0448/`. B1 (no module needed, no run):

    systemd-run --user --unit=x448f4b --collect -p RuntimeMaxSec=7200 --working-directory=$HOME/bc5-work/exp0448 \
      --setenv=BASE_PINS="<the shared state now>" --setenv=F4448_ENV=$HOME/bc5-work/bc5-run.env --setenv=F4448_BUILD_ONLY=1 \
      bash $HOME/bc5-work/exp0448/f4chainF.sh

The words the strings check accepts as gained include F's three A/B words (`BC5_0448_EXIT_LADDER`, `BC5_0448_PRESENT_POLL`,
`BC5_0448_FLIP_LABEL_BOUND`); a laptop count over the preprocessed unit finds no word lost against the shared unit, in
normal or lean. Expected: 2-3 compile rounds (PLAN B1).

**Round 1 (box, 07:43):** normal built; lean failed on two counters whose declarations slice c fenced and whose uses it
kept (`g_xq_unmapped`, `g_xq_acb_let`). Fixed in `mkf7c.py` (unit `8cc9c6db` -> `d4aef734`, patch `76ec44b1` -> `43975ec0`,
`f4chainF.sh` regenerated). New laptop check `../check/undecl.py <normal pp> <lean pp>`: a namespace-scope name declared
in the normal view and not in the lean view that the lean view still uses (globals `g_`/`t_`/`k` and tagged names). It
finds exactly round 1's two names on `8cc9c6db`, 0 on `d4aef734`, 0 on the unit before slice c and on (a).

**After B2's first run (12-02 08:05):** `../mkf6b.py` (parts 6 for real, ep448, part 3's ends; see ../README.md). Unit
`06b21bad`, patch `e5ee0f48`, `f4chainF.sh` regenerated (its strings check also accepts `BC5_0448_CQ_ONE`). F needs B1 again
(the unit changed); then B2. The A/B words: `BC5_0448_CQ_ONE=1` (part 6), `BC5_0448_FLIP_LABEL_BOUND=1` (5a),
`BC5_0448_PRESENT_POLL=1` (part 4), `BC5_0448_EXIT_LADDER=1` (part 3).

**After B2's second run (12-02 08:26, exit 65 at 44 s, "compressed video-out read requires clean native GPU contents"):**
`../mkf6c.py` (tag cs448b): the decompress job's callback goes to the graphics queue (before the flip's post, as the one
queue had it); each compute ring gets its own completion queue; the flip's post first waits until every compute queue
has processed the jobs the GPU has finished (not the ones it has not). Unit `ce3a7805`, patch `84f0f20a`; B1 again.

**After B2's third and fourth runs (normal clean 240 s; lean exit 65 twice; CQ_ONE=1 with 5a unbounded: a GPU hang):**
`../mkf6d.py <unit> <videoOut.cpp>`: lean prints one line before a compressed present (fm448b: the request's kept mark,
the latest state, the newest flip's pending and decompress state), and `BC5_0448_CQ_ONE=1` brings 5a's bound back with
it (ep448b). Unit `ef1111ec`, videoOut.cpp `a0fa044e` (was `ba131858`), patch `94b34a7e`; B1 again. Reading:
notes B2-fourth-reading.txt.

**After the three lean runs of 10:08-10:18 (a present with mark 0 though the surface was plain; a compute job waiting on
a label no job writes):** `../mkf6e.py <unit> <videoOut.cpp>`: each flip carries its own decompress outcome (fm448b);
the pinned decompress path takes a buffer from a pool that grows and never waits or drains (dca448); the present asks
for the surface's latest state only when no mark is kept for its request (pr448b). Unit `cb9f388a`, videoOut.cpp
`22494bfe`, patch `8895c8fe`; B1 again.

**After the lean series of 10:29-10:38 (play clean twice; the second run's exit hung on jobs waiting for the title's
never-submitted next job):** `../mkf6f.py <unit>`: part 3's exit as the console's queue teardown (tag ex448c). Unit
`05b5fa91` (videoOut.cpp `22494bfe` unchanged), patch `140cb2b5`; B1 again.

**The swap kit (12-02, after B2: 4 lean + 1 normal runs clean):** `swap0448fb.sh` / `undo0448fb.sh` (bake 0448f (a)'s
swap and undo with this kit's names: the patch `0007-bc5-bake0448f-b.patch`, `pins0448fb.inc`, the keep directory
`~/bc5-work/bake0448fb`, binaries kept as `*.before-0448fb`), `pins0448fb.inc` (NEW_T from `swap0448fb.sh newt` on the
box; binary pins as the top read them from the e1ecdd4a build), `DOCS-ROWS.md` (drafts for CLAUDE.md, HANDOFF and
README, with the values only the swap gives left open).

**After B4's stop (11:24: runner-ended third-title runs reported exit 143 on F, 0 on bake 0448d):** `../mkf6g.py <unit>`
(tag ex448d): pl439's SIGTERM/SIGINT handler (priv113's, in both builds since part 1) ended with 128 + the signal after
the drain; on the stock path the window library turns SIGTERM into a quit and the emulator ends with 0. One behaviour:
a requested end ends with 0 after the drain (a fault in it still 86). Unit `3ac8bbf4`, patch `4c8e57b6`,
`f4chainF.sh` regenerated, `pins0448fb.inc` updated (binary pins TO-FILL: B1 again). The chain and the launcher need no
change.

**After B4 of 11:40 (the third title's normal run: two compute rings stuck from about 41 s; the presenter's exit 65
overtook the fault record, only the hang helper's quick dump was written):** `../mkf6h.py <unit> <videoOut.cpp>`: a
fault stops the presenter until its record ends the run (fp448); the record says where the game thread waits and
since when (gw448: drain, wait_jobs, the compute-ring placement, 5a's flip-label waits). Unit `1cd86f35`, videoOut.cpp
`8397ec88`, patch `77b5b178`; B1 again.

**After B4 of 12:01 (the first title, lean: an acb waited 83 s on a label no submitted job writes; our fence timeout
came 80 s late):** `../mkf6i.py <unit>` (tag cs448c): a post went to the queue of the thread's last fence, a class never
reset; a dcb replay after a submission that pushed no fence of its own went to the last acb's compute queue, behind a
job waiting for the title's next dcb. Every submit_now now starts with the graphics class. Unit `b2d352b5`, patch
`a741afe3`; B1 again.

**gw448 widened (after the 11:56 record said "none of the named waits"):** `../mkf6k.py <unit>` (tag gw448b): the
record's line also names the title's wait for its GPU event queue (kevent on /dev/gc, any title thread, with its tid),
sync_mappings, the import of the title's memory, the chain's flush, a soft-CP wait served on the CPU and submit_now.
Unit `ee3dbaa5`, patch `271406f3`; B1 again (only if the first title hangs again on 48312b22 without an answer).

**gw448 per thread (after the 13:20 stop: the hung gfx job came from the bc5-ring thread, the title's ring path):**
`../mkf6l.py <unit>` (tag gw448c): every thread entering a named wait has its own slot (32; thread id and name in the
record), so the bc5-ring thread and the completion threads are recorded too (before, one "game thread" slot, taken by
t_cq == 0, which also holds for the completion threads). Unit `5cd18639`, patch `d5ba4c9b`; B1 again.
For the run: keep the play log on disk while the run goes (the 13:20 log was lost with the page cache), e.g. a loop
`while sleep 1; do sync -f <play log>; done` beside the run, or the log on a path synced each second.

**Lean without F's diagnostic code (tag ln448b, 12-02):** `../mkf7d.py <unit> <videoOut.cpp>` compiles out of lean
every record, line and counter that parts 1-6 put there:
- gw448 in all three forms;
- tr448f's start line and ex113's line for `=0`;
- the exit's lines (ex448, ex448b, the ladder's line and exit directory, pl439e) and the lines of ex448b for an error
  job and of dca439 for a failed decompress;
- the counters those lines read;
- the fault record's additions: rp107's quick dump, heads.txt, p109's line, k6439's line and mapping flags (lean writes
  the shared two columns) and pw439's pieces;
- the job record's fields only heads.txt read;
- ew439's journal fdatasync;
- the dead-in-lean body of umr_on_timeout;
- fm448b's lean line in videoOut.cpp and bc5_dc439_describe.

Behaviour and the four A/B switches stay. The normal view differs only by `[[maybe_unused]]` on five locals and one
parameter, and by the job record's fields split over lines.

Count with chk2.sh's macros (`KYTY_BC5_DIRECT BC5_LEAN`): among the lines F adds to the shared lean view, output or I/O
calls (fprintf, printf, journal, LOGF, puts, fopen, fwrite, fsync, fdatasync, ofstream, perror, backtrace, posix_spawn,
system) were 48 of 1543 added lines at `5cd18639`. At `9e54af9f` they are 2 of 1173, the two reads of the module's
parameters (`compute_pin`, `lockup_timeout`), which decide behaviour. So the diagnostic output and I/O count is 0.

Tagged names in the lean view (`gw448`, `Gw448`, heads.txt, `pl439_heads`, `qk107`, `g_wto_last_ns`, `k6439`, `pw439`,
`bc5_dc439_describe`, `g_ex113_jobs`, `g_ex448c_released`, `g_ex448_tid`, and fm448b's line in videoOut): 0 each.

Other checks:
- chk2.sh: normal and lean depth 0, dups 0; no new unused statics. Lean has 17257 non-blank lines, was 17655.
- undecl: 0 names used in lean that only normal declares.
- declorder: lean 0; normal 1, as before.

Unit `9e54af9f`, videoOut.cpp `64dbbe93`, patch `a477f9b3`, `f4chainF.sh` regenerated, pins updated; B1 again.

The shared lean's own diagnostic code from before bake 0448f is out of this count. For example, the timeout probe and
the fault record (fr412) are in the shared lean too.

**The second title's hang on the pinned layout (tag xq448, 12-02, after the clean XQ-off run zs-SW1-180020):**
`../mkf7e.py <unit>` and the backend's `direct.cpp` / `direct.hpp`. With `BC5_0439_XQ_GFX` / `BC5_0439_XQ_ACB` on, every
cross-queue memory wait went to the GPU, including one whose writer the title had not submitted yet. A waiting job
holds its in-order ring. Guest compute queues share the seven pinned rings (w428's rotation over the queues the title
touches), and every dcb shares the one GFX ring. So a writer submitted later, behind the waiter on the same ring,
never ran. This matches the records: acb waits on per-job slots whose releases sit in jobs that never ran.
TODO(verify): on the console each guest queue is its own hardware queue, so a waiting queue stalls only itself.

Now a wait stays on the GPU only in two cases: it is met now, or its label's last pending write is in a job already
submitted (`ring_will_satisfy`, the same rule the words-off path uses). Every wait kept on the GPU then has its writer
submitted before it, so the waits can form no cycle. Any other wait takes the words-off path: the acb is held on the
host, and the dcb's wait is served on the CPU.

In a chained or called piece, the backend asks the same test through a hook the host sets
(`bc5::direct::set_xq448_wait_ahead`, without waiting for early-registered writers, since it runs under the device
lock; `g_plw_mutex` is a leaf lock). A piece wait whose writer is not ahead goes by the piece filter's own rule, as with
the words off.

`BC5_0448_XQ_WRITER=0` gives exp 0439's rule back (A/B; on unless "0"). The change has no line and no counter, and adds
14 non-blank lines to lean (17271).

Checks:
- chk2: depth 0 and dups 0 in both builds.
- undecl: 0.
- declorder: 0 new.
- The lean output and I/O count stays as above.

Unit `e8af6913`, patch `34312330`, backend `direct.cpp` `debfefce` (was `2fb13fe4`; `6c0b2d4c` since rd448), `direct.hpp` `296772c3` (was
`5dcd5164`), `f4chainF.sh` regenerated (its strings check also accepts `BC5_0448_XQ_WRITER`), pins updated. B1 again.

**No sharing behind a waiting queue (tag pl448), and the kit over the 0448f swap (12-02, after the third title's
XQ-off run za-SW1-180410 came out dark):** `../mkf7f.py <unit>`.
- xq448 is now off unless `BC5_0448_XQ_WRITER=1`. Without it the rule is exp 0439's: every cross-queue wait stays on
  the GPU. The third title's picture needs the waits whose writer is not yet submitted.
- pl439's placement already never puts a job behind another guest queue's wait-carrying job:
  - a queue stays on its ring while it has jobs in flight;
  - a wait-carrying job only goes to a ring with no other queue's job in flight;
  - other jobs avoid rings with another queue's wait-carrying job;
  - otherwise the job is held on the host.
- Its one exception was the 2-s hold bound, which placed the job on the least-loaded ring anyway. That is the
  deadlock shape: a GPU wait lasts as long as the title makes it last.
- With `BC5_0448_PL_NOSHARE` (on unless "0") a hold lasts until a ring qualifies. The exit flag still ends a hold.
- Why this cannot deadlock: a ring that holds a waiting job then holds only that queue's jobs, so a wait stalls only its
  own queue, as each queue does on the console. A held job's ring frees once that ring's non-waiting jobs drain, which
  needs more rings than queues with a waiting job in flight at once. The third title has at most 5 such queues
  (census), against the 7 rings used.

Unit `bfbcd976`.

Since the 15:24 swap the shared tree is build F at `a741afe3` (unit `b2d352b5`, export direct.cpp `2fb13fe4`). The kit
now carries two patches:
- `0008-bc5-bake0448f-c.patch` (`e0a47e8b`): the increment over that tree. It changes only the unit (`b2d352b5` ->
  `bfbcd976`) and videoOut.cpp (`8397ec88` -> `64dbbe93`), and it is what the chain and the swap apply.
- `0007-bc5-bake0448f-b.patch` (`cb160eb0`): the whole of F against the tree after bake 0448d, kept for the series.

The backend changes `direct.cpp` (`2fb13fe4` -> `debfefce`, then `6c0b2d4c` by rd448) and `direct.hpp` (`5dcd5164` -> `296772c3`) over the
swapped export.

rd448 (`../mkrd448.py`, backend only, apart from any hang fix): the backend's `va439_reside_on()` asked for
`BC5_0443_PIN=1` while the host's `p443_pinned()` is on unless "0" since tr448f, so a run with no word had the host
pinned and the backend's residency default (va439r2) off. Both now read the word the same way; the module still
decides. A/B with the existing word `BC5_0439_VA_RESIDE=0` (off) or `=1` (on anywhere). `direct.cpp` `debfefce` ->
`6c0b2d4c`; the unit is unchanged. A build of the kit before rd448 has the old backend, so the chain must build again
(not REUSE=1: its reuse test does not read the backend).

`f4chainF.sh` (regenerated, `278e75e3`; `a3a77b52` and `29717bd3` before; BC pins direct.cpp `6c0b2d4c` since rd448):
- checks the swapped tree's pins;
- no longer asks a build to gain BC5_0443_PIN, XQ_GFX, REPLAY_HOST_ONLY and VD2_SIZES: they are in the shared builds since
  the swap, so B1 of 12-02 stopped there after a good build; the check that each binary holds them stays;
- copies the five headers from the tree;
- its start line names the module, or "build only", instead of a fixed "stock";
- a laptop stand-in of its patch section, on a741afe3's files and the export, gave every new pin.

`swap0448fc.sh`, `undo0448fc.sh` and `pins0448fc.inc` replace the 0448fb names:
- keep directory `~/bc5-work/bake0448fc`, binaries kept as `*.before-0448fc`, so the 15:24 swap's keep directory and its
  undo stay intact;
- OLD_* = the 0448f pins (tree diff `1f21fe6a`, direct.cpp `2fb13fe4`, normal `84f2be84`, lean `48312b22`, archive
  `d1fde6b6`);
- TREE_NEW and BE_NEW are empty.

Checks: chk2 depth 0 and dups 0 in both builds (lean 17281 non-blank lines); undecl 0; declorder 0 new.

## Bake 0448f (d): the three host-made cycles of the second title (12-02 evening)

Made by `../mkf7g.py` (unit `bfbcd976` -> `a1c08daa`) and, in the backend, `../mkrd448.py` then `../mkva448.py`
(`direct.cpp` `debfefce` -> `6c0b2d4c` -> `9feb714c`). videoOut.cpp is unchanged (`64dbbe93`).

What the runs showed (second title, kit 03a53326's build, the box's ten-ring module, `bc5_vm_nohole` 3):
- zs-NW1-195011 (normal): a GFX job stood at a GPU-kept wait whose writer, a compute job, had not started. The kernel
  held every later submit behind a page-table clear. Mode 3 issues kept unmaps as plain UNMAP/CLEAR at every submit, and
  `amdgpu_vm_clear_freed` syncs to every in-flight job of the VM (exp 0443 §33.1, F918 (3)). With
  `BC5_0439_VA_DEFER=4` the normal run was clean (zs-NW1-200025).
- zs-SW1-201250 (lean, mode 4): an early hang at 8 s. va.log held 11,762 ops, every one a REPLACE, and no thread waited
  in a kernel memory path. With `BC5_0448_CQ_ONE=1` the run went on to 150 s (zs-SW1-201639).
- zs-SW1-201639: the active bc5-ring thread sat in a short-sleep poll from the hang on: pl448's placement hold, on the
  thread that submits every guest compute queue. `BC5_0448_PL_NOSHARE=0` ran clean through the same scene
  (zs-SW1-202121).

What this kit changes. Every default holds with no word, and every change keeps an A/B word:
- **pl448f.** Before bc5-ring takes a queue's next acb, it asks whether that acb can be placed now (`pl448_ready`). This
  is the same decision `pl439_ring_for` makes (`pl439_pick_locked`), without a reservation.
  - If the acb cannot be placed, it stays in its queue (the read pointer is kept), the other queues are served, and it
    is asked again on the next pass.
  - With the placement on, bc5-ring takes one acb per queue per pass, so each acb is decided against the state its own
    submit sees.
  - A held queue never takes the old 10-s "proceeding" path.
  - `pl439_ring_for` keeps its poll as the fallback (`BC5_0448_PL_NOSHARE=0` still gives the 2-s placement there).
  - An acb the compute ring refuses is no longer placed first, so it leaves no reservation that counts against other
    queues.
  - On the PS5 each guest queue's CP waits on its own, and no queue's wait stops another queue's submit.
- **cq448d.** The split completion queues of part 6 are off by default; `BC5_0448_CQ_ONE=0` turns them on (A/B). Their
  faithful fix is not written. It needs two things: a host post (a replay's label write) never queued behind an
  unrelated waiting job's fence, and no unbounded flip-label wait (fl448).
- **va448d.** In the pinned layout, `BC5_0439_VA_DEFER` defaults to 4: every UNMAP/CLEAR is a REPLACE with PRT pages
  (exp 0443 §33.12). `BC5_0439_VA_DEFER=3` gives mode 3 back.
- **va448s (backend).** Mode 4 notes each range it makes PRT; any other VA op over a range takes it off the note.
  - At a submit, if `flight_mu` can be taken without waiting (no kernel call in progress) and no job of the VM is in
    flight on any ring, the noted ranges are CLEARed. With nothing in flight the clear syncs to nothing, and a stray GPU
    access to a released range faults with a record again.
  - While the sweep is on, the note's lock is held across every VA op, so a sweep never clears a range that a
    concurrent op is mapping.
  - `BC5_0448_PRT_SWEEP=0` keeps the PRT pages (A/B).
  - The interval note passed a randomised laptop test: 200,000 add/cut operations against a reference set, 0 mismatches.
- **rd448**, unchanged: the backend's pinned test is the host's.

Pins:
- `0008-bc5-bake0448f-c.patch`: `197f753a` (over a741afe3's tree: unit `b2d352b5` -> `a1c08daa`, videoOut `8397ec88` ->
  `64dbbe93`).
- `0007-bc5-bake0448f-b.patch`: `f6cc4157` (the whole of F against the 0448d tree, for the series).
- Both are regenerated the way the earlier ones were; the same method reproduces `e0a47e8b` and `cb160eb0` byte for
  byte.
- `f4chainF.sh`: `7b97e20e`. The chain must build again: REUSE does not read the backend.
- `pins0448fc.inc`: `c428417e` (NEW_D `9feb714c`, P4 `197f753a`).
- The swap and undo scripts are unchanged.

Checks on the laptop:
- chk2 depth 0 and dups 0 in both builds (lean 17,320 non-blank lines);
- undecl 0; declorder 0 new in either build;
- no new getenv in lean other than A/B words, and no new diagnostic line;
- the chain's patch section on a stand-in of a741afe3's files and the export gave every new pin.

Not compiled here: B1 builds it.

## Bake 0448f (e): pl448f's cost, a queue's run decided once (tag pl448f2)

Made by `../mkf7h.py`: unit `a1c08daa` -> `2fb572e7`. The backend is unchanged (`9feb714c`).

Why. The B1 of (d) (normal `c6eae026`, lean `7faa1d76`, archive `e72e4289`) ran the third title clean with correct
colours, but at 20.87 lean flips/s, against 29.56 with the same words on the earlier build. pl448f took one acb per queue
per pass. That split a queue's run, one chained submission before (ADR 0010), into one kernel submission per acb, and it
ran every acb's carries and refusal scans twice.

What changes:
- bc5-ring adds a queue's acbs in order (`pl448_run_add`) for as long as the run as a whole can still be placed. The
  test is the same `pl439_pick_locked` decision: one ring, and that ring must take a waiting job when any acb of the run
  carries one.
- The run is cut before the first acb that would make it unplaceable. That acb stays in its queue for the next pass,
  and the other queues are served.
- The run's acbs are then placed as the run was decided: `pl439_ring_for` uses the run's wait flag.
- Each acb's carries and refusal results are kept for its placement, so every scan runs once.
- `BC5_0448_PL_QUEUE=0` turns the queue hold off (A/B): bc5-ring takes the whole slice and `pl439_ring_for` holds as in
  (c).

Pins:

| File | md5 |
|---|---|
| `0008-bc5-bake0448f-c.patch` | `c9358afb` |
| `0007-bc5-bake0448f-b.patch` | `b3008f0b` |
| `f4chainF.sh` | `bba0438a` (`EXTRA_GAINED` adds `BC5_0448_PL_QUEUE`) |
| `pins0448fc.inc` | `4c792a3c` |

Checks:
- chk2: depth 0 and dups 0 in both builds (lean 17,350 non-blank lines);
- undecl: 0;
- declorder: 0 new;
- the chain stand-in gave unit `2fb572e7` and `direct.cpp` `9feb714c`.

## Bake 0448f (f): the placement sees the kernel's finished jobs; the 2-s placement is the default again

Made by `../mkf7i.py`: unit `2fb572e7` -> `b4f00762`. The backend is unchanged (`9feb714c`).

Why. Bake (d)'s second title hung at 5.7 s (zs-SW1-204951). bc5-ring was idle-polling a held queue and game-main was in
a futex. A placement job left `g_pl_jobs` only when its completion queue reached its fence (`pl439_done`). With one
completion queue (cq448d) that happens in submission order. So a compute job the GPU had already finished still counted
as in flight while an earlier GFX job stood at a GPU wait, and when that wait's writer was the held acb, the hold never
ended. The 2-s placement (PL_NOSHARE=0) had hidden this.

What changes:
- **pl448r.** When a placement decision would hold, the oldest unfinished job of each compute ring is checked against
  its kernel fence and marked done if the fence has signalled, and the decision is made again.
  - The check is `Device::fence_signaled`: no lock, no wait.
  - It goes in ring order, so it costs one query per ring plus one per finished job.
  - A decision that places costs nothing extra.
- **pl448e.** `BC5_0448_PL_NOSHARE` is off by default again: a placement held for 2 s is made anyway on the least-loaded
  ring. That applies in `pl439_ring_for` and, now, in bc5-ring's queue hold, where the held queue's slice is taken and its
  acbs are placed without the hold.
  - `BC5_0448_PL_NOSHARE=1` gives the hold without that bound. That is the A/B for pl448r: if pl448r is the fix, the hold
    never needs the bound.

Pins:

| File | md5 |
|---|---|
| `0008-bc5-bake0448f-c.patch` | `c4c1f13a` |
| `0007-bc5-bake0448f-b.patch` | `17cf64e7` |
| `f4chainF.sh` | `ff17a707` |
| `pins0448fc.inc` | `1486a80d` |

Checks:
- chk2: depth 0 and dups 0 in both builds (lean 17,381 non-blank lines);
- undecl: 0;
- declorder: 0 new;
- the chain stand-in gave unit `b4f00762` and `direct.cpp` `9feb714c`.

Not compiled here.

## Bake 0448f (g): the known-good placement as the default (tag pl448g)

Made by `../mkf7j.py`: unit `b4f00762` -> `5bdea7bc`. The backend is unchanged (`9feb714c`).

Why. Bake (f) hung on the third title (za-SW1-210807, 63.5 s: two compute rings and the GFX ring stuck together), after
(d) had hung on the second. The placement known to run both titles clean is (c)'s pl439 with the 2-s placement (lean
`460fdee2` with `BC5_0448_PL_NOSHARE=0`).

What changes:
- The queue hold and everything that came with it are off unless `BC5_0448_PL_QUEUE=1`:
  - bc5-ring takes whole slices;
  - `acb_ring` places before its refusal test, as in (c);
  - the placement does not read finished jobs from the kernel (pl448r).
- The 2-s placement stays the default (pl448e).
- Unchanged: `BC5_0439_VA_DEFER=4`, the PRT sweep, one completion queue and rd448.
- The faithful queue hold continues as its own experiment behind `BC5_0448_PL_QUEUE=1`.

Pins:

| File | md5 |
|---|---|
| `0008-bc5-bake0448f-c.patch` | `26a2123f` |
| `0007-bc5-bake0448f-b.patch` | `0e7478fb` |
| `f4chainF.sh` | `e48bafb6` |
| `pins0448fc.inc` | `d9996117` |

Checks:
- chk2: depth 0 and dups 0 in both builds (lean 17,388 non-blank lines).
- undecl: 0.
- declorder: 0 new.
- The chain stand-in gave unit `5bdea7bc`.

## Bake 0448f (h): the normal build's fault record no longer freezes on a hung GPU (tag qk448)

Made by `../mkf7k.py`: unit `5bdea7bc` -> `f9a589fc`. Normal build only. The lean code is unchanged (its preprocessed
view differs by blank lines only). The backend is unchanged (`9feb714c`).

Why. Two normal runs of the second title (zs-NW1-213517, zs-NW1-214150) left no fault record. In both, the completion
thread writing it sat in D `kernel_clone` until the kernel's reset failed and gpu-watch crashed the box.

How the freeze happens:
1. fr412 started the hang helper with `posix_spawnp` and `addclosefrom_np(3)`.
2. The vfork child closes its copy of the DRM fd before exec.
3. That close runs `amdgpu_flush`, which waits (killable, unbounded) for the context's scheduler entities to empty. They
   never empty while the GPU is hung.
4. The parent waits for the child's exec, so it never returns.

TODO(verify): the `amdgpu_flush` -> `drm_sched_entity_flush` wait path is read from memory of the kernel source, not
cited at this kernel's version. The wchan readings fit it: `kernel_clone` in the parent, and `drm_sched_entity_flush`
seen at an exit in t2d.

What changes:
- exp 0439's spawner (qk439) starts right after the device opens, in every normal build, not only with `BC5_0439_SH`.
  It is a `/bin/sh` started once with every file above 2 closed, and at that moment no job is queued.
- fr412 hands the helper to the spawner, with a 4-s limit.
- The host's 2-s fence timeout then writes the full record (journal tail with the job table, the timed-out jobs'
  probe, acbs, heads) before the kernel's 10-s reset.

Pins:

| File | md5 |
|---|---|
| `0008-bc5-bake0448f-c.patch` | `940961ae` |
| `0007-bc5-bake0448f-b.patch` | `c5b8c2b7` |
| `f4chainF.sh` | `b91e5b95` |
| `pins0448fc.inc` | `1c63cf0b` |

Checks:
- chk2: depth 0 and dups 0 in both builds.
- undecl: 0.
- declorder: 0 new.
- The chain stand-in gave unit `f9a589fc`.

## Bake 0448f (i): the exit teardown reaches the big jobs (tag ex448d)

Made by `../mkf7l.py`: unit `f9a589fc` -> `38a51576`. The backend is unchanged (`9feb714c`).

Why. In zs-NW1-222759 the runner's SIGTERM came in the middle of a frame of the second title. The frame's last big dcb
(#126170, 30,764 dwords) stood at its wait on a slot label, and the acb that would free that slot was never submitted.
The exit teardown (ex448c) writes the value a standing head waits for, standing in for the OS ending the queues. It
released nothing: "no standing wait found (walk 0)". The job record kept a job's buffer only up to 16,384 dwords, so the
walk had no packets. The title's big dcbs are 17k to 46k dwords.

What changes:
- A job's buffer is now kept up to 131,072 dwords (512 KiB).
- The copy is dropped when the job is done, so only the jobs in flight hold one.
- No switch: the change affects only what the exit teardown and the fault record can read.

Pins:

| File | md5 |
|---|---|
| `0008-bc5-bake0448f-c.patch` | `1b460ef4` |
| `0007-bc5-bake0448f-b.patch` | `15e612e6` |
| `f4chainF.sh` | `40a96843` |
| `pins0448fc.inc` | `ddfbf217` |

Checks:
- chk2: depth 0 and dups 0 in both builds.
- undecl: 0.
- declorder: 0 new.
- The chain stand-in gave unit `38a51576`.

## Bake 0448f (j): a stand-off of ring heads that no job can end is released (tag cy448)

Made by `../mkf7m.py`: unit `38a51576` -> `0af37a7e`. The backend is unchanged (`9feb714c`).

This is a run-time situation handler. The maintainer allowed it on 12-02: a handler for an observed situation is
acceptable; one keyed on a title or program is not.

### The situation (zs-NW1-213517 to zs-NW1-222125)

The second title runs a slot handshake each frame:
- The frame's slot-freeing acb, the head of its compute ring, stands at its first wait on a slot label.
- The frame's last dcb frees that slot at its end. That dcb sits behind the GFX head.
- The GFX head itself waits on a slot that the acb frees later in its own stream.
- The title re-arms the slot from the CPU after each frame's dcb.

If the GPU finishes that dcb before the CPU re-arms the slot, the frame's 0 is lost and the two heads wait on each other.

### Detection

The check runs when bc5-ring idles, at most every 50 ms. All of these must hold:
1. Every ring's oldest unfinished job (kernel fence not signalled) stands at a GPU wait, as found by the job record's
   walk.
2. Each such wait's satisfying pending writers (g_plw) lead to one ring's head: either that head itself or a job behind
   it. The following count as no proof:
   - an early r438 entry;
   - a writer on a ring with no job in flight;
   - a writer in the waiting job itself;
   - writers on two different rings.
3. Following those edges returns to the start, so the heads form a cycle.

### Release

- The handler releases the one wait in the cycle whose writer stands behind another head, because that writer cannot run
  before that head ends.
- Its label gets the value the wait expects, written from the CPU and by a GPU WRITE_DATA on a free compute ring. That is
  ex113's form, the one the exit teardown uses.
- The same (job, label, value) must be seen on 4 ticks spanning at least 150 ms.
- Each (job, label) is released once.
- A cycle of heads that wait on each other directly is left alone.
- `BC5_0448_CYCLE_RELEASE=0` turns it off.
- The normal build prints one line per release.

### Laptop test

The function was compiled alone against stubs, at `-Wall -Wextra -Werror`, in both builds, and run on the t2c7
stand-off (a GFX head waiting on 3c38, written by the ring-0 head; the ring-0 head waiting on 77c8, written by a dcb
behind the GFX head):
- with the cycle, it released the ring-0 head's wait on 0x12004b77c8 exactly once;
- with the behind writer removed, it released nothing.

### Pins

| File | md5 |
|---|---|
| `0008-bc5-bake0448f-c.patch` | `368f4f44` |
| `0007-bc5-bake0448f-b.patch` | `49273d2d` |
| `f4chainF.sh` | `aedc03fa` (`EXTRA_GAINED` adds `BC5_0448_CYCLE_RELEASE`) |
| `pins0448fc.inc` | `169e9460` |

### Checks

- chk2: depth 0 and dups 0 in both builds (lean 17,514 non-blank lines).
- undecl: 0.
- declorder: 0 new.
- The chain stand-in gave unit `0af37a7e`.

## Bake 0448f (k): data-writing releases go to memory by default (tag rm448)

Made by `../mkk448.py` in the backend: `src/policy.cpp` `85aa4072` -> `06922dd8`. The unit is unchanged (`0af37a7e`), and
so is `direct.cpp` (`9feb714c`).

### The situation (t1bcn, the first title, 12-02 23:49)

- The GFX dcb writes a cross-queue label with RELEASE_MEM, dw2 DST_SEL 1 (TC_L2): +3881 writes 0x400202d80 = 1.
- The ring 1 head, an acb, stands at its WAIT_REG_MEM64 on that label (+147, dw1 cache-policy bits 25-26 = 2). It never
  sees the value.
- The acb writes 0x400202dc0 later in its stream (+478), and the dcb waits on that write (+12964). Both heads stand.
- A gfx queue reset succeeds and the same job times out again with the same sequence numbers, so the wait is on memory
  state, not on a CP event.
- The labels lie in the GpuOnionMemory view, mapped with the default MTYPE: the guest memory type never reaches the GPU
  mapping (F579).
- TODO(verify): what cache policy 2 means for gfx10 WAIT_REG_MEM64, and how GL2 serves it per MTYPE (AMD PM4 header).

### The run that decided it

za-NW1-000527, the first title on normal `c1cb982d` with `BC5_0439_REL_DST_MEM=1`, on a clean boot:
- ran to 200 s with exit 0 and no GPU line; the last fps line was at 199.6 s with 59 flips/s;
- it was the first clean first-title run on the ten-ring path;
- the rewrite count passed 4,194,305 releases.

On 11-26 the same word had been tried only against the third title's soft-CP timeouts (exp 0439), a different symptom,
with no effect.

### What changes

- `BC5_0439_REL_DST_MEM` is on unless "0" (std::getenv: lean too). Every RELEASE_MEM with DATA_SEL ≠ 0 and DST_SEL 1
  (TC_L2) gets DST_SEL 0 (memory). A release with no data is left as it is.
- `BC5_0439_REL_DST_MEM=0` gives the console's TC_L2 back: the A/B word.
- The rewritten total is printed once at exit (`exp 0448 (tag rm448): N ... in all`). The power-of-two lines stay, for
  a run that ends without exit handlers.
- This is a host difference the BC-250 needs, beside the CS_DONE rewrite in the same loop. The faithful follow-up is
  F579: the guest memory type carried to the GPU mapping.

### Pins

| File | md5 |
|---|---|
| `be-changed/src/policy.cpp` | `06922dd8` |
| `f4chainF.sh` | `2cfb8df6` (BC: `src/policy.cpp=85aa4072=06922dd8`) |
| `pins0448fc.inc` | `c1893a2c` (BE_CHANGED adds `src/policy.cpp=85aa4072=06922dd8`) |
| `0007` and `0008` patches | unchanged (`49273d2d`, `368f4f44`) |

### Checks

- The changed lines were compiled alone against a stub with `-Wall -Wextra -Werror` and run on the t1bcn release
  (`c0064900 00200504 40010000 00202d80 4 1`):
  - default: dw2 `40010000` -> `40000000`, and the exit total printed;
  - `=0`: dw2 unchanged and no line;
  - a release with no data (dw2 `00010000`): unchanged in both.
- The archive is shared by normal and lean, so the start line and the count lines print in lean too. This is the same
  class as the existing uc439 lines, listed for the backend's lean form (`BC5_0448_BE_PROBES`).

Not compiled here as a whole: B1 builds it, and the chain must build the backend again.
