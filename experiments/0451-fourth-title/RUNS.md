# 0451 — run series of the AnyPS5 ports (2026-12-05, box time 01:44 to 03:57)

All runs: the fourth title from its package, `t4run.sh` of experiment 0448 as a `systemd-run --user` unit, normal
build unless said, kernel log clean before and after every run (GPU lines 0 -> 0), no pad input except run Q.
"Stall" = the title stops flipping before its first screen (the window stays black; the CONTINUE ✕ screen of the
passing runs never comes) and its own watchdog writes to address 0 at 37-39 s (exit 65). "Pass" = it runs to the
time limit (rc 124) and shows the first screen. Logs: `~/bc5-work/exp0451/<run>.log.zst` on the box; screenshots stay
on the box (`~/bc5-data/priv/t4/`).

Builds (all on the kitS9 base with t4d's five scripts; "p" = `mkr451p.py` applied, "n" = `noop451.py`, the file
compiled unchanged as a unit of its own):

| build | libPad | libSysmodule | audio | libAudio | network | libNet | libs | libKernel | normal | lean |
|---|---|---|---|---|---|---|---|---|---|---|
| t4d | - | - | - | - | - | - | - | - | `79502cfe` | `b4cd7e00` |
| t4e | p | p | p | p | p | p | p | p | `4fbb8943` | `7f8485db` |
| t4f | p | p | p | p | p | p (no ne451) | p | p | `833c17ce` | `9bca403f` |
| t4g | t4f + ao451 catcher | | | | | | | | `f2f6e05f` | `b802fdc2` |
| t4h | n | n | n | n | n | n | n | n | `71658e31` | `a46df0f9` |
| t4i | n | n | n | n | n | n | n | p | `730ef014` | `4264a9f1` |
| t4j | p | p | p | p | n | n | n | p | `399fb367` | `09a734cb` |
| t4k | t4g + sm451 catcher | | | | | | | | `d05d3432` | `b8e89362` |
| t4l | p | p | n | n | n | n | n | n | `e4883876` | `344d5439` |
| t4m | n | p | - | - | - | - | - | - | `334c87d3` | `25f8214d` |
| t4n | p | n | - | - | - | - | - | - | `ae6041c2` | `2755b378` |
| t4o | t4n + pd451 catcher | | | | | | | | `d83d2253` | `531f8e3e` |
| t4p | p | p | p | p | p | p | p | p | `e6536b49` | `bfeb65dc` |
| t4q | t4p with sm451's "not loaded" = 0x805A1001 | | | | | | | | `a0c4fdf0` | `ac7e4f03` |

t4p is `mkr451p.py` at commit ad227169; t4q is the committed one (all seven ports, the three catchers, sm451 answering
0x805A1001 per AnyPS5 ce5a2136a8, found by the related-projects survey).

| run | build | words | result |
|---|---|---|---|
| l | t4e | - | stall (38 s; flips stop at 119) |
| m | t4e | all seven `=0` | pass (100 s, 2,578 flips) |
| n, o, p, q | t4e | KERNEL / SYSMOD / PAD / NET `=0` | stall, stall, stall, stall |
| r | t4e | NPEA `=0` | pass (100 s) |
| s, t | t4f | - (normal, lean) | stall, stall |
| u, v | t4d | - | pass, pass (80 s) |
| w, x | t4f | AUDIOOUT `=0` | pass, pass (60 s) |
| y, z | t4f | CONTENT `=0` | stall, stall |
| A | t4g | - | stall; the catcher shows sceAudioOutSetMixLevelPadSpk is never called |
| B, C | t4g | all six `=0` | stall, pass |
| D, E | t4g | KERNEL, SYSMOD `=0` | stall, stall |
| F, G | t4g | PAD, NET, CONTENT, AUDIOOUT `=0` | stall, stall |
| H, I | t4h | - | pass, pass |
| J, K | t4i | - | pass, pass |
| L, M | t4j | - | pass, stall |
| N | t4k | - | did not start (0 s, rc 1); not counted |
| O | t4k | - | stall; Sysmodule calls listed (below) |
| Q | t4k | ✕ pressed from 22 s (`cross451.cmd`) | stall (37 s; black at 30 s) |
| R, S, T | t4l | - | pass, stall, stall |
| U, V, W | t4m | - | pass, stall, pass; V's and U's Sysmodule calls are identical |
| X, Y, Z, a2 | t4d | - | pass, pass, pass, pass (50 s) |
| b2, c2, d2 | t4n | - | stall, stall, stall |
| e2, f2 | t4o | - | pass, pass |
| g2 | t4n | `BC5_0448_FC_CATCH=1` | pass |
| h2, i2 | t4p | - (normal, lean) | stall, stall |
| j2, k2, l2 | t4q | - | stall, stall, stall; IsLoaded now answers 0x805A1001 and the title takes another path (its second check of 0xb4 reads loaded) |

**Totals.** t4d (no ports): 10 of 10 pass with runs j and k of the README. Builds whose libPad carries pd451 without
its catcher: 7 pass, 28 stall, whatever the words say. t4h and t4i (the same files recompiled, or only libKernel
patched): 4 of 4 pass. t4m (only libSysmodule): 1 stall in 3.

**Reading.**
- The stall does not follow any word. With every word `=0` it still came (run B). The single-word runs that
  passed (r, w, x) were luck, and the first reading of run r (ne451 the cause) was wrong.
- It follows the code: libPad's patch alone stalls 3 of 3 (t4n). The same patch plus a catcher printing its first
  16 calls passes 2 of 2 (t4o), and so does t4n with exp 0448's flip-wait catcher on (g2).
- What the title gets from scePadIsRemoteController is what AnyPS5 gives: handle 1, a byte pointer, answer 0,
  false written (run e2: 16 calls in the first seconds).
- The difference from t4d is speed. Without the port, every call goes through the loader's stub, which looks the
  NID up again under a lock and logs. With the port, the call returns at once.
- So a timing race in the title's start is exposed: it is hidden by any slowdown on that path and shows with the
  fast answer. The Sysmodule-only build stalling once (V) fits the same race.
- Not found yet: what the title waits for when it stalls. In the failing runs the flip-marker writes stop after
  12 per buffer and the game thread stops submitting. The held-wait catcher hides the stall.

## The cause (box time 03:57 to 05:30)

Runs m2 to c3 looked for what the title waits for; d3 on test the cause and the fix. Same rules as above; runs from
d3 on through `series451.sh`. Lean runs keep only their `play.out` (`<run>.play.out.zst`); the lean build has no
flip-count line, so a lean pass is rc 124 (the time limit) with no watchdog exit.

| build | what | normal | lean |
|---|---|---|---|
| t4r | t4q + the label catcher lw451 (`mkr451f.py`; three versions, the last with the piece detail and the once-a-second watch) | `660ecd3a` | `6a882b2e` |
| t4s | t4r + ce451 (`mkr451g.py`, second form) | `982bdd63` | `0cef408b` |

| run | build | words | result |
|---|---|---|---|
| m2, n2, o2, p2, q2 | t4q | gdb snapshot at 26 and 33 s (`snap451.sh`) | stall, pass, stall, pass, pass (106 / 972 / 100 / 943 / 962 flips; the stalled two show no watchdog write while gdb holds the process) |
| r2 | t4q | per-thread /proc samples (`psnap451.sh`) | pass |
| s2 | t4q | /proc samples | stall; kyty-gpu, bc5-chainwd and kyty-present idle, the render thread on a CPU |
| t2, u2, w2 | t4q | register sampler on the render thread at 30 s (`rsnap451.sh`) | stall, stall, stall: MWAITX loop at the title's 0x900255e8d, waiting for [0x1055c00000] >= 0xcd / 0xc7 / 0xc7 |
| v2 | t4q | register sampler | pass: the same loop, the target rising 0x93d to 0x979 |
| x2, y2, z2 | t4q | `BC5_0448_SUBMIT_GATE=0` | stall, stall, stall: not the gate |
| a3 | t4r | `BC5_0451_LW=1055c00000`, sampler | stall: waits for 0xd1; the last submission (bc5-chainwd) carried 0xcf and 0xd1 |
| b3 | t4r | LW | stall: the counter stays 0xdb, the last submission carried 0xdb and 0xdd, no job in flight |
| c3 | t4r | LW | stall: 0xd7 stays; the last submission is two dcbs in one 3,092-dword IB with 0xd7 and 0xd9 |
| d3, e3, f3 | t4r | LW, `BC5_DIRECT_CHAIN=1` | pass, pass, pass (3,239 / 3,204 / 2,490 flips in 45 s) |
| g3, h3, i3, j3 | t4s (first form) | LW | stop at the first flip, 4 of 4 (the counter at 0x1; the next buffers only replayed on the CPU); g3's and h3's logs were overwritten by the next two runs |
| k3, l3 | t4s | LW | pass, pass (2,691 / 2,840 flips) |
| m3, n3, o3, p3 | t4s | - | pass x4 (2,146 / 2,645 / 3,087 / 2,914 flips) |
| q3, r3, s3 | t4s lean | - | pass x3 (rc 124 at 45 s, GPU lines 0 -> 0; s3's screenshot at 30 s shows the CONTINUE ✕ screen) |
| t3, u3, v3 | t4s | `BC5_0451_CHAIN_END=0` | pass, stall, stall (1,067 / 94 / 92 flips) |

**Reading.**
- In every merged pair the second dcb's count never landed. Before the stall, later counts overwrote the gap. The
  stall comes when the render thread waits for exactly that count.
- Merged pairs come from ADR 0010's hold: two submit calls within 2 ms go as one IB. Each of these dcbs chains to
  its frame pieces at its top level, and the CP never comes back from a chain to what follows it in the IB.
- `BC5_DIRECT_CHAIN=1` and ce451 each remove the stall; ce451 with its word off brings it back.
- No GPU kernel line in any run. The register sampler and the catchers did not hide the stall (a3 to c3); a gdb
  attach hid it in 3 of 5.

## t4t: ce451 with the survey ports (box time 05:40 to 05:51)

t4t = t4s's scripts without the catcher lw451, plus `mkr451s.py` (six ports, one word each: `BC5_0451_SV_UMTX`,
`_NPEA`, `_NPCOMMERCE`, `_SDKVER`, `_WORKAROUND`, `_TOOLRANGE`). Normal `b6787621`, lean `4e33a8ec`.

| run | build | words | result |
|---|---|---|---|
| w3, x3, y3 | t4t | - | pass x3 (2,316 / 2,839 / 2,705 flips in 45 s) |
| z3, a4 | t4t lean | - | pass x2 (rc 124 at 45 s, GPU lines 0 -> 0) |

**Reading.** Every word prints once at start. `_umtx_op` is not called in the first 45 s (no um451 call line), and
neither are the NpCommerce and NpEntitlementAccess entries (the loader listed them as imports only, never as called
stubs). The three kernel entries log only to the emulator's own log. So these runs show the ports do no harm up to
the first screen; they do not exercise them. d/t4s removed after this series (t4t with the six words `=0` is t4s
without the catcher).

## Top acceptance u1: t4t on the other three titles (box time 05:52 to 06:40, run by the top session)

The top session ran t4t (normal `b6787621`, lean `4e33a8ec`) on the first three titles in its own slot, with the
runners of exp 0439 (`za114.sh`, `zs114n.sh`). Ten-ring module, kernel log clean before and after every run.

| run | title | build | result |
|---|---|---|---|
| za-SW1-055225, za-SW1-055614, za-SW1-060003 | first | lean | pass x3 (51.4 / 58.1 / 56.5 flips/s) |
| za-NW1-060358 | first | normal | pass |
| zs-NW1-060808, zs-NW1-061239, zs-NW1-061716 | second | normal | pass x3 (keys at 70 s, the same save, md5 `91bb80e5`) |
| zs-SW1-062147, zs-SW1-062619 | second | lean | pass x2 |
| za-NW1-063052 | third | normal | pass |
| za-SW1-063420 | third | lean | pass (28.6 flips/s) |

**Totals.** 11 of 11 clean: no GPU kernel line, every run presented to its end. Run dirs under
`exp0439/runs/` (za) and `exp0439/zs114/runs/` (zs); the top's raw summaries in `exp0448/raw-f4b/bu1*.out`.

**Reading.** ce451 printed no line in any normal play log of the three titles. It never fired there, so it is
inert for them. Their buffers never chain at the top level ahead of a second submit within the hold.

## Past CONTINUE: ✕ scripted (box time 07:05 to 08:40, boot a9340087, then cfd18e12)

Base: kit u1 (the shared build since 06:54:12). Every run is normal, with the pad script `cont451.cmd` (`KYTY_BC5_INPUT_CMD`:
wait 35 s, then ✕ every 4 s, 60 times) and `t4run451.sh` (screenshots at 30-240 s, sent to the maintainer, not in git).

| run | build | words | result |
|---|---|---|---|
| b4 | priv451u1 | - | CONTINUE at 40 s; ✕ takes it to the loading screen (50 s); flips stop at 49.6 s, frozen frame at 90 s; the title's own watchdog (a write to address 0 from its thread 18) ends it, exit 65 at about 95 s. Flip calls 4,013: 3,878 refused by VideoOut with FLIP_QUEUE_FULL, 135 presented |
| c4 | priv451u1 | thread samples at 45-75 s | the same; flips until about 85 s, exit 65 at about 121 s; bc5-cq0 about 85 % of a CPU |
| d4 | priv451u1 | stallsnap (gdb attach at the stall) | gfx ring timeout at 07:42:22 (about 75 s, before the attach), the second reset failed, gpu-watch rebooted the box at 07:42:33; no devcoredump, no fault record. New boot cfd18e12. Not repeated: the gdb attach is not used again |
| e4 | priv451u1 | `BC5_0448_FC_CATCH=1 BC5_0448_PF=1` | exit 65, last flips 61.4 s. 26 lines "userptr (ro) ... failed: -1" in the PRT range just before the stall (not in b4, c4). Final fc448: buffer 0 label 1, pending 2, posts 0, marker writes 2,549, clears 2,548; buffer 1 label 0, pending 3, marker writes 2,533, clears 2,547; open requests 5, front buffer 1 |
| f4 | t4u (+ mkr451j) | `BC5_0451_HEADS`, `BC5_0448_PF=1` | exit 65; at the last held wait no job was in flight |
| g4 | t4v (+ mkr451j, mkvo451) | `BC5_0451_HEADS`, `BC5_0451_FQ_DUMP=1`, `BC5_0448_FC_CATCH=1` | exit 65, last flips 63.6 s; every fq451 dump: VideoOut's queue empty (0 requests, 0 CPU requests, 0 cancelled) |

Kernel GPU lines on boot cfd18e12 after e4, f4 and g4: 0 -> 0. Logs as `<run>.log.zst` in `~/bc5-work/exp0451`.

**The cause (F-row to be named after the fix run).**
- The game thread stands for ever in fw448's flip-label wait on buffer 0. Its label reads 1: the marker has executed
  and the flip was never posted.
- VideoOut has nothing queued, and no GPU job is in flight. The stall is in BC5's EOP-flip bookkeeping.
- In this title the marker scan (ef_scan) matches none of the EOP requests: one held wait showed 725 open requests,
  one every 0.8 ms. So ec451's counters are the only match. ec451 completes the front request only while its buffer's
  marker writes exceed its clears + posted + due.
- Buffer 1's counters drifted: 14 of its flips were posted with no marker write counted (clears 2,547 against
  writes 2,533). Its front request can never be claimed, and every request behind it waits, buffer 0's among them.
- The 1-s fallback (ef_timeouts) runs only at the end of a submit, which the waiting thread never reaches.

**Fix el451** (`mkr451k.py`, word `BC5_0451_EF_LABEL`, on unless "0", normal and lean):
- In the flip-label wait on buffer X, a set label with no queued post and no due request of X proves an executed
  marker.
- One gfx stream runs in order. So the requests from the front up to X's first open one are completed in call order.
- X's marker count is corrected by what it lacks.
- No time bound.

### The fix runs (build t4w = u1 + mkr451j + mkr451k + mkvo451: normal `f9fa6840`, lean `5155fa50`; boot cfd18e12)

| run | word | result |
|---|---|---|
| h4 | `BC5_0451_EF_LABEL=1` (+ HEADS, FQ_DUMP, FC_CATCH) | to the 240-s limit: past the loading screen into the first-start screens (navigation settings at 90 s, legal notices at 210 s); flip calls 34,803, presented 2,768; el451 did not fire |
| i4 | `=1` (+ FC_CATCH) | to the limit; el451 fired 19 times; flip calls 20,403, presented 1,254 |
| j4 | `=0` (+ FC_CATCH) | the stall: exit 65, flip calls 4,818, presented 168 |
| k4 | `=1` (+ FC_CATCH) | to the limit; el451 fired 19 times; flip calls 19,127, presented 1,109 |

GPU kernel lines 0 -> 0 throughout. **Reading.** With the word on, 3 of 3 runs passed the loading screen. With it off,
the stall came back, as in b4-g4 (6 of 6 then). el451 is the fix. Open: about 92 % of the flips are still refused by
VideoOut with FLIP_QUEUE_FULL and dropped, and the title presents about 5-11 frames a second on these screens.

### libNet (ea451) and the maintainer's test shortcut (box time 08:40 to 09:06)

Build t4x = u1 + mkr451k (el451) + mkr451n (ea451): normal `2ab4efaf`, lean `e642f6c3`. Boot cfd18e12.

| run | build | result |
|---|---|---|
| l4 | t4x normal (+ FC_CATCH) | to the 240-s limit; ea451: "0 add-on entitlements" (no `addcont` directory beside /app0's mount); el451 fired 19 times; flip calls 18,437 |
| m4 | t4x lean | to the 240-s limit; the first-start screens (subtitles at 210 s); the overlay shows 0.1 fps at that moment |

GPU kernel lines 0 -> 0. The maintainer's order of 2026-12-05: a test shortcut for the fourth title on the normal or the
lean build. One desktop shortcut, *Czwarty tytuł (test: poprawka 0451)*, runs `t4play451.sh`. It asks normal or lean
and starts the package from the NAS through play-title.sh with the t4x binary pinned by md5 (copies in
`~/bc5-work/exp0451/play/`). It holds BOX-LOCK while he plays. The two BC5 shortcuts are unchanged. Dry run of both
modes: ok.

### Flips dropped on a full queue: fr451 (box time 09:10 to 09:52)

The maintainer saw the intro video shake. The top recalled the second title's shake under bake 0448c's flip deferral
(TITLE-FREE-INVENTORY.md K1; F939-F941; BAKE-0448F.md: "FLIP_DEFER made the second title shake"). On the ten-ring
module that deferral is back as a default for every title: bake 0448f's tr448f sets `BC5_DIRECT_FLIP_DEFER=1` with
`BC5_0439_EOP_FLIP=1`. The deferred post ignored VideoOut's refusal. About 92 % of the fourth title's flips were
refused with FLIP_QUEUE_FULL and dropped, while their labels were cleared.

| run | build | words | result |
|---|---|---|---|
| n4 | t4y = u1 + el451 + ea451 + fr451 v1 (`mkr451q.py`, `mkvo451b.py`): normal `b5bf968b`, lean `6dd338fe` | `BC5_0451_FLIP_ROOM=1` | exit 65 at about 37 s: each refused flip waited about 33 ms on the completion thread, the title's jobs stood, its watchdog ended it. v1 discarded |
| o4 | t4y | `=0` | to the limit, flips dropped as before (23,883 of 25,683 calls refused) |
| p4 | t4z = u1 + el451 + ea451 + fr451 v2 (`mkr451r.py`, `mkvo451b.py`): normal `9015f0f6`, lean `7c73a171` | `FLIP_ROOM=1`, `FLIP_SHOWN=0` | to the limit: 0 of 6,494 flips refused, every one presented, a steady 30 flips/s (longest gap 34 ms); intro at 44 s, legal notices at 210 s |
| q4 | t4z | `FLIP_ROOM=1`, `FLIP_SHOWN=1` | gfx ring timeout at 09:43:55 (thread bc5-chainwd), the second reset failed, gpu-watch rebooted the box at 09:44:05; fault record `faults/20261205-094401`. New boot 2928a99e. fs451 stays off |
| r4 | t4z lean | - | to the limit; legal notices at 210 s, the overlay 30.0 fps |

**fr451 v2.** bc5-flipdone submits the deferred flips in order, with the fm448 mark taken on the completion thread,
and waits for room while the queue is full. The title is held back through its flip labels, as on the PS5. Nothing
is dropped. **Open:** whether the intro still shakes is the maintainer's to judge; his test shortcut runs t4z since
09:55. q4's hang with the label cleared at show is not analysed.

**After the top's word (2026-12-05 10:10):** fs451 and its word `BC5_0451_FLIP_SHOWN` are out of `mkr451r.py` (a word
that hangs the GPU does not ship, even off). q4's hang is F955 in `docs/HANDOFF.md`, record `faults/20261205-094401`.
The shortcut's t4z binaries still carry fs451 off by default. The kit's build will not carry it.

**His lean start at 10:39:34 failed at once (the top's report).** `~/bc5-data/mnt/pkg-play` was a dead FUSE mount.
Run r4 (unit t4-0451-r4, 09:45:53-09:49:56) left it: the unit's end killed bc5-mount without an unmount, and
series451.sh unmounted only before a run. play-title.sh's `mountpoint -q` cannot stat such an endpoint. The lean
shell was already stopped, so the error dialog never showed. The top unmounted it at 10:43. Fixes, neither tried live:
- `series451.sh` unmounts after every run.
- `t4play451.sh` unmounts, from /proc/mounts, a package mount that has no bc5-mount process or does not read within
  5 s.
- In lean, `t4play451.sh` starts the desktop shell again before any message.
- It keeps the lean log (`BC5_LOGS=1`).
- Dry run ok. play-title.sh is unchanged.

### His run past the menu: the flip backlog (box time 11:12 to 11:18)

The maintainer's run on the shortcut: normal t4z `9015f0f6`, unit bc5-0451-play-111246, 11:12:46-11:18:47. He passed
the menu. The loading screen presented a steady 30 fps. The title's watchdog ended it at about 357 s: exit 65, a write
to 0 in thread 18. Log kept as `~/bc5-work/exp0451/his-111246.log.zst`.

What the log shows:
- No new stubbed import was called.
- ea451 answered 0 add-ons.
- VideoOut took every flip: 10,105 calls, 0 refused, 10,101 presented, about 28 a second.
- The deferred posts piled up behind bc5-flipdone. The fw448 lines count them at power-of-two waits: 96, 224, 543,
  1,172, 1,458, 1,506, 1,734, then 7,357 posts queued for buffer 1 (7,539 flips pending). By the end the title
  had asked for about 17,600 flips, about 49 a second. A flip was shown minutes after the title asked for it.

**Reading (cause).** bc5-flipdone wrote 0 to a buffer's flip label at every copy of that buffer, even with newer flips
of the same buffer still queued. The label the title waits on before it draws into the buffer again was cleared by
the copy of a flip queued long before. So the title was never held to the display rate, and the queue grew without
bound. Before fr451 v2 VideoOut refused the extra flips and they were dropped, so no backlog grew. The loading
thread's own check is not read out of the title (no disassembly). That a check of flip progress, minutes behind,
fired the watchdog is the reading, not a proof. The fix's run tests it.

**Fix fl451** (`mkr451s.py`, word `BC5_0451_FLIP_LAST`, lean too, on unless "0"): the copy clears the label only when
no other post of the buffer is queued. A queued post goes on without the title (post_on(0), then bc5-flipdone), so a
title waiting on the label cannot wait on itself. The clear counter still counts every copy, so fs448 and el451 are
unchanged. Build u3 = u1 + el451 + ea451 + fr451 v2 (without fs451) + fl451. Kit u2 waits for u3's runs: fr451 v2
alone lets any title that flips faster than the display rate build the same backlog.

### fl451 on build u3 (box time 11:33 to 11:35): the watchdog sooner, series stopped

Build u3 = u1 + el451 + ea451 + fr451 v2 (no fs451) + fl451 (`mkr451s.py`): normal `9d9e2de3`, lean `f12b1a32`.
Boot as before, GPU kernel lines 0 -> 0. Disk 81 GB free.

| run | build | words | result |
|---|---|---|---|
| s4 | u3 normal, 480 s, cont451.cmd (✕ from 35 s) | none set (all on) | exit 65 at 11:35:07, about 81 s after the start: the title's watchdog, a write to 0 in thread 18 (rip W1, the same place as his run); flip calls 1,418, every one presented; screenshots `~/bc5-data/priv/t4/113345` |

One failure ends the title's series: the lean run was not made.

What the log shows:
- Near the start the title asked for about 348 EOP flips while only 3 flip markers per buffer had run. The second
  fw448 line reads "348 flips pending, 0 posts queued". Those requests completed by the 1-s fallback, not by a marker,
  and then went to bc5-flipdone as 348 queued posts.
- fl451 then held each buffer's label set while that backlog drained at 30 a second (fl451 lines: 348, 341, 285,
  221, 93 posts queued). The fourth title's watchdog fired before it drained a second time (1,024 kept labels,
  343 posts queued).
- No "flip-label wait held 1 s" line: the title did not wait on the label through fw448 for long.

**Reading.** fl451 does not fix the backlog; it makes the title wait on it. The backlog comes from flip requests that
outnumber the flips the display can show: a burst of about 348 at the start, and about 49 a second against 28
presented in his run. Each backlog came with the watchdog: at 357 s in his run (minutes of lag), at about 81 s here
(labels held). The reading is that the title's thread 18 checks how far the flips lag behind its requests (rbx and
r14 hold a time counter at the fault). That it checks the flips is not shown. What the title waits for on the PS5
when it asks for more flips than the queue holds is not known from a public source (TODO(verify)). fl451 is not
used: the kit u3 made from it (`bake0451u3-kit`) must not be swapped.

### The flip gate fg451 with the no-marker catcher nm451 (box time 11:44 to 11:53)

Build u4 = u1 + el451 + ea451 + fr451 v2 (no fs451) + fg451/nm451 (`mkr451t.py`), without fl451: normal `a9b07f16`,
lean `1bf925c8`. The gate's depth of 16 is VideoOut's own queue (KytyPlus `videoOut.cpp:61`,
`VIDEO_OUT_FLIP_QUEUE_CAPACITY`, f266548). TODO(verify): that 16 is the PS5's depth, and that the console holds the
call (it may refuse with FLIP_QUEUE_FULL instead).

| run | build | words | result |
|---|---|---|---|
| u4a | u4 normal, 480 s, cont451.cmd | `BC5_0451_NM_CATCH=1` | to the 480-s limit, no watchdog; flip calls 13,946, every one presented (flipArg 0x3675 = presented); screenshots `~/bc5-data/priv/t4/114455` |

GPU kernel lines 0 -> 0.

What the log shows:
- **Queue depth.** The fw448 lines read 2, 7, 8, 8, 8, 9 flips pending per buffer, with 0, 5, 6, 6, 6, 8 posts queued.
  It stays bounded at the gate's 16 in all.
- **Flips per second.** About 29 over the run: 13,946 in 480 s. The overlay shows 30.0 fps.
- **The gate.** The first wait was 119 ms, the start burst. Then 8,192 waits by the end, most about 32-33 ms, which is
  one display interval.
- **nm451.** Only one flip went to the 1-s fallback (no marker), at 1.9 s: buffer 1, label value 0 at the call.
- **The first 64 calls.** At nearly every call the label read 0 (twice 0x1).

**Reading.** The gate holds the title to the display rate, and no watchdog fired in 480 s. The top's suspicion holds
in part: at the call the title's label is already 0, so the label does not hold it back. The 348-flip burst of run s4
does not come here: the gate held it at 16. Not tested: the loading after the menu, where his run failed. The ✕ script
ended at the legal notices with "Copyright" selected, not "Next" (screenshots at 300 and 470 s), so this run never
reached the menu.

### His test shortcut on u4; the route past the legal notices (box time 11:53 to 11:56)

- The top's order: `t4play451.sh` re-pinned to u4 (normal `a9b07f16`, lean `1bf925c8`; copies in
  `~/bc5-work/exp0451/play/`). Dry run of both modes ok.
- `route451.cmd`: ✕ every 4 s from 35 s to 199 s. At the legal notices (about 211 s): down, down, ✕ on "Next". Then
  ✕ every 4 s to about 400 s.
- Run u4b (u4 normal, 480 s, route451.cmd, `BC5_0451_NM_CATCH=1`, a screenshot every 15 s) was stopped by the top
  at 11:55:48, 57 s in, so the maintainer could play the shortcut. It is not a result. Up to then: 30 flips/s, the
  gate's waits about 33 ms, three flips with no marker (labels 0 at the call), no watchdog. The route stays untested.
- Kit u4 (`kit-u4/`, made on the box as `~/bc5-work/exp0451/bake0451u4-kit`; B1 not run): u2 + fg451. The chain's
  word check allows the catcher's word `BC5_0451_NM_CATCH` in the normal build only (`EXTRA_NORMAL`).

### His stuck loading: the APR queue race; build u5 with ow451 and ar451 (box time 12:05 to 13:22)

The maintainer's run of 11:58 on u4 stayed in its loading after the menu, past 357 s. The top dumped the process
(`~/bc5-data/priv/t4/dump-120540`, all thread stacks). Reading the title's code for diagnosis, nothing ported:
- The game thread loops at eboot W2 (private). Each pass sets an Ampr command buffer on 0x100 bytes of a staging area,
  clears a label at staging+0x10100 to 0, records a file read and a write of 4 to that label
  (`CommandBufferWriteAddress`), submits it through Apr (priority 1), and then sleeps 10 µs until the label reads 4.
- The label never reached 4. Both of bc5's APR workers sat in a timed wait with an empty front, and bc5-apr-wait had
  started late (tid 323465).
- **The race.** Each queue's async worker (`AprWorkerThread`) runs its front unlocked. A synchronous submit that
  waits also parks its buffer in the same `g_apr_parked[qi]` and starts bc5-apr-wait. That thread's
  `PumpParkedAprBuffersLocked` pops fronts of every queue, so it can pop the front the worker is running. The worker
  then pops the next buffer without running it. That buffer's write of 4 is lost, and the title waits for ever.

Build u5 = u4 + `mkap451.py` (libAmpr.cpp `b4389ada` -> `8cf01e10`): normal `0c7fb7b0`, lean `69102729`.
- **ow451, `BC5_0451_APR_ONE_OWNER`** (tag ao451 in build u5; renamed, since ao451 is the AudioOut port's tag) (normal and lean, on unless "0"): with the async worker on, the synchronous
  submit hands its queue to that queue's worker and does not start bc5-apr-wait. One thread alone pops a queue's
  front. "0" gives the old path.
- **ar451, `BC5_0451_AR_CATCH=1`** (normal only, off by default; compiled out of lean, checked with `strings`): logs
  an APR buffer that stops before its end (unknown file, failed read, event, write address or AMM, with the count of
  write-address commands it skipped), a front held 2 s, and a front another thread popped under the worker.

| run | build | words | result |
|---|---|---|---|
| u5a | u5 normal, 480 s, route451.cmd v1 | `BC5_0451_AR_CATCH=1` | to the limit, 13,949 flip calls, 30 fps, no watchdog, no ar451 line; stayed on the legal notices with "Photosensitivity Health Warning" selected; screenshots `~/bc5-data/priv/t4/130512` |
| u5b | u5 normal, 480 s, route v1 with the downs at 221 s | `BC5_0451_AR_CATCH=1` | to the limit, 13,955 flip calls, 30 fps, no watchdog, no ar451 line; two downs 1.5 s apart moved one step (Copyright -> Photosensitivity at 225-240 s), so ✕ again did not hit "Next"; screenshots `~/bc5-data/priv/t4/131355` |

| u5c | u5 normal, 540 s, route v3 | `BC5_0451_AR_CATCH=1` | to the limit, 30 fps, no watchdog, no ar451 line; past the legal notices at about 240 s, onto the terms page (Privacy Policy box not ticked, Terms of Service ticked, Confirm greyed), where it stayed; screenshots `~/bc5-data/priv/t4/132248` |

GPU kernel lines 0 -> 0 in all three. Neither run reached the loading, so ow451 is not yet tested where his run stopped.
The legal notices are on screen by 180 s. Route v3: at about 219 s, down then ✕, six times 5 s apart, so a lost
down or a wrap still ends on "Next"; then ✕ every 4 s.
Route v4 adds the terms page: up three times to the Privacy Policy box, ✕, down three times to Confirm, ✕.

The top's review of `mkap451.py` (a second model's, items checked in the source), applied before build u6:
- `AprOneOwner()` is one function, and `g_apr_worker_live[qi]` is set wherever a queue's worker starts. With the word
  on, `PumpParkedAprBuffersLocked` skips a queue whose worker runs, so no path, the synchronous ones included, pumps
  a worker's queue. With "0" the pump is as before.
