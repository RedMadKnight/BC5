# Bake 2 candidate: kit and test plan (exp 0442, 2026-11-24)

Laptop only so far. Every box step waits for the top session's GO. The slot is a private build plus tests: nothing
shared is swapped. The candidate is in `../BAKE2.md`: 0003 `6316b7ff` over the shared tree `8a9ed0cf`, tree diff
`748f15c2`, backend from branch exp/0442.

## The kit

`mkkit2.sh <commit> <empty dir>` builds the kit on the laptop from one commit and writes a MANIFEST. On the GO, copy it
to `~/bc5-work/exp0442/bake2kit`. Every box script checks the MANIFEST first.

| script | what it does | writes |
|---|---|---|
| `build2.sh` (`ARM=null` / `ARM=cand`) | A private build by build0438.py, the method the earlier bakes' private builds used. The unit lists are checked against `ninja -t deps` of the shared builds. The method check: the export's backend units compiled here must equal the shared archive's members byte for byte. Word check: null gains and loses nothing; cand gains only GAINED_OK words and loses none; lean has no title fps. | `~/bc5-work/exp0442/b2/<arm>/` only |
| `test2.sh` | The real Catch2 suite, from the commit's whole backend: clang, Release, amdgpu ON, tests ON, FetchContent disconnected, so it needs a system Catch2 3. Then exp 0439's det tests on the candidate's headers: dsp, pc, cw, b2w, fp, fa, dm. Each must PASS and each plant must FAIL. | `~/bc5-work/exp0442/b2/test/` only |
| `dry2.sh` | swap2.sh on copies of the tree and the export: 0003 and the backend files go in, the tree diff becomes `748f15c2`, and undo2.sh puts it back. | `~/bc5-work/exp0442/dry-b2/` |
| `swap2.sh` / `undo2.sh` | The shared swap and its undo, in swap0442.sh's shape (lock, copies, md5 at every step, words against build2.sh's cand build). Not for this slot: a deployment only, by decision. | shared tree, export, builds |

None of them takes the lock, runs an emulator or touches the GPU, except swap2.sh and undo2.sh, which take the lock.

**Laptop checks done:**
- `bash -n` on every script.
- `mkkit2.sh` run end to end from the pushed commit, with the MANIFEST written.
- The swap's own commands (`git apply 0003`, `git add` the four new headers, `git diff base`) on a fresh 8a9ed0cf tree:
  `748f15c2`, 5 exp 0372 lines, pad_audio_route header present.

## Order of the slot

Times are estimates from bake 1's slots (nice 19, idle I/O).

| # | step | min |
|---|---|---|
| 0 | Check BOX-LOCK empty, no `b439*` / `q442*` unit, no emulator, `dmesg` baseline (G0 of the boot). Put the kit in place and check the MANIFEST. | 3 |
| 1 | `ARM=null bash build2.sh` | 15 |
| 2 | `ARM=cand bash build2.sh` (the first real compile of direct.cpp with libdrm and of the 0439 units over today's tree) | 15 |
| 3 | `bash test2.sh` | 10 |
| 4 | `bash dry2.sh` | 3 |
| 5 | The first title function, candidate (below), with the lock | 15 |
| 6 | The first title lean A/B, R74 (below), with the lock | 45 |
| 7 | the third title, candidate normal and lean, 5 min each, picture shots private | 15 |

Total: about 2 h. Steps 0-4 are CPU only and can run outside a GPU slot. A kernel GPU line at any point means: stop,
copy the records, tell the top session, and run nothing more on that boot.

## 5. The first title function (candidate builds, RT on, through the title script dry-run to the emulator's exec, R66)

| run | binary | env | look for |
|---|---|---|---|
| f-n | cand normal | none | 120 s to free play. The journal is read for each new row: ae439, which equeues first-title registers and with which idents (the first finding the end-of-pipe change needs); dc439, whether it flips DCC surfaces (`decompress` lines, FAILED lines = 0); mw439, GTT and RssAnon at 60 / 120 s against the shared normal's last check; g442, the s432 cumulative line's `grown beside` / `unmap + remap` counts; ft442, the window title set once with no fps |
| f-l | cand lean | none | 120 s; flips/s from MangoHud; no FAILED line |
| f-0 | cand normal | every new word `=0` (SLOT_KEEP, GC_FAST, IB_CHAIN, IB_CHAIN_FLAT, AGC_EOP_IDENT, DMA_SYNC_MEC, DMA_SYNC_LABEL, PREFIX_CHAINS, CHAIN_WRITERS, AT9_DMC, EAGER_GPU_WRITE, DCC_PRESENT) | 30 s: each off-word is read (its start-up line says 0), and the title runs as on the shared build |
| f-t | cand normal | `KYTY_BC5_0442_TITLE_FPS=1` | 30 s: the rate is back in the title once a second |

Pass: no crash, no fault record, no GPU kernel line, picture right in the shots. f-n's GTT must stay within the shared
build's run plus the 512 MiB cap of slot keep. Anything above that is EAGER_GPU_WRITE's import and is reported with its
size.

## 6. The first title lean A/B (R74: one build method for the arms compared, a null arm, a discarded warm-up)

- **Arms:**
  - C, the shared lean `1e47486a`;
  - N, the null lean (build2.sh, same method as B);
  - B, the candidate lean;
  - Z, the candidate lean with g442 off (`BC5_DIRECT_0442_SLOT_KEEP=0`): the slot fix's own cost.
- **Runs:** ab442c.sh, the harness of slot0442g.sh step 6 (`AB_ARMS`, `AB_ARM_<X>="<bin>|<md5>|<env>"`, it takes the
  lock, checks the boot and stops at a kernel line). One discarded warm-up, then 4 rotating rounds of N B Z C, 3 min
  15 s each: 17 runs, about 55 min. If that does not fit, 3 rounds (about 42 min).
- **Read out:**
  - mean flips/s, p99, and frames over 50 ms from G, from MangoHud;
  - GTT and RssAnon at the end;
  - B against N is the candidate's cost. C against N says what the method itself costs, as in F907.
- **Verdict:** a cost is named only if every pair shows it beyond the spread of N's runs. A cost found on the render
  thread gets perf stat per thread, as in slot0442g.sh.

## The second title

Its package is on the NAS only: it was taken off the NVMe at 03:35 on 11-24 (F919). Nothing in this slot needs it.

The one test that touches the 23:57 hang is the second title on the candidate lean: 10 repeats of exp 0442t's scene probe
(f1l), counting the s432 line's beside and unmap regrows. That needs the 101.8 GB package copied back from the NAS and
md5-checked, which is a decision for the top session, and about 70 min of box time after the copy. Until then, g442 is
checked only by its unit test and the first title's regrows.
