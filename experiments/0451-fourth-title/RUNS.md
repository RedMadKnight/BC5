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
- The game thread loops at eboot 0x83f97f4. Each pass sets an Ampr command buffer on 0x100 bytes of a staging area,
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
  - mono 4960.7: file 0xb +0x40c80000, size 0x50e5fac, read to 0x8608000000 (an AMM-window read);
  - mono 4998.0: the title unmaps 0x8608000000 +0x50f0000 (to PRT);
  - mono 5043.3: file 0x3 +0x3477d60, size 0x880000, read to 0x860b000000 (parallel read).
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
  7. archive D +0x3477d60, size 0x880000, read there, about 102.5 s into the run (a parallel read, thread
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
  unmapped and set back to PRT; then AllocatePaForPrt 0x860b000000 +0x880000 at 102.41 s and archive D +0x3477d60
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

## u29x / u29y: the stuck draw read offline; fx452, the flat-aperture rewrite over each job's copy (2026-12-06 22:00)

**u29w's stuck draw, read offline (the top's questions).**
- All 189 waves have TRAPSTS 0x40000100 (memory violation) and STATUS bit 23 (FATAL_HALT): they are halted, not
  spinning. The 78 waves "with no active lanes" are halted waves of the same program.
- The code (cx451's window, disassembled on the box with `dis451.py`; listing private under `~/bc5-data/priv/t4/u29w/`)
  is the ray-traversal loop of u28a: `image_bvh64_intersect_ray`, an LDS node stack, a scratch spill, and three
  `v_med3_u32 vN, s45, 0x70000000, v40` before `flat_store_dword` pushes. That is the console's flat-aperture literal,
  not rewritten. There is no `s_sleep`, barrier, GDS, GWS or ordered-count instruction in the window, and no label poll.
  So there is no tested address and value, no cross-queue flag in the shader, and no GDS/GWS translation question.
- History: this is F249's signature (second title) and F908's (third title), so no new F-class. In u28a the program
  escaped the rewrite on rc451's late continuations; fx451 closed that path.
- **Why it escaped this time:** ft451 shows no program near the stuck PC at all; the nearest walked program lies
  0x118000 bytes lower, and no program in u29w had a site rewritten. The program is bound by a LOAD_SH_REG_INDEX pair
  table in piece 151 of dcb #2175. The CP reaches that piece through REWINDs whose VALID was already set at the submit
  (ip451: 6232 of them in the run). The backend copies such tails into the job inline. But the host's submit walk
  (fp439 over `ib_chain::collect`, `bc5/ib_chain.hpp`) follows INDIRECT_BUFFER only, not REWIND (0x59), and fx451
  walks only continuations whose VALID comes after the submit. This is the sixth "path the rewrite does not reach"
  (F908's class).

**Build u29x/u29y = u29w + fx452** (`mkfx452b.py` in the backend, `mkfx452h.py` in the host unit; word
`BC5_0451_FA_JOB=1`, off by default, normal and lean). Just before the kernel submit, the backend hands the job's copy
(piece 0, then every piece in copy order, REWIND tails included; an in-place piece as the title's words) to the host's
hook `bc5_fx452_job`. The hook walks it with fp439's decode and calls flat_aperture_fix on every dispatch's program
(cached by address and identity; a program first met here gets an ft451 line "via a job copy past a REWIND (fx452)").
- **u29x (22:00:30, void, a defect of the build):** the hook called `g_dev->sorted_mappings()`, which takes the device
  mutex the backend's submit already holds. It deadlocked at the first submit (1 submit in the run), and the title's own
  watchdog (a write to 0) ended the run at 22:01:05, exit 65, with no GPU line. Fixed: fp439's submit walk on the same
  thread keeps its mappings snapshot in `t_fx452_maps`, and the hook uses that (a copy with none is skipped and
  counted). Rerun on the same clean boot (no GPU line) with that written reason. Log `u29x.log.zst`.
- Normal and lean rc 0 for both builds.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29x | u29x normal, 600 s, route v4 (22:00:30, boot 21:43:14) | u29w's + `BC5_0451_FA_JOB=1` | **void: the hook's self-deadlock** (above). |
| u29y | u29y normal, 600 s, route v4 (22:09:47, same boot) | as u29x | **failed, GPU hang** at about 75 s: gfx_0.0.0 timeout at 22:11:09, reset succeeded, then the CPG fault after the reset; the box rebooted itself at 22:11:50. Log `u29y.log.zst`. |

**u29y.**
- fx452 walked every job copy (2048 at the last count line; 0 skipped; 3263 dispatches; 0 with no program; 0 after an
  unreadable table) and met no new program: in this run the six traversal programs came through fx451's late
  continuations first (102 sites, as in u29c and u29e).
- **The hang is the other form: no wave on the gfx ring** (we451, cx451: 0 waves). gfx job #2130 ran 211 of its 262
  marks. In piece 211 it stands at a PFP `WAIT_REG_MEM 0x1004278bc0 >= 0x805`; the value is 0x804. All compute rings
  are idle with nothing in flight.
- ml451: 0x1004278bc0 rose 0x801-0x804 within the last 60 ms before the stall, each by a compute job (#2112, #2117,
  #2121, #2126). No compute job writing 0x805 was ever submitted (u29u's form: the frame's compute writer missing).
- **Why (cn451 + mo451):** the render thread (guest-18) made its last flip call 1.05 s before the timeout and is still
  inside it. Its stack is `Bc5LleVideoOut::SubmitEopFlip` -> nanosleep, i.e. fg451's flip gate
  (`BC5_0451_FLIP_GATE`, on by default in this build: an EOP flip call waits while 16 flips are in flight). The gate
  lets a call through only when gr451 sees the GPU waiting at a REWIND for VALID. Here the GPU waits for a compute
  value instead. That compute work comes from the title after its flip call returns, so the flip waits for the GPU and
  the GPU waits for the title: a cycle BC5's gate makes. fg451 logged 1024 waits before (the longest 130.8 ms), and
  gr451 released three.
- u29w's render thread sat in the same place (`SubmitEopFlip` -> nanosleep, mo451) with the same picture
  (`BC5_DIRECT_FLIP_DEFER=1`, so this is the gate, not the drain at the flip).
- **Fix switch used:** `BC5_0451_FA_JOB=1` (fx452). It is in place and costs a walk of each job's copy. In u29y it had
  nothing to rewrite, so the run neither proves nor disproves it on the u29w path.
- Next (proposal):
  - the flip gate's release made general: let the call through while the job the GPU stands in waits on a memory value
    no submitted job writes (the ledger and BC5's queues know), not only at a REWIND. That is a run-time situation
    handler. Or drop the gate for a faithful form of the full flip queue (`TODO(verify)` what the PS5's
    SubmitEopFlip does at a full queue);
  - fx452 kept on in the next builds; fold REWIND-following into `ib_chain::collect` once proven.

## u29z: the flip gate off (A/B), and what the console does with a full flip queue (2026-12-06 22:16)

**Why fg451 exists (history, this file, u3-u4 of 2026-12-05).** Without a bound the title asks for EOP flips faster than
the display shows them (about 49 a second against 28 in his run; a burst of about 348 at the start). Under fr451 v2
those flips queued without bound, and the title's own watchdog fired (s4 at about 81 s, his run at 357 s). Before
fr451 v2, VideoOut refused the extra flips and they were dropped. fg451 (u4) holds an EOP flip call while 16 flips are
pending; with it u4a ran 480 s at 30 flips/s with no watchdog.

**What the console does (AnyPS5 f145139, GPL-2.0; path only):**
- `core/libs/prx/libSceVideoOut/src/VideoOutDriver.cpp`, `VideoOutDriver::SubmitFlip`: a plain flip call returns
  `VIDEO_OUT_ERROR_FLIP_QUEUE_FULL` when `VIDEO_OUT_FLIP_QUEUE_CAPACITY` (16,
  `core/libs/prx/libSceVideoOut/include/VideoOutDriver.hpp`) flips are reserved.
- `core/libs/prx/libSceAgcDriver/Execution/src/Driver/Queues/Submission.cpp`, `Driver::waitForFlipRoom`: a GPU
  submission that carries a flip packet (the EOP flip the fourth title uses) **blocks** the submitting call in
  `VideoOutput::WaitForFlipRoom` until fewer than 16 flips are reserved. A reservation ends when its flip retires
  (`FlipRequest::~FlipRequest`). That is a flip retired, not GPU progress in general.
- fg451 blocks the EOP flip call on the same condition: fewer than 16 flips pending, a pending flip ending when it is
  presented. It polls every 200 µs and drives the flip completions itself, where AnyPS5 waits on a condition
  variable. So the gate is already the console's form; no new fix was built. shadPS4 is not checked out on the box,
  and nothing was fetched.
- The title's handling of a FLIP_QUEUE_FULL return does not arise for the EOP flip, which blocks. Its plain flips
  were 0 refused in every run (vo439).

| Run | Build, time | Words | Result |
|---|---|---|---|
| u29z | u29y normal, 600 s, route v4 (22:16:07, clean boot of 22:11:50) | u29y's + `BC5_0451_FLIP_GATE=0` (fx452 on) | **failed, GPU hang earlier.** sw451's first stall at 22:16:37 (about 30 s in, the loading); gfx_0.0.0 timeout at 22:17:24, reset succeeded; no flip after 1578; the run ran to its 600-s end and BC5's record ended it with exit 86. No reboot. Log `u29z.log.zst`. |

- Without the gate the backlog came back at once: fw448 reads 1157 flips pending, 1115 posts queued.
- The stall: 32 gfx jobs in flight, the first standing behind equal-waits on 0x1055c00200 that the counter has passed
  (the known first-unmet guess); 0 waves on the gfx ring (we451, cx451). The render thread (guest-18) is in the
  title's own mutex wait (ls451: mx_lock, 6.9 s), not in BC5's flip path.
- **Reading.** The gate is not the cause of u29y's hang: without it the GPU hangs earlier, and the flips pile up
  as in s4. In u29y the 16 pending flips were queued behind the stuck gfx job (fw448: 8 pending and 8 posts queued per
  buffer), so they could not retire, and the console's WaitForFlipRoom would block the same way. The deviation is
  upstream of the gate: the compute job that writes 0x1004278bc0 = 0x805 was never submitted, while the gfx job of the
  same frame already waits for it (u29y, as u29u for 0x1004278920).
- **Fix switch used:** `BC5_0451_FA_JOB=1` (fx452). The gate stays on (default).
- Next (proposal): find the producer of that compute job. Which guest queue and thread issue the acb that writes
  0x1004278bc0, when the title normally issues it relative to its dcb and its flip call, and what that thread waits on
  at the hang (ls451 has every guest thread's sync call; ql451 has the guest queues' words). If its issue depends on
  something BC5 completes late (an event, a label the CPU reads, an AMM/APR reply), that is the bug.

### u30, u30b: the producer trace (pd451)

Top's GO: find the producer of the compute job the gfx job waits for, and what wakes it (a guest signal, or an event
BC5 delivers). pd451 (`mkpd451p.py`, `mkpd451h.py`, word `BC5_0451_PRODUCER=1`) keeps a timeline of three things:
each guest queue's doorbell moves, with the guest threads that woke from a sync call just before (and who signalled
them, or "no guest signal seen"); the title's dcb submits (D); and its EOP flip calls (F). The timeline is printed at
the stall. fx452 is on.

| Run | Build, time | Words | Result |
|---|---|---|---|
| u30 | priv451u30 normal, 600 s, route v4 (22:42:38, clean boot of 22:41:39) | u29y's + `BC5_0451_PRODUCER=1` | **failed, GPU hang; the trace void.** First GPU line 22:44:08 (about 85 s in). BC5's record ended the game at 87.2 s with exit 86. gfx_0.0.0's reset failed at 22:44:29 and bc5-gpu-watch rebooted the box (up 22:44:59). Log `u30.log.zst`. |

- **pd451 printed nothing at the stall: my placement.** The dump sat at the end of u26_stall, after mo451's
  eu-stack spawn (up to 12 s). The submission-timeout record (fr412) ended the game first. Its 3-s window would also
  have missed the frame anyway: sw451 fires 4.1 s after the stuck job's submit.
- **The stall.** gfx dcb #2367 (seq 2223) stands in its own piece 0:
  - waits ≥ 0x8b3 on 0x10042787c0 (+80), 0x1004278920 (+145) and 0x1004278b20 (+159); the CPU reads 0x8b1 on each;
  - 0x1004278920 is u29u's label.
  
  0 waves on the gfx ring (we451, cx451), so no halted shader this time. The seven compute jobs (#2366 and
  #2368-#2375, rings 0-6) wait ≥ 0x8b2/0x8b3 on labels that only gfx dcbs write (wl451 ledger: #2367 writes 0x8b2,
  #2369 0x8b3). The probe job did not finish in 2 s. Same shape as u29u/u29y: the gfx job of frame 0x8b3 waits for
  a value that no submitted job writes first.
- **Rerun reason (done wrong): u30b.** The dump now runs first, once, in both records (u26_stall and fr412), with an
  8-s window (a ring of 16384 events). Nothing else changed; the words are u30's.
| u30b | priv451u30b normal, 600 s, route v4 (22:54:30, clean boot of 22:44:59, the box's own reboot after u30) | u30's | **failed, GPU hang; the trace printed.** sw451's stall at about 90 s (dcb #2840, 4.2 s in flight); gfx_0.0.0 timeout at 22:56:03, then a gfxhub page fault during the reset; bc5-gpu-watch rebooted the box (up 22:56:43). Log `u30b.log.zst`. |

- **The producers rang every doorbell.** In the last 8 s, compute doorbells moved every frame on queues 0, 8, 16,
  24, 32, 40 and 48 (one 8-dword IB each), between the frame's D submits and F flip calls.
  - The threads that woke just before each move were game-main and the job workers guest-1 to guest-8, all
    woken by guest ef_set/sem_signal from other guest threads. Some wakes show "no guest signal seen", but those
    are returns from ef_set calls, not waits.
  - guest-13 and guest-20 were woken by guest-42/43. guest-19 was woken from its equeue by kyty-present's trigger
    (BC5's flip event), and it was not the writer at the last moves.
  - The last D was at -4232 ms, the last moves at -4245 (q0), -4252 (q32) and -4161 (q8), the last F at -4078 ms.
    The title stopped after the GPU did, not before.
- **BC5 never took the last IB of queues 0, 8 and 32** (w 584/584/632, r 576/576/624, 8 dwords pending, no
  cross-queue hold and no placement hold). The other queues were drained.
  - bc5-ring (tid 7394) stands in submit_now, waiting for g_dev_mutex (mo451's stacks; gw448: 10 s at the fault).
  - The holder of g_dev_mutex, g_chains_mu and the game slot's flush lock is bc5-chainwd (tid 7490): the chain
    watchdog's `chain_submit(*s, 9, true)` of the render thread's chain. It had held them for 4.4 s, asleep
    (hrtimer_nanosleep), with f16 phase 3 (past the device lock) and cross 1.
  - The render thread guest-18 waits for the slot's flush lock in `SubmitEopFlip` → `ef_run_due` → `chain_submit`.
- **The sleep under the device lock.** In submit_now the only sleeps after `g_dev_mutex` are the two CPU-served
  flip-label waits of a dcb piece (vl439 b): fl448's "until the queued flip is done" loop and the
  nb448/gu450-bounded loop after it. Both poll every 50 µs while holding the device lock.
  - The flip they wait for retires only when the gfx job runs.
  - The gfx job waits for the compute labels of the frame (0x8b3 values, as in u30).
  - Those compute IBs sit unsubmitted, because bc5-ring needs the device lock.
  
  That is a cycle inside BC5. It explains u29u/u29y's "compute job never submitted" too: the producer submitted
  it; BC5 could not.
- **Not yet proven:** which of the two loops (eu-stack did not reach tid 7490), and whether the console blocks there
  at all. The console's CP waits for a flip label on the GPU and holds no CPU lock that other queues need.
- Next (proposal): no CPU-served flip-label wait while the device lock is held. Release the lock around the wait, or
  hand the wait to the GPU/the queue as the console does, as one fix word, default off. Plus a catcher: log any
  sleep under g_dev_mutex longer than 100 ms, with its site.

### u31: no flip-label wait under the device and chain-list locks (fl451), with the lock-sleep catcher (lk451)

Top's GO: F957's class (`docs/HANDOFF.md` F957, which points back here). The console form, leaving the wait to the
GPU, does not fit this build: BC5's soft CP writes the flip labels on the CPU (`write_timestamp_or_data`'s flip
markers, fs448/fm448), so a GPU-side WAIT_REG_MEM would race those writes. So the wait stays on the CPU, without the
locks. `mkfl451h.py`:
- **`BC5_0451_FLIP_WAIT_UNLOCKED=1`** (fl451; default off in code, normal and lean):
  - submit_now serves a dcb piece's flip-label waits (vl439 b with fl448/fw448) before it takes the ring and
    device locks, on a fresh mapping snapshot, and skips the in-lock copy;
  - bc5-chainwd submits due chains without `g_chains_mu`. A lock of its own (`g_fl451_wd_mu`), which a slot's
    destructor takes first, keeps a slot alive while the watchdog submits it.
  - The slot's flush lock stays: it orders the slot's chains, and only the slot's own thread waits on it.
- **`BC5_0451_LOCK_SLEEP=1`** (lk451; normal only, a catcher): every 10 ms it checks who holds `g_dev_mutex`,
  `g_chains_mu` and each slot's flush lock. A holder that keeps one for 100 ms or more and is asleep gets a line
  (the lock, the holder, how long, state, wchan, every such lock it holds). It also gets its stack, taken inside the
  thread (SIGRTMIN+13, `backtrace`; module+offset, named with `eu-addr2line`). mo451's stall record takes the
  device-lock holder's stack the same way (u30b: eu-stack did not reach bc5-chainwd).

| Run | Build, time | Words | Result |
|---|---|---|---|
| u31 | priv451u31 normal, 600 s, route v4 (23:11:49, clean boot of 22:56:43, the box's own reboot after u30b) | u30b's + `BC5_0451_FLIP_WAIT_UNLOCKED=1 BC5_0451_LOCK_SLEEP=1` | **failed, GPU hang.** sw451's stall at about 83 s; BC5's record ended the game at 87.7 s (exit 86); the box went down and rebooted itself (up 23:14:09). Log `u31.log.zst`. |

- **The cycle of u30b is gone.**
  - pd451's table at the stall: every guest queue drained (w = r on queues 0 to 48, no hold).
  - Device-lock holders over 100 ms: only the fault record (bc5-cq0: `recover_after_timeout` → `fr412_record_and_exit`
    → `wf451_waves`, at the end) and one VA ioctl (below).
  - bc5-chainwd now waits in `fw448_wait` (symbolised: `chainwd_thread` → `chain_submit` → `submit_now` →
    `fw448_wait` → `nanosleep`) holding only the render thread's flush lock, for about 100 ms at a time. That is
    u30b's site, now proven by its stack.
- **The hang remains (F956).**
  - Only one gfx job is in flight, #2727 (seq 2155). gp451's first-unmet guess for it is the known wrong
    equal-wait on 0x1055c00200.
  - 0 waves on the gfx ring (we451, cx451).
  - The CP stands in IB1 0x8001002e2c00, outside BC5's slots and pool; IB2 is 0x800100015000 (wg451).
  - Six compute jobs (#2726, #2728-#2732, rings 0-5) wait ≥ 0x864 on labels the gfx job writes (CPU view 0x863).
  - So the GPU stands in the gfx job with no shader running, at a CP position BC5 does not own.
- **F957's follow-ups, checked in u31's source (fix only this one now, as ordered):**
  1. `submit_now` before the device lock, under the slot's flush lock: the in-flight cap loop
     (`g_cq_fences >= max_in_flight`) and the ring-slot loop (`g_ic_ring >= pool`) sleep 50 µs with no bound. The
     rr439/open/busy waits are bounded at 50 ms. They hold only the flush lock: no cycle with bc5-ring. The same
     pattern if the GPU stops, though.
  2. `sync_mappings`, called from `submit_now` under `g_dev_mutex`: `direct_sync_one`'s `wait_jobs()`
     (`wait_idle` up to 2 s) and the anonymous unmap loop's `wait_jobs()` before each `unmap_userptr`. These are
     waits for GPU idle under the device lock, bounded at 2 s. Same pattern: while they wait, bc5-ring cannot submit
     what a cross-queue wait on the GPU needs.
  3. The kernel VA and CS ioctls under `g_dev_mutex`: seen live in u31. A VA ioctl (`amdgpu_bo_va_op_raw` from the
     render thread) slept 446 ms in `dma_fence_wait_any_timeout` holding `g_dev_mutex` and its flush lock.
  4. `w428_queue_ring` (from `acb_ready`, on bc5-ring, no lock held): `chain_flush(2)` and then `wait_idle` up to 2
     s. It stalls the consumer itself, under no lock.
  5. `recover_after_timeout` under `g_dev_mutex` (bc5-cq0): after a timeout only, the fault path (u31's last holder).
- Next (proposal): the gfx CP's own position. Read the CP state at the stall (umr's CP_ME/PFP state and the
  WAIT_REG_MEM registers), map IB1/IB2 0x8001002e2c00/0x800100015000 (kernel-owned VA: preamble, CSA or a gang
  IB), and the ledger of the labels #2727 waits for before it writes 0x864.

**u31, read further (the top's GO for the CP read; this changes it):**
- History: CP_IB2 0x8001_0001_5000 is the same left-over value as in u28a, u29d, u29e and u29n. u29e's ring decode
  put the high-VA IBs under VMID 5, another client. That reading holds; the pasid of VMID 5 is still TODO(verify).
  In u31's quick dump the IH LUT maps VMID 5 → pasid 0xb, 6 → 0x1e and 7 → 0x20; the emulator is pasid 32 = VMID 7
  (devcoredump header). The high VA is the range libdrm hands out with AMDGPU_VA_RANGE_HIGH
  (TODO(verify) which client).
- **The gfx CP is idle, not stuck.** The helper's fence read at BC5's record shows gfx_0.0.0 last signaled 0x4b31
  = last emitted 0x4b31; CP_STAT, CP_BUSY_STAT and CP_STALLED_STAT3 are 0. RB0_RPTR 0x500 = WPTR 0x376d00 mod 2048:
  the ring is fully fetched and done. IB1 0x8001002e2c00 (CMD_BUFSZ 0xa8) is just the last IB the CP ran, stale. So
  there is no packet at a CP position to read. The u31 line above ("The CP stands in IB1 ...") is corrected by this.
- **The stuck jobs never reached their rings.** sm451 (gp451's record):
  - gfx: #2720 began and ended; #2727 not begun.
  - Compute rings 1-5: each one's last job began and ended; the next (#2728-#2732) not begun.
  - Only ring 0's #2726 is on the GPU: comp_1.1.0 is the one ring with emitted 0xd7 > signaled 0xd6. It waits for
    the gfx label ≥ 0x864.
  - Each not-begun job has a CS seq, so it was submitted to the kernel.
- **BC5 added no kernel dependency of its own:** rd450 is off (`BC5_0450_RING_DEPS=0`), ho430's F4 printed 0 lines,
  lo451 printed none. So the kernel holds them. Within one process amdgpu does not implicitly sync a process's own
  jobs on shared BOs (TODO(verify) against `amdgpu_cs.c`, the sync mode for the same VM owner). A VM update does:
  an unmap or REPLACE waits for the VM's jobs, and later jobs wait for the update. With #2726 waiting on the GPU,
  that holds every later job. F948's shape (VA ops with a job in flight); the ten-ring module's
  `amdgpu_vm_bc5_flush_work` is on that path (TODO(verify)). u31's lk451 saw a VA ioctl sleep 446 ms in
  `dma_fence_wait_any_timeout`; its time relative to the stall is not recorded.
- **F957 items 2 and 3 are not a plain lock release.** `wait_jobs()` drains the GPU before mappings go: releasing
  `g_dev_mutex` there lets a new job be submitted with a mapping that is about to be removed (a GPU fault). The VA
  ioctl's wait is inside the kernel call that changes BC5's mapping tables, which the device lock guards. Both need a
  design (a mapping-change barrier that new submits wait on outside the lock), so I did not build them blind.

## u32: the VM-update catcher (vu451), one run (2026-12-06 23:29, clean boot of 23:14)

**Why (the top's GO):** u31 left jobs that had been submitted to the kernel but never began, and BC5 had added no dependency
of its own. The suspect was a VM page-table update that waits for the one running job (#2726) while the later jobs
wait behind the update. The catcher records each VA op and each submit, so the record can show that cycle or
rule it out.

**Build priv451u32** = u31 + `mkvu451b.py` (backend, `direct.cpp` after `mkfx452b.py`) + `mkvu451h.py` (host,
`bc5LleAgc.cpp` after `mkfl451h.py`). Normal and lean rc 0. Words: u31's + `BC5_0451_VM_UPDATES=1` (normal only,
off unless "1"). fl451 and lk451 stay on.
- Per VA op (`amdgpu_bo_va_op_raw` wrapped in `fn439_va_op`), it records:
  - the op (MAP/UNMAP/REPLACE/CLEAR), the VA, size and PTE flags;
  - whether there is a BO, and its alloc flags (`amdgpu_bo_query_info`, cached), named EXPLICIT_SYNC / VM_ALWAYS_VALID when set;
  - the `direct.cpp` line, the thread, and the kernel call's start and end;
  - the jobs in flight at the start and at the end (gfx and each compute ring's last seq, from `vd439_busy_one`);
  - each op of 50 ms or more, printed at once.
- Per submit: the ring, seq and thread.
- At the stall, after pd451's dump: the last 8 s, oldest first, plus the rings in flight now (`bc5_vu451_dump`).

**Result: a stall at about 85 s; gpu-watch rebooted the box.**
- sw451: job #2615 (an acb, ring 0, queue 0; BC5's c0 seq 186, on comp_1.1.0) was in flight 4.2 s. It stands at a wait on
  0x1004278d20 ≥ 0x83c; the value is 0x83b.
- Kernel 23:31:17: comp_1.1.0 timeout, signaled 188 / emitted 189, then the ring reset. Devcoredump (pasid 32,
  vmid 7, submitter bc5-ring) in `captures/devcoredump/20261206-233127-devcd2.txt`.
- Log: `u32.log.zst`.

**What the record shows:**
- **No job is held by the kernel this time.** sm451: every ring's last job began and ended, and 0 are "not begun".
  The one job in flight is #2615. The gfx ring is empty: its last submit, seq 2107 (#2610), came 4.86 s before the
  dump and ended. Nothing was submitted to gfx after it.
- **The VA ops are fast and none waited.**
  - 860 VA ops in the last 8 s, all REPLACE inside PRT windows (`direct.cpp` line 1225, `va_map`'s
    `in_prt ? REPLACE : MAP`). PTE flags 0xe. BO alloc flags 0x200: neither EXPLICIT_SYNC nor VM_ALWAYS_VALID.
  - The longest kernel call took 0.29 ms; no op reached 50 ms.
  - 286 of them came from bc5-chainwd in 37 ms (-4216 to -4179 ms), with c0#186 in flight at their start and end.
    No op and no submit came after -4179 ms.
- **The label's writer was never submitted.**
  - pd451: the title's last dcb submit (D) and EOP flip call (F) come about 4.4 s before the stall.
  - After that, only acb doorbells move (q0 at -4384 ms gave #2615, q8 at -4166 ms).
  - sw451: "queued APR/AMM buffers that write it: 0".
  - So #2615 waits for a gfx job that does not exist. This is u29y/u29u's form (a waiter whose producer never came),
    here with compute waiting on gfx.
- **Locks.**
  - At the first stack snapshot (wj451, 23:31:09, every thread stopped by eu-stack), no BC5 thread is blocked:
    - bc5-chainwd waits on its own condition variable at the top of its loop;
    - the dcb thread (guest-18, the chain slot of tid 9524) runs in the title's AMM submit (`AmmSubmitCommandBuffer`);
    - `g_dev_mutex` and `g_chains_mu` are free (mo451).
  - Two seconds later, at mo451's dump (23:31:11), bc5-chainwd holds that slot's flush lock and sits in the kernel in
    state D, `dma_fence_wait_any_timeout`. mo451 records the hold as 4645.7 ms old (why 9, the watchdog's submit).
  - That age conflicts with the 23:31:09 stacks, so how long the lock was held is TODO(verify).
  - An uninterruptible wait-any in a submit path fits the kernel's IB suballocator waiting for page-table update jobs
    (TODO(verify): the kernel stack, `/proc/<pid>/task/<tid>/stack`, is root-only).
  - Either way, it began after the 4.2 s in which no gfx job was submitted, so it is not what held the producer.
- lk451 printed 32 lines (its cap), all early in the run:
  - guest-18 and bc5-chainwd hold the slot's flush lock while asleep in `fw448_wait`, 100-293 ms each, through
    `submit_now` ← `chain_submit` (from `ef_run_due` ← `SubmitEopFlip`, and from `chainwd_thread`);
  - fl451 took `g_dev_mutex` and `g_chains_mu` out of that wait; the slot's flush lock is still held in it (F957, a
    sixth item);
  - no fw448 wait reached 1 s in this run.
- **The module.** It runs `bc5_vm_nohole=3` (read after the reboot; `bc5_vm_nohole_native` 0). So a covered REPLACE
  does not queue the stock clearing job that syncs to the VM's jobs (patches 0006 and 0008 of exp 0443's kit). That
  fits the VA ops' short times.
- **Verdict on the top's cycle:** not seen in u32.
  - No page-table update stood between #2615 and its producer.
  - The gfx job that would write 0x83c was never submitted.
  - u31's form (submitted jobs that never began) did not recur.

**VMID sweep (the top's item).** VMIDs are given per run.
- The emulator: u31 pasid 32 = VMID 7; u32's devcoredump pasid 32, vmid 7.
- At the 12-04 boot, pasid 11 = kwin_wayland (its fault at 0x800000003000).
- u31's IH LUT had VMID 5 → pasid 0xb (11), so VMID 5 is most likely KWin, which draws from the high VA range
  (TODO(verify) for that boot: pasid numbers are not kept across boots).
- u32's devcoredump shows an HQD with VMID 5 as well, the same client by the same reading.

**Next (proposal, needs a GO):** the question moves back to the title's side: why the frame's dcb did not come.
- The dcb thread (guest-18) was alive in the title's AMM submit.
- Proposed catcher: guest-18's sync calls and AMM/APR submits in the 4 s before the stall (pd451p's who-lines
  already hold part of it).
- Also, which APR/AMM command it waited on, and whether BC5's AMM path (`ExecuteAprCommandBuffer`) returned late.
- The flush-lock hold in `fw448_wait` is F957's sixth item; listed, not fixed.

## u33: AMM-submit catcher (sa451), thread sweep (ws451), fo451 fix; one run (2026-12-07 00:01, clean boot of 23:32)

**Why (the top's GO):** in u32 the gfx job that writes the stalled acb's label was never submitted, and the dcb
thread sat in the title's AMM submit. Was the AMM submit blocked, perhaps on a Wait record that only the stalled job
would satisfy (a cycle the console avoids: its AMM queue runs Waits asynchronously)? Per "fixes first", F957's sixth
item is fixed in the same build.

**Build priv451u33** = u32 + `mksa451.py` (`libAmpr.cpp`, last) + `mkfo451h.py` (`bc5LleAgc.cpp` after
`mkvu451h.py`). Normal and lean rc 0, backend warnings 0. priv451u32 is deleted. Words: u32's +
`BC5_0451_FLIP_WAIT_NO_FLUSH_LOCK=1 BC5_0451_AMM_SUBMIT=1 BC5_0451_THREAD_SWEEP=1`.
- **fo451 (fix, normal and lean; off unless "1").**
  - A chain's flip-label wait (`fw448_wait`, and both vl439 piece waits) lets the slot's flush lock go, all
    recursion levels, and takes it back after.
  - The chain order is kept by a per-slot owner word, set from the flush lock to the end of `chain_submit`.
  - Another thread that takes the lock meanwhile sees the owner and lets the lock go again:
    - the watchdog's submit (why 9) and the owner's end-of-call flush (why 0, 10) leave the chain open, in order;
    - any other flush waits on the slot's condition variable.
  - The owner's end wakes the watchdog. A slot with an owner is not counted as due (no spin).
  - (The top asked for a sequence number; an owner word does the same here, since a slot has one chain in
    submission at a time.)
- **sa451 (catcher, normal only).**
  - Per AMM submit call: its start and end, when it asked for and got the APR queue lock, its path (Q queued for
    the worker, R run whole on the caller, P run in part and parked), its command counts, and its first two
    address waits with their values.
  - Per thread, the call in progress.
  - At the stall: the calls in progress, the last 4 s of calls, and the APR/AMM queue heads (`bc5_apr_heads0451`).
  - The tag as451 was already used (the AMM record sizes), hence sa451.
- **ws451 (catcher, normal only).** At the stall, before every other dump: each thread's state, wait channel and
  CPU ticks, from `/proc/self/task/<tid>/stat` and `wchan`, read twice 300 ms apart. Then every guest thread's last
  and current sync call (pd451's who, 60-s window).

**Result: a gfx ring hang at about 75 s.**
- Kernel 00:03:07: gfx_0.0.0 timeout (signaled 18245, emitted 18247), ring reset, a second timeout at 00:03:17,
  then the gpu-watch reboot.
- BC5's submission-timeout record (fr412) fired at 00:02:59; the dumps above ran inside it.
- Log: `u33.log.zst`.

**What the record shows:**
- **AMM is not involved.**
  - 745 AMM submit calls in all. Every one in the last 4 s was queued (path Q) and returned in 0.004-0.37 ms, with
    the queue lock within 0.05 ms.
  - None carried an address wait; their counter commands are the title's own.
  - The queues were empty at the stall, and no AMM call was in progress.
  - The last AMM submit came 2.1 s before the stall.
- **fo451 works.**
  - 2005 flip-label waits let the flush lock go; 0 flushes had to be left open or wait.
  - lk451 saw no flush-lock hold in a flip-label wait (u32: 32 lines of 100-293 ms). Its 3 lines are bc5-chainwd
    in `sync_mappings`: 101 ms in D, `pagemap_read`, holding `g_dev_mutex` and the flush lock; and a mutex wait.
    These are F957 items 2/3, not fixed.
  - One flip-label wait held 1 s (8 flips pending), at the hang.
- **The stall is F956's own form plus u31's form:**
  - **gfx job #2093** (seq 2013) is one short at its own release-then-equal-wait. At +8739 it releases 0x161
    (RELEASE_MEM event 0x28) to 0x1055c002a0; at +8751 it waits ME, fn 3, for 0x161. The label reads 0x160.
    That is the form of RUNS lines 1378, 1599 and 1855 (sw451's "PASSED" line names an older wait, as noted
    there).
  - The wave dump at the record found 0 waves.
  - **The compute jobs #2094-#2100**, one on each of rings 0-6, were submitted 2.63-2.65 s before the stall with
    gfx#2013 in flight. sm451: each is in flight and not begun, as in u31.
- **Between the gfx submit and those compute submits:**
  - bc5-ring issued 587 VA ops, all REPLACE, all with gfx#2013 in flight, each under 0.4 ms.
  - 323 map a BO into a PRT window (line 1225; alloc 0x200).
  - 264 hand a BO's range back to PRT pages (line 1228, `va_unmap_now`'s PRT REPLACE; flags 0x10, no BO).
  - That is a VM change under a running job, the F948 class.
- **No BC5 thread is blocked in the kernel.** ws451 (inside fr412):
  - bc5-ring sleeps between polls; game-main and the guest threads wait on their own sync objects;
  - bc5-cq0 waits on a fence;
  - nobody is in a VA or CS ioctl.
  - So the hold on the compute jobs is inside the kernel's scheduling.
- **The module.** It runs `bc5_vm_nohole=3`.
  - A REPLACE over an old BO that is not a dma-buf import or pinned takes the stock path. That path queues a
    clearing job synced to every job of the VM (EQ_OWNER), and later jobs of the VM wait for it.
  - Whether these PRT REPLACEs took it (`bc5_vm_nohole_native` rising) was not read; the reboot reset the counter.
  - If they did, the cycle is the top's: compute jobs ← clearing job ← gfx #2093 ← its own end-of-pipe release.
    The open link is why that release does not land.
  - Also open: whether #2093 reads a range that was handed to PRT while it ran (0006 overwrites valid PTEs under
    running jobs, by design). TODO(verify) both.

**Next (proposal, needs a GO):**
1. Read the module's counters (`bc5_vm_nohole_native`, `_holds`, `_flushes`; sysfs, no root) at the start and at
   the stall.
2. For each VA op made while a job was in flight, check whether that job's pieces reference the range (vu451 has
   the ranges; the job's mappings are in c105's collect). That decides the F948 class on this path, and whether
   BC5 must defer these unmaps to the job's fence (the console form: a title's unmap does not wait for queued
   jobs, and the title orders its own unmaps).
3. fo451 stays on.

## u34: module counters (vr451) and per-op job references; one run (2026-12-07 00:17, clean boot)

**Build.** `priv451u34` = u33 + `mkvr451b.py` (backend `direct.cpp`, `BC5_0451_VM_PATH=1`).
- The module's counters (`/sys/module/amdgpu/parameters/bc5_vm_nohole_*`, no root) are read at the start, every 5 s, at the stall, and around every VA op made while a job is in flight.
- For each such op, the live jobs' references (gp451's scan: pieces, labels, IB targets, DMA, base registers, user-data pairs) are searched for the op's range.
- Words: u33's (fo451 on) plus `BC5_0451_VM_PATH=1`.

**Result: a stall at about 80 s (00:18:59).** gpu-watch rebooted the box at 00:19:48. The log is in `u34.log.zst` on the box.
- **Kernel:** compute-ring timeouts only (comp_1.3.1, comp_1.2.1, comp_1.0.1, … at 00:19:07, then resets). There is no gfx ring line: the gfx ring held no job.
- **Counters** (`bc5_vm_nohole=3`):

  | When | native | holds | flushes | remainder |
  |---|---|---|---|---|
  | Start | 0 | 0 | 0 | 0 |
  | Next sample | 0 | 0 | 42 | 134 |
  | Last sample before the stall | 0 | 0 | 3341 | 12209 |
  | At the stall | 0 | 0 | 3345 | 12209 |

  pending, released and skipped stayed 0. Cutting REPLACEs take the stock path all the time (remainder), from the first seconds on.
- **Ops made while a job was in flight:** 2 in the 8-s window. Both moved the module's `holds` by +1, and neither range was referenced by the live jobs:
  - at -4489.6 ms, line 2289, gfx#2031 in flight;
  - at -4342.3 ms, line 1376, c0#38 and c1#38 in flight.
  - All other 2780 ops ran with nothing in flight.
  - **No VA op ran in the last 4.34 s before the stall.** That window includes every submit of the stalled set (from -3171 ms on).
- **The stall (sm451, gp451 ledger `gp451-20261207-001859-8200-1.txt`):**
  - **gfx:** #2394 (seq 2075) began and **ended**. #2398 (seq 2076), submitted at -3101.5 ms, **never began** (pm451: 0 of its 300 marks ran) while the gfx ring was idle.
  - **ring 6:** #2181 (seq 2) ended. #2404 (seq 3), submitted at -3095.4 ms, **never began**; ring 6 was idle too.
  - **Rings 0-5:** #2399-#2403 and #2397 began and wait on labels that only #2398 writes, each `≥ 0x81f` or `≥ 0x81e`:
    - #2397 on 0x...ba0;
    - #2399 on 0x...d20;
    - #2400 on 0x...780;
    - #2403 on 0x...780 and 0x...b60.
    - The writers ledger names #2398 as the next writer of each (pieces 14, 174, 210, 215).
  - **#2398's own cross-queue wait** (piece 249, 0x...bc0 `≥ 0x81f`) is written by #2400 at +998. That write comes after #2400's wait on #2398's piece-174 release, so in-stream the order is sound. On the console #2398 would run up to piece 249, and nothing cycles in memory.
  - **No host dependency:** BC5 attached no kernel fence (`ho430 F4` and `F2` lines: 0). No BC5 thread was in a VA or CS ioctl in u33's ws451 sweep. u34's sweep was not read for it.
- **So the kernel held two submitted jobs (gfx #2398 and ring 6 #2404) with their rings idle.** Every compute job in flight waits on #2398. Whatever #2398 waits for in the scheduler depends on those compute jobs: a cycle that the host did not make.

**Verdict on the top's question.**
- **The stock clearing path (remainder) is not shown to be the serializer here.** It ran 12,209 times, but no VA op ran between the stalled jobs' submits, and the last cutting ops ran with nothing in flight.
- **What did move in the stall window is the module's flush work.**
  - `flushes` rose from 3341 to 3345 between the last sample and the stall, while remainder stayed.
  - The only holds of the window are the two ops at -4.49 s and -4.34 s, made with jobs in flight. The module keeps the old mapping and flushes it later from its work queue (`amdgpu_vm_bc5_flush_work`; the kernel's 00:17:46 line names it).
  - If that flush is a page-table update synced to the VM's jobs, the next CS (#2398) waits for it, and it waits for the compute jobs that wait for #2398. That is the cycle.
  - **TODO(verify):** the flush's sync mode and whether a CS waits for it. This needs the module source (exp 0443 kit 0006-0008) or a kernel trace, and a kernel trace needs root.
- **The F948 class (an op under a running job that the job references) is not seen:** 0 of 2.

**Proposed fix (emulator side, as the top prefers; not built).**
- When a job of the VM is in flight, BC5 does not issue a REPLACE that takes the module's hold. It keeps the old mapping and issues the REPLACE at the first submit point with nothing of the VM in flight, the way `BC5_0448_PRT_SWEEP` already clears PRT ranges.
- Console form: a title's unmap does not wait for queued jobs, and nothing on the GPU waits for the unmap.
- Behind its own switch word, off in code.
- Catcher kept: vr451 with `path_of` now flagging remainder as STOCK and holds as HOLD (it flagged only native in u34). The flush counter is also read at each submit while a hold is pending, to pin the flush to a submit.

**Module side (report only, the top's call):** the hold path's flush could update the page tables without a sync to the VM's jobs (TODO(verify) what it syncs to now). That needs a rebuild and a boot.

### u34 follow-up: the module's hold path read, and u35 prepared (2026-12-07, no run)

**(1) The hold/flush path is not synced to the VM's jobs.** Read in `backend/kernel-patches/0006`-`0008`, the md5s the box's module was built from (`7e8e304e`, `e817d5b5`, `a88d73d5`), against OGC `v7.3.5-ogc3` (`7522e30f`) `drivers/gpu/drm/amd/amdgpu/`.
- **The covering REPLACE's new PTEs:** `amdgpu_vm_bo_update(…, clear=false)` with a BO syncs only to the new BO's resv in `AMDGPU_SYNC_EXPLICIT` (moves; `amdgpu_vm.c:1347`). The `EQ_OWNER` sync to the VM's jobs is only in the clear branch (`:1315`) and in `amdgpu_vm_clear_freed` (`:1601`).
- **The hold** (0006 `amdgpu_vm_bc5_covered_done`) only keeps the old BO referenced until the update and the root PD's fences. Its fence is a callback, and nothing makes a CS wait for it.
- **The flush work** (0007 `amdgpu_vm_bc5_flush_work`) waits for that update's fence. It then does a KIQ TLB flush of each VMID the VM owns, under `id_mgr->lock`. `flushes` counts VMIDs, not page-table updates, and it creates no fence a CS waits on.
- **The CS waits on two things:** `vm->last_update` (`amdgpu_cs.c:1204`) and each BO's `last_pt_update`. Only the remainder path (`clear_freed`, `EQ_OWNER`) moves `vm->last_update` with a sync to the VM's jobs. It runs in the VA ioctl itself and at every CS. The last such op was 4.34 s before the stall; TODO(verify) with a trace.

**(2) A stock-kernel candidate that fits u34 without any VA op: VMID exhaustion in the scheduler's prepare step.** From `amdgpu_ids.c` and `amdgpu_job.c:409`:
- Each job grabs a VMID in `amdgpu_job_prepare_job` before it may run. On GC 10 the GFX hub has VMIDs 1-7 (`first_kfd_vmid = 8`, `gmc_v10_0.c:871`; `amdgpu_ids.c:661`).
- `amdgpu_vmid_grab` always calls `amdgpu_vmid_grab_idle` first. With `concurrent_flush`, an idle VMID is one with no unsignaled job on any ring. `concurrent_flush` is true for this chip, which is neither NAVI10 nor NAVI14 (`amdgpu_vm.c:2856`). If no VMID is idle, the job waits on a fence of the LRU VMID (`ring->vmid_wait`), even when a VMID of its own VM could be reused.
- A VMID is reused only for a job with the same PD and the same GDS/GWS/OA layout (`amdgpu_vmid_compatible`). BC5 passes the GDS, OA and GWS BOs only on submits with `with_gds` (`direct.cpp:1648-1650`), so jobs with and without them cannot share a VMID.
- Long-polling compute jobs keep every VMID they touched busy. Once all 7 hold a job that waits on the next gfx job, that gfx job's prepare waits forever on an idle ring. That is u34's picture: gfx #2398 and ring 6's #2404 unstarted on idle rings, no host fence, no VA op.
- The flush work's +4 in that window would mean the VM held 4 VMIDs at once. TODO(verify) all of it with `amdgpu_vm_grab_id`.
- A reserved VMID does not avoid it: `grab_idle` runs before `grab_reserved` too.

**u35 build:** `priv451u35` = u34 with vr451's `path_of` flagging remainder as STOCK and holds as HOLD. Words are u34's. The run is waiting for the top's ftrace.

## u35: u34's build with the kernel trace (the top's ftrace); one run (2026-12-07 00:43, clean boot of 00:19)

**Setup.**
- `priv451u35` with u34's words.
- The top's trace_pipe wrote to `~/bc5-data/captures/ftrace-u35/trace.txt`. Events: the five `gpu_scheduler` events, `amdgpu_vm_grab_id`, `vm_flush`, `cs_ioctl`, `sched_run_job` and `vm_bo_update`, and `dma_fence_wait_start/end`.
- The run started at monotonic 1413.39 s; BC5's journal t 0 = monotonic 1417.714 s.

**Result: the same stall as u34, at about 145 s.**
- gfx #4018 (seq 3951) ended. gfx #4021 (seq 3952) never began (pm451: 0 of 368 marks).
- Its submit came at -4454.6 ms in vu451's window, about monotonic 1558. The compute jobs c0#24 … c6#4 were submitted 1-10 ms after it.
- The box went down at about 00:46. The kernel lines of that boot and the early log copy were lost; `play-last.log` survived, now `u35.log.zst`.

**The trace does not cover the stall.**
- `trace.txt` (434 MB) ends at monotonic 1538.42, about 20 s before #4021's submit. The rest was in the page cache when the box went down.
- Lesson for the next trace: write it so a crash keeps it (sync every second, or `dd oflag=dsync`), or copy the per-CPU buffer (`/sys/kernel/tracing/trace`) at BC5's stall line before gpu-watch acts. Both need the top (root).

**What the covered part (1413-1538) shows:**
- **No VMID wait in it.**
  - The gfx ring's jobs grab only VMIDs 6 and 7, for three PASIDs (11, 30 and 32; 32 is the one bc5-ring's compute submits use).
  - `drm_sched_job_unschedulable` fired 60 times in the whole file. In the last 10 s every case is a gfx CS from bc5-chainwd that depends on an sdma1 job (fence context 377, the VM's page-table updates), plus one plasmashell job.
  - Each of those sdma1 jobs ran and signalled within 0.2-1.6 ms of its queueing.
  - No job waited in prepare on a VMID's fence.
- **Compute jobs are rare** (c0 reached seq 24 in 145 s) and go through the scheduler with VMID grabs as well (e.g. `comp_1.1.0`, pasid 32, VMID 6 at 1421.6). None fell in the covered part's last 10 s.
- **Open:** whether #4021 waited on a VMID, on an sdma1 page-table job (the path that was live all run: 19,807 sdma1 jobs in the last 60 MB of the file, about the last 50 s it covers), or on something else. The trace has to cover the stall to answer it.

## u35b: u35 again with the top's in-memory kernel trace; one run (2026-12-07 00:52, clean boot of 00:46)

**Why the rerun:** u35's trace window was lost in the reboot (the pipe ended 20 s before the stall). Same build and words as u35.
- **Trace:** the top's ring-buffer trace, 128 MB per CPU. Events: the scheduler events plus `amdgpu_vm_grab_id`, `vm_flush`, `cs_ioctl` and `sched_run_job`.
- **Stop:** the root unit bc5-ftrace-ring stopped it at BC5's first record (`wg451-…-005349`, monotonic 429.13) and wrote it out.
- **Files:** the trace is in `~/bc5-data/captures/ftrace-u35b/trace.txt.zst` with `trigger.txt`, and the log is `u35b.log.zst`.
- **Timing:** the run started at monotonic 345.23 s and stalled at about 81 s.

**The stall, u33's form:** gfx #2131 (seq 2074) is in flight. Compute #2132-#2138, one on each of rings 0-6, never began.

**The kernel trace shows the cycle (all fences of PASID 32, BC5's VM):**
1. **421.415:** gfx #2131 is CS `387:2074`. It got VMID 6 and ran at once, then waits on the GPU for labels the compute jobs write.
2. **421.444 on:** bc5-ring's VA ops queue page-table jobs on sdma1, and the scheduler holds each one (`drm_sched_job_unschedulable`) on `387:2074`. That is 199 such dependencies (377:98676 …). This is the stock clearing path: a page-table update synced to the VM's jobs (`AMDGPU_SYNC_EQ_OWNER`).
3. **421.508-421.516:** the compute jobs 385:29, 383:30, 610:1, 612:1, 614:1, 616:1 and 618:1 are each held on sdma1 job `377:99230`. They never get a VMID or run. bc5-cq1's 389:4 at 423.54 is held on the same fence. That is the CS's wait for the VM's last update, `vm->last_update` (`amdgpu_cs.c:1204`).
4. So compute ← page-table update ← gfx #2131 ← compute's labels. **This is the top's cycle, now seen in the kernel.**
- **VMIDs are not the cause:** grabs never waited, and VMIDs 5, 6 and 7 were handed out at once.

**Which VA ops (vu451, with `path_of` fixed):** 404 REPLACEs ran with gfx #2131 in flight.
- 184 at line 1388 map a BO into a PRT window (flags 0xe), and each moved `remainder` +1: they cut the PRT mapping, so the stock clearing path was synced to the gfx job. These made the sdma1 jobs of step 2.
- 120 more at line 1388 and 100 at line 1391 (the PRT hand-back, flags 0x10) took the module's HOLD path. Their update syncs only to the new BO's moves (`amdgpu_vm.c:1347`), and the trace shows no dependency of theirs on the gfx job.
- None of the 404 ranges was referenced by the live job.

**Fix sites (for the top's decision):**
- **Module:** a REPLACE that cuts an old mapping (the remainder case) takes the nohole path too. Its update would not sync to the VM's jobs, as for the covered part. The console changes page tables without waiting for queued jobs. This is the top's call, needs a rebuild and a boot, and is report only.
- **Emulator:** map a BO into a PRT window only with REPLACEs that cover whole existing mappings, so nothing is cut. For example, keep the PRT window as mappings at the granule the title maps in. This is not built and needs a design.

**Kernel line reading:** not done for this boot. The box went down after the trace was written.

### The module fix for F956: patch 0010 (2026-12-07, written, not built)

**The top's decision:** the fix goes in the module, in console form.
- **Patch:** `backend/kernel-patches/0010-amdgpu-vm-nohole-cut.patch`, md5 `600e571136130411097d58a7cd85e873`, added to `series`. It is numbered 0010 because exp 0443's branch already has a 0009 that is not part of the module.
- **What it does:** at `bc5_vm_nohole=4`, a REPLACE that cuts a PRT mapping or a resident per-VM BO's mapping no longer takes the stock clear, which is synced to every job of the VM.
  - The covered part is held as at 1-3.
  - The head and tail of the cut mapping are rewritten in the same ioctl, before the PDEs.
- **Counter:** `bc5_vm_nohole_cuts`. Modes 0-3 are unchanged.
- **Checks done:**
  - It applies (`git apply --check`, `patch --dry-run`) on the OGC v7.3.5-ogc3 sources (`7522e30f`) after 0001, 0003 and 0006-0008.
  - The box's read-only `bc5-driver.sh check` reports every md5 ok.
  - Not compiled, as ordered.
- **Staged build repo on the box:** `~/bc5-work/exp0451/drv0010/repo` (the previous build's repo copy, plus 0010 and the new `series`).
- **Catcher for u36:** vr451 reads eight counters (`cuts` added; -1 without the patch) and flags a CUT path. Build `priv451u36`, words as u35.

## u36: module 0010 at `bc5_vm_nohole=4`; one run (2026-12-07 01:19, clean pinned boot of 01:17)

**Setup.**
- **Module:** the top built and booted 0010 (PIN `d952a69c`, 11 compute rings, self-test passed) and set `bc5_vm_nohole=4` through sysfs. bc5-pin sets 3 at each boot.
- **Build:** `priv451u36` (vr451 with the `cuts` counter); words as u35.
- **Trace:** the top's ftrace ring unit was armed. Trace: `~/bc5-data/captures/ftrace-u36/trace.txt.zst` with `trigger.txt`. Log: `u36.log.zst`.

**Counters** (vr451's samples; all reset by the reboot):

| When | cuts | remainder | holds | flushes | native, pending, released, skipped |
|---|---|---|---|---|---|
| Start | 0 | 0 | 0 | 0 | 0 |
| First 5 s | 120 | 0 | 0 | 140 | 0 |
| At the stall | 10,936 | 0 | 410 | 15,150 | 0 |

- Every cutting REPLACE took the 0010 path, and none went to the stock clear.
- 193 ops in the vu451 window carry the CUT tag.

**Result: a stall at about 85 s (01:20:45), not past the old window.**
- **The kernel cycle is gone.**
  - The trace has no `drm_sched_job_unschedulable` and no `add_dep` of BC5's jobs in the last 8 s.
  - Every compute job got its VMID and ran at once, including ring 3's #2819 (394:70, VMID 7 at 208.611).
  - sm451's "not begun" for #2819 is the hardware queue: it waits behind ring 3's #2806, which is still polling.
- **What stops it now (sm451, gp451 `gp451-20261207-012045-4485-1.txt`):**
  - **gfx #2815** (seq 2240) is stuck at piece 1 +52 on `wait == 0x631e` on 0x1055c00200, right after its own `RELEASE_MEM 0x631e` at +40 (EOP event 0x28). The label reads 0x631d.
    - lt451's sampler saw the label climb steadily to 0x631d (the previous gfx job's continuation #143, slot 30) and never saw 0x631e.
    - The kernel agrees: `gfx_0.0.0 timeout, signaled 18894, emitted 18896` at 01:20:54, then a reset that failed.
  - **Compute #2816-#2819** wait `≥ 0x8c1` on labels (0x...ba0, 0x...7c0, 0x...780, 0x...8e0) that only the next gfx jobs write.
  - **The title's CPU:** game-main has waited on a semaphore for 8 s (`sem_wait`, last signalled by guest-18), so no next gfx job comes.
  - **Waves:** 0 at the record (we451, cx451).
  - **No VM fault** in the kernel lines.
- **This is the u33 form** (gfx #2093 one short at its own release-then-equal-wait), now without the kernel cycle in front of it: the gfx job's own end-of-pipe release does not land.
- **Contradiction, TODO(verify):** pm451 says all 17 of #2815's marks ran. If the marks are written ahead of the ME (by the PFP), they do not show the ME's progress. The kernel's gfx timeout says the job did not finish.

**Verdict.** 0010 removes F956's kernel cycle (remainder 0, no scheduler holds). The next stop is the gfx job's own EOP release that never lands, with no waves running and no fault: the open link named in u33.

**Proposed next (needs a GO):**
- A catcher on that release: what the EOP waits for in the gfx pipe at +40, the CP's state (`GRBM_STATUS` and `CP_*` busy bits, through the existing umr-free sampler if it reads them; else TODO), and the job's pieces before +40.
- A run with fo451 off (`BC5_0451_FLIP_WAIT_NO_FLUSH_LOCK=0`), to rule out the u33 change in chain order.

## u37: catcher vd451 on module 0010 (`bc5_vm_nohole=4`); one run (2026-12-07 01:38, clean pinned boot of 01:21)

**Why.** The top's GO for catcher 1: decode the stuck RELEASE_MEM as BC5 emits it against the title's original, list the work between the last landed release and it, and read the CP's state at the stall.

**Setup.**
- **Build:** `priv451u37` = u36's build + `mkvd451b.py`, applied last to direct.cpp (normal `3d88aefe`, lean `cce020d3`).
- **vd451 adds to vw451's window:**
  - every packet line carries its raw dwords;
  - RELEASE_MEM, ATOMIC_MEM, COPY_DATA, LOAD_SH_REG_INDEX, ACQUIRE_MEM and DISPATCH_DIRECT are decoded field by field;
  - the two label releases are printed next to the title's originals;
  - every held rc451 image is walked whole, with its pool buffer's GPU address.
- **Words:** as u36. `bc5_vm_nohole` was already 4 (read from sysfs before the run), and the top's ftrace ring was armed.
- **Files:**
  - log `u37.log.zst`;
  - trace `ftrace-u37/trace.txt.zst` with `trigger.txt`;
  - devcoredumps `20261207-013958-devcd1.txt` (comp_1.1.0), `-014000-devcd2.txt` (comp_1.0.1), `-014009-devcd3.txt` (gfx_0.0.0).

**Result: a stall at about 97 s (01:39:53), the u36 form.**
- **What the stall records say (same as u36):**
  - sm451/gp451 place gfx job #3819 (seq 2433, slot 0) at piece 1 +52 on `wait == 0xa696` (label 0x1055c00200).
  - The label reads 0xa695 from the CPU, from GPU L2 and from GPU memory.
  - Module counters: cuts climbing, remainder 0.
- **Where the CP actually is (devcoredump):**
  - gfx `CP_IB1_BASE` = 0x120000100be0 = rc451 pool buffer 1, image +744.
  - That is the 1972-dword chain target of continuation #384's IB at +738. `CP_IB1_CMD_BUFSZ` is 0x7b4 (= 1972): the IB has just been entered.
  - #384 belongs to job #3819 (cc451: buf 1, gen 160, slot 0, seq 2433).
  - On its way there #384 passed ME `wait ==` 0xa6d9, 0xa6da, 0xa6db, 0xa6dc and 0xa6dd on the same label. So the label did reach 0xa6dd, and the release of 0xa696 at piece 1 +40 landed long before.
  - `GRBM_STATUS_SE0-3` = 0x6 in the later two dumps: no shader engine busy. In devcd1 `CP_CPF_STALLED_STAT1` = 3. TODO(verify): bit meanings from the gfx10 register header.
  - `CP_IB2_BASE` = 0x800100015000 with 0xa8 left is the same in u36 and u37 and is not one of BC5's images (job slots are 0x1000_0000_0000 + slot << 32, direct.cpp:274/592). Taken as stale.
- **The label is written backwards (ml451):**
  - During #3819 the label goes 0xa6c2 → 0xa605, 0xa6c4 → 0xa60a and 0xa6dd → 0xa60d (step backs #385 to #387).
  - Each older value is a release of continuation #381, the nest-1 continuation of the previous job's chain (seq 2431, slot 30, buf 2, built about 30-38 ms earlier).
  - The last values the sampler saw are 0xa690 to 0xa695, about 2.03 s before the record; "no image kept carries its release".
  - So the label ends at an older value, and every later `wait ==` of #3819/#384 (0xa6de onwards) can never match.
- **u36 is the same (checked again in `u36.log`):** 137 step backs. The last ones are #141's values overwriting #144's: 0x6348 → 0x62d0 and 0x635a → 0x62dd. The CP was in #144 (`CP_IB1_BASE` in pool buffer 4), and the label ended at #141's 0x631d.
  - This also explains u36's "17 of 17 marks ran": the marks did run.
- **The release BC5 emits vs the title's original** (the label's release of the next value):
  - **Original:** RELEASE_MEM event_type 0x28, event_index 5, gcr_cntl 0, cache_policy 0, dst_sel 1, int_sel 0, data_sel 1.
  - **BC5's same-shaped releases** of this label (all of #384's) differ only in dst_sel 0 (uc439). They landed thousands of times in the run. The release's encoding is not what stops it.
  - vd451's own BC5-side copy of #3819 piece 1 +40 read other packets: the job's image pointer seen at the timeout no longer holds that job. A catcher limit (TODO: keep a copy of the release at build time); it does not change the reading above.
- **Draws/dispatches** between the last landed release and the stuck wait are in the log (vw451 job walk and the whole of #384). With the label ending on an older value, the window is not where the stop is.

**Verdict.** The u33/u36/u37 stop is not an end-of-pipe release that never lands. The gfx label is overwritten with older values by the previous job's nested continuation (#381 / #141) while the next job's chain (#384 / #144) runs. The next job's `wait ==` on the label then never matches. Open: how an older continuation's releases execute after the newer chain has started, on the one gfx queue.
- Candidates, none tested:
  - a chain or REWIND that jumps back into the old continuation's image;
  - a pool buffer reused (gen) while the CP or GL2 still reads the old generation;
  - the guest-side chain target of the old continuation (its tail IB into title memory) being run twice.

**Proposed next (needs a GO):**
- A catcher on the step back: at the first step back of a label value by more than a set distance, record which rc451 buffers and generations hold the older value's release; whether that image's REWIND word or tail chain was rewritten after it was built; and the gfx `CP_IB1/IB2` at that moment (top's umr, or the devcoredump path if a timeout can be forced there).
- fo451-off is not run: catcher 1 was not inconclusive.

## u38: step-back catcher sb451 (and gh451 built in, off); one run (2026-12-07 01:56, clean boot of 01:40)

**Why.** The top's GO: test their candidate first. Does BC5 write the title's command memory (a patched REWIND site, a chain into a pool buffer) and leave it there for the next frame? Record at the step back the title-memory words at the REWIND sites against their values at build. Also say whether slots 30 and 0 share a hardware ring.

**The candidate, read from u37's build source before the run:**
- BC5 writes no title command memory in this build. The one writer is pk451's write-back of field rewrites into the guest's piece, and it is off: `BC5_0451_PIECE_INPLACE` is unset and the log has no pk451 line. ip448 ran 0 pieces in place (its count line in u37).
- rc451 writes its hooks only into BC5's copies, and its trampolines and images only into its own pool.
- **Rings:** the kernel lists one gfx ring, `gfx_0.0.0`. BC5's job slots 0-31 are its own scratch areas (VA 0x1000_0000_0000 + slot << 32, direct.cpp:592), not rings. Every gfx job, slot 30 or slot 0, runs on the one ring.

**Setup.**
- **Build:** `priv451u38` = u37's + `mksb451b.py` (normal `95dac403`, lean `2e6da641`).
- **sb451** (`BC5_0451_STEP_BACK=1`, on): at the first 8 step backs of more than 16 on a listed label, it prints:
  - for the continuations of the older and the newer value (and the older one's parent): their cc451 R/B/F events with times;
  - their REWIND words in the title's memory now against at build;
  - their buffer's generation, owner, word and trampoline;
  - then every pool buffer.
- **gh451** (`BC5_0451_HOOK_GEN`): off in this run.
- **Words:** u37's + `BC5_0451_STEP_BACK=1`. `bc5_vm_nohole=4` and the ftrace ring were set by the top.
- **Files:** log `u38.log.zst`; trace `ftrace-u38/`; devcoredumps `20261207-015812-devcd1.txt` (comp_1.3.0) and `-015823-devcd2.txt` (gfx_0.0.0).

**Result: a stall at about 80 s** (sm451 stall #1 at about 01:58:08). The label 0x1055c00200 shows 118 step backs (178 in all labels).

**The eight sb451 dumps** (all in the first frames with continuations, #1 to #10):

| Step back | Older value from | Newer value from | Older's record freed | Its REWIND in title memory |
|---|---|---|---|---|
| 0x3615 → 0x3592 | #1 (buf 1 gen 1) | job #2107 | 1.0 ms before | the same as at build |
| 0x3648 → 0x35d9 | #4 (buf 4, nest 3) | #6 | 10.8 ms before | the same |
| 0x36cb → 0x36a1 | #7 (buf 1 gen 2) | #8 | 0.8 ms before | the same |
| 0x36ea → 0x36ab | #7 | job #2116 | 1.3 ms before | the same |
| 0x371c → 0x36ac | #7 | #9 (buf 3) | 9.4 ms before | the same |
| 0x2e0 label 0xe2 → 0x7a | #7 | #7 | 9.8 ms before | the same |
| 0x379b → 0x377a | #10 (buf 1 gen 3) | #10 | 0.26 ms before | the same |
| 0x2e0 label 0x1ad → 0x15a | #10 | #10 | 1.1 ms before | the same |

- **The title's memory is not the cause.** Every REWIND's dword 1 (VALID) and its 4 tail dwords are the same now as when the continuation was built. BC5 wrote none of them (pk451 off).
- **Every older value belongs to a continuation whose job had already passed its kernel fence.**
  - `Device::finish` sees `amdgpu_cs_query_fence_status` expired; rc451 then frees the record and the buffer.
  - The step back comes 0.26 to 10.8 ms after that free.
  - The freed buffer still holds the old image, its trampoline (to the image start) and its word 1.
  - In two dumps the older and newer values come from one image (#7, #10): the image runs a second time from an earlier point.
- **Buffer 1 is the one handed out again first.** `take()` returns the lowest free buffer, and these buffers are reused within milliseconds:
  - buffer 1 went gen 1 → 2 → 3 over #1, #7, #10;
  - in u37, buffer 1 went from #380 (gen 159) to #384 (gen 160) 5.9 ms after the free.
- **Reading** (fits u37 and u38; TODO(verify) which part of the GPU reads the old value):
  - A new hook into a reused buffer waits for `word == 1`, and `take()` has just cleared the word to 0.
  - If the CP's read of the word returns the previous hand-out's 1, the hook opens before the new image is built.
  - The CP then runs the buffer's old image (or a half-rewritten one), and with it the old image's own nested hooks (u37: #380 → #381 in buffer 2, still at 1).
  - The old releases land again: a step back, then waits that never match.
- **What fixes it:** a hook value of its own per hand-out. That is gh451: a counter from 2 upwards, written by the build; the hook waits for that value. An old or stale word can no longer equal it. gh451 is in this build and needs only its word.

**Verdict.** The top's candidate (BC5 leaving a patch in title memory) is ruled out for this build. The replays come from rc451's pool reuse: a freed buffer, still holding its old image and a word of 1, is handed out again within milliseconds, and a hook that waits for `== 1` can open on the old word.

**Next (needs a GO):** u39 = the u38 build with `BC5_0451_HOOK_GEN=1` added (sb451 kept on): one run on a clean boot.
- **Pass:** no step back of the gfx label, and the run goes past the 80-97 s window.

## u39: gh451 on, sb451 on (the u38 build); one run (2026-12-07 02:01, clean boot of 01:58:53)

**Why.** The top's order ("fixes first, then test"): both sb451 and gh451 on, one run. If gh451 is the fix, the run passes the window; if not, sb451 records why. (Their message came after u38 had run with gh451 off, so this run is u39.)

**Setup.**
- **Build:** `priv451u38`, unchanged.
- **Words:** u38's + `BC5_0451_HOOK_GEN=1`; the log confirms `BC5_0451_HOOK_GEN=1`.
- **Box:** `bc5_vm_nohole=4` and the ftrace ring set by the top.
- **Files:** log `u39.log.zst`; trace `ftrace-u39/trace.txt.zst` with `trigger.txt`.

**Result: a stall at about 80 s** (sm451 stall #1 at about 02:02:30; gfx #2693 seq 2147; label 0x1055c00200 = 0x5e61). gh451 is not the fix. 238 step backs in all labels (169 on the gfx label).

**The eight sb451 dumps, all with gh451 on:**
- Each buffer's word now holds its own value (ref 2, 5, 7, 8, 9: one per hand-out). A hook could only open on a word written for its own hand-out.
- The step backs are as in u38: each older value belongs to a continuation freed at its job's kernel fence 0.6 to 12.8 ms earlier (#1, #4, #6, #7, #8).
- Every REWIND word in the title's memory is the same as at build.
- In 7 of the 8, the newer value comes from the next job itself (#2107, #2112, #2118), not from a continuation.
- So the step back comes when the next gfx job runs, and the older values it writes are not in that job's scanned image: ml451's map still names the freed continuation as their last releaser.
- **ip451 at the timeout:** 2709 jobs, 0 pieces run in place, 14,954 REWINDs with VALID already set at the submit, 0 of them rewritten before the fence.

**Verdict.** The stale-hook-word reading of u38 is refuted: with a value of its own per hand-out, no old word can open a new hook, and the replays come all the same. What holds across u37-u39:
- the older values replay right after their continuation's job fence;
- they appear when the next gfx job runs;
- that job's image as BC5 scanned it does not carry them.

**Open:** the next job runs commands with the older releases that BC5 did not scan. Candidates, none tested:
- an INDIRECT_BUFFER or chain in the job (or in a continuation built for it) that still points into the title's memory and runs it in place unscanned: the tail of a REWIND that was VALID at the submit (14,954 in this run), or an IB that BC5 cut or did not collect;
- the title's own segment at the old continuation's tail target, run again through such a pointer.

**Proposed next catcher (needs a GO):** at each gfx submit, list every IB/chain target in the final job image and in each continuation image that is neither a job slot nor a pool buffer (that is, title memory the CP would run as is). Scan those targets for releases to the listed labels, and at a step back name the job/continuation and the target that holds the older value.

## u40: catcher ut451 + fix candidate rv451 (both on); one run (2026-12-07 02:13, clean boot of 02:03:18)

**Why.** The top's GO for the unscanned-target catcher, with their candidate. The candidate: a REWIND already VALID at the submit is copied inline with the chain words BC5 read then. If those were left from an older frame, the CP follows an old chain into older title segments. The fix: never take a REWIND tail from the early copy. In the same build behind its own switch, on in the run.

**Already in hand before the run (u39's ip451):** each submit read the words of every VALID-at-submit REWIND from the title's memory, and each fence compared them again: 0 of 14,954 changed. ip451 reads the title's memory, not BC5's copy, so u40 tests both parts directly.

**Setup.**
- **Build:** `priv451u40` = u38's + `mkut451b.py` (normal `2faaaf87`, lean `537d5166`).
- **ut451** (`BC5_0451_UNSCANNED=1`):
  - in ml451's scan of every image BC5 runs, it finds each INDIRECT_BUFFER(_CNST) whose target is below the job-slot range, that is in the title's memory and run as it is;
  - it logs that target and scans the words now (depth 3) for label releases, recorded as kind 'u';
  - it prints a count at a timeout.
- **rv451** (`BC5_0451_REWIND_ALL=1`): rc451's `find_rewind` takes every REWIND, VALID or not. Every tail is read by rc451 when its poller sees VALID, never from the early copy.
- **Words:** u38's (sb451 on, gh451 off) + both.
- **Box:** nohole 4 (bc5-pin sets it now); ftrace ring armed by the top.
- **Files:** log `u40.log.zst`; trace `ftrace-u40/trace.txt.zst` with `trigger.txt`.

**Result: a stall at about 85 s** (sm451 stall #1 at about 02:15; gfx #2796 seq 2174; label 0x1055c00200 = 0x66df).
- **rv451 was active:** 8,192 REWINDs handled, 4,604 nested, 3,590 already VALID at the copy; 0 not handled.
- **Step backs remain:** 81 in all labels, 48 on the gfx label, against 118-169 before. lt451 counts 51,925 "releases in two images": with rv451 a VALID tail is both copied into the job by ib_chain and built again by rc451.
- **ut451: 0 IB targets in the title's memory** in any image BC5 ran (job pieces and continuations), so 0 releases found there.
- **sb451, as in u38/u39:**
  - each older value belongs to a continuation freed at its job's fence 1.2 to 9.8 ms earlier (#13418, #13459, #13542, #13547, #13550);
  - the newer value comes from the next job (#2098, #2103, #2119) or a continuation;
  - the REWIND words are unchanged.

**Verdict.** Both of the top's candidates are refuted for this run:
- No BC5 image points the CP at title memory that BC5 did not copy and scan.
- Taking every REWIND tail late (rv451) does not stop the step backs or the stall.

The older values still come back 1-10 ms after their continuation's job fence, when the next job runs. BC5's own scans cannot show what the CP executes then.

**Next (needs a GO):** a GPU-side witness. At the start of every continuation image, and right after each hook, a WRITE_DATA of the record id into a BC5 log buffer (a slot per hand-out generation). At a step back, it shows whether the CP entered the older value's image again after its job's fence, and from which hook.

## u41: GPU witness ws451 (on pm451's marks); one run (2026-12-07 02:32, clean boot of 02:15:54)

**Why.** The top's order: first test offline whether BC5's images write the label with mixed DST_SEL (continuation
images TC_L2, job copies MEM: an older value dirty in GL2 written back over a newer one); build u41 with one dst_sel
only if they differ, otherwise go to the GPU witness.

**Offline dst_sel check (u37's dumped packets): all equal, so no dst_sel arm.**
- All 92 continuation-image releases to the gfx label have DST_SEL 0 (MEM); all 112 job-piece releases (gp451) have
  DST_SEL 0. Only the title's originals carry DST_SEL 1 (TC_L2).
- Both kinds go through the same `policy::filter` (uc439 / rm448), so this holds by construction.
- No WRITE_DATA writer of the label in u37's dumped images.
- uc439/rm448's reason (HANDOFF F949, citing F579): a data release through TC_L2 is not seen by the waiter while the
  guest memory type is not on the GPU mapping, and `BC5_0448_REL_L2=1` broke the second title. So TC_L2 everywhere is
  not allowed anyway.

**Setup.**
- **Build:** `priv451u41` = u40's + `mkws451b.py` (normal `fc1bd28c`, lean `09147dec`). `priv451u40` deleted.
- **ws451** (`BC5_0451_WITNESS=1`, catcher, normal only, rides on pm451's marks). pm451 already puts a GPU-clock mark
  (COPY_DATA of the GPU timestamp into a BC5 buffer, one entry per mark) before every copied piece of every job and
  continuation. A hook's trampoline enters a continuation at its piece 0 mark. So each entry holds the GPU time the
  CP last entered that piece.
  - ws451 keeps each continuation's mark ids. When the record is freed at its job's fence, it keeps the entries'
    values then (the last 512 freed records).
  - At each of sb451's step backs (first 8), for the older and the newer value's image, it shows:
    - every mark that moved after the fence ("RE-ENTERED"); piece 0 means through its trampoline, a later piece only
      means an IB into the middle;
    - which image the CP entered last;
    - how many continuations freed in the last second have any mark that moved after their fence.
  - Tag note: an older catcher (the stall thread sweep, `BC5_0451_THREAD_SWEEP`) already prints under "ws451". The
    witness lines are the ones with "older:", "newer:", "last entered" and "continuations freed".
- **Words:** u40's (sb451, ut451, rv451, pm451 on) + `BC5_0451_WITNESS=1`. Box: nohole 4, ftrace ring armed (02:17).
- **Files:** log `u41.log.zst`; trace `ftrace-u41/trace.txt.zst` with `trigger.txt`; devcoredump
  `~/bc5-data/captures/devcoredump/20261207-023417-devcd1.txt`.

**Result: a stall at about 108 s** (sm451 stall #1 at 02:34:09). On gfx, #5367 (seq 2590) began and ended; one job
was not begun (#5372). In the devcoredump, CP_IB1_BASE is in job slot 29 (0x101d_0001_5240), not in an rc451 pool
buffer. 27 step backs on the gfx label (48 in u40).
- **No re-entry after the fence.**
  - **Step back #1** (0x371c -> 0x3675): the older value is from continuation #13960, freed 6.2 ms earlier. None of
    its 3 marks moved after its fence. The CP last entered it 5,858,456 GPU ticks before the newer value's job #2176.
  - **The second dump** (label +0xe0, 0x43 -> 0x26): ml451 names continuation #13975 as the older value's last
    releaser, but all 291 of its marks never ran. The CP never entered that image, so the older value was written by
    something else. ml451 names a releaser by scanned content, not by execution.
  - **The other six dumps:** the older value's release site is no longer in ml451's site ring ("(none kept)").
  - **In all 8 dumps:** 0 of the 232-303 continuations freed in the preceding second had a mark that moved after
    their fence.
- ut451 again found 0 IB targets in the title's memory.
- **Verdict:** refuted, the CP running a freed continuation's image again after its fence. Also refuted (offline), a
  mixed DST_SEL between image kinds. The older values come from a writer that is in none of the images BC5 ran
  according to its marks (#13975), or whose site has rotated out of ml451's ring.

## u42: host write witness hw451, first form; one run, ended by the catcher (2026-12-07 02:49, boot of 02:34:47)

**Why.** The top's addition to the GPU witness: a CPU write of an older value to the label must be caught too. BC5's
soft CP, the AMM/APR worker, pd/fl waits or the title's own code could write it.

**Setup.**
- **Build:** `priv451u42` = u41's + `mkhw451b.py`, first form (normal `036b95c1`, lean `c44fc908`; deleted).
- **hw451** (`BC5_0451_HOST_WATCH=0x1055c00200,0x1055c002e0`): one 4-byte hardware write watchpoint per address on
  every thread.
  - It uses perf_event_open with PERF_TYPE_BREAKPOINT / HW_BREAKPOINT_W and sigtrap. The writing thread gets SIGTRAP
    (TRAP_PERF) right after its store. Its handler keeps the tid, the value and the RIP; a printer thread names the
    thread and the RIP's module.
  - It covers the label words, not the whole 4 KB page. A debug register covers at most 8 bytes, and a page-wide
    watch would need the page write-protected, against the emulator's own fault handling.
  - First form: new threads armed by a rescan every 20 ms, inherit off.
- **Words:** u41's + `BC5_0451_HOST_WATCH`.

**Result: exit 65 at 48 s, still loading:** "vkAcquireNextImageKHR failed: ErrorOutOfDeviceMemory", an error new in
exp 0451. No stall, no step back, no GPU kernel line; 0 CPU writes to the label caught. The suspect is the catcher
itself: each thread ever seen kept two perf fds open and none was closed (230+ threads armed by then). **Not a
result.** Rerun as u42b with the top's GO; reason: a catcher fault.

## u42b: hw451 armed once with inheritance, coverage logged; one run (2026-12-07 03:20, boot of 02:34:47)

**Setup.**
- **Build:** `priv451u42b` (normal `2f79f13f`, lean `65cf1cd2`). The same words as u42.
- **hw451, second form:**
  - The threads alive at the start are armed once with inherit + inherit_thread. Threads they create get the
    watchpoints without an fd, and nothing is armed twice. The highest perf fd is printed.
  - **Coverage (the top's check),** every 10 s and at each step back: each live thread counts as armed directly,
    started after the arm (cloned by a covered thread, so inherited), or started inside the arm's window (armed late).
- **Box:** ftrace ring armed on that boot (02:48:40), nohole 4. The u42 run ended with no GPU kernel line.
- **Files:** log `u42b.log.zst`; trace `ftrace-u42b/trace.txt.zst` (from `prev-20261207-032305`) with
  `trigger.txt`; devcoredump `20261207-032215-devcd1.txt`.

**Result: a stall at about 82 s** (sm451 stall #1 at 03:22:15: gfx #2197 seq 2078 ended, 4 not begun). 16 step
backs.
- **Coverage complete:** 55 threads armed directly (highest perf fd 177, 0 failures). Every later thread started after
  the arm (56-58), 0 in the window. All live threads (111-113) carried the watch at every count.
- **The label is written from the CPU by BC5's own thread `bc5-cq0`,** the soft CP's host replays, from inside
  `kyty_emulator`, always from one RIP. Every one of the 257 printed CPU writes (of 494 by the last step back) is by
  `bc5-cq0`; no other thread, and none from the title's code.
- **The CPU writes count up by one, behind the GPU,** and each step back's older value is one of them:
  - step back 0x3732 -> 0x3697: `bc5-cq0` wrote 0x3697, 0x3698, ... 0x36d0, the last 0.001 ms before the sample,
    while the GPU had already put 0x3732 there;
  - 0x382d -> 0x37c9: `bc5-cq0` wrote 0x37c9 0.835 ms before the sample, then 0x382f;
  - 0x3a15 -> 0x39bd: `bc5-cq0` wrote 0x39be ... 0x39c4 about 1.5 ms before, then 0x3a17;
  - label +0xe0, 0xc6 -> 0xa5: `bc5-cq0` wrote 0x9e ... 0xa5 about 9 ms before.
- p109's census over 10 s: 278 dcb host replays, each with one release, one WRITE_DATA and one 64-bit wait on the
  CPU.
- ws451 again: none of the named older continuations entered again after its fence. Two of them (#13751, #13834)
  never ran.
- **Verdict:** the step backs are BC5's host replays writing the label's data on the CPU after the GPU has already
  written newer values, not the GPU. This fits u38-u41: the older values come 0.3-11 ms after the older record's
  fence, in no image the CP re-entered. The fix belongs in the soft CP's replay: a release (or WRITE_DATA) that the
  GPU's image also performs must not be written again from the CPU. The replay path is in `bc5LleAgc.cpp`'s
  soft CP (p109/ro112/ts111 handling).

## u43: fix rk451 (the soft CP's replay does not perform again what rc451's continuation images run on the GPU); one run (2026-12-07 03:37, clean boot of 03:22:45)

**Why.** u42b: every CPU write of the gfx label is `bc5-cq0`'s host replay, behind the GPU, and each step back's older
value is one of them. The top's GO: the replay must not perform a RELEASE_MEM or WRITE_DATA that the GPU image performs
itself (the console has one CP, every write happens once, in order). Keep the host write only where the GPU image does
not carry the packet.

**History: why the replay writes at all.**
- **The soft CP (F20) replays every buffer on the host.** It ran whole frames for the first title before the direct
  path.
- **The direct path's marks.** Once the direct path ran buffers on the GPU, the job's marks (`GpuDone`, from
  `executed_offsets_of`: the packets that survived the filter into the job copy) made the replay skip every packet the
  GPU ran. It keeps only what the GPU cannot do here: the EVFILT_GRAPHICS events (INT_SEL cleared by the filter).
- **What stays a host write** is what the filter takes off the GPU and NOPs in the copy. Per the code and F143/F378
  ("the soft CP's EOP events and the dropped-packet writes"), these are:
  - waits the filter drops as unsatisfiable (pw439);
  - packets dropped by a root offset (pw439);
  - EOP/INT_SEL events (EVFILT_GRAPHICS, always on the host);
  - a replay with no marks after a failed submission (tr448f, run whole).
- **F938 (11-28)** is the same class: marks lost in a chain slot made the replay run every packet behind the GPU and
  roll frame labels back. It was fixed in the shared tree.
- **What exp 0451 added.** rc451 takes a REWIND tail out of the job copy (a hook and NOPs stand there) and runs it from
  a continuation image. The job's marks call every tail packet "not run", so the replay performs the tail's
  RELEASE_MEM, WRITE_DATA and waits again on the CPU after the job's fence. No F-row added host writes for labels on
  purpose. The double write is a gap in the marks.

**Setup.**
- **Build:** `priv451u43` = u42b's + `mkrk451b.py` (backend) + `mkrk451h.py` (host) (normal `e2f36554`, lean
  `dbb950f3`; `bc5_rk451_done` linked in both).
- **rk451** (`BC5_0451_REPLAY_GPU_DONE=1`, fix, normal and lean, off unless "1"):
  - Each piece rc451 filters into a continuation image registers its guest address with the offsets that survived
    the filter (the same rule as the job's marks); the last 16,384 pieces are kept.
  - The soft CP asks `bc5_rk451_done(packet)` for a packet its job marks call not run, in a replay with marks. A packet
    the GPU runs from a continuation image is then treated as GPU-run.
  - A packet the filter NOPs in the image stays a host write. A replay without marks is unchanged.
- **Words:** u42b's (sb451, ws451, hw451 on) + `BC5_0451_REPLAY_GPU_DONE=1`. ftrace ring self-armed (03:23:05),
  nohole 4.
- **Files:** log `u43.log.zst`; trace `ftrace-u43/trace.txt.zst` (from `prev-20261207-034026`) with `trigger.txt`;
  devcoredump `20261207-033936-devcd2.txt`.

**Result: 0 step backs on all six labels** (ml451 at the timeout: "0 steps back in all"; u40 48, u41 27, u42b 16 on
the gfx label). rk451 handled 2,048+ replay packets that had run in continuation images (37,472 pieces registered).
- `bc5-cq0` still wrote the label 131 times (p109: per 10 s, 194 wait64, 199 WRITE_DATA and 185 releases still on the
  CPU in dcb replays), counting up and never behind the GPU now. Which packets these are is not yet named: write
  sites the filter takes off the GPU, or pieces rk451 does not cover.
- **The stall is not gone. A stall at about 78 s** (sm451 stall #1 at 03:39:17), before the old 80-95 s window:
  - gfx #2059 (seq 1983) ended, 3 not begun; a compute job (ring 0 seq 16) timed out too.
  - CP_IB1_BASE was 0x1200_03f0_4b80: pool buffer 63, image +4816. That is continuation #13167 (nest 1), at a piece
    whose RELEASE_MEM writes label +0xe0 = 0x1b9 and whose next WAIT_REG_MEM waits for the label == 0x1b9. The label
    held 0x1b9 at the dump: the wait was met, as in u37.
- **Pool exhaustion, new since rv451:** "no pool buffer free: its tail runs as copied" appears 9,621 times in u43,
  from well before the stall (its first line at 4,031 of the log, stall #1 at 17,246). Continuation #13167 and its
  neighbours each met about 210 nested REWINDs without VALID with no buffer left; their tails run from the stale early
  copy. The counts are u40 17,170, u41 13,224, u42b 18,319, and **0 in u37, u38 and u39** (before rv451). rv451
  (`BC5_0451_REWIND_ALL`, on since u40, refuted as the fix) sends every REWIND through rc451's 64-buffer pool.
- **Verdict:** rk451 removes the step backs: the replay's double writes were their whole cause. The stall is a
  separate problem. In u40-u43 it comes with rv451's pool exhaustion: tails without VALID running from the stale
  copy. Next candidate: u43 with rv451 off (rk451 on), one run.

## u44: rv451 off, rk451 on, fix bw451 (no tail runs as copied) and catcher lb451 (the replay's label writes named); one run (2026-12-07 03:55, clean boot of 03:40:06)

**Why.** The top's GO: u43 with rv451 off. In the same build, behind its own switch and on in the run: a REWIND without
VALID that finds no pool buffer must never run its tail as copied. Also name the label writes `bc5-cq0` still made in
u43.

**Setup.**
- **Build:** `priv451u44` = u43's + `mkbw451b.py` (backend) + `mkbw451h.py` (host) (normal `89867eec`, lean
  `61973366`). `priv451u43` deleted.
- **bw451** (`BC5_0451_POOL_WAIT=1`, fix, normal and lean):
  - **In a continuation build:** the nested REWINDs that need a buffer are counted against the free buffers first.
    When short, the build is put back and tried on the poller's next round; the GPU keeps waiting at its hook.
  - **At a submit:** a REWIND without VALID that finds no buffer waits, the lock let go, until a job's fence frees one.
    A tail copied before VALID is not made right by a later VALID, so the wait is for a buffer only.
  - Counted.
- **lb451** (`BC5_0451_LABEL_WRITERS=1`, catcher, normal only, the addresses of `BC5_0451_HOST_WATCH`): each replay
  packet the CPU performs on a watched word is logged with:
  - the replay's kind and whether it has marks;
  - whether the packet sits in a buffer the job's marks cover, and whether it is in an rc451 piece (backend
    `bc5_rk451_where`);
  - its fields.
- **Words:** u43's without `BC5_0451_REWIND_ALL` + `BC5_0451_POOL_WAIT=1 BC5_0451_LABEL_WRITERS=1`. ftrace
  self-armed (03:40:26), nohole 4.
- **Files:** log `u44.log.zst`; trace `ftrace-u44/trace.txt.zst` (from `prev-20261207-035733`) with `trigger.txt`;
  devcoredump `20261207-035645-devcd2.txt`.

**Result: a stall at about 85 s** (sm451 stall #1 at 03:56:26: gfx #2536 seq 2143 ended, 1 not begun; compute ring 0
seq 103 also held). CP_IB1_BASE is in job slot 30 (0x101e_0000_5d40).
- **bw451 never acted:** 0 builds put back, 0 submit waits, 0 no-buffer cases. With rv451 off the pool is never short,
  as in u37-u39. The fix is in place but not exercised.
- **Step backs are back:** 45 in all labels, 24 on the gfx label. sb451 names a job as the older value's releaser in 7
  of 8 dumps; hw451 shows the older value written by `bc5-cq0` (step back 0x37d5 -> 0x37a5: `bc5-cq0` wrote 0x37a5,
  0x37a6, ...).
- **lb451 names the replay's CPU writes** of the label: 512+ by the count at the power of two, all RELEASE_MEM (op
  0x49) in dcb replays:
  - **442 in buffers no job mark covers and in no rc451 piece.** The GPU runs these releases too: sb451/ml451 name the
    jobs' pieces as their releasers. Example: a release at a buffer's start writing the label 0x37a5 that the step
    back then shows. These are the step backs' writers.
  - **65 in an rc451 piece, filtered off the GPU there.** The filter NOP'd the release in the continuation image. These
    are host writes by the rule.
  - **3 in a buffer the job's marks cover, filtered off the GPU there.** Also host writes by the rule.
  - **2 in a dcb replay without marks** (a failed submission, replayed whole by rule).
- rk451 still skipped packets of continuation images (131,072+). 4,493 pieces were registered: with rv451 off only
  REWINDs without VALID at the submit go through rc451.
- **Verdict:**
  - The replay's double writes have a second source. With rv451 off, a REWIND already VALID at the submit is copied
    into the job inline (ib_chain). Its tail's releases run on the GPU from the job copy, but the job's marks do not
    cover the buffer the replay walks for them, so the replay writes them again.
  - In u43 (rv451 on) the same tails went through rc451 and rk451 covered them, which is why u43 had 0 step backs.
  - The marks must cover every guest packet the GPU ran, whatever path copied it. rk451 covers rc451's images; the job
    copy's inline tails are the gap left.
  - The stall (78-85 s) stays in both arms, so the step backs are not what stalls the title.

## u45: rv451 + rk451 + bw451 + fix jm451 (job marks cover every job piece); one run (2026-12-07 04:09, clean boot of 03:57:15)

**Why.** The top's GO: with rv451, rk451 and bw451 on, and the marks fix as its own switch, the replay is correct
whatever path a tail takes. The run's main job is a clean reading of the stall with nothing replaying behind the GPU
(the u34-u37 method), and whether bw451 ever waits.

**Setup.**
- **Build:** `priv451u45` = u44's + `mkjm451b.py` (backend) + `mkjm451h.py` (host) (normal `e9b4ecd1`, lean
  `73e12f97`). `priv451u44` deleted.
- **jm451** (`BC5_0451_JOB_MARKS_ALL=1`, fix, normal and lean, needs `BC5_0451_REPLAY_GPU_DONE=1`):
  - Every piece of a job copy registers its guest address with the offsets that survived the filter into the job copy,
    in rk451's registry (65,536 pieces now). The newest registration of an address wins.
  - The replay treats a packet in such a piece as GPU-run, whatever the slot's marks hold. A packet the filter NOP'd
    stays a host write.
  - lb451 now names job pieces too.
- **Words:** u44's + `BC5_0451_REWIND_ALL=1 BC5_0451_JOB_MARKS_ALL=1`. ftrace self-armed (03:57:33), nohole 4.
- **Files:** log `u45.log.zst`; trace `ftrace-u45/trace.txt.zst` with `trigger.txt` (no reboot: taken from the ring
  directory itself); devcoredump `20261207-041108-devcd1.txt`; fault record `faults/20261207-041108` (exit 86).

**Result: a stall at about 94 s** (sm451 stall #1 at 04:10:59). The kernel's ring timeouts on the compute rings and
gfx_0.0.0 then reset each ring successfully. The emulator wrote its fault record and exited 86 at 100.7 s; there was no
gpu-watch reboot. **This boot has GPU resets: no further run on it.**
- **The replay behind the GPU is gone:**
  - lb451 names only 3 CPU writes of the label in the whole run. Two are in dcb replays without marks (a failed
    submission, whole by rule). One is a release the filter took off the GPU in an rc451 piece (a host write by rule).
  - 1 step back in all labels (u44: 45). rk451/jm451 had 44,383 pieces registered.
- **Stall reading (u34-u37 method):**
  - **gfx:** job #2390 (seq 2334) is in flight. The CP's IB1 is 0x1200_0020_0140: pool buffer 2, continuation #15531
    (nest 1), its IB at image +64. The PFP header dump starts at WAIT_REG_MEM. The wait at +80 is an rc451 hook: wait
    for pool buffer 6's word == 1, now 0.
  - The gfx label 0x1055c00200 is 0x40ea, written by #15531's own release before the hook. gp451's "first unmet"
    (job #2390 piece 1 +52, == 0x40c5) was passed long before; the job's own +1662 released 0x40e8 after it.
  - **Buffer 6 is record #15535** (root #15530, nest 2). Its REWIND is VALID (set at registration, seen 2.8 ms before
    the dump), but it is **"WAITING (not built)"**. bw451 put it back 4,771-5,378 times: "needs 131 pool buffers for
    its nested REWINDs, 34 free", and its neighbours #15536-#15545 need 208-213 each.
  - **The compute rings 0-6** each wait (fn 5, >= 0x91b) on their own label in page 0x1004278000. Each label holds 0:
    the gfx stream writes these after the hook, so the compute rings wait on the gfx ring.
- **bw451 caused this stall.** With rv451 on, `find_rewind` returns every REWIND, VALID or not, so bw451 counted every
  nested REWIND as needing a buffer. One continuation's tail carries 131-213 nested REWINDs, more than the 64-buffer
  pool can ever hold free. The build is never done, and the GPU waits at its hook for good.
  - Before bw451 (u43), those tails took "no pool buffer free: runs as copied", which is harmless for a VALID REWIND:
    its tail is resolved.
  - Only a REWIND without VALID at the copy makes a tail unresolved.
- 0 submit waits and 0 no-buffer cases.
- **Verdict:** jm451 + rk451 remove the replay's double writes (3 CPU label writes left, all by rule). The run's stall
  is bw451's own deadlock, not the title's stall. bw451 must count only nested REWINDs without VALID (a VALID tail can
  run as copied). It must also say so when even those exceed what the pool can give.

## u46 (2026-12-07 04:35): bw451 counts unresolved REWINDs only, og451 grows the pool on demand

- **Order (top):** GO for u46 as proposed, plus: when the unresolved nested REWINDs exceed the free pool, allocate more
  pool buffers on demand (the 64 is BC5's number, not the console's) and log the peak. One run on the clean boot.
- **Build:** d/priv451u46 = u45 + `mkog451b.py` (backend, applied last), normal `39245f90`, lean `a076f8f4`. The first
  build stopped on an unused variable (`-Werror`); removed, rebuilt.
  - bw451 (changed, same word): a build counts only nested REWINDs whose VALID is clear; those VALID at the build take a
    buffer only after the unresolved ones, else their tail runs as copied (it was copied after VALID).
  - og451, `BC5_0451_POOL_GROW=1` (fix, needs bw451): a short build or submit grows rc451's pool with
    `AMDGPU_GEM_CREATE_VM_ALWAYS_VALID` buffers (valid in jobs whose BO list predates them; on no BO list); the base
    pool (64, made whole by rp451) unchanged; cap 1024 buffers in all (`kPoolMax`, 64 before; `kPoolBase` 64).
- **Words:** u45's + `BC5_0451_POOL_GROW=1`. Clean boot of 04:24:20, nohole 4, ftrace self-armed (04:24). BOX-LOCK set.
- **Records:** `u46.early.log.zst`, `u46.log.zst`, `ftrace-u46/` (trace.txt zst, checked with cmp; trigger.txt),
  devcoredumps `20261207-043649-devcd2.txt` and `-043659-devcd3.txt`, fault files `faults/*-20261207-0436*-12045-*`.

**Result: a stall at about 77 s** (sm451 stall #1 at 04:36:41). gfx_0.0.0 and five compute rings timed out at 04:36:49
and were reset; at 04:36:59 a second gfx_0.0.0 ring reset **failed**, and bc5-gpu-watch crashed the kernel for a reboot
(SysRq s, c). The box was back at 04:37:30.
- **og451 and bw451:**
  - The pool grew from submits only ("submit #0"): 68 at the first growth, 192 (#32), 320 (#64), **576 (#128, 512 always
    valid) peak**. That is 576 MiB of GTT, and the growth was steady: buffers stay busy until their job's fence.
  - 0 builds put back, 0 "even after growing", 0 submit waits, 0 no-buffer cases at the submit.
  - 131,072+ nested REWINDs VALID at the build ran as copied (no buffer left after the unresolved ones).
- **lb451:** 36 CPU writes of the watched words: 23 filtered off the GPU in an rc451 piece, 4 in a job piece filtered
  off, 7 in no registered piece, **2 in a job piece the GPU runs ("jm451 missed it")**. 1 step back (0x1055c002e0).
- **Stall reading (u34-u37 method):**
  - **gfx:** job #2102 (seq 2014) in flight, #2109 (seq 2015) not begun. CP_IB1_BASE 0x1200_23c0_0aa0 (both dumps):
    pool buffer 572 (always valid), continuation #14602 (nest 0, root piece 2, REWIND 0x1055c00da0, built). Its image
    at +680 is an rc451 hook: WAIT_REG_MEM on 0x1200_2380_0000 (buffer 568's word) == 1, **now 0**. Before it, +648 waits
    0x1055c00200 == 0x3747 and passed.
  - **Buffer 568 is record #15196** (nest 1, parent #14602 piece 2 +8), **REWIND 0x1055c00e20, "not built"**, registered
    1.78 s before the dump. rc451's poller never saw its VALID.
  - **The same guest REWIND 0x1055c00e20 is hooked twice in this one job:** record #14603 (nest 0, the job's piece 4,
    buffer 573) was built 2.5 s before the dump, so its VALID was set then. When #14602's build later reached the same
    REWIND through its chain, it read VALID clear and hooked it again. So the title had set VALID once and cleared it
    again (the command buffer reused) before rc451 read it the second time. Earlier jobs (seq 2009, #13990 and #14256)
    show the same REWIND reached twice too, then both built.
  - **The compute rings 0-6** each wait (fn 5) for 0x7de or 0x7df on their labels in page 0x1004278000 (0x7c0, 0x920,
    0xb20, 0xd20, 0x8e0, 0xba0), all at 0x7dd. 0x7de = 2014: the gfx job seq 2014 writes them after the hook.
  - rc451's lock was not free in 1 s at the dump (rs451, rl451): held by the stall's own long dumps (vd451/vw451 wrote
    ~1 GB of log); bc5-rc451 waited on a futex, bc5-cq0 in `btrfs_inode_lock`. A consequence of the dump, not the cause.
- **Verdict:** bw451's deadlock is gone (no put-backs). The stall now read is rv451's: reading a REWIND's tail late
  lets the title clear and rewrite it in between. One guest REWIND reached through two paths in one job is read twice,
  and the second read finds VALID clear for good. The gfx head waits at that hook, and every compute ring waits on the
  gfx head. The pool's growth to 576 buffers is a second finding: buffers held to the fence pile up while rv451 hooks
  every REWIND.

## u47 (2026-12-07 05:00): who stops rc451's poller (pb451), replays without marks (nm451)

- **Order (top):** check why rc451's poller never saw #15196's VALID (records keyed by address? a second registration
  dropped? polling stopped while an earlier record lives?) and what the title's submitting thread waits on; key records
  by (site, generation); bring the two jm451 misses to zero; one run on the 04:37 boot.
- **Answers from u46's record and the code, before the run:**
  - **The poller does not key records by address.** Each record, a re-visit included, has its own entry in `g_recs`,
    and each poll round reads every not-done record's own REWIND dword (`p->rw + 1`). Nothing drops a second
    registration or skips a site whose earlier record lives; cc451 only logs "registered again". So a (site, generation)
    key changes nothing, and it was not built.
  - **The poller had stopped.** 12 records were not built (the oldest registered 1.80 s before the dump, the newest
    1.36 s), and none got its "has no VALID 100 ms after the copy" line. No record in the whole run got one. At the dump,
    bc5-rc451 slept in `futex_do_wait` with 0 CPU ticks (ws451 sweep). The poller was blocked on a lock, not looking at
    VALID.
  - **The title's render thread (guest-18)** spins in its MWAITX loop (as in t2/u2/w2) on
    [0x1055c00000] >= 0x239a (r15 = 0x1055c00000, r14 = rdi = 0x239a). 0x239a is released to 0x1055c00000 later in seq
    2014's own stream (continuations #14695-#14704, past the hook). A cycle, but one BC5 made: the CP waits at a hook
    that only a blocked poller can open.
  - **The two jm451 misses** were dcb replays WITHOUT marks (0x1055c00200 <- 0x1, 0x2, the first jobs). The replay asks
    rk451/jm451 only when it has marks.
- **Build:** d/priv451u47 = u46 + `mkpb451b.py` (backend) + `mknm451h.py` (host), normal `644deb43`, lean `dfbd4eaa`.
  The first build stopped at a `lock_guard<std::mutex>` on `rc::g_mu` (an alias); the generator now covers it.
  - pb451, `BC5_0451_POLLER_WATCH=1` (catcher): rc451's `g_mu` becomes Mu451, a std::mutex that keeps its holder (tid,
    return address, since when); `g_cv` a `condition_variable_any`. The poller and `build()` set a phase; a watcher logs
    the phase, the poller's state and wchan, and g_mu's holder when the poller stands 300 ms.
  - nm451, `BC5_0451_REPLAY_NO_MARKS=1` (fix): a replay without marks that is not after a failed submission
    (`t_replay_failed` false) also asks `bc5_rk451_done`. After a failed submission nothing changes. lb451 says which
    case a replay without marks is.
- **Words:** u46's + `BC5_0451_POLLER_WATCH=1 BC5_0451_REPLAY_NO_MARKS=1`. Boot 04:37:30 (clean), nohole 4, ftrace
  self-armed, BOX-LOCK set. Records: `u47.log.zst`, `u47.early.log.zst`, devcoredump `20261207-050152-devcd1.txt`.

**Result: the poller stood from about 83 s.** comp_1.1.0 timed out at 05:01:51 and its reset succeeded. The title then
took a guest access violation (a write to 0, in the title's code) and the emulator exited 65 at 05:02:12, about 116 s in.
No box reboot. **This boot has a GPU reset: no further run on it.**
- **pb451:** "rc451's poller has not moved for 300 ms ... 9,312 ms: building: ml451 scan, record #16239; the poller
  S futex_do_wait; g_mu is free". The phase spans `ml451::scan` and the fx451 hook `bc5_fx451_image`; g_mu is free, so
  the poller waits on another lock there.
- **That lock is the backend Device's `impl_->mutex`:** `bc5_fx451_image` (host, `BC5_0451_FA_CONT=1`) calls
  `g_dev->sorted_mappings()`, which takes `impl_->mutex`. `Device::submit_impl` holds that mutex (`std::unique_lock
  lock(impl_->mutex)`) through its rc451 block, and in that block **bw451's submit wait** ("a submit waits 100 ms ...
  1,000 ms ... 21,000 ms for a pool buffer, REWIND without VALID at 0x1055c04b80 +8, piece 153, pool 1024 all busy")
  sleeps with only rc451's g_mu let go. lk451 shows the same: "g_dev_mutex held 100.6 ms by bc5-chainwd, asleep
  (hrtimer_nanosleep)", 6 lines before pb451's first.
- **The cycle:** the submit holds the device mutex and waits for a pool buffer; buffers are freed only at job fences;
  the GPU waits at hooks for builds; the poller's build waits for the device mutex.
- **Why the pool ran out:** og451 grew it to its cap, 1,024 buffers (64 base, 960 always valid, 1 GiB of GTT): "the pool
  grew by 3 of 4 asked ... SHORT". With rv451 every REWIND of a job (about 170 in seq 2014) and its nested ones hold a
  buffer until their job's fence, across every job in flight.
- **nm451:** 0 "jm451 missed it", 0 replays without marks writing a watched word. lb451: 53 CPU writes, 25 filtered off
  the GPU in an rc451 piece, 1 in a job piece filtered off, **27 in no registered piece** (u46: 7). 1 step back.
- **u46 read again:** the same block is the likeliest one there (the poller in a futex, g_mu not in the record), but
  u46 had 0 submit waits, so its holder is not shown; u47's is.
- **Verdict:** #15196 was never a VALID question. rc451's poller is held by the device mutex, which a submit holds
  while bw451 waits for a pool buffer, and rv451's every-REWIND hooks fill the pool to its cap. Two BC5 defects: (1) no
  wait for a pool buffer may hold `impl_->mutex`, and the poller's build must not need it (fx451 reads the mappings
  without the device mutex, or before the build); (2) rv451 hooking every REWIND makes pool demand grow with the jobs in
  flight, which the console does not have.

## u48 (2026-12-07 05:14, boot 05:05:32): ms451 + wu451, the poller off the device mutex

- **Build:** priv451u48 = u47 + `mkms451b.py` (backend, applied last). Normal `904f2a5a`, lean `fcf7a73d`. Host part as
  in u47.
  - ms451, `BC5_0451_MAPS_SNAPSHOT=1` (fix, off in code): every `sorted_mappings()` result is published as a snapshot
    (a shared_ptr under a small lock of its own, held only to copy it). On rc451's poller thread `sorted_mappings()`
    only tries the device mutex; when the mutex is held, it returns the last snapshot.
  - wu451, `BC5_0451_WAIT_UNLOCKED=1` (fix, off in code): bw451's submit wait for a pool buffer also lets the device
    mutex go while it sleeps. The submit keeps its own `impl_->cur` and `impl_->snap_job` across the gap; exp 0436
    does the same around the kernel call.
- **Words:** u47's + `BC5_0451_MAPS_SNAPSHOT=1 BC5_0451_WAIT_UNLOCKED=1` (pb451 on). Boot 05:05:32 was clean. nohole
  was 4 and BOX-LOCK was set. The ftrace ring was armed (bc5-ftrace-ring.service since 05:05:50; the top restarted it at about 05:14). My note
  that it was not armed was wrong. Records: `u48.log.zst`, `u48.early.log.zst` (the first
  12,400 lines), `faults/20261207-051558/`, `gp451-20261207-051531-9789-1.txt`, `wg451-20261207-051553-9789.txt`,
  `quick-wh451-9789.txt`.

**Result: the u47 cycle is gone, and a new stall came at about 72 s.** All 12 BC5 jobs in flight (gfx seq 2077/2078
and one or two acbs on each of compute rings 0-6) stood from about 72 s. BC5's job timeout and sm451's stall #1 came at
about 77.7 s. The title's dcb thread kept flipping. At 105.8 s a submission timed out after 2 s, and fr412 ended the
game with exit 86. The fault address and status were 0 ("a hang without a page fault"). **No kernel ring timeout, no
GPU reset, no devcoredump on this boot.**
- **ms451 worked:** the poller read 56 snapshots while the device mutex was held, and 200 times with the lock.
- **wu451 was not exercised:** there was no wu451 line, and bw451 reports "0 submit waits". The pool peaked at 577
  buffers (og451: 64 base, 513 always valid), under the 1,024 cap.
- **pb451:** no line; the poller never stood 300 ms.
- **The hardware was idle, not hung, at the record:**
  - wg451 at 105.8 s: CP_STAT 0 and CP_BUSY_STAT 0. IB1/IB2 lay outside BC5's VAs. 0 waits standing and 0 rc451
    hooks not met.
  - The quick dump: on every ring (gfx and compute 1.0.0 to 1.3.2), "last signaled" equals "last emitted".
  - wv451 at the stall: "No active waves".
  - With `lockup_timeout=10000`, 33 s of a job on the hardware would have given a kernel timeout, and none came.
  - So BC5's 12 jobs were not standing on the hardware. Two readings remain (unverified):
    - the kernel's scheduler held them behind a dependency that never signals (an XQ fence or syncobj cycle among
      the gfx and acb jobs), or
    - they completed and BC5 missed the completion.
- **The waits BC5 recorded:**
  - The acbs' memory waits are met on the CPU (fn ≥, ref 0x81b to 0x81d, value 0x81d).
  - The gfx jobs' equal-waits on 0x1055c00200 are all behind the counter (value 0x3912; seq 2078's own releases
    wrote it up to 0x3912, 2.0 s before stall #1).
  - gp451 could not read seq 2077/2078's hook waits on og451's always-valid pool buffers (0x12001e1xxxxx, ref 1):
    "no BC5 mapping holds it". The probe's view lacks the grown pool. Whether the GPU stood there is unknown, but
    CP_STAT says it stood nowhere at 105.8 s.
- **One hook record changed under BC5:** #13827's REWIND site (VALID set at registration) now reads 0x06000528, VALID
  clear. The title rewrote that piece after the build; the record was already built.
- **lb451:** 43 CPU writes: 13 filtered off the GPU in an rc451 piece, 1 in a job piece filtered off, 28 in no
  registered piece; 0 jm451 misses, 0 replays without marks.
- **Log volume:** vw451 printed 5.89 million lines (5.9 M of the 5.91 M). Every built continuation's view is printed
  at a stall and again at each timeout. That likely cost the 28 s between the stall and the record, and it must be bounded
  before the next run.
- **Verdict:**
  - The F957-class cycle (a lock held across a GPU-side wait) is broken by ms451. wu451 is untested, because no submit
    waited.
  - The new stall is not a GPU hang. Next, read the kernel scheduler's view of the 12 jobs at a stall: which
    dependency each job has and whether it was emitted. The way to read it is amdgpu's `amdgpu_fence_info` at
    stall #1 (sudoers form) plus BC5's own record of each job's added dependencies.
  - Also needed: vw451 bounded to the hooks standing at the stall, and gp451 reading og451's always-valid buffers
    through the pool's CPU map.

### For later design: pool demand (not now)

rc451 needs a pool because BC5 builds each REWIND's continuation on the CPU. A pool buffer holds a hook, and later a
copied image of the title's tail, until the job's fence. With rv451 hooking every REWIND, demand grows with REWINDs per
job times jobs in flight (u47: the 1,024 cap; u48: 577).

The console's CP needs none of that. It reaches a REWIND, waits on the title's own VALID dword, and goes on in the
title's own memory. A GPU-side REWIND wait would do the same: a WAIT_REG_MEM on the title's VALID dword, then a chain
(INDIRECT_BUFFER) into the title's own memory at the REWIND's tail. It would need no pool, no poller and no build.

What blocks it today:
1. **BC5's address rewrites of copied images.** The filter changes packets (release destinations, DST_SEL, IB
   retargeting into BC5's slots and pool). A chain into the title's own memory would run the title's unrewritten
   words.
2. **Scanning and catchers read the copies.** Label ledgers, rk451/jm451 marks, lb451 and the replay's GPU-done
   answers all key on pieces BC5 copied. Words run in place are invisible to them (ip451 counts them).
3. **The title rewrites pieces after submit** (pi451: 1,883 of 3,282 dwords of an acb root changed; #13827 above). The
   CP running in place sees the new words, as on the console. BC5's copy does not, so any mix of copied and in-place
   pieces needs one rule for which one is right.

A path toward it: make the rewrites unnecessary (the label and IB fixes done by the kernel module or by mapping, not by
editing words), then move the scanners from copies to the GPU's own marks.

### u48, the ftrace ring (read after the first write-up; it corrects the verdict above)

The ring (`~/bc5-data/captures/ftrace-ring/trace.txt`) was dumped at mo451's record (uptime 602.17, 05:15:34) and holds
uptime 544.85 to 599.65. Uptime 599.2 is stall #1 (05:15:31). BC5's context shows as fence context 387 on gfx, with the
seq equal to BC5's kseq, and as 383 to 399 on the compute rings.
- **Every job BC5 called "in flight" at stall #1 completed in the kernel within 0.2 s of that record:**
  - gfx seq 2077 queued at 597.059, ran at 597.317 (behind 2076), **done at 599.379** (2.06 s on the GPU).
  - gfx seq 2078 queued at 597.49, ran at 599.381, done at 599.397.
  - The acbs (compute 383:26 ... 399:6) queued at 597.06 to 597.55 and were done by 599.365 to 599.388.
  - Nothing that BC5 queued in the window stayed unrun or undone. 11 unschedulable lines, all earlier, each resolved.
- **So the hardware did not hang, and the kernel scheduler held nothing.** The trace refutes both readings above:
  "held off the hardware" (no job stayed queued) and "done long before BC5 looked" (they ended 0.2 s after stall #1).
  Yet stall #2 (05:15:38) still listed seq 2077 and 2078 as in flight. At 105.8 s a submission "timed out after 2 s".
  **BC5 did not take in completions the kernel had signalled.** The likely cause is its own stall catchers: from
  stall #1 on, vw451 printed 5.9 M lines, plus gp451/al451/wg451. This is the run-hygiene trap of F921: a
  diagnostic making the symptom. It is unverified, and must be rerun with vw451 bounded or off.
- **What is real:** a slow stretch before it. gfx 2073 to 2077 each ran 0.3 to 2.1 s (595.48 to 599.38). By BC5's job
  ages, seq 2077 entered BC5's record about 3 s before its CS ioctl (593.8 against 597.06). The stall record's time
  is to the second, so this is about ±1 s. Why a job sat in the submit path for seconds is the open question
  (bc5-chainwd submits gfx; lk451 earlier saw it hold the flush lock 171 ms).
- **Next:** rerun u48's words with vw451 bounded to the standing hooks (or off). Log the submit path's time from
  BC5's record to the ioctl per job, and the completion thread's lag behind the kernel's fence.

## u49 (2026-12-07 05:33, boot 05:05:32 after u48, no GPU line before it): jt451 timing, vw451 off

- **Build:** priv451u49 = u48 + `mkjt451b.py` (backend catcher jt451, `BC5_0451_JOB_TIMES=1`: per job, submit
  entered / kernel call / its return / the kernel fence seen by a 1-ms watcher / BC5's finish began / ended; slow and
  timed-out jobs logged; a timed-out job watched 60 s for a late signal; a summary every 10 s; steady_clock, so the
  times are the ftrace ring's). Normal `1f4869f8`, lean `7c196bba`.
- **Words:** u48's minus `BC5_0451_LABEL_WINDOW=1` (vw451 and vd451 off) plus `BC5_0451_JOB_TIMES=1`. gp451, al451 and
  wg451 stay; they write once per stall, to files (about 160 KB). The top re-armed the ftrace ring at 05:33:24
  (it had stopped at u48's trigger). Records: `u49.log.zst` (27,458 lines; u48 had 5.9 M), `u49.ftrace.txt.zst`
  (the ring's dump at wg451's record, uptime 1767.82), devcoredump `20261207-053501-devcd1.txt`. u48's ring dump is
  kept as `u48.ftrace.txt.zst`.

**Result: a GPU VM fault at uptime 1759.22, about 66 s in, then a failed compute ring reset; gpu-watch rebooted the
box (up again 05:35:31).**
- **The fault:** "[gfxhub] page fault ... thread bc5-ring ... page 0x00001001dc69e000 from client 0x1b (UTCL2),
  TCP, PERMISSION_FAULTS 0x5, RW 1". This is a shader write. vf451: no GPU mapping and no host mapping holds the page
  (the next GPU mapping below ends at 0xfc00000000). The address is 256 times 0x1001dc69e0, a guest direct-memory
  address: perhaps a base kept in 256-byte units used as a byte address (unverified).
- **Then:** at 05:35:01 comp_1.2.0 timed out (its reset succeeded) and comp_1.3.1 timed out (signaled 9, emitted 10;
  its reset failed). gpu-watch crashed the kernel for the full reset.
- **ftrace around the fault:**
  - The jobs that ran then were acbs queued at 1759.003 to 1759.192 on comp 1.0.1, 1.1.0, 1.1.1, 1.2.0, 1.2.1, 1.3.0
    and 1.3.1, and gfx 2012 (run 1759.066) and 2013.
  - None of them ended except comp_1.1.0 seq 32 (done 1759.585), so that one is not the faulting job.
  - The kernel's first timeout and the failed reset are comp_1.3.1's job (queued 1759.184), the likeliest
    faulting job (unverified).
- **jt451, where the time went** (normal build, before the fault):
  - prep (submit entered to the kernel call, under the device mutex): usually under 1 ms; gfx jobs 2009 to 2013 took
    28 to 72 ms just before the fault.
  - the kernel call: 0.3 to 2 ms.
  - GPU (call's return to fence): usually under 3 ms; at most 114 ms (the first window) and 239 ms (the last).
  - finish began after the return: usually under 2 ms; up to 115 ms early, and 518.7 ms for ring 1 seq 31. The
    completion thread waits for jobs in order, so a compute job's finish starts behind earlier jobs.
  - completion lag (fence to finish): up to 39 ms in one window, then 65 and 73 ms for gfx 2010 and 2011 just
    before the fault.
  - BC5 timed out gfx 2012 and ring 1 seq 31. They were real hangs this time: neither signalled before the reboot,
    so jt451's 60-s late watch never ended.
  - So in u49 there was no seconds-long gfx job and no record-to-submit gap. The 0.3 to 2.1 s gfx jobs of u48 did not
    come back before the fault; u48's "3 s record to submit" was my clock error (see u48's ftrace section: pl439
    stamps a job after the kernel call).
- **u49L (lean, fixes only) was not run:** this boot had a GPU line, and the order allowed u49L only on a boot
  without one. Its words are ready (`u49L.words`, 27 words: the route and the fix switches).
- **Verdict:** a new failure class for this title: a compute shader writes to an unmapped address, about 66 s in, on
  the u48 build plus a catcher. Next, find which acb wrote 0x1001dc69e000:
  - the devcoredump's compute queue state;
  - the acbs of 1759.0 to 1759.2 in BC5's record, for a descriptor or address field holding 0x1001dc69e0 or
    0x1001dc69e000.

## u49L (2026-12-07 05:38, clean boot 05:35:31): lean, fix switches only, logging off

- **Build and words:** priv451u49 lean (`7c196bba`), `u49L.words`: the route and 26 fix switches (rc451 with rv451,
  rk451, jm451, bw451, og451, nm451, ms451, wu451; the AMM/APR fixes; fx451/fx452; fo451/fw451; ui451; gr451; eb451),
  no catcher. MangoHud on, BC5 logging off (no emulator log; screenshots at 30 s and 60 s, sent to the maintainer,
  not in git).
- **Result: failed at 76 s, box down.**
  - At 60 s the title still showed its loading screen (MangoHud 30.0 fps).
  - fr412 at 75.985 s: "a submission timed out after 2 s", no fault address.
  - 05:39:54: comp_1.2.0 (signaled 30, emitted 32) and comp_1.1.0 timed out; both resets succeeded.
  - 05:39:55: a gfxhub fault with vmid 0 (the kernel's own, during the resets).
  - 05:40:05: "Ring gfx_0.0.0 reset failed". gpu-watch rebooted the box (up 05:40:35).
  - Record `faults/20261207-053946/` (no journal: logging off). The devcoredump was not saved before the crash.
- **Verdict:** the lean build with every fix does not play. It fails at the same point as the normal builds (job
  timeouts at 66-78 s, still in the loading screen), so it is not a catcher artefact.

### u49's fault, offline (the top's order: 256-byte units)

- **HANDOFF:** no F-row names a byte address and a 256-byte-unit field swapped. The nearest are F249 and F908 (the
  flat aperture: the console's 0x7000'… private and 0x8000'… shared bases in a BVH stack push). They differ: that is
  a silent MEM_VIOL halt with no gfxhub line, while u49 has a VM fault with a 48-bit address.
- **BC5's own VA layout does not hold the address:**
  - scratch slots from 0x1000'0000'0000 (kScratchVa), at most a few hundred MiB;
  - exp 0439's census arena at 0x1100'0000'0000;
  - rc451's pool at 0x1200'0000'0000.
  - 0x1001dc69e000 is 7.6 GiB past kScratchVa, so not a BC5 buffer. It equals 256 × 0x1001dc69e0, a guest
    direct-memory address.
- **The devcoredump** (`20261207-053501-devcd1.txt`): the queue mec 0 pipe 0 queue 1 (vmid 5, this process) stood in
  an IB at 0x106a'0000'0000 (rptr 0x411). That is also 256 × a guest address (0x106a000000) and also outside every
  BC5 range. Whether that register holds bytes or 256-byte units there is not checked (TODO(verify)).
- **The strongest lead, in lw451** (late writes to the hung job's pieces, at BC5's timeout of gfx seq 2012):
  - 9,071 of 13,921 dwords of seq 2012's pieces changed after BC5 read them, about 2.09 s after.
  - Of the 2,876 changed dwords lw451 printed:
    - 795 are exactly the old value >> 8, and 763 are the old value rounded up to 256 and >> 8;
    - 679 are now 0; the rest are other values.
  - Example, a DMA_DATA at 0x104b86040c: header 0xc0055000 -> 0x0c005500; source low 0x4b87e3e0 -> 0x004b87e4;
    destination low 0xdc69ea80 -> 0x00dc69ea; 0x80000000 -> 0x00800000.
  - A header turned into 0x0c005500 is no PM4 packet. So the title's command memory was not reused for new commands:
    something rewrote it in place, word by word, as byte values converted to 256-byte units.
  - That is what a shader converting an array of byte addresses to 256-byte units would leave, if its buffer
    descriptor pointed at the command buffer instead of its array. The same wrong base would explain writes landing
    off any mapping (the TCP write fault).
  - Unverified. Neither the title nor BC5 is named yet. The candidates for the wrong base:
    - a descriptor BC5 rewrote: ud434's imported user-data targets, the census arena, fx451/fx452's program rewrite;
    - the title's own V# whose base field BC5 read in the wrong units.
- **Next:** at the first lw451 hit of a run, read who writes these words:
  - the producer of each changed range from wl451's ledger and the acbs queued just before it;
  - the descriptors (V# base, field in 256 units or not) of the dispatches in the acbs on comp 1.0.1 / 1.3.1 queued
    at 1759.0-1759.2.
  - A GPU write watch on one page of the title's command memory (a read-only mapping of that page in a test run, so
    the writer faults and names itself) would settle it at once.

## u50 (2026-12-07 05:54, clean boot 05:40:35): the read-only trap and the alias census

- **Build:** priv451u50 = u49 + `mkro451b.py` (backend catcher, `BC5_0451_RO_TRAP=1`, normal build). Normal
  `bc6c6090`, lean `de956d8b`.
  - ro451: from 55 s after the first submit, every page of every gfx job's pieces (pi451's list) is re-mapped
    read-only on the GPU in place (AMDGPU_VA_OP_REPLACE of that page of its own BO, READABLE | EXECUTABLE). Pages the
    job's own packets write (RELEASE_MEM, WRITE_DATA, DMA_DATA, COPY_DATA, EVENT_WRITE_EOP, ATOMIC_MEM destinations)
    are left alone. At most 512 pages.
  - ra451: each new command page's backing (memfd inode, file offset) is checked against every shared GPU mapping (the
    end of every AMM Map, MapDirect, MultiMap and Remap path). Any other GPU VA on the same file page is printed as an
    ALIAS.
- **Words:** u49's + `BC5_0451_RO_TRAP=1`. Records: `u50.log.zst`, `u50.early.log.zst`, devcoredump
  `20261207-055540-devcd2.txt`, ftrace `dump-20261207-055529`, fault record `faults/20261207-055531`.

**Result: no GPU write hit a trapped page, no alias, and the u49 pattern did not come back; the run ended at a gfx
hang about 85 s in.**
- **ro451:** 445 pages trapped (gfx seq 1592 to 2147, 2 to 41 pages a job). Every REPLACE succeeded (0 failed). No
  page had to stay writable for its own job, and no page lay outside a shared mapping.
- **No GPU VM fault** in the whole run, so no GPU client wrote into any trapped command page after its trap.
- **ra451:** 0 ALIAS lines. Every command page's file page is covered by exactly its own mapping. No AMM path
  (uniform16 sizes included) mapped the title's command memory a second time.
- **lw451** at BC5's timeout of gfx seq 2146: 646 changed dwords in all; only 28 are the old value >> 8 and 2 rounded
  up (u49: 1,558 of 2,876). Seq 2146's root changed in 8 dwords and its label-page piece in 4: the ordinary CPU-side
  REWIND/VALID traffic. **The in-place 256-byte-unit rewrite of u49 did not recur.**
- **The end:**
  - BC5 timed out gfx seq 2146 and ring 3 seq 8 (jt451). At 894.64 the kernel timed out gfx_0.0.0 (signaled 18927,
    emitted 18929), and its ring reset succeeded.
  - jt451: ring 3 seq 8's fence signalled 10.3 s after its call, at the gfx reset, so that acb was waiting on the
    gfx job.
  - fr412 ended the game with exit 86 at 88.8 s. gpu-watch disarmed; no reboot.
  - The ten seconds before had nothing slow: max prep 24.6 ms, GPU 40.4 ms, completion lag 4.0 ms.
- **Verdict:**
  - The trap and the census rule out, for the command pages of every gfx job from 55 s to the hang, both a GPU writer
    through the title's own VA and a second BC5 mapping of the same memory.
  - u49's rewrite left no trace here. Either it is rare, or it is not a GPU write at all: a CPU-side writer (the title
    or BC5's host code) is not caught by a GPU read-only page. Its next form is the same trap on the CPU side:
    mprotect read-only of the same pages in a test run, so a CPU writer takes a SIGSEGV whose handler logs the
    thread and the code address, then restores the page.
  - The run's own end is a GPU-side gfx hang that the kernel's reset cleared: the hang class of F956.

## u51 (2026-12-07 06:07, clean boot 05:58): the CPU-side trap (mw451)

- **Build:** priv451u51 = u50 + `mkmw451b.py` (backend, applied last). Normal `be234f6b`, lean `2ea42520`. Host part
  as in u50.
  - mw451, `BC5_0451_CPU_TRAP=1` (catcher, normal build, off unless "1"): from 55 s after the first gfx submit
    (`BC5_0451_CPU_TRAP_AFTER`), each gfx job's piece pages in the title's GPU-writable shared mappings are made
    read-only on the CPU (mprotect PROT_READ) at the submit, right after BC5's read. A SIGSEGV handler, installed at
    the first arming and chaining to the emulator's own, takes the first CPU write to each armed page. It records the
    thread, the RIP and the word before the write, makes the page read-write again and returns, so the write goes
    through. A printer thread names the thread (`/proc/self/task/<tid>/comm`) and the RIP's mapping, and reads the new
    word to flag u49's pattern (new = old >> 8, or rounded up first). Pages are armed again by the next job holding
    them.
- **Words:** u49's + `BC5_0451_CPU_TRAP=1` (ro451 off). nohole 4, the ftrace ring armed, BOX-LOCK set. Records:
  `u51.log.zst`, devcoredumps `20261207-060919-devcd2.txt` and `-060929-devcd3.txt`, ftrace `dump-20261207-060914`,
  kernel lines `faults/20261207-060929-u51/kernel.txt` (by hand, from the previous boot's journal).

**Result: every first write to an armed command page came from the title's own threads; nothing of BC5 wrote one.
The run ended the F956 way and took the box down.**
- **mw451:** 1,543 pages armed (all by 688.5 s, then the stall), 1,109 first writes caught, 0 retries,
  0 events lost.
  - Writers: the title's own guest threads only (guest-18, the busiest, then guest-22 to guest-25), at a handful of
    sites in the title's code, plus a few through libc's memcpy called from the same threads (5 of the 310 printed
    events). The 16 commonest (thread, site) pairs in the 10-s summaries are all guest threads. No `bc5-*` thread, no
    host library other than libc, no kernel-side write.
  - Timing: the first event came at 663.987 s, as the arming began, and new pages followed at about 33-ms steps
    (one 128-KiB command region a frame). A page is armed again by every job that holds it, so each event is the
    title's first write after a submit that held the page. mw451 keeps no arm time per page, so how long after the
    submit is not measured; the frame-rate rhythm says soon after (unverified: in flight or not).
  - What it writes: 144 of the 310 printed first writes store the same value again (INDIRECT_BUFFER and DMA_DATA
    headers rewritten in place). Others fill the next words: a chain target's low dword (the old placeholder becomes
    the next piece's address), and packet bodies past the submitted end. This is the console's way of building a
    command stream that the CP follows live, guarded by REWIND.
  - **u49's pattern is not there.** 13 events were flagged, all small values (0x10 -> 0x0, 0x10 -> 0x1, 0x3 -> 0x0):
    the flag's own false positives on small numbers. No word of the u49 form (an address turned into 256-byte units)
    was written by the CPU.
- **The end:** at 06:09:19 the kernel timed out comp_1.3.0 and comp_1.2.0 (signaled 25, emitted 26 each; both resets
  succeeded), then the known CPG fault at 0xfe0011000 (vmid 0). At 06:09:29 gfx_0.0.0 timed out (signaled 18342,
  emitted 18345), its ring reset failed and gpu-watch crashed the kernel for a reboot. Before it, jt451 logged BC5's
  2-s timeouts on gfx seq 2050 and ring 1 seq 16, and sm451's stall #1. The last fps lines (82-84 s) show 2 to 6
  flips a second.
- **Verdict:**
  - With u50 (no GPU writer, no alias), the title's command memory has one writer, the title, and it writes the way
    a console title does: it keeps appending to and patching pieces whose earlier parts are already submitted
    (chain targets filled in, headers rewritten).
  - u49's 256-byte-unit words are not a CPU rewrite of command memory. Of what is left, the likeliest reading is that
    lw451 compared u49's job against memory the title had already reused for later commands (by then the job had
    stood 2 s), so the "old >> 8" matches were coincidences of the new content (unverified; not seen again in u50 or
    u51).
  - The trap answers u50's open question and nothing more. The stop at 70-95 s stays F956's GPU hang.

## In-place execution: feasibility note (offline, the top's order of 2026-12-07)

The question: keep patching the copy-early REWIND machinery, or run the title's command memory in place as the
console's CP does. Sources are cited by path at fixed commits: Linux `292ac9b693fa` (upstream master read on
2026-12-07), Mesa `0866ae7085c1` (the box's sparse clone, `~/src/mesa`), PAL `c5e800072a32` (GPUOpen-Drivers/pal,
branch dev).

### (a) Does the BC-250's CP implement PACKET3_REWIND natively?

What the sources say:
- **The opcode exists on these generations.** Linux defines `PACKET3_REWIND 0x59` in
  `drivers/gpu/drm/amd/amdgpu/nvd.h:502` (gfx10, the header gfx1013 uses), `soc15d.h:416` (gfx9) and `vid.h:335`
  (gfx8). Mesa's `src/amd/common/sid.h:205` says `PKT3_REWIND 0x59 /* GFX8+ [any ring] or GFX7 [compute ring
  only] */`.
- **Both front ends have a layout.** PAL's `src/core/hw/gfxip/gfx9/chip/gfx9_plus_merged_pm4_it_opcodes.h:91` lists
  `IT_REWIND = 0x59` with no generation suffix, so for every chip that header covers, GFX9 to GFX10.3 (GFX101 is
  named in the same file). There are two layouts:
  - the gfx ring's fetcher: `gfx9_plus_merged_f32_pfp_pm4_packets.h:3324`, `PM4_PFP_REWIND`, 2 dwords, `valid`
    bit 31;
  - the compute engine: `gfx9_plus_merged_f32_mec_pm4_packets.h:2077`, `PM4_MEC_REWIND`, 2 dwords,
    `offload_enable` bit 24 and `valid` bit 31.
  There is no ME layout, so on the gfx ring it is the PFP's packet, the unit that fetches the IB.
- **The kernel passes it through.** amdgpu does not parse gfx or compute IBs: `amdgpu_cs.c:1056` patches or parses
  an IB only on a ring with `parse_cs` or `patch_cs_in_place`, which only the old UVD and VCE rings set. A 0x59 in a
  user IB reaches the CP unchanged. amdgpu registers no interrupt for it (no REWIND in `gfx_v10_0.c`). So if the
  firmware implements it, the CP waits on its own by reading memory, not through an interrupt.
- **The console's semantics, as the emulators implement them:** the CP stops at the packet until bit 31 of its
  dword 1 (VALID) is set, then fetches the words after it fresh. AnyPS5 `Execution/include/Pm4.hpp:162-163` (bits 31
  and 24), shadPS4 `liverpool.cpp:815-824` (waits for VALID); both are cited in
  `experiments/0401-mesa-preamble-switches/gpu0405-notes.md:99-100`.

**What is not known (TODO(verify), needs a box test):**
1. Whether gfx1013's PFP and MEC firmware on this kernel act on 0x59 or treat it as an unknown opcode.
2. Whether they poll VALID until it is set, or read it once and go on.
3. Whether the words after the REWIND are fetched again after VALID is set. This is the point of the packet: the
   console title writes those words after the submit.
4. What MEC's `offload_enable` does.

No source I found states any of these, and neither Mesa nor the kernel emits the packet. PAL's command builders
were not searched. Today BC5 never sends it: REWIND has no row in `pm4-policy.tsv`, so the default rule NOPs it (u24
report above).

**The test that settles it** (a few seconds, `--submit`, one IB per ring; it needs a GO):
1. WRITE_DATA A=1; REWIND with VALID clear; then WRITE_DATA B=1.
2. The CPU sets VALID 200 ms after the submit and reads B's timing.
3. A second case rewrites the WRITE_DATA after the REWIND (B=2) before setting VALID, to test the fresh fetch.
4. The same on a compute ring.

A hang there is cleared by the ring reset, as in the runs here.

### (b) Why ip448 ran 0 pieces in place, and what running every piece in place needs

**Why 0.** ip448 runs a piece in place only if the filter left it unchanged. In this title every piece is changed.
pk451's reason counts (u23b, at 4,096 jobs: 15,209 pieces) name the first edit of each changed piece:
- SET_UCONFIG_REG (0x79) in 11,188 pieces. The filter drops registers 0xc342-0xc343, and also every register
  WRITE_DATA (0xc343 carries the title's ASCII pass names, F908).
- REWIND (0x59) in 4,021 pieces (NOP-ed).

Behind those first edits come the field rewrites of RELEASE_MEM and EVENT_WRITE_EOP: the event, DST_SEL (rl448,
F949), INT_SEL (uc439), and the DISPATCH initiator's ordered-append bit (pk451's list). Chains are re-pointed into
BC5's copies too, but only because the pieces are copied.

**What in-place execution needs:**
- **GPU VA == guest VA for command memory.** This already holds. Every shared mapping puts the title's memory at its
  own guest address (u50's REPLACE used the guest page as the GPU VA; ip448's precondition is that the whole range is
  GPU-mapped). Chains in the title's words then point at valid GPU VAs, and nothing needs re-pointing. The submitted
  root stays BC5's own buffer with its CS prefix, which chains into the title's memory.
- **Packets the filter changes today, and how each could stay unchanged:**

| Packet | Today | Without a copy |
|---|---|---|
| REWIND | NOP | Passed to the CP, if (a)'s test shows it native. If not, in-place execution is not possible for a REWIND piece, and the copy machinery stays |
| SET_UCONFIG_REG 0xc342/0xc343, register WRITE_DATA to 0xc343 | dropped | Passed. RADV writes SQ_THREAD_TRACE_USERDATA_2 (R_030D08 = uconfig 0xc342) from user command buffers on GFX10, with the perfctr bit (`src/amd/vulkan/tools/radv_sqtt.c:116-121`). TODO(verify) that the title's writes without that bit are harmless when no trace runs (RADV's comment: without it "the CP might not always pass the write on correctly") |
| RELEASE_MEM / EOP INT_SEL (uc439) | cleared | Probably passed: amdgpu's EOP handler only processes fences. TODO(verify) why uc439 clears it |
| RELEASE_MEM DST_SEL (rl448, F949) | TC_L2 -> memory | The reason is that the CPU must see the label writes. A mapping property can meet it instead: the label pages mapped uncached or snooped (the BO's MTYPE), so a TC_L2 write is coherent. TODO(verify) on this chip |
| RELEASE_MEM event (cs_done to bottom of pipe), the DISPATCH ordered-append bit | rewritten | The reason for each must be read first (pk451's list gives the rewrite, not the reason). Fallback: pk451's write-back into the title's words. That is not the console's form, and u51 shows the title writes those pages within milliseconds of a submit, so a CPU write-back races the title |
| Everything else the default rule NOPs | NOP | Unknown for this title: pk451 counted only the first edit of each piece. Needs a census of every op the filter changes (a catcher-only build, no box risk beyond a run) |

- **Shader programs (fp439, fx451, fx452).** They rewrite program bytes, not command words. But they must find each
  program before the CP runs it, and today they walk BC5's copies at the submit and at a continuation's build. A tail
  written after the submit would never be walked. The cleaner fix is the apertures:
  - amdgpu sets SH_MEM_BASES on the gfx VMIDs from `gmc.private_aperture_start` and `gmc.shared_aperture_start`
    (`gfx_v10_0.c:5376-5380`), which are 0x1000... and 0x2000... (`gmc_v10_0.c:624-629`). The rewrite's own
    constants say the console's are 0x7000... (private) and 0x8000... (shared): `0x70000000 -> 0x10000000`, and
    `s_brev 1 -> 4`.
  - The ten-ring module could set those two 16-bit bases to the console's values. The title's literals would then
    work unchanged, with no program rewrite.
  - This is a module change, so it is the top's call. TODO(verify) that nothing else uses those ranges and that
    SH_MEM_BASES takes them.
- **Late writes are then the console's behaviour, not a hazard.** The CP reads each word when it reaches it, and the
  title guards late words with REWIND as on the PS5. That is exactly what u51 shows the title doing.

### (c) What would go away

| Part | Why it exists | In place |
|---|---|---|
| rc451 (continuations), rv451 (hook every REWIND), og451 (pool growth), bw451 (pool wait), rp451 (pool made whole), pb451 (poller watch), ms451 and wu451 (the poller's lock fixes) | BC5 builds each REWIND's tail on the CPU | gone: the CP waits on VALID and reads the tail itself |
| fx451, fx452 (program rewrite in late tails) | programs bound in tails BC5 copied late | gone; fp439 too if the apertures are set in the module |
| pi451, pe451, pk451, lw451, ip451, rs451, cx451, gp451's view of the pool | detecting stale copies, or reading BC5's images instead of the title's | gone, or read the title's memory directly |
| The soft CP replay's marks (rk451, jm451, nm451) | the host replay must skip packets the GPU ran from copies and continuations | they stay, as long as the soft CP replays buffers for the packets the GPU path drops, but they mark title ranges instead of BC5 images. If nothing in a piece needs the replay, the piece needs no marks |
| The filter's copy of each piece, scratch space, IB re-pointing | the filter's edits | only the root's prefix remains, if the table in (b) empties |

### Recommendation

Decide on (a)'s one test before writing anything else:
- **REWIND native, with a fresh fetch after VALID:** switch to in place. First pass REWIND, the 0xc342/0xc343 markers
  and INT_SEL behind a switch with every piece in place; then the DST_SEL mapping and the apertures. About ten tags of
  the copy machinery then leave.
- **Not native, or no fresh fetch:** the copy machinery is the only way. Then the next fix is in it, not around it:
  the hang at 70-95 s is still a GPU-side stop, and that is where the work goes.

## rw451 (2026-12-07 06:16-06:23): the native-REWIND test, and the in-place plan

The top's GO after the feasibility note. A standalone tool, `rewind-test/` (`rw451.c`, `build.sh`, `run.sh`, its own
README with the full table and `raw/` outputs), runs on one ring with one buffer, outside the emulator.

**Result: the BC-250's CP runs REWIND natively, with the console's semantics, on both the gfx ring and a compute
ring, provided the command memory is mapped MTYPE_UC or MTYPE_CC on the GPU.**
- **With UC or CC:**
  - At a REWIND whose VALID is clear, the CP stops (the WRITE_DATA before it has landed, the one after has not, the
    fence is open).
  - After the CPU sets VALID it goes on within the 0.1-ms poll step, and it fetches the following words fresh.
    `hold`: a value changed after the submit ran as changed (B=2). `late`: a WRITE_DATA written after the submit
    over a NOP placeholder ran (B=3).
  - Both rings, both MTYPEs, and again in `run.sh`'s full pass (run h).
- **With the default mapping (MTYPE_NC, `gmc_v10_0_get_vm_pte`):** the CP never sees VALID. It re-reads a stale GL2
  line (exp 0016's IB-fetch staleness), and even the WRITE_DATA before the REWIND stayed in GL2 (A=0).
  - Compute: the kernel's ring timeout at 10 s, reset succeeded.
  - gfx: the ring reset failed and gpu-watch rebooted the box (06:16:27, run a). That is why `run.sh` never runs
    NC on gfx.
- **VALID never set (UC, compute):** the fence wait ended with ETIME at 10.26 s, the kernel's lockup_timeout. The
  ring reset succeeded, and the context reports RESET and GUILTY. No VM fault in any run.
- **For the in-place plan:** BC5 maps the title's memory with the default MTYPE today. The switches
  `BC5_0439_MTYPE=1` (every guest mapping CC) and `BC5_0439_LABEL_UC` (exp 0439) already exist in `direct.cpp`.

### The in-place switch plan: build u52

One fix switch, **ix451, `BC5_0451_INPLACE=1`** (off in code), plus a census catcher in the same build.

**1. Mapping.** With ix451 every guest mapping is made MTYPE_CC, through `uc439_flags`, the path `BC5_0439_MTYPE=1`
takes. Reason: rw451 shows NC hides VALID from the CP. CC rather than UC because both passed and CC keeps GL2
caching for the title's other data. Its shader cost is unmeasured, so a lean fps check follows, per the lean-only
perf rule.

**2. Which pieces run in place.** ip448's rule decides per piece, as now: unchanged by the filter, whole range
GPU-mapped, every piece it calls also in place. ix451 widens "unchanged": the packet kinds below no longer count as
an edit, and they reach the CP as the title wrote them. Any other edit keeps the piece on today's copy path, rc451
and its REWIND handling included, so a job can mix both kinds of piece.

| Packet kind | Today | With ix451 in an in-place piece | Reason |
|---|---|---|---|
| REWIND (0x59) | NOP (no row in `pm4-policy.tsv`), tail built by rc451 | passed | native, rw451 |
| SET_UCONFIG_REG 0xc342/0xc343, register WRITE_DATA to 0xc343 | dropped | passed | SQ_THREAD_TRACE_USERDATA_2/3, the title's debug markers (F908). RADV writes the same register from user command buffers on GFX10 (`radv_sqtt.c:116-121`). TODO(verify) that a write without RADV's perfctr bit is harmless; the census counts them, and a fault after them names them |
| RELEASE_MEM / EVENT_WRITE_EOP INT_SEL | cleared (`policy.hpp:92`: "the host fires the events") | passed | the host still fires the events. An extra EOP interrupt only makes amdgpu process its fences. TODO(verify) that it is harmless at the title's rate |
| RELEASE_MEM DST_SEL TC_L2 | rewritten to memory (uc439, default since rm448) | passed | the rewrite exists so the CPU sees label writes (F949). With the pages mapped CC, a TC_L2 write is meant to be coherent. TODO(verify) with the label ledger in the same run |
| Every other edit: CS_DONE to BOTTOM_OF_PIPE on the gfx ring (exp 0016 run 40: never completes there), CONTEXT_CONTROL, ACQUIRE_MEM GCR_CNTL, DMA_DATA and WRITE_DATA GDS forms, the MEC indirect dispatch, CLEAR_STATE's cmd, pipeline-statistics samples, dropped opcodes, register-level Rewrite verdicts | as today | the piece stays copied | each is a real BC-250 difference or not yet reviewed. The census (3) says which of them this title uses in pieces at all |

**3. Census catcher cz451, `BC5_0451_INPLACE_CENSUS=1`** (normal build). For each piece the filter sees (job pieces
and rc451's continuation tails) it records:
- every edit by class (opcode and rewrite kind);
- whether the piece would run in place under ix451, and if not, its first blocking class;
- the programs bound in REWIND tails (what fx451 rewrites late).

Summaries every 10 s and at the stall. This is the list that says how far in-place execution reaches in this title.

**4. Programs in late tails.** A tail the CP fetches after VALID is never walked by fp439. In an in-place piece a
program bound there would run with the console's flat-aperture literal (F249/F908: FATAL_HALT). Interim: ix451
keeps a piece copied when its REWIND tail binds a program the census has seen needing the rewrite. The clean answer
is the module change below.

**5. Retired.** In pieces that run in place, ix451 makes these unnecessary: rc451, rv451, og451, bw451, rp451, pb451,
ms451 and wu451 (they exist only for rc451's poller and pool), fx451 and fx452, and the stale-copy catchers (pi451,
pe451, pk451, lw451, ip451, rs451). They stay in the build for copied pieces. They leave the code only when the
census shows no copied piece left in this title and in the three others.

**Order:** u52 = census plus ix451 in one normal build (fixes first, then test). One run with ix451 on, against the
same build with it off as the control when needed. Then the lean fps check of CC.

**For the top, separately: the SH_MEM_BASES module change.**
- amdgpu sets SH_MEM_BASES on the gfx VMIDs from the private and shared aperture starts (`gfx_v10_0.c:5376-5380`):
  0x1000… and 0x2000… (`gmc_v10_0.c:624-629`).
- The flat-aperture rewrite's constants say the console's apertures are 0x7000… (private) and 0x8000… (shared).
- If the ten-ring module programs those two 16-bit bases to 0x7000 and 0x8000, the title's programs work unchanged:
  no fp439, fx451 or fx452, and nothing left to walk in late tails. In-place execution then needs no exception for
  programs.
- It is a kernel-module change: your call, with its own boot test. TODO(verify): that nothing else in the VM layout
  uses those ranges, and that the bases take those values.

## u52 (2026-12-07 06:37, clean boot 06:35:55): ix451 (in place) and the census cz451

- **Build:** priv451u52 = u51's backend scripts + `mkix451b.py` (applied after `mkmw451b.py`). Normal `ab4498da`,
  lean `11543829`.
- **Words:** u49's + `BC5_0451_INPLACE=1 BC5_0451_INPLACE_CENSUS=1` (mw451 off).
- **Before the run:** nohole 4, num_kcq 11, the ftrace ring armed, no emulator, 81 GB free, no GPU line on the boot
  (the top's reboot after rw451's compute-ring timeouts). BOX-LOCK set.
- **Records:** `u52.log.zst`, devcoredump `20261207-063914-devcd1.txt`, ftrace `dump-20261207-063907`, stall records
  `faults/stall-20261207-063913-5125/`, `gp451-20261207-063913-5125-2.txt`.

**Result: ix451 ran no piece in place, and the run ended the F956 way at the usual time, taking the box down.**
- **The census (cz451) at 187 s of the log, the last summary before the stall:**
  - 7,873 pieces were seen, in 2,014 jobs. **0 eligible**: 4,216 were kept on the copy path by an edit, and 3,657 by
    reach (they call a piece kept by an edit). 0 unmapped, 0 kept by the state stack or a block. Run in place 0,
    mismatches with the real filter 0, demoted 0.
  - Passed classes (they no longer block): SET_UCONFIG 0xc342/0xc343 markers 33,601; RELEASE_MEM/EOP INT_SEL or
    DST_SEL 29,757; REWIND 5,782.
  - **Blocking classes:** one dropped trio in every job, the whole packet NOP-ed in each case:
    - WRITE_DATA, header 0xc0043704: 2,015 dropped, the first block of 2,015 pieces;
    - RELEASE_MEM, header 0xc0064900: 2,015 dropped;
    - WAIT_REG_MEM64 (0x93), header 0xc0079300: 2,013 dropped, the first block of 2,013 pieces.
    - Then DMA_DATA (0x50) with dword 2 rewritten: 952 edits, the first block of 188 pieces (the GDS or
      DMA-source rewrite).
- **The end:**
  - The fps lines stop at 73.5 s (31 flips a second just before).
  - gp451's stall #1 came at 06:39:05 with 9 jobs in flight. sm451: gfx last job #2099 (seq 2037) with 2 jobs in
    flight; rings 0 and 1 each 1 job in flight.
  - Stall #2: job #2107 on ring 6 stands on a memory wait whose reference is 2 above the value that the CPU, GPU L2
    and GPU memory all hold. This is F956's form.
  - At 06:39:13 the kernel timed out comp_1.2.0, comp_1.3.1, comp_1.2.1, comp_1.1.1 and comp_1.0.1 (all resets
    succeeded), then gfx_0.0.0 (signaled 17420, emitted 17422). The gfx ring reset failed, and gpu-watch crashed
    the kernel for a reboot (up again 06:39:44).
  - No CPG fault this time, and no VM fault.
- **Verdict:**
  - In-place execution does not reach this title through the four classes ix451 passes. Every job holds the same
    trio that the filter drops: a WRITE_DATA, a RELEASE_MEM and a WAIT_REG_MEM64. The wait is most likely
    `self_waits_only` (policy.cpp, a memory wait whose writer is not in the same IB is dropped and left to the host).
    The other two are not yet named. The census prints the header only, so which rule dropped them is a reading,
    not a record.
  - The rest of the jobs' pieces are blocked by reach behind those. Until the trio can pass, ix451 changes only the
    mapping (MTYPE_CC), and the run ends as u49-u51 did. So u52 says nothing yet about REWIND in place.
  - MTYPE_CC on every guest mapping did not move the stop (stall at about 77 s of title time; u51 at 82-84 s).
  - Next (the top's choice):
    - (a) cz451 v2: print each blocking packet's body and the filter rule that dropped it (the FilterStats counter
      that moved), so the trio is named from a record;
    - (b) then decide per packet whether it can pass in place (the wait kept on the GPU as with xq448's
      kept-wait lists; the WRITE_DATA and RELEASE_MEM by their destination).

## Module patch 0011: SH_MEM_BASES (written 2026-12-07, not built; the top's order)

`backend/kernel-patches/0011-amdgpu-bc5-sh-mem-bases.patch`, on top of 0010. `series` is not edited: the top adds the
line when it builds. The patch:
- adds the module parameter `bc5_sh_mem_bases` (uint, 0444). Default 0 keeps amdgpu's values, so the module behaves
  as today unless it is set;
- if it is set, `gfx_v10_0_constants_init` writes that value to SH_MEM_BASES instead of amdgpu's
  (PRIVATE_BASE in bits 15:0, SHARED_BASE in 31:16). For the console's apertures the value is **`0x80007000`**;
- does not change `gmc.*_aperture_*`.

It was dry-applied with `patch -p1` on the tag's files after the series' own hunks (OGC v7.3.5-ogc3, `7522e30f`).

**The check: which VMIDs it touches** (sources at the tag):
- **Graphics VMIDs 1 to 7 only.** `gfx_v10_0_constants_init` loops over `id_mgr->num_ids` of the GFXHUB
  (`gfx_v10_0.c:5366-5381`). `num_ids` = `first_kfd_vmid` (`amdgpu_ids.c:655,661`), which is 8 on gfx10
  (`gmc_v10_0.c:871`).
- **VMID 0** (the kernel's) keeps 0.
- **The KFD VMIDs 8 to 15** keep `DEFAULT_SH_MEM_BASES` 0x6000 (`gfx_v10_0_init_compute_vmid`, `gfx_v10_0.c:5174,5199-5217`)
  and whatever KFD programs per process (`amdgpu_amdkfd_gfx_v10.c:84-89`). ROCm/OpenCL is untouched.

**Is it our VM's VMID only? No.** Graphics VMIDs are not owned by a process. `amdgpu_vmid_grab` hands any of VMIDs 1-7
to any graphics client at each job. So the value applies to every graphics client on the box: KWin (the compositor),
Plasma, any RADV/radeonsi application, and BC5. A per-VM form would need a reserved VMID for BC5 and a per-VMID
write at the grab. That is a bigger patch; not written.

**Why a global change looks safe for the other clients:**
- The flat apertures matter only to a shader that does a FLAT access into them. Vulkan/GL scratch is buffer-addressed,
  and LDS uses ds_* ops.
- A compiler that needs the base reads it from the hardware (`src_private_base` / `src_shared_base`, the
  aperture-base registers), so it follows the new value.
- Kernel GPUVM addresses stay below 2^48 (or in the sign-extended top half), so 0x7000… and 0x8000… overlap no buffer.
- TODO(verify): ACO's source. Mesa's sparse clone on the box lacks `src/amd/compiler`; the only Mesa hits for the
  shared base are RADV ray-query LDS offsets, which do not use the aperture.
- TODO(verify) at the build: `grep -rn "private_aperture_start\|shared_aperture_start" drivers/gpu/drm/amd` for any
  other user of the apertures (the KFD's flat-memory code computes its own, for VMIDs 8-15).

**What runs on the box (read 2026-12-07 06:3x):**
- `/dev/kfd` and `/sys/class/kfd` exist.
- The image ships rocm-runtime 7.2.1, rocm-opencl, rocm-smi and clinfo.
- No process of the user's has `/dev/kfd` open; root's processes are not visible to a sub-session.
- `lsmod` has amdgpu and amdxcp.
- KFD processes use VMIDs 8-15, so 0011 does not reach them.

**The boot test it needs (yours):**
1. Load with `bc5_sh_mem_bases=0x80007000`.
2. Read the value back: `umr -r *.gfx1013.mmSH_MEM_BASES` under each graphics VMID, or the parameter in sysfs.
3. Check that the desktop draws and that a RADV application runs.
4. Then a BC5 run with fp439/fx451/fx452 off.

## u53 (2026-12-07 13:24, the 0011 boot of 06:50:48): census v2 (cz451c), the console's apertures, no flat-aperture rewrite

- **Build:** priv451u53 = u52's backend scripts + `mkcz451c.py` (applied last). Normal `758d3384`, lean `fa4d765f`.
  - cz451c checks each piece with the real piece filter's options. In this run those are pw439, the cleared offset
    lists, and xq439. It also keeps u52's root options for comparison.
  - For each blocking packet (6,000 at most) it reads the filter's own counters, and for the first examples of each
    kind it prints the packet's body and a writer search.
- **Module:** the top's 0011 build, loaded with `bc5_sh_mem_bases=0x80007000` (read back from sysfs as 2147512320),
  nohole 4, num_kcq 11. The box had run 6.5 h on that boot with no GPU line.
- **RADV check first (the top's order):** RADV reports "AMD BC-250 (RADV GFX1013)", Mesa 26.3.1. vkcube on the
  Wayland desktop ran for 30 s, until its timeout (exit 124), with no kernel line.
- **Words:** u52's, with ix451 off (`BC5_0451_INPLACE` unset, census only) and every flat-aperture rewrite off:
  - `BC5_DIRECT_FLAT_APERTURE=0` (exp 0190 and fp439; a kSoft row, so the environment wins);
  - `BC5_0451_FA_CONT=0` (fx451), `BC5_0451_FA_JOB=0` (fx452), `BC5_0451_FA_HOLE=0`.
  - The log confirms each: fp439 "reaches every piece: 0", fx452 `=0`, fx451's hook "on 0".
- **Records:** `u53.log.zst`, devcoredumps `20261207-132529-devcd2.txt` and `-132539-devcd3.txt`, ftrace
  `dump-20261207-132523`, stall records `faults/*-20261207-1325*-206655*` (cx451, wv451, gp451, mo451, rs451,
  `stall-20261207-132529-206655/`).

**Result 1: with the console's apertures and no rewrite, no wave faulted.**
- At the stall, cx451/wf451 read 0 waves: 0 FATAL_HALT, 0 memory violations.
- No kernel line names a wave or a trap, and neither devcoredump holds a TRAPSTS, MEM_VIOL or FATAL_HALT line.
- The run ended where every recent run ends, and the same way:
  - the frame counter's last full second was 77.6 s, then 13 flips in 11 s;
  - gp451 stall #1 came at 13:25:20, with 20 jobs in flight; on gfx the last job was #2127 (seq 2045), with 4 in
    flight;
  - at 13:25:28 gfx_0.0.0 timed out (signaled 28865, emitted 28868) and its reset succeeded;
  - then the known CPG permission fault at vmid 0 (as in u51), and comp_1.3.0 timed out;
  - at 13:25:39 a second gfx reset failed, and gpu-watch rebooted the box (up again 13:26:09).
- So 0011 did not change F956's stop. Under the rewrites the title's ray-traversal programs carry the console's
  literal 0x70000000 before flat stores (u29w, `v_med3_u32 ..., 0x70000000`). On amdgpu's apertures one such program
  that escaped the rewrite halted 189 waves. Here none halted.
- Not proven: that those programs ran in u53's 77 s. The route is the same, but no counter of programs needing the
  rewrite exists with the rewrite off. One rerun with the rewrites on is not needed (the top's condition was a
  MEM_VIOL or FATAL_HALT).

**Result 2: the census. u52's blocks were real, and three of the four kinds are named.**
- 7,718 pieces were seen, 0 eligible: 4,116 kept by an edit, 3,602 by reach.
- The same 4,116 are blocked under u52's root options and under the piece options: 0 only under one set or the
  other. u52's census option mismatch changed nothing here.
- Rules of the blocking packets (6,000 ruled):

| Packet | Count | Filter rule | What it is (bodies printed) |
|---|---|---|---|
| WRITE_DATA `c0043704 06010000 0000c343 0 n 0` | 1,808 | reg_write (DST_SEL 0) | The 0xc343 marker (SQ_THREAD_TRACE_USERDATA_3) with WR_ONE_ADDR (dword 1 bit 16) and 3 data words. ix451's classifier accepted only the form that fits in 0xc342-0xc343 without WR_ONE_ADDR, so this is a gap in the classifier, not a real block. |
| RELEASE_MEM `c0064900 06200504 42010000 <label> 1 0` | 1,808 | unmapped | A 64-bit write of 1 (DATA_SEL 2, DST_SEL 0) to a label at 0x7f69_b7e5_6000 or 6008. The GPU has not mapped it, and the CPU-side mapped test says the same. |
| WAIT_REG_MEM64 `c0079300 06000113 <label> 0 0 ffffffff ffffffff 40` | 1,806 | unmapped | A wait for the same label to equal 0 (fn 3, full mask). It stands in piece 1; the writer is the RELEASE_MEM in piece 2 of the same job (writer search: none before or after it in its own piece, 1 in the job's other pieces). Something else, presumably the title's CPU, sets the label back to 0. |
| DMA_DATA `c0055000 e0302000 ...` | 578 | dma_source | BC5 replaces the source with its submit-time snapshot (exp 0087/0122, F146). |

- **Reading:** each job carries a CPU-GPU handshake (wait for 0, later write 1) on labels in memory BC5 never maps
  for the GPU. Today the host drops both packets and plays them on the CPU (p109's replays).
- On the console the GPU reaches that memory, since there is one memory. So in place, these two need the labels'
  memory mapped for the GPU rather than a filter change.
- Whose memory 0x7f69_b7e5_6000 is (the title's direct or flexible memory, or a host allocation) is not read in
  this run.
- **Decisions for the top, per packet:**
  1. WRITE_DATA 0xc343 with WR_ONE_ADDR: accept it in ix451's classifier as a marker (a fix in `mkix451b.py`'s
     classify, no GPU change).
  2. RELEASE_MEM and WAIT_REG_MEM64 on the handshake labels: find the owner of the label pages, then map them for the
     GPU (userptr, the unified memory model), so both pass unchanged.
  3. DMA_DATA's snapshot source: in place, the CP reads the source live, as on the console. Pass it in in-place
     pieces only, or keep those pieces copied.

## u54 (2026-12-07 13:46, clean 0011 boot 13:45:25): in place with the marker, the label map and DMA live

- **Build:** priv451u54 = u53 + `mklm451b.py` (backend, last) + `mklm451h.py` (host, last). Normal `8247a2b7`, lean
  `aa40a6c9`. `bc5_lm451_owned` is defined (T) in the normal binary. Each fix has its own switch, off in code:
  - mk451, `BC5_0451_MARKER3=1`: ix451's classifier accepts the 0xc343 marker's WR_ONE_ADDR form.
  - dl451, `BC5_0451_DMA_LIVE=1`: in in-place pieces, DMA_DATA reads its source live. A source-only difference
    (dwords 2-3) is not an edit there; copied pieces keep the snapshot.
  - lm451, `BC5_0451_LABEL_MAP=1`: every label operand the job's mapped test calls unmapped is mapped for the GPU
    (userptr, its 64-KiB grain clipped to its VMA, anonymous rw only). The mapping is made under the device mutex the
    submit holds, and the owner is printed. The host's anonymous-memory revalidation leaves these mappings
    (`bc5_lm451_owned`, as it leaves the submit gate).
- **The DMA snapshot's history (the top's question):** it fixed **F172** (exp 0122): the second title's menu text broke
  from CP DMA staging rewritten before BC5's late copy ran. So DMA_LIVE is for in-place pieces only.
- **Words:** u53's (census v2; all flat-aperture rewrites off, which on the 0011 boot is the faithful setting: with
  the console's apertures the rewrites would point programs at amdgpu's old ones), plus `BC5_0451_INPLACE=1
  BC5_0451_MARKER3=1 BC5_0451_DMA_LIVE=1 BC5_0451_LABEL_MAP=1`.
- **Before the run:** module 0011 with `bc5_sh_mem_bases` 0x80007000; nohole 4 (set by bc5-pin health at
  13:46:08); num_kcq 11; ftrace armed; no GPU line.
- **Records:** `u54.log.zst`.

**Result: in-place execution reaches this title. 3,880 pieces ran in place, and 1,027 of 1,028 jobs ran wholly in
place. The run ended in a stall that BC5's own CPU replay caused, and then a guest exception: exit 65, no GPU kernel
line.**
- **Census at 96.7 s of the log:** 3,885 pieces, 3,884 eligible, 1 kept by an edit, 0 by reach; 3,880 ran in place,
  0 mismatches with the real filter, 0 demoted. ip448: "3864 pieces run in place; copied: 1 changed by the filter".
- **The label's owner (lm451):** the handshake label (this boot: 0x7f8f_d212_0000) lies in a 17.1-MiB anonymous
  rw-p VMA (7f8fd101f000-7f8fd212b000, no file).
  - It is outside the guest span (0x40000-0xfb_ffff_ffff) that the host's anonymous walk maps. That is why BC5 never
    mapped it.
  - It is not on the submitting thread's stack. The submitter is the title's thread guest-18.
  - lm451 mapped 0x7f8f_d212_0000+0xb000 (to the VMA's end), rc 0. One grain was seen, mapped, never failed.
  - So it is host-placed memory that the title uses for its labels: an allocation outside the guest span, by whom
    not yet named (a mmap by the host for the title, or a host library).
- **Frames:** about 31 flips a second to 38.6 s, then a 4.3-s gap and 21 flips in 5 s to 43.6 s, then none: 1,032
  frames in all.
- **The cause:** the host's soft-CP replay (bc5-cq0) re-ran RELEASE_MEM packets of in-place pieces on the CPU, late.
  - At about 39.4 s, lb451 #1: "a dcb replay writes 0x1055c00200 on the CPU ... data 0x134a". This came from job
    #1039's in-place piece +456, built 1.57 s earlier, while the GPU had already written 0x148f from job #1085's
    in-place piece.
  - lt451: the label went 0x148f -> 0x134a, a step back.
  - 67 such replay writes followed: 5 step-backs, 35 jumps. hw451 names the writer each time: tid 4972 bc5-cq0, in
    the emulator.
  - The replay asks rk451 "did this packet run on the GPU?" only when the job has GPU marks (`t_gpu_done`) or in
    nm451's case. In-place pieces carry no marks of their own, so their packets were performed a second time,
    1.5 s late, with old values.
  - The top's order said "no CPU replay for in-place pieces". I took u53's p109 counters (0 replays of the dropped
    handshake) as enough. They are not: they say nothing about in-place pieces. This is my mistake, not a property of
    in-place execution.
- **The end:**
  - The last GPU job completed 30.9 s before the exit (wd451: ring -1 #1088, kseq 1032).
  - ls451 at 61 s: "last frame change 26.3 s ago", the file reads stopped too.
  - At about 73 s the title's thread (host tid 4871) took a null write in the title's own code (wd451: address 0).
    The emulator reported "Access violation: Write [0]" (runtimeLinker.cpp:1361) and exited with 65.
  - No ring timeout, no reset, no VM fault, no box-down.
  - The 77-s stop of u49-u53 did not occur, because the run ended earlier, at 43 s, from the replay. So u54 does not
    say yet whether in-place execution moves F956's stop.
- **Next (for the top):** the replay fix, behind its own switch.
  - The host replay must not perform any packet of an in-place piece. The GPU runs every one of them, from the
    title's words.
  - Proposal, rp451c `BC5_0451_INPLACE_NOREPLAY=1`: ip448 registers each in-place piece with every packet marked
    run, per job (the title reuses its command memory, so an address-only registry can name the wrong job).
  - The replay asks rk451 for every packet, marks or none, and skips a packet a registered in-place piece of its
    own job covers.
  - Then u55 = u54 + that fix, one run.

## u55 (2026-12-07 14:01, same 0011 boot 13:45:25): no CPU replay for in-place pieces; the label's owner named

- **Build:** priv451u55 = u54 + `mknr451b.py` (backend, last) + `mknr451h.py` (host, last). Both built clean, normal
  and lean (lean `b3aef745`). The proposal's name "rp451c" became the tag **nr451**, because rp451 is already
  RC_POOL_FULL's tag. The catcher's tag is **lq451**, because lo451 is taken.
  - nr451, `BC5_0451_INPLACE_NOREPLAY=1` (off in code):
    - once ip448's in-place decision for a job is final, each piece's command range is recorded if it runs in place,
      and dropped if it is copied this time;
    - the soft CP's `execute()` treats a packet inside a recorded range as done, as it does for a GPU-marked packet.
      This does not apply after a failed submission (`t_replay_failed`).
    - **Not as proposed:** the registry is keyed by address with the latest decision per piece start, not per job.
      A range stays recorded until a later submit copies the same piece. So a buffer that later reuses that memory
      for other commands could be skipped wrongly. Seen here: 5,704 pieces recorded, 0 dropped, 1,685 held. A
      per-job registry is the faithful form, if this direction is kept.
  - lq451, `BC5_0451_LABEL_OWNER=1` (a catcher): `sceVideoOutGetBufferLabelAddress` prints what it hands the title,
    where the title's variable is, and the VMA.
- **Words:** u54's plus `BC5_0451_INPLACE_NOREPLAY=1 BC5_0451_LABEL_OWNER=1`.
- **Before the run:** the same boot as u54, which had no GPU line, so the top counted it clean. nohole 4,
  `bc5_sh_mem_bases` 0x80007000, ftrace armed, no emulator running.
- **Records:** `u55.log.zst`; stall records `faults/*-20261207-1403*-26349*` (gp451, `stall-20261207-140309-26349/`),
  GPU-fault record `faults/20261207-140310`.

**Result 1: the label's owner is BC5 itself.**
- The handshake label is **BC5's `g_labels`**, from bc5LleAgc.cpp (exp 0071, kept as a pointer by vl439):
  - it is made by a static-init `::mmap(nullptr, 4096, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0)`,
    of which 512 bytes (64 labels) are used;
  - BC5's `sceVideoOutGetBufferLabelAddress` re-creation hands it to the title (`*out = g_labels`).
- lq451 at run time:
  - "hands the title 0x7fa4366f3000 ... in the guest span 0";
  - the title's variable that receives it is at 0x7ee59f9c0 / 0x7ee59fd50 / 0x7ee59e438, all **in** the guest span;
  - the VMA is 7fa4355f2000-7fa4366fe000 rw-p, anonymous, 17,456 KiB.
- lm451's label in the same run is the same address: "label 0x7fa4366f3000 (op 0x49, piece 1 ...)".
- **Why the VMA is 17 MiB:** the kernel merges the 4-KiB page with adjacent anonymous host mappings of the same
  protection into one VMA. The label itself is one page of BC5's.
- **So:** a host re-creation of ours hands the title a host pointer outside the guest span. The title keeps that
  pointer in guest memory and writes it into its RELEASE_MEM/WAIT_REG_MEM packets. On the console the label lives
  in title-visible memory.
  - Fix at the source (later, by the top's order): place `g_labels` in guest memory, which vl439 already left room
    for.
  - LABEL_MAP stays as the interim.

**Result 2: no CPU replay of in-place pieces, and the stop did not move.**
- **In place:**
  - ip448 at 1,024 jobs: 3,880 pieces in place, 1 copied (changed by the filter);
  - nr451: 32,768 replay packets skipped by about 74 s, from 5,704 in-place pieces recorded.
- **The replay is gone:**
  - lb451 named no CPU replay write of the watched labels;
  - lt451 at the timeout: the label 0x1055c00200 had 13,437 value changes, **0 steps back**, 124 jumps;
  - ml451: 0 steps back in all six labels.
  - u54's 43-s replay stop is gone.
- **Frames:** about 29-32 flips a second up to 73.8 s, with no early gap; the last full second was 73.8 s.
- **The end, the F956 shape again:**
  - gp451 stall #1 came at 14:03:00, with 11 jobs in flight.
  - On gfx the last job begun and ended was #2041 (seq 1985). #2049 (seq 1986) was **not begun**.
  - Rings 0-6 stand on labels 0x1004278xxx waiting for 0x7c1 (each read 0x7c0 in the CPU view, in L2 and in
    memory). wl451 names gfx job #2049's piece 14 as their only writer, the one that never began.
  - At 14:03:09, comp_1.0.1-1.3.1, comp_1.1.0-1.3.0 and gfx_0.0.0 timed out. **Every reset succeeded**; gpu-watch
    armed and disarmed each time; the box stayed up.
  - BC5 then wrote its GPU-fault record and the title ended with exit 86, 85.1 s after the start.
- **So the stop did not move:** 73.8 s here, 77.6 s in u53, the same shape. Without the replay, in-place execution
  runs the frames to the same place, and the stop is gfx job #2049 not beginning. Why gfx does not begin #2049 is
  the open question. Its prologue never ran, so it is held by a wait before the job, on the gfx ring or by BC5's
  submit.
- **This boot now has GPU lines:** no further run on it.

## u55 analysis: why gfx job #2049 never began (offline, the top's order)

Sources: the ftrace ring dumped at 14:03:07 (`ftrace-ring/dump-20261207-140307`), the stall records
`faults/*-20261207-1403*-26349*` (gp451, wg451 with umr, rs451, heads.txt), and u55's pm451 lines.

- **The hypothesis, a kernel-fence cycle, is refuted.**
  - #2049 is kernel fence 447:1986. BC5's submit thread bc5-chainwd handed it to the kernel at 1052.2425
    (`amdgpu_cs_ioctl` / `drm_sched_job_queue`).
  - It has **no** `drm_sched_job_add_dep` line. The only dependencies in the window are the presenter's own chain
    (429:N on 429:N-1).
  - It never reached `drm_sched_job_run`. The gfx scheduler's hardware slots (`sched_hw_submission` = 2) were held by
    447:1985 (#2041, run at 1052.211) and 429:6164 (kyty-present's job, run at 1052.239, VMID 6). Neither signalled.
  - So #2049 waited only behind #2041 in ring order. No XQ fence, VM-update fence or submit gate is involved.
- **#2041 is the title's REWIND-fed gfx chain.**
  - All 90 rc451 hooks were built, and none was waiting for VALID.
  - The CP was in continuation 36 (pool buffer 35). The last mark that ran was piece 357, 44 dwords of the title's
    own memory run in place. The next piece's mark never ran, and pm451 lists no WAIT_REG_MEM (op 0x3c) in it.
  - umr: 0 waves. CP_IB1 is at the pool image, fully fetched.
- **The 44 dwords (u56's lp451 dump, the same piece in the same place):** `SET_UCONFIG_REG`; then
  **`WAIT_REG_MEM64` (op 0x93), on the PFP, function ==, the 64-bit word at the flip labels' page (buffer 0's label),
  reference 0, mask all ones**. Then `SET_UCONFIG_REG`, `NOP`, `ACQUIRE_MEM`, and a chain to the next piece (a
  RELEASE_MEM and the next REWIND).
  - The title waits until VideoOut has released display buffer 0 (label back to 0) before it renders into it.
- **Who clears the label: BC5, after the presenter's GPU copy.**
  - In bc5LleAgc.cpp's deferred-flip path, `g_labels[i] = 0` comes after `VideoOut::Bc5VideoOutWaitFlipCopied(...)`.
    So a flip label is released only once kyty-present has copied that buffer.
  - kyty-present's copy is a GPU job on the **same gfx_0.0.0 ring**: context 429 in u55, 367 in u56.
- **The cycle BC5 makes:**
  1. The title's gfx job (#2041) enters the ring.
  2. The presenter's copy of the buffer the title waits for enters behind it (u55: 6164 run 28 ms after 1985;
     u56: 367:6384 run 11 ms after 387:2048).
  3. The title's PFP waits for the label.
  4. The label waits for the copy.
  5. The copy waits for the ring.
  - On the console the display engine scans the buffer out and the label is released on the flip, with no GPU
    work on the title's queue. So this wait never depends on the gfx queue.
- The compute rings (0-6) wait for 0x7c1, which #2049 writes. They are downstream, not the cause.
- u53's 77.6-s stop has the same shape: gfx #2127 in flight, the ring timeout, the gfx reset.

## u56 (2026-12-07 14:24, clean 0011 boot 14:05:53): labels in guest memory, nr451 per job, the last-piece dump

- **Build:** priv451u56 = u54's backend chain + `mknr451c.py` + `mklp451b.py`; u55's host chain + `mklg451h.py`.
  Built clean, normal and lean (lean `305ece67`). The first build stopped on `Mem::` (the alias belongs to another
  namespace); fixed to `LibKernel::Memory::`.
  - lg451, `BC5_0451_LABELS_GUEST=1` (off in code; the source fix):
    - at the first `sceVideoOutGetBufferLabelAddress`, one 16-KiB page of direct memory is allocated
      (`KernelAllocateDirectMemory`) and mapped CPU+GPU rw (`KernelMapDirectMemory`), the paths the title's own
      direct memory takes;
    - the labels are copied there and g_labels points at it.
  - nr451 per job, `BC5_0451_INPLACE_NOREPLAY=1` (`mknr451c.py`, replacing u55's address registry):
    - each piece already returns to the host in the submit's result (`r.nested`), and the host turns it into a mark
      carried with that job's replay;
    - once ip448 has decided, an in-place piece's entry is marked whole, because the GPU ran the title's words,
      every packet. No registry, so no address reuse across jobs.
    - u55's host check (`bc5_nr451_inplace`, weak) finds no backend symbol now and does nothing.
  - lp451, `BC5_0451_LAST_PIECE_DUMP=1` (a catcher): pm451's stall walk prints the words of the last piece whose
    mark ran and of its chain target, read with `process_vm_readv`.
- **Words:** u55's plus `BC5_0451_LABELS_GUEST=1 BC5_0451_LAST_PIECE_DUMP=1`.
- **Before the run:** a clean boot (14:05:53, gpu-watch's reboot after u55), nohole 4, `bc5_sh_mem_bases`
  0x80007000, ftrace armed, no GPU line, no emulator running.
- **Records:** `u56.log.zst`; ftrace `dump-20261207-142608`.

**Results:**
- **The labels are guest memory:** "the flip labels moved from the host page 0x7f97b3e0b000 to guest direct memory
  0x200050000 (phys 0x308400000, 16 KiB, CPU+GPU rw)".
  - lq451: the title gets 0x200050000, in the guest span; the VMA is the direct-memory memfd (`rw-s`).
  - lm451 found no unmapped label (0 lines). LABEL_MAP has nothing left to do for the flip labels.
- **nr451 per job:** at 1,024 jobs, 3,815 in-place pieces marked whole in their job's result, 0 not found. 0 steps
  back (lt451, ml451).
- **In place:** at 2,048 jobs, ip448 counts 7,988 pieces in place and 68 copied as changed by the filter.
- **The stop has not moved:** the last full second was 76.0 s, the same shape.
  - sm451: gfx #2104 (seq 2048) in flight, #2110 not begun.
  - ftrace: 387:2048 runs, the presenter's 367:6384 runs behind it, and neither signals.
  - At 1216 s gfx_0.0.0 timed out. All 16 resets succeeded and the box stayed up. Exit 86 at 86.8 s.
- **The lp451 dump** (above) names the wait: the title's PFP wait on flip label 0 being 0. That is the BC5-made
  cycle with the presenter's copy.
- **This boot now has GPU lines:** no further run on it.

**Next (for the top):** release the flip label as the console does, independent of a GPU job behind the title's.
- (a) The faithful form is the standing target: direct display (scan out the title's buffer, release the label at
  the flip, no copy job).
- (b) An interim, behind a switch: the presenter's copy on another engine (an SDMA or compute queue), so it never
  queues behind the title's gfx job.

## Correction to the u55 analysis (2026-12-07, before u57): the presenter's GPU copy is not in the release path

The u55 analysis above says BC5 releases a flip label "after kyty-present's copy, a GPU job on the same gfx ring".
**The second half is wrong.** Read again with u56's stall records:
- `FlipQueue::WaitCopied` (videoOut.cpp), which `Bc5VideoOutWaitFlipCopied` calls, returns once the request's frame
  is **recorded**: state Recording with `frame` set. Its comment says it: in direct mode the CPU reads the guest
  buffer into staging while the flip is recorded. The presenter's GPU job (kyty-present, context 367/429) draws that
  staging copy to the window later. It is not awaited before the label is cleared.
- At u56's stall (wj451 stacks, 14:26:02) **every presenter thread is idle**: kyty-gpu waits for work in
  `GpuState::ThreadRun`, kyty-present sleeps in `PresentThread`, and bc5-flipdone waits on an empty queue in
  `SubmitEopFlip`'s thread. So no flip of buffer 0 was pending in VideoOut or in bc5-flipdone.
- So what still holds label 0 is earlier: in BC5's EOP-flip bookkeeping (ef439, `ef_request` / `ef_run_due`), or
  in when the title's flip marker for buffer 0 reaches it.
  - ef439 completes an EOP flip whose marker comes after a flip-label wait "at the submit's end". It runs
    `ef_run_due` from a submit on the calling thread (`EfAtEnd`), or from the flip gate's loop.
  - pd451's timeline: the title's last calls were F 0x0 at -2685 ms, D at -2683 ms, and **F 0x1 at -2677 ms with no
    D after it on that thread**. The REWIND-fed chain carries the frames on without a submit call.
- What stands from the analysis:
  - no kernel dependency;
  - #2049 waits behind #2041 in ring order;
  - #2041's CP waits on the PFP for flip label 0 == 0 (the lp451 dump);
  - the presenter's job does sit behind the title's on gfx_0.0.0, but it is not what the label waits for.
- **Consequence:** the top's option (b), the flip copy off the gfx ring, would not change the release, so it was not
  built. The next step is a catcher at the stall, not a fix: the flip labels' values, `g_flip_pending[]`, each
  thread's `t_ef_due`, the flip queue's requests by state, and where the marker for buffer 0's last flip lies
  (submit head, continuation, or not yet written).

## u57 (2026-12-07 14:42, clean 0011 boot 14:29:10): the flip-state catcher and the candidate fix ef451

- **Build:** priv451u57 = u56 + `mkef451h.py` (host, last). Built clean, normal and lean (lean `734562b2`).
  - ef451, `BC5_0451_EOP_FLIP_FENCE=1` (off in code; the candidate fix):
    - the thread bc5-ef451 completes the front EOP-flip request once its marker has executed;
    - "executed" means the buffer's flip label reads non-zero while no queued post of that buffer explains it;
    - `ef_take_front` and `ef_timeouts` no longer move requests to a game thread's list; the 1-s fallback runs in
      bc5-ef451.
  - fq451, `BC5_0451_FLIP_STATE=1` (a catcher): the flip state once a request has been open 2 s.
- **Words:** u56's plus `BC5_0451_EOP_FLIP_FENCE=1 BC5_0451_FLIP_STATE=1`.
- **Before the run:** the clean boot of 14:29:10, nohole 4, 0x80007000, ftrace armed, no GPU line.
- **Records:** `u57.log.zst`.

**Result: the markers are written, so ef451 is not moot. But as built it stops the frames earlier (41 s instead of
76 s). The end is exit 65, with no GPU kernel line.**
- **The markers execute:** bc5-ef451 completed 512 EOP flips at their executed marker, and only 2 by the 1-s fallback.
  So the GPU writes the title's flip markers. The question "was the marker never written" is answered no.
- **fq451 never fired:** no request stayed open 2 s, because ef451 kept the request list empty.
- **Frames:** about 30-31 a second to 38.9 s, then 6 flips in 2.2 s to 41.1 s, then none. ls451 at 60 s:
  "last frame change 28.8 s ago". At about 72 s the title's thread took a null write in the title's own code
  (wd451). The emulator reported "Access violation: Write [0]" and exited with 65. **The kernel log has no GPU
  line**, so the boot stays clean.
- **What held it:** fw448 (a CPU-side flip-label wait in the replay) at the stop:
  - "a flip-label wait held 1 s: 0x200050008 (buffer 1) reads 0x1, 2 flips pending, 1 posts queued";
  - then "**reads 0x1, 0 flips pending, 0 posts queued**".
  - So buffer 1's label is set, and no open request and no queued post explains it. Nothing will ever clear it.
  - Just before, at 39-40 s, the soft CP (bc5-cq0) wrote markers of buffers 0 and 1 from a 28-dword dcb, and fs448
    skipped them as stale (8 such lines).
- **Two candidate reasons, not yet told apart:**
  1. **ef451's test is not exact.** A label that is already set (a marker run before the call, or a second write of
     the same marker) completes the next request of that buffer early. The last completions came 0.1-0.3 ms after
     the call. The flip is then posted, the label cleared, and the request's own marker, when it runs, sets the
     label with no request left.
  2. **One marker executes twice.** cc451 counted 206 releases built into two images, a continuation image and an
     in-place piece (u55's lt451: 6,960). The second write sets the label again after its flip was done.
  - In both, the label alone cannot tell one execution of a marker from another, since every marker writes 1.
- **Next (for the top):** ef451 v2 with exact identity.
  - Complete a request when **the piece that holds its marker** has run. BC5 already marks every piece's entry on
    the GPU (pm451's marks, in BC5's own pool image, with the GPU clock), so this works for in-place pieces and
    REWIND continuations alike.
  - Link the request to its marker's piece when ef_scan or the hook build sees the marker. Complete it when that
    piece's mark, or the next one in the title's order, has run.
  - Reason 2 is a defect of its own: a marker must execute once. The two-image releases are a separate class.

## u57b (2026-12-07 14:49, the clean 0011 boot of 14:29:10 after u57): the catcher only, ef451 off

The top's change of order: direct display (ADR 0017) is being built in another session, and the EOP-flip fix is
reworked on top of it. So u57b runs the stall catcher only.
- **Build:** priv451u57 (unchanged).
- **Words:** u56's plus `BC5_0451_FLIP_STATE=1`. `BC5_0451_EOP_FLIP_FENCE` is absent, so it is 0: ef439 completes the
  flips as in u56, and bc5-ef451 only watches.
- **Before the run:** the boot of 14:29:10, which u57 left with no GPU line (exit 65). nohole 4, ftrace armed, no
  emulator running.
- **Records:** `u57b.log.zst`.

**Result: the same stop as u57, without ef451. Buffer 1's label stays set while no flip request is open and no
post is queued. The catcher did not fire, because there was no request to be open for 2 s.**
- **Frames:** about 31 a second to 36.8 s, 28 in the second to 37.9 s, then 2 flips in 1.6 s to 39.5 s, then none.
  ls451 at 30 s after the first frame: "last frame change 1.6 s ago". u56 ran to 76 s; u57 stopped at 41 s.
- **fw448** (the CPU-side flip-label wait in the replay):
  - "a flip-label wait held 1 s: 0x200050008 (buffer 1) reads 0x1, 3 flips pending, 3 posts queued";
  - then "**reads 0x1, 0 flips pending, 0 posts queued**", the line u57 ended on.
- **fq451:** only its switch line. Its trigger is a request open 2 s, and none was open. The thread bc5-ef451 ran
  (ls451 lists it, sleeping).
- **The end:** at about 60 s after the first frame, the title's thread took a null write in the title's own code
  (wd451, "Access violation: Write [0]"). Exit 65 at 14:50:44. No GPU kernel line; the only new amdgpu line in dmesg
  is the module's "deprecated workqueue" warning of u57's run (821 s), which is not a fault.
- **cc451:** releases to the title's label 0x1055c00200 are still built into two images, a continuation image and
  the in-place piece of the same job.

**What it answers (the top's question):**
- **The marker is written:** u57 completed 512 flips at executed markers.
- **ef439 is not what holds the label at this stop.** Its bookkeeping is empty: 0 flips pending, 0 posts queued, no
  open request for fq451. Yet buffer 1's label reads 1, and nothing will clear it.
- **u57's reason 1 is ruled out as the cause of the stop:** the same stop comes with ef451 off. ef451's loose test
  did not make it.
- **What stays is reason 2:** a label set after its flip was done, with no request behind it. The candidates are a
  marker that runs twice, and a marker write that no request was ever made for. cc451's double images are the one
  seen mechanism.
- u56's stop at 76 s, the GPU's PFP wait on label 0 == 0, was a different stop. It held the label while a request
  was still open.
- **Evidence to carry over to ADR 0017:** completing a flip on the label's value alone is not enough. A flip must be
  released for the request whose marker ran, by identity. And the double execution of a release built into two
  images is a separate bug, which direct display does not remove.

## u58 analysis (2026-12-07, offline, the top's order after u57b): the double release, the 40-s stop, the null write

Sources: u57's patched units read back from the box build dir (`d/priv451u57`), the run logs u54-u57b, and each run's
`direct.log` under `~/bc5-data/captures/play-20261207-*` (ef439's own counters).

**1. The double release (cc451) is a dead image, not a second run on the GPU.**
- Both u57b lines are "continuation #N piece p, built 0.00x ms before; and now in-place piece of job #N", on the
  title's trace label 0x1055c00200 (one of `BC5_0451_LABEL_MULTI`). The flip labels at 0x200050000 and 0x200050008
  are not on that list, so cc451 says nothing about them.
- How it arises: the words carry `BC5_0451_REWIND_ALL=1` (rv451). `rc451::find_rewind` then returns a piece's first
  REWIND whatever its VALID, so rc451 hooks it. A REWIND whose VALID is already set at the submit is built into a
  continuation at once (hence "0.002 ms before"). The job's own walk has already followed that REWIND's tail chain
  and put the same guest pieces in the job, where ip448 runs them in place.
- The hook replaces the REWIND and everything after it in the parent's copy with the hook and NOPs (`direct.cpp`,
  "d[i] = policy::kNop" after `rc451::hook`). The tail chain lies after the REWIND (u29v: a 4-dword INDIRECT_BUFFER
  chain). So nothing in the job reaches the in-place copy: the CP runs the continuation's copy only.
- When no pool buffer is free there is no hook and no continuation, so again one image runs.
- So each release is already emitted once on the GPU, and no fix was built for it. What the dead image can still
  touch is BC5's bookkeeping (pm451's marks for pieces that never run, nr451's marks). `TODO(verify)` with a
  reachability check if that matters later.

**2. What completes EOP flips today: label values, not markers.**
- ef439's counters at 32 s in u57b's `direct.log`:
  - 833 requests;
  - **1** completed by a marker its submit scan matched, 0 before the call, 2 by the 1-s fallback;
  - the rest by ec451/el451 in a CPU flip-label wait;
  - "open now 3".
- u55 and u56 show the same: 1 matched by scan in 1,933-1,950 requests, 5-7 by the fallback.
- ec451 and el451 take "the label of buffer x is set, no post of x queued, no due request of x **on this thread**" as
  the request's own executed marker. Two ways that is wrong:
  - **a set label already used by an earlier request:** t_ef_due is thread-local, and the earlier request may be
    completed on another game thread but not yet posted;
  - **a fallback flip:** its marker lands after its clear. Its 1 then counts as the next request's marker.
- Either way a request is completed and cleared before its own marker runs. When that marker runs, it sets the label
  with no request behind it. That is the u57b picture: fw448 "reads 0x1, 0 flips pending, 0 posts queued".
  ef451 v1 had the same weakness, which is why u57 looked alike.

**3. The stop at about 40 s against 74-77 s is the build's timing, not the boot.**
- Two kinds of stop:
  - **A, about 40 s (u54, u57, u57b):** a flip label set with nothing pending. The title stops, and 30 s later
    comes the null write (exit 65). No GPU line.
  - **B, about 74-77 s (u53, u55, u56):** flips pending and a post queued. The GPU's PFP waits for label 0 == 0,
    the gfx ring times out, exit 86.
- **Not the boot:** u54 (A) and u55 (B) ran on the same boot, 13:45:25.
- **Not a change in meaning:** u56 (B) and u57b (A) differ only by mkef451h.py with ef451 off. With the fix off,
  that code only registers due lists and runs the bc5-ef451 thread, which takes g_ef_mu every 250 µs (fq451's check).
  That shifts timings.
- **A is a race,** in the label-value claims of item 2, so one run per build cannot say which stop comes.

**4. The null write is the title's own, about 30 s after its frames stop.**
- Same site in the title's code in u54, u57 and u57b (the rip lines hash alike).
- The delay from the last frame change: 30.9 s, 30.3 s and 31.1 s.
- The thread is guest-15, a quiet thread (69 sync calls in the whole run), not the render thread. The render
  thread guest-18 is running, polling, with no call in flight.
- The address written is 0. A bad pointer BC5 handed out would not be 0, and would not come at a fixed time after
  the stall.
- **Reading:** the title's own hang watchdog ends the process when its frames stop for about 30 s. It is a
  consequence of the stop, not a second fault of ours. `TODO(verify)`: the instruction at the site.

## u58 (built 2026-12-07; not run, the top's GO first): xq451 (fix) and lz451 (catcher)

- **Build:** priv451u58 = u57 + `mkxq451h.py` (host, last). The backend chain is unchanged (u57.be). Built clean: normal `babf8156`, lean `c2354b25`.
- **xq451, `BC5_0451_FLIP_ONE=1`** (lean too, off in code): one executed marker completes one request.
  - A set label completes a request only if no post of that buffer is queued and it was not taken since the buffer's
    last clear (`g_xq451_used[b]` = clears + 1, the clear count read before and after the label).
  - ec451 and el451 take the label of each request they complete. el451 takes the earlier requests of other
    buffers in call order, and stops at the first that cannot.
  - ef_scan no longer matches: it reads tails past REWINDs.
  - A fallback flip owes its marker. If the marker is set at the flip's clear, the clear consumes it. If it lands
    after the clear, with no request of that buffer open, bc5-ef451 clears it as that clear would have. An owed
    marker not seen in 2 s is dropped, with a line.
- **lz451, `BC5_0451_LABEL_COUNT=1`** (catcher, normal only): label sets per request.
  - Each 0 -> 1 transition is seen by bc5-ef451 and by each completion.
  - At each completion, the sets of that buffer since its previous completion: 1 exact, 0 "without its own
    marker", 2+ "a marker more than requests"; the completion's kind.
  - A set label with no flip pending and no post queued for 50 ms is printed as FAULT, with the last 4 completions.
  - A summary every 10 s.
- **Planned words:** u56's plus `BC5_0451_FLIP_ONE=1 BC5_0451_LABEL_COUNT=1`. EOP_FLIP_FENCE and FLIP_STATE stay off.

## u57bL (2026-12-07 15:35, the boot of 14:29:10): u57b on the lean build (the maintainer's check of the null write)

- **Build and words:** priv451u57 lean (`734562b2`), `u57b.words` unchanged (81 words). Lean compiles out every
  catcher and diagnostic, so their words do nothing. Started with `LEAN=1 V=lean`.
- **Before the run:** the same boot (u57 and u57b left no GPU line), nohole 4, ftrace armed, no emulator, BOX-LOCK
  set and emptied after.
- **Records:** `u57bL.log.zst` (play-lean-last.log); screenshots at 30 s and 60 s sent to the maintainer, not in git.

**Result: the null write comes back on lean. Exit 65 after 73 s, no GPU line.**
- **Stop:** lean has no fps counter. MangoHud in the 60-s screenshot reads 15:36:20, "2.1 fps, 477.8 ms", GPU 0%.
  The emulator started at about 15:35:42, so the frames had stopped by about 38 s. That is u57b's stop (39.5 s).
- **End:** "Access violation: Write [0000000000000000]" at 15:36:52, exit 65. That is 32 s after the screenshot,
  and t4run says "ended after 73 s, rc 65; GPU lines 0 -> 0".
- **The site:** the exception's code line (module eboot.bin, offset) hashes alike in u54, u57b and u57bL. The
  instruction at rip is a store of a constant to absolute address 0: a deliberate crash in the title's own code.
- **Verdict:**
  - The null write is not a diagnostic of ours, because lean has none.
  - It is the title's hang watchdog, which ends the process about 30 s after its frames stop. This closes the
    `TODO(verify)` of the u58 analysis.
  - The 40-s stop itself also comes on lean, so it is not a catcher artefact either.

## u58 (2026-12-07 15:43, the boot of 14:29:10; the maintainer's GO): xq451 (fix) and lz451 (catcher)

- **Build and words:** priv451u58 normal (`babf8156`), `u58.words` = u56's + `BC5_0451_FLIP_ONE=1
  BC5_0451_LABEL_COUNT=1`. EOP_FLIP_FENCE and FLIP_STATE are absent (off).
- **Before the run:** the box was held by exp 0439's za114 run (BOX-LOCK) until 15:42:48. After that: lock empty, no
  emulator, no GPU line on the boot, nohole 4, ftrace armed.
- **Records:** `u58.log.zst`; fault record `faults/20261207-154432`; the devcoredump of 15:44:40.
- **Box slot (the top, after the run):** the box had been given to exp 0452 (its A1 run). The message saying so
  crossed with this start, so u58 overlapped that slot. exp 0452 had no emulator running yet, so the data stands.
  Further records, to read offline: `faults/20261207-154432`, `mo451-20261207-154423-86749-1.txt`, devcd2 and
  devcd3, and the ftrace ring dump.
- **Open, from the top's reading of those records:** the gfx dcb waits on 0x1055c00200 == 0x3371 while the label
  reads 0x33dd (lt451 here: 0x33dd, 0 steps back, 171 jumps). That is a counter past its target: the open-counter
  class. It does not match lp451's dump, whose last-marked piece holds the wait on flip label 0. Settled below
  ("u58: which wait holds the gfx job").

**Result: the 40-s stop is gone. The run reached the other stop, at about 74 s, and the box went down.**
- **Frames:** about 27-31 a second to 73.96 s; the last full second was 73.96 s.
- **The end:**
  - BC5's finish timed out on gfx seq 1973.
  - "GPU FAULT at 0x0 (status 0)" 85.3 s after the start, exit 86.
  - In the kernel: comp_1.1.0 and comp_1.0.1 timed out and were reset (15:44:30). Then gfx_0.0.0 timed out
    (signaled 44788, emitted 44790), and its ring reset failed at 15:44:40.
  - gpu-watch crashed the kernel for a reboot (new boot 15:45:11).
- **lz451, label sets per request:**
  - **0 FAULT lines:** no label was ever set with no request behind it.
  - At the last summary: 1,961 completions with exactly 1 set, 4 with 0, 3 with 2+.
  - The 4 with 0 are the 1-s fallback (kind f, 6 in all, 3 pairs), each "without its own marker".
  - The 3 with 2+ are the request after a fallback: the fallback's late marker plus its own. That is the owed
    marker, not an extra.
- **xq451:**
  - 1,962 labels taken (kind c: ec451), 0 by el451, 0 by the scan.
  - 6 flips owed by the fallback: 4 consumed at their clear, 2 late markers cleared by bc5-ef451 (0.2-0.5 ms after
    the owe), 0 dropped.
  - 420,493 refusals (the label already taken, or a post queued). These are the claims that, without the fix,
    would have completed a request early.
- **The 74-s stop is u56's:**
  - fw448: "a flip-label wait held 1 s: 0x200050008 (buffer 1) reads 0x1, 3 flips pending, 1 posts queued".
  - lp451: the last piece that ran holds the title's WAIT_REG_MEM64 on flip label 0 (0x200050000) for 0, as in u56.
  - sm451: gfx #2032 (seq 1973) in flight, #2037 not begun.
  - The presenter threads are idle: kyty-present asleep, kyty-gpu and bc5-flipdone waiting.
  - So a post is counted as queued, but nothing in VideoOut is working on it.
- **Verdict:**
  - xq451 removes the 40-s stop (u54, u57, u57b, u57bL), with lz451 showing one set per request and no orphan.
  - The next stop is the 74-77-s one (u53, u55, u56): a flip counted as queued (g_ep448_queued) whose post and
    clear never come.
  - No further run on this boot: the ring reset failed and the box rebooted.

## u58: which wait holds the gfx job (offline, read-only reads of the records, 2026-12-07 ~15:55)

Read: `faults/20261207-154432` (heads.txt, record.txt), `u58.log.zst` (pm451, gp451, sw451, lp451), devcd3
(15:44:40, the gfx hang). The box rebooted again at 15:49:52, in exp 0452's slot; that has nothing to do with this.

**The CP stands in the piece holding the title's wait on flip label 0, not at the 0x3371 wait.**
- **heads.txt's "stands at":** a wait on 0x1055c00200 fn 3 (equal) ref 0x3371, now 0x33dd, "a piece+52". This is
  BC5's CPU-side guess: the first wait in the job not met now. It says itself that it is "blind to L2-held
  releases". gp451 places it at piece 1 +52, and sw451 already labels it "PASSED, an equal-wait on a counter now past
  its reference".
- **The job writes that counter itself:** pm451 "the trace label: 29 waits (refs 0x3371..0x338d), 29 releases
  (data 0x3371..0x338d)". The CP met 0x3371 when it got there.
- **The GPU's own marks:** 272 of the job's 2,214 marks ran.
  - Piece 1 (order #1) "mark ran +0", so the CP passed piece 1 +52 at the job's start.
  - The newest mark on the gfx ring is continuation 134 piece 266 (guest 0x104bee6700, 44 dwords, title order
    #438). Continuation 134 piece 267 (order #439, 14 dwords) "mark NOT run".
  - So the CP is inside order #438. Its words (lp451) include the title's WAIT_REG_MEM64 on 0x200050000 (flip label
    0) for 0. Then comes the chain to #439 (a RELEASE_MEM to the title's frame counter, a REWIND with VALID set,
    the tail).
  - devcd3: IB1 in rc451's pool (0x1200_…), fully fetched.
- **Not the open-counter class here:** the counter past its reference is a wait the CP already passed.
- **The compute rings' heads** (acbs #2036, #2038-#2040) wait for frame labels to reach 0x7b7. Their writers are
  #2032 and #2037 on the gfx ring, so they are held by the gfx stall, not a cause of it.
- **The same job carries the next markers:** RELEASE_MEM to flip label 0 (#455) and flip label 1 (#467), after the
  wait.

**What is open:** why flip label 0 is not cleared.
- At the stop, fw448 shows buffer 1 "3 flips pending, 1 posts queued", held 1 s.
- kyty-present sleeps, kyty-gpu waits, and bc5-flipdone waits on an empty queue (ls451).
- xq451 refuses a label while a post of that buffer is queued, and ec451 stops at the first request it cannot
  take. So if the front request belongs to a buffer whose post never clears, every request behind it waits too.
  Then label 0 is never cleared, and the GPU waits on it. `TODO(verify)`: FLIP_STATE was off in u58, so there is
  no list of the open requests or the due lists at the stall.
- **Proposed u59, catchers only, no new fix:** u58 + `BC5_0451_FLIP_STATE=1` (fq451's dump of the open requests,
  due lists and labels once a request is 2 s old). Also a line at each deferred post: its buffer, when it was
  queued, when VideoOut recorded it, and when its clear ran. That shows where the queued post of buffer 1 waits.

## sm451: the flat-aperture rewrite follows module 0011 (shared tree patch, 2026-12-07 ~16:40, not built)

- **Why (the top's order):** with module 0011 loaded at `bc5_sh_mem_bases=0x80007000` the graphics VMIDs have the
  console's apertures, so experiment 0190's rewrite (0x70000000 -> 0x10000000, s_brev_b32 1 -> 4) now moves the
  programs' stack pushes out of the hardware's apertures.
- **What:** `mksm451s.py`, a host script for the shared unit `src/libs/bc5LleAgc.cpp`. At start it reads
  `/sys/module/amdgpu/parameters/bc5_sh_mem_bases`. If the file is absent, or reads 0 or 0x20001000, today's
  behaviour holds and `BC5_DIRECT_FLAT_APERTURE` decides. Any other value turns off `flat_aperture_fix` and fp439's
  piece walk. One stderr line names the choice (normal build only). No per-title word.
- **Checked:**
  - It applies to the shared kit unit `bake0448frs9-kit/new/bc5LleAgc.cpp` (fbed7a8f -> 8a452ecd, 25 lines added).
  - The new function, compiled alone on the box, reads 0x80007000 and returns "off".
  - The whole unit is not built yet.
- **Off-words today:**
  - `BC5_DIRECT_FLAT_APERTURE=0` (or unset) turns off `flat_aperture_fix` and fp439's walk.
  - `BC5_DIRECT_FLAT_APERTURE_PIECES=0` turns off only the walk.
  - fx451/fx452 are not in the shared tree.
  - **Corrected (the top, 2026-12-07 ~16:30; this line said no build default sets the word, which was wrong):** the
    shared builds set it by default. The kSoft row `{"BC5_DIRECT_FLAT_APERTURE", "1"}` is in
    `src/bc5/switch_defaults.hpp` line 150 of the shared tree, there since the exp 0439 bake, and both
    `kytyplus-build` and `kytyplus-build-lean` are configured from that tree (CMakeCache `CMAKE_HOME_DIRECTORY`). So
    every shortcut rewrites on a 0011 boot unless the word is 0 in the environment. sm451 overrides the word, so
    the patch holds. My mistake: I grepped the unit and the launchers, but not `switch_defaults.hpp` in the
    build's own source tree.
  - The third title's test shortcut (`exp0439/t3fix0439.sh`) also sets the word to 1 itself.

## u59 (prepared, not built; 2026-12-07 ~16:20)

- **Build:** u58 + `mkdq451h.py` + `mklj451h.py`, both applied to `src/libs/bc5LleAgc.cpp` after `mkxq451h.py`.
  They apply cleanly to the u58 unit: dq451 first, then lj451, which adds 111 lines. Not compiled yet: the box is
  busy with exp 0439's za114 series and the exp 0452 queue.
- **dq451, the fix candidate** (`BC5_0451_POST_AT_MARKER=1`, lean too, off in code). An EOP flip request whose marker
  xq451 proved from its set label (matched, in ef_run_due) runs its flip post at once on the completing thread. It
  no longer goes through `post_on(0)` behind every gfx job submitted since. This tests u58's cycle: the post waits
  behind the dcb that waits for flip label 0, the label the post would clear. The catcher `BC5_0451_POST_TRACE=1`
  (normal only) prints a post that starts 250 ms or more after it was queued.
- **lj451, the top's catcher** (`BC5_0451_LABEL_WRITES=1`, normal only). It journals every write to flip labels 0
  and 1, in a ring of 1024 entries per buffer, with source, value before and after, and thread.
  - BC5's own writes:
    - R: a soft-CP replay write. S: one skipped as stale.
    - C: bc5-flipdone's clear. V: bc5-fliplabel's clear. I: a refused flip's clear.
    - L: xq451's late clear.
  - Changes the 250-µs poll sees that no BC5 write explains:
    - G: set, by the GPU's EOP marker or the title.
    - Z: cleared, by the title.
  - Dumps come at fq451's 2-s flip state and at an lz451 FAULT. Each names the expected clearer for each buffer. On
    the console the GPU sets the label at the flip's EOP marker and VideoOut clears it when that flip is done; in
    BC5 that is C or V.
- **Words:** `u59.words` = u58.words + `BC5_0451_POST_AT_MARKER=1 BC5_0451_POST_TRACE=1 BC5_0451_FLIP_STATE=1
  BC5_0451_LABEL_WRITES=1` (86 words).

## mb451 (was "sm451"): renamed and built (2026-12-07 16:49-17:00, the top's slot)

- **Renamed:** the tag sm451 was already taken in the shared tree, by exp 0451's sysmodule load counter
  (`g_sm451_*`, `BC5_0451_AP_SYSMOD`). The aperture rule is now tag **mb451**, script `mkmb451s.py`; the sections
  above that say sm451 / `mksm451s.py` mean this script.
- **Build `d/priv451mb`** (build451w.sh, BE empty, so the backend is the shared one): it rebuilds `direct.cpp.o`,
  which equals the shared member (51ed409a). The unit goes 3996bf6c -> a09485c2.
  - normal `ab6d7747` (shared aa32fc93), lean `f4e0dc69` (shared 94d0f4d0); rc 0 and 0 errors in both.
  - Warnings 63 and 65, as the base priv451u1.
  - BC5 words in the binaries: normal 832 and lean 635, both as shared. The rule adds no word. Its line is in
    normal only.
- Not run: the top bakes it.

## u57bR (2026-12-07 17:10, the boot of 16:04): u57bL repeated with the ftrace ring off (the maintainer's order)

- **Build and words:** priv451u57 lean (`734562b2`), `u57b.words` unchanged (81 words), `LEAN=1 V=lean`, 600 s.
- **Before the run:**
  - Clean boot: no GPU line, only the boot's own lines matched.
  - nohole 4 (cat of the module parameter); bc5_sh_mem_bases 0x80007000 (module 0011).
  - Ring off at boot (the top's word).
  - No emulator, BOX-LOCK set, then emptied at 17:21.
  - `mem451.sh` (a copy of exp 0452's `mem452.sh`) sampled every 2 s, synced, into `mem/u57bR.txt` on the box.
- **Records:** `u57bR.log.zst` (play-lean-last.log). The series' own `u57bR.log.zst` was u58's normal log of 15:44 (the
  series451.sh bug above); it is kept as `u57bR-wrong-u58normal.log.zst`.
  Fault record `faults/20261207-171352`. Screenshots at 30, 60 and 120 s went to the maintainer, not into git.

**Result: the stop moves from about 38 s to more than 120 s. Exit 86 at 177 s: a GPU hang, not the title's null write.**
- **Frames:**
  - At 60 s (17:11:50) and at 120 s (17:12:49) MangoHud reads 30.0 fps over two different loading screens.
  - With the ring (u57bL) the frames had stopped by about 38 s: 2.1 fps and GPU 0% in its 60-s screenshot.
  - (Corrected 17:30: an earlier "flip calls 1,968 against 985" is withdrawn. series451.sh read `play-last.log`,
    the normal log, for lean runs, so both numbers came from stale normal logs. Fixed in series451.sh; lean logs have
    no flip count.)
- **End:**
  - "GPU FAULT at 0x0 (status 0), 177.0 s after the start": a submission timed out after 2 s, with no page fault.
  - The kernel log has compute rings comp_1.3.1, comp_1.1.0 and comp_1.3.0 timing out and resetting at 17:14:00.
    So no further run on this boot.
  - At the stall sm451's per-ring view shows one job in flight on the gfx ring and on each compute ring. lt451
    shows a continuation (#68) whose RELEASE_MEM/wait pairs the sampler never saw.
- **Class (history grepped: HANDOFF, and experiments for comp_1.1.0, 1.3.0 and 1.3.1 with no fault address):**
  F956's signs, not a new class.
  - Like u25a (about 160 s), u26a (about 140 s) and u28a, earlier in this file: a gfx job in flight, BC5's record
    ending it with exit 86 at a 2-s submit timeout, then the kernel timing out compute rings.
  - It is not F952, the first title's compute-only timeout at the memory wall with the game thread inside one CS
    call (MemAvailable 554 MiB there, 5.2 GiB here).
  - The F956 row points back here.
- **Memory:**
  - MemAvailable 13,476 MiB at the start, minimum 5,355 MiB at 17:13:45 (about 178 s); GTT used up to 8,306 MiB.
  - PSI memory 0.00 throughout. This run did not reach the memory wall.
  - With a 2-GiB ring the same curve would still leave about 3.3 GiB, so the ring's memory alone does not explain
    a 38-s stop. Its tracing cost (timing) may: `TODO(verify)`.
- **Today's u5x conclusions that ran with the 2-GiB ring and need a rerun without it:**
  - u54/u57/u57b/u57bL's "40-s stop" and "xq451 removes it" (u58). The control itself now runs past 120 s, so the
    removal is not shown.
  - u58's 74-s stop and its flip-label-0 hold, and the dq451 hypothesis built on it (u59): to be checked on a boot
    without the ring.
  - The null write as the title's own watchdog stays: that is the mechanism after a stop, not the cause of the stop.

## u58R (2026-12-07 17:23, the clean boot of 17:22): u58 normal without the ftrace ring, u59's control (the top's GO)

- **Before the run:** bc5-pin-health healthy at 17:23:26 (nohole set to 4; cat reads 4). The only kernel line
  matched was gpu-watch's own start. No emulator, BOX-LOCK set and emptied, ring off. 74 GB free (decimal).
- **Build and words:** priv451u58 normal, `u58.words` unchanged, 600 s; `mem451.sh` into `mem/u58R.txt`.
- **Records:** `u58R.log.zst`, fault record `faults/20261207-172518`, gp451's lists
  `faults/gp451-20261207-172508-4519-1.txt`. Screenshots at 30 and 60 s went to the maintainer, not into git.

**Result: u58's stop without the ring. The frames stopped about 71 s after the first frame with content (u58: 74 s).
Exit 86 at 90.1 s, with no kernel GPU line.**
- **Stop:**
  - ls451 counts frames 1,043 at 31 s and 1,938 at 61 s.
  - Its LOAD STALL fires at 73.3 s: frames 2,235, last frame change 2.5 s before. BC5's record follows at 78.8 s.
- **lz451:**
  - 2,236 completions with one label set each, 2 with none, 0 FAULT lines.
  - xq451 took 2,234 sets, refused 404,543, owed 4 (1 at a clear, 3 cleared late).
  - Two odd completions: buffer 0 (c) and buffer 1 (f) without their own marker.
- **Stall:** at sm451's per-ring view the gfx ring has 2 jobs in flight and 1 not begun; compute rings 3 to 5 have
  1 each.
- **Memory:** MemAvailable 13,186 MiB at the start, minimum 4,509 MiB; GTT up to 8.2 GiB. No memory wall.
- **So:**
  - The normal build's 71-74-s stop does not depend on the ftrace ring. u58's analysis (the gfx job held at the
    flip-label-0 wait) and u59's dq451 stand on a ring-free control.
  - The lean build behaves differently: it ran past 120 s without the ring.
- **The boot:** this is its first failure, so no u59 run on it. The top's reboot comes first.

## u59a (2026-12-07 17:28, the clean boot of 17:27): dq451 and the flip-label write journal (the top's GO)

- **Before the run:** bc5-pin-health healthy at 17:28:15; nohole 4 (cat); no GPU line; no emulator; ring off.
  BOX-LOCK set and emptied.
- **Build and words:** priv451u59 normal (`dd9050f2`), `u59.words` (86), 600 s; `mem451.sh` into `mem/u59a.txt`.
- **Records:** `u59a.log.zst`, fault record `faults/20261207-173019`. Screenshots at 30 and 60 s went to the
  maintainer, not into git.

**Result: the frames stopped about 81 s after the first content frame (control u58R: 71 s). Exit 86 at 102.4 s, with
no kernel GPU line. dq451 did not catch it: the request whose post would clear flip label 0 was never completed, so
there was no post for dq451 to run at once.**
- **What wrote flip label 0** (lj451, five dumps from 2 s to 10 s into the stall):
  - All run long only two sources: G, the GPU's EOP marker seen by the poll (0 -> 1), and C, bc5-flipdone's clear
    after WaitFlipCopied (1 -> 0), alternating about every 65 ms.
  - No soft-CP replay write (R), no stale skip (S), no V, I or L clear, and no Z.
  - The last entry is a G on label 0 about 1.93 s before the first dump. No write followed in the 10 s of dumps.
- **Who should have cleared it:** lj451 names the pending flip's clear (C, once VideoOut has the frame).
  - Buffer 0: label 1, 2 flips pending, 0 posts queued, its front request open (2.0 s at the first dump, 10.0 s at
    the last, label 1 at the call).
  - Buffer 1: label 1, 2 pending, 1 post queued and not run, a request open.
  - fq451: open requests b0, b1, b0 in call order; the game thread's due list is empty; no early markers.
- **Why nothing completed it:**
  - With xq451 a request completes only on the title's CPU paths: ec451 and el451 in a CPU flip-label wait, and
    ef_timeouts' 1-s fallback, which runs at a game-thread submit's end (ef_run_due) or at a new flip call.
  - The game thread made no such call after the stop, so the requests stayed open 10 s and the fallback never fired.
  - The next gfx job waits on the GPU for label 0 to be 0: a cycle with no CPU step in it.
  - On the console the EOP flip completes when the GPU reaches the marker.
- **dq451:** no late post (POST_TRACE printed none). Its inline and ordered counts are printed only with a late
  post, so this run does not show them. `TODO(verify)` in the next build: a count line.
- **lz451:** 2,565 completions with one set each, 2 with none, 1 with 2+; 0 FAULT; xq451 took 2,564.
- **Memory:** MemAvailable 13,607 MiB at the start, minimum 3,981 MiB. No wall.
- **Next, a fix candidate, not built: ev451** (`mkev451h.py`, after `mklj451h.py`; applies to the u59 unit, 3 lines).
  - With `BC5_0451_EOP_FLIP_FENCE=1` and `BC5_0451_FLIP_ONE=1`, bc5-ef451 completes the front request with xq451's
    exact take, in place of u57's inexact test.
  - With dq451 such a request is proven, so its post runs at once on bc5-ef451.
  - The completion no longer needs any call from the title, as on the console.
  - Proposed u60 = u59 + ev451, words u59's + `BC5_0451_EOP_FLIP_FENCE=1`.

## u60 (built, not run; 2026-12-07 ~17:50)

- **Build:** u59 + `mkev451h.py` (ev451 and the dq451 count line), on the top's slot after the package cache was cleared
  (82,104 MB free before the build, 81,665 MB after).
  - The unit goes ab07009d -> 3e350a09. Normal `10b53e8e`, lean `df705346`; rc 0, errors 0; warnings 71/72, as u59.
  - The count line (tag ev451) is in normal only.
- **Words:** `u60.words` = u59.words + `BC5_0451_EOP_FLIP_FENCE=1` (87 words).
- **The latch (the top's question, answered from the code):**
  - ev451 moves only the trigger: the request is taken at its executed marker, the GPU-raised flip submit.
  - The completion the title waits for stays in bc5-flipdone: VideoOutSubmitFlip, then
    `Bc5VideoOutWaitFlipCopied`, then the clear and pending--. WaitFlipCopied returns once every queued flip of the
    buffer is copied into its presenter frame.
  - So the clear never comes at the marker, and never earlier than the buffer's release. On the copy path that is
    the copy, which can come before the vblank that shows the frame.
  - `TODO(verify)`, exp 0452's question: what WaitFlipCopied means under way 1 with wl452l.
- **Next:** the top reboots, exp 0452 runs its emu4 latch arms, then u60 runs on a fresh boot.

## u60a (2026-12-07 18:16, the clean boot of 18:15): ev451 (the top's GO)

- **Before the run:** bc5-pin-health healthy at 18:15:59; nohole 4 (cat); sh_mem_bases 0x80007000; no GPU line;
  no emulator; ring off; 101 GB free. BOX-LOCK set, and emptied after the box came back.
- **Build and words:** priv451u60 normal (`10b53e8e`), `u60.words` (87), 600 s; `mem451.sh` into `mem/u60a.txt`.
- **Records:**
  - `u60a.log.zst`, fault record `faults/20261207-181844`, gp451's lists `faults/gp451-20261207-181836-4294-1.txt`.
  - devcoredump `20261207-181854-devcd1.txt`, pstore `1796663945`.
  - Screenshots at 30 and 60 s went to the maintainer, not into git.

**Result: the frames ran later (about 90 s after the first content frame; u59a 81 s, u58R 71 s), then stopped at the
same wait. Exit 86 at 121.7 s. Then the box went down: a gfx ring reset failed.**
- **The run's row:**
  - **End:** exit 86 at 121.7 s (BC5's record at a 2-s submit timeout, no fault address).
  - **GPU lines:** gfx_0.0.0 timed out at 18:18:54 and its reset succeeded ("device wedged"). It timed out again at
    18:19:04, the ring reset failed, and gpu-watch synced and crashed the kernel for a reboot. The box was back at
    18:19:35.
  - **Flips and frames:** 2,989 flip calls, 3,099 frames (ls451).
  - **Memory:** MemAvailable minimum 4,533 MiB; PSI memory up to 3.08 at the very end.
- **Marker vs completion (lz451, ev451's count line):**
  - 3,100 completions with exactly one label set each: 2,343 by bc5-ef451 at the executed marker (ev451), 757 by
    ec451's CPU claims.
  - 3,100 posts ran at once (dq451) and 2 were ordered; 0 late posts.
  - The 2 ordered posts are the run's only fallback completions: the last request of buffer 0 and of buffer 1, each
    with no marker in 1 s. At that moment each buffer had a post queued, 2 flips pending and 1,549 clears.
  - So xq451's take refused: a set label is not taken while a post is queued.
  - No lz451 FAULT. lj451 dumped nothing: no request stayed open 2 s, because the fallback took them at 1 s.
- **Where the GPU stopped (pm451, the GPU's own marks):**
  - Gfx job seq 3103 ran 282 of its marks, in the title's order up to piece 271 (title order #450).
  - That piece is the one that holds the WAIT_REG_MEM64 on flip label 0 (0x200050000), as in u58 (#438 there).
  - The next piece's mark (#451, the label release and the REWIND) never ran. Job seq 3104 ran none of its marks.
- **So:**
  - ev451 removed u59a's missing completion: every request with a marker completed at the marker and posted at once.
  - The hold moved one step: the label-0 clear of a flip whose post was queued did not come.
  - bc5-flipdone sat in a futex wait at the stall (ls451's thread list), and no V clear or flipdone line came after
    -2.06 s.
  - `TODO(verify)`, the next catcher: is bc5-flipdone inside `Bc5VideoOutWaitFlipCopied` (the presenter's copy,
    which may itself need the gfx ring the title's job holds), or waiting for work?
  - The lj451 dump should also fire at a fallback completion, not only at a 2-s open request.

## u61 (prepared, 2026-12-07; not built, not run)

The top's reading after u60a, to test as a cycle: the title's gfx job waits on flip label 0; bc5-flipdone clears the
label only after `Bc5VideoOutWaitFlipCopied`; the presenter's copy (Vulkan, on the same gfx ring) may need the ring
that the waiting job holds. Fixes first: one build with the catcher and the candidate fix, each behind its own word.
- **History (F955):** clearing at the show (`BC5_0451_FLIP_SHOWN`, run q4) hung the gfx ring, and clearing at the
  copy was kept. cf451 moves the clear one step earlier again: to the flip's queueing.
- **Fix cf451, `mkcf451h.py`, `BC5_0451_CLEAR_AT_FLIP=1`:**
  - Lean too; off in code.
  - bc5-flipdone skips `Bc5VideoOutWaitFlipCopied`, so a label is cleared once `VideoOutSubmitFlip` has queued its
    flip.
  - A count line comes every 10 s with lz451's summary.
  - Cost to watch: the title may draw into the buffer before the presenter has read it (the reason for exp 0070's
    WaitCopied), which would show as a torn or later frame. The screenshots decide.
  - The top's other way, taking the copy off the gfx ring, is a larger change and is not in this build.
- **Catcher wc451, `mkwc451v.py` (videoOut.cpp), `BC5_0451_COPY_WAIT=1`:**
  - Normal build only.
  - `FlipQueue::WaitCopied` waits in 100-ms steps. A wait of 500 ms or more gets one line with:
    - the buffer and the wait;
    - the renderer thread's place in `FlipQueue::Prepare`: not in it, before `PrepareFrame`, inside `PrepareFrame`
      (the copy's recording), or returned with the frame not yet stored; with its request and age;
    - `m_processing`;
    - every queued request: id, buffer, state, and whether its frame is made.
  - A second line comes when the wait ends.
- **lj451:** with `BC5_0451_LABEL_WRITES=1`, the label-write journal now also dumps at bc5-ef451's 1-s fallback
  completion (u60a's last two completions were fallbacks).
- **Build:**
  - `u61.args` = `u60.args` + `src/graphics/presentation/videoOut.cpp=mkwc451v.py src/libs/bc5LleAgc.cpp=mkcf451h.py`.
  - Both scripts were test-applied on u60's unit and on u57's video-out source (the laptop copies); not compiled yet.
- **Words:** `u61.words` = `u60.words` + `BC5_0451_COPY_WAIT=1`, plus `BC5_0451_CLEAR_AT_FLIP=1` for the fix run.
- **Proposed runs, one per GO, on a fresh boot:**
  - **u61a** (normal, catcher and fix on): does the frame stop go away? If it stalls, wc451 and lj451 say where.
  - **u61b** (normal, catcher on, fix off), as the control: does bc5-flipdone hang inside WaitFlipCopied, with the
    renderer thread inside `PrepareFrame`?

## mbA (2026-12-07 18:45, the boot of 18:19): the mb451 short normal check (the top's slot, after exp 0452's series)

- **Build and words:** `d/priv451mb` normal (`ab6d7747`), no extra words (the shared defaults), 120 s, the fourth
  title (t4run451.sh).
- **Before the run:**
  - bc5-pin-health healthy at 18:20:18 (nohole set to 4; cat reads 4); module 0011 (`bc5_sh_mem_bases` 0x80007000).
  - No GPU line on the boot (the matches were the kernel command line's `amdgpu.lockup_timeout`).
  - No emulator; BOX-LOCK empty, then set; 92 GB free.
- **Result: clean, presented to its end (last fps line at 123.5 s); no GPU kernel line; MemAvailable minimum
  6,106 MiB.**
  - mb451's line: "amdgpu bc5_sh_mem_bases 0x80007000: the console's apertures, the flat-aperture rewrite is off (the
    programs run unchanged)". fp439's line follows: "the flat-aperture rewrite reaches every piece: 0".
  - 10,787 flip calls. The flips came in bursts: each fps line counts 700-820 flips in 7-8 s with a longest gap
    of 7-8 s. On u60a's words they came at a steady 30 per second.
  - That burst pattern is the shared defaults' flip path on this title, without exp 0451's flip words. The check had
    no control on the shared binary, so it is not laid on mb451.
  - series451.sh printed an empty exit (the run ended by the 120-s stop, no exit line) and left the lock set; I
    emptied it.
  - The sampler file is `mem/mbA` (I named it without `.txt`).

## u61 built (2026-12-07 18:48-18:55, the top's slot; BOX-LOCK emptied at 18:55:42 for exp 0452's emu6 build)

- `d/priv451u61`, from `u61.args` (`u60.args` + mkwc451v.py + mkcf451h.py) and `u61.be` = `u60.be`.
- Sources: unit 3e350a09 -> 74e5912f (mkcf451h.py); videoOut.cpp 4cb68c01 -> 97aff883 (mkwc451v.py).
- Binaries: normal `bce32b4a` and lean `54e7eb40`; rc 0 and 0 errors in both.
- The words in the binaries: normal has `BC5_0451_CLEAR_AT_FLIP` and `BC5_0451_COPY_WAIT`; lean has only
  `BC5_0451_CLEAR_AT_FLIP`, since the catcher is normal-only.
- `u61.words` = `u60.words` + `BC5_0451_COPY_WAIT=1` (88 words). u61a adds `BC5_0451_CLEAR_AT_FLIP=1`.
- 91 GB free after the build.

## u61a (2026-12-07 19:04, fresh boot of 19:02:44, the top's GO): u61 normal with the catcher and the fix

- **Build and words:** `d/priv451u61` normal (`bce32b4a`), `u61.words` + `BC5_0451_CLEAR_AT_FLIP=1` (89 words),
  600 s, the fourth title.
- **Before the run:**
  - bc5-pin-health healthy at 19:03:26 (nohole set to 4; cat reads 4); `bc5_sh_mem_bases` 0x80007000.
  - No GPU line, no emulator; BOX-LOCK empty, then set; 91 GB free; ftrace ring not started.
- **Result: failed, GPU hang, the box went down.**
  - The frames stopped about 80 s after the first content frame (ls451: 2,290 frames, last change 8.2 s before
    BC5's record). u58R stopped at 71 s, u59a at 81 s, u60a at 90 s.
  - BC5's record at its 2-s submit timeout came at 19:05:36-42.
  - The kernel lines, all at 19:05:44:
    - comp_1.2.1 timed out first (signaled 4, emitted 6; thread bc5-cq0) and its reset succeeded;
    - then gfx_0.0.0 timed out (signaled 20374, emitted 20376) and its reset failed;
    - gpu-watch synced and crashed the kernel, and the box was back at 19:06:15.
  - Records:
    - devcoredump `~/bc5-data/captures/devcoredump/20261207-190545-devcd1.txt`;
    - pstore `1796666746`;
    - faults `mo451-20261207-190538-4489-1.txt`, `wg451-20261207-190542-4489.txt`,
      `wv451-20261207-190537-4489-0.txt`, `cx451-20261207-190537-4489-0.txt`, `quick-4489.txt`;
    - log `u61a.log.zst`; sampler `mem/u61a.txt`.
  - MemAvailable minimum 4,438 MiB.
  - Screenshots at 30 and 60 s went to the maintainer, not into git. The 60-s one was still the loading screen at a
    steady 30 fps.
- **cf451 worked as built, and the hold moved off the flip labels:**
  - 2,050 labels were cleared at the flip; every post ran at once (dq451) and none was ordered.
  - At the four lj451 dumps (each at a fallback completion near the stall) flip labels 0 and 1 both read 0, with
    "nothing to clear". The last writes were the GPU's set and bc5-flipdone's clear, about 1.1 s before.
  - wc451 printed no line: with cf451 on, bc5-flipdone no longer calls WaitFlipCopied, so the catcher had nothing to
    catch. That was expected; u61b (fix off) would test it.
- **Where the gfx job stopped (pm451):**
  - Job 2357 ran 353 of its 14,212 marks. The last mark that ran was continuation 28 piece 342 (166 dwords), just
    after title order #268.
  - The later jobs (2377-2386) ran no mark.
  - That last piece's words, in lp451's dump in the log (not quoted here), are waits and releases on the title's
    label 0x1055c00200: the same label as F955's hold in run q4.
  - sw451 read the standing wait as passed: an equal-wait on that counter (reference 0x403f, value 0x4136 now), which
    the CP went by when they were equal. So it is not the standing wait.
  - The label's CPU writes came from bc5-cq0 (hw451).
- **So:**
  - With the flip-label clear taken off the presenter, the stop came at the same time, about 80 s.
  - It came with F956's signs: a compute ring timed out first (as in u25a, comp_1.2.0 there), then the gfx ring's
    reset failed.
  - The flip-label hold of u58-u60 was a symptom, not this stop's cause.
  - u61b was not run (the top's order: only after a clean u61a).

## u61a read offline (2026-12-07 evening, the top's order: paper only)

Sources:
- the devcoredump `20261207-190545-devcd1.txt`;
- the logs of u58R, u59a, u60a, u61a and u25a;
- the fault files `wg451-*`, `cx451-20261207-190537-4489-0.txt`.

All were read on the laptop. The title's command and shader words are cited by address only.

**(1) The compute ring that timed out first (comp_1.2.1)**
- The ring held 2 jobs at the hang: Rptr 0x500, Wptr 0x700, kernel seq 4 signaled and 6 emitted.
- Each job is one INDIRECT_BUFFER into a BC5 slot plus its fence: 0x109a_0000_0000 (4,464 dwords) and
  0x109b_0000_0000 (1,232 dwords).
- comp_1.0.1 and comp_1.1.1 had the same 0x500-0x700 window, and comp_1.3.1 had 0x500-0x600.
- The IB contents are not in the dump. gp451 gives the waits of all 13 compute jobs in flight (rings 0-6):
  - every one's first unmet wait is a "greater or equal" on the per-frame label family
    0x10042787xx-0x1004278exx;
  - the references are 0x900-0x903, and the labels read 0x8ff-0x900 (CPU, GPU L2 and memory agree);
  - 0x900 is about the frame count (2,290 frames).
- **Writer:** the gfx job's RELEASE_MEMs (pm451's walk: a release of 0x901 to 0x1004278ba0). ml451 shows 0x1004278ba0
  at 0 from the start until 2.2 s before the record, then 0x8fe and 0x8ff, released by no kept image (in-place
  pieces).
- **The other direction:** pm451 lists the gfx job's own unmet PFP waits ">= 0x901" on the same family (0x10042787e0
  to 0x1004279180), each with "its writer is on another queue".
- **So:** compute waits for gfx's frame labels, and gfx has waits on that family that only another queue releases.
  This fits a gfx-compute cycle, but it is not proven.
  - pm451's walk follows the title's order across continuations, and the CP ran pieces past some of those listed
    waits. So not every listed gfx wait is live.
  - No record pairs a compute job's unmet wait with the gfx piece that would release it: pm451 keeps no compute
    root. The catcher cr451 below closes that gap.

**Where the gfx CP stood in u61a**
- IB1 is at 0x106047da80, job #2377's in-place piece 148, fully fetched.
- The IB2 0x8001_0001_5000 is the desktop compositor's stale value (explained in RUNS.md, u29d; the same in every
  record).
- CP_STALLED_STAT1/3 show "CE waiting on CE buffer flag" in nearly every stall record since 03:39. That is the
  constant engine waiting for a held DE, a consequence and not a cause.
- **The new fact:** 149 waves of one gfx shader were resident (cx451). u58R, u59a and u60a had 0, because there the
  CP held earlier, at the flip-label wait.
  - The waves stand at 12 PCs inside one loop of that shader, at memory waits (the instruction before most PCs is
    a vector-memory or scalar-memory wait count, one a barrier); one PC group is at the program's end after an
    export.
  - They are running, not halted (0 FATAL_HALT, no memory violation).

**(2) Why the stop comes at about 70-90 s**
- It is not a counter, pool or ring that runs out. The gfx label 0x1055c00200 read 0x3df4, 0x49b1, 0x5852, 0x4136 and
  0x72f9 at the stops of u58R, u59a, u60a, u61a and u25a. rc451's pool peak was 177 in u61a. The ring positions
  differ.
- It is the title's first use of its async compute.
  - In u58R, u59a, u60a and u61a, pd451 shows the title's four compute queues (0, 8, 16, 24) moved once at start
    (about -80 to -110 s), then not again until 2.8-3.5 s before the stall.
  - From then the compute jobs run, and the hang follows within about 3 s.
  - The per-frame label family that the compute jobs wait on was still 0 until then (0x1004278ba0: 0 until -2.2 s).
- So the 70-90 s is where the title, done loading, starts its frame's async compute. The time varies with loading
  speed.
- u25a (2026-12-06, older words) has no pd451 lines and cannot be compared on this point. Its gfx label wait has the
  same shape (equal-wait 0x729b, the counter at 0x72f9).
- cf451 let the gfx job run on into draws (149 waves). It did not move the stop, because the stop is the
  compute/gfx hold that begins with the first async compute.

**(3) Fixes first: the next catcher, and why no fix is in this build**
- **Catcher cr451, `mkcr451b.py`** (backend, after mklp451b.py; `BC5_0451_CROSS_PRODUCERS=1`; off unless set; needs
  `BC5_0451_PIECE_MARK=1`):
  - pm451 also keeps the last 32 compute roots.
  - At its timeout record, it walks every gfx and compute root of the last 10 s quietly.
  - It prints each compute job's unmet waits with every gfx and compute release to that address in the jobs walked
    (job, segment, value, gfx mark ran or not), and each gfx unmet wait that a compute job releases.
  - A pair where each waits for the other's later release names the cycle. A wait with "no producer in flight"
    names a missing producer.
  - Test-applied on the laptop copy of the backend; not compiled yet.
- **No candidate fix is grounded yet.** The data so far says where the hold begins (the first async compute) and
  that the two sides wait on each other's label families. It does not say which BC5 difference from the console
  makes it a hold: an order, a missing release, or a shader-side dependency. A fix written now would be a guess.
  - cr451's one run should name the pair. The fix then goes into the next build behind its own switch.
- **cf451 stays in the build, off in code.** It removed the flip-label hold as the console does, pending the
  screenshot verdict.
- **Proposed u62:** u61 + mkcr451b.py (backend); words u61's + `BC5_0451_CROSS_PRODUCERS=1`, with
  `BC5_0451_CLEAR_AT_FLIP=1` (so the gfx side reaches the same state as u61a); one normal run on a fresh boot.

## u62 (prepared, 2026-12-07)

The top approved u62 with two additions to cr451 ("if cheap"); both are in.

- **cr451, `mkcr451b.py`** (backend, after mklp451b.py; `BC5_0451_CROSS_PRODUCERS=1`; needs `BC5_0451_PIECE_MARK=1`;
  normal and lean alike, off unless set). As in "u61a read offline", plus the top's addition (a): each producing
  release says where it sits in the guest's order (guest address, title-order segment of its job) against where BC5
  put it (`where()`: the job or continuation piece holding its copy, and whether that piece's mark ran), on which
  ring, and how long ago its job was submitted. A wait with no producer in the jobs walked says "not submitted yet,
  or in a job older than 10 s". A release that BC5 holds behind a wait (a piece split, a continuation, a deferred
  submit) shows as a copy whose mark has not run while the guest order puts it before the wait.
- **cq451, `mkcq451h.py`** (host unit, after mkcf451h.py; `BC5_0451_CQ_BLOCKED=1`; normal only, off unless set), the
  top's addition (b): a sampler thread reads bc5-cq0's and bc5-cq1's state and kernel wait channel every 5 ms into an
  8-s ring. At ws451's stall sweep (printed even with the sweep off) it gives, per thread and per second of the last
  8 s, the ms running and the ms blocked per wait channel (top 4), and the longest blocked stretch with its channel
  and start. A futex channel is a user lock (lk451/mo451 name holders in the same record).
- Both test-applied on the laptop copies of the u61 backend and unit; not compiled yet (the box build is the check).
- Build plan: `u62.args` = `u61.args` + `src/libs/bc5LleAgc.cpp=mkcq451h.py`; `u62.be` = `u61.be` + `mkcr451b.py`.
  Words: u61's + `BC5_0451_CROSS_PRODUCERS=1` + `BC5_0451_CQ_BLOCKED=1`, with `BC5_0451_CLEAR_AT_FLIP=1`. One
  normal run on a fresh boot, after the top's GO.
- If (a) shows a release BC5 delayed, its fix goes into the next build at once behind its own switch.

## u62 built (2026-12-07 19:3x)

- Built after 0452's two fm452 runs released BOX-LOCK (19:21), at 89 GB free; `d/priv451u62`: normal `3b8c584d`,
  lean `f6373f2c` (rc 0, no errors). The backend's direct.cpp after mkcr451b.py is `b7a78947`; the unit after
  mkcq451h.py is `dbca43ad`.
- `u62.words` = `u61.words` + `BC5_0451_CROSS_PRODUCERS=1 BC5_0451_CQ_BLOCKED=1` (90 words); the run adds
  `BC5_0451_CLEAR_AT_FLIP=1`. BOX-LOCK released after the build. Waiting for the top's reboot and GO.

## u62a (2026-12-07 19:37, fresh boot of 19:35; failed, read)

- Build u62 normal `3b8c584d`, words `u62.words` + `BC5_0451_CLEAR_AT_FLIP=1`. Pre-run: pin-health healthy,
  nohole 4, no GPU kernel line, no emulator, BOX-LOCK empty then set.
- **Result:** the frames stopped; pm451's job timeout at 19:38:52 (about 112 s after the start, flip calls 24,724). At
  19:39:00 the kernel timed out comp_1.3.0 (bc5-cq0's), the ring reset succeeded, "device wedged", and the box went
  down and came back at 19:39:31 (gpu-watch). Records: devcoredump `20261207-193900-devcd1.txt`, pstore
  `1796668741`, faults `*-20261207-1938*-4294*` (gp451, cx451, wv451, mo451, wg451). Log `u62a.log.zst`,
  `mem/u62a.txt`. Screenshots sent to the maintainer (t60: the loading art at 30 fps, no tearing seen).
- **cr451 (the top's (a)): no release that BC5 put behind a wait.** 16 gfx and 32 compute jobs walked, 71 unmet waits.
  - The gfx ring ran job 3273's pieces in the title's order: pieces 1-2, then the REWIND at #5 with continuation 318
    (one image of the rest of the job). Its marks ran in title order up to piece 97 = title order #157 (a 4294-dword
    segment). #158's mark did not run. #157 has no packet wait.
  - Every compute job's unmet wait is for a gfx release that comes after #157 in the title's order: job 3273 #203
    (0x10042788e0), #231 (0x10042787c0, 0x1004278b20), #356 (0x1004278780), #420 (0x1004278b60) and #428
    (0x1004278ba0), all >= 0xc7a with 0xc79 now. The newer compute jobs 3282-3287 wait >= 0xc7b on job 3281's #22,
    and job 3281 had not started (0 marks).
  - The gfx waits on compute releases (#310 onwards, >= 0xc7a/0xc7b) are later still. On this record the compute
    side is held only because the gfx CP never gets past #157; neither side waits for a release that BC5 moved.
    (The "where" text for older gfx jobs repeats copies of other jobs at the same guest address. The guest's buffers
    are reused per frame, so only the newest jobs' walks are firm.)
- **The CP at the stop (wg451):** IB1 inside the rc451 pool, buffer 141 = continuation 318's image (982 dwords left to
  fetch). CP_BUSY_STAT has COHER_CNT_NEQ_ZERO with PFP/ME parsing; GRBM shows GE, PA, SC, DB, SPI and SX busy; 0 waves
  (cx451). u61a (the first cf451 run) had the same COHER_CNT_NEQ_ZERO, with 149 waves. u60a and earlier showed only
  CE_PARSING_PACKETS (held at the flip-label wait). So with cf451 the gfx side gets into the frame's draws and holds in
  a draw segment, with a cache-coherence count not reaching zero.
- **cq451 (the top's (b)): bc5-cq0 is not held on anything gfx-side before the stop.** Seconds -8 to -4: futex wait
  920-940 ms/s (idle on its queue), running 0-25 ms. From -3 s: dma_fence_default_wait 680-975 ms/s, the longest
  stretch 1,975 ms from 2,334 ms before the record, which is when the compute jobs 3272-3287 were submitted. In the
  last second there is also D kernel_clone 180 ms (the record's own spawn). bc5-cq1 shows the same shape (futex, then
  dma_fence_default_wait from -3 s). Both wait on their jobs' fences after the hold began. No kernel implicit-sync
  channel and no long futex hold appear.
- **No fix written** (the top's condition, "a release BC5 delayed", is not met). The next question is what in the
  #157 segment keeps the coherence count up with no waves.

## u62a: the top's questions, answered on paper (2026-12-07, 0451 on hold; no box access)

- **Kernel lines:** my extract was the first 12 lines from 19:37 (comp_1.3.0 timeout from bc5-cq0's job, its ring
  reset succeeded, "device wedged"). The top read comp_1.1.0, comp_1.3.1 and a failed gfx reset after that. On the next
  GO I check the whole sequence (`journalctl -t kernel --since 19:38:50 --until 19:39:31`).
- **Has gfx job 3281 started?** No. pm451: "gfx job 3281 ... 0 of its 0 marks ran"; the gfx ring's newest mark is job
  3273's continuation 318 piece 97 = title order #157. 3281 is queued behind 3273 on the gfx ring. The frame-0xc7b
  waits (compute 3282-3287 on 3281's #22; 3281's #45 on those compute jobs) are not the hold: 3281 has not begun. The
  hold is job 3273 inside #157. Its compute partners 3272-3279 (frame 0xc7a) wait for 3273's releases #203-#428, which
  come after #157 in the title's order.
- **What completion_thread's finish() waits on, and what sits behind it** (unit as built for u62,
  `src/libs/bc5LleAgc.cpp`, `completion_thread` and `cq_push`):
  - Each bc5-cqN is one FIFO of items. A fence item calls `g_dev->finish(seq, slot, lw439 bound)`, i.e. the kernel
    fence of one job (dma_fence_default_wait in cq451). A post item runs a CPU action. Items run strictly in order, so
    every post waits for every fence pushed before it.
  - With `BC5_0448_CQ_ONE` not "0" (u62's words; cs448 off), there is no split by ring. bc5-cq0 takes the fences of
    every job the game thread's class submits, gfx and every compute ring, together with that class's posts. bc5-cq1
    is the other source's queue.
  - The posts are: `fire_eop` (the guest's EOP events), soft-cp replays of buffer parts on the CPU (SoftCp::submit,
    which writes labels on the CPU), lw448's CPU writes of labels not GPU-mapped, the acb guest-queue post (3642), and
    the flip's post_on(0).
  - So yes, BC5 has a serialisation the console lacks. A CPU-side release (a soft-cp replay's label write, an lw448
    write, an EOP event) waits behind the fence of every earlier job on the same queue, compute jobs on other rings
    included. On the console such a release depends only on its own pipe's earlier work.
- **Did that serialisation hold u62a?** Not on this record. Every unmet wait at the stop, gfx and compute, is on a
  label that a GPU release writes (0x10042787xx-0x1004278exx, gfx RELEASE_MEMs and compute releases). The gfx CP holds
  inside #157, which has no packet wait at all. cq451 shows bc5-cq0 idle on its queue (futex) until about 3 s before
  the record, which means no post was queued then. It entered the long fence wait when the frame's compute jobs were
  submitted, after the gfx job had already reached #157. In the u61a log there are no "slow post" lines and no lw448
  CPU writes. A post stuck behind a fence would have to feed a wait that is unmet, and none of the unmet waits is
  CPU-written.
- **Consequence:** no fix from this point yet (fixes-first needs a named cause; this serialisation is real but did not
  hold this stop). It goes on the list as a known difference from the console. A candidate fix, if wanted: posts
  that do not depend on a job (EOP events of another ring, lw448 writes of another slice) go to a queue of their own
  ring class. That is cs448's split, which exists behind `BC5_0448_CQ_ONE=0`, needs pinned rings and acb rings, and
  was folded to one queue in bake 0448. A u63 arm with `BC5_0448_CQ_ONE=0` would test it without new code.

## Postponed (2026-12-07, the maintainer's order relayed by the top)

The maintainer postponed the fourth title's analysis and fix. 0451 stops here, with no catcher, not even on paper.
**Next step when it resumes:** find what in job 3273's title-order segment #157 (a 4294-dword draw segment with no
packet wait, run from continuation 318's rc451 image) keeps the CP's coherence count from reaching zero
(CP_BUSY_STAT COHER_CNT_NEQ_ZERO, with GE/PA/SC/DB busy and 0 waves in u62a, and 149 waves in u61a). The proposed
catcher decodes the packets at the CP's fetch point in the continuation image, lists #157's draws and its
ACQUIRE_MEM/coherence packets, and reads the coherence registers at the record. Also read u62a's full kernel line
sequence (`journalctl -t kernel --since 19:38:50 --until 19:39:31`). Builds kept: `d/priv451u62` (normal `3b8c584d`).

## u63 built (2026-12-08 08:41-08:58, the top's GO; BOX-LOCK by `lk451.sh`, the claim as exp 0453's `lk453.sh`)

The maintainer's order (2026-12-08): start the fourth title with the cuts, the split completion queue and the tests so
far. So u63 = the current shared tree (bake 0453: kit u1 + host copy cuts 1 3 4 7 p2 p5 a6 + mb451) + u62's patch
scripts in u62's order, + the catcher named in "Postponed".
- **Disk first** (standing cleanup approval): `/var/home` had 77,130 MiB free. Deleted the rebuildable private build
  dirs of closed steps: `exp0451/d/priv451u57` .. `u61` and `priv451mb` (about 3.7 GB), `exp0453/d/priv453-test`
  (0.6 GB) and `exp0453/w-test`; later `exp0451/d/priv451u1` (0.5 GB; the kit u1 base, superseded by the bake 0453
  base). zstd'd in place: `exp0451/*.early.log`, exp 0448's `raw-de*/de-second.census`, exp 0439's
  `runs/za-*/tl.txt`. 81,683 MiB free after (about +4.5 GB). Nothing of saves, the maintainer's data, shared builds
  or the second title's package cache was touched.
- **Script `build451x.sh`:** as `build451w.sh`, with the base exp 0453's `d/priv453-final` (the shared binaries' own
  sources: unit `81e2e825`, normal `32024220`, lean `b0c8428e`), the shared archive `b2fc1766` and the export
  direct.cpp `6b43109a`. The backend reference compile matched the shared member (`c71682a4`).
- **Re-anchoring:** all 99 unit scripts of `u62.args` and all 42 backend scripts of `u62.be` applied unchanged on the
  bake 0453 sources (dry run first). One needed a re-anchor at compile time:
  - rk451 (`mkrk451b.py`) calls `executed_offsets_of`, which bake 0453's cut 1 (kit mca1) removed from direct.cpp with
    the job's executed offsets. **`mkrk451x.py`** puts the same function, word for word as in the export `8b628407`,
    into namespace rc451, last in the backend list (an earlier place broke mkbw451b.py's anchor
    `namespace rc451 {\ninline bool on() {`). No behaviour change against u62.
  - mkmb451s.py was not applied (baked in 0453).
- **New catcher co451** (`BC5_0451_COHER_DECODE=1`, needs `BC5_0451_ME_WHERE=1`; the host part is normal only):
  - `mkco451h.py` (unit, last): in wg451's record, the coherence and pipeline registers from the quick dump printed
    raw (CP_COHER_CNTL/SIZE/SIZE_HI/BASE/BASE_HI/STATUS/START_DELAY, CP_ME_COHER_CNTL/SIZE/BASE/STATUS,
    GCR_CMD_STATUS, GCR_GENERAL_CNTL, CPF_GCR_CNTL, GRBM_STATUS2, GRBM_STATUS_SE0/1, CP_IB1/IB2_OFFSET, GE_STATUS,
    VGT_CNTL_STATUS, CP_CPF_STATUS, CP_CPF_BUSY_STAT, CP_STALLED_STAT2; names from umr's
    `/usr/share/umr/database/ip/gc_10_1_0.reg` on the box), then the backend's decode.
  - `mkco451b.py` (backend, after mkcr451b.py): finds the region the CP's IB1 is in (an rc451 continuation image, its
    length from the newest record of that buffer, or a slot's kernel IB), the fetch point (the IB taken to the
    region's end minus CP_IB1_BUFSZ), pm451's marks in the region with one line per marked piece (ran or not, draws,
    dispatches, ACQUIRE_MEM, EVENT_WRITE, RELEASE_MEM, waits, register loads), and the held piece (the last mark that
    ran) packet by packet: draws with their indirect arguments read now (SET_BASE index 1 + offset; an indexed
    draw beside INDEX_BUFFER_SIZE), ACQUIRE_MEM with GCR_CNTL's bits named, events, waits with the value now. Into
    wg451's private fault file.
  - The quick dump's extra register list (`~/bc5-work/gpu-hang-quick-extra.txt`, at most 48 names) has no room: for
    the run, `exp0451/gpu-hang-quick-extra.u63` replaces the 17 GCVM_INVALIDATE_ENG*_ACK/REQ names with the 17
    coherence names; the runner restores `gpu-hang-quick-extra.before-u63` after the run (checked: restored).
- **No candidate fix was written into u63:** u62a's records name no cause (see "Postponed").
- **Build:** `d/priv451u63`, `u63.args` = `u62.args` + `src/libs/bc5LleAgc.cpp=mkco451h.py`; `u63.be` = `u62.be` +
  `mkco451b.py mkrk451x.py`. Backend direct.cpp `05ef0c03`, archive `83525552`; unit `81e2e825` -> ... ->
  `67f6e3c2`. **Normal `28fdecb7`, lean `2e227f9f`**, rc 0, 0 errors. `u63.words` = `u62.words` +
  `BC5_0451_COHER_DECODE=1` (91 words).
- Runner `run451u63.sh`: one run under my own lock (series451.sh empties BOX-LOCK at each run), the kernel log streamed
  to `exp0451/<run>.kern.txt`, the extra register list swapped and restored.

## u63a (2026-12-08 09:03, the clean boot of 08:38): u63 normal, the split completion queues; failed, read

- **Build and words:** `d/priv451u63` normal (`28fdecb7`), `u63.words` + `BC5_0451_CLEAR_AT_FLIP=1
  BC5_0448_CQ_ONE=0` (93 words), 600 s, the fourth title from its NAS package (t4run451.sh).
- **Before the run:** boot 08:38:32, no GPU kernel line on the boot, `bc5_sh_mem_bases` 0x80007000, num_kcq 11, no
  emulator, BOX-LOCK mine, 81,683 MiB free.
- **Result: failed, the title stopped; no GPU hang.**
  - Frames: 30 fps loading art (the 30-s and 60-s screenshots, for the maintainer, not in git:
    `~/bc5-data/priv/t4/090336/t30.png`, `t60.png`); not the CONTINUE screen. ls451: the last frame change about 74 s
    after the first content frame (2,180 frames); u61a 80 s, u62a about 112 s.
  - At 09:05:30 the title's own null write (wd451, exit 65): its 30-s stall watchdog (u58 analysis item 4).
  - The kernel log (streamed, and `journalctl -t kernel --since 09:03:30 --until 09:06:30`): no amdgpu timeout, reset
    or fault line; only the module's workqueue notice at 09:03:40. The boot stays clean.
  - BC5 never reached its 2-s job timeout (jt451: "0 timed out by BC5"), so wg451 and co451 did not fire: the new
    catcher had nothing to catch on this run.
  - Log `u63a.log.zst`; kernel stream `u63a.kern.txt`; play.out `~/bc5-data/priv/t4/090336/`.
- **Where it held: the rc451 pool ran out.**
  - 907 lines "continuation #N: its job ring -1 seq S passed its fence before VALID was seen (a reset?); its buffer is
    kept" from the 5,202nd log line on (u61a 30, u62a 75). 183 of them for one job (seq 2145), 133 for seq 2119.
  - Each such record keeps its pool buffer for good (`rc451::at_finish` marks it finished and keeps it; it is freed
    only if a VALID comes later and it is built).
  - og451: "the pool grew by 0 of 4 asked: 1024 buffers ... SHORT (at the cap)" from about 75 s (#308 .. #330); bw451:
    "a submit waits 100 ms for a pool buffer (... pool 1024 all busy)"; wu451 counts to #8192.
  - jt451: 2,491 jobs at 1587.9 s and no job after. The title's submit waits for a buffer that never comes, its frames
    stop, and its watchdog ends it 30 s later.
  - Why so many more than in u61a/u62a is not settled: this run differs by the bake 0453 cuts and by the split
    completion queues (`BC5_0448_CQ_ONE=0`). Either may make the job's fence seen earlier relative to the REWIND hooks
    of the dead images (u58 analysis item 1: `BC5_0451_REWIND_ALL=1` hooks every REWIND, also the ones the CP never
    reaches).
- **Reading:** a record whose job has passed its fence holds nothing the GPU still waits for (the hook sat in that
  job's copy). Keeping its buffer protects nothing and here starved the title. That is a BC5 leak, not the title.
- Stopped there (the order: no second run on this boot). Lean was not run (no CONTINUE screen).

## u64 (built 2026-12-08, not run): u63 + the candidate fix rf451

- **rf451, `mkrf451b.py`** (backend, after mkco451b.py; `BC5_0451_RC_FREE_STALE=1`; normal and lean, off unless
  set): the rc451 poller, at the start of each round under g_mu, frees every record that is finished (its job's fence
  passed) and not built, through the same `free_rec_locked` as a built one. Done in the poller and not in at_finish,
  because the poller builds its due records outside g_mu (a record must not be freed under it). A count line at
  1, 2, 4, 8 ... frees.
- `u64.args` = `u63.args`; `u64.be` = `u63.be` + `mkrf451b.py`.
- **Built:** `d/priv451u64`, backend direct.cpp after mkrf451b.py `730b7672`; **normal `1848695a`, lean `5b86abe7`**,
  rc 0, 0 errors. It carries everything of u63 (co451 included); with `BC5_0451_RC_FREE_STALE` unset it is u63.
- **Disk after:** the superseded `d/priv451u62` and `d/priv451u63` (u64 has all their scripts), exp 0451's `tmp/`
  dry-run files and exp 0442's `hb/` (a KytyPlus source copy and a bc5-mount build of the closed host-build check)
  deleted: **79,997 MiB free (df -h: 79G)**, 1 GiB short of the 80-GB line. What is left above that needs another
  session's word (exp 0448's and 0452's private builds, exp 0446's `wd/`, exp 0439's `k439/`).
- **Proposed u64a** (fresh boot): u64 normal, `u63.words` + `BC5_0451_RC_FREE_STALE=1 BC5_0451_CLEAR_AT_FLIP=1
  BC5_0448_CQ_ONE=0`, 600 s, with `run451u63.sh`. Expect: rf451's count lines, og451 no longer SHORT, the frames past
  80 s; if the gfx hold of u62a comes back, co451 decodes it. If it reaches the CONTINUE screen, lean once.
- BOX-LOCK released at 09:15:38; no emulator running; the boot is still clean (no GPU line).

## u64a (2026-12-08 09:16, the same boot of 08:38, the top's GO): u64 normal with rf451; failed, GPU hang, read

- **Build and words:** `d/priv451u64` normal (`1848695a`), `u63.words` + `BC5_0451_RC_FREE_STALE=1
  BC5_0451_CLEAR_AT_FLIP=1 BC5_0448_CQ_ONE=0` (94 words), 600 s, `run451u63.sh`. The boot had no GPU line (u63a's
  exit 65 is the title's, not a GPU line).
- **The top's per-class count:** it needs code (a rebuild), so it was not built in; counted offline from the logs
  instead. Every "passed its fence before VALID" line in u61a (30), u62a (75), u63a (907) and u64a (39) is for a gfx
  job (ring -1); none for a compute ring. In u63a all 907 fall in one 10-s window (jt451 1577.9-1587.9 s, about
  70-80 s, where the title's async compute starts); u64a's 39 also fall in one window. So the count varies from
  run to run with the same words and binaries of the same base (u63a 907, u64a 39). The split queue and the cuts are
  not told apart by this.
- **Result: failed, GPU hang, the box went down.**
  - Frames: loading art at 30 fps (screenshots `~/bc5-data/priv/t4/091637/t30.png`, `t60.png`, for the maintainer,
    not in git); not the CONTINUE screen. ls451: frames to 2,935, the last change about 94 s after the first content
    frame (u63a 74 s, u62a about 112 s, u61a 80 s).
  - BC5's job timeout (cn451, then wg451's record) at 09:18:24-30.
  - Kernel, the whole sequence (`journalctl -t kernel --since 09:18:00 --until 09:19:05`): at 09:18:32 the devcoredump,
    then gfx_0.0.0 timeout (signaled 44191, emitted 44194; thread bc5-cq5, a split completion queue), ring reset
    failed, GPU reset begin, gpu-watch's emergency sync and crash. No compute ring timed out first (u61a and u62a had
    one). The box was back at 09:19:02 (boot 02e7c653).
  - Records: devcoredump `20261208-091832-devcd1.txt`, pstore `1796717913`; faults `wg451-20261208-091830-34698.txt`
    (with co451), `gp451-`, `cx451-`, `wv451-`, `mo451-20261208-0918*-34698*`, `quick-34698.txt`; log `u64a.log.zst`;
    kernel stream `u64a.kern.txt`.
- **rf451:** og451 never SHORT (the pool did not run out); no rf451 free line was printed, so the fix did not act in
  this run (only 39 stale records). Its effect is untested.
- **Where the CP held (wg451, co451):**
  - IB1 in the title's memory: an in-place piece (252) of gfx job #3018, fully fetched (BUFSZ 0). pm451: job 3006 ran
    368 of its marks; jobs 3018, 3024 and 3026 have no marks (all in place), so the hold is inside job 3018's in-place
    pieces, not in an rc451 continuation as in u62a.
  - CP_BUSY_STAT: COHER_CNT_NEQ_ZERO, GFX_CONTEXT_BUSY, EOP_DONE_BUSY, CE_PARSING_PACKETS. GRBM_STATUS: GE, SX, SPI,
    SC, PA busy; DB_CLEAN and CB_CLEAN set. CP_STALLED_STAT1 ME has active CE/DE buffer flags. As u62a.
  - co451's registers (field names from umr's gc_10_1_0.reg): CP_COHER_CNTL 0x04000000 = DB_ACTION_ENA (bit 26) only;
    CP_COHER_SIZE 0xfffffffe, SIZE_HI 0xff, BASE 1 (a full-range sync); CP_COHER_STATUS 0 (STATUS bit 31 clear);
    CP_ME_COHER_* 0; GE_STATUS 0; GCR_CMD_STATUS 0x00318030; GRBM_STATUS_SE0/1 0x2d000006.
  - co451's decode: "the IB1 is in no region BC5 knows the length of": it covered the pool and slot IBs only, not a
    piece run in place in guest memory. The next catcher change: take the region from wg451's slot pieces (src, n,
    in place) when IB1 is guest memory.
- **Reading:** the hold is the same kind as u62a (a gfx draw segment, coherence count not zero, GE busy, no wait
  packet), now in an in-place piece. The last coherence request the CP took was a DB-only, full-range one. Not yet a
  named cause, so no fix from it.
- Stopped (a hang: no second run). BOX-LOCK released after the reboot; the quick dump's extra list restored by hand
  (the runner died with the box); 78,424 MiB free.

## u65 (built 2026-12-08 09:22-09:33, the top's GO, the boot of 09:19:02)

- **Disk** (the top's word: exp 0448's private build dirs that no undo kit references). Checked first: the undo
  scripts (`~/bc5-work/*/undo*.sh`, `*/*/undo*.sh`) and the bake kits name no `exp0448/d/` dir. They restore from
  the `*.before-*` copies. `exp0448/d/priv448frw` is named only by its own swap and chain scripts. `priv448frs9` is
  named only by exp 0451's kit u1 chain (`bake0451u1-kit/u451chain.sh`), which is not an undo kit; bake 0453
  supersedes it.
  - Deleted: `exp0448/d/priv448frw` (577 MB), `priv448frs9` (585 MB), `betest` and `betest-f4` (42 MB each). They gave
    back almost nothing (78,423 -> 78,960 MiB): btrfs, the build dirs share extents with their sources (reflinked
    copies).
  - Also deleted: exp 0451's superseded `d/priv451u64` (u65 has all of it). zstd'd: exp 0451's fault files over 5 MB
    older than an hour (`~/bc5-data/captures/faults/*451-*`).
  - Free before the build: 79,810 MiB (78 GiB). **The 80-GB line for builds was not reached.** I built u65 anyway
    in place of u64, so the build did not lower the free space from where it stood at the GO (77 GB). After the build:
    79,379 MiB. What is left above the line needs other sessions' data (exp 0446 `wd/`, exp 0452's builds, exp 0439's
    `k439/`).
  - Untouched: shared builds, `*.before-*` binaries, saves, the package cache.
- **Additions** (backend, after mkrf451b.py; rf451 stays):
  - **`mkci451b.py`:**
    - Under co451's word, the region may also be a piece BC5 ran in place (wg451's slot pieces: guest source,
      dwords, in-place flag). SURFACE_SYNC is named and decoded with CP_COHER_CNTL's bits.
    - New word `BC5_0451_COHER_LAST=1` (the top's (a)): the last 12 ACQUIRE_MEM / SURFACE_SYNC / EVENT_WRITE /
      RELEASE_MEM packets before the fetch point, and the last DB-flush event (type 0x2a, 0x2b or 0x2c).
  - **`mkkw451b.py`, `BC5_0451_STALE_WHY=1`** (the top's (b)): per stale continuation, the record (nest, root built
    or not, age, polls, VALID now) and the packet in front of its REWIND. That is a RELEASE_MEM (label, data, label
    now) or a WAIT_REG_MEM (address, reference, value now), else raw. There is a count by nest at powers of two.
- **Build** `d/priv451u65`: `u65.be` = `u64.be` + `mkci451b.py mkkw451b.py`; backend direct.cpp `1629234b`.
  **Normal `599262e8`, lean `eba02afd`**, rc 0, 0 errors. `u65.words` = `u63.words` + `BC5_0451_COHER_LAST=1
  BC5_0451_STALE_WHY=1`.

## u65a (2026-12-08 09:34, the clean boot of 09:19:02): failed, GPU hang, read

- **Run:**
  - `d/priv451u65` normal, `u65.words` + `BC5_0451_RC_FREE_STALE=1 BC5_0451_CLEAR_AT_FLIP=1 BC5_0448_CQ_ONE=0`
    (96 words), 600 s, `run451u63.sh`.
  - Loading art at 30 fps; screenshots `~/bc5-data/priv/t4/093419/t30.png`, `t60.png`, for the maintainer.
  - The frames stopped about 66 s after the first content frame (2,091 frames). BC5's job timeout (cn451) and
    record (wg451) came at 09:35:37-43.
- **Kernel, the whole sequence** (`journalctl -t kernel --since 09:35:30`), all at 09:35:46, every line from bc5-cq5:
  - comp_1.0.1 timed out (signaled 4, emitted 6); its reset succeeded ("device wedged, but no recovery needed").
  - comp_1.3.0 timed out (6/8); its reset succeeded.
  - comp_1.1.0 timed out (36/38); its reset FAILED, then GPU reset begin and gpu-watch's sync and crash.
  - The box was back at 09:36:16.
  - Records: devcoredump `20261208-093546-devcd1.txt`, pstore `1796718947`, faults `*-20261208-0935*-8595*`
    (wg451 with co451/ci451, gp451, cx451, wv451, mo451), `quick-8595.txt`; log `u65a.log.zst`; kernel stream
    `u65a.kern.txt`.
- **Stale continuations: none in this run** (0 "passed its fence", 0 kw451 lines). rf451 never acted, so (b) had
  nothing to show. The burst does not come in every run: u63a 907, u64a 39, u65a 0.
- **Where the gfx CP stood (wg451, co451, ci451):**
  - IB1 in the title's memory, in-place piece 29 of gfx job #2177 (1,456 dwords): 912 dwords left to fetch, so the
    fetch point is dword 544. This time CP_BUSY_STAT shows only CE_PARSING_PACKETS (no COHER_CNT_NEQ_ZERO).
    GRBM_STATUS shows TA and SPI busy, with GE, PA and SC idle. The compute side failed first. This is the u61a/u62a
    picture, not u64a's.
  - The piece up to the fetch point holds 7 ACQUIRE_MEM, 3 EVENT_WRITE, 5 RELEASE_MEM, 5 waits, 5 dispatches and 40
    draws (mostly DRAW_INDIRECT).
    - The last coherence packets before the fetch point: ACQUIRE_MEMs with GCR_CNTL 0x20380/0x20381 (GLK_INV,
      GLV_INV, GL1_INV, SEQ 2) over size 0. Then EVENT_WRITEs of types 0x0f, 0x11, 0x07 (index 4).
    - Two ranged ACQUIRE_MEMs: GCR 0x101, then 0x2d288 (GL2_INV, GL2_WB, GL1_INV, GLK_INV, ranged GL2).
  - No DB-flush event (0x2a-0x2c) in the piece before the fetch point.
  - CP_COHER_CNTL now reads 0x02000000 (CB_ACTION_ENA) over a 0x8000 range, not u64a's DB-only full range. So the
    CP_COHER registers hold the last sync of any client and are not a reliable sign of the held packet.
- **To check (not proven, no fix written):** in this in-place piece the title's RELEASE_MEMs to its trace label
  alternate their address-high dword between 0x10 and 0x11 (bit 32). The waits are on the 0x10 form. One ACQUIRE_MEM
  has BASE_HI 1. One SET_BASE gives a draw-argument base whose 0x11 form BC5's process cannot read.
  - If the title addresses the same memory through a second alias at +4 GiB, and BC5 maps no such alias on the GPU,
    then those releases land on PRT pages (`BC5_0439_VA_DEFER=4`) with no fault. A wait on the 0x10 label would then
    never be met.
  - It needs a check against the title's mappings (which guest ranges above 0x11_0000_0000 the title maps), not a fix
    yet. The words were read from the title's memory at the record and may already hold the next frame's commands.
- Stopped (a hang: no second run). BOX-LOCK released; the extra register list restored; 78,715 MiB free.

## The 0x11 alias lead, checked offline (2026-12-08 ~09:50, the top's order: read-only, no run, no build)

1. **What the title maps on the GPU above 0x10_0000_0000 (u65a log, al451 lines).** Its direct memory is one memfd
   imported at VA = 0x10_0000_0000 + memfd offset, in two maps: 0x10_0000_0000 + 0x4000_0000, and 0x10_4c90_0000 +
   0x3370_0000 (up to 0x10_8000_0000). The trace label 0x10_55c0_02a0 is memfd offset 0x55c0_02a0. No 0x11_xxxx_xxxx
   address appears in the u65a log at all: BC5 maps nothing there, and the title asked for nothing there.
2. **The 0x11 high dword is not what the GPU ran.**
   - lp451's dumps are pieces whose marks ran, read at the stall: u58R-u65a, 47 RELEASE_MEMs. Every address-high
     dword is 0x10, or 0x02 for the flip labels at 0x2_0005_0000. None is 0x11.
   - The 0x11 forms come only from co451's u65a decode of in-place piece 29 of job #2177. That decode reads the
     title's memory at the record. Those words release 0x1e9..0x1eb and wait for 0x1ec on the trace label. At the same
     record the label reads 0xa1, and every job in flight waits for 0xa2..0xa6 on it (gp451, 204 lines). So the
     words at that address belong to another submission: the title had already reused the command memory of that
     in-place piece. Their 0x11 high dwords, and the data-high 1 beside one of them, are not a live address.
   - The u64a record has no decode of its in-place piece (co451 v1), and u62a held in a continuation copy, so no same
     piece can be compared across runs.
3. **The PS5 and +4 GiB:** nothing in our notes or in public sources gives the PS5 GPU an alias at +4 GiB (bit 32).
   The nearest notes are about bits 40-47. F92: seven of the second title's fault addresses carried junk in bits 40-47
   over a valid 40-bit address; RPCSX gives each process a 2^40 window (`rpcsx/gpu/Device.cpp`, e8ae148).
   F110: the second title's 0x80-tagged code pointers; mapping the code again under the tag stopped the fault but hung.
   0x11_xxxx_xxxx is plain direct memory in the second title's runs (F156: an image at 0x11_4c6c_0000).
4. **History:** HANDOFF and RUNS.md have no "second alias", +4 GiB or 0x11 high-dword finding. The F92/F110 tag work
   (bits 40-47) is the only related row.
- **Verdict:** not a real alias, so no u66 fix.
- **What it shows instead:** co451's in-place decode reads the title's current words, not those the CP fetched. Here
  they had already been rewritten.
  - Catcher fix for a later build: keep a checksum of each in-place piece at submit and say at the record whether
    the words still match (pk451's stale-copy rule).
  - Open question, not proven: the title reused the command memory of an in-place piece that was still in flight.
    Did BC5 signal that work done early (cf451 clears flip labels at the flip's queueing, not at copy-done)? Or is the
    reuse the title's normal ring of command memory, behind waits that BC5 runs late?

## u66 (prepared on the laptop, 2026-12-08; not built, not run: the second title's series has the box)

u66 = u65 + three items, each behind its own word. Test-applied on laptop copies of `d/priv451u65`'s sources
(direct.cpp, bc5LleAgc.cpp, videoOut.cpp): every anchor matched once; the compile check comes with the box build.
- **(1) cs451, `mkcs451b.py` (backend direct.cpp), `BC5_0451_INPLACE_SUM=1`** (needs `BC5_0451_ME_WHERE=1`):
  - At wg451's at_submit each in-place piece gets an FNV-1a sum of its dwords.
  - At the record (bc5_wg451_where) every kept slot's in-place pieces are summed again. A changed piece gets one line:
    the slot, the job (gp #, kernel seq, ring, gfx or compute, age) and the piece, plus the job's fence state, read
    with a zero-timeout fence query (passed, IN FLIGHT, not sent, no fence).
  - A summary counts pieces changed in flight, changed after the fence (normal reuse) and unchanged.
  - Not covered: pieces reached only through rc451 continuations.
- **(2) cf451's mode, `mkcf451v.py` (videoOut.cpp) + `mkcf451m.py` (unit), the word `BC5_0451_CLEAR_AT_FLIP`:**
  - unset or 0: copy-recorded, exp 0070 (WaitFlipCopied);
  - 1: queue-time, cf451 as in u61-u65;
  - 2: done-time, new. bc5-flipdone waits in `FlipQueue::Bc5WaitCompleted` until no request of the buffer is
    Reserved or Recording, i.e. until `FlipQueue::Complete` (VideoOutDriver::CompleteFlip) has run: the copy's GPU
    work is finished.
  - The console's rule (docs/console-vs-host.md section 1, from shadPS4's and KytyPlus's VideoOut): the label returns
    to 0 when the flip is done, and only then may the title render into the buffer again. The presenter's copy is the
    last reader of the guest buffer, so its completion is the earliest point that keeps that guarantee.
  - Risk: the later point, the shown flip (`BC5_0451_FLIP_SHOWN`, run q4, F955), hung the gfx ring. Mode 2 can meet
    the u58-u60 cycle if the copy's GPU work queues behind a job that waits on the label. Normal builds print a line
    for a wait of 500 ms or more; the 10-s line counts the done-time clears.
- **(3) ps451, `mkps451h.py` (unit, normal only), `BC5_0451_POST_GAP=1`:**
  - Every fence pushed to a completion queue gets an id. A post takes the id and queue of its thread's last pushed
    fence (its job).
  - When the post runs, it is counted per queue: EARLY (that fence not yet retired; its fence on the same queue or on
    another one), or by its gap after the retirement (<0.1, <1, <10, >=10 ms), job too old, or no job.
  - The first 16 early posts get a line each, then every power of two. The buckets come every 10 s with lz451.
- **Lists, made on the box at the GO:**
  - `u66.args` = `u65.args` + `src/graphics/presentation/videoOut.cpp=mkcf451v.py` and, after mkcf451h.py,
    `src/libs/bc5LleAgc.cpp=mkcf451m.py` then `mkps451h.py`;
  - `u66.be` = `u65.be` with `mkcs451b.py` before `mkrk451x.py` (which stays last);
  - `u66.words` = `u65.words` + `BC5_0451_INPLACE_SUM=1 BC5_0451_POST_GAP=1`.
  - Run u66a: `BC5_0451_RC_FREE_STALE=1 BC5_0448_CQ_ONE=0 BC5_0451_CLEAR_AT_FLIP=2`.

## u66 built and u66a (2026-12-08 09:53-10:03, the top's GO, the clean boot 5e391cf6): failed, GPU hang, box down

- **Build:** `d/priv451u66`: normal `abf5a852`, lean `309b3bb0`; rc 0, no errors. The new scripts are appended at
  the end of each list (the order test-applied on the laptop). 88 GB free.
- **u66a:** normal, 600 s, `u66.words` (95) + `BC5_0451_CLEAR_AT_FLIP=2 BC5_0448_CQ_ONE=0 BC5_0451_RC_FREE_STALE=1`.
  Started 10:00:41.
- **Result:**
  - Frames ran for about 80 s, as in u58-u65.
  - The kernel lines, all at 10:02:16:
    - gfx_0.0.0 timed out first (signaled 29182, emitted 29184; thread bc5-cq13);
    - its reset was reported as succeeded ("device wedged"), then a gfxhub CPG page fault came at 0xfe0011000;
    - then a second gfx reset failed, gpu-watch synced and crashed the kernel, and the box was back at 10:02:57.
  - Records:
    - faults `wg451-20261208-100203-33797.txt`, `mo451-20261208-100200-33797-1.txt`, `cx451-`/`wv451-20261208-100158-33797-0.txt`;
    - devcoredump `20261208-100216-devcd1.txt`;
    - log `u66a.log.zst`, kernel stream `u66a.kern.txt`.
  - The quick dump's extra register list was restored by hand.
- **The catchers:**
  - **cs451:** 30 kept slots with in-place pieces, 120 pieces. 0 changed while their job was in flight, 0 changed
    after the fence, all unchanged. So at this record the title had not rewritten any in-place command memory: the
    reuse that motivated u66 did not occur.
  - **ps451:** 0 early posts on every queue (cq0 10,077 posts: 3,236 under 0.1 ms after the fence, 5,458 at 10 ms
    or more; cq3, cq5 and cq7 all under 0.1 ms). No post ran before its job's fence.
  - **cf451m (done-time):** 2,021 labels were cleared once the copy completed. Two waits of 500 ms or more (buffer 1,
    then buffer 0), each with 2 GPU-EOP requests queued, came just before the stall: the copy did not complete.
- **So:** item (3)'s theory, completion signalled early, has no support in this run. Item (1)'s reuse was not seen.
  The done-time clear met the copy-completion wait as the stall began; the stop time is unchanged from queue-time
  (u61-u65). No A/B and no lean run: there was a hang, and the boot is spent.

## u66a analysis (2026-12-08 ~10:30, read-only reads of the u66a records; no run, no build)

Read: `u66a.log.zst` (pm451, lp451, cf451m, ls451, jt451), `u66a.kern.txt`, the previous boot's kernel lines
(`journalctl -b -1 -t kernel --since 10:02:16`), the KytyPlus flip path (`src/graphics/host_gpu/renderer/sync.cpp`,
`graphicsRun.cpp`, `videoOut.cpp` at `f266548` + u66's patches).

**1. The u58-u60 cycle formed, closed by the done-time clear (question 3).**
- **The GPU:** gfx job 2082 (BC5 seq 2026, gfx ring -1, kernel ring gfx_0.0.0) ran 282 of its 16,140 marks, in title
  order up to continuation 28 piece 271 = title order #450 (44 dwords). The next piece's mark (#465, the trace-label
  release and the REWIND) never ran. Job 2087 (seq 2027) ran none. This is u60a's stop to the piece: piece 271,
  #450, 282 marks.
- **What #450 waits for (lp451):** `+3 op 0x93` WAIT_REG_MEM64, function 3 (equal), memory, address 0x2_0005_0008 =
  buffer 1's flip label, reference 0. The same job sets that label later (#467 +96, RELEASE_MEM event 0x4 to
  0x2_0005_0008 data 1): the title waits until buffer 1's previous flip is done before it draws into buffer 1 again.
- **Who clears it:** with `CLEAR_AT_FLIP=2`, bc5-flipdone clears buffer 1's label only after `FlipQueue::Complete` of
  buffer 1's request. cf451m #1: "the done-time clear of buffer 1 waits 500 ms or more ... 2 GPU-EOP requests queued",
  logged before BC5's 2-s timeout of seq 2026. At the stall bc5-flipdone sits in a futex wait (the cond var of
  Bc5WaitCompleted).
- **Who completes the copy:** `Complete` is called from the host renderer's end-of-pipe signal of the presenter's copy
  (sync.cpp `EndOfPipeCompletion::Flip`, `DeferPriorityOperation`). That copy is a Vulkan command buffer on RADV's
  graphics queue. RADV gives gfx1013 no compute queue, so the copy goes to the same kernel ring gfx_0.0.0 as BC5's gfx
  jobs. At the stall kyty-gpu sits in `drm_syncobj_array_wait_timeout`: it waits for that copy's fence.
- **The chain:** job 2082 (gfx_0.0.0, #450) waits for label 0x2_0005_0008 == 0 -> bc5-flipdone's clear of buffer 1
  waits for Complete -> Complete waits for the presenter's copy fence -> the copy is queued on gfx_0.0.0 behind job
  2082 (the ring is FIFO; it also reads the guest buffer the title's jobs write). A cycle by construction. The kernel
  had 2 jobs emitted and not signalled (29182/29184). Which two (2026 and 2027, or 2026 and the copy) is not on the
  record; either way the copy cannot finish before 2082.
- cf451m #2 (buffer 0, at the end) is the same wait, after the stop.

**2. Where the CP held (question 4):** in the title's flip-label wait (#450), the u58/u60a family, not u62a (#157, an
rc451 continuation, COHER_CNT_NEQ_ZERO), not u64a (an in-place piece, coherence count, DB-only sync) and not u65a
(compute rings timed out first, in-place piece 29). lp451's last-run piece in u64a and u65a has no 0x93 wait.

**3. The vmid-0 CPG page fault at 0xfe0011000: an after-effect.**
- It came at 10:02:16, after "Ring gfx_0.0.0 reset succeeded" and "device wedged". The hold began at least 10 s
  earlier (BC5's 2-s timeout of seq 2026 at 10:01:58, the kernel's 10-s lockup timeout at 10:02:16).
- The address is in the title's 0xfe0_0xxx_xxxx window: job 2082's root writes 0xfe00003e0 and 0xfe00007e0
  (WRITE_DATA) and an ATOMIC_MEM at 0xfe0040060, in the process VM. A CPG write (RW 1) there under vmid 0 (the
  kernel's VM, WALKER_ERROR, MAPPING_ERROR) means the CP ran one of the title's packets without the process VM, after
  the per-queue reset. `TODO(verify)`: which packet; the devcoredump `20261208-100216-devcd1.txt` was not decoded.
- The same seqs (29182/29184) timed out again at 10:02:26, that reset failed, then GPU reset and gpu-watch's crash.
  u60a had the same second timeout after a "succeeded" reset. So the ring reset never clears this hold: the waiting
  job is re-run and waits again.

**4. Constant across u63a, u64a, u65a and u66a (question 5):**
- The stop comes in the same window, 66-94 s after the first content frame (u63a 74, u64a 94, u65a 66, u66a about 80),
  on the 30-fps loading art, where the title's async compute starts (u63a's stale burst at 70-80 s).
- BC5's gfx job is held 2 s before any kernel line, and the kernel names a completion-queue thread.
- The holding place differs every time: rc451 pool exhausted (u63a), a draw segment with the coherence count up
  (u64a), compute rings first (u65a), the flip-label cycle (u66a). u66a's catchers rule out two causes for this run:
  no in-place command words changed (cs451) and no post ran before its fence (ps451).
- The words common to all four: `CQ_ONE=0`, `CLEAR_AT_FLIP>=1`, the bake 0453 cuts; u62a (one queue) and u61a stopped
  in the same window too, so the split queue is not the constant.

**5. Proposal for u67 (fixes first):**
- **Drop `CLEAR_AT_FLIP=2`.** As built it must deadlock whenever the title waits on a label before the copy of that
  buffer has finished, because the copy shares gfx_0.0.0 with the waiting job. Go back to `=1` (queue-time) for u67.
- **Fix candidates, each behind a word:**
  - (a) `BC5_0451_COPY_OFF_GFX`: run the presenter's copy of a guest buffer on a ring the title's jobs do not use
    (one of the ten pinned compute rings, or SDMA), so done-time can be faithful (label 0 at copy-done, as the
    console's display engine does it without the gfx ring). It moves toward the direct-display target.
  - (b) A run-time situation handler for mode 2: if the done-time wait for buffer N passes a bound and a gfx job in
    flight is held at a wait on buffer N's label (the CP's IB1 piece, as lp451 finds it), clear at once (queue-time
    for that flip) and count it.
- **Catchers:** at the record, list the presenter copies not yet complete (request id, buffer, Vulkan submit time,
  kyty-gpu's wait start) next to BC5's gfx seqs, so the ring order of copy vs title job is on the record. Decode the
  CP's packet in the devcoredump for the vmid-0 fault.
- **For the u64a/u65a family:** cs451 and ps451 found nothing in u66a; keep cs451 (cheap, it covers the in-place
  reuse question in a stop of that family) and take ps451 out after one more run without an early post.

## u67 (prepared on the laptop, 2026-12-08; not built, not run: another series has the box)

u67 = u66 + the u66a analysis's items, each behind its own word (fixes first). Test-applied on laptop copies of
`d/priv451u66`'s sources as the previous step left them (u66's direct.cpp, bc5LleAgc.cpp, videoOut.cpp after u66's
scripts), in the build order below: every anchor matched once. The compile check comes with the box build.

**(a) xg451, `BC5_0451_COPY_OFF_GFX=1` (lean too): the presenter's copy off gfx_0.0.0, through exp 0452's direct
display.**
- **Choice:** exp 0452's pieces, not a copy of BC5's own on a compute ring. They apply to this tree (two re-anchors,
  below), they already ran on the first and second titles (exp 0452 RUNS, emu3-emu6, the ten-ring module), and they are
  the standing target (direct display, no Vulkan in the frame's path).
- **What the word turns on** (`mkxg451w.py` makes it imply exp 0452's four words; each of those alone works as in
  exp 0452):
  - way 1 (`KYTY_BC5_WL_PRESENT`): the guest's display buffer goes to KWin as a linux-dmabuf `wl_buffer`;
  - option C (`KYTY_BC5_WL_COPY`, vc452): each flip one SDMA copy of the guest buffer into a VRAM BO, on
    `AMDGPU_HW_IP_DMA` ring 0 in the presenter's own amdgpu context (`bc5::display::VramCopy`), never on gfx_0.0.0.
    KWin scans the VRAM BO out (exp 0452 set C: 0.6 ms a 4K copy, zero_copy 95-100 %);
  - the latch rule (`KYTY_BC5_WL_LATCH`, wl452l) and the copied rule (`KYTY_BC5_WL_WAITCOPY`, wc452): the guest buffer
    is held from Prepare to the end of its SDMA copy.
- **New here, `mkxg451v.py`:**
  - A direct-display flip records no Vulkan work, yet KytyPlus still flushes a command buffer for its preparation to
    RADV's graphics queue, and calls `FlipQueue::Complete` only when that fence signals (`graphicsRun.cpp`
    `CommandProcessor::Flip` / `PrepareCpuFlip`: `DeferPriorityOperation` after `Flush`, as u66a's analysis read
    `sync.cpp`; read here in the laptop reference checkout, `TODO(verify)` at the box's `f266548`).
  - So without more, way 1 would still tie both the commit (Flip takes only a Ready front) and the done-time clear
    (Bc5WaitCompleted waits while Recording) to gfx_0.0.0: the u66a cycle again.
  - With the word such a flip is Ready at its Prepare. Its later Complete is a no-op: the id is kept in `m_xg_early`
    until then.
  - `Bc5WaitCompleted` (u66's done-time wait) now also waits for wc452's hold. So with `CLEAR_AT_FLIP=2` the label is
    cleared at the end of the SDMA copy, off the ring.
- **Still on gfx_0.0.0, counted by wl452's own lines:**
  - flips that fall back to the Vulkan path (a compressed surface, a refused buffer, no Wayland window), the menu and
    blank frames;
  - way A's fallback (no free VRAM BO within 20 ms), whose buffer waits for KWin's composite.
  - (b) covers these.
- **Re-anchoring:** `dd451/apply_wl451.py` is exp 0452's `src/apply_wl452.py` (exp/0452 `fdc54a98`) with two changes,
  stated in its header:
  - a fifth pending-count site, fr451's `Bc5WaitRoom`, which now also counts the committed flips;
  - wc452's WaitCopied anchor ends at wc451's block.
- **Copied unchanged from exp 0452** (`fdc54a98`): `dd451/bc5/wl_present.hpp`, `dd451/bc5LleAgc-wl452.inc`, and
  `dd451/build0452.py` (exp 0438's `build0438.py` plus `EXTRA_CFLAG`/`EXTRA_LINK`).

**(b) fb451, `BC5_0451_FLIP_CYCLE_BREAK=1` (lean too): the situation handler for the done-time clear.**
- `mkfb451m.py` (unit): with `CLEAR_AT_FLIP=2`, bc5-flipdone waits in 10-ms slices
  (`Bc5VideoOutWaitFlipCompletedFor`, mkxg451v.py).
- After 50 ms it asks `bc5_fb451_held` (`mkfb451b.py`, backend): is a gfx job older than 50 ms held right now at a
  memory wait on this buffer's flip label?
- The answer comes from pm451's GPU marks. The newest mark the GPU wrote names the piece the CP is in; that piece is
  scanned for a WAIT_REG_MEM/WAIT_REG_MEM64 on the label whose test fails on the label's present value. This is
  u66a's #450 test, made at run time.
- If held, the label is cleared at once, with one line naming the job, seq, piece and wait (the first 16, then each
  power of two). The 10-s line counts the breaks and the 500-ms waits with no held job seen.
- Without pm451's marks (`BC5_0451_PIECE_MARK=1` with `BC5_0451_REWIND_CONT=1`) it says once that it cannot see the
  CP, and the wait goes on as in u66.
- Run-time state only; no title id.

**(c) Catchers.**
- **pc451, `BC5_0451_COPY_LIST=1`** (normal only; needs `BC5_0451_ME_WHERE=1`). In wg451's record, on one monotonic
  clock:
  - the presenter's flips not yet complete (`bc5_pc451_vo`, mkxg451v.py): state, path (Vulkan copy, direct display,
    not recorded), time since Prepare;
  - the guest buffers still held for an SDMA copy or KWin, the committed flips waiting for their latch, the
    early-ready ids;
  - BC5's last 16 gfx jobs (`bc5_pc451_gfx`, mkfb451b.py): job, seq, ring, submit time, marks run, newest mark's
    piece.
  - Not covered: kyty-gpu's own fence wait start (in the renderer, not patched).
- **dcp451, `cp451/dcp451.py`** (offline, on the laptop or the box; its inputs and output stay private). For one
  devcoredump it prints:
  - the timed-out ring and the page-fault block, with the status register split into its fields;
  - CP_IB1/IB2 base, size and fetch position;
  - in each IB the dump holds, the packets around the fetch position, marked FETCH, ME and PFP (header-dump matches);
  - an IB the dump lacks (an IB2, i.e. a BC5 piece), by address, for lookup in wg451/lp451.
- Checked on the laptop copy of the 2026-11-09 dump. There the newest ME header-dump entry is the last one printed,
  and it matched the FETCH packet. `TODO(verify)` on more dumps.
- **The u66a dump `20261208-100216-devcd1.txt` is not on the laptop: it is run on the box.**
- **cs451 stays in the run words; ps451's word `BC5_0451_POST_GAP=1` leaves them** (its code stays).

**Build (`build451y.sh`, as `build451x.sh`).**
- An argument `@wl452` runs `dd451/apply_wl451.py` on the build root at its place in the list. The tree's
  `src/CMakeLists.txt` is copied in first, as exp 0452's `emu_wl452.sh` did; the build does not use it.
- The emulator units are compiled with `dd451/build0452.py`, with `-DBC5_WL_PRESENT_BUILD=1 -I$WLI`, and linked with
  `$WLA` and libwayland-client.
- `WLA`: exp 0452's presenter archive with VramCopy (emu6's `wl/libbc5_display_wl.a`). `WLI`: its kit's
  `src/backend/include`.
- The script prints the md5 of `exp0448/frs9/build0438.py` beside the copy's. If the base `build0438.py` is not exp
  0438's (`3fe0aaca` + the two additions), stop and port the additions to it.

**Lists, made on the box at the GO.**
- `u67.args` = `u66.args` + `@wl452` + `src/bc5/wl_present.hpp=mkxg451w.py` +
  `src/graphics/presentation/videoOut.cpp=mkxg451v.py` + `src/libs/bc5LleAgc.cpp=mkfb451m.py` (the order
  test-applied).
- `u67.be` = `u66.be` with `mkfb451b.py` before `mkrk451x.py`, which stays last.
- `u67.words` = `u66.words` - `BC5_0451_POST_GAP=1` + `BC5_0451_COPY_LIST=1`. Check that it holds
  `BC5_0451_PIECE_MARK=1 BC5_0451_REWIND_CONT=1 BC5_0451_ME_WHERE=1`.
- **Run u67a** (normal, 600 s, a clean boot): `u67.words` + `BC5_0451_CLEAR_AT_FLIP=2 BC5_0451_COPY_OFF_GFX=1
  BC5_0451_FLIP_CYCLE_BREAK=1 BC5_0448_CQ_ONE=0 BC5_0451_RC_FREE_STALE=1`.
- **Run u67b**, on the same boot only if u67a plays to its end: the same words with `BC5_0451_CLEAR_AT_FLIP=1`.
- **Read first in the log:**
  - xg451's word line, and wl452's "surface ... wrapped" and option C lines (that way 1 really took the flips);
  - wl452's fallback and way-A counts;
  - fb451's breaks;
  - the vc452 copy times (`KYTY_BC5_WL_COPY_LOG=1` may be added).

**Risks.**
- The compile is unchecked.
- If SDL gives no Wayland window, or the title's display surface is compressed at its flip, the copy stays on the
  Vulkan path and (a) does nothing; the log says so.
- KytyPlus still submits the empty preparation command buffer behind the title's job. Its priority-operation thread
  still waits for that fence, and so do later Vulkan-path completions.
- fb451's clear can come before the presenter has read the buffer: a torn frame.
- At 50 ms, a hold that is only slow (a commit window plus the latch, about 2 refreshes) can be broken early. The
  count line shows how often.
- exp 0452's second title had a cold-cache stall under way 1 (C2, 120 s; not explained).

## u67 built and u67a (2026-12-08 10:40-10:52, the top's GO, the clean boot 4d111211 of 10:26): failed, compute ring timeout, box up

- **Box files checked:**
  - exp 0452 emu6's presenter archive `exp0452/emu6/out/wl/libbc5_display_wl.a` (`c346bdbd`, VramCopy in it); its
    include dir is `emu6/kit/src/backend/include`.
  - `exp0448/frs9/build0438.py` is `5dfb35d8`. It is exp 0438's `build0438.py` without the final link-memory wait
    (the only diff), so `dd451/build0452.py` adds just that wait (MemAvailable under 4 GiB) beside the two additions.
  - `u66.words` holds PIECE_MARK, REWIND_CONT, ME_WHERE, INPLACE_SUM and POST_GAP.
  - The laptop copies of u66's three sources are byte-equal to `d/priv451u66`'s (unit `346f15c9`, videoOut
    `db75bf0d`, direct.cpp `11932b84`).
- **Build:** `d/priv451u67`, `build451y.sh` with `u67.args` (107), `u67.be` (51, mkfb451b.py appended last; in u66.be
  mkcs451b.py, not mkrk451x.py, is last), and WLA/WLI as above.
  - Each new script produced the md5 of the laptop test-apply: wl_present.hpp `bdd6ec5f`, videoOut `04c42ee9`, unit
    `b01ba67a`, direct.cpp `738056be`.
  - The backend reference matched the shared member (`c71682a4`); the archive is `7e550258`, 0 warnings.
  - Normal `0000d11a`, lean `cbc5cb63`: rc 0, 0 errors, 71/72 warnings (as u66), libwayland-client linked.
  - Both builds carry the new words (lean without COPY_LIST). 89 GB free after.
- **u67a:** normal, 600 s, `u67.words` (95) + `BC5_0451_CLEAR_AT_FLIP=2 BC5_0451_COPY_OFF_GFX=1
  BC5_0451_FLIP_CYCLE_BREAK=1 BC5_0448_CQ_ONE=0 BC5_0451_RC_FREE_STALE=1`, by `run451u63.sh`. Started 10:48:32.
- **(a) engaged:**
  - "presenter up: subsurface of SDL's window, 1920x1080"; option C on.
  - The surface 3840x2160 XB24, modifier `0x0200000000801b02`, was wrapped with a pool of 3 VRAM BOs.
  - Every flip was zero_copy, with 0 composited, 0 Vulkan fallback flips, 0 way-A flips and 0 pool waits.
  - wc452 freed every buffer by its SDMA copy.
  - The latch rule completed flips by the previous buffer's release (599 of 600).
  - The surface was uncompressed at its flips (no fallback counted).
- **The flip cycle did not form:**
  - cf451m cleared all 1,629 labels at done-time (= the SDMA copy's end).
  - No done-time wait reached 500 ms, and fb451 broke none (0 breaks, 0 long waits).
  - ev451: 1,627 posts at once, 2 ordered.
- **The stop:**
  - Frames on the loading art (t30 black, t60 the loading art; screenshots to the maintainer, not in git) stopped
    at about 10:50:05, about 93 s after the start: the u63a-u66a window.
  - BC5 saw every ring's newest job completed about 30.6 s before the end, and timed out no job (jt451).
  - The kernel: `comp_1.1.0 timeout, signaled seq=45758, emitted seq=45759` at 10:50:14. The ring reset succeeded
    ("device wedged, but no recovery needed"); gpu-watch disarmed; the box stayed up. No gfx line, no page fault.
  - At 10:50:36 the title's own null write (rip in its own code, address 0, about 30 s after the frames stopped, the
    u58 kind A) ended it: exit 65.
  - No BC5 fault record (no BC5 timeout).
  - Records: `u67a.log.zst`, `u67a.kern.txt`, devcoredump `20261208-105015-devcd1.txt`, `priv/t4/104832`.
- **The devcoredump (dcp451 + cp451/dcd.py):**
  - The timed-out queue is mec 0 pipe 1 queue 0, vmid 7 (BC5's process, thread bc5-ring). Its IB is the dumped IB
    `0x103500000000` (520 dwords) at ib_rptr 0x50.
  - That is dword 80: `WAIT_REG_MEM` function 5 (>=) on memory 0x1004278d20, reference 0x65f. It is the job's first
    wait, ahead of its dispatches. The job's own last RELEASE_MEM writes 0x65f to 0x1004278d40 (the label next to
    it).
  - So a compute job waited for another queue's release that never came. This is the u65a family (compute first),
    not the flip-label cycle.
  - The address 0x1004278d20 appears nowhere in the run log (no catcher fired: BC5 had no timeout).
- **dcp451 on u66a's dump** (`20261208-100216-devcd1.txt`):
  - That dump has no page-fault block (it is the timeout's dump, before the reset), so the vmid-0 fault's packet is
    not in it.
  - The PFP's header dump begins with `c0079300` WAIT_REG_MEM64, then NOPs, then COPY_DATA and INDIRECT_BUFFER (a
    pm451 mark and its entry): the PFP sat on the flip-label wait #450. Read that way, the first entry is the newest.
    The 11-09 dump's ME match pointed the other way, so this stays `TODO(verify)`.
  - IB1 `0x12000452a920` (52 dw) and IB2 `0x800100015000` (168 dw) are not in the dump.
- **So:** (a) removed the flip-label cycle; the run still stops in the same window, now with a compute job held on a
  cross-queue label. Per the standing rules there are no more runs on this boot (a GPU line), so no u67b and no lean
  run, and no reboot. BOX-LOCK released after this entry.

## u68 built and u68a (2026-12-08 11:04-11:16, the top's GO, the clean boot of 10:54): failed, BC5 job timeout, box down

- **Build:** `d/priv451u68` = u67 + `mkwr451b.py` (backend, appended to `u68.be` after mkfb451b.py; `u68.args` =
  `u67.args`).
  - The first try failed to compile: the forward declarations of kr451 sat in the file's unnamed namespace and the
    definitions did not (-Wundefined-internal). The definitions now sit in that namespace too.
  - direct.cpp `9a6bff21` (laptop test-apply equal), archive `65718db5`, 0 warnings; the reference matched the shared
    member (`c71682a4`).
  - Normal `75b2e783`, lean `7c2129d8`, rc 0. Both carry the three new words. 88 GB free.
- **New words** (`mkwr451b.py`, all off unless set):
  - `BC5_0451_WRITERS=1` (wr451): gp451's ledger writers carry their piece's pm451 mark, and rc451 continuations
    enter the ledger at their build. Each waited address is logged once with its job, ring, piece and the writers so
    far. At a stop, each unmet wait is printed with its newest 8 writers: submit and fence state, mark state, and
    where the writer's ring stands by pm451 marks.
  - `BC5_0451_KERNEL_RECORD=1` (kr451): a thread follows `journalctl -k -f`. An amdgpu ring timeout, reset or page
    fault takes the full stop record (cn451, lt451, vw451/vc451, pm451 + cr451, ml451, wr451, wg451's walk).
  - `BC5_0451_COMP_WATCH=1` (kc451): wh451's watcher also takes the full record for a compute job 5 s without its
    fence.
- **u68a:** normal, 600 s, `u68.words` (u67.words + the three) + u67a's run words, by `run451u63.sh`. Started 11:13:19.
  - All three catchers started: kr451 followed the log (journalctl child up); wr451 logged 293 first waits.
- **The stop:**
  - This time BC5's own job timeout fired first, at about 11:14:50 (about 91 s in, flip calls 1,626): compute ring 3
    seq 4 (pi451, slot 107). Records:
    - BC5's full record, the gp451/cx451/wv451/cn451/mo451/wg451 files `*-20261208-11145*-10628*`;
    - exit 86 (BC5's fault record).
  - **The kernel:**
    - 11:14:58: gfx_0.0.0 timeout (signaled 5968, emitted 5970). Its ring reset succeeded.
    - Then a vmid-0 gfxhub page fault, and comp_1.1.0, 1.2.0, 1.2.1 and 1.3.0 timeouts, each reset.
    - 11:15:08: gfx_0.0.0 timed out again. Its ring reset FAILED, a full GPU reset began, and the box went down. It
      was up again at 11:15:46.
  - Devcoredumps `20261208-111459-devcd2.txt`, `20261208-111509-devcd3.txt`; pstore `179528763115001..117001`.
  - kr451 saw the 11:14:58 line and took its record. Every part had already run at BC5's timeout (one-shot), so it
    added nothing.
  - kc451 did not fire: BC5's 2-s timeout came first.
  - Log `u68a.log.zst`, `u68a.kern.txt`. The screenshots (t30, t60: the loading art) go to the maintainer, not to git.
- **What holds (cr451 and pm451 at BC5's record):**
  - Every compute job in flight (1728-1732, rings 2-6) waits ME `>= 0x661` on the frame-label family. 0x1004278d20,
    u67a's hung address, is one of them: compute job 1728 ring 2 waits on it.
  - Each of those labels is released by gfx job 1726 (seq 1630) in its title order, mostly #21; job 1726 put the copy
    in piece 14. Its marks did NOT run: 0 of 21,032.
  - So the writer of `0x1004278d20 >= 0x661` (u67a: `>= 0x65f`) is the gfx job of that frame, submitted to the
    kernel and not reached by the gfx CP.
  - The gfx CP by pm451 marks:
    - the newest mark run is in job 1703 (seq 1627), continuation 133 piece 26; 29 of its 6,313 marks ran;
    - jobs 1708, 1717 and 1726 (seq 1628-1630) are queued behind it with no mark run;
    - job 1703 has no unmet packet wait (pm451).
  - wg451:
    - IB1 = rc451 pool buffer 5, a continuation image, 0 dwords left to fetch;
    - CP_BUSY_STAT GFX_CONTEXT_BUSY and CE_PARSING_PACKETS; CP_STALLED_STAT1 ME_HAS_ACTIVE_CE/DE_BUFFER_FLAG;
    - 0 waves (cx451).
  - So the gfx ring is stuck two to three frames back, in job 1703's continuation chain and not on a packet wait. The
    compute waits are a consequence: the frame's async compute waits for gfx releases that the gfx CP never reaches.
  - cr451 also lists the other direction: gfx job 1726 #44 PFP waits `>= 0x661` on 0x1004278c80, released by compute
    job 1729. That wait is later in the gfx order than #21, so it does not hold #21.
- **wr451's own stop report was too broad.**
  - It printed 2,734 unmet waits. All 64 printed were equal-waits on the frame counter 0x1055c00200 in finished gfx
    jobs (fence passed), because finished jobs' waits are now kept.
  - The compute waiters were cut off.
  - Its CP table shows only gfx: compute jobs have no pm451 marks (roots only).
  - Fixed on the laptop for the next build (not compiled; commit after this one): waits of jobs whose fence passed
    are skipped and counted, and compute waiters come first.
- **Next:** what holds the gfx CP in job 1703's continuation chain, with nothing unmet in its packets.
  - The wg451 file's walk of pool buffer 5 and the continuation's REWIND/hook state: the image ends in a REWIND with
    VALID set, then an INDIRECT_BUFFER chain (lp451's last-piece dump).
  - Per the standing rules, no more runs on the 11:15:46 boot are needed for the decision; the box is up. BOX-LOCK
    released after this entry.

## u68a read offline (2026-12-08, read-only box reads): where the gfx CP stands, and why

**(1) The chain state (`faults/wg451-20261208-111456-10628.txt`, co451 and the rc451 records).**
- **The CP is not at an unset REWIND.**
  - IB1 0x12000050af20 is pool buffer 5 (record #133, job seq 1627, 19,752 dwords), from dword 11192. That is exactly
    piece 26 with its mark (guest 0x104bc02880, 329 dwords), and the devcoredumps give IB1 CMD_BUFSZ 342, fully
    fetched.
  - Record #133's REWIND (0x1055c06aa0) had VALID set at registration and was built.
  - Of the 270 records, only three keep a REWIND whose VALID now reads unset (#144, #157, #159); all three were set at
    registration and built. The rf451 frees (2 in this run, "passed its fence with no VALID") are not this.
- **It holds on a packet wait.** wg451's header says "0 waits" because it walks IB1 from its offset, which is at the
  end. co451's packet walk of the held piece shows, after one draw:
  - `+11313 WAIT_REG_MEM PFP fn 5 (>=) 0x1004278bc0 ref 0x660`, now 0x65d: NOT met;
  - the piece's equal-waits on 0x1055c002a0 (refs 0x12a, 0x12b) pair with its own releases just before them.
- **Who writes 0x1004278bc0** (cr451): the title's compute jobs, one value per frame:
  - 0x65d: job 1702, ring 1 (written);
  - 0x65e: 1709, ring 4 (BC5's timed-out job, guest root 0x7fcffdc76270);
  - 0x65f: 1714; 0x660: 1721; 0x661: 1730.
  - Each compute job of frame N waits ME `>=` N on gfx-released labels (de0/de20/ba0/...) released by the gfx job of
    frame N: 0x660 by gfx 1717 (seq 1629), 0x661 by gfx 1726 (seq 1630).
- **The numbering pairs gfx seq S with value S - 0x3ce:** 1629 with 0x660, 1630 with 0x661, so 1627 with 0x65e.
  - So gfx seq 1627's copy waits for compute frame 0x660, which waits for gfx seq 1629, which is queued behind seq
    1627 on the same ring: a cross-frame cycle.
  - A faithful copy of seq 1627 would wait `>= 0x65e`.
  - (Inferred from the ref values. BC5's copy is firm; the frame pairing is `TODO(verify)` by the catcher below.)
- **Why the copy carries a later frame's words: built late from reused guest memory.**
  - Record #133 was registered at -7576 ms with VALID already set, but built only at -7446 ms (+130 ms).
  - The poller built the 57 records of seq 1627 (#133-#189) one after another, about 2.5 ms each, ending at -7304 ms.
  - Seq 1625's 57 records took 427 ms; seq 1628's first record waited 264 ms.
  - The builder is slower than the title's frames, so the age from registration to build grows.
- **pm451's walk of job 1703 (seq 1627) shows the guest memory reused.**
  - Read now, its chain reaches only its own piece 1 (0x104bdc0170). 599 of its 672 listed marks have "title order
    none", the continuation's pieces included.
  - Continuation 133's guest pieces (0x104ba82b94, 0x104bb40100, 0x104bbe0100, 0x104bc00180, 0x104bc02880) sit among
    the addresses cr451 names for gfx job 1717's (seq 1629) own segments (0x104ba80100, 0x104bae0500, 0x104bc20100).
  - And seq 1629 was submitted (pm451: 2012 ms before the record) before #133 was built (about 1.9 s before).
- **The earlier "stale" counts do not apply.** u63a's 907 "passed its fence before VALID" were records that were
  never built. Here every relevant record was built, but too late.

**(2) The devcoredumps (dcp451).**
- `20261208-111459-devcd2.txt` (comp_1.1.1) and `20261208-111509-devcd3.txt` (comp_1.2.0) both give:
  - gfx IB1 0x12000050af20, CMD_BUFSZ 342, BUFSZ 0 (fully fetched);
  - IB2 0x800100015000 (168 dw, the compositor's stale value as before).
- Neither IB is in the dumps; the dumped IBs are compute IBs (0x108200000000, 1640 dw; 0x104200000000, 1144 dw).
- Header dumps:
  - PFP: `NOP, SET_UCONFIG_REG, 0x0e x3, NOP, 0x8b, COND_EXEC`;
  - ME: `SET_UCONFIG_REG, 0xa9, 0x0e, PFP_SYNC_ME, ACQUIRE_MEM, PFP_SYNC_ME x3`;
  - CE: as PFP without 0x8b.
- 0x8b is SWITCH_BUFFER (Mesa sid.h numbering, `TODO(verify)` on gfx10). It is the kernel's own frame packet (the
  ring's emit_sb), not the title's. The entry order is still `TODO(verify)`.
- No page fault in these dumps: the vmid-0 fault came at the ring reset.

**(3) The CE/DE buffer flags.**
- CP_STAT is 0x94008600, the same value as u29n-u29p. u29p read the CE registers then: CE counters 0, CE IB1/IB2
  empty. The CE/DE interlock was ruled out there, and the flags are the idle CE's state.
- rc451 copies the title's words as they are, and the title's gfx stream holds no CE packets seen so far:
  - pc451/vd451 count REWIND, COND_EXEC, SWITCH_BUFFER and 0x83-0x86 in BC5's images, and no CE-counter packet showed
    up in the walks;
  - the history's ce451 (t4s) was a chain-end fix for the first-flip stall, unrelated to CE counters.
- So nothing points to a CE packet split from its DE partner. The held point is the PFP `WAIT_REG_MEM` above, a
  normal packet wait; the PFP stalls and the ME has nothing to do (0 waves).

**(4) Fixes for u69** (all candidates in one build, each behind its own word, as the standing rule asks).
- **rb451 `BC5_0451_RC_BUILD_AT_REG=1`:** when a REWIND's VALID is already set at registration (the common case
  here), build its continuation at once in the submitting thread, before the submit call returns. This is the copy
  the console's CP would make on reaching the REWIND, while the title still holds that memory.
- **rh451 `BC5_0451_RC_SNAP_TAIL=1`** (the fallback when a build must wait): at registration, take a snapshot of the
  REWIND tail (the chain words after VALID) and of the guest pieces it chains to, up to the job's end (the same walk
  rc451 makes). The later build copies from the snapshot, not from live memory.
- **Catcher rv451 `BC5_0451_RC_RECYCLE=1`:** at the build, hash the chain and pieces against the registration's. On a
  change, print the record, its age, and the first changed packet with old and new words (a wait's ref in
  particular). It settles the frame pairing above on the next run.
- **Catcher rq451:** the poller's backlog, as registration-to-build age per frame (max and mean) once a second. It
  shows whether the builder keeps up.
- **Structural, later and only if rb451 is too slow:** a record's image ends at the next REWIND's hook instead of
  copying the rest of the job. Then 57 records cost one job's dwords, not about 57 x 10k.
- **wr451's fix** (commit 15e24b33: skip waits of jobs whose fence passed, compute first) compiled in.
- **A small wg451 fix:** when IB1 is fully fetched, walk the IB from its base, so the header names the held wait
  (here +11313).
- **xg451 interplay:** COPY_OFF_GFX makes flips Ready at Prepare. If the title recycles command memory on flip
  completion, it now runs further ahead of the GPU and widens the gap above. rb451 removes the gap at its source.
  Keep COPY_OFF_GFX on: the flip cycle was real.

### u69 (prepared 2026-12-08, not built: the second title's series holds the box)

- **Script:** `mkrb451b.py` (backend, after `mkwr451b.py`), one script for all five parts, each behind its own word
  and off unless set:
  - **rb451 `BC5_0451_RC_BUILD_AT_REG=1`:** a record whose REWIND has VALID at registration is built by the
    submitting thread in `Device::submit`, right after `submit_impl` returns (no BC5 lock held there; the GPU waits on
    the hook meanwhile). Nested records registered with VALID by that build are built the same way. The poller and
    the submitting thread claim a record under `g_mu` (`rb_claim`), so each is built once; rf451 skips a claimed
    record. The poller's build body moved unchanged into `build_one()`, called by both. rt451's settle delay does not
    apply to these builds. Not as proposed: the build comes after the kernel call, not before it, because the submit
    holds the device mutex up to then.
  - **rh451 `BC5_0451_RC_SNAP_TAIL=1`:** at registration (under `g_mu`) the tail's IB chain is collected and every
    piece copied. The build then reads that copy: find_rewind, cond_over, the nested VALID reads and the filter input.
    A nested REWIND without VALID still gets a record that reads guest memory later.
  - **rv451 `BC5_0451_RC_RECYCLE=1`:** the same registration copy, compared at the build with a fresh live
    walk. A change logs the record, its age and the first changed packet (5 dwords, registration and live).
  - **rq451 `BC5_0451_RC_BACKLOG=1`:** once a second, from the poller's round, it logs:
    - builds (and how many came from the submitting thread);
    - registration-to-build age, mean and max;
    - VALID-to-build time, mean and max;
    - records still waiting (and how many have VALID set), with the oldest one's age.
  - **wb451 `BC5_0451_WG_BASE_WALK=1`:** wg451's record walks a fetched IB1 from its base. For a slot IB, the walk
    starts at the IB that holds the fetch point, end inclusive. For the rc451 pool, it covers the buffer's image
    (+0x40) up to the fetch point.
- **wr451's fix** (15e24b33) is the box's `mkwr451b.py` already (md5 `d3ca7ffd` on both sides), so it compiles in with u69.
- **Laptop test-apply:** u68's backend (`direct.cpp` md5 `44f1d880`) through `mkrb451b.py` gives md5 `beef0a85`.
  Every substitution matched exactly once (the VALID read twice). No unit script, so `u69.args` = `u68.args`.
- **To make on GO** (`~/bc5-work/exp0451`):
  - `u69.be` = `u68.be` + `mkrb451b.py`;
  - `u69.args` = `u68.args`;
  - `u69.words` = `u68.words` + `BC5_0451_RC_BUILD_AT_REG=1 BC5_0451_RC_RECYCLE=1 BC5_0451_RC_BACKLOG=1 BC5_0451_WG_BASE_WALK=1`;
  - build `d/priv451u69` with `build451y.sh` as u68.
- **u69a:** 600 s with u68a's run words (`BC5_0451_CLEAR_AT_FLIP=2 BC5_0451_COPY_OFF_GFX=1 BC5_0451_FLIP_CYCLE_BREAK=1
  BC5_0448_CQ_ONE=0 BC5_0451_RC_FREE_STALE=1`).
- **If u69a still stops:** u69b runs with rh451 on and rb451 off (`BC5_0451_RC_SNAP_TAIL=1 BC5_0451_RC_BUILD_AT_REG=0`).

### u69 built, u69a (2026-12-08 11:56-12:06)

- **Build:** `d/priv451u69` = u68 + `mkrb451b.py`. The patched backend `direct.cpp` is `beef0a85`, the same as the
  laptop test-apply. Normal and lean built with rc 0, errors 0. Lean `057cd6f2`.
- **u69a:** normal, `u69.words` + u68a's run words, started 12:03:46 on the clean 11:55 boot. It stopped like u68a:
  - BC5's finish timed out on compute ring 3 seq 3 and ring 5 seq 3 at about 93 s;
  - at 12:05:28 the kernel timed out four compute rings (reset ok), then gfx_0.0.0 (reset failed);
  - "GPU reset begin", and the box rebooted itself (up again 12:06).
  - run451u63.sh died with the box, so its tail was done by hand: the quick-dump extra list restored, the log
    zstd'd to `u69a.log.zst`, the kernel lines saved as `u69a.kern-prev.txt`.
  - Record files: `faults/wg451-20261208-120525-10799.txt`, devcoredump `20261208-120528-devcd1.txt`.
  - Screenshots t30 and t60 (the run ended before t120), in the scratchpad only.
- **rq451:** rc451's first REWIND comes only at about 84 s, so every continuation falls in the last ~10 s.
  - In the one full second logged: 436 builds, 81 of them by the submitting thread (rb451); 162 records left to the
    poller because their VALID was clear at registration.
  - Registration to build: mean 307 ms, max 503 ms. VALID seen to built: mean 3.2 ms, max 63.6 ms.
  - So most of the age is the title setting VALID late, not the builder. The u68a reading (a builder backlog of
    130 ms) does not hold here.
- **rv451:** 34 changed records logged (#64 of 213 checked at one point). Most were registered without VALID, so
  their registration copy was taken while the title was still writing the chain: piece counts differ both ways
  (for example 13 → 152, 230 → 80). This is expected and says nothing about recycling. rv451 should compare only
  records that had VALID at registration; rh451 has the same weakness (its copy is useless without VALID).
- **Where the gfx CP holds** (co451, record #386, job seq 1937, rc451 pool buffer 8, IB1 fully fetched):
  - the held piece 173 ends with a `RELEASE_MEM` event 0x28 of 0x235 to 0x1055c00260, then
    `WAIT_REG_MEM ME == 0x235` on 0x1055c00260, now 0x234;
  - so the CP waits for its own end-of-pipe release, behind draws and a DISPATCH_DIRECT that never finish:
    GRBM_STATUS shows GE, PA, SC, SPI, SX and TA busy;
  - the same piece holds DRAW_INDEX_INDIRECT packets whose arguments, read at the record, are garbage (for example
    3794528532 indices at 0x104fa01150), "BEYOND THE INDEX BUFFER";
  - CP_STAT 0x94058600 shows CE_BUSY and CE_WAITING_ON_CE_BUFFER_FLAG this time (u68a had none).
  - So this is not u68a's cross-frame wait cycle. It is GPU work that does not finish, likely draws fed stale or
    unwritten indirect arguments. Not settled: whether those arguments were valid when the GPU read them.
- **The compute timeouts:** gp #2016 on compute 1 waits for equal values on 0x1055c00200 (0x2c93 .. 0x333a), and the
  label is now 0x3379. Its 8 newest writers are gfx continuations #439/#440 (0x3390-0x3394), which the gfx CP never
  reached (5701 marks given out after the newest that ran).
- **wb451 defect:** it walked pool buffer 8 from its image start (dword 0). The IB1 starts at dword 26280 (co451),
  so its "first not met" (an equal-wait passed long ago) is wrong. The walk must start at the IB1's own start, as
  co451 finds it.
- **Not run:** the rh451 arm and lean (u69a stopped; the top's order). BOX-LOCK released.

## Step back after u69a: the REWIND chains, faithfulness and u70 (offline, the top's order, 2026-12-08)

Sources: this file (the feasibility note, rw451, u52-u55, the u58 analysis), F958 in `docs/HANDOFF.md`,
`mkix451b.py`, and u69a's own log (read on the box, read-only).

### (1) What the console's CP does with a REWIND, and what BC5 does instead

- **The console:** the CP fetches the title's memory in place. At a REWIND (0x59) with VALID (dword 1, bit 31)
  clear it stops and polls. Once VALID is set it fetches the words after the packet fresh (AnyPS5 `Pm4.hpp:162-163`,
  shadPS4 `liverpool.cpp:815-824`, cited in the feasibility note). Each later word is read when the CP reaches it.
  - So the title may write the tail, the pieces the tail chains to and any indirect arguments right up to the CP's
    arrival, and guard the next part with another REWIND. u69a's rq451 shows it does: VALID comes a mean 307 ms
    (max 503 ms) after the submit.
- **BC5 today:** the root piece's first REWIND is hooked (a pool word plus a CHAIN). When VALID is seen, rc451 copies
  "the rest of the job" from the title's memory into a pool image. That image includes every piece the chain reaches
  at that moment, and each nested REWIND in it gets a record and a hook of its own.
- **Where this differs from the console, as u69a records it:**
  - **The same guest REWIND is hooked more than once.** cc451: "registered again" 66 times. For example the REWIND at
    0x1055c00d20 belongs to #4 (parent #2) and to #8 (parent #3). Each image copies the overlapping rest of the chain.
  - **Guest work runs twice on the GPU.** ml451 logs 4 step-backs of watched labels. For example 0x1055c00200 went
    0x33e7 → 0x3346: continuation #386 released 0x3346 (just built), after #289 had already released 0x33e7 from
    a copy built 213 ms earlier. On the console each packet runs once.
    - This also fits the compute timeouts: gp #2016 waits for **equal** values 0x2c93..0x333a on 0x1055c00200, and
      the label is already past them (0x3379).
    - It fits the held point too. #386 is the image the gfx CP stands in, at its own end-of-pipe wait
      (== 0x235 on 0x1055c00260).
  - **Bytes frozen at VALID time.** rc451's check at a record's fence found pieces changed after the copy only 3
    times (#3, #4, #149; 25 of 249 pieces in #149). Records still alive at the stop are never checked.
- **The u69a garbage DRAW_INDEX_INDIRECT does not need stale copies to explain it:**
  - the arguments (0x104fa01150) are guest memory that the GPU reads at the draw, and BC5 never copies them;
  - the record read them after the stop, so they may have been rewritten since.
  - A stale copy could only point a draw at the wrong arguments, through a frozen SET_BASE or offset.
  - The double execution above is the stronger reading: a draw replayed from an older image, with arguments the title
    has already moved on from.
  - Not proven either way (TODO(verify): rs451 or ry451 below, checked at the stop for the held record).

### (2) Running REWIND chains in place on gfx1013: what is known and what was tried

- **Native REWIND works (F958, rw451):** on the gfx and compute rings, with the command memory mapped MTYPE_UC or
  MTYPE_CC. The CP holds at VALID clear, goes on within 0.1 ms of VALID, and fetches the following words fresh.
  - With the default MTYPE_NC it never sees VALID: the gfx ring reset failed and the box went down.
  - Not tested: a REWIND inside a chained IB2, and holds of seconds.
- **In place was tried and reaches this title:**
  - ix451 (`BC5_0451_INPLACE=1`, every guest mapping CC) runs a piece from the title's memory when its only edits
    are REWIND, the 0xc342/0xc343 markers, INT_SEL/DST_SEL or a live DMA source.
  - u52 ran 0 pieces in place (a dropped trio blocked every job).
  - u54 ran 3,880 pieces in place (marker, label map, DMA live), but the soft CP's replay re-ran their releases.
  - u55 (nr451) fixed the replay; 3,880 in place, and the stop stayed at about 74 s.
  - u69a: 7,092 of 7,097 pieces in place, 1,808 of 1,809 jobs, "0 of them hold a REWIND with VALID clear".
  - The programs need no rewrite on these boots: module 0011's `bc5_sh_mem_bases` 0x80007000 sets the console's
    apertures (u61a, u63a).
- **Why the chains still go through copies.** ix451 never put the REWIND chains themselves in place:
  - `mkix451b.py` skips rc451's hook only inside an eligible piece (k >= 1). Piece 0, the job's root (BC5's own IB
    with its prefix), is always copied, and so its REWIND with VALID clear is always hooked by rc451.
  - Everything the title reaches after that REWIND (every frame's work from about 84 s on) therefore runs from rc451
    images and their nested hooks, not in place.
  - `BC5_0451_REWIND_ALL=1` (on since u45) also hooks REWINDs that already had VALID; the u58 analysis named the dead
    images it leaves.
  - So the move to copies was not a decision against in place. In-place execution simply stopped at the root's
    first REWIND, and rc451 (written before rw451 proved the native packet) kept the rest.
- **The in-place form for the root:** where rc451 writes its hook, write an `INDIRECT_BUFFER` with CHAIN to the
  title's own REWIND, at its guest address (GPU VA == guest VA, CC-mapped), sized to the rest of the root piece.
  - The CP then fetches the REWIND from the title's memory, waits on VALID itself, and runs the tail and everything
    it chains to in place, as on the console.
  - No pool, no poller, no copy, no nested records.
  - A WAIT_REG_MEM on the VALID dword plus an IB into guest memory would also work. But it re-creates by hand what
    the native packet does, and needs the same mapping, so the native form is the faithful one.

### (3) u70 (proposed; not written, not built: wait for the top's GO)

- **rn451 `BC5_0451_RC_NATIVE=1` (fix, normal and lean):** in a copied piece (the root included), at the REWIND rc451
  would hook, write `INDIRECT_BUFFER` CHAIN (4 dwords: guest address of the REWIND, size = the piece's remaining
  dwords from the REWIND), and NOP the rest of the piece as the hook does.
  - No record, no pool buffer, no poller. `draws` stays true so the full mapping list goes in.
  - **Conditions per REWIND, else rc451's hook as today:**
    - the remaining range is GPU-mapped (`opt.mapped`);
    - ix451 is on (CC mapping);
    - the remaining dwords up to the REWIND pass ix451's `piece_ok`;
    - no cs439 state stack or sr439c block in the piece.
  - **What the title writes after VALID reaches the CP unfiltered,** as ix451's in-place pieces already do (u69a: 5 of
    7,097 pieces carry any other edit). A catcher counts what goes native and what falls back.
  - **Words for u70a:** u69a's without `BC5_0451_REWIND_ALL` and without rb451, plus `BC5_0451_RC_NATIVE=1`.
    COPY_OFF_GFX stays on.
- **TODO(verify) before or in the run:**
  - **REWIND under a CHAIN-ed IB at IB2 level.** rw451 tested IB1 only. The root is IB1, so the root case is covered.
    A copied piece (k >= 1) is an IB2: rn451 applies to the root only unless the box test extends rw451.
  - **The soft CP's replay.** nr451 must record the root's chained range, and pieces reached only after VALID are
    never seen by BC5. Check: lb451/ml451 must show no CPU write of a native range.
  - **The catchers lose their view.** pm451's marks, gp451's ledger and wg451's slot walk cover only BC5's own
    words; co451 decodes guest memory and keeps working.
- **Catcher fixes in the same build:**
  - **ry451 (was "rv451" in mkrb451b.py, a tag collision):** `rv451` is already REWIND_ALL's tag (mkut451b.py), so
    the RC_RECYCLE catcher becomes ry451, word unchanged (`BC5_0451_RC_RECYCLE`).
    - Its registration copy is taken when VALID is seen (at registration if set, else at the poller's first VALID).
    - It is compared at the record's fence and at a stop, not at the build. Only that comparison says whether the
      title rewrote bytes the CP had not yet run.
    - rh451's copy takes the same VALID-time rule; before VALID it is meaningless.
  - **wb451:** walk from the IB1's start, not from the pool image's start. Use co451's rule: the piece whose end is
    the fetch point, back to the IB1's first piece. Or take CP_IB1_BASE − (the IB1's size in the hook's CHAIN) when
    BUFSZ is 0, since the hook's CHAIN sets the IB1 to the trampoline.
  - **rq451 also ticks when the poller is idle,** from rb_drain and from the 1-s jt451 line, so a second with no
    pending records still prints.
- **rb451's verdict:** u69a shows the build queue is not the bottleneck (VALID to built: mean 3 ms); most records
  wait for the title's VALID. rb451 stays compiled, off.

## u70 (prepared 2026-12-08 on laptop copies; not built: the second title's series holds the box)

- **Scripts:**
  - `mkrn451b.py`: backend, after `mkrb451b.py`.
  - `mkrn451h.py`: unit `src/libs/bc5LleAgc.cpp`, after `mkfb451m.py`.
- **rn451 `BC5_0451_RC_NATIVE=1`** (fix; active only with `BC5_0451_INPLACE=1`, whose CC mapping F958 needs):
  - Wherever rc451 would hook a REWIND, BC5 writes `INDIRECT_BUFFER` CHAIN|VALID to the REWIND's own guest address,
    sized to the piece's remaining dwords, and NOPs the rest of its copy. This covers two places:
    - at the submit, in a copied piece;
    - in a continuation image, for a nested REWIND.
  - Effect: no record, pool buffer or poller for that REWIND, and the CP waits on VALID itself.
  - **Fallback to rc451's hook:** the range is not GPU-mapped, or the copy has no room for the chain. Both are counted
    and logged.
  - A submit with a native chain sends the full mapping list, as rc451 did.
- **The CPU replay guard** (part of rn451):
  - The backend keeps the chained REWIND addresses (the last 65,536) and answers `bc5_rn451_native(p)`.
  - The host's `execute()` treats as done every packet from such a REWIND to the end of its buffer, and every packet
    of the buffers reached from there. A thread-local depth count holds until that buffer's `execute()` returns.
  - Packets before the REWIND, and the parent's packets after the call, are judged as before.
- **dh451 `BC5_0451_RC_ONE_HOOK=1`** (fix for rc451's fallback path): a REWIND address that a live record already
  hooks gets no second record and no second pool buffer, at the submit or in a build. The second site waits on the
  first record's word and chains to its image. Logged with the first record's state.
- **ry451** (renamed from rv451, which is REWIND_ALL's tag; the word stays `BC5_0451_RC_RECYCLE`):
  - the copy (shared with rh451) is taken when VALID is first seen: at registration if VALID is set, else by the
    poller;
  - it is compared with live memory at the record's fence and at a stop record (kr451's record and the finish
    timeout), not at the build.
- **wb451 fixed.** co451 shows `CP_IB1_BASE` is the IB1's start and BUFSZ what is left to fetch. wg451 now walks from
  `CP_IB1_BASE` to its region's end:
  - in the pool, the newest live record's image end (rc451's lock taken by try_lock);
  - in a slot, the kernel IB's end.
  - u69a's form walked the 26,280 dwords before the IB1.
- **rq451:** also ticks after every submit.
- **Laptop test-apply:** u69's backend `beef0a85` → `e47013e2`; u69's unit `b01ba67a` → `0d6a3593`. Every
  substitution matched exactly as counted.
- **To make on GO** (`~/bc5-work/exp0451`):
  - `u70.be` = `u69.be` + `mkrn451b.py`;
  - `u70.args` = `u69.args` + `src/libs/bc5LleAgc.cpp=mkrn451h.py`;
  - `u70.words` = `u69.words` with these changes:
    - `BC5_0451_REWIND_ALL=1` removed;
    - `BC5_0451_RC_BUILD_AT_REG=1` removed;
    - added: `BC5_0451_RC_NATIVE=1 BC5_0451_RC_ONE_HOOK=1`;
    - kept: RC_RECYCLE, RC_BACKLOG, WG_BASE_WALK and INPLACE.
- **u70a:** 600 s normal with u69a's run words (COPY_OFF_GFX kept).
  - What to read: rn451's counts (native at submits and in images, fallbacks), dh451's lines, ry451 at fences and at a
    stop, lt451/ml451 step-backs (expected 0), and lb451 (no CPU write in a native range).
- **Risk, named:** rw451 tested a REWIND only in an IB1. Here the chained range is reached from a piece, which is an
  IB2 target. A gfx hang at the first native REWIND would say IB2 needs its own rw451 case.

## u70 built and u70a (2026-12-08 12:26-12:37, the top's GO, clean boot b79567af): stopped after the first native REWIND

- **Build:** `d/priv451u70` = u69 + `mkrn451b.py` (backend `e47013e2`) + `mkrn451h.py` (unit `0d6a3593`), both as on the
  laptop. Normal and lean: rc 0, errors 0.
- **Words:** u69's without REWIND_ALL and RC_BUILD_AT_REG, plus `BC5_0451_RC_NATIVE=1 BC5_0451_RC_ONE_HOOK=1`, with
  u69a's run words.
- **Run:** started 12:33:40.
  - The frames ran to about 87.7 s at about 20 flips a second.
  - **rn451 #1 at 87.8 s:** "a REWIND at 0x1055c00c20 (6 dwords to its piece's end) chained in place". It is the same
    REWIND that u69a's continuation #2 hooked. It was the only one: there was no second native REWIND, no fallback,
    no rc451 record (rq451: 0 built), and no dh451 line.
  - The frames stopped at once: 11 flips in 1.4 s to 89.2 s, then none.
- **The end:**
  - BC5's finish timed out on ring 5 seq 3 and ring 1 seq 32.
  - At 12:35:20 the kernel timed out compute rings 1.2.1, 1.1.0, 1.2.0, 1.0.1 and 1.3.1 (resets ok), then gfx_0.0.0
    (reset ok).
  - At 12:35:31 gfx_0.0.0 timed out again, its reset failed, "GPU reset begin", and the box rebooted itself (up
    12:36:33).
  - Records: `u70a.log.zst`, `u70a.kern-prev.txt`, `faults/wg451-20261208-123517-46063.txt`, devcoredump
    `20261208-123531-devcd3.txt`. Screenshots t30/t60 in the scratchpad only.
- **Where the gfx CP stands:**
  - `CP_IB1_BASE` 0x100c000005a0 is BC5 slot 12 at dword 360, gfx job gp #1724 seq 1645, BUFSZ 0. `CP_IB2_BASE`
    0x800100015000 is the same value as in u69a.
  - wg451's first unmet wait: ME `== 0x2da3` on 0x1055c00200, now 0x2da2. CE_WAITING_ON_CE_BUFFER_FLAG is set as in
    u69a.
  - co451 could not decode, because the IB1 base is no region start it knows.
- **Reading:**
  - The stop follows the first native REWIND within about 1.4 s. That REWIND is reached from a copied piece (an IB2
    target), the case rw451 never tested.
  - Most likely the CP did not get past it (VALID not seen, or REWIND not honoured below IB1). Not shown: the record
    does not name the REWIND as the held packet.
  - lt451/ml451 counted 15 step-backs of 0x1055c00200 among in-place pieces before 87 s (for example jobs #751/#754).
    These come from the in-place path itself, not from rc451. (Corrected in the next section: 3, not 15, and all
    three written by BC5's own thread bc5-cq0.)
  - ry451's stop compare: 0 live records. This is expected, since there were none.
- **Next (proposed):**
  - an rw451 case with the REWIND in an IB2 reached by INDIRECT_BUFFER from IB1, and in a CHAIN from an IB2, on gfx,
    with the memory mapped CC;
  - if the IB2 REWIND holds, rn451 must chain from IB1 level, so that the root (BC5's slot copy) chains into the
    title's memory at the piece's call site;
  - one u70 variant with that, behind its own word.
- No second run on this boot. BOX-LOCK released.

## 2026-12-08 12:40: the IB2 REWIND test, and what steps the trace label back

- **Box:** boot of 12:36 (the self-reboot after u70a), clean, 85 GB free, kernel 7.3.5-ogc3.1. BOX-LOCK claimed
  12:40, released after the test. --submit runs only; no emulator run.
- **rw451 `--ib2 call|chain`** (rewind-test/README.md): gfx ring 0, MTYPE_CC, cases base (VALID already set), hold
  and late (VALID set by the CPU 200 ms after the CP arrived). All six pass: the CP waits at the IB2 REWIND, fetches
  the tail fresh once VALID is set, returns to the IB1 (E=1) and signals the fence. No kernel line.
  - So "the CP does not honour REWIND below IB1" is refuted for the gfx ring with CC memory, in both shapes u70 uses.
  - The u70a proposal was conditional on the IB2 REWIND holding the CP. It does not, so the IB1-call-site variant
    (u71) is not built and u71a is not run: it would test a cause the bench has ruled out.
- **Question: is 0x1055c00200 a per-pass counter that the title rewinds legitimately?** No:
  - Its values rise by 1: 11,533 changes in u70a, 13,059 in u69a. The 118 and 116 "jumps" are +2 (one sample
    missed), and the guest's waits on it are `==` (u69a gp #2016, u70a's held gfx `== 0x2da3`).
  - The count was wrong. ml451 and lt451 agree on **3** step-backs in u70a (0xe25→0xe0c, 0x2c89→0x2c57,
    0x2dac→0x2d73), not 15. Other runs: 2 in u69a, 1 in u64a and u63a, 0 in u55 and u60a.
  - hw451 (hardware write watchpoints on every thread) names the writer at every step-back. It is BC5's own
    completion thread bc5-cq0, from one code site per build. Each thread of the title is armed, and none of them
    writes the label.
  - **u70a:** the CPU wrote the lower value in all three. For example, the step-back to 0xe0c is CPU write #1, made
    0.8 ms before. The step-back to 0x2c57 is part of a run of CPU writes 0x2c2e..0x2c59 (101 CPU writes in the run).
    That is a late host-side replay of releases the GPU had already made, despite nr451.
  - **u69a:** the reverse. The CPU wrote the higher value: 0x33e0..0x33e7, 390 ms before. Then continuation #386,
    built 0.5 ms before, released 0x3346 on the GPU. Likewise 0x3373 came from the CPU, then 0x3345 from compute
    job #2013.
- **What this does to the u69a reading:** "guest work runs twice on the GPU" is not shown. In every logged
  step-back one of the two writes is the host's CPU write, not a second GPU copy. In u69a the host ran ahead of the
  GPU, so the GPU's own release looks like a step back. The double hook (cc451 "registered again" 66 times) is still
  a real difference from the console, but none of the step-backs comes from it.
- **Next (proposed, not started):**
  - find the bc5-cq0 site that stores to guest labels. The RIPs are 0x...918 in u70 and 0x...f88 in u69; the load
    base is not logged, so the next build must log it or symbolise the site.
  - Keep that thread from writing a label that the GPU writes itself, behind its own word. That is the faithful fix:
    on the console only the CP writes this label.
- Records: `rewind-test/raw/ib2-20261208/`; u69a/u70a logs on the box.


## 2026-12-08: the label writer found; u71 prepared (offline, not built)

- **The writer:** symbolised in the u70 build (`nm`/`objdump -l` on the box's binary; the page offset of the RIP
  is kept by the load). It is `SoftCp::write_timestamp_or_data`, the DATA_SEL 1 store (bc5LleAgc.cpp line 2155 in
  that unit). u69's RIP falls in the same function of its build.
  - It is called by `release_mem`/`event_write_eop` in `execute()`, the soft CP's replay on bc5-cq0.
  - lb451 (already in u70a) names every such write. In each one a dcb replay performs the title's RELEASE_MEM
    (event 0x28/0x2d, DATA_SEL 1) of a piece at +N of a guest buffer. The note on each is "in no buffer the job's marks
    cover; in no registered piece": 48 of 64, then 112 of 128 on 0x1055c002e0. The rest are job-copy pieces that
    the filter took off the GPU; those must stay on the CPU.
  - ml451 names the GPU side of the same values: "in-place piece of job #751". nr451's marks only go to the replay of
    the job that ran the piece in place. A replay of another job that reaches the same guest words performs them
    again on the CPU: late in u70a (stale, lower values), early in u69a (higher values).
- **Fix ns451** (`BC5_0451_REPLAY_INPLACE_ANY=1`, off in code; mkns451b.py on direct.cpp after mkrn451b.py,
  mkns451h.py on bc5LleAgc.cpp after mkrn451h.py):
  - the backend keeps a registry of guest pieces whose latest submit decision was "in place", by range and for every
    job. A later copy of the piece takes it out, since that job's own marks cover a copy.
  - `execute()` treats such packets as done, the same as nr451, but for whichever job ran them. Not after a failed
    submission. Interrupts still fire as for packets with GPU marks.
  - On the PS5 only the CP writes these labels.
- **Catcher-guard mg451** (`BC5_0451_LABEL_MONO`, normal build only; not faithful by itself):
  - labels the guest waits on with `==`/`>=` (WAIT_REG_MEM functions 3 and 5, seen in every replayed buffer, GPU-run
    or not) are recorded;
  - a host write of a lower value to one of them (wrap-aware) is named with its replay kind, buffer and thread;
  - with 1 it is skipped, with 2 only counted. u71a uses 2, so a remaining stale write shows and is not hidden.
- **u71 inputs (scratchpad kit, to be put on the box at the GO):**
  - u71.be = u70.be + mkns451b.py;
  - u71.args = u70.args + mkns451h.py;
  - u71.words = u70.words with three changes:
    - `RC_NATIVE` removed, so rn451 is off (IB2 is not the cause, and the native path is not needed for this test);
    - `REWIND_ALL=1` back, so the copies are as in u69a;
    - added: `RC_ONE_HOOK=1`, `REPLAY_INPLACE_ANY=1` and `LABEL_MONO=2`.
- **Test-applied** on the u70 laptop copies: direct.cpp +48 lines, bc5LleAgc.cpp +54 lines. Not compiled. The box
  build with -Werror is the first compile.
- **Expected in u71a:**
  - lb451 shows no "in no buffer the job's marks cover; in no registered piece" lines for the watched labels;
  - ns451 hit lines appear;
  - mg451 counts 0, and ml451/lt451 count 0 step-backs;
  - if the `==` waits are then met, the gfx no longer holds at `== 0x2da3`.

## 2026-12-08 13:06: u71 built, u71a started

- Box: boot 12:36, clean, 81 GB free; BOX-LOCK claimed 12:58.
- Build priv451u71 (build-u71.log): backend direct.cpp a2925900 after mkns451b.py; unit 0d6a3593 → 53eb7011 after
  mkns451h.py; normal c815279a, lean 221071ca. It compiled with -Werror on the first try.
- u71a (normal, 600 s, u71.words plus the u63 run words) started 13:06:12. The result follows in the next section.

## u71a result (2026-12-08 13:06-13:08, boot of 12:36): failed, step-backs remain, gfx timeout, box rebooted

- **Counts:** 33 step-back lines (ml451/lt451), 4 mg451 lines (a lower value written to an `==`-waited label,
  counted only, LABEL_MONO=2), 16 ns451 hit lines.
- **The first step-back:** label 0x1055c00200 went 0x134a -> 0x1331.
  - lb451 #1: a dcb replay wrote RELEASE_MEM event 0x2d, data_sel 1, data 0x1331, at +528 of a guest buffer, "in no
    buffer the job's marks cover; in no registered piece".
  - mg451: the writer was a dcb of 28 dwords, thread bc5-cq0.
  - ml451: the GPU had already released 0x1331 from the in-place piece of job #1022 (piece 3, +528).
  - The same packet was replayed again and again.
- **End:** gfx timed out at 13:07:54, the ring reset failed, and the box rebooted (fresh boot about 13:08).
- **Verdict:** ns451 is the third exclusion list (after rk451 and nr451) and it leaks like the others. The packet
  lay in no piece ns451's registry held at the replay's time (why is not shown), so the replay performed the GPU's
  release on the CPU, late and with an old value. The maintainer's point: this was fixed before, so stop patching
  gaps and invert the rule (u72).
- Log `u71a.log.zst`, kernel log `u71a.kern.txt` (box).

## u72 (2026-12-08 13:27-14:05, boot of 13:08): fix oa451, the replay rule inverted; one run, failed

**Why.** rk451, nr451 and ns451 each excluded one more class of GPU-run packets from the soft CP's replay and each
leaked (u71a). The maintainer's point: this was fixed before, so stop patching gaps. On the PS5 the CPU never performs
a command buffer's packets; only the CP does. So the replay may perform a packet only if BC5's filter positively took
it off the GPU image of that job. Everything else is the GPU's.

**Where BC5 decides that a packet runs on the CPU (the allow-list).** Read in the u71 sources (backend direct.cpp,
the shared policy.cpp, the unit):
- **What `policy::filter` NOPs in a GPU image:** the table's drops (default-op drop, so REWIND too); draws when
  drop_draws is set; gfx-only packets on a compute ring; packets at the root's drop offsets (pw439); WAIT_REG_MEM[64]
  on a label the IB never writes, or a register poll (unsatisfiable waits, self_waits_only); GDS accesses;
  WRITE_DATA to a register (DST_SEL 0); extra_drop opcodes; compute-form DISPATCH_INDIRECT outside its base;
  packets with an unmapped memory operand; the register catcher's finds; truncated packets at a buffer's end.
- **INT_SEL/EOP events** are not NOPs: the filter clears INT_SEL and the GPU still writes the data. The host fires
  the event as before (`release_mem`/`event_write_eop` with write=false), so these stay GPU-run writes.
- **Waits kept for the GPU** (ring order, xq439/xq448) are marked GPU-run (`set_gpu_executed(p, len, {0})`): not
  performed.
- **A replay after a failed submission** (tr448f) runs whole on the CPU, unchanged.
- **A replay with no marks after a submission that did not fail:** nothing is performed (counted; 0 in u72a).

**Build `priv451u72`** = u71 + `mkoa451b.py` (backend, last in u72.be) + `mkoa451h.py` (unit, last in u72.args):
- backend direct.cpp `a2925900` -> `db297e79`, archive `5c7b190c`, 0 warnings, reference member `c71682a4`;
- unit `53eb7011` -> `b446d335`; normal `9aa437ee`, lean `c38209d3`; rc 0, 0 errors with -Werror on the first try.
- The laptop test-apply gave the same md5s.

**oa451** (`BC5_0451_REPLAY_ONLY_OFFGPU=1`, off in code, normal and lean):
- **At filter time, per job** (thread-local, handed to the host by `bc5_oa451_take` on the submitting thread, before
  the marks leave it):
  - the IB's own packets the filter NOP-ed, in `r.executed_offsets`' offsets (split by fl439's segments the same way;
    on the host mapped back by mec_back/fl_back and split by chain segments as chain_mark_executed does);
  - the same for every copied job piece (the complement of its executed offsets);
  - a piece run in place gets none;
  - a piece whose tail after a REWIND is hooked (rc451, dh451) or chained (rn451) gets none at or past the REWIND.
    That tail range is marked as "a continuation's": each continuation piece's NOP-ed packets go into a registry by
    guest address (latest build wins), read only for such ranges.
- **On the host,** the job's marks carry it (`GpuDone.done` 2 or 3, set only with the word on). `execute()` sets
  done = not allow-listed, last, over every earlier exclusion. Not after a failed submission.
- **Words:** u71.words with `REPLAY_GPU_DONE=0`, `INPLACE_NOREPLAY=0`, `REPLAY_INPLACE_ANY=0`, plus
  `REPLAY_ONLY_OFFGPU=1`; mg451 at LABEL_MONO=2; lb451, ml451, lt451 and hw451 on. Plus u71a's five run words
  (110 words), by `run451u63.sh`.

**u72a** (normal, 600 s, started 13:57:49, clean boot of 13:08, no GPU line before it):
- **The inversion holds:**
  - 0 lb451 lines "in no buffer the job's marks cover";
  - 0 mg451 lines;
  - no replay without marks after a good submission.
  - The replay left 180,000+ write/wait packets to the GPU and performed only allow-listed ones: 18 oa451 lines,
    all RELEASE_MEM (op 0x49), first from job copies, later from continuations.
- **Not fixed: 6 step-backs** (ml451): 4 on 0x1004278ba0, 2 on 0x1055c002e0. Examples:
  - 0x1004278ba0 0x86b -> 0x86a, the lower value released by continuation #17169 on the GPU;
  - 0x1055c002e0 0x4107 -> 0x402e: 0x402e released by continuation #22953 on the GPU, built 0.9 ms before.
- **The CPU writes of the watched label are now allow-listed releases.** All five lb451 lines are RELEASE_MEM
  (data_sel 1, dst_sel 1, int_sel 0, events 0x28/0x2b/0x2d) of 0x1055c002e0 (data 0x40a6, 0x40c3, 0x4107, 0x41ab,
  0x420d). Each one is "in a buffer the job's marks cover, filtered off the GPU there; in an rc451 piece, filtered off
  the GPU there".
  - So `policy::filter` NOPs these label releases in both the job copy and the continuation. The CPU performs them
    after the job's fence, out of order with the GPU's releases of the same label from other images.
  - ml451 names 0x4107 also as released by the in-place piece of job #3175 (piece 370 +0). The same guest words
    run in place in one job and are copied with the release NOP-ed in another. cc451 logged 214 "release built
    into two images" lines.
- **End:** compute ring timeouts from 14:00:45 (comp_1.1.1 first, then 1.2.0, 1.1.0, 1.3.0, 1.3.1, 1.2.1, 1.0.1).
  Every ring reset succeeded ("device wedged, but no recovery needed"), devcoredump `20261208-140046-devcd1.txt`.
  Flips stopped at 2,194 calls. The emulator ignored TERM and was killed at 14:05 (exit 137). Box up.
- **Files (box):** `u72a.log.zst`, `u72a.kern.txt` (streamed), `u72a.kern-journal.txt` (journalctl -t kernel for
  the run); the quick-dump extra list was restored by the run script. Screenshots (top only):
  `~/bc5-data/priv/t4/135749/`.
- **Verdict:** with the rule inverted, the CPU no longer performs packets the GPU runs (no "in no buffer" class left).
  The remaining step-backs come from releases that BC5's filter itself takes off the GPU and hands to the late CPU
  replay. On the console the CP performs them in stream order. Next: name the filter's drop reason for these
  RELEASE_MEMs. Unmapped at filter time is a candidate, unproven (lm451 maps label operands only after the scan).
  The faithful fix is to keep them on the GPU rather than replay them.
- No further run on this boot (GPU lines). BOX-LOCK released 14:06. 76 GB free on /var/home after the run (the
  title's package cache).

## u72a read offline, and u73 prepared (2026-12-08 afternoon, the top's order; read-only box access, not built)

**(1) Which filter rule NOPs the five label RELEASE_MEMs?** None of `policy::filter`'s rules fits them as they read
at the replay:
- The table rewrites RELEASE_MEM (INT_SEL cleared; pm4-policy.tsv `op 0x49 rewrite`) and does not drop it.
  RELEASE_MEM is not graphics-only, and these jobs are on the gfx ring anyway.
- Root drop offsets cannot apply: the continuation's options clear `drop_offsets` (rc451's build), and the same
  packets are "filtered off" there too.
- A packet at +0 or +46 of a buffer is not truncated.
- **Unmapped operand: refuted by the log.** lm451's pre-scan (LABEL_MAP=1) asks the same `opt.mapped` for every label
  operand of the IB and of every piece of each job, and prints each call (up to 40). u72a has 0 such lines, so no
  label operand was unmapped at any job's filter. The continuations use the same `opt.mapped`.
- **What the log shows instead: the title reuses its command memory.** The guest address 0x104b600100 (lb451 #5, the
  release of 0x420d at +0) is run by continuation 24342 as 49 dwords and by continuation 24606 as 18 dwords (pm451).
  - The replay runs after the job's fence and reads the guest buffer as it is then. The allow-list is by offset. So
    a packet the filter took off the GPU at filter time can be replaced at the same offset by the title's next
    RELEASE_MEM, and the CPU then performs that one.
  - This fits the first step-back exactly. The CPU wrote 0x4107 (lb451 #3, line 8541 of the log). Then the GPU's
    continuation #22953 released the older 0x402e (step back #1, line 8553). ml451 names the later job #3175's
    in-place piece as a releaser of 0x4107: that job runs the rewritten words on the GPU, where they belong.
  - So the five are not label releases the filter dropped. They are other packets the filter dropped (which rule is
    not logged) whose memory the title had rewritten by the replay's time. This is a hypothesis to be proven by u73's
    catcher.
  - It also explains u69a's "the host ran ahead of the GPU" (CPU writes of higher values). The old rule replayed far
    more packets, so it was exposed to the same reuse far more.
- **So the top's candidate fix (map the operand before the filter decides) has nothing to act on.** It is not
  in u73. u73 names the rule and the words instead.

**(2) u73 = u72 + os451** (`mkos451b.py` last in the backend list, `mkos451h.py` last in the unit list; test-applied on
the laptop copies of u72's sources: direct.cpp `db297e79` -> `61e31560`, unit `b446d335` -> `da49abe1`; not compiled):
- **Catcher** (on with oa451). Every allow-listed packet keeps two things from filter time:
  - the reason the filter dropped it, one letter in `policy::filter`'s order: t truncated, T the table, d drop_draws,
    g gfx-only on a compute ring, o a root drop offset, w a dropped wait, G GDS, r a register WRITE_DATA, x
    extra_drop, m MEC indirect, u an unmapped operand, ? none;
  - an FNV hash of its words.
  - The backend logs write ops taken off the GPU with their reason and words (first 16, then powers of two, with
    totals per reason).
  - The host hashes the guest's words at the replay. It logs each allow-listed write/wait it meets (job copy or
    continuation, reason, same or CHANGED words), with running counts.
- **Fix `BC5_0451_REPLAY_SAME_WORDS=1`** (off in code; normal and lean): an allow-listed packet whose words changed
  since the filter is not performed. It is not a packet of this job. This keeps the rule "only what BC5 took off this
  job's GPU image".
- **u73.be** = u72.be + `mkos451b.py`; **u73.args** = u72.args + `src/libs/bc5LleAgc.cpp=mkos451h.py`;
  **u73.words** = u72.words + `BC5_0451_REPLAY_SAME_WORDS=1`.
- **Expected in u73a:**
  - os451 lines for RELEASE_MEM show "CHANGED" with the old packet's reason (likely r, a marker WRITE_DATA, or w);
  - no CPU write of a watched label (lb451 0, mg451 0);
  - the step-backs gone if (3) below does not add its own.
  - If a RELEASE_MEM shows "the same" words with a reason, that reason is the rule to fix next.

**(3) cc451's 214 "release built into two images" lines** (u72a):
- **133 are job copy + job copy.** The same guest release words are in the images of two jobs, a median 33 ms apart
  (up to 104 ms). With the memory reuse above, these are most likely two title submissions of the same reused buffer
  (a static release value), each run once. Not a double run by BC5.
- **71 are a continuation + an in-place piece of the same job,** and 8 are a continuation + a nested continuation.
  - The job's piece list is collected by walking IB packets, including those in a REWIND's tail as it reads at
    submit. So a piece reached only through a tail is both copied into the continuation and listed as an in-place
    piece of the job.
  - It runs twice only if something in the job image reaches the in-place copy. The parent's tail is replaced by the
    hook, so only the continuation's copy runs, unless the job's own IB also calls that piece directly.
  - None of the step-back values (0x402e, 0x4117, 0x86a, 0x86b, 0x888, 0x889) appears in a cc451 line.
  - So no GPU double run is shown. It is not excluded either, since cc451 throttles its lines.
- **Proposed, not built: a catcher first.**
  - At the job image's final layout (lt451's point), mark each in-place piece reachable from the job image (follow
    the image's own IB packets, hooks excluded).
  - Log any in-place piece also held by a kept continuation and reachable from both: that is a real double run.
  - Only then a rule: a piece reachable only through a hooked tail is not listed as an in-place piece of the job.
- No box write, build or run for this section.

## u73 (os451) built; u73a void, u73c, u73d: the ~85 s death (2026-12-08)

**Build u73:** normal c9ad5d95, lean a7b93544, archive 302254db (u72 + mkos451b.py/mkos451h.py; the fix word
`BC5_0451_REPLAY_SAME_WORDS` was 0 in every run below, so os451 only logged).

**MangoHud per run:** u71a, u72a, u73a, u73c ran with MangoHud ON (the launcher's default, "host menu: MangoHud
shown"). From u73d on, by the maintainer's order, runs pass `KYTY_BC5_MANGOHUD=0` (the launcher's own switch;
run451u63.sh needs no change, the word goes in as an extra word). Frames are counted from BC5's log (flip calls,
ls451), not from MangoHud.

| run | MangoHud | first held job (sw451, ~4 s in flight) | death | step-backs (lt451/ml451) | reasons |
|---|---|---|---|---|---|
| u71a (u71) | on | dcb, `==` wait on the trace label, value already 0x50 past it | ~84 s after first frame, gfx reset failed | 4/5 | - |
| u72a (u72) | on | acb, `>=` wait on a compute counter label, value one short (0x894 for 0x895) | passed; died at ~168 s | 0/6 | - |
| u73a | on | acb, no standing wait found | frames stop ~95 s; void (menu opened, box reset by hand) | 0/0 | T:1430621 r:4096 u:9 |
| u73c | on | dcb, `==` wait on the trace label, value 0x32 past it | ~83 s, gfx reset failed, box down | 0/0 | T:520657 r:2048 u:8 |
| u73d | **off** | acb, `>=` wait on a compute counter label, value one short (0x66f for 0x670) | ~81 s, gfx reset failed, box down | 1/1 | T:379038 r:2048 u:5 |

**What the deaths share** (u71a, u73a, u73c, u73d; u72a passed this point):
- The same game moment, not the same wall time: each dies 80-85 s after the first frame, exactly while the title's
  file reads double (about 4,100 at 61 s, 8,100-8,600 at 91 s: a load). u72a was at the same place at 91 s
  (8,362 reads) with frames still advancing, and died later in the same `>=` one-short form as u73d.
- Two forms of the held wait at that moment: (A) a dcb `==` wait on the trace label that the counter already
  passed (u71a, u73c); (B) an acb `>=` wait on a compute counter label one short (u73d, and u72a at 168 s).
- The order in the kernel log is always: compute rings time out first (resets succeed), then gfx_0.0.0 times out
  and its reset fails, and gpu-watch reboots the box.
- The gfx CP is at a different place in each dump (devcoredumps under captures/devcoredump): a guest DCB (u71a,
  u73d), the rc451 pool (u73c, 989 of 1285 waits unmet, first an ME wait at depth 3), KytyPlus' own buffer (u73a,
  and u72a's later death). So it is not one stuck draw (not F956's form): gfx is held behind labels that the
  timed-out compute work would have written.
- MangoHud is not the cause (u73d off, same death). os451 is not the cause either: u73.words = u72.words +
  `REPLAY_SAME_WORDS=0`, u73.be/args = u72 + os451 only, and u71 (without oa451 and os451) died the same way.
  u72a's pass is one sample; it does not yet show that u72 differs.
- u73d's step-back on the trace label (0x2d5e -> 0x2d3f, 1.5 s before the record) was written by continuation
  #382 piece 3, built 28 ms before: a continuation released a value its tail held when it was built, after the
  counter had moved 31 values on. The same stale-continuation form as u72a's step-backs, now without any
  allow-listed replay; it is a GPU-side write of an rc451 image.

**The 'u' drops (5-9 per run):** not named by the logs. os451 prints only write ops (0x49, 0x47, 0x37, 0x40, 0x1e)
and only the first 16 and then powers of two; all printed lines are 'r' (0xc343 marker WRITE_DATA). So the 'u'
packets are either non-write packets with an operand outside the GPU map (a wait or a copy) or write ops after
#16. Naming them needs a one-line change: print every 'u' (op, words, operand address) unthrottled.

**Overlay with direct display (u73a, read from the code; not built):**
- Who writes what: on the direct path the title's frame is a wl_buffer on a Wayland subsurface above SDL's window.
  Option C: SDMA copies the guest's display buffer into one of three VRAM BOs per geometry, and that BO is what
  KWin shows. The Vulkan path (KytyPlus' presenter) writes the swapchain images of SDL's own surface. The host
  menu (settingsOverlay) and MangoHud (a Vulkan layer on that swapchain's present) draw only into those swapchain
  images.
- So no buffer is written by both paths. But two surfaces show at once: the subsurface covers the swapchain.
  To show the menu, videoOut calls `wl452::hide()` and presents through Vulkan (the paused, IME-refresh and blank
  paths). The title's next direct flip commits the subsurface again, so the picture alternates between the title's
  frame and the Vulkan frame. That is the flicker.
- Each such Vulkan present is real graphics work on the gfx ring behind the title's jobs. This is the same wait
  that xg451 (COPY_OFF_GFX) removed from direct flips, so the present thread can stall the flips. This part is
  inferred from the code and not proven in a run.
- u73a's timing: frames stopped at ~95 s, the job timeout came at 94.8 s, and the menu opened at ~123 s. So the
  stall came before the menu, and the menu did not cause it.
- Single-path proposal (run-time state "direct display on", never per title):
  - While the presenter is up, nothing goes through Vulkan to the screen.
  - The menu and the fps text are drawn by the CPU into a small buffer on a second subsurface above the title's.
    That buffer is committed only when the menu changes, and the title's subsurface is never hidden for it.
  - MangoHud is not loaded. The fps comes from the wl452 frame log.
  - Vulkan stays only as the per-flip fallback the presenter already decides at run time (format refused, commit
    failed).
  - Until that is built, the menu and MangoHud are not offered while direct display is on.

**Proposed next:**
1. Run u72 (priv451u72, unchanged, MangoHud off) once on a clean boot. This repeats a closed run, and the reason is
   written: it decides whether u72a's pass past the load was chance. If it dies at ~85 s, u72 and u73 behave the
   same, and the bug is in the work at the load.
2. Then a catcher-only build: name every 'u' packet, and log every rc451 continuation that releases a value older
   than the label's current value when it runs (the u73d step-back form).

## u74 prepared (oa451 with rn451), u75 catcher kit, overlay plan (2026-12-08)

**Decision (the top's):** no plain repeat of u72. Run oa451 (the CPU performs only packets taken off the GPU)
together with rn451 native REWIND (u70's form). u70a's 3 step-backs with rn451 were CPU replay writes, which oa451
now removes.

**Do oa451 and rn451 compose? Not in the u73 build.**
- In the soft CP's `execute()`, rn451 marks every packet from a native REWIND on as done (`t_rn451_nest > 0`: the
  GPU runs it from the title's memory). The oa451 line right after it sets `done = oa == 0`, which overwrites that.
- The allow-list comes from the job copy's filter. The filter also read the dwords after the REWIND before rn451
  replaced them with its CHAIN and NOPs (and the same for a continuation's nested REWIND).
- So a packet the filter dropped there (a 'T' or 'r' op, or a write) would be performed by the CPU while the GPU
  also runs it natively from guest memory. That is the old TODO ("nr451 must record the root's chained range"),
  on the host side.
- **Fix on451** (`BC5_0451_OA_NATIVE_SKIP=1`, off in code; mkon451h.py, unit, after mkoa451h.py/mkos451h.py):
  inside a native range oa451 performs nothing. A line (normal build, first 16 then powers of two) counts the
  allow-listed packets met inside a native range either way, so the case is visible with the word off too.
- So u74 is a build: **u74.be = u73.be; u74.args = u73.args + `src/libs/bc5LleAgc.cpp=mkon451h.py`.** It was
  dry-applied to the u73 unit (one function and one line changed); not compiled yet.

**u74.words = u73.words with these changes (113 words):**
- `BC5_0451_REWIND_ALL` removed (u70a's form; off unless "1"). With rn451 a REWIND rc451 would hook is chained to
  in place, and REWIND_ALL widens what rc451 hooks to every REWIND, VALID or not. That was the u69 form u70
  deliberately left.
- `BC5_0451_RC_ONE_HOOK=1` kept (u70a had it, and so has u73): a REWIND that falls back to rc451's hook gets one
  record only.
- Added: `BC5_0451_RC_NATIVE=1` (needs `BC5_0451_INPLACE=1`, which is set), `BC5_0451_OA_NATIVE_SKIP=1`,
  `KYTY_BC5_MANGOHUD=0`, and the five run words in the file itself (`BC5_0451_CLEAR_AT_FLIP=2
  BC5_0451_COPY_OFF_GFX=1 BC5_0451_FLIP_CYCLE_BREAK=1 BC5_0448_CQ_ONE=0 BC5_0451_RC_FREE_STALE=1`). So
  run451u63.sh gets no extra words.
- Unchanged from u73: `REPLAY_ONLY_OFFGPU=1`, `REPLAY_SAME_WORDS=0`, `INPLACE_NOREPLAY=0`,
  `REPLAY_GPU_DONE=0`, `REPLAY_INPLACE_ANY=0` (rk/nr/ns off), `LABEL_MONO=2`, `RC_RECYCLE=1`, `RC_POOL_FULL=1`.

**u75 catcher kit** (mkuc451b.py, backend, after mkos451b.py; apply last, not built). It was dry-applied to u73's
direct.cpp; not compiled.
- uc451 (`BC5_0451_U_DROPS=1`): every filter drop for an unmapped operand (reason 'u'), up to 512, with its op, its
  first eight words and the first operand address missing from the GPU map.
- sc451 (with ml451): at a step back whose older value comes from a continuation, the continuation's release value
  is read again at its guest source address. The line says "the same as built" or "REWRITTEN since the build", with
  the build age. The guest address is kept only when the copied header equals the source header at the build.
- nc451 (with rn451): every 10 s of submits, rn451's counts: chained in place at submits and in images, fallbacks to
  rc451's hook (unmapped, no room), host replay skips.

**Plan, accepted as the direction, not now: one path to the screen while direct display is on.**
- When the presenter is up (run-time state, never per title), nothing goes to the screen through Vulkan.
- The host menu and the fps text are drawn by the CPU into a small buffer on a second Wayland subsurface above the
  title's. That buffer is committed only when the menu changes; the title's subsurface is never hidden for it.
- MangoHud is not loaded. Frame times come from the wl452 frame log.
- Vulkan stays only as the presenter's own per-flip fallback (format refused, commit failed, presenter dropped).
- Until it is built, the menu and MangoHud are not offered while direct display is on.

**u74 changed (the top's, fixes-first rule):** u74 also carries u75's catchers in the same build.
- **u74.be** = u73.be + `mkuc451b.py`.
- **u74.args** = u73.args + `src/libs/bc5LleAgc.cpp=mkon451h.py`.
- **u74.words** = the 113 above + `BC5_0451_U_DROPS=1` (114 words).
- sc451 and nc451 have no word of their own (they ride on ml451 and rn451).
- The u74 run is u74a: normal, 600 s, MangoHud off.

## u74 built, u74a: rn451 + oa451 die at the same load, and the trigger is named (2026-12-08)

**Build priv451u74:** normal 80d224a1, lean 4a7f33ae, archive e58ec785; backend direct.cpp aaae13d9 (+ mkuc451b.py),
unit 243ede79 (+ mkon451h.py); 0 errors, 0 warnings. The u75 catchers are in it.

**u74a** (normal, 600 s, u74.words, MangoHud off; fresh boot 15:18, start 15:32:22):
- The first frame came at the usual time. At 91 s after it: 2,105 frames, 8,001 file reads (the load).
- **About 91 s, three lines in a row:**
  1. uc451 'u' drop #1: an INDIRECT_BUFFER (op 0x3f, CHAIN) in a gfx job's piece, with **address 0 and size 0**:
     `c0023f00 00000000 00000000 2f300000`. It sits right after a REWIND in the same guest buffer, 2 dwords on.
  2. rn451: that REWIND, with VALID clear at the submit, chained in place: **#1, the only native REWIND of the run**
     (nc451: 0 before it; cz451: no other piece held a REWIND with VALID clear).
  3. lt451: two TORN pairs in the next jobs.
- **95.4 s after the first frame:** job timeout (LOAD STALL). The first held job is an acb whose `>=` wait on a
  compute counter label is one short (0x871 for 0x872): form B. wg451 shows the gfx CP in a BC5 slot with no
  unmet wait.
- **Kernel, 15:34:16:** eight compute rings time out (resets succeed), then gfx_0.0.0. Its first reset succeeds;
  the second at 15:34:27 fails, and gpu-watch reboots the box. Flip calls 2158. Devcoredumps 20261208-153416 and
  -153427.
- **Catchers:**
  - step-backs 0, so sc451 had nothing to print;
  - on451: 0 allow-listed packets inside a native range;
  - uc451: 1 'u' drop (the one above);
  - nc451: 1 native REWIND, 0 fallbacks, host replay skips 0.
- **Records:** u74a.log.zst, u74a.kern-journal.txt (-b -1). The quick-dump list was restored and the lock released.
  Screenshots on the box only.

**The trigger, common to every run:** the same gfx REWIND is the first one in each run whose VALID is still clear
at the submit, and it comes at the load:
- u72a, u73c and u73d: it is rc451's **continuation #1** (the REWIND in that buffer). Its chain grew from 3, 8
  and 18 pieces at registration to 300, 367 and 297 at the fence. ry451: 1 of its pieces changed after the copy.
- u74a: it is rn451's only native chain.

Both ways of running it (a copied continuation, or the title's own memory in place) die 3-5 s later. Right behind
this REWIND sits a CHAIN to address 0 that the title fills in only when it sets VALID.

**Reading** (an inference, not proven):
- What breaks is the title's late-written chain behind a REWIND, not the CPU replay (oa451) and not MangoHud.
- With rn451 the CP should wait at the REWIND and fetch the CHAIN once VALID is set. It still hung. So either the
  CP fetched the CHAIN words before the title wrote them (prefetch past the REWIND), or the chained 300+ pieces
  contain a wait that BC5's work elsewhere leaves unmet.
- Next, to be decided: catch what the CP actually read at that CHAIN (the guest words at VALID time against the
  submit time), and whether the GPU ever got past the REWIND (a write marker after it).

## u74a's devcoredumps read; u76 prepared (pv451) (2026-12-08)

**Where the gfx CP stood** (devcoredumps 20261208-153416 and -153427, wg451/pc451 record of 15:34:13):
- CP_IB1_BASE was inside BC5 slot 19 (+0x6160): job gp #2240, kernel seq 2164. CMD_BUFSZ 0x2de, 0xb6 still to
  fetch (0 in the second dump). CP_IB2_BASE 0x800100015000 with BUFSZ 0, the same value as in every earlier dump
  and not BC5's. RB_RPTR 0x50e in the first dump, 0x3 in the second (after the first reset).
- pc451's marks:
  - The REWIND's job (gp #2216, seq 2160) entered all its pieces.
  - The next three gfx jobs (seq 2161, 2162, 2163) entered all their pieces (158, 142 and 48), two of them in
    buffers right next to the REWIND's.
  - Job #2240 (seq 2164) had run 79 of its 142 marks; the newest is a 726-dword piece of a guest buffer far from
    the REWIND's.
- So the gfx ring had gone **past the REWIND and its chain**. The CP was not parked at the REWIND, not inside the
  chained buffers, and not at address 0. It stood 4 jobs later.
- Its state: CE_PARSING_PACKETS, ME_HAS_ACTIVE_CE/DE_BUFFER_FLAG, **CE_WAITING_ON_CE_BUFFER_FLAG**, ROQ_INDIRECT1
  busy. That is a constant-engine / draw-engine buffer-flag wait in the middle of job #2240, while eight compute
  rings had also timed out.
- The REWIND still marks the moment (the load), but it is not where the GPU stops.

**What a CHAIN to 0, size 0, behind a REWIND means, and what BC5 does with it:**
- On the console it is the title's placeholder: the title writes the CHAIN's address and size, then sets the
  REWIND's VALID; the CP waits at the REWIND and fetches what follows only then.
- What BC5 does, from the code:
  - rn451 (u74) writes its own CHAIN to the guest REWIND and NOPs the rest of its copy. So the CP reads the
    REWIND, the CHAIN and everything after them from the title's memory, unfiltered and after VALID.
  - rc451 (u72/u73) copies the tail only once its poller sees VALID.
  - ix451 runs no piece in place that holds a REWIND with VALID clear (cz451: 0 such pieces).
  - The 'u' drop is the filter reading the copy at submit time, and that copy's words are NOPed or never run.
  - oa451 performs nothing past the REWIND: the soft CP stops there, and on451 counted 0.
- So **BC5 runs no word behind a not-yet-VALID REWIND before VALID**, in any of the three paths. The proposed rule
  holds already. No fix is proposed: none would change what the GPU ran.
- One real difference remains in the native path: the chained tail runs unfiltered. The register-marker and
  default-op drops the filter would make in a copy are not made. u74a's next three jobs ran through it, so it is
  not shown to matter.

**u76 = u74 + pv451** (mkpv451b.py, backend, after mkuc451b.py; not built):
- `BC5_0451_PRE_VALID_WATCH=1` (catcher, off in code, normal only). For the first 8 REWINDs rn451 chains in place
  with VALID clear, a thread reads the REWIND and the 6 dwords after it from the title's memory: at the submit,
  then every 0.2 ms, printing each change with its time since the submit and the VALID bit, until 5 s after VALID
  (30 s at most), then a final line. This shows the CHAIN going from address 0 to what the title writes, and when,
  relative to VALID.
- No GPU marker after the REWIND. In the native path the CP runs the title's own memory from the REWIND on, and a
  CHAIN does not return, so BC5 has no place the CP reaches after it without writing into the title's memory (not
  faithful). The devcoredump's CP_IB1 and pc451's marks of the next gfx jobs answer the question, as above.
- **Kit:** u76.be = u74.be + `mkpv451b.py`; u76.args = u74.args; u76.words = u74.words +
  `BC5_0451_PRE_VALID_WATCH=1` (115 words).

**Correction, the same day: the gfx stop is not a CE/DE wait.** I read the CE flags without checking the history
first.
- **History:**
  - exp 0376: `CP_STALLED_STAT1 0xc00` and `CP_STALLED_STAT3 0x800 CE_WAITING_ON_CE_BUFFER_FLAG` are in all 9
    *healthy* first-title dumps too: they are the idle CE's state.
  - u29p (this experiment, F956): the CE counters (CP_CE_COUNTER, CP_DE_CE_COUNT, CP_DE_DE_COUNT, ...) read 0 and
    the CE IB1/IB2 were empty, which ruled the CE/DE interlock out. The u68-era section repeated that, adding that
    pc451/vd451 walks never showed a CE-counter packet.
  - The policy table has no row for 0x80-0x89, so they are default-op drops ('T') in every copy. The r3 port survey
    (exp 0405 G22) parked them as "later".
- **All five devcoredumps of today** (u71a, u72a, u73c, u73d, u74a) show `CP_STALLED_STAT1 0xc00`, the baseline.
  The u63 dump list holds no CE counter registers.
- **What job #2240 really stood at** (gp451 and cr451 records): piece 79 +4, a PFP `WAIT_REG_MEM >= 0x875` on a
  compute counter label, value 0x874, not met in the CPU, L2 or memory view. This is form B on the gfx ring.
  - Its writer is compute job 2238 on ring 2 (`R 0x875`), which never ran: the compute rings are held.
  - The oldest held compute job (#2225, ring 6) waits `>= 0x872` (now 0x871) on another counter. The gfx releases
    of that counter are in title memory that BC5 never copied for the jobs that should run it: cr451 says "no BC5
    copy of its own" for 2216 (the REWIND's job), 2223 and 2227.
  - Those pieces are reached only through the late-VALID REWIND's chain, which the CP runs from the title's memory.
  - cr451 reads the guest words now, and the title has since rewritten that memory (job 2216 "releases 0x876"),
    so the walk cannot show what the CP read then.
- **Reading:** a gfx-compute counter cycle. The compute side waits for a gfx release that lives in the chain behind
  the late-VALID REWIND, and that release did not land (one short). This joins the trigger and the stop.
- So no CE/DE catcher in u76: the history refutes it, and the data shows a memory wait. Instead pv451 walks the
  chain at VALID.

**pv451 extended:** at the moment VALID is first seen, the watch thread walks the chain from the REWIND as the CP
will fetch it (process_vm_readv, so an unmapped page ends a buffer instead of faulting):
- INDIRECT_BUFFER calls are followed to depth 4, and a CHAIN ends the current buffer;
- at most 4096 buffers;
- every RELEASE_MEM and WRITE_DATA is printed with its destination, value, buffer and offset (512 lines at most);
- a CHAIN still unwritten at VALID is named.

At the next stop, the one-short value (0x872 above) can be looked up in that list. The u76 kit is unchanged
(mkpv451b.py only grew).

## u76a (run by the top, 22:18:31; build priv451u76 = u74 + pv451) (2026-12-08)

- **Result:** the same stop. A job timeout 82.3 s after the first frame (1933 flips). At 22:20:12 the compute rings
  timed out, then gfx_0.0.0, and gpu-watch rebooted the box. Records: u76a.log.zst, u76a.play.log, u76a.kern.txt;
  screenshots on the box only.
- **Held at the stop:** form B on both sides, as in u74a.
  - acb #2006 (ring 3) waits `>= 0x792` on a compute counter label at 0x791.
  - gfx job 2014 waits `>= 0x794` at 0x793 on another counter, whose writers are compute jobs (2015, ring 3).
  - **New:** wg451 puts the gfx CP_IB1 at a guest address (0x104b0819d4), outside BC5's slots and pool. The CP is
    running the title's own chain, not a BC5 job image (in u74a it was in a BC5 slot).
- **pv451, the only native REWIND with VALID clear** (0x1055c00c20, in the 14-dword piece at 0x1055c00c00):
  - At the submit: `REWIND VALID 0`, then `CHAIN 0 size 0`.
  - At +6.059 ms: VALID set, and the CHAIN reads 0x104b600100, size 0x22.
  - At +106 ms the same CHAIN reads 0x104c540100, size 0x46, with VALID still 1. The title rewrote the slot for its
    next use; BC5 chained this REWIND natively only once (rn451 #1).
  - **The walk at VALID** (3 buffers, 2 releases):
    - the work buffer 0x104b600100 releases 0x31ec to the trace label;
    - it chains to the next slot, 0x1055c00c80: a RELEASE_MEM of 0x1d57 to a frame counter, then a REWIND at +8
      (0x1055c00ca0, VALID clear), then at +10 a CHAIN to 0 that is still unwritten.
  - So the title keeps a ring of slots, each "release, REWIND, CHAIN to the next work". Each link is gated by its
    own REWIND, and the CP waits at it natively (on451 shows the soft CP reached 0x1055c00ca0 and performed
    nothing).
  - No release to the compute-waited counters is in the walked part.
- **Reading** (not proven): once BC5 chains into the first slot, the gfx CP follows the title's slot ring and stays
  in title memory. If the work the title links into later slots is also what it hands BC5 as separate gfx submits
  (u72a: the same guest buffers ran inside BC5 jobs, at "another size"), the releases the compute rings wait for sit
  in BC5 gfx jobs queued behind a CP that never comes back. Or they run twice in two orders. Either way a
  gfx-compute counter cycle.
- **Proposed for u77, on paper:**
  - **Catcher sl451:** keep watching every slot of the ring (each link's REWIND and CHAIN, with times) and log
    every CHAIN target the title writes. At each gfx submit, say whether its IB or a piece address equals a target
    already linked, or linked later (with the times). At a stop, print where the CP's IB1 sits in that list.
  - **Fix candidate** (`BC5_0451_STREAM_ONCE`, its own word, off in code): if the catcher shows the same buffers
    reached both ways, a gfx submit whose buffer the title has linked into the live slot ring is not submitted again.
    It is marked done when the ring's release past it lands, so each buffer runs once, in the title's order.

## u77 prepared (sl451 catcher + so451 fix), not built (2026-12-08)

**What the PS5 does here:** its CP simply follows the title's REWIND slot ring, so a buffer the title links there is
reached that way only.

- **sl451** (mksl451b.py, backend, after mkpv451b.py; `BC5_0451_SLOT_RING=1`, catcher, off in code):
  - **The tracker:** it starts at rn451's first in-place REWIND, which is the ring's first slot. A thread reads
    each slot's REWIND and its CHAIN every 0.2 ms. When VALID is set and the CHAIN target is new, it logs the link
    and walks the chain from the target (CHAIN ends only). Every buffer start it passes is a "reached" address; a
    REWIND it meets is the next slot.
  - **At each dcb submit** (unit, mksl451h.py): it logs whether the ring already reaches the buffer (with the gap),
    and each buffer the ring reaches after BC5 received it as a submit.
  - **At BC5's record:** the slot list with each slot's current words, the last 32 links, and where CP_IB1 sits
    against them.
  - **Lean:** the tracker is in the lean build too, off by word. One backend archive serves both builds, so it
    cannot be compiled out of lean.
- **so451** (`BC5_0451_STREAM_ONCE=1`, fix, off in code, normal and lean): in submit_one, before ADR 0010's
  chain_append, a dcb that the live slot ring already reaches is not submitted again. The GPU reaches it through the
  title's ring, and the soft CP does not replay it (as in rn451's native range).
  - The trigger is run-time state only: a buffer reached by a ring that rn451 chained into.
  - **Limit:** a dcb submitted before the title links it is not caught. sl451's "reached after its submit" count
    shows whether that case is the common one.
- **Stand-in dry apply:** on the u76 copies (direct.cpp u73 + uc451 + pv451; unit u73 + on451), both scripts apply.
  Not compiled.
- **Kit:**
  - u77.be = u76.be + `mksl451b.py`;
  - u77.args = u76.args + `src/libs/bc5LleAgc.cpp=mksl451h.py`;
  - u77a.words = u76.words + `BC5_0451_SLOT_RING=1 BC5_0451_STREAM_ONCE=0`;
  - u77b.words = the same with `STREAM_ONCE=1`.

## u77a: sl451 refutes the double-submit hypothesis; the box rebooted on a compute ring timeout (2026-12-09)

**Build and run**

- **Build:** priv451u77, normal 429f1773, lean 545c6a96. The first build stopped: `sl451::where` was called from
  global scope without `bc5::direct::`, and the stand-in did not compile the patched source. The fix is in
  mksl451b.py.
- **Run u77a:** normal, 117 words (u77a.words: MangoHud off, `SLOT_RING=1`, `STREAM_ONCE=0`).
  - Boot 00:09:22 on module 0011, bc5_vm_nohole 4, start 00:22:59.
  - Not a clean run: it presented to about t 91 s, 1961 flips.

**How it died**

- **About t 91 s:** rn451 chained its first native REWIND in place, at the same slot as u74a and u76a. One 'u' drop
  followed: the CHAIN to 0 behind it.
- **00:24:34:** BC5's stall record. gfx jobs 2018, 2023, 2029 and 2033 waited `>=` on counter labels one short
  (0x7ad/0x7ae/0x7af against 0x7ac/0x7ae). Their releases are in compute jobs 2035-2040 (rings 0, 1, 3, 4, 5, 6),
  which are in flight.
  - This is stop form B again.
- **00:24:42:** the kernel logged a ring comp_1.1.0 timeout (thread bc5-cq3, seq 37 of 39). The ring reset failed,
  and gpu-watch crashed the kernel for a reboot.
  - New boot 00:25:20.

**sl451 at the record**

- **Ring size:** 254 slots, 305 links, 436 buffers reached.
- **Links:** all 305 links came within about 0.17 s after rn451's chain. None came in the last about 3.6 s before the
  record.
- **0 gfx submits of reached buffers, 0 reached after their submit.**
  - The buffers the title links into its slot ring never reach BC5 as dcb submits. So the double-submit hypothesis
    behind so451 is refuted.
  - In this state so451 has nothing to act on, so u77b would be the same run as u77a.
- **CP_IB1** sat at a guest buffer that no reached buffer covers: the nearest start below it is 0x85a3c4 dwords
  away. So the gfx CP was in a buffer outside the ring as sl451 saw it, most likely a BC5-submitted dcb.

**Records**

- On the box in exp0451:
  - u77a.log.zst, u77a.direct.log.zst;
  - u77a.kern.txt and u77a.kern-b1.txt.zst (journal -k -b -1);
  - the stall records in bc5-data/captures/faults (cn451, gp451, wg451, rs451, stall-, 2026-12-09 00:24).
- The quick-dump list is restored and the lock is released.

## u77a: the wait graph of the stop, and u78 prepared (2026-12-09, offline)

**Sources.** All on the box under bc5-data/captures:
- the stall record `faults/stall-20261209-002439-12419/heads.txt`;
- the in-flight jobs' waits `faults/gp451-20261209-002434-12419-1.txt`;
- the IB1 record `faults/wg451-20261209-002435-12419.txt`;
- the wave dump `faults/wv451-...-0.txt` and the wave code `faults/cx451-...-0.txt`;
- the jobs' words `play-20261209-0022/gc/ib-timeout-*` (file number = job number - 1);
- cr451/wr451 lines in u77a.log.

The counter labels 0x10042787a0-0x1004278d40 are per-frame counters: frame 0x7ad, 0x7ae, 0x7af.

**Graph.** Each edge is a wait, with its label, the wanted value, the value now, and the writer.
1. **gfx 2029 (ring head).**
   - Where: CP_IB1 0x104c8c2a20 is "piece 148 of slot 11's job gp #2029, run in place" (wg451). It is a BC5 job
     whose piece runs from the title's memory, not a buffer outside the ring.
   - Wait: PFP WAIT_REG_MEM +4, 0x1004278900 >= 0x7ae, now 0x7ac.
   - Writers: compute 2027 (end +3258, 0x7ad) and 2032 (end +3258, 0x7ae).
   - Next wait at +18: 0x1004278b40 >= 0x7ae, writers 2028 and 2034.
2. **compute 2027 (ring 3 = comp_1.1.0, the ring the kernel timed out).**
   - It is the first job ever on ring 3 (seq 1) and stands at no wait.
   - All 65 waves in the dump are this queue's (HW_ID2 queue 0 pipe 1 me 1, VMID 6). They run one shader, the
     indirect wave32 dispatch at dword 2280 of the job.
   - 63 waves stand in a backward-branch loop around a buffer_load (PCs +0x5c..+0x80), and 1 wave at the
     s_barrier after it.
   - I read the loop as a walk up a parent chain until index 0, via a V# whose base is the dword the job zeroes
     at dword 145. TODO(verify) the opcode decode.
   - The job carries the "PSR_BVHL" headers, so it is the frame's acceleration-structure build. It executes and
     never ends.
3. **compute 2032 (ring 0).**
   - It is the NEXT frame's build: the same 3282 words, the same 14 WRITE_DATA destinations as 2027 (checked
     byte for byte).
   - Gate: 0x10042788e0 >= 0x7ae, released by gfx 2029 piece 146 +30. That piece ran, since IB1 is at piece 148.
   - So 2032 began while 2027 was still in its loop, on the same destinations. It has no standing wait.
4. **The other heads all wait on releases that 2027, 2032 or gfx 2029/2033 would make:**
   - 2028 (ring 4): 0x1004278920 >= 0x7ad (writer 2027);
   - 2031 (ring 1): 0x1004278b60 >= 0x7ad (gfx);
   - 2034 (ring 2): 0x1004278920 >= 0x7ae (2032);
   - 2035 (ring 5): 0x1004278b60 >= 0x7ae (gfx);
   - 2038 (ring 6): 0x10042787c0 >= 0x7af (gfx 2033).
5. **gfx 2018, 2023 and 2033.**
   - gfx 2033 is queued behind 2029 on the one gfx ring (0 of 164 marks, not begun).
   - 2018 and 2023 had finished (2029's prologue began). Their cr451 "waits" are reads of in-place pieces that
     the title has since re-patched: 2018 shows a wait for 0x7af, a newer frame than its own.
   - wr451 names gfx 2029 as the first job ever to wait on 0x1004278900.

So the six rings are not stuck on one common label. Everything hangs on one build (2027) that never ends.

**Suspect edge (ours).**
- Two builds from the same command words ran side by side on two kernel rings: frame N's (ring 3) and frame
  N+1's (ring 0). The F848 shape: acceleration-structure memory written by the next compute buffer during the
  pass.
- The title gates N+1's build only on its gfx frame (0x10042788e0), not on N's end. So on the console N's build
  must be over by then. Here it was not: it is the first job on a fresh ring, at the same game moment as every
  death since u71 (80-95 s, compute rings first).
- **u72a:** it got past this moment without rn451 and died later at 168 s in the same one-short form. That fits
  a timing race, not an rn451 cause.
- **History:** F848, F849 and F385 (ring order fixed a BVH hang of the second title). cy448's stand-off release
  does not apply: one head executes, the others wait.

**u78 kit (laptop only):**
- **mksd451h.py** (unit, after mksl451h.py), one hash per compute submit: the root's sorted WRITE_DATA
  destinations (at least 2).
  - **sd451** (`BC5_0451_SAME_WRITES_LOG=1`, catcher, normal only, compiled out of lean): prints each compute job
    whose set equals another ring's last job of that set (rings, seqs, age).
  - **wo451** (`BC5_0451_SAME_WRITES_ORDER=1`, fix, off in code, normal and lean): such a job gets a kernel
    dependency on that earlier job (F4's add_next_submit_dependency), at the first submit and at the -EFAULT retry.
  - The trigger is run-time state only: the job's own words and BC5's submitted jobs.
- **Check:**
  - applied to the u77 unit stand-in;
  - the inserted code compiled with VS clang++ `-std=c++20 -fsyntax-only -Wall -Wextra -Wshadow -Werror`, normal
    and lean, in a stub with the unit's names.
  - The whole patched unit is compiled only by the box build.
- **Kit:**
  - u78.be = u77.be;
  - u78.args = u77.args + `src/libs/bc5LleAgc.cpp=mksd451h.py`;
  - u78a.words = u77a.words with `STREAM_ONCE` replaced by `BC5_0451_SAME_WRITES_LOG=1 BC5_0451_SAME_WRITES_ORDER=0`;
  - u78b.words = the same with `ORDER=1`.

**u78 changed before any build (the maintainer's order: the next fourth-title run carries the second title's fix):**
- **The port:** `mkrs451h.py` (unit, after `mksd451h.py`) ports exp 0454's rs454 (`d/mkr454.py`, build d5) with the
  same word, `BC5_0454_REPLAY_SUBMITTED_WORDS=1` (fix, off in code, normal and lean).
  - Every marks entry (set_gpu_executed, alias_gpu_executed) keeps a copy of its guest words, and execute() reads
    each packet from that copy.
  - Its catcher lines are ported too (normal; the counts also in lean).
  - lw454 is not ported: it comes with mkd454.py/mkf454.py, which this chain does not have, and its two
    replacements do not apply.
  - mkr454's `mk != 2` (rf454's state) does not exist here and is dropped.
- **How it composes:**
  - oa451/on451 decide by the packet's address (marks), so they are unchanged. os451's same-words check is off
    (`REPLAY_SAME_WORDS=0`).
  - **The copy is not used where the GPU read the guest's memory after the submit:** inside an rn451 native
    REWIND range, in a piece run in place (nr451/ns451), and for every REWIND (0x59) or CHAIN (0x3f) packet (the
    title sets VALID and writes the CHAIN about 6 ms after the submit). There the replay reads the guest's words as
    before.
  - GpuDone's initializers name the new member.
- **Check:**
  - the chain mkwd451h + mkrs451h applies to the u77 unit stand-in, and twice gives the same file;
  - the changed regions compile with VS clang++ (`-std=c++20 -fsyntax-only -Wall -Wextra -Wshadow -Werror`) in a
    stub, normal and lean;
  - the whole unit is compiled only by the box build.
- **Kit:**
  - u78.args = u77.args + `mksd451h.py` + `mkrs451h.py`, u78.be = u77.be.
  - u78b.words = u77a.words - `STREAM_ONCE` + `BC5_0451_SAME_WRITES_LOG=1 BC5_0451_SAME_WRITES_ORDER=1
    BC5_0454_REPLAY_SUBMITTED_WORDS=1`.
  - u78c.words = the same with `SAME_WRITES_ORDER=0` (rs454 alone).
  - u78a is withdrawn.

**u78 build 1 stopped (my mistake):** my catcher script had taken the name of the existing u29b script `mkwd451h.py`
(tag wd451, crash dumps), and the copy to the box overwrote it, so the unit got the new namespace twice
("redefinition of 'order_on'"). The old `mkwd451h.py` is restored from de22e40c on the laptop and the box. Mine is
now `mksd451h.py`, tag sd451 (catcher, same word `BC5_0451_SAME_WRITES_LOG`); the fix keeps tag wo451 and its word.

## u78b: a host crash in the replay, my port's error; u79 fixes the port (2026-12-09)

**u78b** (priv451u78: normal 97b407fa, lean a68a51a2; boot 01:53:14, bc5_vm_nohole 4; u78b.words, MangoHud off):
- **Start and end:** started 02:04:17. Frames stopped at t 90.5 s (1703 flips). The unit was stopped by hand at
  02:11:58 on the top's order. No kernel line; the quick-dump list is restored.
- **What crashed:** the host. An access violation, read of 0x4b0406b8, in SoftCp::execute → indirect_buffer →
  execute (deep recursion; symbolised with addr2line). After it the emulator hung in its exception handler.
  - No compute job was submitted before the crash, so sd451 had 0 hits and wo451 added 0 dependencies.
  - rs454 counted 16,384 of 76,905 replayed packets whose guest words differed from the job's copy.
- **Cause, my port's error:** mkrs451h chose the guest's words whenever the guest's CURRENT header was REWIND or
  CHAIN. So the walk took packet lengths from the copy and an IB's address from the title's memory as it was
  being rewritten: a half-written IB whose high word was still 0.
- **Why the pre-u78 replay never crashed here:** it read every packet's words from the same guest memory that
  gave its boundaries. An IB was followed only where the guest held a whole packet, and an unwritten one (address
  0 or size 0) was not followed (indirect_buffer returns false and the walk goes on). rs454 does not add a walk;
  the mixed read was mine.
- **Records (box, exp0451):** `u78b.log.zst`, `u78b.kern.txt`.

**u79 = the port fixed** (the top's rules):
- **Copied header only:** copy or guest is chosen from the COPIED header, never from the guest's current one.
- **Control-flow packets read live, once:** a REWIND or IB/CHAIN that the copy holds is read live, once, into a
  thread-local array (address lo/hi and size together). It is taken only if the guest's header there is still the
  copied one; otherwise the copy's words are used.
- **Links followed only if mapped:** an IB/CHAIN is followed only if its target is mapped for the GPU
  (Direct::lw448_gpu_mapped). Address 0 or size 0 stays indirect_buffer's own rule, as before rs454.
- **Catcher:** each link not followed is printed (first 16, then powers of two).
- **Unchanged:** native REWIND ranges and in-place pieces still read the guest (as before rs454), and on451
  still performs nothing past a native REWIND.
- **Check:** the chain applied to the u77 unit stand-in; the changed parts compiled in a stub with VS clang++
  (`-Wall -Wextra -Wshadow -Werror`), normal and lean.

## u79b (priv451u79 normal, u78b words, 600 s, MangoHud off): GPU VM fault at t ~97.5 s

- Boot 01:53:14, nohole 4. Start 02:21:51. 2525 flips; the last fps line was t 97.549 s, just past u77a's 91 s.
  - Stall #1 at t ~36-41 s was a 5-s flip gap with one standing label. It recovered.
- New stop form: the first kernel lines are not a ring timeout. They are 10 `[gfxhub] page fault` lines at 02:23:31 (IH ring 24, vmid 7, our pasid; client TCP, so shader memory access).
  - Both reads and writes (RW 0 and 1, permission faults).
  - Pages: 0x59500000000, 0xd5500000000/1000, 0x137500001000, 0x19d500001000, 0x219500002000.
  - These are far outside the guest's GPU range (0x10xxxxxxxx). They look like descriptor bases built from wrong words.
- Ring timeouts followed 10 s later on comp_1.1.0, comp_1.0.1 and comp_1.3.0. The comp_1.3.0 reset failed, and gpu-watch rebooted the box. New boot 02:24:30.
- At the fault:
  - gfx job 2593 (seq 2525) had entered every piece; it was submitted 10 ms before the fault.
  - Compute job 2591 (12904 dwords, holds the BVH build markers) was in flight.
  - Rings 0/2/3/6 each had one job not begun.
- Catchers:
  - sd451: 0 lines; wo451: 0 dependencies, so no same-write pair was ever seen.
  - rs454: 65536 of 464226 replayed packets differed from the submitted words. The u79 counters printed no "link not followed" and no live-other lines.
- Reading, not verified: this title writes into command words after it submits them. Roughly 14 % of replayed packets differ from the copy. The console CP reads them at execute time, so rs454's copy taken at submit may replay stale words, for example a stale pointer that becomes a bad descriptor base. Which packet carried the faulting base was not traced.
- Records: u79b.log.zst, u79b.kern-b1.txt.zst, faults/20261209-022342 and the gp/mo/wg451 files of 02:23.

## u79d (control: priv451u79, u78b words without BC5_0454_REPLAY_SUBMITTED_WORDS, 600 s): the old compute stop

- Boot 02:24:30, nohole 4. Start 02:27:08. 1742 flips; the last fps line was t 91.608 s. One t60 screenshot was taken (private folder).
- Kernel lines at 02:28:52:
  - comp_1.1.1 timed out, then comp_1.1.0, then gfx_0.0.0; the first resets succeeded.
  - One kernel-side fault (vmid 0, pasid 0, 0xfe0011000) came during the resets.
  - gfx_0.0.0's reset failed at 02:29:03 and gpu-watch rebooted. New boot 02:29:50.
  - There were no shader page faults: this is u77a's form.
- sd451 found the BVH-build pair this time: 8 lines, all compute acbs of 3224/3282 dwords with the same 14 WRITE_DATA destinations as another ring's job, 36-129 ms earlier. wo451 added 8 dependencies, but the stop still came.
- At the stall: on every ring the last job whose prologue began has also ended. Rings 3 and 4 had 2 jobs not begun, the others 0-1.
- Reading: rs454=1 gets past this stop and then dies on bad shader addresses (u79b). Without it the old stop returns, even with wo451's ordering.

## u79b WRITE_DATA check (before u80)

- u79b's log carries no payload words (rs454 prints only packet counts and headers).
- None of the captured command words holds the faulting high dwords (0x595, 0xd55, 0x1375, 0x19d5, 0x2195). The captures searched were the submit copies of the last dcbs plus every word of the timed-out jobs and their pieces.
- So the stale-payload reading is NOT proven by u79b's records: the bad bases are not literal command words there. They step by 0x7c0 in the high dword, like an index times a stride over a bad base, which points at data a shader reads.
- u80's catcher is the test.

## u80 kit (mkrs451i.py, after mkrs451h.py): BC5_0454_REPLAY_SUBMITTED_WORDS=2

- Value 1 is unchanged.
- With value 2:
  - Packet boundaries and headers come from the copy.
  - Release, EOP and label writes are performed from the copy.
  - A WRITE_DATA or COPY_DATA payload is read live when the guest's header and destination words still equal the copy's. Otherwise it comes from the copy.
- Catcher: live/copy counts per kind and op, plus the first 16 (then powers of two) live payloads that differ from the copy, with the destination and two differing dwords.
- Checks: dry apply on the u79 unit; clang++ -fsyntax-only -Wall -Wextra -Werror on the normal and lean stubs.
- Words: u80b = u78b words with the value 2.

## u80b (priv451u80 normal 42d7922b, u78b words with rs454 value 2, 600 s): the old compute stop

- Boot 02:29:50, nohole 4. Start 02:40:18. 1846 flips; the last fps line was t 85.148 s, short of u79b (2525, 97.5 s) and of u79d (1742, 91.6 s).
- Kernel lines at 02:41:55:
  - comp_1.2.0 timed out, then comp_1.2.1, then gfx_0.0.0, then five more compute rings.
  - One kernel-side fault (vmid 0, 0xfe0011000) came during the resets.
  - There were no shader page faults: this is the form of u77a and u79d.
  - The box rebooted; new boot 02:42:49.
- sd451 had 3 pairs (3282/3224-dword acbs, 22-92 ms apart); wo451 added 3 dependencies.
- Value 2 catcher:
  - Every logged live-vs-copy difference has one destination, 0x000000000000c343. It is a dcb WRITE_DATA whose destination high word is 0, so a register or a low offset, not a guest buffer.
  - One data dword differs, dw 4. The live value is always the copy plus 0xd8 (for example 0x162 vs 0x8a, 0x358 vs 0x280).
  - Counts at the 512th line (log line 2762 of 14205, so not near the stop): dcb WRITE_DATA 1534 live / 172 copy, dcb COPY_DATA 857 live / 0 copy.
  - acb WRITE_DATA/COPY_DATA: 0/0. No acb payload passed through this path, so the hung compute jobs' own payloads were not touched by value 2.
  - Nothing printed after line 2762: the 1024th difference was not reached before the stop.
- Reading: the live dword runs ahead of the copy by a constant 0xd8, like a per-frame counter the title has already advanced. That is the reuse case: the header and destination are unchanged because the same command template is reused, so "same header and destination" cannot tell a late patch from a reuse.
- Value 1 replays the copy for this register write, and value 2 the live value. Value 1 passes the old stop and value 2 does not, so this dcb register write is the one payload class that separates them in the logged window.
- Records: u80b.log.zst, u80b.kern-b1.txt.zst.

## Value 2 closed; offline A/B/C after u80b

- **Value 2 is closed as refuted.** A header-plus-destination test cannot tell a late patch from a reused template.
- **A correction to that reading.** In the logged window, value 2 changed nothing BC5 performs:
  - Every logged difference was one register write. Destination dword 0xc343 is byte offset 0x30D0C, SQ_THREAD_TRACE_USERDATA_3 (Mesa src/amd/registers/gfx10.json:8383 at 0866ae7), a thread-trace user-data register. The live value ran ahead of the copy by 0xd8 (a marker counter).
  - The soft CP does not perform register writes: `write_data` returns for DST_SEL other than 1/2/5 ("registers, GDS: nothing to do"; u80 unit, `write_data`, about line 2723).
  - No access violation was seen, so it was not misread as a write to host address 0xc343.
  - The catcher counted it because rs454_payload runs before the `done` decision (execute, the `at` line), and it counts GPU-performed packets too.
  - COPY_DATA showed 857 live, 0 copy, and none of them differed.
  - So u79b (value 1, past the old stop) against u80b (value 2, old stop) is most likely run-to-run spread, not the payload choice. Value 1's one pass is a single sample.
- **The 0x7c0 stride is withdrawn.** The faulting high words 0x595, 0xd55, 0x1375, 0x19d5, 0x2195 step by 0x7c0, 0x620, 0x660, 0x7c0: not constant.
- **B (u79b's faults).**
  - The first fault came 9.7 ms after acb ring 2 seq 2 was submitted (12904 dwords, the BVH build job 2591, 18 build markers).
  - No other GPU unmaps or frees happened in the window.
  - The stop record holds no wave state at the fault: quick.txt has registers only, layout-views is empty, and wv451 ran only at stall #1 (0 waves).
  - So the faulting shader's user data and descriptors cannot be traced from these records.
- **u81 kit (mkrs451j.py, after mkrs451i.py).**
  - Catcher BC5_0451_RS_PERFORMED_LOG=1 (normal only, off in code): only packets the soft CP performs (done == false, not in a guest range) whose replayed copy differs from guest memory. Per op, the first 32 then powers of two, with select, address and two differing dwords.
  - These are the only words where rs454 changes what BC5 writes.
  - Checks: dry apply on the u80 unit; clang++ -fsyntax-only -Wall -Wextra -Werror on the normal and lean stubs.
  - Words: u81b = u78b words (value 1) + BC5_0451_RS_PERFORMED_LOG=1 (120 words).

## rs454 for this title; the build acb decoded (offline, 2026-12-09)

- **rs454 for this title.** "rs454 passes the old stop" is unproven here. u79b passed once; u79d (without rs454) and u80b (value 2, which in the logged window performed the same writes as value 1) did not.
- **What the captures are.** `ib-timeout-*` holds the title's words as given to the backend: `timeout_probe(sub_ib)`, the job's `ib_copy`, before `policy::filter`. Its size equals the title's, and it contains no 0xffff1000 filter NOPs.
- **The build acb** (u77a job 2027 = file 2026; also 2031, u79d 1821, u80b 1920; u79b's 2591 is the 12904-dword form):
  - Layout: the title's prologue at 0-59. Then a SET_UCONFIG 0xc342 marker and one WAIT_REG_MEM at 64 (0x10042788e0 >= frame, written by a gfx RELEASE_MEM in a dcb piece).
  - Then 14 WRITE_DATA (headers, zeroed counters, AABB init), 110 dispatches (50 indirect, wave32), and 38 pairs of EVENT_WRITE 0x407 + ACQUIRE_MEM (GCR 0x300/0x380/0x20380) between dispatch groups.
  - It ends with 3 RELEASE_MEM: 0x1004278900 and 0x1004278920 = frame, and 0x1055c00020.
- **What we do with each packet:**

| packet | the title's meaning | ours |
|---|---|---|
| SET_UCONFIG 0xc342 (x2) | SQ_THREAD_TRACE_USERDATA_2 marker | dropped (pm4-policy.tsv `reg 0xc342-0xc343 drop`): the 2 drops |
| WAIT_REG_MEM at 64 | wait for the gfx frame | kept on the GPU ("1 waits, 1 kept") |
| WRITE_DATA x14 (DST_SEL 2) | build headers, zero counters, AABB init | pass |
| EVENT_WRITE 0x407 x38 | CS partial flush | pass (`op 0x46 pass`) |
| ACQUIRE_MEM x38 | cache invalidate before the next group | pass; gcr_clear is not set in this build |
| DISPATCH_DIRECT / INDIRECT | the passes | pass (MEC form) |
| RELEASE_MEM x3 | frame labels | rewrite: INT_SEL cleared; the event is already 0x28 index 5. These are the 3 rewrites. |

  - The soft CP performs nothing of it: oa451 is on, and the acb payload path counted 0/0 in u80b.
  - So no sync or flush between dispatches is taken off the GPU.
- **The hung dispatch** (job 2027 dword 2280):
  - DISPATCH_INDIRECT wave32, program 0x90a4f4500, user data 0 = 0x10a464ed18. That is the 56-dword table the job's own WRITE_DATA at 150 fills (WR_CONFIRM set, same queue, before it).
  - Its arguments at 0x10a4623e20 read 2438 x 1 x 1 at the timeout: plausible, not 0 or garbage.
  - No WRITE_DATA of the job targets 0x10a4623e20. An earlier dispatch fills it; there is an EVENT_WRITE + ACQUIRE_MEM at 2242/2244 in between.
  - The counters zeroed at 145/315/462/617 are written without WR_CONFIRM, the same on the console.
- **Producers across queues.**
  - Same-set builds come from rotating guest queues: u77a 0/32, u79d 32/48, u80b 8/0.
  - pl439 keeps a guest queue on the ring of its unfinished job, so a guest queue's own order holds on our side.
  - wo451 ordered every same-set pair in u79d (8 dependencies), and the build still looped. So the overlap of two builds is not enough to explain the stop.
  - The build's only external input gate is the gfx label. Its writer is a dcb RELEASE_MEM (event 0x28 index 5, no cache action), kept on the GPU.
- **No defect found in the filter or the replay for the build.** The suspects left lie outside these records:
  - (a) data the build reads that another queue's job writes, behind labels the build does not wait on;
  - (b) the order between the build and that job on the console.
- **u82 kit (mkbp451h.py, after mksd451h.py and the rs454 scripts):** catcher BC5_0451_BUILD_PRODUCERS_LOG=1 (normal only, off).
  - At each build acb's submit it prints each wait's label, value now and pending registered writers (count, the newest one's ring/seq/value).
  - It also prints the indirect argument blocks as memory holds them now (count, x 0, any dimension over 2^20, the first block).
  - The first 64, then every 64th.
  - Checks: dry apply on the u81 unit; clang++ -fsyntax-only -Werror on the normal stub. The lean stub fails only on the stub's own unused prelude.
  - Words: u82b = u81b words + BC5_0451_BUILD_PRODUCERS_LOG=1.
  - No fix is proposed: none is grounded yet.

## The memory-view check from existing records, and u82 extended (offline, 2026-12-09)

- **(a) VA ops before the stop** (vu451's "last 8 s of VA ops" at the stall, relative to the record):
  - u77a: 618 REPLACEs from -4.4 to -2.4 s, 35 of them with a job in flight.
  - u79d: 1221 REPLACEs from -6 to -2.5 s; u80b: 2325 from -7 to -2.5 s. In both, none had a job in flight.
  - All ops are in the 0x84xx-0x86xx GPU VA region. None touches the 0x10xxxxxxxx direct range of the build's buffers.
  - The load's burst ends about 0.1-0.5 s before the build's submit.
  - u79b's only vu451 dump is stall #1 at t ~41 s.
  - GPU_VIEW, VIEW_CHECK and ALIAS cover labels only. al451's pages showed the same backing.
  - The direct maps al451 printed (0x1000000000+0x40000000, 0x104c900000+0x33700000) do not cover 0x10a4...; no record names that mapping.
  - The suspect is not supported by the records. They cannot show a CPU-side remap the GPU never saw.
- **Why u79b had no waves at its fault.** Every wave capture shares one once-flag (g_we451_done). The recovered 5-s gap at t ~41 s spent it on 0 waves.
- **Apertures.** module 0011's bc5_sh_mem_bases reads 0x80007000 (shared top 0x8000, private 0x7000; mb451 keeps the flat rewrite off). The build's pointers (0x00000010...) and u79b's faulting pages (0x0000059500000000...) have top 16 bits 0, so they resolve as global memory, not through either aperture. TODO(verify) the SH_MEM_BASES field layout against Mesa gfx10.json.
- **u82 kit (on paper; the box runs series W):**
  - **mkbp451h.py** (unit): the build producers' catcher. It now collects on every build and prints the first 64, then every 64th.
  - **mkwk451h.py** (unit, after mkbp451h.py):
    - wk451 `BC5_0451_WAVES_KERNEL=1`: the once-flag allows 3 captures. `bc5_wv451_kernel` takes its own capture.
    - bp451's view: each build's COMPUTE_USER_DATA_0/1 pointers and their tables' entries in the direct range. For each, the page's GPU backing against its CPU backing, the first mismatches, and the aperture.
    - When: at builds 1-4 and every 256th (off the submit thread), and at the stop (`bc5_bp451_stall`).
  - **mkbv451b.py** (backend, last in the list):
    - `bc5_bv451_backing`: al451's comparison for any page (BC5's userptr or imported-memfd map against /proc/self/maps).
    - kr451's record calls the waves FIRST and bp451's view after wg451. Both hooks are weak.
  - Checks: dry apply of mkbv451b.py on the u77 backend stand-in (direct77.cpp), and of mkbp451h.py + mkwk451h.py on the u81 unit. The inserted code compiles with clang++ -Werror in stubs (unit: normal; backend: the member, the hook, the extern "C" and the weak hooks).
  - Not covered: the mapping's age and its last VA update. The map record has no time; vu451's VA-op list at the stall stays the source.
  - Kit: u82.args = u81.args + mkbp451h.py + mkwk451h.py; u82.be = u81.be + mkbv451b.py; u82b.words = u81b + `BC5_0451_BUILD_PRODUCERS_LOG=1 BC5_0451_WAVES_KERNEL=1` (122 words).

### u82b: the waves at the kernel's first line, bp451's view and producers (2026-12-09)

| run | build | words | result |
|---|---|---|---|
| u82b | priv451u82 normal 76493c79, 600 s, MangoHud off (boot 02:42:49, module 0011, nohole 4) | `u82b.words` (122) | **old stop form, about 91.8 s, 1720 flips.** Compute timeouts only (6 compute rings + gfx), no page fault; the box rebooted at 03:47:39. |

- Stop: the gfx head, dcb #1808 (age 7.6 s), never finished. All six compute heads wait (fn 5, >=) for 0x6be on their
  labels (0x10042788e0 and five neighbours), value 0x6bd; the writers are gfx dcbs #1808 (the head) and #1814 behind it.
  heads.txt's "wait on 0x1055c00200 == 0x308a, value 0x30e2" is the known first-unmet guess; sw451 calls it PASSED.
- Waves: wk451 took its capture at the kernel's first line (03:46:52), and we451 took three more at BC5's records.
  umr answered "No active waves" every time: no wave was resident on the GPU, so the stop sits in a CP wait or the CP
  itself, not in a shader.
- Kernel sequence numbers (comp_1.1.0 577795, comp_1.2.0 213690, gfx 775025) count the whole boot. Five exp 0439
  runs (4 min each, 03:09-03:35) ran on this boot before u82b. u82b's own counts are at most 39 per compute ring and
  1726 gfx jobs. Neither the catchers nor a re-submit loop explain those numbers.
- bp451 view: every real pointer and table entry has the same backing on the GPU and the CPU (61 table entries,
  19 pointers). The 0x10a4.. pages are held by the KytyDirectMemory memfd map at 0x1080000000+0x40000000.
  The "7 pages whose GPU backing is not the CPU's" are a catcher artifact: all 45 such user-data values have bits
  above 48 set (for example 0x1001063536a00). They are buffer-descriptor dword pairs with stride 1 or 4 in dword 1,
  not pointers. Their base (0x1063536a00) is mapped with the same backing. The memory-view suspect is refuted.
- Producers: 8 builds were submitted. Each waits at dword 64 for its label >= the next gfx value, with 1-2 pending
  gfx writers. Build #8 (job #1816, ring 4, 3196 dwords) is the hung acb at its first wait. It never ran because
  the gfx head did not release 0x6be.
- Indirect args: builds #2-#5 and #7-#8 read 39/12 1 1 at submit. At its submit, build #6 read x 0 in 17 dispatches
  and a dimension over 2^20 in 19 (args not yet produced; its gate was still unmet, so this is expected).
- Reading: this run did not reach the build's fault. The stop is the gfx dcb hang that existed before the build
  (F956's signs: the gfx head stands, the compute waits are only its victims).

### u82b read offline: where the CP stood, the title's threads, and the u83 kit (2026-12-09)

**History first (F956).** F956's earlier forms:
- the "one short" form and the passed-wait form (since u20b);
- u29m: the job ran to a closing REWIND whose VALID stayed clear while the render thread stood in BC5's flip gate.
  gr451 (`BC5_0451_GATE_REWIND`) answered that case.
- u29o: the NOP-ed chains were REWIND tails, harmless under rc451's hook. 2 of 9 hangs had a REWIND with no pool buffer.
- Patch 0010 removed the kernel cycle; afterwards "the gfx job's own EOP release never lands, no waves" stayed open.

None of these fixes ended F956.

**(b) Not a REWIND.**
- In u82b rn451 chained 2 native REWINDs in place; pv451 saw both with VALID 1 at the end of their 5-s watch.
- sl451's 256 slots show no real slot with VALID clear. Its five "VALID 0" lines are addresses that now hold
  ordinary packets.
- The gpu-watch quick dump at the kernel's first line (03:46:52) has the CP's position:
  - CP_IB1_BASE = piece 206 of the hung dcb (139 dwords, the title's memory, run in place), CP_IB1_BUFSZ 0;
  - CP_STAT 0x94008600, CP_STALLED_STAT1 0xc00, CP_EOP_LAST_FENCE 0x1e9b at the EOP label 0x1055c00000;
  - the PFP header history ends at a memory WAIT_REG_MEM.
- The timeout probe walks piece 206 itself. Its first unmet wait is the PFP's at +4: 0x1004278b80 >= 0x6bd, value
  0x6bc, with no pending writer.
- 0x1004278b80 is written by a compute acb (+320). The compute heads all wait for the gfx ring's 0x6be. No compute job
  in flight or submitted carries the 0x6bd release to 0x1004278b80.
- cr451 names compute job 1809 (ring 3, seq 4, done), but it walked a host buffer that was reused 33 ms after the copy
  (309 of 336 dwords changed), so that name is not proof.
- wg451's own record at BC5's timeout (03:46:45) read CP_IB1 as 0: the helper's quick dump there had no register
  line. Its parallel umr reads timed out; 4 of 20 wh451 dumps on the box lack them.

**(c) No owed event seen.**
- The ring owner (the render thread) is in no call. It spins in the title's code polling the EOP label 0x1055c00000
  (0x1e9b), which is the GPU's progress.
- game-main waits on a semaphore of that thread, and the worker families wait on event flags.
- vblank events are still delivered (the last 1.9 ms before). Flip events stopped 4.86 s before, with the GPU.
- APR queue 1 holds 16 buffers, none held by pq451; its front stands at a counter wait. The AMM queue holds 10.
- Nothing shows a thread blocked on a flip, an EOP interrupt, an event-queue wake or a soft-CP label that BC5 owes.
  So the u83 kit carries a catcher, not a fix.

**A lead for u83.** In u77a, u79d, u80b and u82b one INDIRECT_BUFFER chain that is not a REWIND tail was NOP-ed
("mapped: a depth or cap limit, or not collected"; a 64-, 716- or 2937-dword piece's last chain). Where the gfx
sequence numbers are known, this came 1 to 3 gfx jobs before the hung one: u82b seq 1724 before 1725, u80b near 1848
before 1849, u79d near 1743-1744 before 1747. What the dropped chain would have run is unknown, so pw451 lists it.

**u83 kit (on paper, stub-compiled):**
- `mkpw451h.py` (unit, after mkwk451h.py) and `mkpw451b.py` (backend, after mkbv451b.py), word `BC5_0451_CP_WHERE=1`:
  - wg451's record again at the kernel's first line (after wk451's waves), and at BC5's record when its quick dump has
    no CP registers. The quick dump is retried once.
  - An IB1 in the title's memory is named as its job's piece and walked. The 16 dwords around its first memory wait
    not met now are printed as memory holds them now and as submitted (in-place pieces snapshotted at the gfx submit,
    4096 dwords a piece, 64 Ki a job).
  - ic451 lists a NOP-ed chain's target: its releases, memory waits, writes, IBs and REWINDs.
  - bp451's view skips user-data values with bits above 48 set (buffer descriptors).
- Kit: u83.args = u82.args + mkpw451h.py; u83.be = u82.be + mkpw451b.py; u83b.words = u82b.words +
  `BC5_0451_CP_WHERE=1` (123 words).
- Checks: both scripts applied to u82's patched sources (bc5LleAgc.cpp, direct.cpp). The inserted code compiles with
  clang++ -Werror in stubs. The unit part sits in normal-only (`#ifndef BC5_LEAN`) regions.

### u83 extended: why the chain is NOP-ed, and ck451 / CHAIN_KEEP (2026-12-09)

**Why the NOP fires.** The NOP site is direct.cpp's found loop: "an unmapped or over-deep target: never let the CP
follow it". It dates from ADR 0005 amendment (xv) (2026-09-30), which copies and filters every IB target "so no packet
the CP executes escapes the filter".

The pieces come from `bc5/ib_chain.hpp` collect(). Its limits:

| Limit | Where | Applies to | What happens |
|---|---|---|---|
| kMaxCallDepth 3 | :27 | calls | target not collected |
| kMaxCallPieces 64 | :28 | calls | target not collected |
| kMaxChainPieces 4096 | :29 | chains | the whole submit is refused, never a NOP |
| a cycle | collect() | chains and calls | the whole submit is refused |

targets_of also skips a zero address or size and an unmapped target. The found loop then matches each packet by
(address, size).

The four runs' non-tail NOPs were all chains at depth 0 with targets of 34 to 103 dwords. No cap or depth limit
applies to them. In every run exp 0439's c105 check printed, just before the NOP, the same 337-dword dcb's walk
growing within one submit: u82b 43 -> 133 pieces, u80b 113 -> 153, u79d 125 -> 128, u77a 137 -> 149. The reason is
therefore L: the title wrote that chain link after BC5's walk. The console's CP reads it when it gets there; BC5
drops the rest of the frame. ck451 now logs the reason (Z/U/D/C/S/L) with running totals.

**The fix candidate.** `BC5_0451_CHAIN_KEEP=1` (`mkck451b.py`, off in code, lean too):
- A chain whose target the GPU-mapped ranges accept is not NOP-ed. The CP follows the title's own memory.
- No size bound applies, because nothing is copied.
- What it gives up: the target and the chains after it run unfiltered. Policy drops, INT_SEL rewrites, rc451 hooks,
  flat-aperture rewrites and BC5's marks do not reach them. This is what (xv) was written against; exp 0451's
  in-place pieces already run that way.
- Simply raising a cap would not help: nothing here is over a cap. The words were not there when BC5 walked.

**acbs.** No acb chain was NOP-ed in the four runs (every ic451 line is a gfx piece). The missing writer of
0x1004278b80 = 0x6bd is unproven:
- cr451 names the done compute job 1809 at +320, but from a reused host buffer;
- APR queue 1's front counter (30) was last seen at 0x513, past its 0x87, so it is met, not a hold.

u83's records (wg451's ledger at the first unmet wait) will show it.

**Words.** u83b = u82b + `BC5_0451_CP_WHERE=1`; u83c = u83b + `BC5_0451_CHAIN_KEEP=1`; u83.be gains mkck451b.py.
Checked: applied to u83's backend, and the inserted code compiles with clang++ -Werror in a stub.

## u83c and u83c2 (2026-12-09, boot 03:47:39, module 0011, nohole 4): CHAIN_KEEP does not move the stop

- **Build:** priv451u83 = u82's kit + pw451h, pw451b and ck451b (normal 541abbdd, lean eb717898). The first build
  stopped at clang's missing-field-initializers on wg451::Pc's new `snap`; it now has `= {}`.
- **u83c** (u82b words + `BC5_0451_CP_WHERE=1 BC5_0451_CHAIN_KEEP=1`, 600 s): a guest CPU exception (a read of
  address 0) at about 32 s and 800 flips on the title's thread guest-15, which had no sync call in flight. ck451 had
  logged nothing yet (0 kept, 0 NOP-ed). There was no GPU line. The unit was stopped from its exit drain. No earlier
  run of this title had shown it. The thread, its PC and registers are kept privately on the box (priv/t4/u83c).
- **u83c2** (the same words, rerun on the same boot): no exception. It stopped at 94.5 s with 2,019 flips (the old
  points are 85-98 s). A job timeout came first, then the kernel lines: comp_1.0.1 and gfx timeouts, then a gfxhub
  page fault. The box dropped and came back on boot 05:15:07.
  - ck451: 18 chains kept, all for reason L (written after BC5's walk). Every one was a gfx dcb root of 337 dwords
    chaining to a 34-166-dword target. 0 were NOP-ed. All 18 fall within the last ~3 s before the stop (92.4-95 s).
    None came earlier in the run.
  - The stop has the old form. CP_IB1 0x104b202958, BUFSZ 0, is piece 164 of the gfx job gp #2252, in place. Its
    PFP wait at +4 is on 0x1004278900 >= 0x7e7, and the value is 0x7e6. The dwords now and as submitted are
    identical. The ledger lists no writer of that label in any job. The compute heads wait for 0x7e7/0x7e8 on
    neighbouring labels (0x1004278780..0x1004279160). cx451 shows 0 waves.
- **Reading:** keeping the late-written chains does not stop the hang, so the NOP-ed chain was not its cause. The
  late chain writes cluster in the stop's last seconds, which makes them a symptom of the end phase (the fps had
  already fallen to about 20).

### Offline: was the stop value's build submitted? (u83c2, u82b)

- **u83c2:** yes. The gfx head waits for 0x1004278900 >= 0x7e7. The 0x7e7 release (+3172) belongs to job #2258,
  which is bp451's build #45: 3,738 dwords on compute ring 5, submitted 2,022.6 ms before the record.
  - Its gate at +64 (0x10042788e0 >= 0x7e7) is met. The value 0x7e7 there came from gp #2252.
  - sm451 at the stall: ring 5's last job whose prologue began is #2249, and it ended; #2258 is in flight and **not
    begun**. Nothing on BC5's side stands before it on that ring.
  - The kernel reported comp_1.0.1 with one fence outstanding (signaled 8911, emitted 8912).
  - lt451/ml451 credit #2258 with EOP-label values. They do this by value match, so those lines do not show that it
    ran.
- **u82b:** yes. The gfx head waits for 0x1004278b80 >= 0x6bd. The 0x6bd release (+320) belongs to job #1809 on
  compute ring 3. Ring 3 later began #1817, so #1809 finished, yet the label reads 0x6bc.
  - So a release that BC5's walk lists did not reach memory. Either the packet that ran held a different value, or
    it did not run as walked.
- **Events:** these builds have no per-queue counter of the EOP events BC5 delivers.
  - In the soft CP, `release_mem` and `event_write_eop` (0001 patch, src/libs/bc5LleAgc.cpp) call `fire_eop` when the
    packet's INT_SEL is not 0.
  - oa451 keeps these events for GPU-run packets (it calls them with write=false).
  - At the stall, the title's equeue thread was last triggered by kyty-gpu 8.1 s earlier, at the stop.

### Offline: the pipe-sharing hypothesis checked; the u83c2 cycle is wo451's; u84 kit

- **History** (exp 0443 README):
  - The kernel's compute MQDs enable the queue quantum (gfx_v10_0.c:7024-7027, cited at E443:976-977).
  - pinwait passed 4 of 4: a queue polling in WAIT_REG_MEM does not block another queue on the same pipe (E443:1405).
    Its limits were tiny IBs, no shaders and no GFX ring (E443:1407-1411). The ten-ring check with 5 waiters also
    passed (E443:2429-2432).
  - Index to pipe.queue (E443:625-628, 2427): 0=1.1.0, 1=1.2.0, 2=1.3.0, 3=1.0.1, 4=1.1.1, 5=1.2.1, 6=1.3.1,
    7=1.0.2 (inferred from the creation order), 8=1.1.2, 9=1.2.2.
- **u83c2: no pipe block.**
  - The build for N, #2258 on index 5 (comp_1.2.1), is the only busy ring the kernel did not time out. So nothing of
    it was on the hardware queue.
  - sd451 at its submit: "the same 14 WRITE_DATA destinations as ring 4's job seq 29 (submitted 0.235 ms ago): this
    job starts after it (wo451)". Ring 4's seq 29 is #2257, the build for N+1 (bp451 #44: gate 0x10042788e0 >=
    0x7e8). The title had submitted it before the build for N (bp451 #45: gate >= 0x7e7).
  - wo451's kernel dependency held N behind N+1. N+1 waits for a gfx release, and gfx waits for N's end release: a
    cycle that BC5 made.
- **The other runs** (wo451 on in u79d, u80b and u82b; off in u77a): their wo451 hits came long before the stop, so
  wo451 does not explain those stops.
  - u82b ring 6 (comp_1.3.1): #1820 was on the kernel ring (fence owed) and had not begun, while its pipe-3 sibling
    (index 2) had no job in flight. That goes against a pipe block too.
  - u82b #1809 (ring 3, the 0x6bd releaser) had finished by ring order and the kernel fence. lw451: 309 of its 336
    dwords were rewritten by the title after BC5 read them. So cr451's "+320 R 0x6bd", read from the guest now, may
    be the next use's words, not what ran. Open.
- **u84 kit (not run):**
  - **mkwq451h.py** (unit, after mkpw451h.py):
    - wq451 (`BC5_0451_SAME_WRITES_GATE=1`, fix, off in code; normal and lean): wo451 adds no dependency on an
      earlier job whose opening ">=" memory wait is on the same label with a reference past this job's (a later
      frame's job). The title's own gates already order such a pair. Run-time state only.
    - ec451 (`BC5_0451_EOP_COUNT=1`, catcher, normal only): counts the EOP events BC5 delivers (fire_eop: compute and
      gfx).
  - Stub compile: VS clang++ `-std=c++20 -fsyntax-only -Wall -Wextra -Wshadow -Werror`, normal and lean, in a stub
    made from mksd451h.py's own namespace text and fire_eop.
  - Kit: u84.args = u83.args + `src/libs/bc5LleAgc.cpp=mkwq451h.py`; u84.be = u83.be;
    u84a.words = u83c.words - `CHAIN_KEEP` + `EOP_COUNT=1 SAME_WRITES_GATE=1`; u84b.words = the same without
    GATE (the control).
  - Paper only, the top's helper: at the first kernel line, read the per-queue HQD state (CP_HQD_ACTIVE,
    CP_HQD_PQ_RPTR/WPTR, CP_HQD_DEQUEUE_REQUEST under SRBM me/pipe/queue select, umr `-sb`) and the debugfs ring
    headers of comp_1.*.

### wo451 closed; the "stale copy" reading checked (refuted); u84 = catcher kit

- **wo451 closed** (top's decision, 2026-12-09): `BC5_0451_SAME_WRITES_ORDER` and `BC5_0451_SAME_WRITES_LOG` leave
  the words. u79d had already shown that it does not prevent the stop, and in u83c2 it made a cycle. wq451 is
  withdrawn: mkwq451h.py is removed and its EOP counter lives on as mkec451h.py.
- **Stale copy at submit: refuted.** cr451's walk reads `cr.copy`, the root as BC5 read it at the submit
  (mkcr451b.py, keep at the compute submit). That copy already holds the frame's value N:
  - u82b #1809 +320 R 0x6bd; the label reads 0x6bc;
  - u77a #2027 +3258/+3266 R 0x7ad (and #2032 R 0x7ae);
  - u83c2 #2258 +3172 R 0x7e7 and #2257 R 0x7e8;
  - u79d and u80b: their last releases equal their stops' references (0x6d6 and 0x73c).
  - bp451 at the submit gives the current gate references (u83c2 #44 0x7e8 and #45 0x7e7). The first indirect
    dimensions differ between consecutive builds (39 1 1 and 12 1 1), so these are not last frame's words.
  - So BC5 does not submit last frame's contents. lw451's rewrites (309 of 336 dwords) are later reuse of the
    buffer, seen at the timeout about 2 s after the submit.
- **u84 kit (not run):**
  - mkec451h.py (ec451, `BC5_0451_EOP_COUNT=1`, catcher, normal only), stub-compiled normal and lean;
  - u84.args = u83.args + `src/libs/bc5LleAgc.cpp=mkec451h.py`; u84.be = u83.be;
  - u84.words = u83c.words - `CHAIN_KEEP` - `SAME_WRITES_ORDER` - `SAME_WRITES_LOG` + `EOP_COUNT=1` (122 words).

### u84 kit: bk451, the block watch (top's order 2026-12-09), not run

- The EOP counter is renamed eo451 (`mkeo451h.py`, word `BC5_0451_EOP_COUNT` unchanged), because tag ec451 was
  taken. The block watch's tag is bk451, because bw451 is taken (mkbw451b.py).
- **bk451** (`BC5_0451_BLOCK_WATCH=1`, catcher, normal only, compiled out of lean; off in code):
  - **mkbk451h.py** (unit, after mkeo451h.py):
    - The watched pages are taken at run time: every data RELEASE_MEM the soft CP sees, GPU-run ones included,
      counts its page, and once a second the 4 busiest pages are watched.
    - A poller thread (bc5-bk451, about every 100 us) keeps every change of a 32-bit word in a ring of 65,536, plus
      the sm451 marks' "began" events and the backend's job finishes.
    - The soft CP's writes to the watched pages come through cw107's hook (site, value, thread).
    - Every step back, except a clear to 0, is printed at once with the jobs that began or finished in the 5 ms
      before it and the soft CP writes to that address (first 256, then powers of two).
    - At sw451's stall and at the kernel's first line, the ring, the writes and the job events go to
      captures/faults/bk451-<pid>-<ms>.txt.
  - **mkbk451b.py** (backend, after mkck451b.py): the weak hooks `bc5_bk451_marks`, `bc5_bk451_job_end` (at
    pi451's finish) and `bc5_bk451_label`. wg451's record prints its first unmet wait's label's last 16 changes
    into its file.
  - Limits:
    - A CPU write by a title thread (not the soft CP) shows as a change with no soft CP writer.
    - The poller reads each page through process_vm_readv on its own pid (top's order). A page the title has
      unmapped fails soft: one line is printed, the page is dropped and is never watched again.
- **Check:** VS clang++ `-std=c++20 -fsyntax-only -Wall -Wextra -Wshadow -Werror`, unit normal and lean and the
  backend part, each in a stub with the exact anchors. mkbk451b.py was also applied to the u82 backend stand-in
  (anchors found, declarations at file scope before both uses).
- **Kit:**
  - u84.args = u83.args + `mkeo451h.py mkbk451h.py` (both on src/libs/bc5LleAgc.cpp);
  - u84.be = u83.be + `mkbk451b.py`;
  - u84.words = u83c.words - `CHAIN_KEEP` - `SAME_WRITES_ORDER` - `SAME_WRITES_LOG` + `EOP_COUNT=1 BLOCK_WATCH=1`
    (123 words).

## u84: the block watch (bk451) and the EOP counter (eo451), 2026-12-09

Build priv451u84 (normal 28c06613, lean 7acd1da4) on the bake-0453 base. The shared tree unit is bake 0454's now, so
build451z.sh also accepts tree unit 9038a1ee; the base stays priv453-final. 123 words, MangoHud off, 600 s planned.

- Try 1 (boot 08:06:19): I stopped it at about 40 s, with no GPU line. Pages were chosen from the soft CP's data
  releases (5 seen), so the counter block was not watched, and a 0 -> big jump counted as a step back. Fixed: pages
  come from gp451's page map (waited on, then waited on and released, 16 at most), and a step back is now a decrease
  under 2^16.
- Try 2 (same boot): exit 86 at about 107 s, 1830 flips, a comp_1.1.0 timeout, box reboot. Only pages that were both
  waited on and released counted, so the counter block was watched only from about 97 s, at the stop. wg451 found
  0 waits at its record.
- Try 3 (boot 08:29:14): GPU line at about 91 s (comp_1.1.0, 1.2.0 and 1.3.0 timeouts at 08:39:19), box reboot.
  The block was watched from its first use (13 s before the dump).
  - The compute heads of rings 0, 1, 3 and 4 wait on the new counter label (offset 0xba0 of the block), refs
    0x6c1..0x6c4. It read 0 the whole time it was watched: never written, nothing taken back. Its only writer is the
    gfx job behind the gfx head (a chained piece that BC5 has "no copy of its own" for).
  - The gfx head waits for an equal value (fn 3) on the trace label, ref 0x30c0. bk451 saw 0x3094 -> 0x30dd -> ...
    -> 0x30fa, never 0x30c0. lt451 names 0x30c0..0x30d7 as released at 2-us steps by a compute job's copy (ring 1).
    So N was passed within one 100-us poll, not stepped back. lt451 also finds the same release in two images (gfx
    and compute job) 36 times over the run (38 in try 2).
  - Step backs: 2 over the run, both on timestamp-like words of the trace page, with no job or soft-CP writer
    nearby; none on a stop label.
  - eo451 printed nothing: no counted EOP event. Jobs finished: 1802 ok, 7 not ok (teardown).
  - CP at BC5's record: CP_IB1 in a BC5 slot, CP_IB2 set.
- Records on the box: exp0451/u84c.log.zst, u84c.kern-b1.txt.zst, faults/bk451-11873-608046.txt and the stall
  directory of 08:39:22.

### u84 try 3 read offline (the coordinator's four questions), 2026-12-09

1. **The equality wait on the trace label is not the stop.** Both the heads list and gp451 report the first wait in the
   copy that is not met now. That is static: it is blind to how far the CP got. pm451's marks show the gfx job ran 111
   of its 128 pieces, up to title order #174, so it passed its piece-1 equality waits long ago.
   - The values 0x30c0..0x30dc at 2-4 us steps are those waits passing in order, on the GPU. bk451 recorded no soft-CP
     write on any watched page.
   - lt451 names a compute copy because the same values sit in two images. That compute job was queued on ring 1
     behind a head that never ran past its wait, so it could not have released them.
   - This is the same reading as u20b/u23b above ("the CP having passed the equal waits up to ... in order").
2. **The real gfx stop** is title order #174 +41: a PFP wait >= 0x6c4 on block offset 0x7e0, which reads 0x6c3.
   - Its writer is compute job #1805 at +117, on ring 5 behind head #1795.
   - #1795 waits >= 0x6c2 on block offset 0x780, which reads 0x6c1. That label's writers are gfx jobs at title order
     #220 (#1799 wrote 0x6c3 there).
   - The compute heads of rings 0, 1, 3 and 4 wait on offset 0xba0, which has read 0 for the whole run. Its writers
     are gfx jobs at title order #288.
3. **New lead.** The gfx jobs #1793, #1799 and #1804 each have exactly 128 BC5 pieces, and their images end at title
   order #199, a RELEASE+REWIND block. No piece past 128 exists for them, and no continuation was built.
   - #1785 (145) and #1789 (176) have pieces past 130. #1809 has its tail built (continuations 178-181).
   - #1793 and #1799 finished with 128 of 128 marks run. Yet their tail releases (order #220 to offset 0x780, order
     #288 to offset 0xba0) never landed: 0x780 stays 0x6c1 and 0xba0 stays 0.
   - So the tails past the image's last REWIND seem to be dropped, and the job still finishes. Not proven: I did not
     find a 128 limit in the code (ib_split::kMaxPieces is 4).
4. **The duplicate images** (lt451: 36 in this run) are the same trace values in a compute and a gfx copy. With point 1
   they explain nothing about the stop.
5. **eo451** hooked fire_eop, which the AGC-ident delivery path (dc439, the default) never calls. It now counts in
   eo448_deliver, where every release-driven EOP enters. mkeo451h.py was dry-applied to u84's unit input and puts one
   call there.

### The 128-piece lead checked offline, 2026-12-09

- **No cap of 128 was found.** I grepped the u84 unit and backend for 128-sized limits on the gfx job path. The only
  hits are counters: g_why[128] and g_os451_why[128] (counts per reason), and a print rule (kn <= 128).
  ib_split::kMaxPieces is 4, the kernel's IBs per submit.
- **Piece counts of the gfx jobs** that pm451 recorded at each stop (only the last ~16 jobs before a timeout):
  - u79d: 140, 143, 124, 124;
  - u82b: 148;
  - u83c2: 128, 136, 128, 124, 124, 124, 262;
  - u84 try 2: 114, 17, 120;
  - u84 try 3: 145, 176, 128, 128, 128.
  - 128 also appears in u83c2 well before its stop, and its neighbours there have 124 and 136 pieces.
  - So the 128s in try 3 come from the title's frame layout, not from a limit. Earlier jobs are not recorded, so
    "every earlier job < 128" cannot be checked.
- **The tail question stays open.** In try 3, block offset 0x780 reads 0x6c1. That is the value of gfx #1789's frame
  (176 pieces). The frames of #1793 (0x6c2) and #1799 (0x6c3), with 128 pieces each, never wrote it, although both
  jobs ran all their marks. rc451 logged only its banner, so whether their tails were built or skipped is not in the
  records.

### u85 kit: tj451, the tail of every gfx job (not built; waiting for a slot)

mktj451b.py (backend, after mkbk451b.py) and mktj451h.py (unit, after mkbk451h.py), word `BC5_0451_TAIL_JOB=1`. It is
off in code; the unit's calls are normal only.
- **What it keeps.** The last 256 gfx jobs' images:
  - pieces, copied or run in place, and the cut at a rc451 hook;
  - every REWIND with its VALID bit at read, at the fence and at the dump, and its path (handled, in place, NOP-ed,
    not handled);
  - every label write with its fate in the image (left to the GPU, in place, moved to the continuation, NOP-ed);
  - rc451's events (registered, VALID seen, built with its pieces, freed, given up).
- **The dump.** At a timeout, kr451's full stop record, sw451's stall or the kernel's first line, it writes the file
  faults/tj451-*.txt. For each job it walks the stream from the root in guest memory now and lists every label write
  that neither the image nor its continuations hold, with the place where the image left the stream.
- pm451's gfx roots are widened from 16 to 64.
- **Checks.** Applied to u84's direct.cpp and unit (every anchor once); the namespace and the call sites
  stub-compiled with clang -Wall -Wextra -Wshadow -Werror.
- **Kit.** u85 = u84's args, backend list and words + mktj451h.py + mktj451b.py + BC5_0451_TAIL_JOB=1 (124 words);
  eo451 is the fixed one.

**How a REWIND tail is meant to run today** (backend source read):
- **At the submit**, rc451 takes the first REWIND with VALID clear in each copied piece after the root (find_rewind).
  It puts a wait on a BC5 word there and a chain to a trampoline. The bc5-rc451 thread polls VALID without a time
  bound and then builds and points the tail.
- **A REWIND with VALID set at read** is NOP-ed by the policy; its tail runs as copied.
- **Cases where a tail would not run as the title wrote it:**
  - a piece run in place (ix451): rc451 is skipped ("the CP waits at it itself"), which assumes that the gfx1013 CP
    honours the VALID bit (not verified);
  - a piece with a state block, the state stack or a COND_EXEC over the REWIND: NOP-ed, not handled, so the tail runs
    as copied, which can be the memory's previous use;
  - no pool buffer free: the same;
  - VALID set by the title's earlier use of the memory, and still set when BC5 reads, would be taken as valid.

## u85: tj451 on the fourth title, 2026-12-09

Build priv451u85 (normal 20f16852, lean 91aacf46). For room I deleted d/priv451u83 (682 MB; logged in
exp0451/cleanup.log). Boot 09:16:53, 124 words, MangoHud off. GPU line at t≈88 s (09:27:39); the box rebooted
at 09:28:27.

**The stop.** The same chain as u84 try 3:
- gfx #1789 waits (PFP, >=) on block offset 0xd40 for 0x6b3, which reads 0x6b2; compute #1788 on ring 5 writes it.
- Ring 5's head waits on offset 0x780 for >= 0x6b1, which reads 0x6b0.
- Rings 0, 3 and 4 wait on offset 0xba0, which reads 0.

**Where the writes are.** The writes of 0x780 (0x6b1..0x6b3) and 0xba0 are in the title's stream past the end of
BC5's image:
- For #1789 the image holds orders #0..#211 (137 pieces, all copied). Its last piece is the 14-dword block of order
  #211: a RELEASE, then a REWIND at +8 with VALID 1 at read and 1 now. That REWIND is NOP-ed (path n), and its
  4-dword tail is not followed.
- The stream goes on: order #212 is the chain to #213, and the walk reaches 447 segments. The frame's writes are at
  #232 (0x780) and #300 (0xba0), never run.
- The jobs before it, #1778 (133 pieces, fence passed) and #1783 (137), end the same way, at a VALID-set REWIND. Their
  frames' values 0x6b1 and 0x6b2 never landed.
- #1768 (290 pieces, 289 run in place) wrote 0x780 = 0x6b0, the last value that landed.
- Of the 256 kept jobs, 212 have in-place pieces and no writes past their image. The last jobs, from #1778 on, have
  no in-place pieces, and each ends at the REWIND.

**Which case.** None of rc451's cases. rc451 takes only REWINDs with VALID clear, and it logged no event in this run.
The REWIND read VALID 1 while its tail was not yet a chain BC5 could follow. Two possible readings, not yet told
apart: VALID still set from the ring memory's previous lap (the 0x1055c0xxxx blocks are reused), or the tail's chain
target was not readable or mapped at the copy (ib_chain::collect stops silently).

**eo451.** gfx 1544 events, compute 0, against about 1714 gfx jobs submitted. Compute EOPs do not pass through
eo448_deliver.

### u86 kit: TAIL_FOLLOW (fix) and the tl451 catchers (not built; waiting for a slot)

**1(a): where the walk ends (code and u85's log).** `ib_chain::collect` (bc5/ib_chain.hpp, rule on) stops at:
- a cycle, which refuses the submit;
- the 4096-chain cap, which also refuses it;
- the call depth (3) or call cap (64), for calls only.

Inside `targets_of`, a target is skipped silently when its address or size is 0, or when `mapped` (if451's
mapped-or-readable) refuses it. It is also skipped when the same (src, n) is already a piece. collect has no budget in
dwords or bytes. It only takes the IB packets present when it reads each piece.

For #1789, u85's own ck451/ic451 lines name the cut at piece 136 of 137 (guest block offset 0x580, 14 dw), dword 10:
- a chain to the next 34-dword segment, GPU-mapped yes, host-readable yes;
- reason **L, not among the targets BC5's walk saw (written after the walk)**;
- NOP-ed by the repoint pass, because `BC5_0451_CHAIN_KEEP` was off (kept 0).

#1778 (piece 132 of 133) and #1795 (145 of 146) show the same. The title writes the chain packet behind its REWIND
after collect read the piece and before the filter's copy. The repoint pass then finds a chain to a target that is
not a piece, and NOP-s it.

**1(b): why in-place stopped from #1778.** It is the same event, not a resource limit. Both reach checks require
every IB packet of a piece in place to reach a piece in place:
- ix451's, before the filter;
- ip448's, after the filter.

They read the live piece. The late chain's target is not a piece, so piece 136 is demoted. The demotion then runs
back through every chained piece, and all 133-146 are copied. #1768 had no late packet during the walk, so 289 of its
290 pieces ran in place and the CP followed the tail live. The switch is the timing of the title's tail write
relative to BC5's walk.

**Fix `BC5_0451_TAIL_FOLLOW=1`** (mktl451b.py, backend after mktj451b.py; off in code; one archive for normal and lean):
1. The reach checks accept a chain to a GPU-mapped target that is not a piece. The CP follows it in the title's
   memory.
2. The repoint pass and pk451's late re-copy keep such a chain as the title wrote it (as CHAIN_KEEP) instead of
   NOP-ing it.
3. A copied piece whose top level ends with a REWIND, with no IB after it in the copy, is handed off. Its copy's 4
   dwords at the REWIND become an INDIRECT_BUFFER chain to the title's own REWIND, sized to the piece's end, with the
   high bits of the title's chain to that piece. The CP then meets the live REWIND and runs what the title wrote
   behind it. The fence stays after it.
   - Conditions: GPU-mapped, no COND_EXEC or chain before the REWIND, the guest's layout, not rc451's piece.
   - The copy's tail must equal the live tail, or the live tail must now hold an IB packet that the copy lacks.

**Catchers (tl451, into tj451's record).**
- Tail words at read: each chain that collect did not take, with its reason (Z, U, S, L), and each piece ending at a
  REWIND with nothing after it (E). Up to 6 words as read and now.
- collect's stop counts per image.
- The in-place and copy decision reasons per job.
- At each fence: images cut with the stream going on. This is a copied piece, not handed off, with no kept chain and
  its head unchanged, whose live chain leaves the image. The count must be 0 with the fix. The dump and a stderr
  summary at powers of two carry the totals.

**Checks.**
- Applied to u85's direct.cpp; every anchor matched once.
- The namespace and the changed reach, hand-off and keep code ran in a stub, compiled with clang -Wall -Wextra
  -Wshadow -Werror, normal and -DBC5_LEAN. A late-written chain behind a VALID REWIND gave:
  - with the word: hand-off W, the copy reads `c0023f00 <REWIND address> 2f300006`, cut 0;
  - without the word: the copy keeps the NOPs, and the catcher reports "image cut with the stream going on" #1.
- The tag tf451 was already the unit's (mktf451.py), so this kit uses tl451.

**Kit.** u86 = u85's args, backend list + mktl451b.py, words + `BC5_0451_TAIL_FOLLOW=1` (125 words).

## u86: TAIL_FOLLOW on the fourth title, 2026-12-09

Build priv451u86: normal febdba73, backend direct.cpp 69742bca, 0 errors and 0 warnings. I deleted d/priv451u84 for
room. The run was on boot 09:51:30 with 125 words and MangoHud off, started at 10:00:20.

**Result.**
- The run went past the old 85-98 s point. Frames kept changing up to 121 s after the first frame (2,458 frames).
- A job timeout came at 141.7 s, with 2,827 flips; vo439 counted 0 presented.
- At 10:03:01 the kernel logged ring timeouts on comp_1.1.1, comp_1.1.0 and gfx. The box rebooted at 10:03:49.
- There was no page fault and no illegal-opcode line.

**tl451.**
- Hand-offs: 0. Chains kept: 611 by the stop record. Live chain targets accepted in place: 237 plus 1,270 ix checks
  in the first 4,096 jobs.
- Collect's stops at read: L 89, Z 154.
- The cut count, 236 at fences, is the catcher's own false positive. Every printed case is piece 0, the root in host
  memory, which the unit reuses from submit to submit. The next kit must leave the root out.
- The hung gfx job #7755 (256 pieces) ends in a chain that was written late. That chain was kept, so its cut count
  now is 0.

**The stop (wg451).**
- IB1 is at the end of #7755's root, with nothing left to fetch.
- IB2_BASE is 0x800100015000, which has no BC5 mapping.
- CP_STALLED_STAT3 reads CE_WAITING_ON_CE_BUFFER_FLAG.

### u86's stop read offline, and the u87 kit (not built; waiting for a slot)

**1. CE/DE counters: not this stop.**
- **The rule today.** backend/policy/pm4-policy.tsv does not list the CE opcodes 0x80-0x88, so they fall under
  `default-op drop` and are NOP-ed in a copy. INDIRECT_BUFFER_CNST (0x33) passes. In-place pieces and TAIL_FOLLOW's
  kept chains run them as the title wrote them. No experiment handled CE counters before; exp 0443 recorded
  CE_WAITING_ON_CE_BUFFER_FLAG as "the constant engine waiting for the draw engine as usual".
- **The registers.**
  - The CE flags of u86 (STAT1 0xc00, STAT3 0x800) are the same in every wg451 record of this title: u84 try 3, u85,
    the 05:14 record and u86.
  - CP_STALLED_STAT2 0x00230000 decodes with umr's gc_10_1_0.reg to MEQ_TO_ME_NOT_RDY_TO_RCV, STQ_TO_ME_NOT_RDY_TO_RCV
    and EOPD_FIFO_NEEDS_SC_EOP_DONE. ME_WAIT_ON_CE_COUNTER (bit 9) is 0, and it was 0 in every earlier record.
  - GRBM_STATUS_SE0/SE1 0x6d400004: BCI, PA, SX, SPI, SC and DB busy, CB clean.
  - CP_BUSY_STAT: COHER_CNT_NEQ_ZERO and EOP_DONE_BUSY.
  - umr's wave dump found no active waves, but it also failed to read memory.
- **What stopped.** The draw pipeline did not drain. #7755's marks ran up to piece 90 (title order #140), and piece 91
  did not start. Piece 90's first packet is RELEASE_MEM 0x1f817 to the trace label, which still reads 0x1f816 (the
  release of piece 86). So the work between piece 86's release and piece 90's never reached end of pipe: pieces 87-89,
  among them 88, a 395-dword piece at title order #137, all copied.
- How many CE packets the title writes is not in any record; u87 counts them.

**2. IB2_BASE 0x800100015000** is in every earlier wg451 record too (u84 try 3, u85, 05:14). It is a stale register,
not this stop.

**3. The compute rings.** Every ring's last job began and ended its prologue (sm451), and each in-flight acb carries a
memory wait. Ring 0's #7760 waits on the trace label, which reads 0x1f816; the gfx job's piece 90 would release
0x1f817. So they are probably downstream of gfx, as before. Their exact waits are not decoded.

**4. A side effect of TAIL_FOLLOW, or the title's next step?** The fix acted in #7755 only at its end: piece 255's
late chain, kept. The GPU stopped at piece 90, in copied pieces whose bytes TAIL_FOLLOW does not touch. Before it, 611
chains were kept, with hundreds of live acceptances, in jobs that finished. #7755's 2 in-place pieces carry no marks,
so they cannot be placed. The reading is that the title went on loading (8,057 file reads) and its next step is a
draw that does not finish. This is not proven.

**u87 kit.**
- **mktl451c.py** (backend, after mktl451b.py):
  - tl451's end-of-image check leaves the root out (u86's 236 were all the root, a reused host buffer);
  - CE/DE census per gfx job, counting the CE packets above plus INDIRECT_BUFFER_CONST: what the title wrote in the
    image, what the GPU got, and what lies past the image in the stop walk. Run totals in the dump and on stderr.
- **mkwg451s.py** (unit, wg451's record): decodes CP_STALLED_STAT2, GRBM_STATUS2, GRBM_STATUS_SE0/SE1 and
  CP_CPF_STATUS, with names from umr's gc_10_1_0.reg.
- **No fix word.** Nothing in point 1 needs one.
- **Checks.** Applied to u86's direct.cpp and the unit (every anchor once). Both ran in stubs compiled with clang
  -Wall -Wextra -Wshadow -Werror, normal and -DBC5_LEAN. The decode of u86's values prints the names above, and the
  census counts a planted INCREMENT_CE_COUNTER.
- **Kit.** u87 = u86 + mktl451c.py + mkwg451s.py; the same 125 words.

**u87 addition: sd451, the stuck draw (catchers only, normal only; word `BC5_0451_STUCK_DRAW=1`).**

*History.* The nearest known class is F813, the draw that never ends (F588, F660, exp 0404; status open). Its records
have the same `CP_STALLED_STAT2` 0x00230000 (exp 0404: MEQ_TO_ME, STQ_TO_ME, EOPD_FIFO_NEEDS_SC_EOP_DONE) and
GRBM_STATUS 0xa2712028, where GE, PA, SX and SPI are busy and SC, DB and CB are idle. u86 has GRBM_STATUS 0xa7f12028:
the same bits plus BCI, SC and DB busy (bits 23, 24 and 26), with CB clean. So this is that class with the work one
stage further on, at the scan converter and depth. F519 (the first title, sampler T1) also had SC and DB busy, but its
CB was busy too.
- Exp 0404 found the first unfinished work of its hang to be a fast-launch DRAW_INDIRECT with sane arguments; the
  table catcher's changed slots were the title's own correctly ordered GDS copies.
- No F-row names stale indirect arguments, a dropped register or a missing depth surface as this class's cause.
- `VGT_CNTL_STATUS` read 0x5cd in every wg451 record of 2026-12-09, idle or not. It says nothing here
  (TODO(verify): probably not live on gfx10).

*Where the CP stood in u86.* CP_IB1_BASE 0x100c0000b760 is slot 12 dword 11736 of #7755, BUFSZ 0. wg451 found it "in
no copied piece". The reason: a chain to a copied piece lands on its pm451 mark, `kGap` (8) dwords before the piece,
and wg451 counts a piece from its start. sd451 counts the mark to the piece after it.

**mksd451b.py** (backend, after mktl451c.py):
- **When.** Once, at the first stop record: the job timeout, and the unit's records through `bc5_tj451_dump`.
- **Which job.** The oldest gfx job kept by tj451 with its sequence number set and no fence.
- **What it writes,** to the private dir (`~/bc5-data/priv/t4/sd451-<pid>-<ms>.txt`, mode 600):
  - pm451's last-run piece, and the next three pieces;
  - every dword as BC5's copy and as the title's memory now, differences marked;
  - the filter's changes in these pieces by opcode, and the registers of dropped SET_*_REG packets;
  - every draw, with its raw words and the state set before it in these pieces:
    - index base, size and type, and NUM_INSTANCES;
    - VGT_PRIMITIVE_TYPE, VGT_INDEX_TYPE, VGT_NUM_INSTANCES and GE_CNTL;
    - the PS, VS, GS, ES, HS, LS and CS program addresses, each marked host-readable or not;
    - the VGT_ context writes;
    - indirect and MULTI arguments read at dump time, and the index buffer's address checked.
- **The CP's place.** `bc5_sd451_cp` names the piece of CP_IB1_BASE with the mark counted, the offset into it, and
  BUFSZ.
- **Sources.** Register addresses from Mesa 0866ae7 `src/amd/registers/gfx10.json`, opcodes from `sid.h`.

**mksd451u.py** (unit, wg451's record):
- decodes SQ_DEBUG_STS_GLOBAL (busy, wave levels per SA) and SQ_DEBUG_STS_GLOBAL2 (FIFO levels);
- decodes GRBM_STATUS3, PA_CL/PA_SU_CNTL_STATUS and VGT_CNTL_STATUS with umr's fields;
- prints SPI_CSQ_WF_ACTIVE_STATUS and GE_INDX_OFFSET raw, and the CP_ME/PFP_HEADER_DUMP opcodes;
- calls `bc5_sd451_cp`.

The helper reads the new names only from `gpu-hang-quick-extra.u87`. That is the u63 list plus
`gpu-hang-quick-extra.u87.add`. `run451u63.sh` takes `XLIST=u87`.

*Checks.*
- Both scripts were applied to u86+mktl451c's direct.cpp and to the unit after mkwg451s (every anchor once).
- Stubs compiled with clang -Wall -Wextra -Wshadow -Werror.
- On a planted job, the dump marked a NOP-ed SET_CONTEXT_REG as dropped, with its register.
- DRAW_INDEX_OFFSET_2 and DRAW_INDEX_INDIRECT_MULTI were decoded with their arguments and count word.
- `bc5_sd451_cp` placed u86's CP_IB1_BASE on a piece's mark.
- With `-DBC5_LEAN` the catcher stays off.
- The full build is on the box at the slot.

*Kit.* u87 = u86 + mktl451c.py + mkwg451s.py + mksd451b.py + mksd451u.py, with 126 words (+`BC5_0451_STUCK_DRAW=1`).
At the slot:
- `cat gpu-hang-quick-extra.u63 gpu-hang-quick-extra.u87.add > gpu-hang-quick-extra.u87`;
- run with `XLIST=u87`.

## u87: sd451 on the fourth title, 2026-12-09 (boot 10:40:20, module 0011, nohole 4)

- **Build and run.**
  - priv451u87 built after one kit fix: mktl451c's counter `g_ce_jobs` was unused and broke -Werror on the box. The
    stubs had not included that line.
  - Run 10:52:12 with `XLIST=u87`, 126 words, MangoHud off.
  - Stop 95.3 s after the first frame, 1,939 flips, vo439 presented 0. That is inside the old 85-98 s window. u86
    passed it and stopped at 141.7 s, so where it stops spreads from run to run.
- **The kernel at 10:54:08.**
  - comp_1.0.1 timed out (signalled 71, emitted 73) and its reset succeeded.
  - gfx timed out (8606/8608), its reset failed, and gpu-watch rebooted the box at 10:54:54.
  - No page fault.
- **tl451.** 0 cuts of 1,942 jobs judged (the root left out), 0 hand-offs, 59 chains kept.
- **CE/DE census.** 0 in every class, so no CE use.
- **The stop has the same form as u86.**
  - CP_STALLED_STAT2 0x00230001 (as u86, plus PFP_TO_CSF_NOT_RDY_TO_RCV).
  - GRBM_STATUS 0xa5e12028, with GE, SPI, BCI, SC and DB busy and CB clean. SE0/SE1 0x68400004 (no PA or SX this
    time).
  - SPI_CSQ_WF_ACTIVE_STATUS 0 and GRBM_STATUS3 0.
  - The helper returned no SQ_DEBUG_STS_GLOBAL(2), PA_CL/SU, GE_INDX_OFFSET or ME/PFP header dump: "not in the quick
    dump".
- **The stuck job.** gp #2521 seq 1942: 128 pieces, 62 copied and 66 in place.
  - All 61 pm451 marks ran, the last at copied piece 61.
  - pw451 puts CP_IB1 in piece 90: in place, 423 dwords, BUFSZ 0. Its tail is SET_BASE (base 1) and DRAW_INDIRECT
    (offset 0, base-vertex and start-instance at SH offset 0x280, initiator 2), then a chain. The words now match the
    words at submit.
  - The ME waits in piece 92 for its own RELEASE_MEM value 0x509e on the trace label 0x1055c00200. The label reads
    0x509c: piece 84's release landed, and piece 88's (0x509d) never did.
  - So the draw that does not drain is in pieces 84-87. All four run in place: the filter did not touch them. In u86
    the same span (87-89) was copied. The cause is not a packet the filter changed in the stuck span.
- **sd451 missed the span.**
  - It took the last marked piece (61) and the next three (62-64). The marks cover copied pieces only, and the stuck
    span lies past them.
  - Its copy-against-live compare of piece 61 is wrong: the copy pointer holds other words (an ACQUIRE_MEM/DISPATCH
    stream, while the live piece starts with the RELEASE_MEM 0x5096 that tj451 recorded). In.copy is probably a
    staging buffer that was later reused (TODO(verify)). Its "rewritten" counts are not valid.
  - `bc5_sd451_cp` named slot 0's older job for the same guest address, because a title buffer is reused across jobs;
    pw451 named the right one.
- **Records.**
  - `exp0451/u87.log.zst` and `u87.kern.txt`;
  - faults `wg451-20261209-105405-19616.txt` and `tj451-19616-819149.txt`;
  - private `~/bc5-data/priv/t4/sd451-19616-819132.txt`;
  - screenshots in `~/bc5-data/priv/t4/105213/` (t30, t60).
- **Housekeeping.** The run script did not reach its restore, so the helper's list was put back by hand (48 names).

## u88 kit: sd451c, the stuck draw read from the CP's place (catchers only), 2026-12-09

**Why the u87 helper skipped registers.** The quick-dump helper (`bc5-gpu-hang-quick`) reads at most **48** names
from `gpu-hang-quick-extra.txt`. The u63 list already held 48, so the nine names u87 appended were never read.
- `GRBM_STATUS3` and `SPI_CSQ_WF_ACTIVE_STATUS` came from its fixed list.
- The ME/PFP header dumps are in its "header history" block (8 reads each), not the register block.

`gpu-hang-quick-extra.u88` has 41 names: u63's without the 16 `IH_VMID_*_LUT` (an old VM question), plus:
- SQ_DEBUG_STS_GLOBAL and GLOBAL2;
- PA_CL_CNTL_STATUS and PA_SU_CNTL_STATUS;
- GE_INDX_OFFSET;
- IA_UTCL1_STATUS and IA_UTCL1_STATUS_2;
- the two header dumps.

umr's gc_10_1_0.reg has no DB or SC busy-status register beyond GRBM's (DB_DEBUG* hold settings).

`run451u63.sh` now puts the list back through an EXIT trap. It also restores a list left behind by a run the box
dropped, at its next start (u87's reboot left the u87 list in place).

**mksd451c.py** (backend, after mksd451b.py; the word BC5_0451_STUCK_DRAW=1; normal only).
- Register names, fields and event names are generated from Mesa 0866ae7 `gfx10.json` (`~/src/mesa` on the box).
- It runs at wg451's record, after sd451b's line, and writes `~/bc5-data/priv/t4/sd451c-<pid>-<ms>.txt`.
- **The job**, named as pw451 names it. If CP_IB1 lies in a slot's image, the piece is found with the mark counted.
  Otherwise it is the newest kept slot with a piece starting at CP_IB1.
- **The words the GPU got:**
  - for a copied piece, the slot image at its offset (no staging buffer);
  - for an in-place piece, the title's memory, marked against pw451's snapshot at submit.
- **The window** runs from the piece of the last landed release to the CP's piece, at most 32 pieces. For each address
  released twice or more in the job, the release whose value memory holds now has landed, and the next one has not.
- **Draws** in the window are decoded. Indirect arguments are read through the SET_BASE in force, with counts flagged
  ZERO, HUGE (> 2^24) or UNREADABLE. Also printed: NUM_INSTANCES and the index buffer.
- **The state in force**, accumulated from the job's first piece across copied and in-place pieces, as the GPU got it:
  - SET_CONTEXT, SH and UCONFIG writes, and LOAD_SH/CONTEXT_REG_INDEX values read now;
  - every register by name at the first window draw, and the changes at each later draw;
  - fields for the DB, PA_SC, PA_CL, VGT/GE, CB mask and SPI Z/PS registers;
  - every *_BASE address and shader program, checked against the host's own GPU-map test (kept from the last gfx
    submit) and for host readability.
- **Events:** EVENT_WRITE and RELEASE_MEM in the window by name, and the job's census.
- **The filter's changes** in every copied piece up to the CP: dropped or rewritten, by opcode, by register name, and
  EVENT_WRITE by event name.
- **The depth census:** for the Z write base and HTILE in force, how many kept jobs draw with that Z base, with
  Z_WRITE_ENABLE, with DEPTH_CLEAR_ENABLE or with DECOMPRESS_ENABLE, and how many name the HTILE address.
- **Limits.** State set before the job (an earlier submit) is not seen. Kept jobs are each slot's last.

*Checks.* Applied to u87's direct.cpp (every anchor once). A stub run, clang -Wall -Wextra -Wshadow -Werror, normal and
-DBC5_LEAN, showed on a planted two-piece job:
- the landed and unlanded release pair, and the window;
- the DRAW_INDIRECT arguments with the HUGE and ZERO flags;
- named registers with fields;
- the addresses' map state;
- a dropped DB_COUNT_CONTROL by name;
- ZPASS_DONE by name.

*Against exp 0404's F813 record.* 0404's stuck draw was a DRAW_INDIRECT, fast-launch NGG
(VGT_SHADER_STAGES_EN 0x482030, GE_CNTL 0x201, points), with sane arguments. No depth state was read. u87's CP piece
also ends in a DRAW_INDIRECT, but the unfinished span (84-87) was not read. sd451c prints VGT_SHADER_STAGES_EN with
its fields and the DB state, so u88 can say whether the class has the same draw type. Until then F813 is the nearest
row, not a match.

*Kit.* u88 = u87 + mksd451c.py, with the same 126 words. Run with `XLIST=u88`.

*Note.* The unit already used the tag sd451 (u78's mksd451h.py, same-writes log). The two are separate TUs and
separate namespaces (`::sd451` against `bc5::direct::sd451`), but the tags in records are shared.

## u88: sd451c on the fourth title, 2026-12-09 (boot 11:18:41, module 0011, nohole 4)

- **Build and run.**
  - priv451u88 built after two fixes in mksd451c. The dump has to sit after wg451, and in the file's anonymous
    namespace: the backend's `bc5::direct` code lives in one, and the stub had not modelled that.
  - Run 11:28:52 with `XLIST=u88` (41 names read).
  - Stop 81.8 s after the first frame, 1,902 flips, presented 0. The kernel: comp_1.1.1 timed out (reset
    succeeded), then gfx (6069/6071), and the box rebooted at 11:31:17.
  - The list was restored by hand after the reboot; the new start-of-run restore covers the next run.
- **Registers (now read).**
  - SQ_DEBUG_STS_GLOBAL and GLOBAL2 are 0: no waves and empty FIFOs. PA_CL and PA_SU are idle, GE_INDX_OFFSET 0,
    SPI_CSQ_WF_ACTIVE_STATUS 0.
  - GRBM_STATUS 0xa5e121ac: GE, SPI, BCI, SC and DB busy, CB clean (as u86 and u87).
  - CP_STALLED_STAT2 0x00031002: PFP_TO_MEQ, ME_RCIU_NOT_RDY_TO_RCV, MEQ_TO_ME and STQ_TO_ME. This time there is no
    EOPD_FIFO_NEEDS_SC_EOP_DONE.
  - ME and PFP header dumps 0xc0047600: SET_SH_REG of 6 dwords. The ME waits on the register interface with a
    SET_SH_REG.
- **The job and the window.** gp #2521 is not the job this time: it is gp #1995 (seq 1905), with 362 pieces.
  - CP_IB1 is piece 95: in place, 5,391 dwords, 1,871 left to fetch, so the fetch point is about +3520.
  - The release at piece 95 +0 (0x1055c00760) landed, so everything before piece 95 finished. The window is piece
    95 alone.
- **Piece 95.** 156 draws: 100 DRAW_INDIRECT and 56 DRAW_INDEX_INDIRECT, all through SET_BASE 1 and all with
  NUM_INSTANCES 1. Arguments as read at dump time:
  - 48 vertex counts are 0;
  - 5 indexed draws have instance count 0 (+2077, +2103, +2129, +3273, +3507);
  - none is HUGE or UNREADABLE.

  The last draw before the fetch point is +3507: DRAW_INDEX_INDIRECT, index count 6, **instances 0**, index buffer
  0x10bf5221e0 (6 indices, mapped).
- **Pipeline mode.**
  - +0 to +1971: fast-launch NGG (VGT_SHADER_STAGES_EN 0x00082030, GS_FAST_LAUNCH, ES_EN 2).
  - +1971 to +3593: NGG passthrough (0x02002000). The fetch point lies in this span.
  - From +3593: fast launch again.
- **Depth state in force** (loaded with LOAD_CONTEXT_REG_INDEX, read at dump time):
  - DB_Z_INFO 0x22900983: Z_32_FLOAT, SW_MODE 24, TILE_SURFACE_ENABLE (HTILE on), ITERATE_256, 1 sample;
  - DB_STENCIL_INFO S8, TILE_STENCIL_DISABLE;
  - Z read and write base 0x105ef60000, stencil 0x105fe60000, HTILE 0x1060220000, all GPU-mapped; size 2560x1440;
  - DB_RENDER_CONTROL 0x60 (depth and stencil compression off);
  - **DB_COUNT_CONTROL 0x11000100: ZPASS_ENABLE**, an occlusion count is running;
  - DB_DEPTH_CONTROL: Z test and write and stencil on.
  - Every CB, DB, PS, ES and CS address is GPU-mapped.
- **Events.** None in piece 95 besides its first release. The job has PIXEL_PIPE_STAT_CONTROL x1 and
  PIXEL_PIPE_STAT_DUMP x50 (the occlusion queries), plus DB/CB flushes.
- **The filter's changes, job start to the CP.**
  - dropped: 208 SET_UCONFIG_REG of SQ_THREAD_TRACE_USERDATA_2/3 (thread-trace markers) and 35 of op 0x59;
  - rewritten: 141 RELEASE_MEM, 60 INDIRECT_BUFFER, 8 CLEAR_STATE (op 0x12) and 3 DMA_DATA.
  - Nothing on the DB, PA, VGT or GE side was dropped.
- **Depth census.** Of the 105 kept slots' last jobs, 10 draw to this Z base: 8 with Z writes, 1 with a depth clear.
  6 name the HTILE address.
- **Mesa 0866ae7 `ac_gpu_info.c`, gfx10 workarounds.**
  - `has_zero_index_buffer_bug` (0-sized index buffers): not this, the buffers are 6 and 48 indices.
  - `has_two_planes_iterate256_bug`: 4x MSAA only, and this surface has 1 sample.
  - `has_vgt_flush_ngg_legacy_bug` (NGG to legacy): not this, both modes here are NGG.
- **Records.**
  - `exp0451/u88.log.zst` and `u88.kern.txt`;
  - faults `wg451-20261209-113030-15987.txt`;
  - private `sd451c-15987-709082.txt`;
  - screenshots `~/bc5-data/priv/t4/112852/`.

## u88 offline (A1-A3) and the u89 kit: sd451d, 2026-12-09 (laptop, records only)

- **A1, the 3 rewritten DMA_DATA and the 8 rewritten CLEAR_STATE.** u88's record holds counts only; the words of the
  copied pieces were not kept, and the slot images are gone with the reboot. Piece 95 itself has no DMA_DATA. What the
  code can do to a DMA_DATA (policy.cpp, u88's words):
  - exp 0087's `dma_source`: in a copied piece, a copy (SRC_SEL 0 or 3) gets BC5's submit-time snapshot as its source.
    Only source dwords 2-3 change. Destination, byte count and CP_SYNC stay. A fill (SRC_SEL 2, DATA) is never
    touched. In pieces run in place the source stays live (dl451, `BC5_0451_DMA_LIVE=1`).
  - CP_SYNC is stripped and the GDS shadow applies only to GDS DMAs.
  - So an HTILE or Z fill reaches the GPU as the title wrote it. Whether one of the 3 copies targets a depth surface
    is unknown until u89 prints them.
  - Caveat on the count: sd451c compares the slot image with the title's words now. A title that reused that memory
    after the submit also counts as "rewritten".
- **The CLEAR_STATE rewrite.** The title writes cmd 1 (push) and cmd 2 (pop). u88's log shows this job's copied
  piece 61 with cmd 1 at +55, cmd 2 at +116 and cmd 1 at +143; the rest are past the log cap. The filter makes both
  cmd 0, the kernel's clear state (rule `clear_state`; `bc5/state_stack.hpp`: the console driver brackets its
  internal draws, clears and resolves, with push/pop).
  - With `BC5_0439_PIECE_STATE_STACK` unset, as in u88, no pop inside a piece is restored. So on the GPU every context
    register set before the last CLEAR_STATE holds the kernel's default.
  - sd451c's state walk does not model this. The state it printed for the stuck draw is the title's last write, not
    the GPU's. Example: DB_RENDER_CONTROL 0x60 and DB_COUNT_CONTROL (ZPASS_ENABLE) come from piece 61 +321/+328, a
    whole-context load after the push at +143. On the console the pop would bring back the values from before the
    push, whatever they were. On the GPU, a pop after +328 leaves the defaults.
- **Op 0x59 is REWIND,** BC5's own NOP-ed form. rp451 prints the copy as `c0005900 80000000` (VALID set) where the
  guest has other words. The 35 "dropped 0x59" in sd451c are these, not title packets.
- **A2, CPU writes.** `BC5_0451_REPLAY_ONLY_OFFGPU=1`: the soft CP performs only packets BC5's filter took off the
  GPU.
  - Over the whole run, oa451 counted 2 performed memory writers, both RELEASE_MEM (label words) in early job copies
    (printed for counts 1-8 and powers of two; nothing else was printed).
  - The 0x79 and 0x59 rp451 lines are register/REWIND replays without a memory destination.
  - The flip-label clear (`BC5_0451_CLEAR_AT_FLIP=2`) writes labels.
  - No DMA_DATA or WRITE_DATA was performed on the CPU, and no CPU write went into the Z, stencil or HTILE ranges.
  - So no GPU-read surface was written on the CPU, and no fill was altered: no fix word in u89 (the order's
    condition).
- **A3, the SET_SH_REG and the stuck draw.**
  - The ME stands at the SET_SH_REG `c0047600`. Piece 95 has two at the fetch point: +3512, offset 0x90 =
    SPI_SHADER_USER_DATA_GS_4..7, and +3518, offset 0x10 = SPI_SHADER_USER_DATA_PS_4..7 (gfx10.json, SH base 0xb000).
    Each writes 4 dwords `4afd8170 00000010 0d03c86c 00009001`, the next draw's user data.
  - The last draw fetched before them is **+3507, DRAW_INDEX_INDIRECT**: `00000000 00000280 00000280 00000000`
    (data offset 0, base-vertex/start-instance location 0x280, as all 156 draws of the piece; initiator 0).
    - Its arguments are at SET_BASE 1 0x1051b1c018: index count 6, **instances 0**, start 0, base vertex 0, start
      instance 0. These were read at the stop, not at the submit.
    - Index buffer 0x10bf5221e0, 6 indices, type 0.
  - Its state:
    - NGG passthrough (VGT_SHADER_STAGES_EN 0x02002000 since +1971);
    - DB_DEPTH_CONTROL 0x00700767: Z test GEQUAL, Z write, stencil on, func ALWAYS;
    - DB_SHADER_CONTROL 0x2061: Z_EXPORT_ENABLE, Z_ORDER 2, KILL_ENABLE, CONSERVATIVE_Z_EXPORT;
    - DB_RENDER_OVERRIDE FORCE_SHADER_Z_ORDER;
    - DB_Z_INFO with TILE_SURFACE_ENABLE;
    - DB_RENDER_CONTROL 0x60 and DB_COUNT_CONTROL ZPASS_ENABLE, both as the title last wrote them (piece 61) and
      possibly the kernel's defaults on the GPU (above).
  - The next draws, +3533/+3559/+3585, have the same shape with 8, 3 and 5 instances.
- **u89 kit: `mksd451d.py`** (backend, after mksd451c.py; catchers only, under sd451's word `BC5_0451_STUCK_DRAW=1`,
  normal only, TAIL_FOLLOW unchanged).
  - At each gfx submit:
    - indirect arguments copied per piece;
    - a run-wide ring of every DMA_DATA and CLEAR_STATE (title words and the words the GPU got);
    - a ring of draws whose DB_RENDER_CONTROL clears, copies, resummarizes or decompresses, with the Z, stencil and
      HTILE bases (GPU view: cmd 0 drops the context).
  - At the stop:
    1. CLEAR_STATE up to the stuck draw, and the context registers set before the last one;
    2. this job's DMA_DATA/CLEAR_STATE decoded both ways;
    3. the window's arguments at the submit against now;
    4. Z/stencil/HTILE samples: first and last 4 KiB, FNV-1a, zero words, words equal to the first;
    5. ring hits on those surfaces;
    6. the finished twin in another kept slot whose fence passed, with a register diff;
    7. every EVENT_WRITE with an address (ZPASS_DONE, PIXEL_PIPE_STAT_DUMP) against the fetch point, with 8 dwords
       there.
- **Not in u89: GPU-clock marks per draw inside a piece run in place.** A mark is a packet. A piece run in place is the
  title's memory, so a mark there means copying the piece, which changes what is under test. Item 7's ZPASS_DONE
  results show how far the DB got instead.
- **A ready arm, no code:** `BC5_0439_PIECE_STATE_STACK=1` (in the build, off) restores a pop inside copied pieces.
  It sees only the copied pieces' SET_* packets.
- **Laptop check:** `mksd451d.py` applied to u88's generated direct.cpp. A stub with the generated blocks (wg451,
  sd451d, sd451c's dump) compiled with clang++ 20 `-std=c++20 -Wall -Wextra -Wshadow -Werror`. Its run printed all 7
  sections on a synthetic job: push/pop to cmd 0, a DMA fill into HTILE, args changed after the submit, a twin, and
  ZPASS before and after the fetch point.
- **Kit:** u89.be = u88.be + `mksd451d.py`; u89.args and u89.words = u88's; helper list u88 (`XLIST=u88`).

## u89: sd451d on the fourth title, 2026-12-09 (boot 11:45:49, module 0011, nohole 4)

- **Build:** priv451u89 = u88 + `mksd451d.py`. Normal and lean rc 0 with 0 errors; lean 9b93fc9a.
- **Run:** started 11:55:48 with XLIST=u88 and MangoHud off.
- **Stop at 89.7 s** (ls451: 1,713 frames, the last frame change 7.7 s before). BC5's record ran:
  - sd451c named job gp #1810, CP in piece 100, window from piece 90.
  - wg451: CP_IB1 0x101100015140 lies in a BC5 slot, so this time **the CP's piece is a copied one** (u88's was in
    place). CP_IB2 0x800100015000; 0 waits not met.
  - wv451 found 0 waves.
- **The box froze after the record** and rebooted itself at 11:58:10:
  - the log ends with mo451/ls451 lines at about 91 s;
  - the previous boot's journal ends at 11:57:09;
  - no kernel line was kept.
- **The record files were written and lost:** `sd451c-16651-698869.txt`, `wg451-…-16651`, `wv451-…`, `cx451-…`. The page
  cache never reached the disk. The run log survived, saved as `u89.log.zst`.
  - u90 calls `sync()` after the record.
- **The run script's list restore** does not cover a box drop: the 48-name list was put back by hand from the
  `.restore` file.

## u90 kit: pp451, CLEAR_STATE push/pop as the title wrote them (arm), 2026-12-09

- **The reason for reopening F27** (the top's decision, autonomy):
  - F27's test of cmd 1/2 (exp 0016, runs 16-20) ran with CONTEXT_CONTROL forced to 0x80000000/0x80000000, register
    shadowing off. The two were never isolated (F926).
  - Today the guest's CONTEXT_CONTROL passes (`BC5_0439_PASS_CONTEXT_CONTROL=1`), so cmd 1/2 with shadowing on has
    never been tried.
  - The console executes cmd 1/2. The rewrite to cmd 0 is a known deviation: after each bracket the GPU holds the
    kernel's clear state where the console holds the title's saved context (F35).
- **F27's form, to recognise it:** the job holding the pop completes and signals its fence, then the next submission
  stops 5-100 ms later, even an IB of NOPs, with no VM fault (exp 0016 run 19). No register picture was recorded
  then.
- **What the history says about the other routes:**
  - The root tracker (F35, `state_stack`) restores pops at the root IB only.
  - `BC5_0439_PIECE_STATE_STACK` was left off because the third title had no push/pop in pieces (exp 0439 N1).
  - That arm also turns off every in-place piece (`cs_stack` skips ix451 eligibility and the in-place path), so it
    is confounded here.
  - A piece whose CLEAR_STATE the filter changes fails ix451's `piece_ok`, so it is always copied. In-place pieces
    never ran cmd 1/2, and one job never mixed real push/pop with clears, before u86 or since.
- **pp451, `BC5_0451_PUSHPOP_PASS=1`** (`mkpp451b.py`, backend after mksd451d.py; off in code, normal and lean):
  - **When:** on the GFX ring, while the guest's CONTEXT_CONTROL passes.
  - **What passes:** a CLEAR_STATE whose title cmd is 1 or 2 keeps the title's dword 1 after the filter; cmd 0 and 3
    stay as today.
  - **Where:** after every GFX filter: the root IB, ix451's in-place trial, the piece copy, rc451's continuation and
    pk451's re-filter.
  - **In place:** such a piece no longer fails `piece_ok` for this packet, so it may run in place when nothing else
    blocks it.
  - **The root tracker** is skipped while the arm is active: the CP's own stack does that job.
- **Catcher** (normal only):
  - Per GFX job: push, pop and clear counts in the title's words, the job's net, and the run's depth (max and min).
  - Jobs with net != 0, i.e. a pair split across submissions. This answers whether a kernel preamble between
    submissions could break the title's stack. The kernel's own CONTEXT_CONTROL and clear-state emission between
    jobs is TODO(verify) against amdgpu's `gfx_v10_0.c`.
  - The cmd 1/2 passed.
  - At the record: the totals and the last job with a passed push/pop against the stuck one.
- **Laptop check:** applied to u89's generated direct.cpp. A pp451 stub compiled with `-Werror`, normal and
  `-DBC5_LEAN`. On a synthetic job, cmd 1/2 came back and cmd 0 stayed; the catcher counted push 2, pop 1, net 1.
- **Kit:** u90.be = u89.be + `mkpp451b.py`; u90.args = u89's; u90.words = u89's + `BC5_0451_PUSHPOP_PASS=1`.

## u90: pp451 (BC5_0451_PUSHPOP_PASS=1) on the fourth title, 2026-12-09 (boot 11:58:10, module 0011, nohole 4)

- **Build:** priv451u90, normal and lean rc 0.
- **Run:** started 12:08:04 with 127 words, XLIST=u88 and MangoHud off.
- **Stop:** BC5's record at **123.1 s after the first frame with content, 2,565 flips**; a second record at 127.3 s.
  - The kernel: gfx_0.0.0 timeout (signaled 9882, emitted 9884), ring reset failed. bc5-gpu-watch crashed the kernel
    for a reboot at 12:10:29, and the box came back at 12:11:13.
  - The top read compute-ring timeouts, plus a gfxhub fault at vmid 0 (client CPG) on the reset path.
  - The records reached the disk (sync).
- **pp451 counts:**
  - Every printed job (69 lines, through job gp #2105) had **push 0, pop 1**, and 65 of them also one cmd 0.
  - The running depth fell by one per job (-2,048 at job 2105), and every job with push/pop had net -1.
  - So the title's GFX jobs carry one unmatched pop each, the console driver's per-DCB context restore (exp 0016
    run 19's `COND_EXEC` + cmd 2), and no push/pop pairs in the printed jobs.
  - The stop-line totals were not printed, because sd451c found no job.
- **F27 did not show:** about 2,000+ jobs ran a cmd 2 pop on the GFX ring with the guest's CONTEXT_CONTROL, and the
  game went on for 123 s. F27's stall (the next submission stops 5-100 ms after a pop) is gone with shadowing on.
- **The stop's form changed:**
  - GRBM_STATUS 0xa0001028: DB_CLEAN, CB_CLEAN, CP_BUSY. No SC/DB/SPI busy, no waves (SQ_DEBUG 0), PA idle.
  - CP_STAT: ROQ_INDIRECT1_BUSY, PFP_BUSY, **CE_BUSY**; CP_BUSY_STAT **CE_PARSING_PACKETS**.
  - CP_STALLED_STAT1 **ME_HAS_ACTIVE_CE_BUFFER_FLAG, ME_HAS_ACTIVE_DE_BUFFER_FLAG**; STAT3
    **CE_WAITING_ON_CE_BUFFER_FLAG**.
  - ME header 0xc0023f00 (INDIRECT_BUFFER), PFP header 0xc0001700. In the helper's later dump: ME 0xc0004200,
    PFP 0xc0017900.
  - CP_IB1_BASE 0x104c6c694c, BUFSZ 0. This is guest memory, 6,675 dwords into a region where in-place pieces of
    3 kept jobs start (0x104c6c0100); no kept piece starts there.
  - So sd451c/sd451d found no job, and **sections 1-7 were not written**: no stuck draw, no HTILE/Z sample, no twin.
- **Screenshots:** `~/bc5-data/priv/t4/120804/`, t30, t60, t120.
- **Records:**
  - `u90.log.zst`;
  - faults `wg451-20261209-121016-12057.txt` and `-121023-`;
  - `quick-pw451-12057-k0.txt`, `gp451-…-12057-{1,2}`, `tj451-12057-72001*`;
  - private `sd451c-12057-726177.txt` and `-733261.txt` (one line each).

## u91 kit: wa451 (who writes the indirect arguments), and the top's points a-c, 2026-12-09 (laptop, records only)

**Correction to the u90 report: the CE flags are not a new form.**
- The same CE flags stand in earlier stops: CE_PARSING_PACKETS, ME_HAS_ACTIVE_CE/DE_BUFFER_FLAG and
  CE_WAITING_ON_CE_BUFFER_FLAG. See u29p ("the CE has no work"), u62a, and the section "the gfx stop is not a CE/DE
  wait".
- tl451c has been on since u87 (`BC5_0451_TAIL_JOB=1`). At u90's stop it counted **0 CE packets over the whole run**,
  in the title's words and in the GPU's: LOAD/WRITE/DUMP_CONST_RAM, INCREMENT/WAIT CE and DE counters, and
  INDIRECT_BUFFER_CONST. The source is u90's log, the tl451c line.
- So no new CE packet census is needed: tl451c's census stays on in u91.
- The CE registers go into the helper list anyway (the list file `gpu-hang-quick-extra.u91`): CP_CE_IB1/IB2
  BASE_LO/HI/BUFSZ, CP_CE_HEADER_DUMP, CP_CE_INSTR_PNTR, CP_CE_COUNTER, CP_DE_CE_COUNT and CP_DE_DE_COUNT. All names
  are from umr's `gc_10_1_0.reg`.
- To make room for them, CP_COHER_START_DELAY, CP_ME_COHER_CNTL, CP_ME_COHER_SIZE and CP_ME_COHER_BASE leave the
  list. That is 48 names, the helper's limit.
- What did change in u90's stop: no waves, and CP_IB1 inside guest memory where in-place pieces start.

**b. The u88 "cmd 1 at piece 61 +55/+143" lines: job #1995, the stuck job.**
- In u88's log the three cz451c lines (5424-5426) stand between job #1994's lt451 line and job #1997's ml451 line.
- sd451's record names job #1995 (seq 1905, pieces 61..64) as the one that timed out, and its piece 61 is the same
  piece: guest 0x104c802200, 418 dwords, copied.
- That piece holds **four balanced pairs**:
  - pushes at +55, +143, +231 and +319;
  - pops at +116, +204, +292 and +380;
  - all unconditional (the COND_EXECs near them cover 8 dwords of other packets);
  - each one rewritten to cmd 0 by the filter (the record's "op 0x12 rewritten x8").
- cz451c prints three examples per rule, hence only +55, +116 and +143.
- The bracket is exp 0016's (README, the listing at +1719..+1783):
  - CONTEXT_CONTROL with load 0 and shadow 0x80018001;
  - push;
  - LOAD_CONTEXT_REG_INDEX from the title's context table;
  - the internal work;
  - CONTEXT_CONTROL with shadow 0x80018003;
  - pop.
- **It does not contradict u90.**
  - pp451 printed jobs only through gp #2105. Up to there the depth equals minus the job count, so no job up to
    #2105 had a push.
  - u90 stopped at job #4565, and the stop totals were not written (no job found).
  - In u88 the first pair cz451c printed is in the stuck job itself. cz451c prints only pieces that were blocked
    from running in place, so earlier pairs elsewhere are not ruled out.
- u91 prints pp451's totals even when no job is found. wa451 prints every job with a push (up to 64) and the stuck
  job's CLEAR_STATEs.

**a. A pop with no push (u90: one per job, depth -2,048).**
- **The kernel side.** The facts come from `~/bc5-work/gfx_v10_0.c` on the box. TODO(verify) that this copy is the
  exact source of the ten-ring module.
  - gfx_v10_0_ring_emit_cntxcntl writes CONTEXT_CONTROL with load_enable. On a context switch it adds
    load_global_config/uconfig, load_cs_sh_regs, load_per_context_state and load_gfx_sh_regs (dword 1 0x81018003).
    The shadow dword is 0. CE metadata is written only with gfx.mcbp.
  - The ring start sends PREAMBLE_CNTL, CONTEXT_CONTROL 0x80000000/0x80000000, the clear-state context registers,
    and the end of the preamble.
  - There is no `cp_gfx_shadow` in the file. TODO(verify): upstream has the user-context shadow
    (AMDGPU_CHUNK_ID_CP_GFX_SHADOW) on gfx11 only.
  - So the kernel sets up **no shadow area** for our context. The load bits only let the title's own LOAD_*_REG
    packets run, and those read tables at the addresses the packets name (the title's memory).
- **What the CP does with an unmatched cmd 2:** no public source within reach says. PAL's enum names the commands
  only. TODO(verify). There are two readings:
  - (i) the CP keeps pushed state in internal storage, so an unmatched pop restores whatever is there (an older
    push, or the clear state);
  - (ii) the pop restores from shadow memory that was never set up here: zeros or stale words.
  - Either way, after an executed unmatched pop the context registers are not the title's. Draws that rely on them
    would render wrong or dark. That fits the maintainer's "partly loaded, dark", but it is not shown.
  - Whether the CP executes these pops at all depends on the COND_EXEC around them. u91's wa451 prints each one with
    its COND_EXEC, the flag's address, and the flag's value at submit and at the stop.
- **The CE part of the hypothesis falls.** The CE runs nothing in this stream (above). TODO(verify): the CE loads
  constant RAM, not context registers.
- **The faithful alternative is the host tracker (bc5/state_stack.hpp). What it would take:**
  1. **Pops across submissions.** Today a tracker lives per IB, and an unmatched pop is "left to the filter"
     (`Stats.unmatched_pops`). The per-job pop needs a rule for what the console restores.
     - If it is the context as the previous submission of the same context left it (the console's context-switch
       restore; TODO(verify)), then on BC5's one hardware context the faithful form is to drop the pop. cmd 0 (the
       old rewrite) resets to the clear state instead, and passing it (u90) runs the unknown of reading (i)/(ii).
  2. **Conditional pops.** The tracker leaves them to the filter today (`Stats.conditional`). It would have to put
     its restoring SET_CONTEXT_REGs inside the COND_EXEC (grow its exec count), or read the flag at submit, which
     races with the writer.
  3. **Balanced pairs** (piece 61): the restore in every copied piece. cs439's piece stack
     (`BC5_0439_PIECE_STATE_STACK`) has it, but it disables every in-place piece and sees only copied pieces' SET_*.
     Needed instead:
     - only pieces with a pop (or a push whose pop is in a later piece) are kept from running in place;
     - the tracker's context state is carried across pieces, reading the in-place pieces' SET_* and the
       LOAD_CONTEXT_REG tables at submit (a table changed after the submit is a race to name).
     - Before PUSHPOP_PASS such pieces were always copied (the filter changed them), so the copy cost is the old one.
  - Proposed as u92 once u91 says which pops execute. Nothing written yet.

**c and points 1-4: mkwa451b.py** (backend, after mkpp451b.py), `BC5_0451_ARGS_CENSUS=1`. It is a catcher, off in
code, compiled out of lean.
- **At each submit (gfx and compute),** from the words the GPU gets, the memory the job names:
  - at each DISPATCH_DIRECT/INDIRECT with new user data:
    - COMPUTE_USER_DATA pairs that form a guest address ("u");
    - buffer V#s inline or in the first 64 dwords those pointers reach ("v");
    - address pairs in those dwords ("t");
  - the memory operands of the packets that write ("p").
  - The last 1,024 jobs are kept.
- **Each indirect draw's arguments** (sd451d's read: SET_BASE 1 + offset, 5 words):
  - the newest four kept jobs whose ranges hold the address, plus this job's own;
  - each writer's fence state at this submit (passed or in flight).
  - A line is printed for the first 16 gfx jobs with indirect draws, then at powers of two.
- **An IB history ring** (65,536 pieces). sd451c's lookup falls back to it when CP_IB1 is inside no slot image and
  starts no kept piece (u90's case); the end of the range counts, since BUFSZ 0 means the IB was fetched whole.
- **The CLEAR_STATE census:** every cmd != 0 in the title's words, with its piece, dword, in place or copied, the
  COND_EXEC that covers it, and the flag at submit.
- **At the stop (sd451c's record, also when no job is found, now with pp451's totals too):**
  - the history's matches for CP_IB1;
  - for the stuck job and the last four gfx jobs with indirect draws: each draw's arguments at submit and now, ZERO
    COUNT / ZERO INSTANCES, the writers then and the kept jobs after it, a hash at submit and now, and a verdict
    (unchanged; rewritten with a later kept job naming it; rewritten by no kept job = the CPU or a job not kept);
  - the compute targets ("v" and "p") of the jobs from 50 ms before the stuck job's submit to the stop: the first
    4 KiB, FNV-1a, zero words and words equal to the first, with ranges that hold a stuck-job argument marked;
  - the CLEAR_STATEs of those jobs with the flags now.
- **Limits:**
  - draws' shaders (PS/VS UAV writes) are not followed;
  - pointers two tables deep are only recorded;
  - a gfx dispatch's targets count, but its graphics shaders' writes do not.
- **Cost bounds:**
  - user data is followed only when it changed since the previous dispatch;
  - each table is read once per job;
  - the writer search is a binary search over the sorted argument addresses.
- **Checks:**
  - the script applies to u90's generated direct.cpp, every anchor once;
  - the block passes a stub compile (clang++ -std=c++20 -Wall -Wextra -Wshadow -Werror), normal and `-DBC5_LEAN`;
  - a stub run on synthetic words: a compute job names an argument buffer through a V# in a user-data table and
    writes next to it; a gfx job's indirect draw reads it; a COND_EXEC-covered pop and an unconditional push; the CPU
    then zeroes the instance count.
  - It reports:
    - the V# writer "IN FLIGHT then";
    - the later job naming it;
    - ZERO INSTANCES, REWRITTEN;
    - the range marked as holding a stuck-job argument;
    - both CLEAR_STATEs with the flag;
    - the history match for an IB1 at the in-place piece's end;
    - the record without a stuck job.
- **Kit:**
  - u91 = u90 + mkwa451b.py;
  - 128 words (u90's + `BC5_0451_ARGS_CENSUS=1`; PUSHPOP_PASS stays on);
  - XLIST=u91.
- **Plan:** two runs on two boots, for spread.

## u91: wa451 on the fourth title, two runs, 2026-12-09 (module 0011, nohole 4, XLIST=u91, MangoHud off)

- **Build:** priv451u91, normal 04650cbb and lean 3cbabf62, both rc 0. Before it, d/priv451u85..u88 were removed
  (2.7 GB, rebuildable; logged in cleanup.log), leaving 81 GB free.
- **Run 1** (boot 12:33:38, started 12:42:47): **240.9 s, 4,381 frames, the longest run of this title so far.**
  - It ended in a **host crash**, an access violation reading address 0x340 in the unit's SoftCp::execute.
    - The binary's vaddr is 0x74eb24, which is bc5LleAgc.cpp:3693: rn451's `buf[i]` header check, the first read of
      the buffer. buf (r14) was 0x340 and i (r8) was 0.
    - So execute() was entered with buf = 0x340. The probable caller is indirect_buffer(), whose only guard is
      `a == 0 || size == 0`; that is u78b's form (a half-written IB).
  - The gfx job then stood (wh451 at 2.69 s), the ring timed out, and the box rebooted (12:47:58).
  - No stop record was written. The helper list was restored by hand.
  - Screenshots: `~/bc5-data/priv/t4/124247/` (t30, t60, t120, t200).
- **Run 2** (boot 12:47:58, started 12:49:42): **a job timeout at 173.2 s, 3,051 frames.** The kernel logged
  gfx_0.0.0 timeout, signaled 17222, emitted 17225; the box rebooted at 12:53:37. The records reached the disk:
  sd451c/wa451 `sd451c-5762-293571.txt`, faults `wg451-20261209-125252-5762.txt` and `20261209-125256/`.
- **Run 2's stop:**
  - The form is u90's: CE flags, no waves (SQ_DEBUG 0), DB/CB clean.
  - The CE is idle: CE IB1/IB2 BUFSZ 0, CP_CE_COUNTER, CP_DE_CE_COUNT and CP_DE_DE_COUNT all 0, CE header
    0xc0008b00 (SWITCH_BUFFER).
  - CP_IB1 0x104b3c0100 with BUFSZ 0 is the **first dword** of in-place piece 29 of gfx job gp #11270.
    - The IB history has 16 jobs whose pieces start at that guest address; #11270 is the newest, and its slot is
      kept.
    - The piece's words equal the snapshot at submit.
  - ME header INDIRECT_BUFFER; PFP header 0xc0027904, the piece's first packet.
  - Its +4 is a **WAIT_REG_MEM (PFP) on 0x1004278c80 >= 0xbef; the label reads 0xbee** (pm451: NOT met).
    - bk451's history of that label: +1 per frame, the last change 0xbed -> 0xbee 8.76 s before the record.
    - cr451's writers: compute jobs on rings 6, 4 and 1 released 0xbee, 0xbed and 0xbec at +16 of the same
      buffer. No kept job releases 0xbef.
  - Meanwhile compute job #11271 (queue 8, ring 0) waits on 0x10042788e0 >= 0xbef, whose writer is the stuck gfx
    job.
  - BC5 holds guest queue 24 with 56 dwords pending (queue 16: 24). heads.txt has "reserved: queue 24 -> ring 2,
    carries a wait, not yet recorded".
  - sd451d's stuck draw (piece 29 +303) assumed the CP sat at the piece's end; the PFP is at +4. Its arguments
    were 8 1 0 0 at submit and at the stop.
- **wa451's argument census:**
  - Every gfx job's indirect arguments are named by that job's own dispatches, plus earlier jobs. In run 2's stuck
    job, 327 of the earlier writers were passed at the submit and 129 in flight (the previous gfx job).
  - 93 arguments changed after the submit, each with a kept writer; none changed by no kept job (no CPU writer
    seen).
  - At the stop the stuck job had 119 zero counts and 21 zero instances: GPU culling by its own dispatches.
- **Compute outputs:** 209 targets were sampled, 13 of them all zero. All were from gfx job #11261: the sample
  limit of 256 was spent there, so the other jobs' targets are not sampled.
- **CLEAR_STATE:**
  - Every gfx job has one pop at piece 0 +182 (copied), under a COND_EXEC on 0xfe0040060. wa451 did not read the
    flag: its guest range starts at 0x10'0000'0000 (my bug; the flag and any pointer below that are missed).
  - Pairs: 235 jobs in run 2 (first gp #2633 in run 1, 64 printed from there). Four pushes and four pops each,
    unconditional, in piece 61 (or 54), **run in place** now that PUSHPOP_PASS makes such pieces eligible.
  - pp451 totals for run 2: 3,054 gfx jobs, push 590, pop 3,643, clear 74, depth -3,053, passed 4,233.
- **Reading:**
  - What is plainly not arriving is the 0xbef release on 0x1004278c80: the next instance of the compute buffer that
    released 0xbec-0xbee. Its job had not reached the GPU, and BC5 holds acb words of queue 24 (56 dwords pending,
    a placement reserved and not recorded).
  - The stop's form fits F956 (held waits), not the arguments, the CE or the pops. TODO(verify) that queue 24's
    pending acb is the 0xbef writer.
- **Records (box, exp0451):** `u91a.log.zst`, `u91b.log.zst`, `run-u91a.out`, `run-u91b.out`.

## u92: history of the held acb, run 2 re-read, kit (2026-12-09, offline; not built)

- **Why BC5 holds an acb behind its wait (history, standing rule):**
  - *The cross-queue deferral* (bc5-ring, "run 46", exp 0024's per-entry rule; `acb_ready`): a compute IB whose
    cross-queue wait is not yet met stays in its guest queue for up to 10 s while the other queues are served. It
    stood in for the console's blocking compute queue when every acb ran on one ring.
  - *pl439's placement* (exp 0439, F918 (1)): an acb that carries a memory wait goes to a ring with no other
    queue's job, and no acb goes behind another queue's waiter. A ring head in WAIT_REG_MEM blocks every later job
    on that ring, whichever queue it came from (F905), so a writer queued behind another queue's waiter is a stall
    until the timeout and a reset (F918 (1) and (4), exp 0427). When no ring qualifies the placement holds.
  - *The bound* (F944, pl448g): the unbounded hold and the queue-hold form stopped every guest compute queue,
    because bc5-ring is one thread. Since bake 0448f the hold ends after 2 s (`BC5_0448_PL_NOSHARE=1` keeps it
    unbounded; `BC5_0448_PL_QUEUE=1` the queue form).
  - Related: F942 (an unmap with a waiting job in flight holds every later submit; fixed by REPLACEs with PRT
    pages), F946 and F951 (the second title's slot handshake, fixed by the submit gate), F952 (a CS held by the
    userptr notifier; the gate page made a memfd import).
  - With ten pinned rings, a faithful form is one host ring per busy guest queue, kept for the run: the queue's
    later jobs wait behind its own waiter, as on the console. The hazard the holds guard against comes back only
    when two guest queues share one host ring.
- **Run 2's stop re-read (records of u91b; no new run):**
  - **No hold fired.** pd451: every queue "held for a cross-queue wait (not), by placement (not)". rr439: "holds
    so far 0". wd438: no acb wait decisions.
  - "reserved: queue 24 -> ring 2 ... not yet recorded" is acb #11273 (14,899 dwords). It was placed, and then
    refused with rc -1 after BC5's 2-s completion bound had timed out gfx seq 3053 and c0 seq 1552.
    - The -1 is BC5's own `wedged_` flag, set in `Device::finish` (direct.cpp), not a kernel answer.
  - **What bc5-ring did instead:** after #11271 (queue 16, 284.88 s), bc5-ring submitted nothing for about 2.5 s.
    - The doorbells of queues 0, 8, 16 and 24 had moved by then (24, 24, 24 and 56 dwords pending, the next acb
      of each).
    - vu451 has no submit and no VA op from bc5-ring in that window.
    - The journal (`gc/direct.log` of the run) has only the anon walk's `map ro <range> ... FAILED` lines there:
      802 failed read-only userptr attempts between #11271 and the refusal, against 1,165 in the whole run.
    - Across every run directory of December on the box (649), 20,896 `map ro` attempts failed and **none
      succeeded**. direct.cpp says of that path: read-only userptr BOs are "NOT USABLE YET".
    - The walk remembers a failed piece only by its exact bounds, so a resident run that grows is tried again.
  - The gfx job's PFP waits on 0x1004278c80 >= 0xbef. pm451 lists eight more labels of the same table
    (0x1004278880 to 0x1004278fc0), all at 0xbee and all NOT met. This frame's compute jobs, which write them, had
    not been submitted.
  - Reading: the frame's compute work stood behind bc5-ring's anon walk, and BC5's 2-s bound ended the run. That
    is F956's form, but not a hold.
  - TODO(verify): whether the 2.5 s is the read-only attempts themselves or the walk's other work (mincore and
    pagemap over the VMAs); up451 times both.
  - Also open: whether each failed attempt leaves a GEM handle behind (the ioctl's handle is not closed when
    libdrm's import fails).
- **u92 kit** (scripts in this directory; stub compiles with clang++ -Werror, normal and lean, on the laptop):
  - Backend: `mkwa451c.py` replaces mkwa451b.py.
    - The COND_EXEC flag reads take any mapped address (faddr), so the flag at 0xfe0040060 is read.
    - The compute-target sample cap is 32 ranges per job.
  - Backend: `mksd451e.py` after it.
    - sd451d's point in the CP's piece is CP_IB1_OFFSET when it was read and CP_IB1 starts at the piece; otherwise
      BUFSZ's point as before.
    - The packet at the point is printed, to hold against CP_PFP_HEADER_DUMP.
    - The stuck draw is the last draw before that point in any piece.
    - TODO(verify) on the box: what CP_IB1_OFFSET counts.
  - Unit: `mkib451h.py`, exp 0454's ib454 and ib454b ported (exp 0454 commits 79071385 and 6a9149ad), with the
    coordinator's fail-closed mapping test (`ib451_gpu_mapped`).
    - No IB target below 0x10000 is followed.
    - A copied link that differs from the guest's and is not mapped falls back to the guest's packet (same kind,
      mapped target), else it is not followed.
  - Unit: `mkup451h.py`, **the fix `BC5_0451_RO_USERPTR_SKIP=1`** (lean too, off in code).
    - The walk makes no read-only userptr attempt; the piece counts as failed at once.
    - The GPU's mappings are the same, since no attempt ever succeeded.
    - Its catcher (normal) prints any walk of 100 ms or more, with its read-only attempts and their time.
  - Unit: `mkqh451h.py`, **the catcher `BC5_0451_QUEUE_HOLDS=1`** (normal only, off in code), every 10 s and at
    the stop:
    - each guest queue's w, r, pending dwords, last doorbell move, both holds, and its reserved ring;
    - each pending acb's first top-level wait (address, function, reference, mask, value now) and releases
      (address, value);
    - each queue's jobs in flight, the same way;
    - every thread in a named wait (bc5-ring's submit_now among them);
    - the anon walk in progress.
  - **Not written: the queue-to-own-ring fix of the order's point 3.** Run 2 shows no hold to remove. If qh451
    shows a placement or deferral hold in front of the 0xbef writer, that fix is the next kit.
  - Kit files: u91's lists with mkwa451b.py replaced by `mkwa451c.py mksd451e.py`, the three unit scripts after
    mksd451u.py, and the words `BC5_0451_QUEUE_HOLDS=1 BC5_0451_RO_USERPTR_SKIP=1` (130 words).
  - The unit and direct.cpp were regenerated on the laptop from bake 0453's unit, u91's scripts and exp 0452's
    unit insert; the anchor lines matched the box's u91 build.

## u92 (2026-12-09 13:29:50, boot 13:15:07): one run, stopped at about 92 s with a GPU kernel line

- **Build:** priv451u92 (normal 24058aa5, lean 9e7523d8; 0 errors). Words: `u92.words` (130 words: PUSHPOP_PASS,
  TAIL_FOLLOW, RO_USERPTR_SKIP, the ib454 port, the catchers), MangoHud off. Screenshots every 30 s
  (t4run451.sh now takes them at 30, 60, ..., 600 s; the old list is kept in t4run451.sh.before-u92). priv451u89 and
  priv451u90 were deleted for room (692 MB each, logged in cleanup.log).
- **Result:** 1613 flips, about 20 flips/s in the last seconds, exit 65. At 13:31:29 the kernel logged:
  - gfx_0.0.0 timeout (signaled 11583, emitted 11585), then a successful reset;
  - a gfxhub page fault with vmid 0 (the kernel's own, during the reset);
  - comp_1.1.1 timeout (41/42), then a successful reset;
  - "device wedged, but no recovery needed".

  gpu-watch rebooted the box (up 13:32:06). The log is in `u92.log.zst`. The helper list was restored and the lock
  released.
- **up451:** no walk took 100 ms or more before the stop, so the walks were short all run. At the stop one anon walk
  (thread 16686) had stood 4162 ms in sync_mappings with 0 read-only attempts, and submit_now (thread 16788) had
  waited behind it for 4197 ms. That walk is as old as the in-flight acb job #1957 (ring 4, kseq 41, age 4163 ms), so
  it most likely waits on that job. It is a result of the hang, not its cause, unlike run 2's 2.5-s gap.
- **qh451 at the stop:**
  - No queue was held (cross-queue and placement: "not").
  - Queues 0, 8 and 48 had acbs pending. Their first waits are WAIT_REG_MEM fn 5 (>=) ref 0x651 on 0x1004278xa0
    labels whose value is already 0x651, so these waits are met.
  - Six gfx dcbs (kseq 1609 to 1614, 337 dwords each) had been in flight for 4.2 to 4.5 s.
- **lw451:** the timed-out job's predecessor on ring 4 (seq 40) is a root piece of 1653 dwords. The guest rewrote
  1556 of them 2117 ms after BC5 read it.
- **Next:** a real GPU hang (gfx), not a host stall. The 2-s bound word is not the lead for this stop. Read the gfx
  dcb at kseq 1609 and the rewritten ring-4 piece next.

## u93 and u94 (2026-12-09)

- **u93** (13:42:57, priv451u93 = u92 + nw451): stopped at about 126 s (2229 flips). The kernel logged a gfx timeout
  at 13:45:16; the second reset failed and the box went down.
  - The 0454 agent's trace (u93.log.zst, faults/wj451-20261209-134508-*-stacks.txt) shows what came first. bc5-cq0
    took SIGSEGV in SoftCp::execute, 4 or more nested indirect_buffer calls deep, reading 0x104ae000 (u92: 0xc0036300
    at about 77 s).
  - The crash handler's DbgExit then blocked in glibc's flush-all on the FILE lock that kr451 held inside fgets.
    Every FILE user blocked after it, including bc5-ring in anon_vmas_read: that is the 4-s "walk" of u92 and u93.
    Submits stopped, and the gfx jobs timed out.
  - ip451's "changed before the fence" means "before BC5's finish". Job #1636 of u92: kernel fence at 64.9 ms, finish
    at 149.8 ms. So the in-place rewrites are not shown to be early.
  - The kernel's vmid-0 fault at 0xfe0011000 comes after the reset. The IB2 base 0x800100015000 is a constant in
    every dump.
- **u94** (13:59:02, priv451u94 = u93 + vb451 + kd451 + vn451, `u94.words` with BC5_0451_IB_VALIDATE=1): ran to about
  482 s of emulator time (6919 flips, about 19/s).
  - vb451 refused 1 link: a guest packet that changed between the switch's read and indirect_buffer's read. There
    was no soft-CP crash.
  - At 482.5 s compute ring 3 and gfx hung. nw451 held off BC5's wedge: the jobs came back 8 s later with ETIME from
    the kernel's resets.
  - vn451: the newest 16 of 101 in-place REWINDs were valid, and no CHAIN to 0 was found.
  - The box went down after the resets.

## c9 (2026-12-09 14:26-14:35): c8's first-title stop, two run-time fallbacks

- **The stop:** c8 (u94's lean binary + 50 fix words) on the first title presented about 60 frames, then nothing
  until the 200-s kill (exit 0, no GPU line). The last lines: xq451 "1 owed markers not seen in 2 s, dropped
  (buffer 1, label 0x1, a request open 0)", fb451 "buffer 1's done-time clear waits 500 ms or more and no gfx job
  is seen held at its label". Buffer 1's flip label stayed set.
- **Bisect (exp 0454):** `CLEAR_AT_FLIP=0` alone makes the first title present again (60 s, 1,574 frames).
- **In u94 (the fourth title), before its stall:** 0 owed markers dropped (4 late clears by the ordinary path) and
  fb451's 500-ms line once, after the GPU hang. So neither state below came on the fourth title's path.
- **mkfc451h.py** (unit, after mkvb451h.py), two words, both off in code, lean yes:
  - fo451o, `BC5_0451_OWED_TAKE=1`: an owed marker on a set label that xq451 had already taken since the last clear
    is cleared after 100 ms as the owed flip's clear (it was dropped after 2 s with the label left set);
  - fd451, `BC5_0451_DONE_BOUND=1`: cf451's done-time clear waits at most 500 ms when no gfx job is held at the
    label (fb451's answer is not 1), then clears as copy-done would.
- **Build:** `d/priv451c9` = u94 + mkfc451h.py (c9.be = u94.be, c9.args = u94.args + mkfc451h.py), normal
  `1caad399`, lean `66bfa8ca`, both rc 0. Test runs by exp 0454.
- **Half-rate pacing (open, exp 0452's presenter):** with c8's words the frame logs step exactly 2 vblanks per
  frame (first title 1,562 of 1,574 frames; third title 1,585 x2, 394 x3, about 840 x6-7). The log's `late`
  column is set only for a missed explicit target, so 0 there proves nothing. `COPY_OFF_GFX=1` forces the four
  `KYTY_BC5_WL_*` words on (mkxg451w), so they cannot be A/B'd one by one; the A/B is `COPY_OFF_GFX=0` with
  `CLEAR_AT_FLIP` 0 or 1. Candidates in the presenter: the commit on the flipping thread waits on the previous
  commit's fifo barrier and plans max(first reachable, last target + 1); the latch rule completes flip N at the
  release of N-1's buffer.

## c10 (2026-12-09 14:43-14:50): flip completion at the SDMA copy

- **c9 on the fourth title** (exp 0454, lean, `COPY_OFF_GFX=0` + `CLEAR_AT_FLIP=0`): GPU hang at about 80 s (compute
  rings, then gfx timeouts). The old presenting path is out for the fourth title, so the direct display's half rate
  is the blocker.
- **mkfc451w.py** (`src/bc5/wl_present.hpp`, after mkxg451w.py), word `BC5_0451_COPY_DONE_FLIP=1` (fc451c), off in
  code, lean yes: a direct-display flip whose guest buffer option C's SDMA copy has copied completes to the title at
  once, in commit order, before the commit's window wait. Before, under the latch rule, it completed at the
  compositor's release of flip N-1's buffer, about one vblank after N was shown. Way-A flips keep the latch rule.
  If the commit then fails, the flip is reported as committed, because it has already completed.
- **Not done:** (b), committing without waiting for the presenter's window. That code is in exp 0452's prebuilt
  presenter archive, not in this tree.
- **Build:** `d/priv451c10` = c9 + mkfc451w.py; normal `5ddf1667`, lean `a8ae07b2`, both rc 0. Title-1 test by
  exp 0454 (pass: 1 vblank per frame).
- **Cleanup:** `d/priv451u93` deleted (698 MB, obsolete; 79 GB free before the build).

## c11 (2026-12-09 14:51-15:03): the presenter commits at once

- **c10 on the first title** (exp 0454, za-SW1-145313, 60 s lean): still 2 vblanks per frame (1,558 of 1,574), so the
  flip completion point is not the cause. c9d, the same words without COPY_DONE_FLIP, presented to the end, so
  `DONE_BOUND` fixes the first title's stall.
- **mkcm451w.py** (exp 0452's `backend/src/display/wl_presenter.cpp`), word `BC5_0451_COMMIT_NOW=1` (cm451), off
  in code: the commit is not slept to its planned window; the fifo-v1 barrier stays. The archive is built with exp
  0452's `build_wl452.sh` from a copy of the emu6 kit (`wls451c11`, out `wlo451c11`, md5 `a62501c6`, 0 warnings).
- **Mistake:** the script was first named mkcn451p.py, which overwrote an older script of that name (pthread.cpp,
  cn451) locally and on the box. The first c11 build stopped at its anchor. The old script was restored from git
  in both places, and the new one renamed.
- **Build:** `d/priv451c11` = c10 + that archive; normal `ed3d7798`, lean `a879355a`, rc 0.
- **Next suspect if still 2 steps:** VideoOut's emulated vblank (`IsFlipDueLocked`, `vblank_status.count`) against
  the compositor's clock.
- **c11 results (exp 0454):** first title 58.57 fps, 1 vblank per frame for 3,128 of 3,151 frames; 58.71 without
  `COPY_DONE_FLIP`, so `COMMIT_NOW` alone fixes the pacing and `COPY_DONE_FLIP` is not needed. Fourth title lean
  300 s clean on c10. Third title lean 20.25 fps (today's class 27.4-29.7).
- **Third title's frame log (wl-t3-C11a1):** the steps run in frame pairs per 6 vblanks: (1,5), (2,4), (5,1)
  and (6,1) are among the most common step pairs. Suspect: `CLEAR_AT_FLIP=2`'s clear at flip completion, which
  holds the title every second frame. fb451 does not act ("cannot see the CP"). A/B: `CLEAR_AT_FLIP=0` with
  `COPY_OFF_GFX=1`: with WAITCOPY its clear after WaitFlipCopied comes at the SDMA copy's end.

## c11 with CLEAR_AT_FLIP=0 (exp 0454 runs, 2026-12-09 afternoon) and the plan for the third title's rate

- **Third title** (c11, `CLEAR_AT_FLIP=0`, `COPY_OFF_GFX=1`): 25.92 fps, up from 20.25 at `=2`. The old gfx copy
  path on c11 gives 22.66 fps (25.6 on MangoHud), so the direct display is not the cost. The frame pairs are fewer
  but not gone.
- **Fourth title, same words:** exit 65 at about 95 s, no GPU line. The trap is W1, the title's watchdog (as in
  s4, u29a/u29i and the ~85-s load deaths of u71a-u73d and u78b): no progress for seconds at the load 80-95 s after
  the first frame. Before it, xq451 dropped 2 owed markers with the label already 0 (cleared at the copy's end).
  With `=2` the fourth title ran 300 s clean. Swap candidate: c11 with `CLEAR_AT_FLIP=2`.
- **The only difference between =0 and =2 in code** is bc5-flipdone: `=0` waits WaitFlipCopied (met at the copy's
  end, m_wl_held), `=2` waits WaitFlipCompleted. One serial thread posts, waits and clears, so under `=2` each post
  waits behind the previous flip's completion: lock-step posting, which fits the third title's pairs.
- **Plan (after the swap):**
  - Keep the label clear at completion (faithful), and take the waits off the posting thread: post every queued
    flip at once and clear in order on a second thread (new word).
  - First check, no code: the third title at `=2` with and without `COPY_DONE_FLIP`.
  - Catcher run for the fourth title at `=0`: normal build, label count and journal, frame log; shows whether the
    frames stop before W1.
- **fp451 written, not built** (`mkfp451h.py`, unit, after mkfc451h.py; word `BC5_0451_FLIP_POST_AHEAD=1`, off
  in code, lean yes): bc5-flipdone keeps the post; the wait and the clear (the same code, moved unchanged into one
  lambda) run on bc5-flipclr, fed in post order. Dry-applied on c11's unit (u94 + mkfc451h.py); the changed region
  passes a stub `-fsyntax-only` with clang (VS). The box build waits for the top's word (acceptance runs on the box).
- **c12 built** (the top's go, 15:29-15:41, during the second title's load): `d/priv451c12` = c11 + mkfp451h.py;
  normal `7e3dd3a9`, lean `6c04438d`, rc 0. Test by exp 0454: c11's words + `BC5_0451_FLIP_POST_AHEAD=1`.
- **c12 on the third title** (exp 0454, lean, 180 s, clean): 35.00 fps (c11: 20.25). The presenter counts 3,600
  presented, 0 discarded, against 3,601 copied. The frame log has 5,982 rows with the vblank index strictly
  rising, no discards, and 34.2 fps over 30-170 s; 4,088 of 5,938 steps are 1 vblank, so the title does not cap
  itself at 30. A buffer cannot be in two flips at once: with `=2` its label clears only at its flip's completion,
  in post order. Still open: the title's own flip count (vo439, a normal run) and a screenshot check.

## The shared swap to c12 and the catcher kit c12k (2026-12-09 16:13)

- The top swapped the shared builds to c12 (normal `7e3dd3a9`, lean `6c04438d`); bc5-run.env carries the fix words.
  The planned 1,200-s run of the fourth title on the shared lean was not started: the top stopped it first,
  because the maintainer is playing that title himself. Nothing of exp 0451 ran; BOX-LOCK was not taken.
- **Catcher kit c12k, ready, not built:** `c12k.be` = c12's backend list + mkib451d.py (the same list as u95.be),
  `c12k.args` = c12.args. mkib451d.py dry-applies on c12's patched backend direct.cpp (1 replacement). It is a
  catcher in the normal build only, riding on co451's word; build on the top's word.

## ds451: the direct display's size under gamescope (offline, 2026-12-09 evening; not built)

- **Report:** the maintainer's title-4 run from the shared lean shortcut runs inside `gamescope -f` with no -w/-h
  (nested size 1280x720 by gamescope's default) and showed "720p" / "640x480". Every acceptance run of the direct
  display went to Plasma's socket, never to gamescope's.
- **Presenter sizing (exp 0452):** a desync subsurface of SDL's window. The viewport destination is SDL's window
  pixel size, read once at the first direct flip (ensure_locked: dest_width/height). The presenter does not ask
  for fullscreen itself (only its own-toplevel mode does) and reads no wl_output mode. The title's buffer
  (1920x1080 option C copy) is scaled to that destination.
- **mkds451p.py** (presenter archive: `WlPresenter::set_destination`, applied at the next commit by apply_size)
  and **mkds451w.py** (`wl_present.hpp`, word `BC5_0451_DEST_FOLLOW=1`, off in code, lean yes: each commit reads
  SDL's window pixel size and passes a changed size on). Dry-applied on exp 0452's branch copies (wt-dd), stub
  compiled with clang; the anchors must be re-checked on the box's emu6 kit copy before the build.
- **Not fixable in the presenter:** gamescope's nested size caps what a client gets. Without -w/-h the window is
  1280x720, and gamescope scales that up to the 1080p output. Native 1080p needs `-w 1920 -h 1080` in the
  maintainer's shortcut, which needs his word.
- **DEST_FOLLOW=2 added** (same two scripts): the subsurface takes the buffer's own size (`set_destination(0, 0)`
  falls back to the buffer size in apply_size, so no viewport scaling). This is how the old Vulkan path reached
  gamescope: a 1920x1080 image that gamescope scaled to its output (the maintainer saw full 1080p there). Unknown:
  whether gamescope shows a subsurface larger than its 1280x720 parent whole or crops it. One run under his line
  answers it. A wl_output rule was not written: under gamescope the client's wl_output is gamescope's own, and its
  mode is unverified. Re-applied and stub-compiled.
- **c13 kit ready, not built:** the ds451 anchors were checked on the box (the cm451 presenter copy and c12's
  wl_present.hpp); `c13build.sh` rebuilds the archive with mkds451p.py and builds c13 = c12 + that archive +
  mkds451w.py. Own build dirs u91, u92, c9, c10 deleted (about 2.8 GB, cleanup.log).
- **Gamescope (the shortcut's session; c12 swapped out after a 2-s session end and a box freeze):** the presenter
  falls back to the Vulkan path when a global is missing. In that fallback, `COPY_OFF_GFX=1` with
  `CLEAR_AT_FLIP=2` is u66a's flip cycle, which would need a rule (done-time only while the direct presenter is
  usable). A/B for the freeze: the old path under gamescope.

## c13 built (2026-12-09 16:57-17:04, the top's go)

- **Why:** under the maintainer's shortcut (gamescope 3.17.0, --expose-wayland) the log said "presenter not created
  (Subsurface needs wl_subcompositor): the Vulkan presenter stays". So COPY_OFF_GFX=1 + CLEAR_AT_FLIP=2 ran without
  the direct display.
- **mkdu451.py** (parts w/v/h; wrappers mkdu451w/v/h.py):
  - ot451, `BC5_0451_OWN_TOPLEVEL=1`: a refused subsurface makes the presenter again as its own fullscreen
    toplevel, with a line in lean too;
  - du451, `BC5_0451_DIRECT_GATE=1`: the done-time clear only while the presenter is up (created and not dropped),
    else copy-done as on the old path, with a line at each change, in lean too.
- **Build:** archive `wlo451c13` (ds451p, md5 `8076cacb`); `d/priv451c13` = c12 + mkds451w + mkdu451 w/v/h;
  normal `4e8e577f`, lean `e1fe5c88`, rc 0.
- **Open:** which toplevel gamescope shows (ours or SDL's).
- **Disk:** the 13-GB package cache was dropped (cleanup.log) with no emulator or mount running. df stayed at
  70 GB free (not explained).

## c14 built (2026-12-09 17:10-17:22, the top's go; title 4 ran in the session meanwhile)

- **c13 under the shortcut's gamescope (exp 0454, title 1):** the own toplevel was up, du451 in done-time mode,
  3,600 presented (all zero-copy), 49.65 fps. Two defects: the "presenter up" line named the subsurface and
  gamescope's 1280x720 configure, and gamescope aborted (exit 134) after the emulator's SIGTERM.
- **mktl451.py** (wrappers mktn451p/w.py):
  - tl451s (archive, under `BC5_0451_OWN_TOPLEVEL=1`): the own toplevel always takes the buffer's own size;
  - the log line names the mode;
  - tl451x, `BC5_0451_WL_EXIT=1` (lean too): at exit the surface is unmapped (attach NULL + commit), the
    compositor gets 200 ms, and the presenter is released without its destructor.
- **Build:** archive `wlo451c14` (md5 `24718f2c`); `d/priv451c14` = c13 + mktn451w.py; normal `8dff9ebd`, lean
  `e231b1da`, rc 0.
- **c14, the fourth title in the shortcut's gamescope session** (exp 0454, lean, OWN_TOPLEVEL/DIRECT_GATE/
  DEST_FOLLOW=2/WL_EXIT, route keys): own toplevel up, 30 fps (step 2), frames stopped at about 196 s, W1 watchdog
  exit 65 at about 233 s. The lean log has no timeout, wedge or GPU line. xq451's two owed-marker drops are
  mid-run, not at the stall. The next step is the normal build on the same words, for the stall dumps.
- **Read of c14t4long:**
  - The xq451 drops fall about 30-40 s into the run (156 of 187 rq451 seconds after them), not at the stall.
  - The presenter is clean: 3,600 copied = presented, 0 discarded, 0 pool waits, all zero-copy.
  - With COPY_DONE_FLIP a copied flip completes at its commit, and fd451 (DONE_BOUND, with "cannot see the CP")
    would break a done-time hold in 500 ms. So the label clear is not the stop.
  - The lean log decides nothing. Normal c14 run asked for: STALL_CATCH, LABEL_WRITES, LABEL_COUNT,
    KYTY_BC5_WL_COPY_LOG and the frame log.
- **c14t4norm** (exp 0454, normal c14, the same words as the lean c14 run plus the catchers; 400-s stop; box time
  18:25:09): the run went **past** lean's ~196-s stop and presented to the 400-s stop (vo439: flip calls 9,006,
  completed 9,006; frame log 8,822 rows). After SIGTERM the 15-s exit drain did not end (eb451, exit 75). gfx_0.0.0
  timed out (signaled 294346, emitted 294349, thread bc5-pl-exit), the reset succeeded, the second timeout's reset
  failed, and gpu-watch rebooted. The status file's "no new frame row for 8 s" lines repeat every ~11 s with 210 rows
  between them: the frame log is written in blocks, so they are not stalls.
  - **The exit (question 1):** this is the F950 exit class, not u94's 482-s class (that one hung a compute ring and
    gfx mid-run, with no signal). nw451's "dcb job #49186 passed BC5's bound at 399.421 s" comes after the
    signal line. Frames were normal up to 397.4 s. No dump covers the exit heads: the fault dir
    `stall-20261209-182552-155864` is sw451's dump at 43 s (job #1084, gfx dcb, an equal-wait `== 0x1484` on
    0x1055c00200 with the counter already at 0x1584, "PASSED"; the frames stopped for 4.5 s, then went on). The kind
    is closest to HANDOFF's (b); (a) and (b) cannot be told apart without an exit dump. The vmid-0 CPG fault at
    0xfe0011000 after the reset is the usual post-reset line.
  - **190-215 s (question 2):** the label journal shows nothing open. lz451 faults #13-#17 (193, 195, 206 s) are all
    "set 50 ms with no request" with sets = clears and owed 0. xq451 dropped nothing after 40 s, fb451 broke 0, and
    there is no stall dump. The fps dipped to 21-26 with gaps up to 146 ms: a load. Why lean died at W1 here and
    normal did not is unproven: probably the timing of the streaming backlog below (lean has no af451 to compare).
  - **The missing geometry (question 3): no sign of dropped draws.**
    - vb451 refused 0 links (u94: 1).
    - tl451 at 32,768 jobs: refused U 0, not GPU-mapped 0; 2,176 "Z zero" stops.
    - up451: 0 userptr attempts, 77 skipped.
    - rs454: 524,288 of 13.4 M replayed packets differ from the guest's memory now.
  - **The lead is starved streaming.** af451's AMM numbers (average / longest):

    | Emulator time | Queue wait | Buffer run |
    |---|---|---|
    | 35 s | 0.2 ms / 5 ms | |
    | 171 s | 0.62 s / 12.5 s | |
    | from 265 s | | longest 38.2 s |
    | 397 s | 1.5 s / 19.5 s | |

    The three AMM commands took 3.2 s in all, against about 217 s of buffer run time (693 buffers × 313 ms). So the
    time is in the buffers' address waits. There were 103 PRT zero-page maps. The screenshots with missing geometry
    (288-383 s) fall in the worst backlog.
  - **Next (catcher, no fix):** sa451's per-buffer address-wait log for every wait over 100 ms, not only at a stall:
    address, ref and value, how long, and the last writer (a GPU label of which job and ring, an APR read
    completion, or a CPU write). A GPU label held late behind our queue or replay would be our bug; an APR read would
    be file speed. No c15.

## c14k (2026-12-09 18:43): the AMM wait catcher and the exit head dump (normal only)

- **mkaw451a.py** (libAmpr, after mksa451.py), aw451, `BC5_0451_AMM_WAITLOG=1` (normal only, off in code):
  - Every APR/AMM buffer wait of 100 ms or more is logged when it is met: a WaitOnAddress or a counter wait. The line
    names the buffer, the command, the address or counter, the reference and compare, how long it took, and the
    buffer's AMM-command and read counts. The first 3,000 such waits get a line each.
  - The line also names the last writer:
    - for a counter, the last APR counter write: the buffer, how long before the pass, and that buffer's reads
      (count, MiB, wall time, longest read, the last file/offset/size);
    - for an address, an APR address write made during the wait;
    - otherwise, the GPU jobs in flight that write the address, from the unit (asked at +100 ms and again at the
      pass, with how long ago each was submitted);
    - otherwise, "none seen" (a CPU write, or a job not yet submitted).
  - Every package read (ReadHostFileToGuest and ReadHostFileToHost) is timed.
  - A summary every 10 s gives the waits ended (total, longest, how many in buffers with AMM commands), split by
    writer kind, and the reads: count, MiB, average and longest time, and how many took 20 ms or more.
  - **Cache or package:** bc5-mount's own counters tell disk-cache bytes from decoded bytes (`BC5_MOUNT_STATS=10`
    on the mount, in its log). The emulator does not measure this.
- **mkaw451h.py** (unit):
  - `bc5_aw451_gpu_writers()`: the jobs not marked done in pl439's record that write an address, in their IB or a
    chained piece.
  - ed451, `BC5_0451_EXIT_DUMP=1` (normal only, off in code; it runs on sw451's thread, so it needs
    `BC5_0451_STALL_CATCH=1`). 3 s after the exit gate, once, it logs:
    - per ring, the oldest job not marked done;
    - the wait that job stands at, with the CPU view of the label;
    - the queued APR/AMM buffers and the GPU jobs that write that label.

    Then pl439_heads goes to `faults/exit-<time>-<pid>/heads.txt`. That is before the kernel's 10-s timeout and
    eb451's 15-s exit.
- **Build:** `d/priv451c14k` = c14 + the two scripts (`c14k.args`, `c14k.be` = `c14.be`), with the c14 presenter
  archive `wlo451c14`.
- **Built 18:5x:** normal `eec4cf57`, lean `d82a9f36`, both rc 0, 0 errors. The aw451/ed451 strings are in normal
  (11) and not in lean (0). The lean build does not take the words.
- **The run's words:** c14t4norm's words plus `BC5_0451_AMM_WAITLOG=1` and `BC5_0451_EXIT_DUMP=1`
  (`BC5_0451_STALL_CATCH=1` stays), and `BC5_MOUNT_STATS=10` on the mount.
- **c14t4k** (exp 0454, c14k normal, c14t4norm's words + `BC5_0451_AMM_WAITLOG=1` + `BC5_0451_EXIT_DUMP=1`,
  `BC5_MOUNT_STATS=10`; 18:51:42):
  - **The end.** A GPU line at el 383 s, mid-run, so the exit was never reached and ed451 did not fire.
    - Seven compute rings timed out at once (comp_1.0.1, 1.1.0, 1.1.1, 1.2.0, 1.2.1, 1.3.0, 1.3.1; thread bc5-ring).
      Every reset succeeded.
    - comp_1.1.1 timed out again at 18:58:15, and the game ended with exit 86 (record `faults/20261209-185813`).
    - sw451's dumps before it: gfx dcbs #9583 and #9589 at an equal-wait on 0x1055c00200 whose counter was already
      past its reference ("PASSED"), as job #1084 in c14t4norm.
  - **aw451: 152 waits of 100 ms or more.**
    - No GPU-label waits and no APR address-write waits.
    - Almost all are counter waits (compare 1) at command 0 of an AMM buffer. Each ended 0.0-0.1 ms after an APR
      counter write by a counter-only buffer (the same address family each time, 0 reads).
    - 6 were "none seen". Example: counter 21 waited 10.5 s, and its last APR write was 37.6 s before the wait.
    - The longest waits: 20.8 s (308 s), 13.2 s, 12.7 s (170 s), 12.1 s and 10.5 s.
    - Wait time per 10 s grew from 5 s (at 60 s) to 15-34 s (220-372 s).
  - **Package reads.**
    - Average latency: 1.4 ms (35 s), 6-8 ms (80-150 s), 11-35 ms (170-382 s).
    - Up to 682 reads per 10 s took 20 ms or more.
  - **bc5-mount.**
    - The first 50 s were served from the disk cache: 3.8 GiB, against 32 MiB decoded.
    - From 80 s on it decoded 20-35 MiB/s from the package, 10.1 GiB by 380 s.
    - The cache read 46 GiB from disk to serve 11.8 GiB.
  - **The AMM queue grew as in c14t4norm.**

    | Run | Queue wait (avg / max) |
    |---|---|
    | c14t4k, 183 s | 0.69 s / 16.9 s |
    | c14t4k, 342 s | 1.30 s / 20.8 s |
    | c14t4norm, 171 s | 0.62 s / 12.5 s |
    | c14t4norm, 397 s | 1.5 s / 19.5 s |

  - **2 flips/s from 80 to 290 s.**
    - The frame log steps exactly 500 ms: fd451 broke a done-time clear at 500 ms at least 256 times (c14t4norm:
      3).
    - gamescope ran at 640x480 in this run, because the EDID was unread.
    - The words differ from c14t4norm only by the two catchers.
  - **Reading.** The AMM streaming is chained on APR counters that counter-only buffers write late. GPU labels play
    no part. Package decode speed feeds it from 80 s.

## c15 (2026-12-09 19:05): c14k + AMM queue per priority, pool of 4, writer catcher

The box was back at boot 18:59:38: nohole 4, kcq 11, no GPU line. `/var/home` had 65 GB free, because the
fourth title's package cache grew to 33 GB. The top decided to build at this level, keeping the cache warm. The
old build dirs `d/priv451c13` and `d/priv451u94` were removed; both can be rebuilt.

**Point 4: the fault record `faults/20261209-185813` and sw451's dumps of c14t4k.**
- **The "PASSED" equal-wait is not a held wait.** sw451 found gfx dcbs #9583 and #9589 at `== ref` on
  0x1055c00200, with the counter already 0x5a past the reference (in c14t4norm: #1084). sw451's walker reads the
  first wait in the IB from the CPU's view. The CP had passed that wait when the values were equal, and the counter
  went on, frame by frame. That is wi451's "not the standing wait", so the hang has to be found elsewhere.
- **What the 7-ring hang is.** It is not a wait the GPU went past.
  - At the fault, every compute ring's head (acbs of queues 0, 8, 16, 24, 32, 40 and 48) stands at a `>= 0xdd1`
    wait (fn 5) on its queue's frame label (0x1004278xxx), which still reads 0xdd0: one short.
  - For three of these labels the writers are gfx dcbs #13271 and #13278. Both sit behind the gfx ring's head
    #13160, and that head stands at no wait (walk 0).
  - For the other four, no job in flight writes the label: their writers are not yet submitted, and would come
    after the same gfx frame.
  - So the gfx dcb #13160 does not finish, and the compute rings starve behind its frame. This is u94's 482-s
    class.
- **The fix is not ordering, and not `>=`.** The next step is the gfx head's own position at the stall: gp451's
  CP state, and this boot's devcoredump. This build adds no word for it.

**Point 2: why fd451 fired 256 times.**
- COPY_DONE_FLIP was on, so a copied flip completes inside commit(). The flips that waited 500 ms must be way-A
  flips: c_prepare waits 20 ms for a free pool BO and, when none frees, attaches the guest buffer. That buffer is
  then held until gamescope releases it.
- At 640x480 (EDID unread), gamescope scales and composites our 3840x2160 buffer on the GPU. Our long gfx jobs (4-8 s
  in flight) hold that GPU, so gamescope releases late.
- So the mode matters through compositing. It does not change our completion path. This is the reading; wp451's
  catcher counts the way-A flips.
- The fix asked for ("complete at copy-done") is already in place as fc451c. A way-A flip has no copy to complete
  at.

**The new words, each off in code:**

| Word | Tag | Kind | Builds | What it does |
|---|---|---|---|---|
| `BC5_0451_AMM_PRIO=1` | aq451, mkaq451a.py | fix | normal and lean | An AMM-only buffer goes to the AMM queue of its own priority, in submit order within each. Before, one AMM queue served every priority. The rule as recorded: one queue per priority, a waiting buffer holds only its own priority (exp 0037, after KytyPS5 c045f08). TODO(verify): that the console's AMM engine keeps priorities too. |
| `BC5_0451_WL_POOL_GROW=1` | wp451, mkwp451w.py | fix | normal and lean | Option C's pool takes 4 BOs instead of 3, within the 160-MiB cap. |
| (with `KYTY_BC5_WL_COPY_LOG=1`) | wp451, mkwp451w.py | catcher | normal only | Each way-A flip is counted, with its reason. |
| (under `BC5_0451_AMM_WAITLOG=1`) | aw451, mkaw451b.py | catcher | normal only | For a counter wait's writer buffer: its submit time, its queue, the buffers ahead of it, and its first run. |
- **Build 19:2x:** `d/priv451c15` = c14k + mkaq451a.py + mkaw451b.py (libAmpr) + mkwp451w.py (wl_present.hpp);
  `c15.args`, `c15.be` = `c14k.be`, presenter archive `wlo451c14`.
  - normal `4a77011e`, lean `54486adc`, both rc 0 with 0 errors.
  - The lean build holds the two fix words' lines (aq451, wp451) and no catcher.
- **c15t4** (exp 0454, c15 normal, c14t4k's words + `BC5_0451_AMM_PRIO=1` + `BC5_0451_WL_POOL_GROW=1`; 19:13:42):
  - **The end.** At el 329 s comp_1.2.1 and comp_1.1.1 timed out; both resets succeeded. 11 s later gfx_0.0.0 timed
    out twice, the second reset failed, and gpu-watch rebooted the box. Record `faults/20261209-191917`, devcoredump
    `20261209-191911-devcd1`.
  - **Speed.** The frame log had 1,574 / 2,237 / 2,877 / 3,298 rows at 60 / 150 / 250 / 300 s. fd451 still fired
    128-255 times, with 2-fps phases at 74-130 s and 200-250 s.
  - **aq451 (AMM queue per priority).** Waits per 10 s were 6-17 s and the longest 13.3 s (c14t4k: 5-34 s and
    20.8 s). The writer catcher logged 250 waits:
    - 206 writers were submitted before their wait began, 22 after.
    - In the longest waits, the counter's writer was a counter-only buffer in APR queue 1 with 10-13 buffers ahead
      of it. It first ran 6.5-9.5 s after its submit.
    - So the backlog is BC5's APR priority-1 queue.
  - **wp451 (pool of 4).** Pool waits were 0 and no flip went way A before the option C copy failed at 269 s;
    after it, every way-A reason is "no copier". The pool reading of c15's point 2 is refuted.
  - **What paces the flips.** The flips wait until their frame's GPU work is done, and those frames' jobs run 4-11
    s. sw451: gfx dcb #14586 at `>= 0xe2a` on a compute queue's frame label that reads 0xe29; acb #14852 (ring 6)
    at `>= 0xe2a`, 11.1 s.
  - **The hang record.**
    - Every compute head waits `>= 0xe2a` on its frame label, which reads 0xe29. The writers are the gfx head #14868
      and #14869.
    - In the devcoredump the shader engines are idle (GRBM_STATUS_SE0-3 0x6) and the CP is busy
      (CP_STALLED_STAT1 0xc00). The gfx IB1 is 0x800100016000 with 0x50 dwords left, and IB2 is 0x800100015000
      with 0xa8 left (the same IB2 as u94).
    - So the gfx CP stands at a wait. No draw is running on the shaders.
  - **Reading.** A cross-ring frame-label wait cycle that grows: 4-11 s per frame in play, then the 10-s timeout.
    Not starved draws.
  - **Next.** First run c15 with `BC5_0451_PIECE_MARK=1` (pm451 marks: the CP's real position). Then c16: list
    what stands ahead of a writer buffer, and decode the gfx head's packet at the marked position.
- **c15pm** (exp 0454, c15 normal + `BC5_0451_PIECE_MARK=1`, no `WL_POOL_GROW`; 19:23:24):
  - **The end.** At el 225 s comp_1.1.1 and comp_1.0.1 timed out (resets succeeded); 10 s later gfx_0.0.0 timed
    out, its reset failed, and gpu-watch rebooted the box. Records `faults/20261209-192714`,
    `stall-20261209-192701-<pid>/heads.txt`, devcoredump `20261209-192709-devcd1`.
  - **Correction to c15t4.** IB2 0x800100015000 is the compositor's stale value (this file, u36 onward), and
    c15t4's IB1 0x800100016000 is not BC5's either. c15t4's dump did not place the gfx CP in BC5's work; its
    "same IB2 as u94" point is void.
  - **The marks.** The newest gfx mark that ran is kseq 4392's last copied piece (156 of 156, the 14-dword REWIND
    piece). The gfx jobs after it (kseq 4393-4397) and all compute jobs ran their pieces in place, so they have no
    marks. pm451's walk fires once, at the first timeout, which was compute seq 905. The marks do not place the CP.
  - **The devcoredump.** The gfx IB1 is the title's chunk 0x104af85f94, with 0x2c dwords still to fetch. The
    shader engines are idle and CP_STALLED_STAT1 is 0xc00.
  - **The compute heads.** Rings 0-4 each wait `>= 0x112f` at root+64 on their queue's frame label (it reads
    0x112e). The writers are the gfx jobs kseq 4393-4397.
  - **Nothing held on the host.** Every guest queue was drained (pd451 w == r), rq451 had nothing waiting, and the
    newest 16 in-place REWINDs were VALID 1. The release sits in gfx work on the GPU, behind the CP's stall in that
    chunk. What the chunk waits on is unread: it was not in the dump, and the process was gone.
  - **Speed.** 29-30 flips/s and no gfx jobs until about 115 s: a longer loading screen (c15t4 left it at about
    80 s). In 3D: 7.7 / 15.1 / 11.2 / 18.3 flips/s per 30 s, against c15t4's 3.0-11.5. The marks change nothing in
    the in-place gfx stream. Counter writers again sat in APR queue 1 behind 14-15 buffers, 5-13 s.
  - **c16** (catchers only, no fix: the console difference is not shown):
    - aw451c (`mkaw451c.py`, with `BC5_0451_AMM_WAITLOG=1`): the writer and the buffers ahead of it, per buffer.
    - xc451 (`mkxc451h.py`, `BC5_0451_XRING_LOG=1`): ring heads at a wait for 500 ms and 4 s, hop by hop through
      the label's writers and their rings' heads to CYCLE or MISSING.
    - dc451 (`mkxc451h.py`, `BC5_0451_DUMP_READ=1`): reads the devcoredump copy while the process lives and decodes
      the guest's packets at gfx IB1 and at the compute HQD IBs.
    - xc451 and dc451 need `BC5_0451_STALL_CATCH=1`.
    - Built `d/priv451c16` (c15's list + `mkaw451c.py` + `mkxc451h.py`; WL_POOL_GROW stays in the tree, off):
      normal `9cc79e3c`, lean `d5e9a1b3`, both rc 0 with 0 errors. The lean build has none of the c16 catchers.
- **c16t4** (exp 0454, c16 normal, c15t4's words without WL_POOL_GROW and PIECE_MARK, plus XRING_LOG and DUMP_READ;
  19:44:08):
  - **The end.** At el 165 s comp_1.3.1 timed out (signaled 393, emitted 395) and its reset succeeded. The fault
    record and exit 86 came at 174.4 s (`faults/20261209-194706`). No gfx timeout; the box stayed up. The frame log
    had 1,574 / 2,895 rows at 60 / 150 s. The lock-step jobs counters show no F4 fence (0) and rd450 off, so no
    kernel dependency held a gfx job.
  - **xc451.** The compute side is clear. Ring heads 0-6 wait `>= N+1` at root+64 on their queues' frame labels,
    which read N. Each writer is a gfx job #1-#31 behind the record's gfx head, submitted 0.5-6 s before. At the end
    seven heads waited `>= 0xbab` / `0xbac` (value 0xbaa) for gfx kseq 2975 and 2985.
    - **Flaw.** The gfx side of each line is the walker's passed equal-wait on 0x1055c00200 (fn 3, value already
      past the reference). xc451 did not skip it, so its "CYCLE back to ring -1" endings are not real.
  - **dc451.** It read the 19:46:53 dump while the process lived. The gfx IB1 (0x800100016000) and IB2 are not
    BC5's, and both BUFSZ are 0: the gfx CP was in no IB of ours. This dump has no gfx ring section.
    - **Flaw.** No compute queue line was printed: the HQD's VMID register is not the process's vmid. The filter
      must go.
  - **aw451c.** The buffers ahead of a counter writer in queue 1 are mostly read buffers (at command 0 of 256-257,
    with 253-254 reads), so the queue-1 backlog is file reads.
    - **Flaw.** Buffer addresses are reused, so the per-buffer records (first run, reads, waits) add up over every
      use of that address. The record must reset at each submit.
- **c17** (catchers only, main's word): `d/priv451c17` = c16's list + `mkxc451i.py` + `mkaw451d.py`, backend + `mkfs451b.py`.
  - normal `9fdfe02e`, lean `cda358a0`, both rc 0 with 0 errors; backend archive `e0517d5f` (0 warnings).
  - xc451 stops at a passed equal-wait and gives the kernel's fence word on each job it names; dc451 has no vmid
    filter and prints the gfx ring around its read pointer; gf451 (with XRING_LOG or DUMP_READ) lists every gfx
    job not marked done with the kernel's word, at sw451's stall, at each dump and at xc451's 4-s lines;
    `BC5_0451_FENCE_FILE=<path>` prints a root-side copy of debugfs `dri/1/amdgpu_fence_info` there; aw451c's
    per-buffer record resets at each submit.

### c17t4 (0454 agent's run of c17, 2026-12-09 ~20:02): reading

- GPU line at 164 s (comp_1.1.0 918/920, comp_1.0.1 700/702), exit 86 at 167.9 s; last flips at about 152.7 s.
- The kernel's word answers c16's question: every gfx job is finished. gf451: the 32 gfx jobs not marked done
  (#8322 kseq 3133 to kseq 3164) are all signaled; the fence file shows gfx_0.0.0 signaled = emitted (0x42cb),
  each stalled compute ring signaled = emitted - 2.
- Compute heads (rings 1-6, NOT signaled) wait for >= 0xc5e on their frame labels 0x1004278xxx, which hold
  0xc5d; xc451 names gfx job #8332 (kseq 3134, signaled) as the writer. The gfx job that would write 0xc5e was
  never submitted: the last dcb submits are about 2.35 s before the stall record.
- Why no more gfx submits: at about 153.7 s the submit path hit ic448's per-ring slot guard ("2 submits found
  ring -1's 32 slots in use"). The 32 slots are exactly the 32 gfx jobs the kernel finished but BC5 never
  retired (retirement = completion thread, which also marks the record done). So the gfx completion queue
  (bc5-cq0/1, gfx class) stopped retiring at #8322 although its fence was signaled: something ahead of it on
  that queue (most likely a post, whose soft wait on the odd queue has no bound) does not return.
- Candidate host cycle: a stuck item on the gfx completion queue -> 32 gfx slots held -> the title's next gfx
  submit waits in ic448 -> frame label 0xc5e never written -> compute waits -> GPU timeout. Not proven: which
  item blocks the queue is not in the record ("slow post" prints only when a post returns).
- c16's open question is closed: no gfx job was unfinished or unstarted in the kernel. dc451 printed every HQD
  (none readable through BC5's mappings), the gfx ring was not in the dump. xc451's PASSED stop works.
- Next (main's word): c17 again with BC5_0451_CQ_BLOCKED=1 (samples exactly bc5-cq0/1, the gfx-class queues;
  no build), or a c18 catcher printing each completion queue's head item and the running post's kind/wait.

### c18 written (2026-12-09, not built): rp451 (fix) and ch451 (catcher)

- What a gfx-class completion queue can block on (read from the c17 unit). There is no lock cycle with the submit path:
  the ic448 slot wait comes before the ring lock and the device mutex, and the backend's finish() takes no lock. The
  queue runs its items in order on one thread, and a fence behind a post waits for the post. A post can hold it:
  - (a) the flip post's cs448_catch_up spins with no bound while any compute queue has a post in hand or at its front,
    or a finished job it has not processed yet;
  - (b) a replay post's soft-CP waits: 8 ms each on even queues, the 2-s deadline each on odd ones, so a replay with
    many waits runs for seconds;
  - (c) other posts (EOP, event, ring publication) do not wait on the GPU.
  The backend frees a ring slot only in finish() on that queue. A held queue therefore holds the slots, and the
  title's next gfx submit waits in ic448.
- Earlier runs: the gfx slot guard line (ic448, printed only at the 1st, 2nd, 4th, ... hit) is the last line before
  the end in c14t4k (372.1 s), c16t4 (154.3 s) and c17t4 (152.7 s). In c15t4 it is 11 s before the end (318.6 s
  against 329.6 s). In c15pm its last print is at 84.8 s against the end at 213.3 s, so a third hit cannot be seen.
  The hits at 30-40 s (loading) pass.
- Lean c14t4long: frames stop at about 196 s with no GPU line in 37 s, then the title's own fatal path (a write to
  address 0) gives exit 65. No GPU job was hung, so the shape differs from c16/c17. Lean prints no ic448 line, so the
  same queue hold seen from the title's side is possible but not shown.
- rp451 (`mkrp451i.py`, unit after mkxc451i.py; word `BC5_0451_POST_RUNNER=1`, off in code; normal and lean). Each
  completion queue hands its posts, in order, to a runner thread (bc5-rpN) and goes on retiring the fences behind
  them. A post still starts only after the fences ahead of it are retired; posts keep their order and their failed
  word; drain() still waits for them; cs448_catch_up and ex448c see a runner's post as a post in hand. One order
  changes: a later fence's retirement work (label-write bookkeeping, pl439 done mark, slot release) can now come
  before an earlier post has run.
- ch451 (`mkch451i.py`, after mkrp451i.py; word `BC5_0451_CQ_HEADS=1`, off in code; normal only). It prints each
  queue's and runner's in-hand item: fence (job, ring, seq, kernel word, in finish() or retiring) or post (age,
  running or inside cs448_catch_up on which queue's item). It adds the thread's soft-CP wait (label, fn, raw
  reference words, value now, buffer kind and size), the front item and the last retired job. Printed at each gf451
  list and once when a submit has waited 1 s for a ring slot.
- Dry run of both scripts on the c17 unit copy: ok, 291 lines added. Build list: c18.args = c17.args +
  `src/libs/bc5LleAgc.cpp=mkrp451i.py src/libs/bc5LleAgc.cpp=mkch451i.py`, c18.be = c17.be.

### c17cq reading and c18 built (2026-12-09 ~20:30)

- c17cq (c17 normal + `BC5_0451_CQ_BLOCKED=1`): 400 s, no GPU line, clean exit.
  - Three gfx-queue holds with all or nearly all gfx jobs signaled but not retired: #8646/#8741 (4-9 s, passed),
    #11960/#11992 (8 s, passed) and #13326 (32 of 32 slots, 5.5 s+). After 150 s the run shows 1-15 fps.
  - The one cq451 record (first stall): for its last 4 s, bc5-cq0 (graphics class, source 0) ran 965-975 ms per
    second with no blocking. Before that it waited in dma_fence_default_wait and futex. bc5-cq1 was never used.
  - A busy CPU loop is the soft-CP wait (std::this_thread::yield between polls). cs448_catch_up sleeps 50 us per
    turn, which would show as S hrtimer_nanosleep. So the holder here is a replay post's soft-CP polls on cq0 (8 ms
    bound each; a replay with hundreds of waits takes seconds), not (a) the flip post's catch_up.
  - Survival: on cq0 every wait ends at 8 ms, so the post ends and the queue retires its fences. c17t4 died because
    its compute heads waited on the GPU for the frame label longer than the kernel's 10-s lockup timeout. Here no
    compute head was hung on the GPU during a hold (no GPU line), which is a matter of scene timing. Not proven.
- rp451's order change: forget_label_writes and pl439_done of a later job can come before an earlier post runs.
  g_plw is read by submit-side decisions (ring_will_satisfy, at_wait, inflight_ng_writer) that ask whether a
  label's writer is still pending. Forgetting a job the kernel has finished only makes that table match the GPU, and
  the label's memory holds the written value either way. The GPU's own writes land in the same order with or
  without the change, because retirement is host bookkeeping. On the console there is no such table and no host
  replay; a CPU reader sees a later job's write as soon as the GPU makes it. No real dependency found, so rp451 is
  kept as written.
- c18 built: `~/bc5-work/exp0451/d/priv451c18`, normal `180ad7d8`, lean `3a495b97`, rc 0, 0 warnings.
  - Build list: c18.args = c17.args + mkrp451i.py + mkch451i.py; c18.be = c17.be. Unit 86845d16 after rp451,
    4e094cb7 after ch451.
  - Words: `BC5_0451_POST_RUNNER=1` (normal and lean, off in code); `BC5_0451_CQ_HEADS=1` (normal only, off).

### c18r reading (arm 1: c18 normal + POST_RUNNER=1 + CQ_HEADS=1; GPU lines at 297 s, box rebooted)

- No slot exhaustion in this run. The play log has no ic448 line; the 10 "slots in use" lines are ch451's headers,
  each saying "gfx slots in use 2 of 32".
- ch451 at xc451's 4-s lines, at sw451's stall and at the dump:
  - cq0 (graphics) holds gfx job #12475 (seq 3703, kernel NOT signaled) for 4.2 s; the other compute queues each
    hold their ring head, NOT signaled.
  - rp0, cq0's post runner, has 905 posts not yet run (903 at the stall, 475 at the dump after the reset), with a
    post in hand for 0.9 ms and no soft-CP wait.
- gf451: the 2 gfx jobs not done (#12476 kseq 3703, #12484 kseq 3704) are NOT signaled. The fence file shows gfx
  emitted = signaled + 2. The compute heads on rings 0-6 wait for >= 0xe73 on frame labels (now 0xe72) written by
  those two gfx jobs. The gfx head's wait is not in the record (the walk stops at the passed equal-wait artifact).
- Shape: different from c17t4. There the gfx ring was idle (all signaled) and BC5 held the slots; here the gfx job
  itself is hung on the GPU, with gfx and two compute rings timing out in the same second.
- rp451 changed an order that matters. The posts are BC5's CPU-side replays of command-stream work (soft-CP
  passes, CPU-performed ops, EOP and flip work), so on the console they are part of the GPU's in-order execution.
  Inline posts plus the 32-slot guard used to keep the title within about 32 gfx jobs of them. With the runner the
  title ran ahead, the posts fell 905 behind, and a gfx job very likely waited for work still in that backlog.
  That is not something the console can show. rp451 is wrong as a fix and stays off; the word can go after arm 2.
- Next: arm 2 (POST_RUNNER off, CQ_HEADS on) names the post that holds cq0 at a hold: its soft-CP wait's label,
  function, reference, value now and buffer kind. Then find the writer of that label and remove the wait's cause at
  its source.

### c18n reading (arm 2: c18 normal, POST_RUNNER off, CQ_HEADS=1; comp_1.2.0 timeout at 140 s, exit 86 at 144.9 s)

- ch451 at xc451's first 4-s line: cq0 (graphics) holds 2049 items: 11 job fences and 2038 posts. The item in hand
  is a post, running for 30.9 ms with no soft-CP wait. The last gfx job was retired 4.2 s earlier. The compute queues
  hold their ring heads, NOT signaled, 150-170 ms old.
- Later prints: a submit waited 1 s for a gfx slot (32 of 32 in use), and at the dump all 32 slots are still in use.
- So the gfx queue is held by the volume and cost of its posts, not by one stuck wait. About 185 posts per gfx job
  run in order on one thread. c17cq's sampler saw that thread running 965-975 ms of each second. The fences behind
  the posts wait, the slots fill, the title stops submitting gfx, and the frame label the compute heads wait for is
  not written in time.
- Next: name the posts. Count and time them per origin (the post() call site) and per replay kind. Then cut the cost
  at its source: posts that do nothing, a replay pass per buffer that can be dropped or merged, and work that can run
  once per job.

### c19 written (2026-12-09 ~21:00): pc451, posts per origin (catcher only)

- `mkpc451j.py`: unit after mkch451i.py. Word `BC5_0451_POST_COUNT=1`, off in code, normal only (the tag macro is
  empty in lean). Dry run on the c18 unit copy: ok, 180 lines added. rp451 and its word stay in the tree, off, because
  ch451's script is anchored on its text.
- Each post is tagged where it is made:
  - origins: chain-soft, soft-pending, submit-raw, eop, lib-callback, ring-pass, lost-write, pre-flip, flip;
    "other" for an untagged post;
  - each tag carries the replay kind and the buffer.
- bc5-pc451 prints once a second:
  - posts pushed (graphics class / compute), posts run and their time;
  - gfx jobs pushed and retired, and graphics-class posts per gfx job;
  - the top 10 origin/kind pairs by time: count, time, mean, max, queue wait, dwords, polls, timeouts, how many did
    no work, and a PM4 decode of the slowest one (packets, NOPs, top four opcodes);
  - a backlog line per second while any queue holds more than 100 items.
- What the posts are, from the code: the post sites that can come many times per gfx job are the soft-CP replays.
  - chain_post_soft_locked: one post per soft entry of a chain slot;
  - soft_posts_end: one per pending soft buffer;
  - submit_raw: one per submitted buffer;
  - bc5-ring's passes add one per ring pass;
  - EOP, lib callbacks, lost writes and flips are per event.
  - The fourth title's gfx stream runs as in-place REWIND chains of 14-dword pieces, so about 185 per gfx job most
    likely means one soft-CP replay post per piece or per chained buffer. pc451 names it.
  - No old normal log of titles 1-3 holds per-job post counts (no ps451 summary or frame-profile journal found on
    the box). pc451 on one run of each title gives the comparison.
- c19 built: `~/bc5-work/exp0451/d/priv451c19`, normal `392fb0ad`, lean `77696527`, rc 0, 0 warnings.
  c19.args = c18.args + `src/libs/bc5LleAgc.cpp=mkpc451j.py`; c19.be = c18.be. The word `BC5_0451_POST_COUNT=1` is
  in normal only.
- Fix shape, to decide once pc451 has named the posts. If the count is one soft-CP replay per piece:
  - The console's CP runs the pieces in-stream with no host work.
  - With oa451 on (`BC5_0451_REPLAY_ONLY_OFFGPU=1`, on in these runs: 497497 packets left to the GPU against two
    done on the CPU), the replay of a piece whose packets all ran on the GPU performs nothing but still costs a post,
    a walk and possibly soft-CP polls.
  - Candidate: at the post site, make no post when the buffer's marks show no off-GPU packet. This is a run-time
    state test, universal, and faithful.
  - Second candidate: one post per chain slot for its soft entries.

## c19t4 reading and c20 build (2026-12-09 21:10)

- c19t4 (c19 normal, POST_COUNT=1): 9.7 graphics-class posts per gfx job over the run, bursts of 500-2900 a second.
  The 125.3 s burst was 2740 posts with 13 jobs. From then on every chain-soft post costs 45-63 ms whatever its content,
  against 0.1-0.35 ms before; ring-pass posts on the compute queues stay fast. cq0 drains about 22 a second, the gfx
  slots reach 32 of 32 at 128 s and the GPU line follows at 139 s. Polls and timeouts per post are 0 everywhere;
  17 % of posts did no work. The titles 1 and 3 run at 3.0 posts per job and title 2 at 16.1, all clean.
- Hypothesis: each post copies the chain slot's whole marks vector, which is not cleared inside an open submit call.
- c20 = c19 + mkse451k.py (commit 2ef07b9e). Words, all off in code:
  - BC5_0451_SKIP_EMPTY_REPLAY (normal and lean);
  - BC5_0451_CHAIN_ONE_POST (normal and lean);
  - BC5_0451_MARKS_TRIM (normal and lean);
  - BC5_0451_SKIP_COMPARE (normal only);
  - BC5_0451_MARKS_COUNT (normal only).
  Builds: `~/bc5-work/exp0451/d/priv451c20`, normal fe9343c7, lean 06bb5b73, 0 warnings.

## c20a, c20b readings and c21 build (2026-12-09 21:50)

- c20a (MARKS_TRIM + MARKS_COUNT): GPU line at 236 s. hib and cc posts were never slow again. Every slow second was
  chain-soft/dcb, whose pieces carry an IB link: 5-16 ms a post at 113-183 s, 26-72 ms from 219.7 s. mc451 showed
  128 marks entries (226 KiB), so the marks copy is not the cost.
- c20b (SKIP + COMPARE + TRIM + COUNT): 400 s with 0 GPU lines, but frames stopped between 300 and 350 s.
  The compare found 0 shadows with work (4093 shadows); every kept post was kept for an IB or COND_EXEC (6156), plus
  9 unwalkable. Compare mode still posts the shadows, so the run shows nothing about speed.
- In the code, each guest IB the title submits is its own soft entry, and the replay's indirect_buffer follows a chain
  link into the target and on through further pieces. A post can therefore replay the pieces after it, which have their
  own posts.
- c21 = c20 + mkir451l.py (commit 4d166490):
  - REPLAY_WALK (normal only): per replay, packets walked, links followed, depth, done-lookup compares, time in IB
    targets.
  - SKIP and TRIM through IB targets (a superset walk, no new word).
  - REPLAY_NO_CHAIN (normal and lean, off): no replay of a chain link into a piece of the same batch that has its own
    post; its compare needs REPLAY_WALK=1.
  - The fixed mc451 counter.
  Builds: `~/bc5-work/exp0451/d/priv451c21`, normal b0c15c19, lean 7f4ce01d, 0 warnings.

## c21a, c21b readings and c22 build (2026-12-09 22:35)

- c21a (REPLAY_WALK only): replays followed up to 4160 chain links, which is the whole budget (kMaxChainPieces 4096 +
  kMaxCallPieces 64). 11.7 of the 12.4 s of replay time was inside IB targets, and one dcb replay walked 305,428
  packets. The cost is the replay following chain links.
- c21b: REPLAY_NO_CHAIN was on (its line is in the log) but never cut a link. Its state was the post batch (at most
  5 entries), and chain targets are pieces submitted later. SKIP's walk cut at every batch entry, including the ones it
  then dropped, while the replay followed them: 16 COMPARE lines with work. GPU line at 364 s.
- c22 = c21 + mknf451m.py (commit 4421c91f):
  - BC5_0451_CHAIN_NOFOLLOW (normal and lean): one link rule (nf451_link) for both the replay and the SKIP/TRIM walk; a
    chain link is not followed, because every submitted piece has its own replay.
  - BC5_0451_CHAIN_NOFOLLOW_COMPARE (normal only): each link not followed is checked against the pushed soft entries;
    short and none must be 0.
  Builds: `~/bc5-work/exp0451/d/priv451c22`, normal fb7dac07, lean c9090521, 0 warnings.
- A mistake, fixed: commit 86edcb23 overwrote the existing u66 script mkcf451m.py, on the box too; the c22 build
  stopped on it, and nothing was built with the wrong file. Restored in 4421c91f (box md5 d88acc8c matches git); the
  new script is mknf451m.py.

## c22a, c22b readings and c23 build (2026-12-09 23:00)

- c22a (CHAIN_NOFOLLOW + compares): nf451 cut 4096 links. Every target was "no soft entry pushed": ring segments at
  +0x170, 0x20000 apart, which the title's 28-dword heads (+0xa0) chain into and never submits on their own. So the
  NOFOLLOW premise is false. Replay time fell from 12.4 s to 0.7 s and frames nearly doubled; the GPU line came at
  343 s. dcb posts took up to 313 ms with 3-17 ms replays: about 40k marks entries per lookup, so TRIM refused these
  posts and the time went into the full marks copy and free, outside ir451.
- c22b (NOFOLLOW + SKIP posting): no backlog (cq0 349 at most, slots 11 at most), but 2 fps from about 150 s, with
  503-ms gaps and dcb jobs unsignaled for about 600 ms. Inferred, not proven: the interrupt EOPs NOFOLLOW no longer
  delivers.
- c23 = c22 + mkjf451n.py (commit 1b0b3b3f):
  - BC5_0451_CHAIN_JOB (normal and lean): a chain link is followed only into a target this job's marks cover, once
    per replay; one rule (jf451_stop) for both the replay and the walk.
  - BC5_0451_POST_SPLIT (normal only): per post, the marks copy, replay and clear times, and why TRIM refused.
  - The walk's words check now matches rs454_words.
  Builds: `~/bc5-work/exp0451/d/priv451c23`, normal 1e22710e, lean ca89e4ea, 0 warnings.

## c24 (2026-12-09 23:2x): marks read in place, indexed lookup (mksh451o.py)

c23a named the cost: a post carried up to 119,887 marks entries; the worst second spent 790 ms copying and 201 ms
freeing them against 71 ms of replay; per replay up to ~680k done-lookup compares (12-15 ms for a 6-packet dcb).
Words, off in code: BC5_0451_MARKS_SHARED (normal+lean; a chain-soft post reads its batch's list through a pointer,
no copy or free per post, freed with the last post; a failed job reads an empty list), BC5_0451_MARKS_INDEX
(normal+lean, with SHARED; a list of 32+ entries indexed once per batch, binary search returning the scan's first
match = lowest position covering the address), BC5_0451_MARKS_INDEX_COMPARE (normal; both, differences must be 0).
With POST_SPLIT=1 a sh451 line gives a batch's marks and how many an earlier batch of the same submit call carried.
Why the list grows: s.marks is cleared only outside a submit call; each submission inside the call appends, so every
batch of a call carries the marks of all its jobs so far. Dropping them at the push is not simple (a held chain's
marks arrive after its entries were pushed); c24 counts them first.
Build priv451c24: backend direct.cpp 53507938, archive a8512c6d; normal 35b379a9, lean 96321d98; 0 warnings.

## c25 (built 2026-12-09 23:40): index everywhere, replay waits, why CHAIN_JOB stops (mkjw451p.py)

c24a (normal, 400 s, clean): copy and clear 0.1 ms, mx451 differences 0; the replay itself up to 941 ms a second (22 ms in
IB targets); lists without an index still scanned (18.26M compares in one replay); CHAIN_JOB stopped 565 links not run
(14 with an interrupt EOP) and 160 walked already; sh451 0 carried (the big lists are one batch's own: backlog).
c24b (normal, arm B): 7.8 fps over 150-300 s; ended at 393 s with EXIT "AMM virtual-memory unmap is unsupported" (the
u7b/u8c/u6b/u9b class), aw451 showing AMM-command buffers held 0.5-0.9 s at the time; jf451 not run 132 (3 EOPs),
walked already 580.
Words, off in code: BC5_0451_MARKS_INDEX_ALL (normal+lean; a list of 32+ entries without an index gets one in the replay
after 16 scanned lookups; MARKS_INDEX_COMPARE covers it), BC5_0451_REPLAY_WAITS (normal; replay time per opcode and the
labels its CPU waits spend most on), BC5_0451_CHAIN_JOB_WHY (normal; per stop: the target in an earlier kernel job's
list, a later one, or none; link words from the copy, live same, live rewritten, or the guest; GPU-mapped; EOPs; place
in the walked list for "walked already").
Build priv451c25: backend direct.cpp 53507938, archive bbfb6288; normal a2bcd21a, lean 13a94dcd; 0 warnings.

## Title 2 on c24 (0454's check of 2026-12-10, read-only reading)

Logs `~/bc5-work/exp0454/sess/c24t2{n,rn,ra,rb}-play.log`. The history grep came first: the slot words and owner values
are in `experiments/0448-relevance-audit/RUNS.md` ("Today's classes against the history"), and the F946 row in
`docs/HANDOFF.md` now points back here.
- **c24t2n (no fix words, unrouted; exit 75): the replay backlog, not a label wait.** Head dcb #93927 and the 15 jobs behind
  it are all "[kernel: signaled]". Its "wait on 0x11f301e498 written by the waiting head itself" is the walker's reading of
  a retired job (pl439's marks lag). The jam is cq0: 14,270 posts at about 27 ms each (the per-post marks copy and scan),
  37 posts/s, 32/32 gfx slots, and bc5-chainwd waiting 57.8 s in submit_now for a slot. This is title 4's c22b/c23a
  class, which MARKS_SHARED and MARKS_INDEX remove (arm a: clean for 420 s).
- **c24t2rb (arm b, routed; GPU line at 263 s, comp_1.1.0): the F946 stand-off.**
  - The acb on ring 0 (queue 0) waits on the +0x3c8 slot word `0x12004b37c8`, reading the owner value `0x9076d6d8c`.
    xc451's "PASSED" there is its own misreading of an owner value.
  - The queue-8 acb on ring 1 has a wait the walk cannot read; ring 1 is the one that timed out.
  - The dcb head #108099 waits on `0x11e0a70e78 == 1`, and the only writer the walk finds is the dcb itself.
- **The routed baseline c24t2rn (no arm b words; GPU line at 370 s) shows the same three heads.**
  - The acb waits on `0x12004b37c8` reading `0x9076d6d8c`, and the queue-8 acb has no readable wait.
  - The dcb waits at a 32-bit ref-1 wait on `0x11e0d90d68`; 10 s later dcb #148246 waits on `0x12004b3c38` reading
    `0x907616589`.
  - So arm b's words are not needed for this hang. The record does not say whether they can add to it. CHAIN_JOB made 0
    stops in rb, and SKIP_COMPARE was off.
- **SUBMIT_GATE (F951)** is on by default (`sg448_on`: on unless `=0`) and its page was mapped in all four runs. How
  often it held a call is not counted (sg448_trace logs only with the slot trace). On this build the frame's dcbs
  mostly go from bc5-chainwd as held chains after the game's call has returned, and then the gate has no open ticket to
  hold. So the race F951 closes (the GPU frees the slot before the CPU re-arms it) is not the only way into the
  stand-off here. That is a reading of the code, not measured.
- c26 (mkdl451r.py, BC5_0451_REPLAY_LEDGER) is the counter that tells whether a left-out replay held the dcb's label
  write.

## Title 2 on c24, 2026-12-10 morning: lean list, startup fault, arm b hang, c26

Runs by 0454 (logs `~/bc5-work/exp0454/sess/<tag>-play.log`). Code readings are mine, from the c24 build's own step
outputs (`d/priv451c24/raw/138` = c14's last unit, `156` = c24's unit), with the `#ifndef BC5_LEAN` code removed.
- **Lean regression list (c14 to c24, every word off): retracted.** The list asked why c24 lean gave 19.6 fps where c14
  lean gave 27.2 on title 2. The code reading found nothing big enough. Lean differs from c14 by 559 unit lines,
  11 in wl_present and 23 in libAmpr, and the backend only by mkfs451b.py, which lean never calls. The ranked
  candidates were:
  - chain_post_soft_locked's Kept/ds vectors (tens of ns per post);
  - gd()/gd_first (a call per lookup);
  - the IB-link word tests;
  - rp451's pending scan;
  - aq451's 16 queues against 9.
  Then rLn2, the same c24 lean build with no words, gave 29.7 fps. So the 19.6 was a run artifact, not a build
  regression, and the c14/c19 bisect is not needed.
- **The 14-s startup fault is older than c15.**
  - c24t2rLb (c24 lean with the five arm b words, without AMM_PRIO) faulted at 14.1 s, before the first frame:
    rc -62, comp_1.1.0 timeout, GPU FAULT at 0x0 status 0, exit 86. Record
    `~/bc5-data/captures/faults/20261210-085303`.
  - c14r2 (the pinned c14 lean e231b1da, no fix words) faulted the same way at 13.9 s: comp_1.1.0, sequence 182937
    from bc5-chainwd, gfx_0.0.0 10 s later. Record `~/bc5-data/captures/faults/20261210-093102`.
  - So neither the words nor lean causes it. The reading of the lean preprocessing agrees: none of the 7 lean-only
    branches of c20-c24 acts differently from normal.
  - It came on later runs of a boot (c14r2 4th, rLb 2nd); early runs on fresh boots were clean. That is a pattern,
    not a cause.
  - The lean/normal comparison of that morning was also confounded: AMM_PRIO=1 was on in rb and rn, off in rLn and rLb.
- **Arm b in play.**
  - rLb2 was clean.
  - rLb3 (c24 lean, the five words, first run on a fresh boot) hung in the world: frames stopped 241.6 s after the
    first one. comp_1.1.0 timed out from bc5-chainwd, then gfx_0.0.0, rc -62 at 257.3 s. Record
    `~/bc5-data/captures/faults/20261210-093918`.
  - That is the same point of the route as rb (normal, arm b, 263 s).
  - The routed baseline rn (no arm b words) hung there too, at 370 s, with the same three heads (section above). The
    stand-off is reached without the words; whether they make it come sooner is open.
  - 0454 splits arm b on fresh boots: S1 SKIP_EMPTY_REPLAY; S2 TRIM+SHARED+INDEX; S3 CHAIN_JOB; S4 all five; S5 none.
- **The rb stand-off in detail.**
  - Nothing in the log names a writer of the ring-0 acb's +0x3c8 slot word. sw451 reads: "queued APR/AMM buffers that
    write it: 0".
  - The dcb that would free it stands at root+1839 on a 32-bit `== 1` wait whose label is 0, in its own job memory.
    xc451 finds only the dcb itself as a writer (CYCLE).
  - cq0 holds that dcb's fence in hand (bc5-cq0 in dma_fence_default_wait for over 2 s), with 33 posts behind it.
- **Correction to my readings of today.** os451's reason `'r'` is a WRITE_DATA with DST_SEL 0 (a register write;
  the backend's `why()` in direct.cpp). It is not a memory label write. Only DST_SEL 1, 2 or 5 count as memory writes,
  in the unit's own written-label list (the same rule). So the "thousands of label writes taken off the GPU" I read in
  rLb's load and in rb are register writes, and `0x11e0a703d8` is where such a packet sits, not what it writes.
- **How a same-job write before a GPU wait is served today (code).**
  - The root filter's `self_waits_only` (policy.hpp: "WAIT_REG_MEM[64] passes only when its label was written earlier
    in the same IB by a passing WRITE_DATA/RELEASE_MEM/EVENT_WRITE_EOP/ATOMIC_MEM") keeps a wait on the GPU only behind
    an on-GPU writer.
  - It also keeps a wait whose offset is in `keep_wait_offsets` (exp 0055 `ring_will_satisfy`, chain segments' `keep`,
    `wf450::collect_kept`).
  - Every other wait is dropped (`'w'`) and served by the replay. A writer the filter drops therefore takes its wait
    with it.
  - With `BC5_0439_XQ_GFX=1` / `XQ_ACB=1` (rb), pieces keep every memory wait on the GPU (`self_waits_only = false`),
    or with xq448 only the waits already satisfied or written ahead on the ring.
  - A game-thread dcb's wait goes through exp 0428's w428 block in the submit loop (`BC5_DIRECT_ACB_SPLIT_LATE=3` in
    rb). In order, it keeps the wait on the GPU in three cases:
    - its writer is on a ring (`ring_will_satisfy`, how 1);
    - `w428_ib_writes_satisfy` finds an earlier WRITE_DATA (DST_SEL 1/2/5), RELEASE_MEM or EVENT_WRITE_EOP in the
      same IB with a satisfying value (how 2);
    - after `chain_flush`, the writer is on a ring (how 3).

    Otherwise it polls without a split (set 3): kept, satisfied, or a cycle or 8 ms. Only then does it split the head
    off and poll again, and the CPU serves the wait.
  - **The gap.** How 2 reads the guest words only. It does not ask whether the backend's filter will keep that writer
    on the GPU, or whether a COND_EXEC or predicate skips it. A kept wait passes the filter through
    `keep_wait_offsets` whether or not its writer passes. If the writer is taken off the GPU, the replay performs it
    after the job's fence: the job can never pass the wait. That matches rb's dcb at root+1839 (`== 1`, value 0, the
    only writer the dcb itself) and rn's.
    - Not proven: the log does not record how the wait was kept, or what the filter did with the writer.
    - c26's ledger will show whether a replay wrote that label after the hang began.
  - None of the five arm b words reaches this path: their code is in the replay (SoftCp execute, IB dispatch) and in
    chain_post_soft_locked. The filter options and kept waits are built at submission.
  - The ADR 0013 hold releases on the label read from memory or a writer on a ring, not on a post.
- **c26 built** (09:41-09:55, lock held for the build only): `d/priv451c26` = c25 + mkdl451r.py, normal `02bf26e9`,
  lean `da0b68d9`, backend direct.cpp `53507938`, rc 0, 0 warnings. Its lean differs from c25's `13a94dcd` although the
  ledger is normal-only (not checked; likely a non-reproducible build). Word `BC5_0451_REPLAY_LEDGER=1`, normal only.
  Disk: c22 and c23 were removed after the build (1.5 GB); 64 GB free.

## c26 ledger runs on title 2, the 0xc343 register writes, c27 (2026-12-10 midday)

- **Ledger runs (0454):**

| Run | Build and words | Boot order | Result |
|---|---|---|---|
| c26led, c26led2 | normal + REPLAY_LEDGER, XRING_LOG, STALL_CATCH, AMM_PRIO | | clean, 420 s |
| c26led3 | the same | 2nd on its boot | 420 s presented, then an exit gfx timeout 11 s after the stop on bc5-pl-exit (record `~/bc5-data/captures/faults/20261210-105124`); the exit class (F950), and dl451 prints nothing there |
| c26np1 | the same without AMM_PRIO | 1st on its boot | hung in the world at 296.5 s: comp_1.1.0, then gfx (record `~/bc5-data/captures/faults/20261210-105955`) |

- **Ledger: no defect.** dl451 recorded 0 replay writes over 300 s, because in this configuration the replay performs no guest memory write.
  - The hook runs whatever the words: `if (!done) dl451_write(op, p, len)` before `switch (op)` in `execute()`.
  - With `REPLAY_ONLY_OFFGPU=1` the replay performs only packets the filter took off the GPU. The run's tally: "performed: job copy 2097152, continuation 0; left to the GPU 8900506". All of those are reason `'r'` register writes.
  - The three sampled `'T'` RELEASE_MEMs say "words CHANGED since the filter": the guest reused the memory, and the replay runs the job copy's words.
  - So the stand-off labels are written only by the GPU or the game's CPU.
- **The c26np1 stand-off** (xc451, `heads.txt` of stall-20261210-105943-5484):
  - **Ring 0:** acb #131751 waits == 0 on `0x12004b37c8` (owner value `0x9076d6d8c`). Its writer is dcb #131752, the gfx head.
  - **The gfx head:** dcb #131752 stands at root+1138 on `0x11e02d0e58`, fn 3, ref 1, 32 bits, value now `0x3e126000`. The only writer the walk finds is itself. The label is dword 898 of a guest dcb buffer (pd451: `D 0x11e02d0050`).
  - **Ring 1:** acb #131753 (queue 8, **18 dwords**), the job comp_1.1.0 timed out on, has no wait the walk can read.
  - **10 s later:** dcb #131757 waits == 0 on `0x12004b3c38` (owner `0x907616589`).
  - The F946 pair again.
  - xc451 reads the guest words copied at submission (pl439's `ibc`), not the GPU image. It cannot say whether the filter dropped that wait, or what it did with its writer.
- **The 2.1M WRITE_DATA (DST_SEL 0) packets to register index 0xc343** (`[c00n3704 06010000 0000c343 00000000]`, n = 3-8).
  - **(1) Name.** Byte offset 4 x 0xc343 = 0x30d0c = `SQ_THREAD_TRACE_USERDATA_3` (Mesa `src/amd/registers/gfx10.json` and `gfx103.json` at 0866ae7, entries at 0x30d00-0x30d1c are USERDATA_0..7). The repo names it the same: `backend/policy/pm4-policy.tsv` (`0xc342-0xc343`, USERDATA_2/3), `backend/src/reimpl/agc_driver_packets.cpp`.
    - Confidence: high for the address-to-name mapping. The repo's own code note still marks the 0xc343 name TODO(verify).
    - Control 0x06010000 has bit 16 set, which reads as WR_ONE_ADDR: all data dwords go to that one register. TODO(verify): bit position from Mesa sid.h, not checked here.
    - These are the thread-trace user-data markers (F21: the heaviest writes in the first captures; exp 0015: 26,070 `SET_UCONFIG_REG` markers, 98.7 % of everything dropped).
  - **(2) Why they are dropped.**
    - Commit `ae5ac3f1` (2026-09-30, ADR 0005, exp 0015) put `0xc342-0xc343 drop` in the policy table: "Sony per-packet markers; harmless but pointless, and thread-trace state is privileged".
    - Commit `dcd59645` (same day) drops every register-destination WRITE_DATA, because the register policy applies only to SET_* (`policy.cpp`: "the console's driver uses it for SQ_THREAD_TRACE_USERDATA_3 markers").
    - The soft CP does not write GPU registers, so these markers are performed by nobody. With no thread trace running they have no effect. That is a reading, not a measurement on the GPU.
  - **(3) Value and frequency.**
    - The record shows only the first four words, so not the payload.
    - The count is about 2.1M `'r'` drops over 300 s (T:7.0M, w:13k, u:18k). Its ratio to dispatches is not in the record; c27 counts both.
    - A wait that polls a register: the root filter's `self_waits_only` drops register polls ("register polls and waits on labels nobody in this IB writes are dropped"), and the soft CP skips them.
    - With `BC5_0439_XQ_GFX=1` / `XQ_ACB=1`, pieces run with `self_waits_only = false` (when xq448 is off), so a register poll in a piece would stay on the GPU.
    - A poll of 0xc343 would then stand forever, since its writes are dropped. No such wait has been seen; c27 counts and prints them.
- **c27 script `mkhd451s.py`** (tag hd451, `BC5_0451_HEAD_DUMP=1`, normal only, off in code). At xc451's 4-s line it dumps each ring head:
  - a job of 64 dwords or less in full;
  - otherwise ±32 dwords around its root wait, against the guest's live words, to tell reuse from a real wait;
  - every wait decoded: memory or register, mapped or not, value now, the filter's rk451 verdict, and the keep path;
  - the writers of the label in the root, with the filter's verdict.

  Each keep path records its waits in a table of 65536 slots: acb order, XQ root, ring order, w428 how 1/2/3, poll, after split. The replays' register-space waits and marker writes are counted.
  - Dry run: on the c24 unit through mkjw451p.py and mkdl451r.py, all anchors hold, with 6 keep sites, site 4 being w428's how.
  - Built 2026-12-10 11:14-11:2x (lock held for the build only).
    - The first try stopped on two errors: `bc5_rk451_where` is declared in SoftCp, so the dump needs `SoftCp::`.
    - The second built cleanly: `d/priv451c27`, normal `8a82046b`, lean `67121d93`, backend direct.cpp `53507938`, rc 0, 0 warnings. 64 GB free.