- The readers' 1-s limit's comment is updated. The worker's empty wait was already a predicate loop. Every push
  while asynchronous notifies after it, under the lock.
- The catcher: the write-address count runs only with the catcher on. The read of a waited-on address goes through
  `AprShared::ReadGuest`. The pump's 2-s state is per queue. The stop line labels its three arguments per kind.
  The word's status line is normal only.
- load_stat: a waiting AMM-only buffer counts `apr_enter` at its push and `apr_leave` where it finishes. Balanced.

Build u6 = u4 + the reviewed `mkap451.py` (libAmpr.cpp `b4389ada` -> `fdba8bf9`): normal `ebd9b978`, lean `795b32da`.
The lean binary holds `BC5_0451_APR_ONE_OWNER` and not the catcher's word (`strings`). Kit u6 (`kit-u6/`, on the box
`bake0451u6-kit`) is kit u4 plus libAmpr.cpp, with the word in `EXTRA_GAINED` and the catcher's in `EXTRA_NORMAL`.
Builds t4d to t4z and u3 were deleted to keep 80 GB free.

### u6a: into the loading, then a GPU hang (box time 13:41 to 13:48)

| run | build | words | result |
|---|---|---|---|
| u6a | u6 normal, 600 s, route v4 | `BC5_0451_AR_CATCH=1` | **failed**: the GPU hung at about 340 s, and gpu-watch rebooted the box at 13:47:39; screenshots `~/bc5-data/priv/t4/134138` (to 330 s), log `u6a.log.zst` (`play-last.log`, synced by the SysRq) |

- **The route.** v4 worked. The Privacy Policy box was ticked and Confirm pressed at about 270 s. From 285 s the
  screen was the dark loading screen with its spinner. 30-31 flips/s to the end (fps lines to 338 s).
- **ar451, at about 302 s.** "APR queue 0: buffer 0x1005570680 has waited 2 s at command 0 of 2 (kind 5 ...); 5
  buffers in the queue". Kind 5 is a counter command of exp 0401's e4. No later line came for it, so it never went
  on. No stop line. No front popped by another thread.
- **Kernel, 13:47:28.**
  - `ring gfx_0.0.0 timeout, signaled seq=1896639, emitted seq=1896641`, process kyty_emulator, thread bc5-chainwd.
  - The ring reset succeeded, then a gfxhub page fault: vmid 0, pasid 0, 0xfe0011000, CPG, status 0x00040D52.
  - 13:47:39: a second timeout of the same seq. The ring reset failed, and gpu-watch crashed the kernel for a reboot
    (SysRq). The devcoredump was not saved before it.
- **Reading (a hypothesis).**
  - The held buffer sat at the front of APR queue 0. An AMM-only buffer that stops at a wait is pushed into the APR
    queue of its priority, so every later buffer of that queue waits behind it.
  - AnyPS5 (f145139, `core/libs/prx/libkernel/Apr/src/Apr.cpp`) runs AmmSubmit on its caller's own thread (line
    642), with a counter wait spinning there (line 588), apart from the APR submits.
  - If a buffer behind it writes the counter, queue 0 never moves again. The same push came before ow451, so this may
    also be the maintainer's stuck loading.
  - The GPU hang may wait on a label that a held APR buffer would write. Not shown.
- **Build u7** = u6 + `mkam451.py` (libAmpr.cpp `fdba8bf9` -> `7f73adf6`): normal `070e8895`, lean `7a063af9`.
  - am451, `BC5_0451_AMM_QUEUE` (normal and lean, on unless "0"): a waiting AMM-only buffer goes to an AMM queue of
    its own (one more than the priorities, its own worker, no readers). A new AMM-only buffer still runs at once on
    its submitter, as before. TODO(verify): the PS5's own engine layout.
  - ar451 adds a counter line: the counter, the reference, the mask, the compare code, the value now, the held
    buffer's command counts, and the queued buffers that write that counter.
- Build u5 was deleted (superseded by u6) to keep 80 GB free.

### The top's three conditions; build u7 with sw451; run u7b (box time 13:57 to 14:10)

- Run u7a (u7 without sw451, 13:56) was stopped at about 2 min by this session, when the top's GO came with three
  conditions to meet first. It is not a result.
- **Condition 1, the u6a record.** `~/bc5-data/captures/faults/20261205-134728-u6a`, written by hand: kernel lines,
  gpu-watch lines, catcher lines, log tail, boots.
  - History: 0xfe0011000 is in exp 0016's raw log as the base of a LOAD_CONTEXT_REG (op 5e), the register-shadow
    area of F926.
  - bc5-chainwd with a gfx timeout, a first reset that succeeds and a second that fails is F955 (run q4). F955's
    cause, fs451, is not in u6 or u7 (taken out of `mkr451r.py`; no FLIP_SHOWN in `strings`). The new row is F956.
