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