- **Condition 2, sw451.** `mkr451w.py`, `BC5_0451_STALL_CATCH=1`, normal only: a GPU job in flight 4 s, its
  standing wait, the queued APR/AMM buffers that write that address (libAmpr's `bc5_apr_writers0451`), and
  heads.txt in `faults/stall-*`.
- **Condition 3.** AnyPS5's order of AMM against APR is written in `mkam451.py`'s header.
- Build u7 = k, r, t, w (bc5LleAgc.cpp `ae77e39c`) + n + vo451b + ap, am (libAmpr.cpp `56af3650`): normal
  `141279bd`, lean `1711508a`. The lean binary holds neither catcher's word.

| run | build | words | result |
|---|---|---|---|
| u7b | u7 normal, 600 s, route v4 | `BC5_0451_AR_CATCH=1 BC5_0451_STALL_CATCH=1` | **failed** at 117 s on the start-up artwork: emulator EXIT "AMM virtual-memory unmap is unsupported: addr=0x8413b20020" (`memory.cpp:6938`, an access to an AMM range with nothing mapped); record `faults/20261205-141023-u7b`; screenshots `~/bc5-data/priv/t4/140824` |

GPU kernel lines 0 -> 0.

What the log shows:
- **am451.** Its status line, printed at its first hand-off, is the last [bc5] line before the EXIT. Sending a
  waiting AMM-only buffer to the AMM queue let the title reach memory that buffer's maps had not yet made. So
  am451 as built is wrong, and goes into no kit.
- **The counter lines (ar451).** At 38 s and 101 s, a queue-1 APR buffer was held at command 0 on a counter wait
  with compare code 1. Each time the counter read exactly the reference (counter 8: 0x10 against 0x10; counter 16:
  0x16 against 0x16). The only queued writer was queue 0's front.
- **Reading (a hypothesis).** BC5 takes code 1 as ">", as AnyPS5's `_waitSatisfied` does. BC5's own comment says
  "TODO(verify): codes 0-3 and 5-6 against a title that uses them". If code 1 is ">=", these waits, and likely
  u6a's held AMM buffer, are met at once. No second public source for code 1.

### Build u8: am451 off, the counter-wait catcher cw451, the candidate cg451; run u8a (box time 14:17 to 14:24)

The top's order: am451 off by default, a catcher for every counter wait, and the compare-code-1 candidate as its
own switch, off. Before the build, a search for a second source on the compare codes:
- refs/: KytyPS5_full, shadPS4, RPCSX, obliteration, OpenProspero, astraea and P5EMU hold no AMPR wait code. RPCSX's
  `sys_apr_*` are TODO stubs.
- AnyPS5's own history (refs clone, 27c88a8d75):
  - Commit 5018b69fba (2026-10-04) took the wait and counter signatures from ampr_emu, which it names as the
    console's replacement for libSceAmpr. The compare values it reads there are 0 ==, 1 unsigned >, 2 unsigned <,
    3 !=. That is against ">=".
  - Commit 32a3047b5d (2026-10-11): a buffer runs on its submitter until a wait that is not met. Its rest, and
    every APR or AMM buffer submitted after it, then runs in order on one APR thread. That is the opposite of
    am451, and fits run u7b.
- No independent second source.

Build u8 = u7 + `mkcw451.py` (libAmpr.cpp `56af3650` -> `d97cdf06`): normal `061fa6a6`, lean `858296d7`.
- `BC5_0451_AMM_QUEUE`: now on only with "1".
- `BC5_0451_CW_CATCH=1` (normal only): every counter wait at its first look, and when it is met.
- `BC5_0451_CMP1_GE=1` (normal and lean, off): compare code 1 as ">=", for both counter and address waits.
- Build u7 was deleted (superseded) to keep 80 GB free.

| run | build | words | result |
|---|---|---|---|
| u8a | u8 normal, 600 s, route v4 | `BC5_0451_AR_CATCH=1 BC5_0451_STALL_CATCH=1 BC5_0451_CW_CATCH=1` | **failed** at about 132 s, before the menu: emulator EXIT "Access violation: Read [0]" in two title threads (5 and 10) at the same eboot address C1, with r8 in the AMM range 0x86...; record `faults/20261205-142405-u8a`; screenshots `~/bc5-data/priv/t4/142151` |

GPU kernel lines 0 -> 0.

What the log shows:
- **cw451.** 723 counter waits in 132 s, all compare code 1. 57 of them waited at their first look, all with the
  counter exactly at the reference.
- **How they ended.** All 57 were met later by a write: the value moved, 0 "same value". The longest wait was 1011
  ms; the others were 85-105 ms or less. None stayed held.
- **The other catchers.** No ar451 line; sw451 did not fire.
- **Reading.** Under ">", a code-1 wait at value == reference waits for the next write to that counter, and every
  one got it. This data gives no sign that ">=" is needed. The stall of u6a did not come back, but the run ended
  long before the loading.
- **Two early exits in a row.** u7b (117 s) and u8a (132 s) both died early, in different ways, both touching guest
  memory in the AMM range. Runs u5a, u5b, u5c and u6a all passed this point. Both failed runs had
  `BC5_0451_STALL_CATCH=1` (sw451's thread) and the larger APR queue array (`mkam451.py`). Following CLAUDE.md's
  run hygiene ("a diagnostic switch can itself create the symptom"), the next step is a control without sw451.

### u8c: the control without sw451; p451 drafted (box time 14:25 to 14:28)

| run | build | words | result |
|---|---|---|---|
| u8c | u8 normal, 600 s, route v4 | `BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1` (sw451 off) | **failed** at about 129 s, before the menu: emulator EXIT "AMM virtual-memory unmap is unsupported: addr=0x842f1c0020", the same class as u7b; record `faults/20261205-142807-u8c`; screenshots `~/bc5-data/priv/t4/142556` |

GPU kernel lines 0 -> 0. sw451 is not the cause.

What the log shows:
- **ar451.** APR queue 0 held an AMM-only buffer (2 maps, 0 reads, 2 counter commands) at command 0, a counter
  wait: counter 17 reads 0 against reference 0, compare 1. The only queued writer of counter 17 was queue 1,
  position 2, so two APR buffers with reads stood before it.
- **cw451.** 50 waits, all met later by a write; the longest 2,938 ms.
- **Reading.** The title touched memory that a held AMM buffer maps. The buffer's maps waited behind a counter that
  a later APR buffer of another priority writes, and that APR buffer waited behind the reads of its own queue. In
  AnyPS5's model (commit 32a3047b5d) those APR buffers run on their submitters as they are submitted, so the counter
  is written, and the maps done, almost at once.

p451 is drafted as `mkp451.py` (`BC5_0451_SUBMITTER_RUNS=1`, off by default, 43 added lines), for the build after.

| run | build | words | result |
|---|---|---|---|
| u6b | u6 normal (the control), 600 s, route v4 | `BC5_0451_AR_CATCH=1` | **failed** at about 118 s, before the menu: the same EXIT "AMM virtual-memory unmap is unsupported: addr=0x842c580020"; ar451: a queue-1 buffer held at a counter wait for 2 s; record `faults/20261205-143240-u6b`; screenshots `~/bc5-data/priv/t4/142842` |

GPU kernel lines 0 -> 0.
- **The control.** Build u6 fails the same way, so the early exits are not caused by u7's or u8's changes.
- **Pattern by boot.** u5a, u5b, u5c and u6a (boot 2928a99e) all passed the start-up. u7b, u8a, u8c and u6b (boot
  38210b66, after the u6a reboot) all ended between 117 and 132 s. One difference: the package cache and the page
  cache were cold after the reboot, so the title's reads are slower at its start.
- **Reading (a hypothesis).** A race present before exp 0451's APR changes, which slower reads uncover: an AMM
  map that waits on a counter written by an APR buffer queued behind reads. p451 targets exactly that order.

### Build u9: p451 with its control, and the exit catcher ex451 (box time 14:36 to 15:06)

The top's GO: u9 = u8 + `mkp451.py`, with two exit catchers added (normal only, each with its own switch) in the same
build. On a clean boot, arm A (`BC5_0451_SUBMITTER_RUNS=1`) runs first, then arm B with it off as the control. Both
arms run AR and CW, plus EXIT, with route v4. Arm B runs even if A fails, because it is the control that dates the
boot effect.

Build u9 = u8 + `mkp451.py` + `mkex451.py` (libAmpr.cpp `d97cdf06` -> `0408cf0e` -> `f1259dce`) + `mkex451m.py`
(kernel/memory.cpp `fa5f2a1a` -> `8be3244c`): normal `dad03e03`, lean `8a38f10a`.
- `BC5_0451_SUBMITTER_RUNS=1` (p451, normal and lean): AnyPS5 32a3047b5d's model (provenance in `mkp451.py`).
- `BC5_0451_EXIT_CATCH=1` (ex451, normal only), at the AMM early-access exit:
  - the faulting thread's last libAmpr wait, and whether BC5 had finished that buffer;
  - the last submits and map commands over the address;
  - the queued buffers that map it, with their submit sequence numbers and those of their counter's writers
    ("EARLIER" or "LATER").
- Builds t4t, priv451u2 and priv451u4 were deleted (superseded) to keep 80 GB free.

Boot 38210b66 (the boot after u6a's reboot), no GPU kernel line before the runs.

| run | build | words | result |
|---|---|---|---|
| u9a | u9 normal, 600 s, route v4 | `BC5_0451_SUBMITTER_RUNS=1 BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1` | **failed (a stall, no exit)**: no early exit; it presented at 30 fps to the 600-s limit (17,528 flips, GPU lines 0 -> 0), but stayed on the loading screen from about 114 s to the end; screenshots `~/bc5-data/priv/t4/144453` |

What the log shows (u9a):
- **The hold.** At about 112 s, ar451 caught the one ordered queue (queue 8) holding an AMM-only buffer at command
  0 of 18:
  - the buffer: 16 maps, 0 reads, 2 counter commands;
  - the held command: a counter wait on counter 29 (compare 1, reference 0), with the counter at 0;
  - the counter's only queued writer: position 8:1, directly behind it in the same queue.
- **What that means.** The queue runs in submit order, so the writer was submitted after the held buffer. In one
  queue in submit order the writer can never run first: the queue is stuck for good, and the loading never ends.
  This is the case the top's second catcher was built to find. Here ar451's line already shows it, so ex451 did not
  need to fire (no exit).
- **Reading.** The title submits an AMM buffer that waits on a counter, and the APR buffer that writes the counter
  comes after it. So AMM waits must not hold later APR buffers. AnyPS5's model as ported (one queue for both)
  cannot run this title's start-up. p451 as built is not a fix.

| run | build | words | result |
|---|---|---|---|
| u9b | u9 normal (the control: p451 off), 600 s, route v4 | `BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1` | **failed** at about 114 s, before the menu: emulator EXIT "AMM virtual-memory unmap is unsupported" at 0x842c300020, the class of u7b, u8c and u6b; record `faults/20261205-145800-u9b` (by hand); screenshots `~/bc5-data/priv/t4/145555` |

GPU kernel lines 0 -> 0 (u9a and u9b both on boot 38210b66).

What ex451 shows (u9b):
- **Who touched the range.** Thread `bc5-apr-q1`, the APR worker of queue 1, copying a file read into the range. It
  was not the title. The thread never waited through libAmpr.
- **The AMM commands over the range** (0x842c300000 +0x60000), in submit order. The kinds are AmmCommandKind: 2
  Unmap, 3 MapAsPrt, 5 AllocatePaForPrt.
  - seq 3775 (guest-18, 4.8 s before): AllocatePaForPrt. Ran at once.
  - seq 3885 (guest-18, 129 ms before): Unmap, then MapAsPrt. It held at a counter wait (cw451: counter 19, met after
    92.1 ms by a write) and ran 33 ms before the exit.
  - seq 3887 (guest-17, 95.5 ms before): AllocatePaForPrt, 146 maps, AMM-only. It ran at once on its submitter and
    was done 91.8 ms before the exit. That is before seq 3885, which was submitted earlier.
- **The cause (shown).** BC5 ran the AMM work out of submit order. An AMM-only buffer runs at once on its submitter
  even while an earlier AMM buffer is parked at a wait. So 3887 backed the range first, then 3885 unmapped it and
  left it PRT (no pages), and the next APR read into the range faulted. In submit order, 3885's unmap and PRT map
  would run first and 3887's backing after them. The two buffers came from two title threads.
- **Why the boot mattered (reading).** The counter that held 3885 is written by an APR buffer behind file reads.
  With cold caches its wait lasted 92 ms, long enough for 3887 to overtake it. On the warm boot the wait probably
  ended first.
- **u9a again.** p451 kept submit order (one queue), so this cannot happen there, but it put the APR writer behind
  the AMM waiter. Hence the hang.
- **Catcher gaps.** The ring of map commands that ran had no entry for the range (TODO: the PRT kinds may not pass
  through ExecuteAmmMapCommand, or 2048 entries were too few). The queue view was refused: the queue lock stayed
  busy 500 ms, likely a thread holding it while it waits for the memory lock that the exit path holds.

Build u10 = u9 + `mkq451.py` (libAmpr.cpp `f1259dce` -> q451): normal `26a86348`, lean `42a22fa9`.
- `BC5_0451_AMM_SPLIT_RUN=1` (q451, normal and lean, off by default): AMM and APR each run on their submitter while
  their own engine has nothing pending; otherwise they queue in submit order per engine. A counter write wakes the
  workers. See `mkq451.py`.
- q451 keeps AMM in submit order (u9b's cause) and keeps APR apart from AMM (u9a's hang).
- Build priv451u6 was deleted (u6b done) to keep 80 GB free.

### u10: q451 against its control, and a trace run (box time 15:05 to 15:13)

| run | build | words | result |
|---|---|---|---|
| u10a | u10 normal, 600 s, route v4 | `BC5_0451_AMM_SPLIT_RUN=1 BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1` | **failed** at about 114 s: "Access violation: Read [0]" at crash site C1 in title threads 5 and 12, the u8a class; GPU lines 0 -> 0; screenshots `~/bc5-data/priv/t4/150542` |
| u10b | u10 normal (the control: q451 off), 600 s, route v4 | `BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1` | **failed** at about 105 s: the AMM early-access exit at 0x8413b20020, the u9b class; GPU lines 0 -> 0; screenshots `~/bc5-data/priv/t4/150812` |
| u10c | u10 normal, 300 s, the u10a words + `KYTY_BC5_AMM_TRACE=1` (diagnosis: the reads and maps behind u10a's bytes) | as u10a + trace | **GPU hang**: at about 120 s (log to t 114.4 s) ring `gfx_0.0.0` timed out in thread bc5-chainwd; the first reset succeeded, then a gfxhub CPG fault at 0xfe0011000 (vmid 0), the second reset failed, and gpu-watch rebooted the box (15:12:43; new boot e30ea7bb). No null read and no early exit before it. Record `faults/20261205-151233-u10c` (kernel lines and the log, by hand; no devcoredump was saved before the reboot) |

What the runs show:
- **u10b (the control).** The out-of-order AMM class again. Seq 3806 (AllocatePaForPrt, 70 maps) ran at once, and
  seq 3802 (Unmap + MapAsPrt of 0x8413b20000, submitted earlier) ran 5.8 ms before the fault. The faulting thread
  was APR worker `bc5-apr-q1`, as in u9b.
- **u10a (q451 on).** That class is gone, but the run ended in u8a's crash. Same instruction, and in both runs the
  same two addresses with the same bytes:
  - at 0x860b85c0d8 (thread 5): ASCII text, repeating every 0x18 bytes;
  - at 0x860b720418 (thread 12): a block of floats (0x3f800000 = 1.0).
  - The title loads a pointer from there and then uses it, so this memory holds data where the
    title expects pointers. Identical bytes in two runs mean wrong data, not timing.
- **u10c's trace, for the u10a addresses.** The trace has 23,206 reads and 1,593 unmaps. The history of
  0x8608000000-0x860d0f0000:
  - mono 4960.7: file 0xb +O3 (private), size 0x50e5fac, read to 0x8608000000 (an AMM-window read);
  - mono 4998.0: the title unmaps 0x8608000000 +0x50f0000 (to PRT);
  - mono 5043.3: file 0x3 +O2 (private), size 0x880000, read to 0x860b000000 (parallel read).
  - Both crash addresses lie in that last read, at file 3 offsets 0x3b98178 and 0x3cd3e38.
- **Not yet decided: (a) aliasing, (b) a wrong file or offset, or (c) order.** Two gaps:
  - File id 3 has no path in the log: ids are handed out by a counter in resolve order (ports pack 1, K1).
  - The PRT backing lines (`exp 0401 prt:`) are sampled (85 in the run), so the map that backed 0x860b000000 is not
    in the trace.
  - Next: a catcher that logs each resolved path with its id, and every AllocatePaForPrt/MapAsPrt over a watched
    range. Then compare the bytes of file 3 at those offsets with the crash bytes.
- **u10c's GPU hang.** The same signs as u6a (F956): bc5-chainwd, the CPG fault at 0xfe0011000, the failed second
  reset. It came about where u10a crashed. The trace slowed the run, so the title got further on the GPU side. It
  is not yet named which GPU wait hung (sw451 was off).
- **Order within a split buffer (the top's question).** Checked in the source. Read-ahead readers fill only host
  memory, and only for buffers queued whole (`next == 0`). The worker copies into the guest in command order.
  Parallel reads cover only runs of consecutive read commands. So a buffer's reads keep their place relative to its
  maps, on the submitter and in the queue.

### Build u11: the read watch rw451; runs u11a (catcher fault) and u11b (box time 15:16 to 15:36, boot e30ea7bb)

The top's GO: u11 = u10 + READ_WATCH, one run with q451 on, sw451 on as well, on the clean boot after u10c's reboot.

Build u11 = u10 + `mkrw451.py` (libAmpr.cpp) + `mkrw451l.py` (loader/runtimeLinker.cpp, the access-violation
handler calls the watch).
- `BC5_0451_READ_WATCH=1` (rw451, normal only) logs:
  - each resolved path with its file id, once per path;
  - every read and AMM command whose range covers a watched VA, with the VA's backing (the AMM page table's dmem)
    after it;
  - at a crash, for each watched VA and for r8: its backing, its bytes, and any other VA page on the same dmem.
- Watched VAs: `BC5_0451_WATCH_VA`, default 0x860b720418,0x860b85c0d8.
- It also closes ex451's gap. Commands that run through `Bc5ExecuteAmm0401` (the PRT kinds, Remap, MultiMap, the
  protects, and the unmap while the page table runs) never reached `ExecuteAmmMapCommand`, so ex451's ring missed
  them.
- First build: normal `205dccac`. Fixed build: normal `6f1fc192`, lean `645c9c2c`. Builds priv451u8 and priv451u9
  were deleted (superseded).

| run | build | words | result |
|---|---|---|---|
| u11a | u11 first build, 600 s, route v4 | `BC5_0451_AMM_SPLIT_RUN=1 BC5_0451_READ_WATCH=1 BC5_0451_STALL_CATCH=1 BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1` | **catcher fault, not a title result**: exit 139 at about 5 s. rw451 read a watched VA after the title had unmapped it; that hit the AMM exit, whose report read the VA again (a nested fault). Fixed: the watch reads a VA only while the AMM table holds its page. Log kept as `u11a-catcherfault.log.zst` |
| u11b | u11 fixed build, 600 s, route v4 | the same | **failed** at about 132 s: "Access violation: Read [0]" at crash site C1 in threads guest-4 and guest-10 (the u8a and u10a crash); GPU lines 0 -> 0; sw451 did not fire |

What rw451 shows (u11b), for both watched VAs:
- **The resolved paths.** File id 3 is the title's data archive (archive D, 0x5c8dd680 bytes), id 0xb is its movie archive (archive M),
  id 0xc is its shader archive (archive S).
- **The history of the range, in order:**
  1. MapAsPrt of the whole AMM window (0x8000000000 +0x617000000).
  2. AllocatePaForPrt 0x8600000000 +0xe910000 (dmem 0x1a6f20000), then archive S read there.
  3. Unmap and MapAsPrt of that range.
  4. AllocatePaForPrt 0x8608000000 +0x50f0000 (dmem 0x18bd10000), then archive M read there.
  5. Unmap and MapAsPrt of that range.
  6. AllocatePaForPrt 0x860b000000 +0x880000 (dmem 0x1987a0000 for 0x860b720418, 0x1988dc000 for 0x860b85c0d8).
  7. archive D +O2 (private), size 0x880000, read there, about 102.5 s into the run (a parallel read, thread
     guest-20).
  - No AMM command covered either VA after that.
- **At the crash (about 132 s, 30 s later):**
  - Both VAs still map the same dmem as at the read, and no other VA page maps those dmem pages.
  - The bytes are the ones the read left: 0x3f363ae23f800000 at 0x860b720418, ASCII 0x75747865546f7665 at
    0x860b85c0d8.
  - The title's r8 is the watched VA itself.
- **The file.** Read through bc5-mount (a separate mount, unmounted after): archive D holds exactly these
  bytes at 0x3b98178 (`3f363ae23f800000 3f1de7433f800000 ...`) and at 0x3cd3e38 (`75747865546f7665
  0000000000006572 ...`).

Decision on the top's three cases:
- **(a) No**, CPU side: the backing at the read and at the crash is the same page, with no other VA on that dmem.
  The GPU's own mapping of the range is not checked.
- **(b) No**: the right file at the right offset, the bytes as on disk.
- **(c) Not by a later write**: nothing changed the bytes in the 30 s between the read and the crash.
- So BC5 delivered what the title asked for, and the title then treats raw file data as an object. What it expects there would have to come from a later step that never happened: the title's
  own fix-up of the loaded blob, or a GPU job writing into this memory. If a GPU job writes there through a GPU
  mapping that still points at an older backing (the archive M pages or PRT), the CPU never sees its writes. That
  would be case (a) on the GPU side. TODO(verify), next catcher.


### Build u12: gv451; runs u12a (void: no route) and u12b (box time 15:53 to 16:08, boot e30ea7bb)

The top's GO: u12 = u11 + gv451, one run with q451 on, on the same clean boot, with four catchers added: a
submit-side watch, the ignored or refused commands, the source of the crash's pointer, and the GPU side of the range.

Build u12 = u11 + `mkgv451.py` (libAmpr.cpp) + `mkgv451g.py` (bc5LleAgc.cpp) + `mkgv451l.py` (runtimeLinker.cpp).
Normal `18012baa`, lean `7c5ddd68`. Build priv451u10 was deleted (superseded).
- `BC5_0451_GV=1` (normal only) logs:
  - each read and AMM command over `BC5_0451_WATCH_RANGE` (default 0x8600000000-0x8610000000) when it is submitted;
    marks it when it runs; at a crash, lists the ones never run or failed;
  - the values of every argument BC5's recorders take and do not use, and every non-OK result written back;
  - the watched VAs every millisecond (each change, with its time), and each one just before a read covers it;
  - the GPU side: the backend's mapping and the host's view at each AMM command over a watched VA and at the crash;
    and every WRITE_DATA, RELEASE_MEM, EVENT_WRITE_EOP, COPY_DATA and DMA_DATA packet that writes into
    `BC5_0451_GPU_RANGE` (default 0x860b000000 +0x880000);
  - at the crash, a pointer chain read from the crash's registers. Its offsets come from our reading of the title's
    code and are kept outside git. The built binary had them in the code; the committed script reads them from
    `BC5_0451_CHAIN`, which gives the same lines (syntax-checked, normal and lean).

| run | build | words | result |
|---|---|---|---|
| u12a | u12 normal, 600 s, **no route** | `BC5_0451_AMM_SPLIT_RUN=1 BC5_0451_READ_WATCH=1 BC5_0451_STALL_CATCH=1 BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1 BC5_0451_GV=1` | **void (my error)**: the route file I put back held one line, not route v4, so no key was pressed. The title presented at 30 fps to the 600-s limit (17,551 flip calls, GPU lines 0 -> 0) on a blank CONTINUE page and never loaded. Not a result for the crash |
| u12b | u12 normal, 600 s, route v4 (`route451.cmd`, md5 dd8f28ac) | the same | **failed** at about 113 s, before the menu: "Access violation: Read [0]" at crash site C1 in threads guest-2 and guest-6, r8 0x860b720418 and 0x860b85c0d8 (the u8a, u10a and u11b crash); GPU lines 0 -> 0; screenshots `~/bc5-data/priv/t4/160513` |

What gv451 shows (u12b):
- **The range's history is the same as u11b's.** Archive S at 0x8600000000, archive M at 0x8608000000, each
  unmapped and set back to PRT; then AllocatePaForPrt 0x860b000000 +0x880000 at 102.41 s and archive D +O2 (private)
  read there (submit #2719, guest-20), run at 102.50 s.
- **The watched words.** Both read 0 before that read and the file's bytes from 102.50 s on (0x3f363ae23f800000 and
  0x75747865546f7665). The 1-ms poller saw no other change up to the crash 10.7 s later. Nothing else, CPU or GPU,
  wrote these words.
- **No lost or refused command.** 3,380 commands over 0x86xx were logged: 0 submitted and never run, 0 failed. No
  non-OK result was written back to the title in the whole run. No libAmpr or APR import was a stub.
- **No GPU alias.** The GPU mapping of each watched VA is the AMM view at the same dmem offset as the AMM page table
  (0x198610418 for 0x860b720418). No GPU packet wrote into 0x860b000000 +0x880000. A shader's store into it is not
  checked.
- **The pointer's source moves.**
  - The crash's object lies in a 64-KiB AMM allocation in the 0x84 range (0x8402ea07b8; page offset 0x7b8, as in
    u10a and u11b).
  - The two crashing threads, 3 ms apart, read two different pointers from the same field of that object.
  - At the report a few ms later the field held 0, and the pointer from which the code had taken the object pointed
    at another object in ordinary direct memory.
  - So the title reads an object that is being rewritten or replaced at the same time. The array the title then
    reads holds raw file data that no one ever turned into pointers.
- **Ignored arguments.**
  - The read call's two words after the buffer were never used: 17 distinct pairs in about 30,000 calls, each pair two
    adjacent addresses 8 bytes apart (title memory).
  - The AMM submit call's first flags word was never used (0x40 in 215 calls; other values 0x50 to 0x6530).
  - The write-address call's flags word was always 0.

Decision on the top's three cases:
- **GPU alias: no**, on the GPU mapping and on the packets we decode (shader stores not covered).
- **A lost, refused or still-queued command: no.** Every command over the range ran, ran without error, and in the
  order it was submitted; no error went back to the title.
- **The title side: yes, as far as this run can show.** The bytes BC5 wrote are the file's own and never changed
  afterwards. The title takes a pointer into them from an object that changes under its own threads, so the
  data was never meant to be read as it is at that time.
- **What blocked it is open.** The leading BC5 candidate is the pair of words the read call passes and BC5 ignores.
  Adjacent addresses in title memory look like out-parameters (for example a status and a byte count). If the PS5
  writes them when the read completes, and the title waits on them or checks them before it builds its objects
  from the data, BC5 never writes them, and the title goes on with a state it never sees on the console.
  TODO(verify) with a read-only catcher: those 16 bytes before and after each read, and whether the title polls them.

### Build u13: gw451; run u13a (box time 16:23 to 16:26, boot e30ea7bb)

The top's GO: u13 = u12 + a catcher on the read call's two ignored words, and a candidate fix behind its own word
that writes them at the read's end as an open source says, or as the catcher shows. Arms: catcher first, then the
fix only if the title reads or polls the words. In the unpushed history every quote of the title's code and every
title code address was folded out (the labels C1, the crash site, and W1, run s4's watchdog write, stand for
addresses kept in the private note; HANDOFF's F956 row likewise).

What the open source says (AnyPS5 f145139, read only, nothing copied):
- The read call's two words are the buffer's gather and scatter state pointers
  (`core/libs/prx/libSceAmpr/Export.cpp:289`, and :296, :303, :310 for the gather/scatter variants). The
  constructor zeroes them (:259-262), and every read call ignores them (:290-291). There is no completion value to
  write, so the fix BC5_0451_READ_OUT has no source and was **not built**.
- The AMM submit's first word, which BC5 ignored, is the number of command bytes to run from the buffer's base
  (`Export.cpp:776-779` to `core/libs/prx/libkernel/Apr/src/Apr.cpp:642-643`). Its second word is the priority
  (above 2 is EINVAL, Export.cpp:777). BC5 ran every command recorded below the buffer's write offset instead.

Build u13 = u12 + `mkgw451.py` (libAmpr.cpp). Normal `367a0b37`, lean `e2ea1a41`. Build priv451u11 was deleted.
- Catchers (under gv451's word `BC5_0451_GV=1`, normal only):
  - the two words' 16 bytes when a read is recorded, when its buffer is submitted, when the buffer is done, and every
    millisecond in between;
  - at each AMM submit, the submitted byte count against BC5's recorded end; non-OK returns of the AMM submit calls.
- Candidate fix: `BC5_0451_AMM_SUBMIT_BYTES=1` (lean too, off by default) runs only the commands below the submitted
  byte count, as AnyPS5 does.

| run | build | words | result |
|---|---|---|---|
| u13a | u13 normal, 600 s, route v4 | `BC5_0451_AMM_SPLIT_RUN=1 BC5_0451_READ_WATCH=1 BC5_0451_STALL_CATCH=1 BC5_0451_AR_CATCH=1 BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1 BC5_0451_GV=1` | **failed** at about 112 s, before the menu: "Access violation: Read [0]" at C1 in threads guest-2 and guest-5, r8 0x860b720418 and 0x860b85c0d8 (as u12b); GPU lines 0 -> 0 |

What gw451 shows (u13a):
- **The two words.** 17 buffers carry them, each pair at +0x18 and +0x20 of its own buffer object. Every pair held
  0 at its first record and stayed 0 to the crash: about 1.9 million looks, 0 changes, by anyone. A title read
  of them cannot be seen from BC5. Nothing in this run shows the title expects a value there, so arm B
  (READ_OUT) has nothing to act on and did not run.
- **The AMM submit's byte count.** All 377 AMM submits passed a byte count equal to BC5's recorded end, and no AMM
  submit call returned an error. BC5 ran exactly the commands AnyPS5 would. `BC5_0451_AMM_SUBMIT_BYTES=1` would
  change nothing in this run, so it was not run either. It stays in the build, default off, for a title that
  submits part of a buffer.

Decision: neither ignored word is the cause. With u12b, BC5's APR/AMM side for this range is accounted for. Every
command over it ran in submit order without error, with the console's byte count, and with no alias on the CPU or
GPU side. The open question is the title-side one from u12b: why the object that leads to the crash changes under
the title's threads at about 110 s.

## Build u14: sy451, wp451, af451; run u14a

Question (the top's u14 GO): around the object that leads to the crash, do the writer and the readers take the same
lock, a lock BC5 then fails to exclude, or no lock at all? And are they pinned to one core, as some titles rely on to
run without a lock?

How BC5 handles affinity today: it stores the guest mask and never applies it. `PthreadAttrSetaffinity`
(`src/kernel/pthread.cpp:2660-2671`) and `PthreadSetaffinity` (`:4914-4924`) only write `attr->affinity`. No
`sched_setaffinity` or `pthread_setaffinity_np` call exists in the tree. BC5's default mask is 0x7f (`:2447`).
AnyPS5 f145139 also only stores the mask (`core/libs/prx/libkernel/Pthread/src/Thread.cpp:487-489`), with a default of
0x1FFF (`.../Pthread/include/Pthread.hpp:63`). Mutex types: errorcheck and recursive keep their types. Normal and
adaptive both act as normal (`pthread.cpp:2194-2216`). A recursive mutex counts its holds (`:1684-1690`).

Build u14 = u13 + `mksy451.py` (pthread.cpp, semaphore.cpp, eventFlag.cpp) + `mksy451l.py` (runtimeLinker.cpp).
Normal `8fc4de13`, lean `9889d667`. Builds priv451u12 and priv451u13 were deleted for disk space.
- Catcher sy451 (`BC5_0451_SYNC_WATCH=1`, normal only). Each guest thread keeps a ring of its last 2,048 libkernel
  sync calls: mutex (with type and count), rwlock, condition variable, kernel and POSIX semaphores, event flags,
  usleep, nanosleep, yield, setaffinity, setprio. Each entry has its times, object, argument, result and host CPU.
  At the crash it dumps, for the last 2 s:
  - a thread table: guest mask and priority, host affinity, host CPUs used, calls per kind;
  - the sync objects of the crashing and writing threads, with every thread that used them;
  - the crashing threads' calls one by one.
- Catcher wp451 (`BC5_0451_SYNC_WADDR=<hex>,...`, with sy451). A hardware write breakpoint per guest thread
  (perf_event_open, user space only) records the writing thread and time. The addresses come from the private note.
- Candidate fix af451 (`BC5_0451_AFFINITY`, both builds, default 0). The guest mask pins the host thread, guest CPU i
  to host CPU i, at the thread's start and at scePthreadSetaffinity. 1 pins masks other than BC5's default; 2 pins
  every mask. The box numbers SMT siblings next to each other (CPUs 2k and 2k+1 are core k, `lscpu -e`); whether the
  PS5 numbers its CPUs the same way is TODO(verify).

| run | build | words | result |
|---|---|---|---|
| u14a | u14 normal, 600 s, route v4 | u13a's words + `BC5_0451_SYNC_WATCH=1` + the private note's `BC5_0451_SYNC_WADDR` (2 words) | **failed** at about 134 s, before the menu: "Access violation: Read [0]" at C1 in threads guest-8 and guest-3, 5 ms apart, r8 0x860b85c0d8 and 0x860b720418 (as u12b, u13a); GPU lines 0 -> 0 |

What u14a shows:
- **The write watch missed.** This run the object sat in a different 64-KiB AMM allocation (in the 0x84 range)
  from the one the note predicted (the address seen in u11b and u13a). Its 19 hits are writes to other data there.
  The object moves between runs (four runs, four places), and so does the slot that holds its pointer. A watch fixed
  at start cannot follow it, so the writer is still unknown.
- **The readers.** Both crashing threads are workers of the title's job pool (guest-1 to guest-8, mask 0xff, priority
  698). A second pool (guest-9 to guest-12) and the main thread have mask 0xf00, and one thread has 0x1000. Every
  worker waits on its own bit of one event flag (the job wake). The main thread and the workers set those bits. A
  second event flag carries completion bits back.
- **No libkernel lock around the work.** In the last 2 s the workers took one recursive mutex now and then (type 2,
  never contended in the window). Neither crashing thread made any sync call in the 22-27 ms between its last wake and
  the crash. Both were woken from the job event flag 26 µs apart, so both ran jobs of one dispatch. Whatever guards
  the object, it is not a libkernel lock. Either the title uses its own atomics, or the job order guarantees it.
- **No single-core pin.** The masks span 8 CPUs (0xff) or 4 CPUs (0xf00), not one core. The pool's workers run in
  parallel on the PS5 too. So the condition the GO set for the affinity arm, "the writer and the readers share a
  pinned core", is not shown, and A on (u14b) was not run. BC5 does leave every host thread free on all 16 CPUs
  (host mask 0xffff), where the PS5 keeps the 0xff pool on CPUs 0-7 and the 0xf00 group on CPUs 8-11.
- The ring held about 0.44 s of a worker's calls, not 2 s. The workers make about 4,000 calls a second, almost all
  event-flag waits and sets.

Decision: no lock is taken that BC5 could fail to exclude, so a candidate fix B has nothing to act on and was not
built. The open question is the job order: which dispatch writes the object's array and whether BC5 lets two jobs
of one dispatch overlap where the PS5 would not. The writer is needed, and the watch has to follow the object. That
is the next step, proposed to the top and not built.

## Builds u15 and u16: ef451; runs u15a and u16a

Question (the top's u15 GO): does one Set of the job pool's event flag hand one job to two workers? The idea is a
Set that wakes several waiters where the PS5 satisfies only one, for example when the first waiter's clear should
have emptied the bits before the next is tested.

What BC5 does (`src/kernel/eventFlag.cpp`, the same file in the shared kitS9 and in this kit's base, md5 3399e000):
- A Set ORs the pattern in (:295). It then walks the queued waiters in order (:297-313, exp 0448's ef448,
  `BC5_0448_EVF_SETTIME`, on by default). Each met waiter gets the bits and its clear is applied before the next
  waiter is tested.
- A waiter whose bits are already met at Wait takes them at once (:263-275).
- A single-waiter flag refuses a second waiter with EPERM (:157-160, :433, :461). AnyPS5 f145139 does the same
  (`core/libs/prx/libkernel/EventFlag/src/EventFlag.cpp:128, :142`).
- AnyPS5 decides at wake time instead. Its Set only notifies (:94-102), and each woken waiter re-tests and consumes
  when it runs (:136-175). (The file has 176 lines at f145139, so the GO's ":241-407" does not apply to this commit.)

A strictly serial Set is therefore BC5's default already. The GO's fix `BC5_0451_EF_SERIAL` would change nothing,
so it was **not built**. Its A/B is the other model that exists: `BC5_0448_EVF_SETTIME=0`, wake time as in AnyPS5.

- Build u15 = u14 + `mkef451.py` (eventFlag.cpp) + `mkef451l.py` (runtimeLinker.cpp). Normal `0df93fb6`, lean
  `72145988`. The catcher (`BC5_0451_EF_WATCH=1`, normal only) logs:
  - each flag's creation and attributes;
  - each Set, with the waiters it releases (bits, wait and clear mode, the bits seen and left, the thread);
  - takes at Wait, and Clears.
  Per flag it counts Sets releasing two or more waiters, those with a clear mode, and those giving one bit to two
  clear-mode waiters.
- Build u16 = u15 with the catcher fixed (normal `e2421dee`, lean `765cf191`). It adds counts by clear mode. Its
  dump window now ends at the crashing thread's last event: u15a's window ended at dump time, after sy451's long
  dump, and held no event. u14 and u15 were deleted for disk space.

| run | build | words | result |
|---|---|---|---|
| u15a | u15 normal, 600 s, route v4 | u14a's words without the write watch + `BC5_0451_EF_WATCH=1` | **failed** at about 126 s, before the menu: "Access violation: Read [0]" at C1 in guest-3 and guest-6, 103 ms apart, r8 0x860b720418 and 0x860b85c0d8; GPU lines 0 -> 0 |
| u16a | u16 normal, 600 s, route v4 | as u15a + `BC5_0448_EVF_SETTIME=0` (wake-time model, the A/B) | **failed** at about 141 s, before the menu: the same crash at C1 in guest-5 and guest-3, same two r8 values; GPU lines 0 -> 0 |

What they show:
- **Flags.** The pool's two 'dependency' flags and the 'event' flags are all created with attr 0x20: multiple
  waiters, FIFO.
- **u15a (set time, BC5's default).** Of 74,657 Sets on one dependency flag, 28,729 released two or more waiters
  with a clear mode. On the other flag it was 8,866 of 22,177. No Set gave one bit to two waiters (same_bit 0 on
  both).
- **u16a (wake time).** Every wait on both dependency flags uses CLEAR_PAT: 1,055,228 and 244,111 takes, none
  CLEAR_ALL and none without a clear. So u15a's double releases were waiters on different bits, each clearing its
  own bits, and every release was legal. With CLEAR_ALL, a second release would be impossible on BC5's path, since
  the first clear empties the bits before the next test.
- The crash came at the same site, with the same pointers, under both event-flag models.
- In u16a the object was back in the allocation the private note names (as in u11b and u13a): three of the last
  six crashing runs put it there, so a fixed watch on that address hits about every other run.

Decision: the event flags hand each job bit to one worker in both models; the "one job to two workers through the
flag" hypothesis is refuted. Nothing in BC5's event flag explains the crash. Next, as planned: a write watch that
follows the object, to find the thread that writes its array.

Run hygiene (my error, twice): my end-of-run wait loops ran `pgrep -f "series451.sh ..."` inside an ssh command
whose own command line contained that pattern, so they never ended and the run ends went unreported. From u16a on
the loops use `pgrep -f "[s]eries451..."`, which cannot match itself.

## Build u17: pg451 and the follow watch; run u17a

Question (the top's u17 GO): is the VA under the crash object remapped (Remap, Unmap, MapAsPrt, AllocatePaForPrt)
while the title's threads read it? And can the write watch follow the object, which moves between runs?

Build u17 = u16 + `mkpg451.py` (libAmpr.cpp) + `mkpg451p.py` (pthread.cpp) + `mkpg451l.py` (runtimeLinker.cpp). Normal
`b6117a09`, lean `f60181ee`. u16 was deleted for disk space.
- Catcher pg451 (`BC5_0451_PAGE_WATCH=1`, normal only): a ring of 8,192 events over 0x8400000000-0x8700000000. Each
  AMM command and each file read is recorded as it runs. With each event go the backing and the object's field,
  read through the current mapping, for each 64-KiB block the event covers. At the crash, the ring dumps the events
  over the object's block. The object's offset in its block and the field come from the private note.
- Follow watch (`BC5_0451_SYNC_WFOLLOW=1`): every 64-KiB block an AMM command of at most 256 KiB maps is a
  candidate. A poller reads each candidate's field every 2 ms. When the field points into the archive range of u10c,
  the guest threads' hardware write breakpoints move there (PERF_EVENT_IOC_MODIFY_ATTRIBUTES).

| run | build | words | result |
|---|---|---|---|
| u17a | u17 normal, 600 s, route v4 | u15a's words + `BC5_0451_PAGE_WATCH=1 BC5_0451_SYNC_WFOLLOW=1` + the private note's chain and object offset | **failed** at about 115 s, before the menu: "Access violation: Read [0]" at C1 in guest-2 and guest-1, 2 ms apart, same two r8 values; GPU lines 0 -> 0 |

What u17a shows:
- **Both new catchers came back empty.** The pg451 ring held no event over the object's block. It kept 8,192 of
  19,728 events, so it may have wrapped, or the q451 executors may bypass its hook (not settled). The follow watch
  never moved: in 2-ms polls no candidate's field ever pointed into the archive range, and at the crash the field held
  0. With the watch on its placeholders, the write watch saw no hit.
- **gv451's submit and run log has the block's whole history (block 0x8603760000):**
  - 101.20 s: AllocatePaForPrt 64 KiB. 102.06 s: seven reads into the block. 102.38 s: Unmap, then MapAsPrt.
  - 104.94 s: AllocatePaForPrt 128 KiB. 106.03 s: one read. 106.83 s: Unmap, then MapAsPrt. That MapAsPrt was
    submitted at 106.83 s and ran at 109.03 s, 2.2 s later.
  - 110.40 s: AllocatePaForPrt 64 KiB (ran 110.405 s). 110.41 s: archive D +O1 (private), 0x8680 bytes, to the
    block's base (ran 110.421 s).
  - Nothing else over the block until the crash at 114.63 s.
- **No remap under the readers.** The last AMM command over the block ran 4.2 s before the crash, and the read
  ran after it, in order. The GO's 100-ms condition is not met, so its three checks of Remap and Unmap (old contents
  lost, new backing mapped before the copy, out of order against CPU writes) have nothing to act on here.
- **The object is file data.** It sits in the bytes of that last read: archive D +O1 (private) + the object's offset.
  u16a read the same file offset into its own block (0x8600a20000) at 116.25 s. So each run the title streams one
  resource from archive D into a recycled 64-KiB block. Four seconds later two workers use it as a processed object,
  and it still holds the raw file bytes: an array count of 21,344 against a capacity of 2,714, and a null array. The
  title uses only the plain ReadFile call (gv451's argument log), and neither BC5 nor AnyPS5 has an APR decompress.

Decision: the AMM side again shows nothing out of order, and the follow watch had nothing to follow. The open
question is now the title's processing step for this streamed resource: what normally turns the read's bytes into
the object the workers expect, and why it has not run, or has run on other memory, 4 s later. Next step to propose:
a write watch on the object's block armed from the read itself (the read of this file offset), so the thread that
should process it is caught.

## Build u18: hd451, the holder watch and the read-armed watch; run u18a

Question (the top's u18 GO): is the crash object's pointer a stale pointer into an earlier incarnation of its
recycled block, or a pointer into the current incarnation whose bytes were never processed?

Build u18 = u17 + `mkhd451.py` (libAmpr.cpp) + `mkhd451p.py` (pthread.cpp) + `mkhd451l.py` (runtimeLinker.cpp).
Normal `54e89040`, lean `49eabcaa`. u17 was deleted for disk space.
- Holder watch (item 2): `BC5_0451_SYNC_WADDR` from the private note names the holder slot, predicted from the
  crash register of u12b, u16a and u17a; wp451 watches it from each guest thread's start.
- Read-armed watch (item 1, `BC5_0451_ARM_READ=<file id>,<offset>`, private): when the read of the object's file
  offset runs, write watch 1 moves to the object's array field in that read's destination, on every guest thread
  (`bc5_wp451_retarget1`).
- At the crash, hd451 prints the holder from the crash's own register, whether it is the watched one, its value now,
  and the object the crash used.
- Timeline (item 3): gv451's submit/run ring with `BC5_0451_WATCH_RANGE=8400000000-8700000000`.

| run | build | words | result |
|---|---|---|---|
| u18a | u18 normal, 600 s, route v4 (box time 21:24 to 21:26, boot e30ea7bb) | u17a's words without `BC5_0451_SYNC_WFOLLOW`, + `BC5_0451_WATCH_RANGE=8400000000-8700000000` + the private note's u18 words | **failed** at about 115.9 s, before the menu: "Access violation: Read [0]" at C1 in guest-3 and guest-2, 2 ms apart, the same two r8 values; GPU lines 0 -> 0 (boot lines and the known workqueue note only); screenshots `~/bc5-data/priv/t4/212428` |

What u18a shows:
- **The crash object lies in the current incarnation of its block (0x8402ea0000, the block of u12b too).**
  - Incarnation 1: AllocatePaForPrt 128 KiB submitted 39.99 s; a read of file id 4 into it at 47.22 s; Unmap and
    MapAsPrt submitted 52.48 s.
  - Incarnation 2: AllocatePaForPrt 192 KiB at 0x8402e80000 submitted 62.65 s, which covers the block; a read of
    file id 4 at 64.12 s reaches into it; Unmap and MapAsPrt submitted 95.94 s.
  - Incarnation 3: AllocatePaForPrt 64 KiB submitted 111.088 s, ran 111.282 s; the archive D read of u16a and u17a
    (same file offset and size) submitted 111.326 s, ran 111.328 s, rc 0.
  - No AMM command over the block after that up to the crash at 115.85 s (4.5 s).
- **Nothing wrote the object's array field after its read.** Write watch 1 moved to the field 3 µs after the read
  ran (54 breakpoints moved, no error; the field read 0). It took no hit in the 4.5 s up to the crash. At the
  crash the field still held 0.
- **But the count field is not the file's bytes.** The read puts the same bytes there each run, yet the count read
  21,344 at u17a's crash and 9,920 at u18a's (capacity 2,714 both times). So something writes the count after the
  read while the array pointer stays null. The count was not watched.
- **The holder watch missed.** The crash's holder this run was another heap address than the predicted one (the
  object holding it moves between runs, as u14a found). The watched slot took 3 writes at boot only. At the
  crash the real holder pointed at another object in ordinary direct memory (array set, count 0), not at the block
  object, as in u16a and u17a.
- **Item 3, partly.** The submit and run times of the current incarnation are above (allocation ran 0.19 s after its
  submit). gv451 prints run times only for the commands since the object's last allocation, so the run times of
  incarnations 1 and 2's Unmap and MapAsPrt were not printed. u17a's late MapAsPrt (2.2 s) is therefore not
  checked against this run.

Decision rule:
- The pointer's write time is not measured (the holder watch missed).
- What points away from block reuse: the object the crash used is the same file object in u16a, u17a and u18a, in
  three different blocks (0x8600a20000, 0x8603760000, 0x8402ea0000). It lies in the incarnation made 4.5 s before
  the crash for that very read. A stale pointer from incarnation 1 or 2 would aim at file id 4 data and would not
  follow one archive D object from block to block across runs.
- So the evidence leans to the GO's second branch: the pointer refers to the current incarnation, and the object's
  array pointer was never set after the read, while its count changes.
- Open: who writes the count, and the holder's write time. A next build could watch the count field from the
  armed read, and find the holder from the crash register at run time rather than from a fixed address.

## Build u19: cn451 and fa451; runs u19a and u19b

Question (the top's u19 GO): does the crash object's count change because an allocation failed, and who writes it?

Build u19 = u18 + `mkcn451.py` (libAmpr.cpp) + `mkcn451p.py` (pthread.cpp) + `mkfa451l.py` (runtimeLinker.cpp).
u19 normal `a20fa256`, lean `020ede77`; u19b, with fa451's name match fixed, normal `f2d4ba94`, lean `2c73008e`.
- Count watch (item 1, `BC5_0451_ARM_COUNT=1`): the armed read also moves write watch 2 onto the qword that the
  crashing code reads as the object's count and capacity. Each hit keeps the thread, the value and the instruction
  address (the address stays in the private note).
- Self-test (item 2, `BC5_0451_WP_SELFTEST=1`): a moved watch is first moved onto a scratch word, the same thread
  writes it, and the hit is looked for. This runs on the sixth guest thread at its start and on the thread of the
  armed read.
- Allocation-failure catcher (item 3, `BC5_0451_ALLOC_CATCH=1`, tag fa451): the runtime linker binds the title's
  allocation imports to small thunks. These are malloc, calloc, realloc, memalign and the other libc allocators,
  sceLibcMspace*, std::_Xbad_alloc, sceAmprAmmGiveDirectMemory and sceKernelMapNamedFlexibleMemory (NIDs from the
  GPL-2.0 ps5rs stub list). Each thunk calls the real function and logs a null, an error or any _Xbad_alloc call
  with its caller, arguments and thread. Every failure also goes to exp 0412's ff412 (`KYTY_BC5_MEM_FIRSTFAIL=1`),
  which prints the direct and flexible memory free totals and also covers the HLE kernel calls
  (sceKernelAllocate*, Map*, ReserveVirtualRange). Not covered: allocators compiled into eboot.bin, and the
  title's own mspace free totals (title code).
- Holder lookup (item 4): kept from u18 (hd451 at the crash).

Disk before the build: my superseded test binaries (four kyty_emulator copies no longer pinned by the test launcher)
deleted, an old memory dump zstd-compressed, and the screenshots of runs before u10 thinned to the last frame
each: 79 -> 80.5 GiB free.

| run | build | words | result |
|---|---|---|---|
| u19a | u19 normal, 600 s, route v4 (box time 21:45 to 21:48, boot e30ea7bb) | u18a's words without the holder address, + `BC5_0451_ARM_COUNT=1 BC5_0451_WP_SELFTEST=1 BC5_0451_ALLOC_CATCH=1 KYTY_BC5_MEM_FIRSTFAIL=1` | **failed** at about 111.2 s: C1 in guest-1 and guest-7, the same two r8 values; GPU lines 0 -> 0. **Catcher fault:** fa451 wrapped no import (the linker's names carry a `[library][module][type]` suffix), so item 3 is void in this run |
| u19b | u19b normal, the same words (box time 21:55 to 21:58) | the same | **failed** at about 115.0 s: C1 in guest-9 and guest-11, the same two r8 values; GPU lines 0 -> 0; screenshots `~/bc5-data/priv/t4/215539` |

What u19a and u19b show:
- **The moved watches work.** The thread-start self-test passed for both moved watches in both runs: the write was
  caught. The thread of the armed read (guest-20) carries no breakpoints, so its own self-test did not run.
- **The count and capacity are the halves of a heap pointer, written by guest-17.** In each run the count qword
  took exactly one write, by guest-17, at the same instruction of the title (private note):
  - u19a: 84 ms after the read, value 0x10091b6420. At the crash the count read 25,632 (0x6420) and the capacity
    2,331 (0x091b).
  - u19b: 93 ms after the read, value 0x100a9a7e70. At the crash the count read 32,368 (0x7e70) and the capacity
    2,714 (0x0a9a).
  - u17a (21,344 = 0x5360 and 2,714 = 0x0a9a) and u18a (9,920 = 0x26c0 and 2,714) fit the same reading: the
    pointer's low 32 bits.
  - guest-17 is the title thread that submits every AMM command of the streaming (gv451's submit log).
- **The array field is not written.** In both runs watch 1 took no hit, and the field stayed null to the crash.
- **No allocation failed.** In u19b the wrapper bound malloc, calloc, sceLibcMspaceMalloc, sceLibcMspaceRealloc,
  sceLibcMspaceCreate, std::_Xbad_alloc, sceAmprAmmGiveDirectMemory and sceKernelMapNamedFlexibleMemory. Up to the
  crash it counted malloc 3 calls and GiveDirectMemory 1, with 0 failures and no _Xbad_alloc call. ff412 reported
  no failed HLE kernel memory call in either run. The title's own pool allocators in eboot.bin are not visible to
  this catcher.
- **Block history.** u19a: block 0x860a0e0000, unmapped and set back to PRT at 104.71 s, allocated again at
  105.11 s, the archive D read at 105.13 s, crash at 111.2 s. u19b: block 0x8600a20000 (u16a's block), a file id 6
  read at 103.06 s, Unmap and MapAsPrt at 103.40 s, allocated again at 103.99 s, the archive D read at 104.08 s,
  crash at 115.0 s.

Decision: the failed-allocation reading is refuted. What changes the "count" is the title's streaming thread
storing a heap pointer into the loaded resource about 90 ms after the read: that is the resource's processing
step, and it does run. It stores the pointer one qword past the field the crashing workers read as the array pointer,
and nothing stores at that array field. So the workers and the streaming thread disagree by 8 bytes on where the
object lies in the block (or the workers read through an object pointer 8 bytes short). Next: find where each
side takes the object's address from: the holder's value against the address the streaming thread writes to,
and whether either is computed from a file offset or a size that BC5 delivers differently (for example the read's
reported size, or an alignment).

## Build u20: ob451 (and a correction of u12b to u19b); run u20a

**Correction.** Preparing u20 (item 1 of the GO: trace both addresses back), I read the crashing function in the
title's code. Crash site C1 lies in an outer loop that walks an array of 8-byte elements with r8. The array's end is
kept in a stack slot below rsp, and so are the object and the function's own rdx. rsi, rcx and rdx are reused by an
inner loop, so at the crash they hold values left by earlier iterations, not the object or its holder. From u12b
on, gv451, hd451, pg451 and cn451 took "rsi minus the count's offset" as the object and "rdx plus the holder's offset"
as its holder. The objects in the recycled 64-KiB blocks (u12b, u16a to u19b), the "holder rewritten" readings and
the 8-byte disagreement of u19 (F956 items 9, 13, 14 and 15) all came from those leftover values. guest-17's
store at the block is a correct in-place fix-up of the resource (a hash-table lookup that turns a stored hash into
a pointer), and the inner loop reads it. The facts measured there stay true: the bytes, the times, the watch hits
and the self-test. Only what they were taken to show was wrong. The failed-allocation question is answered either way.

Build u20 = u19b + `mkob451l.py` (runtimeLinker.cpp). Normal `188dc4cf`, lean `c106aa05`.
- Object dump (`BC5_0451_OBJ_DUMP=1`, normal only): at the crash, the saved slots are read from the crash's rsp.
  Their distances are in the private word `BC5_0451_SLOTS`. Printed: the object, the holder's value now, the array,
  the count and capacity, r8's element index, whether array + count * 8 equals the saved end, and the elements
  around r8.

| run | build | words | result |
|---|---|---|---|
| u20a | u20 normal, 600 s, route v4 (boot e30ea7bb) | u19b's words + `BC5_0451_OBJ_DUMP=1` + the private slots word | **failed** at C1 in guest-2 and guest-7, the same two r8 values; GPU lines 0 -> 0 |

What u20a shows:
- **The object and its array are right.** For both threads the holder still held the object at the crash. The
  arrays lie in archive D's loaded data (0x860b7203f0, count 5; 0x860b85c058, count 3). Their elements are
  pointers.
- **The loop ran past its count.** r8 was element 5 of 5 in one thread and element 16 of 3 in the other, so both
  walked into the raw bytes after the array (floats and ASCII, the bytes u11b matched to the file).
- **Why: the saved end was overwritten by a return address.** In both threads the slot that holds the array's end
  held an address inside the crashing function itself (private note). That is the return address of the patched
  `mov rcx,qword ptr fs:[0]` just before it. The main program's fs:[0] loads are patched at load time (KL02, from
  KytyPS5 dfec14a) into `48 E8 rel32; 48 89 C0`, a call of the TLS handler, and the call writes its return address
  at [rsp-8], the first qword of the guest's red zone. KL01 makes the stubs step over the red zone, but only after
  the call has written it. On the PS5 the load writes no memory. The function keeps its loop end at [rsp-8] across
  that load, so the end becomes a code address, and the loop runs on until it meets a non-pointer.

Item 3 of the GO (an 8-byte shift in the read): not needed for this crash. u11b already matched the bytes at both
r8 addresses to archive D at the requested offsets (the file through bc5-mount), and BC5 reads the host file at the
title's offset with no header adjustment (`ReadHostFileToGuest(host_path, command.file_offset, ...)`). Item 2 (BC5
out-structs) is set aside: the 8-byte disagreement it was meant to explain does not exist.

### The fix ts451; run u20b

Build u20b = u20 + `mkts451l.py` (runtimeLinker.cpp, normal and lean). Normal `502d0edc`, lean `c71b11bb`.
- `BC5_0451_TLS_NOPUSH=1` (default off): each patched fs:[0] load becomes `48 E9 rel32` (a jump) and a 3-byte nop.
  The jump goes to its own trampoline in a 4-MiB region after the TLS handler (the main program's mapping grows only
  with the switch on). The trampoline runs `lea rsp,[rsp-0x80]`, a call of the same handler or register stub,
  `lea rsp,[rsp+0x80]`, and a jump back. The call's return address now lands below the red zone, and lea writes no
  flag.

| run | build | words | result |
|---|---|---|---|
| u20b | u20b normal, 600 s, route v4 (box time 22:20:32, boot e30ea7bb) | u20a's words without the count watch and self-test, + `BC5_0451_TLS_NOPUSH=1` | **failed, GPU:** no C1 crash. The title presented to about 128 s (22-29 flips/s) and showed its loading artwork at 120 s (screenshots `~/bc5-data/priv/t4/222031`). At 22:22:40 gfxhub page faults began (client TCP, rings 24 and 40, vmid 6) at addresses such as 0x1bd500002000 and 0x4000c003a000. At 22:22:51 gfx_0.0.0 and several compute rings timed out, comp_1.1.1's reset failed, and gpu-watch rebooted the box. Record `~/bc5-data/captures/faults/20261205-222251-u20b`, devcoredump `~/bc5-data/captures/devcoredump/20261205-222251-devcd1.txt` |

What u20b shows:
- **The fix removes C1.** 1,024 or more fs:[0] loads were patched to trampolines. For the first time since u10a the
  title went past the 111-115 s crash point and presented to its loading screen.
- **A new failure follows:** GPU page faults from shader memory access at addresses that do not look like any
  mapping (10 faults at 22:22:40, vmid 6, rings 24 and 40, client TCP). 11 s later the hang has the u6a/u10c signs
  (F956): gfx_0.0.0 times out, its reset succeeds, then the CPG fault at 0xfe0011000 (vmid 0, status 0x00040D52), then
  compute ring timeouts and a failed reset. (The report to the top first said it was not that hang; the record was read
  again: corrected.) New against u6a/u10c are the TCP faults before it. Not yet known: whether
  it is the next title-side effect of a BC5 difference, or a GPU-side bug the title now reaches. The run stops
  here, per the one-failure rule. The new boot (ca9d6acf, 22:23) is clean.

## Build u21: vf451 and ts451s; run u21a

The top's GO after u20b: put ts451 in the candidate kit; check that it covers every place KL02 patches, PRX code
included, and whether any other BC5 patch or thunk writes below the guest rsp; catch the TCP faults that came before
u20b's hang.

**The audit (read in the u20b sources, `loader/runtimeLinker.cpp`).**
- KL02 patches the main program only. PatchProgram runs the TLS scan only for a program that is not shared, and only
  the main program gets the TLS handler and, with the switch on, the trampoline region. So ts451 covers every patched
  load.
- A shared module keeps its `mov reg,qword ptr fs:[0]` as it is. On Linux fs is the host thread's, so such a load
  would read the host's TCB. ts451s counts them at load time: in u21a the five shared modules' code segments had
  **0** such patterns.
- No other site writes below the guest rsp. The only other rewrite of guest code is the `fs:[0x28]` store patch
  (nops, or `pop rbp; ret` at a canary-failure tail), which writes no stack. The PLT (`custom_call_plt`), the
  unresolved-import thunks and fa451's thunks are entered by the guest's own `call`, after which the stack below rsp
  is free. Linux signal delivery skips the red zone. So no other site needs a trampoline.

Build u21 = u20b's scripts + `mkvf451.py` (bc5LleAgc.cpp) + `mkts451s.py` (runtimeLinker.cpp). Normal `3a44b207`,
lean `fb72d23c`. (A first link failed: the definitions sat in the unit's own namespace; the entries are C-linkage
now.)
- `BC5_0451_VM_FAULT=1` (vf451, normal only): a thread follows `journalctl -k -f`, started with posix_spawn (no page
  table copy of the pinned memory). Per gfxhub fault: the page, vmid, IH ring, client and status; the GPU mappings
  below and above; the host mapping; the submits of the second before (libdrm ring, kernel seq, IB); the GPU unmaps
  of that second near the page. The AMM side comes from `KYTY_BC5_AMM_TRACE=1`, matched after the run.
- ts451s: with `BC5_0451_TLS_NOPUSH=1`, one line per shared module's code segment with its count of unpatched
  fs:[0] loads (normal only).

| run | build | words | result |
|---|---|---|---|
| u21a | u21 normal, 600 s, route v4 (box time 22:46:44, boot ca9d6acf) | route, `BC5_0451_AMM_SPLIT_RUN=1`, `BC5_0451_STALL_CATCH=1`, `BC5_0451_AR_CATCH=1`, `BC5_0451_CW_CATCH=1`, `BC5_0451_EXIT_CATCH=1`, `BC5_0451_TLS_NOPUSH=1`, `BC5_0451_VM_FAULT=1`, `KYTY_BC5_AMM_TRACE=1` (the C1 watches of u20b left out) | **failed, GPU hang:** no C1 crash (65,536 or more loads on trampolines). Presented to about 119 s at about 31 flips/s; the 120-s screenshot was black (u20b showed the loading artwork there). **No gfxhub fault before the hang** (vf451 followed the kernel log and saw none). At about 120 s sw451 found a job in flight 4.1 s (record `stall-20261205-224849-11000`), at 124.7 s BC5 ended the game with its timeout record (`faults/20261205-224852`, exit 86). 22:48:55 compute ring timeouts (resets ok); 22:49:05 gfx_0.0.0 timeout, reset ok, then the CPG fault at 0xfe0011000 (vmid 0); 22:49:15 the second gfx reset failed and gpu-watch rebooted the box (new boot ea11ecac). Record `faults/20261205-224915-u21a`, devcoredumps `20261205-224855-devcd1`, `-224905-devcd2`, `-224915-devcd3` |

What u21a shows:
- **The TCP faults are not the hang's cause.** u21a hung the same way without any. In u20b they came at 22:22:40,
  the moment the stalled jobs were submitted, so they are more likely a symptom of the same state than its start.
- **The hang is a stand-off between the gfx ring and every compute ring, the same in u20b and u21a** (sw451's heads):
  - The gfx ring's head, a dcb, waits for the 32-bit counter at 0x1055c00200 (a piece+52) to EQUAL a reference
    (WAIT_REG_MEM function 3): u21a ref 0x52a0, value 0x5236 (0x6a short); u20b ref 0x54de, value **0x551d, already
    past it**, so that wait can never be met.
  - Every compute ring's head (7 rings in u21a, 4 in u20b) waits (function 5, >=) for a label at 0x10042789xx to
    reach about 0xd33 (u20b 0xd8a/0xd8b), value 0. sw451 names that same gfx dcb as the labels' writer, later in its
    stream. One compute label had no writer in flight.
  - So the dcb can never pass its wait, and nothing on the compute rings runs. u6a's and u10c's hangs (F956) had the
    same kernel signs; sw451 did not exist then.
- Open: who writes the counter at 0x1055c00200, and why it misses (u20b) or never reaches (u21a) the value the dcb
  waits for. An equality wait on a counter several writers increment is met only if it is read at the exact value. If
  the console's writers are ordered, or the CP checks at each step, it is always met. Here the counter runs past.

The series stops here (one failure). BOX-LOCK empty; boot ea11ecac clean; 96 GiB free.

## Build u22: the hung wait's packets and the counter's writers (ct451); run u22a

The top's GO: test first whether the "equal" is BC5's decode, not the title's; then trace the counter's writers.

**The decode (read in the sources and the u21a records).**
- The stuck wait is in the title's own stream. The dcb's root (337 dwords) chains at dword 333 into a command ring the
  title keeps writing. Each piece there holds a RELEASE_MEM and then a WAIT_REG_MEM on the same 32-bit counter. Raw
  dwords of u21a's piece 0 (from the timeout probe's dump `ib-timeout-00003450-dcb-337.bin.piece-00`):
  - +40 `c0064900 00000528 20010000 55c00200 00000010 000052a0 00000000 00000000`: RELEASE_MEM, event 0x28
    (BOTTOM_OF_PIPE_TS) at EOP, DATA_SEL 1 (32 bits), value 0x52a0;
  - +52 `c0053c00 00000013 55c00200 00000010 000052a0 ffffffff 00000019`: WAIT_REG_MEM, control 0x13 = function 3
    (equal), memory space; reference 0x52a0, mask 0xffffffff, 32 bits;
  - +84: the next RELEASE_MEM, value 0x52a1. Later pieces repeat the pair for 0x52d2 to 0x52d6.
  So the title waits for its own end-of-pipe write. In ring order equal is always met, as on the console.
- **BC5 does not change the compare code.** The fourth title loads its own `fakelib/libSceAgc.sprx`, which wins over
  BC5's re-creation (bake R), so its code built these packets. BC5's re-created `sceAgcDcbWaitRegMem` and
  `sceAgcAcbWaitRegMem` (backend `src/reimpl/agc_dcb.cpp:755-763`, `agc_acb.cpp:481-486`) put the compare code into
  bits 2:0 unchanged, as AnyPS5 f145139 does (`libSceAgc/DcbFlow/src/Sync.cpp:24`). The backend filter passes or drops
  a WAIT_REG_MEM and never edits its control dword (`src/policy.cpp:566-580`). The cheap hypothesis is refuted:
  the equal is the title's.
- **The GPU runs copies of these pieces.** ip448 in u21a: "0 pieces run in place; copied: 6990 changed by the
  filter". The backend copies every called or chained IB at submit. sw451 and the timeout probe read the pieces from
  guest memory at the stall. So a counter value behind (u21a) or past (u20b) the reference can mean that the GPU ran
  other values than the ones in guest memory now: the title rewrote its ring after BC5's copy. Not shown.

Build u22 = u21 + `mkct451.py` (bc5LleAgc.cpp). Normal `b1e8ce08`, lean `035fba8c`. (The tag ct451 is also used by an
older AnyPS5 port line, `BC5_0451_AP_CONTENT`; this one's lines say "BC5_0451_CTR_WATCH" or "the value".)
- `BC5_0451_CTR_WATCH=<hex address>` (normal only):
  - at each submit, the packets of the job, as BC5 copies them, that write or wait on the address, with their values;
  - a 0.2-ms poller of the value (steps other than +1, a line per second);
  - the soft CP's CPU writes to it (cw107's hook);
  - at sw451's stall, the packets that differ in guest memory from what they were at their submit.

| run | build | words | result |
|---|---|---|---|
| u22a | u22 normal, 600 s, route v4 (box time 23:04:54, boot ea11ecac) | u21a's words without `KYTY_BC5_AMM_TRACE`, + `BC5_0451_CTR_WATCH=1055c00200` | **no GPU failure; the title did not finish loading.** It presented to 598.5 s at 30 flips/s (17,513 flip calls), with no GPU kernel line and no stall. From about 120 s to the end it showed its loading artwork with the GPU at 2-4 % (screenshots `~/bc5-data/priv/t4/230454`, the 585-s frame sent to the maintainer). ct451's 8,000-line budget ran out at 122 s of the run |

What u22a shows:
- **The counter up to 122 s:** 3,588 jobs touched it, all gfx dcbs. Each held RELEASE_MEM V and WAIT equal V pairs in
  order (V, V+1, ...). The value never went back, and the soft CP never wrote it. Steps of more than 1 between two reads
  0.2 ms apart are the normal case (several pieces run within 0.2 ms), so the poller's "not +1" lines are noise.
- **The run passed the point where u20b and u21a hung** (the counter was at 0x558d at 122 s; u21a hung at 0x52a0 and
  u20b at 0x54de). Not shown why. ct451 walks each dcb's whole chain after its submit, so it may have changed the
  timing. One clean run against two hangs does not separate chance from the catcher.
- **A new symptom:** loading did not finish within 600 s, although frames kept coming. Not yet looked at.

Not repeated, per the GO (one run).

## Build u23: the stale-copy detector, the in-place fix, the loading-stall catcher; runs u23a and u23b

The top's GO for u23: one build with three switches, then two runs. The hypothesis was this. On the PS5 the GPU
fetches a chained ring live, so the title may keep writing pieces it chained after the submit. BC5 copies every piece
the filter changed at the submit, so a copy can hold old words.

Build u23 = u22 + `mkpi451b.py` (the backend's `direct.cpp`, export `8b628407` -> `9116afa2`, in a private archive
`f8a01ea0`; the reference compile of the unpatched file equals the shared archive's member `51ed409a`; 0 warnings) +
`mkls451.py` (pthread, semaphore, eventFlag, eventQueue, fileSystem, libAmpr, videoOut, bc5LleAgc). Script
`build451v.sh` (build451u.sh with the archive step). Normal `e2b8c767`, lean `6675f47b`. Each switch is off unless "1":
- `BC5_0451_PIECE_DETECT` (pi451): each copied chained or called piece is kept as filtered. It is compared with guest
  memory at the job's fence (done or timed out), at its slot's reuse and at sw451's stall. One line per difference.
- `BC5_0451_PIECE_INPLACE` (pk451): a piece whose only edits are same-on-every-pass field rewrites gets them
  written into the guest's piece (compare-and-swap) and runs in place. Those rewrites are RELEASE_MEM event, DST_SEL and
  INT_SEL, EVENT_WRITE_EOP INT_SEL, and the DISPATCH ordered-append bit. Any other piece is copied, with the reason
  counted, and copied again from the new words just before the kernel call if the guest changed it.
- `BC5_0451_LOAD_STALL` (ls451, normal only): after the first presented frame with content, the catcher dumps once if
  60 s pass with no frame change and no file read, or 120 s pass with no file read. The dump holds every guest thread's
  sync call in flight (object, how long, waiters, last signaller), every other host thread's state, and the APR and AMM
  queue heads.

A first build (normal `be9af55b`, archive `468257ec`) also kept the root IB. Its first minute (run u23a-void, stopped
by me at about 60 s, log `u23a-void.log.zst`) filled the line budget with BC5's own reused 57-dword root buffers. The
root was taken out and the build redone.

| run | build | words | result |
|---|---|---|---|
| u23a | u23 normal, 600 s, route v4 (box time 23:48:27, boot ea11ecac) | u22a's words without `BC5_0451_CTR_WATCH`, + `BC5_0451_PIECE_DETECT=1`, `BC5_0451_LOAD_STALL=1` | **no GPU failure; loading did not finish.** Presented to 597.9 s at 30 flips/s (17,497 flip calls), no GPU kernel line. pi451: 64,369 copied pieces compared in 16,384 jobs, **4 changed after their copy** (below). ls451 dumped at 206.7 s after the first frame with content (below) |
| u23b | u23 normal, 600 s, route v4 (box time 23:59:32, boot ea11ecac) | u23a's words + `BC5_0451_PIECE_INPLACE=1` | **failed, GPU hang (F956's signs).** 00:02:25: gfxhub write faults from TCP at pages 0x0-0x6000 (vmid 5, IH ring 40, thread bc5-ring), and the CPG fault at 0xfe0011000. 00:02:29: sw451's stall. 00:02:36: gfx_0.0.0 timed out (reset ok), comp_1.1.0 timed out (reset failed), and gpu-watch rebooted the box (new boot e3cbd344). Records by hand: `faults/20261206-000225-u23b`, sw451's `stall-20261206-000229-164611`, devcoredump `20261206-000236-devcd1.txt`, log `u23b.log.zst`. Its first failure ends this run only |

What the runs show:
- **u23a's four late writes are all the same shape.** Each is piece 1 (depth 0, 58 dwords; at 0x104afe0170 twice,
  0x104c320170, 0x104bd40170). Four dwords in +53..+57 changed 0.4-0.9 ms after the copy, the first at +53 from
  0x00000000 to 0x80000000. +52 is a REWIND (op 0x59), so +53 is its VALID bit and +54..+57 the next 4 dwords. The
  title finishes a piece's tail (REWIND VALID and what follows it) after BC5 has copied it. These 4 jobs completed. This
  is the live-append pattern of the hypothesis, seen in 4 of 64,369 pieces, with no hang in that run.
- **u23b's hang is not a stale copy.** Up to the stall pi451 compared 20,021 copied pieces with none changed. The hung
  job is the gfx head dcb #5327, at its own WAIT_REG_MEM on 0x1055c00200 == 0xa208, with the value at 0xa207 (one
  behind; the writer is the RELEASE_MEM just before it in the same dcb). Its copies were compared when its 2-s fence
  wait timed out, about 2 s before the stall. That check prints only a difference, and printed none. (The stall then
  found no job with copies in flight. Next build: a line for a timed-out job's check even when equal.) The TCP write
  faults at pages 0x0-0x6000 came in the same second the dcb was submitted. A shader writing through a zero base would
  hold the bottom-of-pipe release, and so the equal wait. u20b had TCP write faults before its hang too (pages
  0x2db040002000-0x2db040004000); u21a had none.
- **The in-place fix did nothing in u23b.** pk451, at 4,096 jobs: 15,209 pieces, 0 in place, 0 written back, 0 copied
  again late; the longest filter-to-kernel-call time was 0.42 ms. No copied piece qualified for the write-back: the
  first edit of every changed piece is a dropped or replaced packet, not a field rewrite. Those are SET_UCONFIG_REG
  (0x79) in 11,188 pieces and REWIND (0x59) in 4,021. No copied piece changed before its kernel call either. So u23b
  ran the same GPU input as u23a; only its CPU timing differed (the reason scan and the late hash). Running pieces in
  place needs the uconfig writes and REWIND handled first. Their filter rules are the next thing to read.
- **The loading stall (u23a's dump):** APR queue 0 holds 15 buffers. Its head, cb 0x1005610ec0 at command 0 of 2,
  waits on counter 23 with compare 1 (">") against 0. The buffer right behind it, cb 0x10054374c8 at command 0 of 3,
  writes 1 to counter 23. The next one is a file read. So the head waits for a write that is queued behind it in the
  same queue, and no file is read after that: the same ordering deadlock as u9a (p451), now inside q451's single APR
  queue. Queues 1-7 and the AMM queue are empty, because q451 sends every APR buffer to queue 0 whatever its
  priority. The title's threads match this. The streaming and loader threads have waited 228-230 s on semaphores and
  event flags with no signal seen. Four Bink threads have waited 181-229 s on condition variables. The job pool's
  workers wait on their event flags, which are still set every frame. Frames kept changing because the loading
  artwork changes (screenshots sent to the maintainer); file reads stopped 120.6 s before the dump. (Waits shown "for
  18446744073.709 s" began after the dump took its time stamp: just begun.)

Open, for the top: (a) whether q451 should keep APR buffers in their priority's queue (the PS5's per-priority layout,
TODO(verify)), so that the counter writer behind the waiting head can run; (b) the uconfig and REWIND rules of the
filter, before any in-place run; (c) the TCP write faults at low pages before the u23b and u20b hangs.

## Build u24: per-priority APR queues, the REWIND continuation, the low-fault attributor; runs u24a-void and u24a

The top's decisions of 2026-12-06 for u24 were one build with each item behind its own switch, default off. Item
(b) was approved as the order-keeping continuation, because the dcb is copied inside the title's own submit call:
the writer of the tail is the submitting thread, so a CPU wait there would deadlock.

- **(a) pq451, `BC5_0451_APR_PRIO=1`** (`mkpq451.py`, libAmpr.cpp, lean too):
  - Under q451 each APR buffer goes to its priority's queue (AprQueueIndex), and AMM keeps its own queue.
  - Suppose a queue's front waits on a counter (e4 kind 1), and a later buffer of the same queue writes that counter.
    The front then moves to a held list, and the queue goes on. Held buffers are retried, oldest first, at every turn
    of the worker.
  - TODO(verify) against AnyPS5 32a3047b5d, which keeps one pending deque.
- **(b) rc451, `BC5_0451_REWIND_CONT=1`** (`mkrc451b.py` in the backend's direct.cpp, `mkrc451h.py` in the host):
  - A copied piece whose guest copy holds a REWIND without VALID gets an 11-dword hook at that REWIND: a WAIT_REG_MEM
    (PFP on GFX) on a BC5 word, then an INDIRECT_BUFFER chain to an 8-dword trampoline.
  - The word, the trampoline and the continuation share one 1-MiB pool buffer (GTT, uncached for the GPU, on every
    job's BO list).
  - A thread, bc5-rc451, polls VALID with a 5-500 µs back-off and logs once after 100 ms. Once VALID is set, it reads
    the tail and every piece the tail reaches, and filters each with the piece's own filter options. It then sets the
    IB pointers, writes the trampoline, fences, and opens the word.
  - A REWIND without VALID in the new pieces is handled the same way. A VALID that never comes keeps the GPU waiting.
  - A buffer returns to the pool only after the job's fence. At that point the copied sources are hashed again, so a
    tail that changed after the deferred copy is logged.
  - Pieces with a state block, or with the REWIND under a COND_EXEC, are not hooked; they are counted.
  - The host's opt.mapped now captures its mapping snapshot by value, which gives the same answers and keeps the
    snapshot alive for the continuation.
- **(c) tf451, `BC5_0451_LOW_FAULT=1`** (`mktf451.py`, normal only, needs vf451): at the first GPU fault below
  0x100000 in a second, it walks every job in flight. It lists each dispatch or draw with a V#/T#-shaped descriptor
  based below 0x100000, inline in the user data or one pointer deep.
- **pe451** (`mkpe451b.py`, with pi451): the check of a timed-out or stalled job always prints its result, "(all equal)"
  included.
- **Filter rules, report only:**
  - REWIND has no row in `pm4-policy.tsv`, so the default rule NOPs it.
  - SET_UCONFIG_REG passes register by register; only 0xc342-0xc343 (SQ_THREAD_TRACE_USERDATA_2/3) are dropped.
  - SET_UCONFIG_REG_INDEX (0x7a) passes whole.
  - Every WRITE_DATA to a register (DST_SEL 0) is dropped.
- **Build d/priv451u24** (`build451w.sh`, backend scripts mkpi451b, mkpe451b, mkrc451b; `u24.args` = u23.args +
  mkpq451, mktf451, mkrc451h):
  - first build: normal `4c3e6861`, lean `b148d064`, archive `49cfcc96`;
  - after the u24a-void fix: normal `a209277d`, lean `2e4de072`, archive `7f8556af` (export direct.cpp `426a0a0f`);
  - no warnings under the backend's -Werror.

| Run | Build, route | Words | Result |
|---|---|---|---|
| u24a-void | first u24 build, 600 s, route v4 (box time 00:50:34, boot e3cbd344) | u23a's words + `BC5_0451_APR_PRIO=1 BC5_0451_REWIND_CONT=1 BC5_0451_LOW_FAULT=1` | **void (my bug):** at 122 s the emulator ended (exit 65), with "Access violation: Read [0x4d]" in kyty_emulator. rc451's `at_finish` erased a record from the middle of its deque with `erase(it++)`, and a deque's erase invalidates every iterator: the loop then read a record's `seq_set` (offset 0x4d) through a null pointer. Before that, one REWIND was handled (VALID 875.6 µs after the copy). No GPU line. Log `u24a-void.log.zst`. Fixed (`it = erase(it)`) and rebuilt |
| u24a | u24 normal, 600 s, route v4 (box time 01:01:27, boot e3cbd344) | as u24a-void | **failed, GPU hang (F956's signs).** The last frame change was at about 80 s, and no frame presented after 2,994 flips. 01:03:22: the host's 2-s fence wait for the gfx dcb ring -1 seq 3000 timed out. pe451 says its 4 copied pieces were all equal to the guest's. 01:03:24: gfx_0.0.0 timed out (thread bc5-chainwd, signaled 54975, emitted 54978), reset ok, then the CPG fault at 0xfe0011000. 01:03:35: the second reset failed and gpu-watch rebooted the box. Records: by hand `faults/20261206-010324-u24a` (kernel lines, gpu-watch); log `u24a.log.zst`; no devcoredump was saved |

What u24a shows:

- **No REWIND was hooked before this hang.** rc451 logged no handled REWIND and no record waiting for VALID. pi451 saw
  no copied piece change after its copy (0 of all compared). So this hang ran with no late-written tail on the GPU at
  all: the REWIND tail is not this hang's cause.
- **No TCP fault came before the hang.** There was no gfxhub fault below 0x100000 (as in u21a), so tf451 did not fire.
  The low-page TCP writes of u23b and u20b are not a condition of the hang.
- **No APR lift happened** (pq451 logged none) before the hang at about 100 s. u23a's loading stall came at 206 s, so
  (a) was not reached.
- **sw451 printed nothing** for the hung dcb (it did in u23b), and BC5 wrote no fault record: the box went down
  13 s after the fence timeout.
- The hang is F956's, with every listed candidate excluded in this run: stale copies (pe451: equal), REWIND tails
  (none), and low-page TCP writes (none). The open question stays the one of item (17): why the gfx head dcb's equal
  wait on its own RELEASE_MEM value is not met.

## Where the CP stops: the devcoredumps decoded (offline, item 17 of F956)

The top's order after u24a: no run; decode the devcoredumps, name the packet each CP stands on, decode the hung gfx
piece, look for a second writer of the counter and for a cross-ring cycle. Tools in `cp451/` (offline; their inputs
are private and cited by path only).

**Inputs.** Devcoredumps `~/bc5-data/captures/devcoredump/20261205-222251-devcd1` (u20b, gfx timeout),
`20261205-224855-devcd1` (u21a, compute timeout, 22:48:55), `-224905-devcd2` (u21a, gfx timeout, 22:49:05),
`-224915-devcd3` (u21a, after the first reset; its gfx ring state is already mangled, rptr 0x300 past wptr 0x200),
`20261206-000236-devcd1` (u23b, gfx timeout). The timeout probe's dumps of the hung dcb's pieces, read from guest
memory at the host's fence timeout: `~/bc5-data/captures/play-20261205-2220/gc/` (u20b, dcb probe 3526, 282 pieces),
`play-20261205-2246/gc/` (u21a, probe 3450, 350 pieces), `play-20261205-2359/gc/` (u23b, probe 5326, 360 pieces), each
with its `.pieces.txt` and the `rr-*` roots of the last jobs. A probe or `rr` number is the job number minus 1.

**How the IB address maps to a piece.** The job's slot holds the 344-dword root IB, then each chained piece at the
next offset rounded up to 8 dwords (direct.cpp `submit_impl`, `(n + 7) & ~7`; no sr439c block or cs439 room in these
runs). The root IB in each dump ends with the chain to slot + 0x560 (dword 344). On a chain, CP_IB1_BASE takes the
chained piece's address. In all three gfx dumps CP_IB1_BASE falls exactly on a piece start by this rule, which
supports it. CP_IB1_CMD_BUFSZ equals that piece's size each time; CP_IB1_BUFSZ reads as the dwords still to fetch
(TODO(verify): both meanings are read from these dumps only).

**The gfx CP, per hang:**

| Run | CP_IB1_BASE | Piece (guest address, size) | Fetched | The packet at the piece's head |
|---|---|---|---|---|
| u20b | 0x100a00009b40 | 122 (0x104b760100, 18 dw) | all | dword 4: WAIT_REG_MEM function 5 (>=), memory, label 0x10042787e0, reference 0xd8b; then only the chain |
| u21a | 0x101a00006dc0 | 79 (0x104af40100, 594 dw) | 528 of 594 | dword 4: WAIT_REG_MEM >= on label 0x1004278d40, reference 0xd34 |
| u23b | 0x100500006640 | 29 (0x104c8c0100, 262 dw) | all | dword 4: WAIT_REG_MEM >= on label 0x1004278c80, reference 0x147a |

Each of these waits is bracketed by SET_UCONFIG_REG 0xc342 (SQ_THREAD_TRACE_USERDATA_2/3 markers, which the filter
drops), as is every wait in the title's stream. In u20b the piece holds nothing but this wait and its chain, so the
gfx CP stands on it. In u21a and u23b the wait at dword 4 is the first packet that can hold the CP; the PFP's
header trail in u21a's devcd2 starts with 0xc0053c00 (WAIT_REG_MEM).

**sw451's position was wrong.** sw451 and the timeout probe named the first wait in the chain whose CPU-read value
is unmet: piece 0, dword 52, the counter at 0x1055c00200 equal to a reference. The CP was far past it. In u20b the last
equal wait before piece 122 is piece 120's, on 0x1055c00200 == **0x551d**, which is exactly the value sw451 read at
the stall. So u20b's "counter past the reference" is the CP having passed the equal waits up to 0x551d in order:
**no second writer is needed or seen.** In u23b the CP had passed piece 27's equal wait at 0xa21a, while sw451 read
0xa207 about 7 s before the gfx timeout; the dcb was still moving then, slowly. The counter is not where F956 stops.

**The compute heads (HQD registers, mapped to BC5's rings by their IB sizes):** BC5 ring k is kernel ring
comp_1.((k+1) mod 4).((k+1) div 4) in these dumps (inferred from the sizes of each ring's job; TODO(verify) in the
module's ring list).
- u20b (gfx-timeout dump): ring 0, job #3523 (15,424 dwords), runs (IB read pointer 0x1822); ring 1, #3524, at root
  dword 71: WAIT >= 0xd8a on 0x1004278920, whose writers are rings 0 and 3, both running; ring 3, #3526, runs; **ring 4,
  #3528, at root dword 6: WAIT >= 0xd8b on 0x10042787c0**; ring 2 (#3525) and ring 5 (#3529) at root dword 6, waiting on
  0x1004278780, which the dcb writes in piece 153, not yet reached. (sw451 had placed ring 4 at dword 71; the HQD says 6.)
- u21a (compute-timeout dump, 22:48:55): rings 0, 1 and 6 show their IB read pointer at root dword 6, and all 7 rings
  hold one job at their head: the 7 acbs of frame 0xd33 (#3443-#3449), each at its first WAIT >= 0xd33, on labels
  0x1004278d20, d60, da0, de0, e20, ea0 and f60.
- u23b: the heads are inside their IBs (not at dword 6); without their roots captured they are not named.

**The hung gfx piece, from the previous wait to the stuck one (u20b).** The gfx wait at piece 122 needs label
0x10042787e0 >= 0xd8b. Its writer is ring 4's acb #3528, at its root dword 59, after its own wait at dword 6 on
0x10042787c0 >= 0xd8b. **That label is written by this same dcb, piece 102 dword 202 (RELEASE_MEM bottom-of-pipe, value
0xd8b), and the gfx CP has passed it:** after it come piece 102's equal waits on 0x1055c002a0 (0x94 to 0x97) and the
equal waits on 0x1055c00200 (0x5519 to 0x551d, pieces 104 to 120), all passed, with 4 draws or dispatches between.
Bottom-of-pipe releases on one ring complete in order (TODO(verify): the CP's EOP queue order), so the write of 0xd8b
to 0x10042787c0 had completed before 0x551d was seen. Yet ring 4's CP still waits for that label to reach 0xd8b.
- u21a's piece 79: the wait on 0x1004278d40 >= 0xd34, then 9 dispatches, then RELEASE_MEM / equal WAIT pairs on
  0x1055c002e0 (0xf to 0x12) with ACQUIRE_MEM after each. Its writer is ring 6's acb #3457 (frame 0xd34), which sits
  behind ring 6's head #3449, which waits on 0x1004278f60 >= 0xd33 with no writer anywhere in the captured jobs (dcb,
  all 15 acbs). The dcb's piece 13 writes 0xd34 to d20, d60, da0, de0, e20, ea0 and fa0, which would release the other
  six heads, but not f60.

**Item 3, a second writer of 0x1055c00200:** none. u22a's ct451 saw 3,588 jobs touch it up to 122 s, all gfx dcbs,
each with RELEASE_MEM V / WAIT == V pairs in order. The u20b and u23b readings above need no other writer. At each of
the three stalls exactly one dcb was in flight (sw451's job lists: u20b #3527, u21a #3451, u23b #5327). BC5 sends
every dcb to the one kernel gfx ring (`req.ip_type = AMDGPU_HW_IP_GFX`, `req.ring = 0`, direct.cpp `submit_impl`), so two
dcbs in flight would run in order on gfx_0.0.0, never side by side.

**Item 4, a cycle:** not in the command streams. In u20b the order is satisfiable (gfx writes 0x87c0, ring 4 passes,
ring 4 writes 0x87e0, gfx passes), and the gfx side of it has run. The stand-off is: **a compute CP does not see a
label value that the gfx CP has already released.** In u21a the stand-off also has a writer missing for ring 6's head.

**Two more facts from the dumps:**
- **In u21a the gfx ring was empty at the compute timeout.** devcd1 (22:48:55) shows gfx rptr == wptr (0x200) and the
  gfx CP idle; devcd2 (22:49:05) shows one job more (wptr 0x300) at piece 79. BC5 had submitted the dcb at 118.18 s of
  the run (22:48:42), with no CS dependency of its own (rd450 off, `BC5_0450_RING_DEPS=0`; ho430's F4 fences 0;
  `BC5_DIRECT_RING_DEPS` unset). So the kernel held the dcb off the gfx ring until the compute rings were reset. A
  kernel-side dependency on the stuck compute jobs (the shared VMID's flush, or a page-table update fence) is the
  candidate (TODO(verify): amdgpu_ids.c / amdgpu_vm.c of this kernel; F948 was a page-table update holding compute jobs
  behind a dcb).
- **The labels read 0 from the CPU** in u20b and u21a, for every label sw451 read, and k1r's read-only zero pieces (13,
  at 0xf0... and 0xfa...) do not cover the label page: it lies in an ordinary writable 1-GiB mapping (0x1000000000,
  layout-mappings of `faults/20261205-224852`). Every RELEASE_MEM label write of the title has DST_SEL 1 (TC_L2); with
  `BC5_0448_REL_L2=0` (the default since F949) BC5's filter gives data-writing releases DST_SEL MEM. The counter page
  (another BO, 0x104c900000) reads its current value from the CPU; the label page does not. Not settled offline:
  whether the label writes land in memory at all, and what the compute CP's poll reads.

**Reading.** The F956 hang is a compute CP that does not see a label value the gfx ring has released (u20b: shown in
order; u21a: one head with no writer seen, and the dcb held off the ring), followed by the gfx ring waiting on that
compute ring. The PS5 guarantees that a bottom-of-pipe RELEASE_MEM to TC_L2 on the gfx ring is seen by a compute
queue's WAIT_REG_MEM on the same address once it completes. BC5 changes the release's destination to MEM (rm448),
runs the title's labels through a guest BO whose CPU view stays 0, and in u21a the kernel held the dcb behind the
stuck compute jobs. Which of these breaks the visibility is the next question; none is shown yet.

## Build u25: GPU view, start marks, writer ledger, alias round trip; runs u25a-void, u25a-void2, u25a, u25b

The top's GO for u25 (2026-12-06): items a-d of the decode's proposal plus (e), a label-page alias check. One backend
script, `mkgp451b.py` (direct.cpp after mkpi451b, mkpe451b, mkrc451b), and one host hook, `mkgp451h.py` (sw451's stall
calls `bc5_gp451_stall`). Every word is off unless "1"; the host call is normal only.
- (b) sm451 `BC5_0451_START_MARK`: two WRITE_DATAs of BC5's job id in each job's prologue (its top, its end), one
  word pair per ring in a BC5 page.
- (c) wl451 `BC5_0451_LEDGER`: every label write (RELEASE_MEM with data, WRITE_DATA of 1-2 dwords, COPY_DATA and
  ATOMIC_MEM to memory) and memory wait in BC5's own copy of each job (prologue and pieces, after the filter); per
  address the last 8 writers. Not seen: the tails rc451 builds later.
- (a) gp451 `BC5_0451_GPU_VIEW`: at a stall a BC5 job copies each page holding a wait of a job in flight (up to 8)
  twice, COPY_DATA SRC_SEL TC_L2 (2) and SRC_SEL memory (1) (Mesa sid.h 0866ae7); each wait is shown under the CPU
  view, the GPU L2 view and the GPU memory view. Full lists in `~/bc5-data/captures/faults/gp451-<time>-<pid>-<n>.txt`.
- (e) al451 `BC5_0451_ALIAS`: on a spare 32-byte slot of a label page (a page a job waited on and a RELEASE_MEM wrote;
  the first four, and at a stall), the CPU writes magic A, the probe job reads A (L2 and memory) and writes magic B
  (WRITE_DATA DST_SEL 5, WR_CONFIRM), the CPU reads B; both words go back to 0. Beside it the page's backing: the CPU's
  (/proc/self/maps inode and offset) and the GPU's (BC5's map: memfd inode, import offset + BO offset).

Builds (kit u1 base, d/priv451u25; u24.args + mkgp451h.py; BE `mkpi451b.py mkpe451b.py mkrc451b.py mkgp451b.py`):
- first: direct.cpp `4f52add1`, archive `23ace9c0` (0 warnings), normal `d716b389`, lean `f7b6b425`;
- after u25a-void2: the probe on an index of BC5's context (below): direct.cpp `e7407280`, archive `ddc7d7f8` (0
  warnings), normal `c0ba028b`, lean `96bf2e03`.

Words: u24a's (`KYTY_BC5_INPUT_CMD=route451.cmd BC5_0451_AMM_SPLIT_RUN=1 BC5_0451_STALL_CATCH=1 BC5_0451_AR_CATCH=1
BC5_0451_CW_CATCH=1 BC5_0451_EXIT_CATCH=1 BC5_0451_TLS_NOPUSH=1 BC5_0451_VM_FAULT=1 BC5_0451_PIECE_DETECT=1
BC5_0451_LOAD_STALL=1 BC5_0451_APR_PRIO=1 BC5_0451_REWIND_CONT=1 BC5_0451_LOW_FAULT=1`) + `BC5_0451_GPU_VIEW=1
BC5_0451_START_MARK=1 BC5_0451_LEDGER=1 BC5_0451_ALIAS=1`; u25b also `BC5_0448_REL_L2=1`.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u25a-void | first u25, 600 s, route v4 (box time 04:09:09) | u25a's | **void (my bug):** the probe chose compute index 10, the highest bit of available_rings 0x7ff, and every submit there gave -22. Stopped at about 50 s. Log `u25a-void.log.zst` |
| u25a-void2 | first u25 (04:10) | + `BC5_0451_GP_RING=9` | **void (my bug):** index 9 gave -22 too. The context takes compute indices 0..7 only (BC5's `kComputeRings`; the per-context entity count of amdgpu_ctx.c, TODO(verify) the line). Stopped; the probe now takes the highest index BC5 has not submitted to, else 7, and runs behind BC5's jobs on it. Log `u25a-void2.log.zst` |
| u25a | rebuilt u25 normal, 600 s, route v4 (04:18:50) | as listed | **failed, GPU hang (F956's signs)** at about 160 s. 04:21:32 sw451's stall and gp451's dump (`faults/gp451-20261206-042132-26223-1.txt`, heads `faults/stall-20261206-042132-26223`). 04:21:38 comp_1.2.0 (BC5 ring 1) timed out, then gfx_0.0.0, then the CPG fault at 0xfe0011000; second reset failed; gpu-watch reboot. Record `faults/20261206-042136`; no devcoredump saved; log `u25a.log.zst` |
| u25b | rebuilt u25 normal, 600 s, route v4 (04:24:40, the fresh boot after u25a) | + `BC5_0448_REL_L2=1` | **failed, GPU hang (F956's signs)** at about 116 s. 04:26:33 sw451's stall; 04:26:39 gfx_0.0.0 timed out (25993/25994), the CPG fault at 0xfe0011000, second reset failed, reboot. Record `faults/20261206-042639`, `faults/quick-4828.txt`; gp451's dump has its marks only (below); no devcoredump saved; log `u25b.log.zst` |

**The alias result: no alias.** In u25a (and u25b's first use) every round trip passed both ways: the CPU wrote A,
the GPU read A through L2 and from memory, the GPU wrote B, the CPU read B. The pages were 0x1055c00000 (the counter
page), 0x1004278000 and 0x1004279000 (the label pages of item 21), at their first use and again at u25a's stall. The
CPU and the GPU name the same backing for each page (memfd KytyDirectMemory, the same inode, the same offset).

**GPU view against CPU view at u25a's stall.** On all three pages the CPU, the GPU's L2 and the GPU's memory hold the
same words (0 words differ; 287 and 178 nonzero words on the label pages). So item 21's "the labels read 0 from the
CPU" does not hold at a live stall: those reads were taken when the stall was already being torn down (TODO(verify)
when). Each waited label has one value in all three views.

**Started marks (u25a).** Every ring's last job began and ended its prologue (gfx #4537 seq 4472; ring 0 #4544,
ring 1 #4545, ring 2 #4535). No job was held off its ring by the kernel.

**The standing waits and their writers (u25a).** Two jobs were in flight:
- gfx dcb #4537 (seq 4472, 218 memory waits). Its 88 equal waits on 0x1055c00200 (refs up to 0x72f2) are all past:
  the counter reads 0x72f9 in every view. The ledger's last 8 writers of the counter are this job's own RELEASE_MEMs
  (0x72eb-0x72f2, pieces 188-214). Who wrote 0x72f3-0x72f9 is not in BC5's copies (rc451's tails are not scanned).
  The job's last wait (#217, piece 215 +8) is **rc451's own continuation hook** (its pool word, 0x120000000000 == 1).
  pi451 found that piece's REWIND VALID set (0 -> 0x80000000) at the job's 2-s timeout. rc451 printed no build or
  "no VALID" line for it. The pool page is not one the probe could read (not a title mapping).
- compute #4545 on BC5 ring 1 (seq 29) waits 0x1004278b60 >= 0x116d (0x116c in all views). No job BC5 sent ever
  wrote 0x1004278b60 (the ledger held 198 addresses, none skipped). Its pairs (0x...d40, d80, ...) were written
  0x116c then 0x116d by ring 0/1 jobs 4.2 s before. This is the ring that timed out first (comp_1.2.0).

**u25b (REL_L2=1).** The gfx dcb #3108 (seq 3052) began its prologue but did not end it: the start mark is #3108, the
end mark #3107. So the CP stands inside BC5's own prologue (the submit gate, sg448), not in the title's commands; sw451's
"wait on 0x1055c00200 == 0x4636 (0x4635)" is its usual first-unmet guess. The game thread was blocked on a host mutex
in `Direct::chain_submit` (from `chain_end`, its submit call), so the gate, which opens when that call returns or at its
first CPU wait, never opened. The thread holding the mutex is not in the record (the stack dump is cut off). gp451's
stall output stopped after the marks; why is not known (6 s later the fault record ended the process). So u25b gives
no GPU view at its stall. With REL_L2=1 the hang came earlier and at another place.

**Reading.** The alias hypothesis is refuted, and so is "the labels read 0". Two concrete leads:
(1) u25a: the gfx job stands at rc451's hook after the title set VALID, and the compute head waits for a label no
copy wrote, which a tail behind that hook may write (rc451 is u24's catcher-fix, on in these runs; F956 hangs came
before it too, with REWIND NOPed by the filter). (2) u25b: a BC5-side stand-off between the submit gate and a host
mutex held across a GPU wait (holder not shown). Each arm ended at its first failure.

## Build u26: rc451 state log, chain-lock holder and thread stacks, held-part scan; run u26a

Build d/priv451u26 (u25 + `mkhp451b.py` in the backend, `mkhp451h.py` in the host unit): normal `e2489a05`, lean
`229ff9cc`, direct.cpp `150f645e`, archive `c4315f66` (backend 0 warnings). Switches, each off unless "1":
- rl451 `BC5_0451_RC_LOG`: each rc451 pool buffer keeps its last 8 events (registered, seq known, VALID seen, built,
  freed at the fence, fence before VALID); each record counts its polls; at sw451's stall every record and busy
  buffer is listed with its pool word and its REWIND's VALID read then.
- mo451 `BC5_0451_MUTEX_OWNER`: each chain slot records its flush_mu holder (tid, since when, close reason, depth) and
  its last waiter; at the stall every slot's mu/flush_mu holders (glibc's `__owner`, read without the lock) and the
  global locks' holders are printed, and the qk439 spawner writes every thread's user stack (eu-stack), name, wchan
  and kernel stack to `faults/mo451-<time>-<pid>-<n>.txt`. Runs first in the stall hook.
- hp451 `BC5_0451_HELD_SCAN`: the standing labels (sw451's and each live job's first unmet wait) are looked for in
  every open chain's unsent buffer, the queued APR/AMM buffers, and rc451's unbuilt tails and built images (IBs
  followed to depth 4).

The build ran in the foreground over ssh (about 3 min); the run's end was waited on through its systemd unit.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u26a | u26 normal, 600 s, route v4 (05:00:17) | u25a's + `BC5_0451_RC_LOG=1 BC5_0451_MUTEX_OWNER=1 BC5_0451_HELD_SCAN=1`, REL_L2 default | **failed, GPU hang (F956's signs)** at about 140 s. 05:02:34 sw451's stall and all three catchers; 05:02:40 gfx_0.0.0 timeout (34219/34221), gfxhub fault, comp_1.1.1, comp_1.0.1, comp_1.2.0 timeouts; 05:02:51 gfx reset failed, gpu-watch reboot. Records `faults/mo451-20261206-050234-6979-1.txt`, `faults/gp451-20261206-050236-6979-1.txt`, `faults/stall-20261206-050236-6979/heads.txt`, `faults/20261206-050237`; log `u26a.log.zst` |

**rc451 (rl451): no missed build.** Five records at the stall. Every hook whose REWIND had VALID set was built
0.0-1.7 ms after VALID was seen (#6-#9, gfx seq 4071 and 4072, word 1). The one unbuilt hook (#10, buffer 4, nest 1
of the gfx job seq 4072 that had not begun) still has VALID clear (9,714 polls). Buffer reuse is in order: each busy
buffer's events show its earlier record freed at seq 4070's fence before the next registration. So u25a's "missed
build" is not shown again, and the gfx head is not at an rc451 hook this time.

**Chain locks (mo451): no stand-off in u26a.** One chain slot (the game thread). Its mu and flush_mu were free, no
open chain, no waiter, f16 phase 0. g_chains_mu, g_pl_mu, g_qk_mu free; g_dev_mutex held by the completion thread,
which was already in BC5's timeout record (`recover_after_timeout` -> `fr412_record_and_exit`). The game thread
slept in `SubmitEopFlip`. Host threads that were blocked:
- the presenter thread (GpuState) in `FramePool::Acquire` -> `vkWaitForFences`, a frame of the Vulkan path, which
  runs on the same hung gfx ring;
- a title thread in `TlsGetAddr` -> `AllocateGuestRuntimeMemory` -> `GpuResourceManager::UnmapMemory` ->
  `GpuState::SendCommandSync`, queued behind that presenter, holding the guest memory lock;
- an APR worker in `RunOrderedAprCommands` -> `KernelMunmap`, waiting for that memory lock.
That chain hangs off the hung gfx ring; this record does not show which came first.

**Held parts (hp451): nothing unsent writes a standing label.** Six standing labels: the counter 0x1055c00200 and five
compute labels in page 0x1004278000. No open chain; no queued APR/AMM buffer writes any of them. Their writers are all
in jobs BC5 sent: the gfx dcb seq 4071 (#4131, the gfx head) releases 0xfd9, the next gfx dcb seq 4072 (#4135, not
begun) releases 0xfda (also in rc451's built image #9). The heads: gfx #4131 stands at piece 1 +52 on
0x1055c00200 == 0x65a3 with the value 0x65a2 in all three views; heads.txt names #4131 itself as the writer. Compute
ring 2 waits on 0x1004278b60 >= 0xfd9 (from #4131 later); rings 0, 1, 3, 4 wait for 0xfda (from #4135). So u26a is the
item-17/18 shape with no BC5-held part: the gfx dcb does not pass its own bottom-of-pipe release-then-equal-wait near
its start, and every compute ring waits behind it.

Reading: of the three u26 leads, the rc451 build and the chain-lock stand-off are not present in this hang, and no
unsent BC5 part holds a writer. Open: why the gfx dcb's own release before piece 1 +52 does not land (the work before
it in the pipe), and whether the APR worker blocked behind the TLS unmap ran a command the GPU needed (not shown).

## u26a re-read: the gfx CP stood inside rc451's pool

BC5's own timeout record of u26a (`faults/20261206-050237/quick.txt`, bc5-gpu-hang-quick v5, 05:02:33, before
sw451's stall) has CP_IB1_BASE 0x1200_00100240: rc451's pool buffer 1, record #7's continuation of gfx seq 4071, and
CP_ME_HEADER_DUMP's newest entry is 0xc0053c00, a WAIT_REG_MEM. gp451's wait list does not hold rc451's images, so
its "piece 1 +52" was again only the first wait the CPU read as unmet (as in F956 item 21). rc451 had also reported
three earlier continuations with a copied piece that the title changed afterwards.

## Build u27: rc451's copies and layout at a stall, gfx wave dump; run u27a

Build d/priv451u27 (u26 + `mkrs451b.py` in the backend, `mkwv451h.py` in the host unit): normal `ab950801`, lean
`6d0b7455`, direct.cpp `6a24418a`, archive `8c02088b` (backend 0 warnings). Switches, each off unless set:
- rs451 `BC5_0451_RC_STALE=1`: each continuation keeps the guest words it copied and its pool layout; at the stall
  `faults/rs451-<time>-<pid>-<n>.txt` lists per built record the pieces (pool address, size, source), every piece
  the guest changed since the copy (first changed dwords, old and new), and every memory WAIT_REG_MEM of the image with
  its value now. That file holds the title's command words and stays private.
- rt451 `BC5_0451_RC_SETTLE_US=N`: a candidate only (rc451 builds N us after it first sees VALID); not used in u27a.
- wv451 `BC5_0451_WAVES=1`: at the end of the stall hook, `sudo -n /usr/bin/umr -O halt_waves -wa gfx_0.0.0` (the one
  wave-dump form in the box's sudoers list for sessions; a non-halting form is not in it) into
  `faults/wv451-<time>-<pid>-<n>.txt`. mo451 no longer reads kernel stacks (that used `sudo -n /usr/bin/sh`, not a
  session's sudo).

| Run | Build, time | Words | Result |
|---|---|---|---|
| u27a | u27 normal, 600 s, route v4 (05:16:54) | u26a's + `BC5_0451_RC_STALE=1 BC5_0451_WAVES=1` | **failed, GPU hang (F956's signs)** at about 145 s. 05:19:14 sw451's stall; 05:19:16-19 mo451, rs451, rl451, wv451 (1.6 s), gp451; 05:19:23 gfx_0.0.0 timeout (33768/33771), reset, reboot. Records `faults/20261206-051920` (quick.txt), `faults/rs451-20261206-051918-6562-1.txt`, `faults/wv451-20261206-051918-6562-1.txt`, `faults/mo451-20261206-051916-6562-1.txt`, `faults/gp451-20261206-051919-6562-1.txt`; log `u27a.log.zst` |

**Where the CP stands (u27a).** quick.txt: CP_IB1_BASE 0x1200_00300240 (rc451 buffer 3, record #10, nest 3 of gfx
seq 4217, its piece 3: 3,457 dwords from the title's 0x104b222d9c), CP_IB1_BUFSZ 0x216 (534 dwords left to fetch),
ME header newest 0xc0053c00 (WAIT_REG_MEM). The image's memory waits from piece 3 on are equal waits on the counter
0x1055c00260 for 0x138, 0x139, ... (now 0x137 in the CPU view), each the title's bottom-of-pipe release-then-wait. So
the CP stands at the wait for 0x138 or a later one: an end-of-pipe release before it has not landed, because work
ahead of it in the pipe has not finished. Of rc451's 120 copied pieces, one changed after the copy: record #7's piece
70, where the title set its REWIND's VALID and wrote the INDIRECT_BUFFER after it. That REWIND is record #8's own hook
(rc451 handled it), so it is no stale copy.

**The waves (u27a).** 672 waves on the gfx ring, all HW_ID2 0x06000006 (VMID 6; the rest of the field
TODO(verify)), none at a barrier (STATUS bit 12 clear; bit layout TODO(verify), the next dump uses umr's "bits" form).
Nearly all stand in one shader's code at 0x106d9693f4-0x106d969d50: 322 at 0x106d969cb0, 194 at 0x106d9693f4, 70 at
0x106d969cc8, 20 at 0x106d96940c, the rest within 0x200 of these; 6 more in another shader at 0x1071a11ee0 (an
s_waitcnt). 554 of the 672 have EXEC 0. The instruction words at the hot PCs are VOP3 (0xd548....), SOP2
(0x876a6a..) and SOPP (s_cbranch at 0x...9cd8), a loop shape (TODO(verify) the decode). 130 waves hold, in s[72:75]
or s[32:35], a buffer descriptor with base 0x1004279fa0 (stride 0x20, 0x20000 records), in the label page area of the
compute labels (0x1004279000). umr could not read the shader code (the title's memory is system memory it cannot
reach), so the loop's load and its address are not decoded yet.

Reading: the gfx hang is in a shader. One shader's waves stand in a loop and are not at a barrier, and some of them
hold a descriptor into the compute labels' page area. A spin on a label a compute ring writes is the leading reading
(not shown: the loop's code and the address it reads).

## Build u28: wave code, SGPR pointers, programs, queue-to-ring map; run u28a

Build d/priv451u28 (u27 + `mkcx451b.py` in the backend, `mkcx451h.py` in the host unit): normal `656e53bd`, lean
`3a1956d8`, direct.cpp `62e4ac62`, archive `1130c415` (backend 0 warnings). With `BC5_0451_WAVES=1`:
- wv451 runs umr's decoded form, `sudo -n /usr/bin/umr -O halt_waves bits -wa gfx_0.0.0` (in the sessions' sudoers list;
  halting).
- cx451: the emulator reads umr's file and writes `faults/cx451-<time>-<pid>-<n>.txt` (private: title shader code and
  data). It holds, per distinct wave PC, the code 0x400 bytes before to 0x200 after, read from the guest, and the
  program that SET_SH_REG gave in rc451's images (stage from the register; TODO(verify) the gfx10 offsets). For each
  SGPR pointer into the title's direct memory, it holds 0x200 bytes around it and every write into that span that BC5
  knows of.
- qm451: the queue-to-ring map (w428's guest queue table, pl439's reservations, every job in flight by ring with its
  guest queue).
The code was disassembled on the box only, with `dis451.py` (scratch, not committed: the box's libLLVM through its C
API, triple amdgcn--amdpal, CPU gfx1013); the listing stays private.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u28a | u28 normal, 600 s, route v4 (05:32:39) | u27a's | **failed, GPU hang (F956's signs; BC5's timeout record ended it with exit 86; the kernel then timed out gfx_0.0.0 and comp_1.3.0 at 05:34:48 and reset both successfully; no reboot. Corrected: an earlier text said no kernel line)** at about 125 s. 05:34:42-44 sw451's stall and every catcher. Records `faults/20261206-053445`, `faults/cx451-20261206-053444-5843-1.txt`, `faults/wv451-20261206-053443-5843-1.txt`, `faults/rs451-20261206-053443-5843-1.txt`, `faults/mo451-20261206-053442-5843-1.txt`; log `u28a.log.zst` |

**The waves trace rays.** (Corrected below, under u29: they are halted, not looping.) 623 waves on the gfx ring: 562 at one PC, 38 + 13 at two others of the same function, 6 + 2
+ 1 in a second copy at another address. All the PCs lie in a ray-traversal loop:
- each step issues `image_bvh64_intersect_ray` (gfx1013's BVH instruction);
- it keeps a short node stack in LDS (`ds_read_b32`) and spills deeper entries to scratch (`scratch_load_dword`, with
  `flat_store_dword` pushes);
- it keeps the nearest hit with compares and selects;
- the loop's back edge is an `s_cbranch_execnz`.
No wave stands on a label poll, `s_sleep`, barrier, GDS or ordered-count instruction. The loop does not end, which
needs either BVH data that never lets the stack empty (a node that leads back, or nodes still being written) or a stack
that reads back wrong entries (scratch or LDS set up differently from the PS5). The program register was not found in
rc451's images (the SET_SH_REG that set it lies in the job's root pieces, which cx451 does not scan), so the stage is
not named. The SGPR words show buffer and image descriptors (one pair at s[72:79] / s[80:87] looks like a BVH resource,
TODO(verify) its layout). None of the 16 most frequent pointers is written by any packet BC5 knows of.

**The CP and the queues (u28a).** CP_IB1_BASE 0x1200_00306900 (rc451 buffer 3), BUFSZ 0xd, ME newest 0xc0053c00: the CP
again stands at a release-then-wait behind the draw whose waves do not finish. Only two jobs were in flight: the gfx dcb
#3674 and one acb, #3677, on BC5 compute ring 2 (guest queue 16). The acb waits for 0x1004278b60 >= 0xe1c (value 0),
which the gfx dcb writes later. w428's table is empty, pl439 had no reservations, and no ring held jobs of two guest
queues. So there is no ring sharing and no cross-queue cycle in this hang: the compute job only waits behind the gfx
ring, and the gfx ring waits on its own shader. rs451: the three pieces changed after the copy are again REWIND hooks
rc451 handled.

Reading: F956's hang is a ray-traversal loop on the gfx ring that does not end. Next questions: whether the BVH the
loop reads is complete and in place when the draw runs (who builds it, and whether that build has finished), and
whether BC5 sets up the shader's scratch (the traversal stack's spill) as the PS5 does.

## Correction to u28a, and build u29: the flat-aperture rewrite for rc451's continuations

**History first (the top's order).** u28a is F249/F908's class again, not a new F-row:
- All 623 waves of the u28a dump have TRAPSTS 0x40000100 (memory violation, mask 0x100 per F249) and STATUS 0x0081xxxx
  (FATAL_HALT, bit 23). They are halted at the BVH stack push, not looping (the same correction F249 made to
  F113-F116).
- The hung code holds exp 0190's unrewritten pattern: `s_brev_b32 s32, 1`, then three `v_med3_u32 vN, s32,
  0x70000000, v38`, each before a `flat_store_dword`. That is the console's aperture literal, which flat_aperture_fix
  replaces with 0x10000000.
- The rewrite was active (`BC5_DIRECT_FLAT_APERTURE` is a default row for every title since F934, and fp439 says
  "reaches every piece: 1"). But direct.log has no "flat aperture: program" line in the whole run.
- The program at 0x106fe4ba00 (the nearest bound program below the hot PCs, 0xc90 bytes before the first push) is bound
  by a LOAD_SH_REG_INDEX pair table in piece 171 of the hung dcb (timeout probe), source 0x104c5c6380. In rs451's
  layout that source is piece 26 of rc451 record #6 (pool 0x120000306900), the image the CP stood in.
- rc451 copies a continuation when the title sets VALID, after the submit. fp439 walks a buffer's pieces at the submit
  only, so it never saw a program dispatched from a late continuation.
- This is the fifth defect of F908's "a path the rewrite does not reach" class, on exp 0451's own new path.

Items the top asked for, in this light:
1. Stage: a compute dispatch (DISPATCH_DIRECT, COMPUTE_PGM through a pair table) on the gfx ring. cx451 found no program
   because it scans SET_SH_REG only.
2-5. The BVH sanity walk, the descriptor dump and the scratch comparison are not built. The waves never get past their
   first push, so the trees and the traversal's spill are not reached. F249 found the second title's trees acyclic and
   correct with this same signature. They come back if u29a hangs with the rewrite in place.

Build d/priv451u29 (u28 + `mkfa451b.py` in the backend, `mkfa451h.py` in the host unit): normal `2ce2d144`, lean
`ce7f6f90`, direct.cpp `cda7f39e`, archive `6d177c3c` (backend 0 warnings). `bc5_fa451_image` is defined in both
binaries.
- fa451, `BC5_0451_FA_CONT=1` (default off; normal and lean): just before rc451 publishes a continuation image (its copy
  into the pool, before the word the CP waits on), the host walks the image with fp439's decode (SET_SH_REG, LOAD_SH_REG
  and LOAD_SH_REG_INDEX pairs, DISPATCH_DIRECT/INDIRECT) and calls flat_aperture_fix on every dispatch's program.
- The normal build prints a count line (images, dispatches, dispatches with no program set in the image, dispatches
  after an unreadable table). A dispatch whose program was set before the REWIND shows as "no program set". If that
  count is not 0 and a hang remains, the next step carries the submit's walk state into the continuation.
- Run u29a: u28a's words + `BC5_0451_FA_CONT=1`. It waits for a clean boot: u28a's kernel lines are on the current boot.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29a | u29 normal, 600 s, route v4 (05:53:25, clean boot of 05:53 after the top's reboot) | u28a's + `BC5_0451_FA_CONT=1` | **failed, the title's own watchdog** (a write to address 0 from its thread 21, exit 65) at about 133 s (05:55:40). No GPU hang: no sw451 stall, no BC5 timeout record, 0 GPU kernel lines after the run. The title presented about 30 flips/s with 5 to 9 gaps over 70 ms a second up to 132.7 s (u28a hung at about 125 s). Log `u29a.log.zst`; screenshots `~/bc5-data/priv/t4/055325` |

**fa451 left no trace in u29a.** rc451 built 4 continuations (two nested); the binary calls the hook (GOT slot relocated
to `bc5_fa451_image`). Still there is no fa451 announcement or count line on stderr, and direct.log has no
"flat aperture: program" line. The hook prints its announcement when it first runs with the word set, so either the
word did not reach the emulator or the hook was not reached. Why is not known; this run does not test the fix. The words
reach the emulator through systemd-run `--setenv` like every other word, and nothing records the process's
environment. Whether the run got past u28a's hang because of the fix, or because the route timed differently, cannot be
told. The watchdog exit is the class of runs b4, n4 and s4 (the title's jobs or flips fall behind). The first failure
ends the series.
Next: a check that settles the hook (an unconditional one-time line from `bc5_fa451_image` in normal, and the word's
value written to stderr at the start), then u29b.

## Build u29b: the hook's check, the environment, the crash dump (wd451); run u29b

**History of the watchdog class (the top's order).** b4, s4, n4 and the maintainer's run of 11:12 all ended in thread 18
with the title's own `mov dword [0]` (two sites, one shared thread entry). Their cause was the flip backlog
(fw448/fl451, fixed by the flip gate fg451, which is on). u29a's exit is not that class: thread 21, a different site
and stack, sharing only the two outer frames (the thread's entry). So u29a is a guest crash of its own, not the
watchdog; its cause is open.

Build d/priv451u29b = u29 with:
- the fix renamed fx451: "fa451" was already the tag of u19's allocation catcher (`mkfa451l.py`). `mkfx451b.py` and
  `mkfx451h.py` replace `mkfa451b.py` and `mkfa451h.py`; the word `BC5_0451_FA_CONT` stays.
- fx451's one-time line at the hook's first call, whatever the word says (the word's value, on, device).
- wd451 (`mkwd451h.py`, `mkwd451p.py`, `mkwd451l.py`; normal only, no word):
  - every BC5_* and KYTY_BC5_* environment word on stderr at load;
  - at a guest exception, before the exit: ls451's dump (each guest thread's sync call in flight, its object, how long,
    the waiters, its last signaller; the other host threads; the APR and AMM queue heads), then per BC5 ring the newest
    completed job pl439 knows and qm451's map of jobs in flight. What the title's own check read is not taken (that
    needs its code).

Normal `b2d0cf0e`, lean `639902f1`, direct.cpp `06a2edbb`, archive `056dbf3c`. `bc5_fx451_image` is in both binaries;
`bc5_wd451_crash` and `bc5_ls451_dump_now` are in normal only.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29b | u29b normal, 600 s, route v4 (06:14:20, clean boot) | u29a's | **failed, GPU hang, the box went down.** 06:16:32: gfx_0.0.0 timeout (process kyty_emulator, thread bc5-chainwd), ring reset succeeded, then a gfxhub page fault from the CPG (vmid 0, address 0xfe0011000, after the reset). 06:16:42: the second timeout, ring reset failed; bc5-gpu-watch crashed the kernel for a reboot. No BC5 fault record, no devcoredump copy; the run's stderr (play.out) was lost, 0 bytes. direct.log survived to t 130.6 s |

direct.log of u29b holds no "flat aperture: program" line, as in u28a: the rewrite again changed no program before the
hang. Without stderr, whether the hook ran (its first-call line) and what the word read are lost. The hang came at about
the same time on the route as u28a's (125 s). It is taken as F956 again, unfixed.
Next (needs the top's GO): fx451's and flat_aperture_fix's decisions written to direct.log, which survives a crash
(the hook's first call with the word's value; per program first seen: the window found mapped for the host, the first
s_endpgm, the sites found, or why it returned). A candidate for the case where BC5's maps hide the code from the host
(covered_sorted false while the CPU can read and write it) is a second word, off by default.

## u29b's log, build u29c (ft451 trace, fh451 candidate, crash-safe logs) and run u29c

**u29b's log survived** in `~/bc5-work/play-last.log` (kept as `u29b.log.zst`); only the launcher's `play.out` was empty.
It answers u29a's question:
- wd451 listed 133 BC5 words, among them `BC5_0451_FA_CONT=1` and `BC5_DIRECT_FLAT_APERTURE=1`;
- fx451's first call read "on 1, device 1" and walked a continuation with 5 dispatches, each with a program;
- still no rewrite line before the hang.

So the word reached the emulator and the hook ran; flat_aperture_fix returned without a line. u29a's silence was a
crash before any continuation needed the hook.

Build d/priv451u29c = u29b + `mkfh451h.py`: normal `f7450af2`, lean `00f1610c`, archive `2cdc4206`.
- ft451 (normal, always): each program's first decision goes to direct.log (the window as the host's maps see it, the
  first s_endpgm, the sites rewritten, how it was bound).
- fh451, `BC5_0451_FA_HOLE=1` (off by default; normal and lean): a candidate. When the window is hidden because the
  program's mapping is shared and read-only (cv412's host hole), the rewrite runs under a brief PROT_WRITE and the old
  protection is restored.
- `t4run451.sh` (exp 0448's t4run.sh plus an fsync of play.out, play-last.log, play-mount.log and direct.log every
  3 s), used through series451.sh's `T4RUN`.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29c | u29c normal, 600 s, route v4 (06:28:39, clean boot) | u29b's + `BC5_0451_FA_HOLE=1` | **failed, GPU hang, the box went down.** BC5's record at 107.0 s (`faults/20261206-063029`, exit 86 begun); mo451 at 06:30:34. 06:30:35: gfx_0.0.0 timeout, ring reset succeeded, then the CPG page fault at 0xfe0011000 (vmid 0) as in u29b. 06:30:45: the second timeout, the reset failed, bc5-gpu-watch rebooted the box. No wave dump (the reset came first). Logs kept: `u29c.log.zst`, direct.log in `play-20261206-0628` |

**The rewrite now fires.** direct.log holds 506 ft451 decisions:
- every program's window was host-mapped (0 "not host-mapped"), so fh451 never acted, and BC5's maps do not hide this
  title's code;
- fx451 rewrote 6 programs from continuation images, 102 push sites (34 s_brev_b32);
- fp439's submit-time walk rewrote none (its programs here have no push).

**The comparison with F249/F908 (the top's item 2):** there is no allocator or flag difference to name. This title's
traversal code is host-mapped like the second and third titles' was. The only difference is the path: its traversals
are dispatched from continuations that rc451 copies after the submit (exp 0451's own path), which fp439 never walked.
fx451 keys on that run-time path, not on the title.

**The hang remains, in another state.**
- BC5's record: CP_IB1_BASE 0x1200_0001de80 (rc451 buffer 0) with IB1_BUFSZ 0, and CP_IB2_BASE 0x8001_0001_5000.
- ME history, newest first: RELEASE_MEM, INDIRECT_BUFFER, ACQUIRE_MEM, NOP, then a WAIT_REG_MEM further back.
- One job in flight: gfx dcb #3003.
- heads.txt's "wait on 0x1055c00200 == 0x47e5, value 0x484c" is the known first-unmet guess: since u20b-u23b the CP
  passes those equal waits in order, and no second writer exists (see above).
- Whether waves are halted, and in which program, is not known: the kernel's reset came before the wave dump.
- The failed second reset is new to u29b and u29c. In both, the process was still in its catchers at the kernel's 10-s
  timeout. In u28a it had already exited.

Next (needs the top's GO): the wave dump as the first step of the stall hook, before mo451/hp451/rs451, so that it
lands before the kernel's timeout. The dump marks a wave PC whose code still holds the console literal 0x70000000,
which says whether a traversal escaped the rewrite. Also: what the buffer at 0x8001_0001_5000 is.

## The IB2 at 0x8001_0001_5000, build u29d (wave dump first) and run u29d

**The IB2 (the top's question).** It is not BC5's and not an untranslated guest address:
- u28a's record has the same CP_IB2_BASE 0x8001_0001_5000 with IB2_BUFSZ 0, on another boot.
- Every INDIRECT_BUFFER in the 695 buffers dumped by u28a's and u29c's timeout probes targets a guest address
  (0x10'xxxxxxxx), except one 0-address, 0-size stub (the unfilled chain slot rc451 handles). None targets
  0x8001'xxxxxxxx, and no BC5 mapping or view lies there (layout-mappings.txt, layout-views.txt).
- In u28a umr's ring decode listed IBs of another VMID (6) at 0x8001_001x_0000, the same range.
- Reading: the IB2 registers are left over from another client of the gfx ring (TODO(verify) which one; most likely
  the desktop compositor through Mesa's high VA range). BUFSZ 0 says it was fetched to its end, so the CP is not stuck
  fetching it.

Build d/priv451u29d = u29c + `mkwf451h.py`: normal `e30cf657`, lean `343c024a`, archive `0d5f1dc8`.
- The wave dump (wv451 with cx451/qm451) is the first step of sw451's stall hook.
- cx451 counts, per top wave PC, the push sites from PC-0x1000 to PC+0x400 that still hold the console's 0x70000000 or
  the rewritten 0x10000000, and the waves with FATAL_HALT and memory violation.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29d | u29d normal, 600 s, route v4 (06:43:00, clean boot) | u29c's | **failed, GPU hang, the box went down.** BC5's record at 116.5 s (`faults/20261206-064459`); 06:44:59 gfx_0.0.0 timeout, reset succeeded, the CPG page fault at 0xfe0011000; 06:45:10 the reset failed, bc5-gpu-watch rebooted. **No wave dump:** at 06:44:53 the spawner refused it (rc -7, "still runs an earlier command"); BC5's own record dump (`quick-7537.txt`, 06:44:55) held the spawner from BC5's 2-s timeout to the kernel's reset, and mo451 was refused too. Log `u29d.log.zst` |

What u29d shows anyway:
- No rc451 continuation was built before the hang (no fx451 or REWIND line), and the run logged only 4 rewrite
  decisions, none with a site. So this hang came without the late-continuation path that u28a's traversal used.
- The hung job: gfx dcb #3103, age 10.2 s, one short at its own release-then-equal-wait on 0x1055c00200 (ref 0x4522,
  value 0x4521, piece+12), the u23 form ("one short": the release behind the job's own work has not landed).
- CP_IB1_BASE 0x1006_0000_0000 (guest memory, a piece run in place) with BUFSZ 0, and the same left-over IB2.

Reading:
- F956's hang does not need the flat-aperture path. u28a's halted traversal waves are one way the job's work never
  ends; whether u29d's work stood in a traversal or elsewhere is unknown.
- Only 4 programs seen in 116 s says fp439's submit walk reaches few of the programs this title dispatches. The pieces
  behind a REWIND (run from guest memory when VALID is already set) are a candidate for what it does not reach,
  TODO(verify).
- The console-faithful answer that needs no reach at all is F910's second kernel patch (the console's aperture
  positions in the driver), written and not built.

Next (needs the top's GO):
- The wave dump at BC5's own 2-s timeout, before the record's quick dump, so the spawner is free and the waves are
  read before the kernel's reset.
- ft451 also counts the dispatches fp439 sees per submit, to measure its reach.

## Build u29e (the wave dump at BC5's own timeout) and run u29e: no wave on the gfx ring

Build d/priv451u29e = u29d + `mkwe451h.py` (tag we451): normal `cc02cb22`, lean `a9a56c12` (normal only).
- wf451_waves: umr's halted wave dump of gfx_0.0.0, then cx451/qm451, once per process. It runs first in
  fr412_record_and_exit (BC5's record at its 2-s submission timeout, before the helper's quick dump) and first in
  qk439_quick (the watchdog's record). sw451's own copy runs only if neither has.
- we451: over every wave, not only the top PCs: how many stand at code whose 5 KiB around the PC still holds the
  console's literal 0x70000000 (exp 0190), and how many at code with the rewritten 0x10000000.
- ft451's reach: fp439's count line (submits, dispatches it saw, dispatches with no program in their buffer, after an
  unreadable table) every 256 submits instead of every 4,096.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29e | u29e normal, 600 s, route v4 (07:00:25, clean boot) | u29c's (`u29e.words` on the box) | **failed, GPU hang, the box went down.** BC5's record at 129.4 s (`faults/20261206-070228`); 07:02:33 gfx_0.0.0 timeout (signaled 30253, emitted 30256), reset succeeded, the CPG page fault at 0xfe0011000 (vmid 0); 07:02:44 the reset failed and bc5-gpu-watch rebooted (up 07:03:14). **The wave dump landed** (spawner rc 0, 0.6 s, 07:02:25.9, about 7 s before the kernel's timeout). Log `u29e.log.zst`, direct.log in `play-20261206-0700/gc` |

What u29e shows:
- **No active wave on the gfx ring at BC5's timeout.** umr: "No active waves! (or GFXOFF was not disabled)";
  cx451: 0 waves, 0 PCs; we451: 0 waves at code with 0x70000000, 0 at rewritten code. The helper's quick dump 3 s
  later has GRBM_STATUS 0xa0003028 and GRBM_STATUS_SE0..3 0x00000006 (the bit meanings TODO(verify) against
  gc_10_1_0_sh_mask.h; read as: the CP busy, no shader engine with waves), CP_BUSY_STAT 0x00400000. The GFXOFF
  caveat is umr's generic text; the GPU answered every register read, so it was not powered off (TODO(verify) that
  GFXOFF cannot engage with the CP busy).
- **Answer to the top's question: in u29e F956 is not the aperture class.** No wave was halted at a flat push, and
  every program the submit walk saw was host-mapped: 507 ft451 lines, 6 programs with sites rewritten (21, 24, 15,
  12, 24 and 6: 102 in all, as u29c), 0 "not host-mapped / not rewritten".
- **fp439's reach:** at 3,585 submits it had seen 4,442 dispatches (about 1.2 a submit; 2,180 at 2,817 submits), 0
  with no program in their buffer, 0 after an unreadable table. fx451 walked 8 continuation images with 1,410
  dispatches. So the walk does see dispatches all along; u29d's "only 4 programs" was programs with sites, not
  reach.
- The CP: IB1 0x1002_0002_5ea0 BUFSZ 0, the same left-over IB2 0x8001_0001_5000 BUFSZ 0 as u28a and u29d; the ME's
  header history holds RELEASE_MEM (0x49), INDIRECT_BUFFER (0x3f), ACQUIRE_MEM (0x58), WAIT_REG_MEM (0x3c); the
  hung job is dcb #3698 (age 2.9 s at the record). The same form as u29d: the CP waits, no shader runs.
- A lead, not a cause (TODO(verify) by time): rc451 reported "continuation #12: the REWIND at 0x1055c087a0 has no
  VALID 100.1 ms after the copy; the GPU waits for it". u29d's hung wait was on 0x1055c00200, in the same region.
- umr's line also said `[WARNING]: Command line argument #3 [bits] was not understood` (the sudoers form carries
  `bits`; umr ignored it) and could not walk the VM to decode the ring's IBs ("Could not read PDE from VRAM").

Reading:
- F956's hang (u29d, u29e) is a CP-side wait that never ends with no shader work in flight, not halted aperture
  waves. u28a's halted waves were the F249/F908 class reached late, which fx451 now rewrites; they are not what
  hangs the GPU since.
- F910's console-aperture module (being built, not booted) stays the universal, faithful form of the aperture fix,
  but u29e gives no reason to expect it to end F956.

## F910's console-aperture module on the ten-ring layout: built, not booted

Built 2026-12-06 07:05-07:15 on the box, as the user, no root, nothing loaded or installed:
`PATCH="<the five patches of backend/kernel-patches/series> <exp 0443 kit>/0002-amdgpu-console-apertures.patch" bash
<exp 0443 kit>/build-pin.sh ~/bc5-work/exp0451/drv-ca` (kit build-pin.sh `4b7cdcc4`, the one bc5-driver.sh used on
12-02).
- Patches in order: 0001 compute-pin `c4e7133c`, 0003 32-compute-rings `4fa2fd99`, 0006-0008 vm-nohole `7e8e304e`
  `e817d5b5` `a88d73d5` (the running ten-ring module's series), then 0002 console-apertures `5f67609b` (exp 0443,
  F910). 0002 applied cleanly on OGC v7.3.5-ogc3 (7522e30f).
- build-pin.sh: **ALL CHECKS PASSED**, PIN `c0a3c76a99f96bd1aea6c78a132c3c68`; the stock rebuild matches the installed
  module's imports and parameters; the pin module adds compute_pin, the bc5_vm_nohole set and `console_apertures`.
  Unsigned (the installed one carries the build-time key), as the running ten-ring module.
- The tree is trimmed by hand to 93 MB (trim0443.sh writes only under exp0443): `amdgpu-pin.ko`, PIN, SOURCE,
  MANIFEST, both Module.symvers, kernel.config, the logs and pin-once scripts.
- What the parameter does (the patch; gfx_v10_0.c:5372-5375 of the built tree writes SH_MEM_BASES of the graphics
  VMIDs from `gmc.private_aperture_start >> 48` and `gmc.shared_aperture_start >> 48`): with `console_apertures=1`
  the shared base is 0x8000'... and the private base 0x7000'..., the console's; VMIDs 8-15 (KFD) and 0 keep theirs.
  With 0 (the default) the module behaves as the running ten-ring module.

Before a boot (the top's call; pin-once, the plug as fallback):
- bc5-pin's insmod line names its parameters; `console_apertures=1` has to be added for a trial (a copy of bc5-pin or
  a one-boot pin-once), or the module runs with the Linux positions.
- BC5's flat-aperture rewrite (fp439/fx451, `BC5_DIRECT_FLAT_APERTURE`) must then stay off, or it would turn the
  console's 0x70000000 into 0x10000000, now outside the aperture. A run-time check (the module parameter read from
  /sys/module/amdgpu/parameters/console_apertures) is the universal form; not written.
- Not verified: that the GPU accepts these bases, and that the desktop's Mesa 26.3.1 does not depend on the Linux
  positions (exp 0443 found Mesa 26.2.7 does not use the apertures).

## Where the ME stands: CP registers re-read; build u29f (wg451) and run u29f

**The u29c and u29e records re-read with the bit names** (umr's register file on the box,
`/usr/share/umr/database/ip/gc_10_1_0.reg`). Both records have the same values:

| Register | Value | Set bits |
|---|---|---|
| CP_STAT | 0x9c008600 | ROQ_RING_BUSY, ROQ_INDIRECT1_BUSY, PFP_BUSY, CE_BUSY, TCIU_BUSY, ROQ_CE_RING_BUSY, CP_BUSY. **ME_BUSY and MEQ_BUSY are clear** |
| CP_BUSY_STAT | 0x00400000 | CE_PARSING_PACKETS only (ME_PARSING_PACKETS and PFP_PARSING_PACKETS clear) |
| CP_STALLED_STAT1 | 0x00000c00 | ME_HAS_ACTIVE_CE_BUFFER_FLAG, ME_HAS_ACTIVE_DE_BUFFER_FLAG |
| CP_STALLED_STAT3 | 0x00000800 | CE_WAITING_ON_CE_BUFFER_FLAG |
| CP_CPF_STALLED_STAT1 | 0x00000001 | RING_FETCHING_DATA |
| CP_IB1_BUFSZ, CP_IB2_BUFSZ | 0, 0 | both fetched to their end |

- The u28a-era records (05:19, 05:34, with halted waves) have ME_BUSY and MEQ_BUSY set and IB1 bytes still to fetch.
  So the u29c/u29e form is different: the ME has nothing queued, and the PFP side is busy.
- CP_RB0_RPTR ends in 0x15 in every record (0x115, 0x615, 0x215, 0x715, ...): the same place in each job's ring frame.
- **The IB1 is BC5's.** CP_IB1_BASE 0x1002_0002_5ea0 is slot 2 (BC5's slots are at 0x1000'0000'0000 + slot << 32,
  direct.cpp's kScratchVa), at +0x25ea0. rc451's continuation #12, whose REWIND at 0x1055c087a0 had no VALID, was
  registered from slot 2 ("ring -1, slot 2, nest 0").
- In u29e umr's ring decode named the IB at 0x1002_0000_05a0 under VMID 15. The high-VA IBs (0x8001_...) were under
  VMID 5, another client. That matches the IB2 at 0x8001_0001_5000 being left over (TODO(verify) the pasid of VMID 5).
- Reading (to be proven by the walk, not assumed): a WAIT_REG_MEM with ENGINE_SEL PFP stands in the PFP with the ME
  drained. rc451's hook is such a wait (it sets ENGINE_SEL PFP on gfx, mkrc451b.py). The CE state bits may be a
  side effect of the PFP stall (TODO(verify)).

Build d/priv451u29f = u29e + `mkwg451b.py` (backend) + `mkwg451h.py` (host), tag wg451, switch
`BC5_0451_ME_WHERE=1`: normal `8f190689`, lean `dd14a42b`, archive `7d802d43` (direct.cpp `bb0bca5d`, 0 warnings).
- At each submit wg451 keeps the slot's layout: the kernel IB1s, the copied pieces with their guest sources, the
  ring, the seq and the gp451 id. Each rc451 record keeps its submitting thread.
- At BC5's record (fr412), right after the helper's quick dump, it does five things:
  - names the set bits of the CP stall registers;
  - names CP_IB1/IB2 (slot and job, pool buffer and record, guest memory, or no BC5 mapping);
  - walks the IB1 in BC5's copy, IBs followed, listing every wait with engine and value now, every IB target, and
    every RELEASE_MEM field by field beside the guest's packet;
  - names the first wait not met now, with the ledger's last writers of its address;
  - lists every rc451 record (VALID address and dword now, polls, times, submitting thread, the buffer's events,
    the guest words around the REWIND), then wd451's waits dump of every guest thread.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29f | u29f normal, 600 s, route v4 (07:31:29, clean boot) | u29e's + `BC5_0451_ME_WHERE=1` (`u29f.words`) | **failed, GPU hang, the box went down, and BC5's record never started, so wg451 did not run.** Frames stopped at about t 141.9 s; 07:33:55 gfx_0.0.0 timeout (signaled 32877, emitted 32880), reset succeeded; 07:34:05 timeout again, reset failed, bc5-gpu-watch rebooted (up 07:34:36). BC5 logged only `pe451: job timed out: ring -1 seq 3869 slot 28` (a job's fence wait timed out in its finish) and a counter wait met after 6.1 s; no fr412 record, no sw451 line, no fault directory, no quick dump. Log `u29f.log.zst`, direct.log in `play-20261206-0731/gc` |

What u29f shows: the hang can come without BC5's 2-s submission timeout on the game thread, so a catcher hung only
on fr412 can miss it (u29b to u29e all reached fr412; u29f did not). Next: the same walk from a trigger that does not
depend on the game thread. For example, a watcher thread fires when a gfx job has been in flight for 2.5 s without
its fence, and from pe451's job timeout. Needs the top's GO.

## u29g: the watcher trigger (2026-12-06)

Build d/priv451u29g = u29f + `mkwh451b.py` (backend) + `mkwh451h.py` and `mkwh451v.py` (host), tag wh451, switch
`BC5_0451_ME_WATCH=1`: normal `77cf2a9e`, lean `35ace76e`, archive `d46a0060` (direct.cpp `556cb71e`).
- A backend thread `bc5-wh451` polls each gfx job's kernel fence every 200 ms (timeout 0). A job in flight 2.5 s
  fires once: the helper's quick dump, then wg451's record, then the halted-wave dump. A job timeout in the
  backend's finish fires the same path. Whichever comes first wins; the record runs once per process.
- A call ring keeps the title's submit_one (D dcb, A acb), SubmitEopFlip (F) and VideoOutSubmitFlip (V) calls with
  time and thread. For each rc451 hook the record prints the submitting thread's submits before and after the
  hook's registration, other threads' submits and the flips; for built hooks, VALID's time beside the next submit
  and flip.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29g | u29g normal, 600 s, route v4 (07:50:46, clean boot) | u29f's + `BC5_0451_ME_WATCH=1` (`u29g.words`) | **failed, GPU hang at about t 141 s; the record fired from pe451's job timeout (slot 27, seq 4028) at t 144.0 s, exit 86.** The kernel's reset then failed and the box rebooted (up 07:54). wg451's walk did not run: CP_IB1 is inside a copied piece, not at a kernel IB start (a wg451 bug, below). Record `faults/wg451-20261206-075301-8985.txt`, quick dump `faults/quick-wh451-8985.txt`, the timeout probe's pieces `play-20261206-0750/gc/ib-timeout-00004108-dcb-337.bin.piece-*` (all private). Log `u29g.log.zst` |

What u29g shows (read from the record and, offline, from the timeout probe's piece dumps):
- CP_IB1_BASE is slot 27 +0x29240, BC5's copy of the job's last piece (278 of 279; the probe file
  `piece-277-1055c01600`). The guest piece is 14 dwords: RELEASE_MEM (event 0x28, data 0x3ecb to 0x1055c00000,
  DATA_SEL 2), REWIND with VALID clear, then an IB with address 0 and size 0 (the chain the title has not filled
  yet). In BC5's copy the REWIND is rc451's hook: a PFP wait on pool buffer 0's word. CP_IB2 (0x8001_0001_5000)
  has no BC5 mapping.
- Everything ahead of the hook ran. The piece before it (`piece-276`) writes 0x667d to the counter 0x1055c00200 and
  waits ME, fn 3 (==), for 0x667d; the counter reads 0x667d. sw451's line "stands at a wait on 0x1055c00200 ref
  0x6624" is wrong: it took an earlier equal-wait on a counter that has run past it. The ME is drained, the PFP sits
  in the hook: the CP state of u29c/u29e/u29g.
- rc451 record #10: VALID dword 0x1055c01624 is 0, registered 3336.6 ms before the record, 5812 polls. It was
  registered by BC5's `bc5-chainwd` thread, not a title thread; so were the nine built hooks (#1 to #9, VALID seen
  0.025 to 5.989 ms after registration). The call comparison against "the registering thread's next submit"
  therefore compared nothing useful.
- The title's render thread (guest-18, tid 9056) made its last dcb submits 24.9 ms before the hook's registration
  and none after; only two EOP flips came after it (+952, +973 ms). The acb thread made 6 submits up to +2.8 ms.
  No thread submitted in the last 3333.8 ms. wd451: guest-18 sleeps in `hrtimer_nanosleep` with no sync call in
  flight (a guest-side poll or sleep loop); game-main waits 3.346 s on a semaphore last signalled by guest-18; the
  workers sit in event-flag waits of about 3.3 s.
- So the title fills the chain address and sets VALID at its next dcb submit, and that submit never comes while
  guest-18 loops. What guest-18 polls is not in the record. Candidates: the label 0x1055c00000 (0x3ecb from the
  piece's own RELEASE_MEM, written before the REWIND) or a flip/EOP result. The record has no CPU read of
  0x1055c00000.

wg451 bugs to fix before another run: the walk must also start inside a copied piece (find the piece by IB1 within
the slot's copy); sw451's "stands at" must skip an equal-wait whose counter is already past it; the call ring must map each chained submit's hook to the title call that opened that ring (not bc5-chainwd); the record must read the
labels the title polls (the RELEASE_MEM destinations of the last pieces, CPU view and GPU L2 view) and guest-18's
user-space PC and stack. Needs the top's GO.

## u29h: the ring owner's loop, the labels, the flips (2026-12-06)

Build d/priv451u29h = u29g + `mkwi451b.py` (backend) + `mkwi451h.py`, `mkwi451p.py`, `mkwi451v.py` (host), tag wi451,
switch `BC5_0451_LOOP_WHY=1`: normal `b1e4bc4f`, lean `cfc97f82`. Changes against u29g:
- wg451's walk starts inside a copied piece too: CP_IB1's piece and the two before it.
- At the record, the labels that the last nine pieces write (RELEASE_MEM with data, WRITE_DATA), each read as the CPU
  sees it and as the GPU sees it (gp451's probe job, through L2 and from memory).
- The hook timeline names the ring's owner: the title's last dcb submitter before the hook.
- The host samples that thread 20 times over 200 ms with SIGRTMIN+11. Each sample keeps the registers, 4 KiB of
  stack, its return addresses into executable maps and ls451's call state. The code around guest return addresses
  goes to a private file, with its rip-relative loads.
- The record also dumps the flips (ef439's requests, each buffer's flip label and counts, every completion queue) and
  video out (the flip queue's requests, counters, the last event deliveries).
- sw451 marks an equal-wait whose counter has already run past its reference.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29h | u29h normal, 600 s, route v4 (14:26:53, clean boot) | u29g's + `BC5_0451_LOOP_WHY=1` (`u29h.words`) | **failed, GPU hang; the record fired from pe451's job timeout (slot 60, seq 29; pe451: ring -1 seq 3658 slot 9) at 14:28:58, about 107 s after the first frame.** Kernel: 14:29:02 gfx_0.0.0 timeout (signaled 33663, emitted 33666), reset succeeded; 14:29:13 reset failed, the box went down and came back at 14:30. Record `faults/wg451-20261206-142858-57248.txt`, `faults/wi451-20261206-142900-57248.txt`, quick dump `faults/quick-wh451-57248.txt` (all private). Log `u29h.log.zst` |

What u29h shows:
- No rc451 hook was waiting (the record lists 0 records; 2 built). This hang is not u29g's hook case.
- The quick dump's spawner gave up at its 4 s bound (rc -2). The helper still wrote the file, but wg451 got no
  registers, so the walk and the label reads did not run. Read from the file afterwards:
  - CP_STAT 0x94008600 (the u29c/u29e/u29g form);
  - CP_IB1_BASE 0x1009_0000_6f20 = submit slot 9 +0x6f20, CP_IB1_BUFSZ 0x3a (58 dwords still to fetch);
  - CP_IB2 0x8001_0001_5000 (no BC5 mapping, as before).
  So the PFP stands inside slot 9's job (seq 3658) before the IB's end, not in a hook.
- The ring's owner is guest-18, as in u29g. In all 20 samples it sits in libc's futex syscall (rax 0xca), wchan
  `futex_do_wait`, with no ls451 call in flight; its last ls451 call (an `ef_wait`) ended 8.1 s before. It made no
  ls451 call during the sampling.
- The futex word guest-18 waits on reads `02000000 01000000 29e00000 01000000 01000000`. As a glibc mutex that is
  lock 2 (held, with waiters), count 1, owner tid 0xe029 = 57385, kind 1 (recursive). Tid 57385 is BC5's
  **bc5-chainwd**, which ls451 shows in state D in `dma_fence_wait_any_timeout`: blocked in the kernel on a GPU
  fence. The recursive mutex fits the chain slot's `flush_mu`, which `chain_submit` holds through `submit_now`.
  - The title's render thread is blocked on BC5's chain lock.
  - BC5's chain watchdog holds that lock while it waits on the GPU.
  - The GPU stands in slot 9's job.
  Whether that job waits on something only guest-18 can still produce is not yet shown (no walk).
- game-main waits on a semaphore that guest-18 signals, and the workers wait on event flags guest-18 sets, as in
  u29g.
- Flips: ef439 has 9 open requests, the oldest 8.38 s old. Buffers 0 and 1 have flip label 1, 8 pending flips each,
  and 2 queued posts each. The graphics completion queue (source 1) has a job in hand (ring 1 seq 29) and one post
  waiting behind it.
- Video out: request 3628 (buffer 1) is presenting; request 3629 (buffer 0) is recording and waits for its GPU
  marker. The last flip event was 8.27 s before, and the last vblank event 8.25 s before. Vblank delivery stopped as
  well, maybe because the present thread is held in the presenting request (TODO(verify)).
- The sampler's stack copy failed (process_vm_readv in the handler returned -1) in all 20 samples, so no return
  addresses or code. The same call from the sampling thread read guest-18's rbp page.
- Bugs to fix before another run:
  - parse the quick dump even when its spawner times out (and wait longer);
  - read the stack in the sampler thread after the signal (the sample keeps rsp);
  - name a futex's owner directly from the glibc mutex word.

## u29i: fw451, no flush lock wait at the end of a call, and the catcher fixes (2026-12-06)

Build d/priv451u29i = u29h + `mkwj451h.py` (host), normal `e333dc3a`, lean `490f0b83`. Words: u29h's + 
`BC5_0451_NOLOCK_WAIT=1` (`u29i.words`).
- **fw451** (`BC5_0451_NOLOCK_WAIT`, default off). `chain_submit` takes the slot's `flush_mu` with `try_lock` when the
  title's own call ends its chain (why 0 end, why 10 over hold time; not the watchdog's or a foreign flush). If another
  thread holds it, which in u29h was bc5-chainwd waiting on a GPU fence, the chain stays open. Then chainwd is woken
  and the call returns at once. On the PS5 a submit does not block the title on GPU progress. The chain's order
  is unchanged: the next call appends to the same open chain, and chainwd or the next end submits it in order.
  Every other flush (wait, ring, size, drain, watchdog, foreign) still takes the lock as before.
- **wj451** catchers (under `BC5_0451_LOOP_WHY`):
  - At the fire, each thread's comm/State/wchan and then `eu-stack` of the process go to `faults/wj451-*-stacks.txt`
    (a background spawn). The lock holders go to `-locks.txt`: g_chains_mu, g_dev_mutex, g_pl_mu, the su436 ring
    mutexes, each slot's mu/flush_mu holder, waiter, why and f16 phase.
  - The quick dump is read even when its spawner times out (up to 8 s for the file).
  - The sampler reads the stack from the sampling thread with `process_vm_readv` (in u29h the read inside the
    handler returned -1). When the sample sits in `futex` (rax 202), it decodes the futex word as a glibc mutex and
    names the owner's comm, State and wchan.
- Build fixes on the way: the su436 ring mutexes are defined after the fire code, so a small reader placed after them
  (`wj451_ring_owner`) is declared ahead. `posix_spawn` takes the global `::environ`.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29i | u29i normal, 600 s, route v4 (15:42:22, clean boot since 14:30) | `u29i.words` | **failed, guest access violation (a write to address 0) on guest-18, the render thread, at 15:44:25, 95.6 s after the first frame; exit 65.** No GPU timeout or reset in the kernel log, and no wg451/wj451 fire. Log `u29i.log.zst`; the crash site, registers and guest stack are only in that log (private) |

What u29i shows:
- No deadlock. fw451 left a chain open 16 times, every time because bc5-chainwd held the flush lock. The title's
  render thread went on each time. The flips ran at about 30/s to the end: 3427 flip calls, 3426 completed, 3423
  presented, queue never full.
- The crash comes at nearly the same point of the route as u29h's hang (123 s after the start against 125 s). The
  render thread faults in the title's own code, called from the title, on a write to address 0. Its registers hold
  small values (0x30000) where pointers are expected. The emulator itself did not fault.
- Correction (the offline read below): the crash site is u29a's. My first grep looked for wd451's line, which
  u29a's log does not have.
- The catcher fixes did not get exercised: nothing fired before the exception.

Fence waits done under a lock a guest thread can reach (order item 3; only the chain path changed in this build):
1. `submit_now`, under the slot's `flush_mu` (and g_dev_mutex later in it):
   - the in-flight cap loop on `g_cq_fences`, unbounded;
   - the ring slot loop on the ic448 pool (`g_ic_ring`), unbounded;
   - the rr439 ring-rule waits and the open/busy waits, each up to 50 ms.
2. `sync_mappings` under g_dev_mutex:
   - `direct_sync_one` calls `wait_jobs()` (wait_idle up to 2 s) when d432 is off, and `chain_flush(5)` plus
     `wait_idle(0)` when it is on;
   - the anonymous unmap loop calls `wait_jobs()` before each `unmap_userptr` (F957's unmap path).
3. The kernel VA and CS ioctls under g_dev_mutex. The kernel can block there in `dma_fence_wait_any_timeout`
   (TODO(verify): likely the drm_suballoc IB pool for page-table updates).
4. `w428_queue_ring`: `chain_flush(2)` and then `wait_idle` up to 2 s.
5. The timeout recovery (`recover_after_timeout`) runs under g_dev_mutex.

### u29i read offline: u29a's class, the title's own assert after an AMM command it could not record

The top's three questions (2026-12-06), answered from the logs and the title's code. The code was read privately on
the box (the package mounted read-only, objdump, files under `~/bc5-data/priv/t4/ana-*.txt`). No code goes in git.
- **The same site as u29a.** Of all exp 0451 logs, only u29a and u29i end at this RIP. Both have the same frames [1] to
  [4] on the title's thread 21 (host name guest-18, the ring owner). Frame [0] is one of two call sites of one title helper.
  Run b4/n4/s4's watchdog (thread 18, `mov dword [0]`) is a different class, as u29b's history said.
- **What the helper does.** The two callers pass (operation 0, a 64-KiB-aligned address, a size rounded up to 64 KiB):
  u29a 0x10000, u29i 0x30000. The helper counts commands against a limit and flushes when the limit is reached. It
  takes the current AMM command buffer from a small ring (the oldest is waited for when the ring is full) and calls
  that buffer object's virtual recorder. **If the recorder returns false, the title runs `int 0x41`.** Linux delivers
  that as SIGSEGV with address 0, which BC5 reports as "write to 0". The 0x30000 in rax/rbx is that size, left over in
  the registers, not a pointer.
- **The recorder's failure in BC5.** The recorder's import is not named yet (the object's vtable is a heap pointer, not
  read). The command is 64-KiB granular and BC5 logged PRT backings (AllocatePaForPrt) right up to the crash, so the
  reading is an AMM record. BC5's AMM recorders fail in two ways only:
  - EINVAL: bad arguments or protection;
  - EBUSY/EFAULT: `EnsureCommandBufferRecordSpace` finds no room, or the buffer's header or backing does not
    validate.
  BC5's measure functions return the same sizes its recorders write (AllocatePaForPrt 0x30, MapAsPrt and Unmap 0x20),
  so a title that measures does not overflow on BC5's own numbers. The console's record sizes are still
  TODO(verify) in libAmpr.cpp. If the title sizes its buffers or its command limit from the console's sizes, BC5's
  larger records overflow a buffer only in a dense burst of these commands. That fits a crash at one point of the
  route. Not shown.
- **The AMM queue at the crash.** It held 8 buffers, all at command 0, and its worker was running. The APR read queue
  was in disk wait (`folio_wait_bit_common`) with 14 buffers. So the title's AMM work was backed up during a streaming
  burst.
- **fw451.** Labels and fences of a chain that fw451 leaves open cannot look done early. They are written by the
  GPU's own packets in the held commands. `chain_observe` (why 8) still submits every held chain when the title waits
  on the GPU through an API (event queue, wait idle). Nothing in fw451 writes a label from the CPU. What fw451 adds is a
  delay up to chainwd's next pass, which u29i did not measure. **The crash does not need fw451:** u29a, built without
  it, ended at the same site. This crash path does not wait on any GPU label; it records into an AMM buffer.

Proposed u29j (needs the top's GO):
- **Catcher af451** (`BC5_0451_AMM_FAIL`, normal only): at every AMM/APR recorder that returns non-OK, log once per
  buffer and kind:
  - the call, its arguments and the error;
  - the buffer's header (data pointer, size, write offset, command count);
  - BC5's state for that buffer: queued (in which queue, at which command), running, done, or never submitted, and
    its submission id;
  - how many records of each kind it holds.
  Also log when the title resets or re-sets a buffer that is still in BC5's queue or running: the title rewriting
  memory before BC5 has read it.
- **Measurement:** each AMM buffer's time from submit to start to done, and the PRT backing cost per command, so the
  backlog seen in u29i has numbers.
- **Fix:** none is proposed until af451 names the failing recorder and its error. If it is room, the fix is the
  console's record sizes, from a written source.
- fw451 stays on (it removes u29h's deadlock). Its deferral delay is logged too: from leaving a chain open to its
  submit.

## u29j: af451 (refused records, AMM times), as451 (AnyPS5's AMM record sizes, off) and run u29j (2026-12-06)

**Record sizes: BC5 against AnyPS5.** Source: AnyPS5 f145139, `core/libs/prx/libkernel/Apr/include/AprCommandBuffer.hpp`,
sizes taken by compiling the header. That header says the encoding is AnyPS5's own, so neither table is the
console's.

| Command | BC5 | AnyPS5 |
|---|---|---|
| Map | 0x20 | 0x28 |
| MapDirect | 0x30 | 0x28 |
| Unmap | 0x20 | 0x18 |
| MapAsPrt, UnmapToPrt | 0x20 | 0x18 |
| AllocatePaForPrt, ModifyProtect, ModifyMtypeProtect | 0x30 | 0x28 |
| Remap, MultiMap, RemapIntoPrt | 0x30 | 0x28 |
| wait on address/counter | 0x20 | 0x28 |
| write counter | 0x20 | 0x18 |
| write address | by value (`WriteAddressRecordSize`) | 0x20 |

**The title imports no measure function.** Read with `imports451.py` from the package's main module and its fakelib;
the list is private: `~/bc5-data/priv/t4/ampr-imports.txt`. Its libAmpr imports are the command buffers'
construct, destruct, Reset, SetBuffer, base address and current offset; WaitOnCounter, WriteAddress and WriteCounter;
ReadFile; the AMM recorders MapAsPrt, AllocatePaForPrt and Unmap; GetVirtualAddressRanges, GiveDirectMemory and the
AMM submit. So it sizes its AMM buffers and its per-buffer command limit from its own constants.

Build d/priv451u29j = u29i + `mkaf451.py` (libAmpr) + `mkaf451h.py` (host): normal `4ab4e8bc`, lean `31c4299b`.
- **af451** (`BC5_0451_AMM_FAIL=1`, normal only):
  - every record BC5 refuses, with the reason, the guest header, BC5's state, the records by kind and their size at
    AnyPS5's sizes, and where BC5 holds the buffer;
  - EINVAL of the three AMM recorders the title imports;
  - Reset or SetBuffer of a buffer still in BC5's queue (BC5 runs its own copy taken at the submit);
  - per AMM command kind, the run time; per AMM buffer, the queue wait and the run time (a line every 10 s);
  - fw451's deferral: from leaving a chain open to its submit.
- **as451** (`BC5_0451_AMM_SIZES=anyps5`, normal and lean, off): BC5's AMM records and measures at AnyPS5's sizes.
  BC5's executor keeps the commands host-side, orders them by record offset and runs those below the write offset.
  So only the offsets move, and measure, record and executor agree either way.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29j | u29j normal, 600 s, route v4 (16:07:45, clean boot of 14:30) | `u29j.words` (u29i's + `BC5_0451_AMM_FAIL=1`; sizes BC5's) | **failed, GPU hang (F956's signs) at about 164 s.** No record was refused, and the title passed the point where u29a and u29i asserted (126 to 147 s). 16:10:21: wh451's walk fired on a job timeout (slot 0, seq 4513); sw451's gfx dcb #4603 stands at its wait on 0x1055c00200 == 0x9aa1, value 0x9aa0 (one short, as before). 16:10:29: gfx_0.0.0 timeout (thread bc5-ring), reset succeeded. No frame after 172 s up to the 600-s stop (4,495 flips). Records `faults/wj451-20261206-161021-38793-{stacks,locks}.txt`, `faults/mo451-20261206-161024-38793-1.txt`, `faults/cx451-…`, `faults/wv451-…`, `faults/rs451-20261206-161736-38793-1.txt`; log `u29j.log.zst` |

What u29j shows:
- **No refusal, so af451 does not name buffer room.** The assert class did not come in this run. As the top set it,
  u29k with `AMM_SIZES=anyps5` waits until af451 names room.
- **The AMM work is slow, and it runs on the title's own thread.** af451's line at 150 s covers 161 buffers and
  10,873 commands. Later lines differ only after the hang.

  | Command | Count | Average | Longest | Total |
  |---|---|---|---|---|
  | Unmap | 2,073 | 15.6 ms | 112 ms | 32.4 s |
  | MapAsPrt | 2,074 | 15.6 ms | 133 ms | 32.4 s |
  | AllocatePaForPrt | 6,491 | 7.3 ms | 315 ms | 47.3 s |

  - A buffer ran on average 0.69 s, and the longest 9.3 s.
  - The queue wait was 0: under q451 an AMM buffer runs on its submitter while nothing is pending. So the title's AMM
    submit call itself takes those 0.7 to 9.3 s. On the PS5 the submit returns at once.
  - In about 150 s the three commands took 112 s. AllocatePaForPrt keeps the worker busiest by total; Unmap and
    MapAsPrt cost the most each.
  - This fits u29i's backlog (8 buffers queued while one ran) and a refusal when the title's ring of buffers runs out
    (not shown).
- **fw451's deferral.** 20 chains were left open. 10 delays were measured, all submitted by chainwd (why 9): average
  26 to 28 ms, longest 72 ms.
- **The hang is the GPU's alone.** At wj451's record no BC5 lock had a holder (g_chains_mu, g_dev_mutex, g_pl_mu, the
  ring mutexes, the slot's flush lock), and no chain was open. The locks file was finished only at the end of the
  run (its timings read 436 s), so writing it waited about 7 minutes (TODO(verify) on which lock). The thread states in
  the stacks file read T (stopped), because another catcher's stack read ran at the same time.
- The boot now has GPU kernel lines (16:10:29): no further run on it.

Next (the top's call):
1. Why does an AMM Unmap or MapAsPrt cost 15.6 ms? The reading to check: each one updates the GPU's PRT page table and
   waits on the GPU under the device lock (F957's follow-up 2/3).
2. A candidate: an AMM submit that returns at once (always queued to its worker, order kept), as on the PS5.
3. F956's hang again: the gfx dcb one short on 0x1055c00200.

## u29k: aa451 (the AMM submit always returns at once), ui451 (no wait for the GPU thread in Unmap, MapAsPrt and AllocatePaForPrt) and run u29k (2026-12-06)

**Where u29j's 15.6 ms per Unmap went**, read from the source before the build (the header of `mkui451m.py` has the
full path):
- Unmap calls KernelMunmap. That holds the guest memory lock (`g_memory_operation_mutex`) while it calls
  UnmapGpuRange. MapAsPrt's zero pages (KernelReserveVirtualRange with FIXED) and AllocatePaForPrt's map over a
  reserved range take the same path.
- UnmapGpuRange calls the renderer's GpuResourceManager::UnmapMemory: a SendCommandSync round trip to the kyty-gpu
  thread, whose loop is paced by the presenter.
- In direct mode that call's Vulkan flush is already skipped (exp 0156). What is left is the wait for the GPU
  thread's turn, plus its cache bookkeeping: buffer and texture caches (TextureCache calls the scheduler's Finish only
  when an image lies in the range), the page manager's OnGpuUnmap, the mapped-range set.
- So there is no whole-GPU idle wait, no TLB flush and no VA ioctl on this path. The cost is the guest call waiting,
  under the guest memory lock, for the renderer thread's turn.

**What was removed, and why each is safe** (ui451, `BC5_0451_UNMAP_NOIDLE=1`, direct mode only, normal and lean):
- The synchronous renderer call in UnmapGpuRange: the notice goes to a FIFO served by a host thread of its own
  (`bc5-gpumap`). A MapGpuRange made while notices are pending goes into the same FIFO, so map and unmap keep their
  order.
- Safe because: the memory manager's own state (ranges, backing, host maps) still changes at once under its lock; in
  direct mode the guest's GPU work goes through the backend, whose mappings follow the host's maps at the next submit
  and do not come through these notices; the PS5 does not make a memory command wait for a renderer thread; ordering
  of the guest's GPU work against AMM comes from the title's own AMM waits and labels.
- Open, `TODO(verify)`: a presentation image inside an AMM range would now be dropped from the renderer's cache after
  the unmap, not during it.
- No fence wait was added: nothing on this path waited on the GPU before.

**aa451** (`BC5_0451_AMM_ASYNC=1`, normal and lean; the tag am451 was already u7b's): q451's submit condition queues
every AMM submit to its queue's worker in submit order, even when the queue is empty. q451's per-queue order and its
counter-write wake-up are unchanged.

Build d/priv451u29k = u29j + `mkaa451.py` (libAmpr) + `mkui451m.py` (memory.cpp): normal `bd315123`, lean `4846dd38`.
d/priv451u29j deleted.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29k | u29k normal, 600 s, route v4 (16:36:29, clean boot of 16:20) | `u29k.words` (u29j's + `BC5_0451_AMM_ASYNC=1 BC5_0451_UNMAP_NOIDLE=1`; sizes BC5's) | **failed, the title's assert after a refused AMM record (u29a/u29i class), 58.9 s after the first frame**; exit 65 at 16:37:39, 1,673 flips, about 30 flips/s until then. No GPU kernel line on this boot. Log `u29k.log.zst` |

What u29k shows:
- **af451 names buffer room.** Two refusals, both "no room", on one guest buffer: size 0x10100, write offset 0x100f0,
  1,644 records. The first was a counter write (0x20 bytes), the second an AllocatePaForPrt (0x30 bytes). The title's
  `int 0x41` assert followed at once.
  - The buffer held 821 counter writes and 823 AllocatePaForPrt, nothing else.
  - At BC5's sizes: 821 x 0x20 + 823 x 0x30 = 0x100f0, the write offset.
  - At AnyPS5's sizes: 821 x 0x18 + 823 x 0x28 = 0xcd90, which leaves 0x3370 bytes free in the same buffer.
  - So by the u29j GO's rule (af451 names room, and the sizes differ), the next run is with `BC5_0451_AMM_SIZES=anyps5`.
  - Why u29j did not refuse is not shown. A hint: with the submit taking 0.7 s, the title may have put fewer
    commands in one buffer before submitting.
- **ui451 confirms where the time went.** On bc5-gpumap a notice took 0.21 ms on average (47 ms longest), over
  67,809 unmaps and 62,838 maps by about 50 s. That work is what a guest call used to do itself; the rest of u29j's
  15.6 ms was the wait for the renderer thread's turn. The deepest queue was 108,935 notices.
- **The AMM commands are now cheap**, at the refusal (u29j's averages in brackets):

  | Command | Count | Average | Longest | Total |
  |---|---|---|---|---|
  | Unmap | 2,530 | 77 us (15.6 ms) | 8.4 ms | 0.19 s |
  | MapAsPrt | 2,531 | 403 us (15.6 ms) | 981 ms | 1.02 s |
  | AllocatePaForPrt | 10,231 | 25 us (7.3 ms) | 9.3 ms | 0.26 s |

  - 350 AMM buffers ran (17,307 commands): queue wait 121 ms on average, 885 ms longest; run 31.6 ms on average,
    1.25 s longest. The AMM queue was empty at the refusal.
  - One MapAsPrt took 981 ms. Its cause is not read yet. It is a lead for the next run's timing lines.
- **fw451's deferral:** 9 chains measured, average 28 ms, longest 80 ms, all submitted by chainwd (why 9).

## u29l: the u29k build with AnyPS5's AMM record sizes (2026-12-06)

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29l | u29k normal, 600 s, route v4 (16:40:35, clean boot of 16:20) | `u29l.words` (u29k's + `BC5_0451_AMM_SIZES=anyps5`) | **failed, the same assert after a refused record, 60.6 s after the first frame**; exit 65 at 16:41:47, 1,679 flips. No GPU kernel line on this boot. Log `u29l.log.zst` |

**The refusal, at AnyPS5's sizes.** "No room" again, on a buffer of the same size: 0x10100 bytes, write offset 0x100e8,
1,828 records (u29k: 0x100f0, 1,644).
- The buffer held 911 counter writes, 913 AllocatePaForPrt, 2 Unmap and 2 MapAsPrt.
- as451 changes only the AMM kinds. The counter write stayed at BC5's 0x20 bytes (AnyPS5's write counter is 0x18).
  So: 911 x 0x20 + 0x8f08 (AMM at AnyPS5's sizes) = 0x100e8.
- The refused records were again a counter write (0x20) and then an AllocatePaForPrt (0x28), with 0x18 bytes left.
- **So the title fills its buffer to the brim by its own arithmetic.** With smaller records it put 184 more records in
  the same buffer and still ran out. The record count is not fixed: it follows the bytes. The title reads BC5's
  current offset (it imports that call), and its own idea of a record's size is smaller than what BC5 reported.
- **No size table fits with margin.** The smallest sizes that fit are bounded only from below by what the title had
  already written. It intended at least 912 counter writes and 914 AllocatePaForPrt (plus the 4 PRT-range records) in
  0x10100 bytes:
  - with a 0x18-byte counter write, AllocatePaForPrt at 0x28 just fits (47.9 bytes room per record);
  - with a 0x20-byte counter write, AllocatePaForPrt must be under 0x28 (39.9 bytes per record).
  - Both are lower bounds: the title meant to write more before its submit, so it would refuse again.
- `TODO(verify)`: the console's record sizes, from a written public source. Neither BC5's table nor AnyPS5's is the
  console's (AnyPS5's header says its encoding is its own). Until then the title's buffers overrun under any size
  table larger than the console's.

**What aa451 and ui451 did to the timings** (at the refusal; u29k in the middle, u29j at about 150 s on the right):

| Measure | u29l | u29k | u29j |
|---|---|---|---|
| Unmap, average | 64 us | 77 us | 15.6 ms |
| MapAsPrt, average | 395 us | 403 us | 15.6 ms |
| AllocatePaForPrt, average | 23 us | 25 us | 7.3 ms |
| AMM buffer: where it runs | worker | worker | the title's submitter |
| AMM buffer: queue wait, average / longest | 120 ms / 1.44 s | 121 ms / 0.88 s | 0 / 0 |
| AMM buffer: run, average / longest | 31 ms / 1.44 s | 32 ms / 1.25 s | 0.69 s / 9.3 s |
| AMM queue depth at the 10-s line | up to 9 | | (8 in u29i) |
| bc5-gpumap notice, average / longest | 0.25 ms / 42 ms | 0.21 ms / 47 ms | (inside the guest call) |
| bc5-gpumap deepest queue | 108,785 | 108,935 | |

- The submit call itself is not timed. With aa451 it only queues the buffer, so the title no longer waits 0.7 to
  9.3 s inside it.
- The queue depth of about 108,800 notices is reached before 30 s after the first frame. That is the load: about
  55,000 unmaps and 54,000 maps in one burst.
- The one long MapAsPrt (995 ms) is the very first one, in the first 10 s, before any AMM buffer finished. The same
  happened in u29k (981 ms). Later MapAsPrt calls stay under a millisecond on average.

**The failure point came earlier, at the same work.**

| Run | Fixes | End | Seconds after the first frame | File reads |
|---|---|---|---|---|
| u29i | fw451 | assert | 95.6 | 4,704 |
| u29j | + af451 | GPU hang (F956) | about 137 | 5,618 |
| u29k | + aa451, ui451 | assert | 58.9 | 5,191 |
| u29l | + AnyPS5's AMM sizes | assert | 60.6 | 5,932 |

With the AMM work fast, the title reaches the same streaming point about 35 s sooner and with more file reads done.
So the run progresses further per second; it is not a new early fault.

### The title's AMM buffer room, read privately (2026-12-06; title room check, private notes)

- **The title has no room check.** Its AMM recorder calls BC5's recorder and treats any error as fatal (the assert of
  u29a, u29i, u29k and u29l). It decides when to flush by counting commands against a limit held in its data. That
  limit is set at run time; the old memory dump holds no usable value.
- **It sizes its buffers by a fixed budget per command.** One allocation holds both command buffers:
  - APR buffer: 24 bytes per command + 0x100;
  - AMM buffer: 16 bytes per command + 0x100.

  The observed AMM buffer of 0x10100 bytes gives 4,096 commands.
- So the budget is one worst case per command, the same for every AMM kind (MapAsPrt, AllocatePaForPrt, Unmap, and
  the counter writes it adds at its flush). It is not a size per kind.
- What it implies: if the title is right on the console, every AMM record the console writes is at most 0x10 bytes.
  BC5's (0x20 to 0x30) and AnyPS5's (0x18 to 0x28) are both larger.
- This is the title's own sizing arithmetic, not a written record format. As the top asked, it is reported before any
  build. The console's exact per-kind sizes stay `TODO(verify)`.

## u29m: us451, every AMM, counter and wait record 0x10 bytes (`BC5_0451_AMM_SIZES=uniform16`) (2026-12-06)

**Why 0x10.** A title that runs on the console sizes its AMM command buffer at 16 bytes per command plus 0x100, and
treats any record error as fatal (title room check, private notes). So every record the console writes into an AMM
buffer is 0x10 bytes at most. BC5 keeps the real commands host-side, so the record size only moves the offset.
`uniform16` is one table for every title. `TODO(verify)`: the console's exact size per kind, from a written source.

**us451** (`mkus451.py`, normal and lean, a third value of as451's switch):
- Map, MapDirect, Unmap, MapAsPrt, UnmapToPrt, Remap, MultiMap, RemapIntoPrt, ModifyProtect, ModifyMtypeProtect and
  AllocatePaForPrt records: 0x10. Counter and counter-wait records, and address-wait records: 0x10. Their measures
  follow the same table.
- Write-address records keep their sizes by value (8, 12 or 16), already 0x10 at most.
- Not changed: the OnCompletion recorders' own 0x20 fallback records and measures, and the fixed 0x20 measure. A
  measure larger than the record only leaves room unused. The fourth title imports none of them.
- **Nothing in BC5 reads a record back out of the guest buffer** (checked in libAmpr.cpp). Only the header is read:
  data, size, offset, count, type. The executor orders the commands by their record offsets and runs those below the
  write offset. af451's refusal line names the table in use.

Build d/priv451u29m = u29k + `mkus451.py`: normal `38250e2a`, lean `80d8755c`. d/priv451u29k deleted.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29m | u29m normal, 600 s, route v4 (17:04:06, clean boot of 16:20) | `u29m.words` (u29l's with `BC5_0451_AMM_SIZES=uniform16`) | **failed, a GPU hang at about 72 s of run time**, after the 60-s point. Last flip at 71.8 s. BC5's job timeout at 17:05:2x (slot 29, seq 2046); kernel gfx_0.0.0 timeout at 17:05:30 on thread bc5-sw451, reset succeeded. No frame after that; the emulator ignored TERM and was killed (exit 137 at 17:09:44). Records `faults/{wj451-20261206-170521-41674-stacks,wv451-20261206-170523-41674-1,cx451-20261206-170524-41674-1,mo451-20261206-170524-41674-1,rs451-20261206-170529-41674-1,gp451-20261206-170529-41674-1}.txt`, `faults/stall-20261206-170529-41674/heads.txt`; log `u29m.log.zst` |

What u29m shows:
- **No record was refused.** The title passed its assert point (59 to 61 s after the first frame in u29k and u29l)
  with the same buffers. So the u29a/u29i/u29k/u29l class is fixed by the record size.
- **The next stop is a GPU hang.** sw451's job #2106 (gfx dcb), 4.1 s in flight, stands at an equal-wait on
  0x1055c00200, ref 0x36eb, value now 0x3753. sw451 calls it passed: the counter is past the reference, so it is not
  the standing wait. No queued APR or AMM buffer writes it. u29j's hang (F956) stood one short on the same label
  (0x9aa0 against 0x9aa1). The kernel timeout came on the catcher's own thread after BC5's timeout, as in u29j. Not
  read yet: the CP's position (wg451's walk, the heads file) and the waves.
- AMM at the last 10-s line: Unmap 56 us, MapAsPrt 533 us, AllocatePaForPrt 28 us on average; 241 buffers, queue wait
  44 ms on average (634 ms longest), queue 8. bc5-gpumap 0.22 ms per notice, deepest queue 108,907. fw451: 8 chains,
  average 39 ms, longest 86 ms.
- The boot has a GPU line now: no further run on it (a reboot is the top's call).

### u29m's hang read offline (2026-12-06)

**History first.** F956 has had two forms since u20b:
- the "one short" form: the gfx dcb stands at an equal-wait on 0x1055c00200 one below its reference, and its own
  release has not landed (u23b, u29d, u29j);
- the passed-wait form: heads.txt's "first unmet" guess is a wait the CP has already passed (since u20b, F956
  item 21).

rc451 also reported "a REWIND has no VALID 100 ms after the copy" in u26a, u29c, u29e, u29g, u29j and u29m.

**What job #2106 was really waiting on (u29m).** Not the counter. rl451 lists one record: the REWIND at the end of
the job (0x1055c05620, slot 29, seq 2046), VALID clear at the copy and still clear 10.1 s later, never built. wl451:
the job wrote every release of 0x1055c00200 up to 0x3753 (pieces 230 to 261). So the GPU ran the whole job and stood
at its closing REWIND, waiting for the title's next command words.
- **The title's render thread (guest-18) stood in BC5's flip gate** (fg451, in SubmitEopFlip: the only sleep in that
  path). The gate holds an EOP flip call while 16 flips are pending.
- In u29g's walk the record with no VALID had 2 flip calls after its registration, and then none for 2.4 s before
  the hang.
- Reading: the GPU waits for the title's VALID while the gate makes the title wait for the GPU's flips. The gate is
  BC5's own stand-in for the flip queue's depth (u4, `TODO(verify)` the PS5's), and a PS5 flip call does not wait for
  the GPU to reach a REWIND.

**Why the emulator ignored TERM.** SIGTERM goes to pl439's exit thread, which runs the exit drain before `_Exit`.
The drain waits for the GPU's jobs, and the hung job never ends. So the process stays until KILL. A small item, not
fixed: the exit drain needs a bound when a job is hung.

## u29n: gr451, the flip gate lets the title through while the GPU waits for VALID (2026-12-06)

Build d/priv451u29n = u29m + `mkgr451b.py` (backend: `bc5_gr451_waiting_ms`, the age of rc451's oldest record still
waiting for VALID) + `mkgr451h.py` (fg451's loop ends when that age is 1 ms or more; `BC5_0451_GATE_REWIND=1`,
default off; a line per release in normal): normal `92c52bcc`, lean `d66e52e8`. d/priv451u29m deleted.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29n | u29n normal, 600 s, route v4 (17:23:00, the top's clean reboot of 17:11) | `u29n.words` (u29m's + `BC5_0451_GATE_REWIND=1`) | **failed, GPU hang, the box went down.** Last frame change 62.5 s after the first frame. BC5's record at its submission timeout 70.1 s after the first frame (wg451, `faults/wg451-20261206-172421-8362.txt`, quick dump `faults/quick-8362.txt`). 17:24:24: gfx_0.0.0 timeout, reset succeeded, the CPG page fault at 0xfe0011000; comp rings timed out and reset. 17:24:34: gfx_0.0.0 timed out again, its reset failed, and bc5-gpu-watch crashed the kernel for a reboot (up 17:25). Log `u29n.log.zst` |

What u29n shows:
- **gr451 never fired.** No release line, no "no VALID" line. At the record all 5 rc451 records had VALID and were
  built. So this hang is not u29m's form.
- **It is the one-short form**, at the same point of the route as u29m (about 70 s after the first frame). The gfx dcb
  #2085 stands at the equal-wait on 0x1055c00200 == 0x3546, with the value 0x3545. No wave on the gfx ring.
- **The CP, read for the first time in this form** (wg451 at BC5's record):
  - CP_IB1 sits at the end of rc451's continuation image (pool buffer 5, 0 dwords left to fetch). The left-over
    CP_IB2 0x800100015000 is the same as in u28a, u29d and u29e.
  - CP_STAT shows CE_BUSY, and CP_BUSY_STAT shows CE_PARSING_PACKETS. CP_STALLED_STAT3 shows
    CE_WAITING_ON_CE_BUFFER_FLAG, and STAT1 shows ME_HAS_ACTIVE_CE_BUFFER_FLAG and ME_HAS_ACTIVE_DE_BUFFER_FLAG.
  - Reading (`TODO(verify)` the bit meanings against gc_10_1_0_sh_mask.h and the CE/DE counter packets): the constant
    engine waits on a CE RAM buffer the draw engine has not freed. That points at the CE/DE counter interlock, not at
    a shader.
  - Lead: the submit just before logged "1 INDIRECT_BUFFER packets NOP-ed (target unmapped, too deep or over the cap),
    1 of them chains". If a NOP-ed IB is a CE IB, or holds a CE or DE counter packet, the counters fall out of step and
    the two engines wait on each other.
- Next (offline first): read the quick dump's CE/DE counter registers and the NOP-ed IB of that submit (ib439). Then
  check whether every F956 one-short hang had such a NOP-ed IB before it.

## u29o: ic451 (every NOP-ed IB and why), if451 (follow host-readable IB targets), eb451 (exit bound) (2026-12-06)

History of the NOP path, grepped first: the line "N INDIRECT_BUFFER packets NOP-ed (target unmapped, too deep or over
the cap)" is exp 0439's ib439 (README item 26, `BC5_DIRECT_IB_CHAIN`, `bc5/ib_chain.hpp`). A chain keeps its
parent's depth and has a cap of 4096 pieces (`kMaxChainPieces`); a call keeps the old limits (depth 3, 64 pieces).
submit_impl NOPs any INDIRECT_BUFFER (0x3f) or INDIRECT_BUFFER_CNST (0x33) whose target (address, size) is not one of
the collected pieces. Every F956 hang run since u20b (u20b, u23b, u26a, u27a, u29c, u29e, u29g, u29j, u29n) logged one
submit of 337 dwords with one chain NOP-ed; no other title's records were found with it.

Build d/priv451u29o = u29n + `mkif451b.py` (backend: ic451, `BC5_0451_IB_CUT_LOG=1`; if451, `BC5_0451_IB_FOLLOW=1`)
+ `mkeb451h.py` (bc5LleAgc: `BC5_0451_EXIT_BOUND=1`, a TERM or INT ends the process within 15 s, exit 75): normal
`14143f56`, lean `26089e27`. d/priv451u29n deleted.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29o | u29o normal, 600 s, route v4 (17:37:18, clean boot of 17:25) | `u29o.words` (u29n's + `BC5_0451_IB_CUT_LOG=1 BC5_0451_IB_FOLLOW=1 BC5_0451_EXIT_BOUND=1`) | **failed, F956 one-short hang.** BC5's record 94.1 s after the start, exit 86 (`faults/20261206-173854`). The gfx head, job #3592 (a 337-dword dcb, seq 2327), stands at the equal-wait on 0x1055c00200 == 0x9b23 with the value 0x9b22; the 7 compute heads wait on labels the dcb writes. 17:38:55: comp_1.1.0, comp_1.0.1, comp_1.3.1 ... timed out and reset ("device wedged, but no recovery needed"); the box rebooted (up again about 17:40). Log `u29o.log.zst` |

What u29o shows:
- **ic451: 152 NOP-ed IBs, all of one kind.** Each is the last piece's chain: a 14-dword piece, a REWIND (op 0x59) at
  +8, an INDIRECT_BUFFER chain (op 0x3f, never 0x33) at +10 to a 34-dword target. Every target is GPU-mapped and
  host-readable ("mapped: a depth or cap limit, or not collected"). **None is CE work** (no INDIRECT_BUFFER_CNST).
- **if451 never fired** (0 lines): no target was refused by the mapped ranges, so following them changes nothing.
- **Why they are not collected:** the title writes the chain and then the REWIND's VALID after BC5 has read the piece.
  pi451 shows it on such a piece: "14 dwords, changed after its copy: 4 dwords differ in +9..+13, the first at +9:
  0x00000000 -> 0x80000000 (in packet op 0x59 at +8)". At collect time +10..+13 held no chain yet; at the copy they
  did. The found loop then NOPs the chain, and rc451 overwrites everything from the REWIND on with its hook and runs
  the title's tail (with the chain) as a continuation after VALID. So in a hooked piece the NOP drops nothing.
- **The case that does drop work:** when rc451 has no pool buffer for a REWIND, "its tail runs as copied", that is with
  the REWIND's VALID clear and the chain NOP-ed. A continuation can only take a buffer the job's BO list already
  names (`take(rec.pool_lim)`); the submit reserves the REWINDs it sees plus 4 spare, and nested REWINDs in a
  continuation use them up. u29o had 2 such cases; the second, "continuation #475: a REWIND without VALID at
  0x1055c01f80 +8, no pool buffer free", came just before the hung frame and in the 0x1055c0 range of the hung wait.
  u29c had one too (0x1055c03300 +8). u29e, u29g (other address), u29j, u29m and u29n had none at the same place, so
  this explains at most two of the nine F956 one-short hangs.
- **CE/DE counters:** neither the wg451 quick dump of u29n (`faults/20261206-172424/quick.txt`) nor u29o's holds the
  CE/DE counter registers (only CP_STAT, CP_CPF/CPC status, CP_IB1/IB2); CP_STAT is 0x94008600 in both. They cannot be
  read offline; the dump list needs them for the next hang (`TODO(verify)` the register names in gc_10_1_0).
- gr451 released the flip gate twice (18 lines in all with its banner); fps fell around 84.7 s (19 flips, a 509 ms
  gap). eb451 was not exercised (the run ended by BC5's fault record, not by a signal).
- Next: (1) rc451's pool never runs out for a nested REWIND (name every pool buffer in every job's BO list, or allocate
  the 64 at the first REWIND), behind its own switch, with a line when a REWIND would still go unhooked; (2) add the
  CE/DE counter registers to the quick dump. The one-short form without a pool-empty line (u29e, u29j, u29n) stays
  open.

## u29p: rp451 (rc451's pool whole), lw451 (late writes of the hung job), CE/DE registers in the quick dump (2026-12-06)

Build d/priv451u29p = u29o + `mkrp451b.py` (`BC5_0451_RC_POOL_FULL=1`: all 64 pool buffers at the first REWIND, so
every later BO list names them; a line for a REWIND still left without one) + `mklw451b.py` (`BC5_0451_LATE_WRITE=1`
with PIECE_DETECT: the root kept too, each ring's last finished job kept, and at a timeout or stall every dword of
the hung job and its ring's predecessor that changed after BC5 read it, listed with its packet): backend direct.cpp
`01926d89`, normal `e4ed4a9f`, lean `942edb97`. d/priv451u29o deleted. For this run only the hang helper's extra
names (`~/bc5-work/gpu-hang-quick-extra.txt`, the 48-name limit) carried CP_CE_COUNTER, CP_DE_CE_COUNT, CP_DE_DE_COUNT,
CP_DE_LAST_INVAL_COUNT, CP_CE_COMPARE_COUNT, CP_CEQ1_AVAIL and CP_CE_IB1/IB2 BASE_LO/HI, BUFSZ, OFFSET in place of
IH_VMID_8..15_LUT, GCVM_INVALIDATE_ENG7..11_ACK and ENG0_REQ; the file was put back after the run (md5 `90dce3e5`).

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29p | u29p normal, 600 s, route v4 (17:55:57, clean boot of 17:39) | `u29p.words` (u29o's + `BC5_0451_RC_POOL_FULL=1 BC5_0451_LATE_WRITE=1`) | **failed, GPU hang, the box went down.** Last frame change 69.4 s after the first frame with content; BC5's record 80.2 s after the start, exit 86 (`faults/20261206-175721`). 17:57:21: comp_1.2.1 and gfx_0.0.0 timed out; the box rebooted (up 17:58:02). Log `u29p.log.zst` |

What u29p shows:
- **rp451 worked and did not help.** The pool was 64 buffers from the first REWIND; no REWIND went without a buffer
  (0 "no pool buffer free" lines, 0 rp451 refusals). The hang came anyway, earlier than in u29o. rc451's empty pool
  is not the cause of F956 (u29o's case was a coincidence or a second effect).
- **The CE has no work, so the CE/DE interlock is ruled out.** CP_CE_COUNTER, CP_DE_CE_COUNT, CP_DE_DE_COUNT,
  CP_DE_LAST_INVAL_COUNT and CP_CE_COMPARE_COUNT are 0. CP_CE_IB1 and IB2 are 0 (base, size, offset), and
  CP_CEQ1_AVAIL is 0x02000007. CP_STAT is 0x94008600 as in u29n and u29o, so its CE bits are the idle CE's state, not
  a CE wait.
- **lw451: the only late title writes in the hung job and its predecessor are the REWIND tails.** Job seq 2005 (the
  hung dcb) has piece 17 (0x1055c03280, 14 dwords): +9 0 -> 0x80000000 (the VALID of the REWIND at +8) and
  +11..+13 the chain written after it. Its predecessor, seq 2004, has the same in piece 187 (0x1055c01e00). rc451
  covers both. No other copied piece of either job changed (17 of 18 and 187 of 188 equal).
  - The "root" changes are not the title's: piece 0 is BC5's own host buffer (0x7f12c02ec810, the same for both
    jobs). seq 2005's next submit reused it, then it was freed (0x00007f12... words of the allocator).
  - So BC5's early copy misses no title write beyond the REWIND tails in these two jobs. The PS5's
    read-at-execution difference shows nowhere else here.
- **The wait is not one short this time.** The gfx head (job #2143, seq 2005) stands at the equal-wait on
  0x1055c00200 == 0x3987, while the label reads 0x39e3 (CPU view), that is past the reference by 0x5c. The label's
  only writer is the same dcb. The first timeout was a compute job (acb ring 4 seq 7), and every compute head shows
  "no standing wait found".
  - Reading (`TODO(verify)`): an equal-wait on a counter that is already past never ends; on the PS5 it would end
    only if the CP saw the exact value. Either the CP stands at an older wait than the walk names, or the label
    jumped past 0x3987 without the CP seeing that value.
- gr451 released the flip gate 5 times; ic451 NOP-ed 5 chains (REWIND tails, as in u29o).
- Next: find who writes 0x1055c00200 and in what steps (the dcb's own WRITE_DATA/RELEASE_MEM to it, per frame or
  per chunk), and whether the equal-wait ever saw its value; a GPU-side trace of that label's writes in the last
  frames before the hang.

## u29q: lt451, a trace of the label 0x1055c00200 (2026-12-06)

Offline first (title room check, private notes; dumps of u29p's hung job): the label's only writes are pairs in each
chunk of the gfx dcb, a RELEASE_MEM (EOP, 32-bit data V, DST_SEL 1) followed 12 dwords on by a WAIT_REG_MEM (memory,
function ==, reference V). Consecutive chunks carry V, V+1, ...: 122 pairs in u29p's hung job.

Build d/priv451u29q = u29p + `mklt451b.py` (`BC5_0451_LABEL_TRACE=<hex address>`, off by default): backend direct.cpp
`6b90d8b1`, normal `a8ac58d2`, lean `b1ca6d16`. d/priv451u29p deleted.
- **Static part.** Every image BC5 builds, as the CP will run it (a job's copy at the submit, after rc451's hooks; each
  rc451 continuation at its build), is scanned for packets that write or wait on the label. Each one is kept as a
  site: image, nest, slot, piece, offset, op, value. Two things are logged at once: a torn pair (release V, then an
  equal-wait W != V in the same piece), and a release value carried by two images.
- **Run-time part.** A sampler thread reads the label continuously and keeps every change of its value with its time.
  Steps back and jumps of more than 1 are logged.
- **At a timeout or stall:** the last 160 changes, each with the image that carries that release, and the last 240
  sites with the guest's value now and whether the sampler saw it.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29q | u29q normal, 600 s, route v4 (18:10:57, clean boot of 17:58) | `u29q.words` (u29p's + `BC5_0451_LABEL_TRACE=0x1055c00200`) | **failed, GPU hang, the box went down.** BC5's record 83.6 s after the start, exit 86 (`faults/20261206-181224`, `faults/wg451-20261206-181221-6891.txt`); the box was back at 18:13:03. Log `u29q.log.zst` |

What u29q shows:
- **The double/missing-write hypothesis is refuted for the images BC5 builds.** 39,566 sites were scanned, with 0
  torn pairs and 0 release values carried by two images. Every release value sits in exactly one image, and in that
  image its equal-wait has the same value.
- **The label follows the images' order up to the stop.** The last changes are 0x4f5c ... 0x4fa1 from job #2481 (slot
  29, pieces 43 ... 278, in order), then 0x4fbd from job #2488 piece 1 +1160, then on to 0x4fef. After that the label
  stays at 0x4fef. (The values in between were too short-lived for the sampler, 0.12 ms for 28 releases.)
- **The hang walk's "stands at" is wrong for this label.** heads.txt says the gfx head stands at the equal-wait on
  0x4fa2 with the value 0x4fef. But the label passed 0x4fa2 in order, through 0x4fbd to 0x4fef. The walk names the
  first equal-wait whose reference differs from the label now, and on a counter every earlier wait fits. So u29n's and
  u29o's "one short" and u29p's "past by 0x5c" are not the CP's position. This rewrites F956's reading of those runs.
- **Where the CP really stops:** CP_IB1 is at the end of rc451 continuation #128 (pool buffer 0 +0xbd80, 0 dwords left
  to fetch; seq 2080, nest 0). The same was true in u29n and u29p (the end of a continuation image). #128 carries
  releases on to 0x500e, and the title's guest words hold the same values. The label stopped at 0x4fef, so the next
  release (0x4ff0) never landed: either the work before it never finished (an EOP that does not come) or the ME
  never reached it. CP_STAT is as before: PFP busy, ME idle, RING_FETCHING_DATA.
- **99 steps back in the CPU's view** (for example 0x3a00 -> 0x39e3 and 0x3987 -> 0x3977, the values of u29p's
  record) and 3,240 jumps. Since no value is carried by two images, a step back is not an older release running
  twice. `TODO(verify)`: it is probably the CPU's view of GPU writes (a stale CPU cache line, or an L2 write-back
  order). The sampler and the walk read the same CPU view, so u29p's "value now" may itself be stale.
- Next: what lies in continuation #128 between the wait on 0x4fef and the release of 0x4ff0, and why the CP does not
  get past it. Concretely, dump the continuation image around the site after the label's value at the stall (the
  dump prints sites by value, not the last 240), and read the CP's ME/PFP position at that point (CP_ME/PFP header
  history from the quick dump).

## u29r: vw451 (the CP's window after the label's value), vc451 (is the CPU's view of a GPU label stale) (2026-12-06)

Offline first, from u29q's quick dump, the header history. The ME's last packets end at a DISPATCH_DIRECT. The PFP's
end at a WAIT_REG_MEM (0xc0053c00) after four BC5 NOP fills (0xffff1000). The PFP holds a wait the ME never got: a
PFP-engine wait (rc451's hook on gfx is one; title waits can be too). `TODO(verify)` the order of the 8 history
reads.

Build d/priv451u29r = u29q + `mkvw451b.py`: backend direct.cpp `44f303b0`, normal `65cf083c`, lean `d862db30`.
d/priv451u29q deleted.
- **vw451 (`BC5_0451_LABEL_WINDOW=1`):** lt451's sites now keep where their image lies in GPU-visible memory (the slot,
  or the rc451 pool buffer). At a job timeout the packets from the release of the label's value now to the release of
  the next value are decoded from that memory, every wait with its address, reference and the address's value now
  (clflush, or the pool). Then come the PFP-engine waits, the REWINDs and the last packets of every rc451 image still
  held.
- **vc451 (`BC5_0451_VIEW_CHECK=1`):** lt451's sampler reads the label cached and after a clflush and logs differences.
  gp451's GPU view (COPY_DATA through L2 and from memory) is started at the job timeout on its own thread; in u29q it
  never ran.
- For this run only, the hang helper's `~/bc5-work/gpu-vm-decode.txt` held `N@0x1055c00000 1` for VMIDs 1-8 (the PTE of
  the label page); it was put back afterwards.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29r | u29r normal, 600 s, route v4 (20:05:35, the clean boot of 18:13) | `u29r.words` (u29q's + `BC5_0451_LABEL_WINDOW=1 BC5_0451_VIEW_CHECK=1`) | **failed, GPU hang, the box went down.** BC5's record 84.0 s after the start, exit 86 (`faults/20261206-200702`, `faults/wg451-20261206-200659-7862.txt`, `faults/gp451-20261206-200653-7862-1.txt`); the box was back at 20:07:42. Log `u29r.log.zst` |

What u29r shows:
- **The CPU's view of the labels is not stale.**
  - The label page's PTE is snooped: V=1, S=1, MTYPE NC, in VMIDs 5 and 6 (umr's vm-decode through the helper). So the
    GPU's writes to the title's memory are seen by the CPU's caches.
  - gp451 ran at the timeout. For every waited label of the 5 jobs in flight, the CPU's value, the GPU's L2 view and
    the GPU's memory view agree (0x4c02 on 0x1055c00200, 0x83e on every compute label).
  - vc451's cached and clflush reads differed 2,000+ times. In the lines logged, memory was always ahead by 1 to 8: a
    GPU write between the two reads.
  - The steps back stay (102) on the memory reads, so they are not a CPU-cache effect. `TODO(verify)` what they are.
    rc451's VALID poller reads a word the title's CPU writes, so it is outside this question.
  - Host-side pollers therefore see current values on this evidence.
- **What every queue waits for:** each compute head waits (fn >=) on a label for 0x83f, and each label reads 0x83e:
  - ring 0 (#2371) on 0x10042787c0;
  - ring 1 (#2372) on 0x1004278ba0;
  - ring 2 (#2373) on 0x10042788e0;
  - ring 3 (#2374) on 0x1004278780.
  gp451's writer ledger: these labels are written to 0x83f by the gfx dcb #2370 (seq 2108, pieces 89, 107, 140, 176,
  181), and their last writes seen are 0x83e or older.
- **The gfx side.** CP_IB1 is at the end of rc451 continuation #123 (pool buffer 5), again the end of a continuation
  image. #123 is built and holds 5 title PFP-engine waits (fn >=) on compute labels for 0x83f (0x1004278900,
  0x1004278b40, 0x10042787a0, 0x1004278b80, 0x1004278bc0). All read 0x83e; those labels are written to 0x83f by the
  compute jobs. The PFP header history ends at a WAIT_REG_MEM after BC5 NOP fills, as in u29q. So the PFP is most
  likely stopped on one of those title PFP waits, and the compute rings wait for 0x83f writes in the dcb behind it: a
  cross-queue wait cycle at one frame (0x83f). `TODO(verify)` which wait: the window walks images in layout order,
  which is not the order the CP runs pieces in.
- **The label 0x1055c00200 (0x4c02)** was released and passed in continuation #122 (nest 6, slot 26). The next release
  (0x4c03) is in job #2370's image. The "stands at 0x4c03" of heads.txt is the walk's guess again (u29q).
- Next: the order in which the CP enters pieces. A per-piece mark (a WRITE_DATA of the piece's id into a BC5 page at
  the start of every piece of every job and continuation image) gives the exact piece the CP stands in and the one
  before it; with that, which of the waits of the cycle came first. Then compare the order of this frame's cross-queue
  writes and waits with the title's own order (is a compute write the dcb waits for queued behind a BC5 hold, a slot,
  or an rc451 REWIND that the PS5 would not hold?).

## u29s / u29t: pm451, a GPU-clock mark before every copied piece and the title's chain order at a timeout (2026-12-06)

The top's order: list the pieces of the hung dcb in the title's chain order, with their compute-label writes and waits,
next to the order the marks show the CP ran them. It should say which of three it is: BC5 runs pieces in another
order, the writer is on another queue, or a wait is decoded differently.

- **Build.** `mkpm451b.py` after `mkvw451b.py`; words as u29r plus `BC5_0451_PIECE_MARK=1`; the same unit and args.
  - Each piece BC5 copies (job pieces after the root, every continuation piece) gets an 8-dword gap in front of it.
    The gap holds COPY_DATA of the GPU clock (SRC_SEL TIMESTAMP, COUNT_SEL, WR_CONFIRM, DST memory) into its own entry
    of a reserved rc451 pool buffer, then two NOPs. Fields from Mesa 0866ae7 `src/amd/common/sid.h` lines 98-115.
  - A non-CE INDIRECT_BUFFER that BC5 points at the piece enters at the gap, 8 dwords longer.
  - At a timeout, each gfx job with some of its marks run and some not is walked from its root as BC5 read it, in the
    title's order: calls and chains followed, a REWIND's tail followed as the next segment, the guest's memory read
    now.
- **u29s** (priv451u29s, normal `3b6976de`, 20:28:57; void, a catcher defect). The marks used the PFP engine on gfx.
  - The first gfx job timed out at 7.1 s, with its one mark not run.
  - The PFP header history ends at the COPY_DATA (0xc0044000): the PFP hung on a PFP-engine COPY_DATA of the GPU
    clock.
  - Fault record `~/bc5-data/captures/faults/20261206-202907`; GPU reset and reboot at 20:29:44.
  - Fixed in u29t: the ME engine on both ring types, as radv writes its timestamps (Mesa 0866ae7
    `src/amd/vulkan/radv_query.c` line 2832).
- **u29t** (priv451u29t, normal `7864c0ce`, the clean boot of 20:29:44, 20:38:18). F956's hang again, at 88.6 s: GPU
  fault record `~/bc5-data/captures/faults/20261206-203950`, reboot. Log `~/bc5-work/exp0451/u29t.log.zst`.
  - **No order difference.** The hung dcb is job #3027 (seq 2188, frame 0x87f): 255 of its 313 marks ran.
    - In the GPU clock's order the 255 ran exactly in the title's chain order: 0 out of order, and every one maps to a
      title-order segment.
    - The last mark that ran is title segment #404 (rc451 continuation #307, piece 90). The next segment's mark (#406,
      piece 91) did not run.
  - **No decode difference.** The job holds 8 PFP-engine waits on compute labels (dword 1 0x115: memory, fn 5 = >=,
    PFP; Mesa 0866ae7 sid.h lines 91-95). 7 are met; one is not:
    - #404 +113 waits on 0x1004278bc0 >= 0x87f and reads 0x87e.
    - The PFP header history ends at a WAIT_REG_MEM after BC5's NOP fills, as in u29q and u29r.
  - **The writer is on another queue, and two of them ran at once.** 0x1004278bc0 is written only by compute jobs.
    - Each frame, a job on a rotating guest compute queue waits on 0x1004278ba0 >= its frame, dispatches, and releases
      0x1004278bc0 = its frame. Captures (`~/bc5-data/captures/play-20261206-2038/gc`, title room check, private
      notes): queues 8, 48, 32, 40, 32, 0 for frames 0x878 to 0x880.
    - Frame 0x87f's writer is capture rr-003029 (guest queue 32, ring 3). It was not in flight at the record: its
      fence had signalled, so its release had run.
    - Yet the label reads 0x87e, the value of frame 0x87e's writer, rr-003024 (queue 40, ring 0). The two ran at the
      same time on different rings: rr-003024 was submitted about 19 ms before rr-003029, and both finished within the
      same 8 ms (the journal's timing lines in the record, 78.499 to 78.526 s).
    - So the older frame's release very likely landed last: a step back from 0x87f to 0x87e. The dcb's >= wait then
      cannot pass until 0x880, which needs the dcb itself.
    - `TODO(verify)`: the step back is inferred from the fence and the value now; nothing sampled this label.
  - **The compute heads are not in a cycle.** All six (rings 0 to 5) wait on their labels for 0x880 (the next frame),
    and their labels read 0x87f. The writers of 0x880 are in the next dcb #3036, queued behind #3027 on the gfx ring.
    u29r's reading of "a cycle at one frame" does not hold here.
  - **A second sign of steps back.** Segment #404 has ME equal-waits on the gfx counter 0x1055c002e0 at +14 (0x31c9),
    +137 and +201, and the counter reads 0x31bf. Yet the ME's newest header is a draw (0xc0012d00), not a wait, and umr
    found no active waves. The ME is therefore past +14 and the counter fell back by 10. lt451 counted 199 steps back
    on the trace label this run. `TODO(verify)` who writes the older values.
  - Cost of the marks: the run reached 88.6 s, inside u29o to u29r's 80 to 94 s.
- **Answer to the three:** neither the order nor the decode. The 0x87f write the dcb waits for comes from a compute
  queue. BC5 runs consecutive frames' writers of that label on two rings at once, and the older frame's write landed
  after the newer one's. If the PS5 runs those guest queues' jobs in submission order (or one after another for some
  other reason), the step back cannot happen there. `TODO(verify)` how the PS5 orders them.
- Next (proposal):
  - Catcher: the label trace on several addresses at once (0x1004278bc0 and 0x1055c002e0 next to 0x1055c00200),
    recording each change with the image and ring that released it, and every host-side write BC5 makes into those
    labels' pages. This shows the step back and its writer directly.
  - Fix candidate, own switch: a compute job whose release targets a label that a still-running job on another ring
    also releases waits for that job by kernel fence (exp 0430's add_next_submit_dependency). This keeps each label's
    releases in submission order, keyed on run-time state.

## u29u: the multi-label catcher (ml451) and the queue log (ql451), 2026-12-06 21:03

- **Build:** priv451u29u = u29t + mkml451b.py (ml451 and lo451) + mkql451h.py (ql451). Normal `5ef64b3a`, lean `dc71ab51`.
- **Words:** u29t's words + `BC5_0451_LABEL_MULTI=0x1004278bc0,0x1004278ba0,0x1055c002e0,0x1055c00200` +
  `BC5_0451_QUEUE_LOG=1`. The fence candidate (`BC5_0451_LABEL_ORDER`) is built in and was **off**: this was a
  catcher-only run.
- **Run:** clean boot 20:40 (no GPU line), one run, started 21:03:22. Result: a gfx timeout at about 21:04:37 (t ≈ 85 s),
  then a ring reset, a failed second reset, and the box rebooted itself (up at 21:05:28). This is the first failure, so
  the series ends. Log: `exp0451/u29u.log.zst` on the box; GPU-wait lists in
  `~/bc5-data/captures/faults/gp451-20261206-210439-10058-1.txt`.
- **(1) The writer's packet.**
  - The title writes the frame number with RELEASE_MEM: event 0x28 with event_index 5 (end of pipe), DATA_SEL 1
    (32-bit data), DST_SEL TC_L2. It is a plain write, not an atomic and not a max.
  - BC5 copies it 1:1 except DST_SEL: policy uc439 (default on) turns TC_L2 into MEM. `BC5_0448_REL_L2=1` undoes that, and
    is a known regression (F949).
  - In u29u the compute-written label 0x1004278bc0 **never stepped back** (0 of 67 steps back). The packet is not what
    reorders it.
- **(2) Guest queues and pipes.** ql451 logged all 56 registered queues.
  - Words a, b, c = 1|2, 0..3, 0..7 in order, one queue per (a, b, c).
  - Guest queue 32 is (a 2, b 0, c 0) and guest queue 40 is (a 2, b 1, c 0).
  - Under exp 0012's reading (engine, pipe, queue), they are two different pipes on the console as well. So the console
    can run them side by side too; BC5's two rings are no mapping difference.
  - `TODO(verify)`: the word meaning is exp 0012's working hypothesis.
  - Side note: the doorbell-slot field printed 0xc for every queue, so ql451 reads the wrong field; this does not affect
    a, b, c.
- **(3) A wait passed too early.**
  - ml451 compared every guest wait on the four labels with BC5's copy and found **0 waits not held as the guest holds
    them**. BC5 drops or weakens none of them.
- **The steps back are gfx on gfx, from a re-run continuation.**
  - Counts: 67 steps back in all. The trace label 0x1055c00200 had 45, the gfx counter 0x1055c002e0 16, and the gfx
    frame number 0x1004278ba0 6. Every older value's writer is a gfx continuation or gfx job, never a compute job.
  - The same built image releases twice, about 20 ms apart. On 0x1004278ba0, continuation #49 piece 28 wrote 0x831 at
    −2220 ms. Continuation #51 piece 53 then wrote 0x832, #49 wrote 0x831 again at −2200 ms, and #51 wrote 0x832 again.
    The same happened with #14/#18, #18/#21, #25/#28 and #28/#30.
  - On 0x1055c002e0, continuation #51 pieces 81, 87 and 135 ran at −2195 ms and again at −2187 ms.
  - Many of the trace label's older values come from "piece 1 +0" of an older continuation: its first piece is run again.
  - So BC5 runs rc451's continuation images more than once. A compute-ring overlap cannot explain this, and a fence
    between compute rings would not touch it.
- **The hang this time.**
  - Gfx job #2268 (seq 2098, frame 0x833) stops at title order #168 +41: a PFP wait on 0x10042787e0 ≥ 0x833, which reads
    0x832. Its writer is on a compute queue.
  - Compute job #2269 (ring 0, seq 60, frame 0x833) waits on three labels:
    - 0x10042787c0 ≥ 0x833: met;
    - 0x1004278b20 ≥ 0x833: met, written by #2268;
    - 0x1004278920 ≥ 0x833: not met, reads 0x832.
  - 0x1004278920 is written only by a 5366-dword compute job, once per frame. The last one, #2266 on ring 2, wrote 0x832.
  - No ring has a job for 0x833 in flight or waiting to begin. The writer of 0x1004278920 = 0x833 never reached the
    kernel.
  - `TODO(verify)`: whether the title had not issued it yet (its CPU waiting on something this gfx job gates), or BC5
    held it.
- **Catcher defect:** the wl451/gp451 ledger lists compute releases to 0x10042787e0 under 0x1055c00200 (u29t). Its
  writer lists are not to be trusted for that address.
- **Fix switch used:** none. The fence candidate stays off and unproposed: its premise (compute writers of one label
  overlapping) was not seen; 0x1004278bc0 did not step back.
- Next (proposal):
  - **Catcher:** why a built continuation runs twice. Log each REWIND release and trampoline entry of rc451's pool
    buffers with the buffer's generation, and the CP's fetch address at each re-entry.
  - **Catcher:** who issues the 5366-dword compute job for the next frame. Log the title's submits to that queue (time,
    frame value) next to the gfx job's progress, to tell "not issued" from "held by BC5".

## u29v: continuation life (cc451), the title's calls at the hang (cn451), 2026-12-06 21:23

- **Build:** priv451u29v = u29u + mkcc451b.py (cc451 inside rc451; ml451's two-image check and built-release list;
  cn451). Normal `a4ba19c8`, lean `0791e01d`.
- **Words:** u29u's words. `BC5_0451_LABEL_MULTI` now lists six labels: u29u's four + 0x1004278920 + 0x10042787e0. Added
  `BC5_0451_CONT_LIFE=1 BC5_0451_CALLS_AT_HANG=1`. The fence candidate stays off; no fix switch was on.
- **Run:** clean boot 21:05:28 (only the gpu-watch start line), one run started 21:23:03. At t ≈ 64 s a **compute**
  job timed out (kernel: comp_1.1.0 timeout at 21:24:18), then more ring resets, and the box rebooted itself (up
  21:24:59). This is a different failure from u29t/u29u's gfx wait on the frame label. It is the first failure, so the
  series ends. Log: `exp0451/u29v.log.zst` on the box.
- **The hang:**
  - Compute job #2099 (ring 1, seq 36) waits 0x1004278780 ≥ 0x7e2, which reads 0x7e1.
  - Every other compute head waits on its own frame label for 0x7e2 or 0x7e3.
  - The gfx jobs #2093 and #2103 (seq 2015, 2016) wait on equal-waits on the trace label 0x1055c00200 (ref 0x35cc, now
    0x35cb).
  - `TODO(verify)`: which of these is first; this run's records do not say.
- **cc451, the main lead (continuations releasing twice).**
  - The first REWIND without VALID came only at gfx seq 2012 (about 2.1 s before the hang), so 9 continuations were
    built in all: 5 nested at seq 2012, one each at 2013 to 2016.
  - None of the anomalies the top named occurred:
    - 0 REWINDs registered again while their earlier record lived;
    - 0 buffers handed out while held;
    - 0 guest pieces in two kept continuations, and 0 in a continuation and a job submitted within 60 ms;
    - ml451: 0 releases built into two images within 200 ms.
  - Each record's REWIND dword 1 read 0x80000000 at its build. Its tail was a 4-dword chain (INDIRECT_BUFFER header,
    the next segment's address, size 0x10, and a fourth word) to the next guest segment.
  - Buffers were freed only after their job's fence. Buffer 1 went through generations 1 to 3, each after a free.
- **Yet the steps back are still there.** 20 in all: 16 on the trace label and 4 on 0x1055c002e0, none on the frame
  labels.
  - Their older values come from continuations that were already freed. For example, step back #10 writes 0x354c,
    released in continuation #6's piece 132, built 64.8 ms before the step back. Continuation #6's job (seq 2013)
    passed its fence about 29 ms after the build, and buffer 6 was never handed out again.
  - So nothing BC5 built or registered (no second record, no second image) carries the older value again. Whatever
    runs the old release runs code that ml451 does not scan.
  - The one such path in the build: pieces that ip448 (`BC5_0448_IB_INPLACE`, a shared default, on) runs **in place**
    from the title's memory. ml451 skips them, and the CP follows the title's own IB and REWIND words there at run
    time. If one of them still chains to last frame's segment, or the title reuses that memory before the CP gets
    there, the CP would run old commands.
  - `TODO(verify)` with a catcher on the in-place pieces' chains and REWINDs.
- **cn451 (the CPU side).**
  - The title's last 160 calls (wh451's ring) and every guest thread's sync call (ls451) were written to stderr this
    time.
  - In the last 2 s only BC5's own bc5-ring thread made calls (2-dword acbs). The title's render thread (guest-18) made
    its last dcb and flip calls about 1.99 s before the timeout, and is now in no sync call.
  - Most worker threads have waited on event flags and semaphores for about 1.97 s, and game-main waits on a semaphore
    that guest-18 signals.
  - A full reading of who waits for what is open.
- **ml451's wait comparison found 4 compute jobs (#2087, #2089, #2106, #2107) whose BC5 copy differs from the
  title's root at a wait on a frame label.**
  - For #2087 and #2106 the offset is at or past the copied length (a 0 printed), so the root's copy ends before it:
    probably words after a chain that never run. `TODO(verify)`.
  - For #2089 and #2107 the copy holds other packets at +906 (the end of a packet, then a RELEASE_MEM header).
    `TODO(verify)` in the title room (private notes) whether these are a catcher alignment error or a wait BC5 drops.
  - u29u had 0 such cases.
- **Fix switch used:** none.
- Next (proposal):
  - **Catcher on ip448's in-place pieces:** at each submit, the chain IBs and REWINDs in the in-place pieces (target,
    VALID). At the job's end, the same words again: did the title rewrite them before the CP ran? Add their releases
    to ml451's sites.
  - **A/B:** one run with `BC5_0448_IB_INPLACE=0` (every piece copied). If the steps back go away, in-place execution
    is the cause.

## u29w (2026-12-06 21:41, private build priv451u29w, one clean boot)

- **Build:** u29v plus `mkip451b.py` (ip451, `BC5_0451_INPLACE_WATCH`: the pieces ip448 runs in place and every REWIND
  with VALID set at the submit, compared with the title's memory at the job's fence; ml451 scans in-place pieces too;
  ml451's wait comparison now looks for the same WAIT_REG_MEM anywhere in BC5's copy) and `mkcn451h.py` (cn451 calls
  wi451's sampler on the title's last dcb submitter at a job timeout, before the box goes down). Normal and lean rc 0.
- **Boot:** 21:24:59 (the self-reboot after u29v), no GPU line; the two module-load WARN traces of every boot only.
- **Settled offline before the run (top's point 2):** the two compute copies (#2089, #2107) that differed from the
  title's root at a frame-label wait are a catcher misalignment, not a dropped wait. BC5 inserts packets into its root
  copy (syncs, waits, ds439 points); in u29v the copy is shifted by +84 dwords there, and the same WAIT_REG_MEM sits at
  the shifted offset (checked against gp451's lists). #2087 and #2106 compared past the copy's end. ml451 now searches
  the whole copy. Also noted: wl451's ledger names wrong writers for 0x10042787e0 (catcher defect, not fixed).
- **Result:** gfx ring timeout at 21:42:32 (about 80 s in); compute rings 1.2 and 1.3 timed out behind it; the page
  fault at vmid 0 from CPG comes after the ring reset (a reset effect). The box rebooted itself at 21:43:14.
  Log `u29w.log.zst` (box, exp0451); private files under the faults dir, 20261206-2142*.
- **ip451:** 2179 jobs, **0 pieces run in place** (ip448 took none on this title), 6232 REWINDs with VALID set at the
  submit, **0 rewritten before the fence**, 0 VALID-clear REWINDs in place. The stale-REWIND hypothesis of u29v is
  refuted: BC5 never followed a REWIND the title rewrote, and in-place execution does not occur.
- **ml451:** 5 steps back on 0x1055c00200 again (values from images no longer kept), 0 waits held differently, 0
  releases built into two images. The hung job passed all those waits; they are not this hang.
- **Where the gfx job stands (pm451, vw451, gp451):** job #2175 ran 151 of its 157 marks. In piece 151 (2937 dwords,
  the title's per-draw drain pattern: RELEASE_MEM end-of-pipe of N to a trace label, then WAIT_REG_MEM == N) the label
  stands at 0x15d: the release of 0x15e at +1787 never landed. So the draws between +1639 and +1787 never retired.
  sw451's "stands at the 0x3856 wait" is wrong (that wait passed; the label is a counter past it).
- **GPU state (wg451, wv451):** CP_STAT busy with EOP_DONE_BUSY and COHER_CNT_NEQ_ZERO; GRBM GE_BUSY and SPI_BUSY.
  189 waves resident, almost all of one pixel/compute shader: 78 at one PC with EXEC 0, 39 at an `s_waitcnt`, the rest
  spread over the next few hundred bytes. So waves of one draw do not finish: a shader stuck on memory (loads not
  returning, or a loop on a value) rather than a command-stream fault. `TODO(verify)` in the title room (private
  notes): the shader's code at that PC and what it reads.
- **cn451 (top's point 1):** the render thread (guest-18) is not polling a GPU label from guest code. All 9 samples
  over 274 ms show the same host stack: `Bc5LleVideoOut::SubmitEopFlip` → nanosleep (mo451's symbolised stack), i.e.
  BC5's own flip path waiting for the frame's jobs (the drain at the flip). ls451 does not count that call, which is
  why it looked like "in no sync call". It waits on the hung gfx job: an effect, not the cause.
- **Arm B (`BC5_0448_IB_INPLACE=0`) not run:** with 0 in-place pieces in arm A the switch changes nothing on this
  title, so the run would repeat arm A. Reason recorded per the no-repeat rule.
- **Fix switch used:** none.
- Next (proposal): catch the stuck draw. At the 2.5-s mark, read the stuck waves' shader (address, the draw packet
  that bound it, its descriptors and the memory it reads) and whether that memory is written by a compute job still
  queued or by one whose release stepped back.
