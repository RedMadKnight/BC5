# 0451 — the fourth title: start and present frames on the shared build

**Question.** What stops the fourth title (the maintainer's own console dump, run straight from its package with no
install) from starting and presenting frames on the shared BC5 build (kitS9), and what universal fixes get it there?

**Setup.** BC-250 (the box), kernel 7.3.5-ogc3.1 with the ten-ring module (num_kcq=11). Base: the shared kitS9 build
(normal `9b7135e1`, lean `5bf8959c`, unit `bc5LleAgc.cpp` `fbed7a8f`, backend archive `26d34fd0`), whose exact
sources are those of experiment 0448's private build `priv448frs9`. Private builds only, in the experiment's own box
directory; nothing shared was written, no shortcut touched.

- `build451.sh <name> <file>=<mkr script> ...`: copies priv448frs9's sources, applies the scripts in order, and builds
  normal and lean with the shared builds' own compile commands (experiment 0448's `build0438.py emu`), linked with the
  shared archive. It refuses to run unless every pin above matches.
- `mkr451a.py` (tag ai451) `src/libs/bc5LleAgc.cpp`, `mkr451b.py` (tag tr451) `src/loader/runtimeLinker.cpp`,
  `mkr451c.py` (tag ap451) `src/libs/libAmpr.cpp`, `mkr451d.py` (tag ap451, direct path) and `mkr451e.py` (tag ec451)
  `src/libs/bc5LleAgc.cpp`. Each script's header says what it changes and why.
- Build t4d = all five: `bash build451.sh t4d src/libs/bc5LleAgc.cpp=mkr451a.py src/loader/runtimeLinker.cpp=mkr451b.py
  src/libs/libAmpr.cpp=mkr451c.py src/libs/bc5LleAgc.cpp=mkr451d.py src/libs/bc5LleAgc.cpp=mkr451e.py` gives
  normal `79502cfe` and lean `b4cd7e00`. Units after the scripts: `bc5LleAgc.cpp` `e6d875e7`, `runtimeLinker.cpp`
  `51037718`, `libAmpr.cpp` `b4389ada`.
- Runs: experiment 0448's `t4run.sh` as a `systemd-run --user` unit (T4LEAN, T4SECS), with `BC5_EMU` pointing at the
  private binary. Screenshots stay on the box; none are in git.

Every fix has its own switch word, read with `std::getenv` (lean too), on unless "0". Each is decided at run time
from what the title does; none is keyed to a title.

| tag | word | what changes |
|---|---|---|
| ai451 | `BC5_0451_APPINFO` | `sceKernelGetAppInfo` writes 88 bytes (the console kernel's AppInfoEx), not 0x98 |
| tr451 | `BC5_0451_TLS_R8` | the TLS load patch also takes `mov r8..r15, fs:[0]` (REX 0x49/0x4C/0x4D) and its handler gets stubs for r8-r15 |
| ap451 | `BC5_0451_AMM_PRT` | libAmpr's PRT commands are registered again; the AMM page table starts at the first PRT command; MapAsPrt maps GPU PRT pages over its range |
| ec451 | `BC5_0451_EF_CLAIM` | inside the unbounded flip-label wait, the game's thread completes the oldest open EOP flip whose marker has executed |

## Result

Runs of 2026-12-05 (box time). "Shared" = the kitS9 binaries; the others are private builds.

| run | build | result |
|---|---|---|
| 00:13 (top session) | shared | exit 65 at ~1 s: `__stack_chk_fail` in the title's own libSceAgcDriver |
| 00:15 a | t4a (ai451) | the driver's init passes; fault at 1.3 s |
| 00:27 b, 00:28 c | t4a | the 1.3 s fault traced: a TLS load into r13 not patched |
| 00:28 d | shared | rechecked: the stack fail at ~1 s again (t4a's fault is not a regression) |
| 00:36 e | t4b (ai451, tr451) | past TLS; ends at 12 s in the host's "AMM virtual-memory unmap is unsupported" |
| 00:45 f | t4c (ai451, tr451, ap451) | runs 80 s, no GPU kernel line, 1 flip presented (black window); the title's watchdog thread writes to address 0 at 80 s |
| 00:55 g | t4c + `BC5_0448_FC_CATCH=1`, ioctl trace | the held flip-label wait caught: 4 open EOP flip requests (buffers 0,1,0,1), none matched, no early markers; both labels were written by the replay ~1 s before |
| 00:57 h | t4c | 30 s; the command-buffer dump is off in this build (journal quiet), so no dump |
| 01:05 i | t4d | did not start: the package's FUSE mount from the run before had died ("transport endpoint not connected"); not counted |
| 01:12 j | t4d normal, 150 s | **frames presented**: 4,034 flip calls by the end, 4,023 presented, 7 refused (queue full); the title's first screen (its prompt line drawn at the bottom right); stopped by the time limit (rc 124), clean exit drain, GPU lines 0 -> 0 |
| 01:15 k | t4d lean, 130 s | the same first screen at 120 s; stopped by the time limit, GPU lines 0 -> 0 |

### 1. The stack canary (ai451)

The host's GetAppInfo zero-filled 0x98 bytes. That number was the room one libSceAgcDriver build leaves between its
struct (rbp-0xc8) and its canary (rbp-0x30). The fourth title ships its own driver build. Its init function (driver
text +0xb710) keeps the struct at rbp-0xc0 with the canary still at rbp-0x30, so it leaves 0x90 bytes, and the last 8
bytes of 0x98 overwrote the canary. The console's kernel answers kern.proc.appinfo with 72 bytes (AppInfo) or 88
(AppInfoEx), nothing else (RPCSX `kernel/orbis/include/orbis/AppInfo.hpp`, `src/sys/sys_sysctl.cpp` @ e8ae1481a).
The driver reads the byte at +0x48, inside the 88-byte form only, so 88 bytes are written. TODO(verify): the PS5
kernel's own size. Both driver builds seen leave at least 0x90 bytes, so 88 fits both.

### 2. TLS loads into r8-r15 (tr451)

The KL02 load scan rewrote `mov reg, fs:[0]` only with REX 0x48 (rax..rdi). A load into r8-r15 kept reading the
host's fs base (glibc's thread block), while the same thread's patched loads read the guest TLS block. The fourth
title's eboot holds 2,844 such loads (REX 0x4C) beside 108,734 with REX 0x48, and no other fs: form. One function
pushed an allocator on a per-thread stack through r13 (host fs) and popped it through rax (guest TLS), found a count
of 0, and faulted at 1.3 s.

### 3. AMM PRT (ap451)

The title records `sceAmprAmmCommandBufferMapAsPrt` and `...AllocatePaForPrt` into its AMM command buffers.
Experiment 0401 had ported them, and experiment 0419 candidate G (audit row A6) made them dead code because no title
then called them. With the loader's stub answering, nothing was mapped. The title read its AMM window and ended in the
host's "AMM virtual-memory unmap is unsupported" at 12 s.

With ap451:
- the first PRT command covers va 0x8000000000 size 0x617000000;
- the GPU PRT window over it maps (return 0);
- AllocatePaForPrt backs 0x8600000000 with 0xe910000 bytes.

Experiment 0401's AMM page table runs only from the first PRT command on, a run-time situation. A title that never
makes one runs as before, and nothing is mapped for it.

### 4. The EOP flip that never completed (ec451)

Experiment 0439's ef439 completes a title's EOP flip at its marker. Direct::submit scans each dcb on the submitting
thread for the RELEASE_MEM that writes the buffer's flip label (`ef_scan`). It matches that marker to the open flip
request and does the flip's work at the submit's end, on the game's thread. A request whose marker the scan never sees
stays open. Only `ef_timeouts`' 1 s fallback ends it, and that runs from the game thread's next flip call or submit.

The fourth title's markers are 20-dword dcbs that are executed on the compute-queue consumer thread (`bc5-cq0`). The
catcher's lines in run j:

```
flip-marker write: buffer 0 <- 0x1 (DATA_SEL 2, marker 1, clears 0) by a dcb of 20 dwords at 0x104ae00040, thread bc5-cq0
flip-marker write: buffer 1 <- 0x1 (DATA_SEL 2, marker 1, clears 0) by a dcb of 20 dwords at 0x104ae20040, thread bc5-cq0
```

So the game thread's scan does not see them. Its next frame then waits on the flip label in `fw448_wait`, which is
unbounded, and only that flip's completion clears the label. Nothing is left to complete it: a deadlock from the
second frame on. Run g's catcher at the held wait:

```
open requests 4 (call order): [buffer 0 open 1834.3 ms] [buffer 1 open 1006.9 ms] [buffer 0 open 1002.4 ms] [buffer 1 open 1002.0 ms]
early markers: 0 0 0 0 0 0 0 0
buffer 0: label 0x1, pending 2, queued posts 0, marked 0, marker writes 1, clears 0
buffer 1: label 0x1, pending 2, queued posts 0, marked 0, marker writes 1, clears 0
```

The title's watchdog then ended it at 80 s.

On the console the flip happens when the GPU reaches the marker, whatever buffer carried it. With ec451, inside the
wait the game's thread takes the oldest open request whose buffer has more executed marker writes than flips done,
posted or due. It uses experiment 0448's counters `g_fs448_set`, `g_fs448_clr` and `g_ep448_queued`, keeps call
order, and completes the request as `ef_run_due` does. Nothing changes for a request the scan matched. In run j the claim kept completing flips (its
diagnostic prints at powers of two; the last line said 512), and the title kept flipping to the end of the run.

The four zero-answered driver ioctls after each submit (0xc0088133, 0xc0108139; at init 0xc010813b, 0x80048134,
0x80048126, 0x80888123) are not the cause. Another title already on the shared build sends 0xc0088133 and
0xc0108139 too and presents normally. They stay unhandled.

## Verdict

**Passed.** With the four fixes (build t4d) the fourth title starts from its package on the kitS9 base and presents
frames up to its first screen, in normal and lean, with no GPU kernel line.

Open, for the top session:
- **The swap.** The four words are on in t4d only. A shared build needs the usual acceptance on the other three titles
  first: ap451 and ec451 touch paths those titles use (the AMM table only after a PRT command; the claim only inside a
  held flip-label wait).
- **ec451 runs from inside the wait.** The rule is: complete a flip whose marker has executed. A cleaner place might be
  the marker's own execution (the consumer thread). That would need ef439's game-thread completion moved off the game
  thread, so it is not done here.
- **The package mount.** After each run of `play-title.sh` with `BC5_PKG`, the `pkg-play` FUSE mount is left dead
  ("transport endpoint not connected"). The next run then fails with "invalid file .../param.json". I lazily unmounted
  it (`fusermount3 -uz`) before each run.
- **Stubs the title imports:** listed with their classes in "The title's imports" below. The ones AnyPS5 implements
  are ported (build t4p). The rest stay stubs, each with its reason. With the ports, the title's start stalled; the
  cause is a host bug in the submission chain, fixed by ce451 (build t4s; "F954: the cause" below).
- Beyond the first screen: the run waits for ✕ there. No pad input was sent.

## The title's imports and the AnyPS5 ports

The maintainer's order of 2026-12-05 (relayed by the top session): list every function the fourth title imports, mark
what BC5 does for each, and take what is missing or stubbed from AnyPS5.

**Method.**
- `imports451.py` reads the import and export tables of eboot.bin and of every module the title loads: its fakelib
  (libSceAgc, libSceAgcDriver, libScePsml) and its sce_module (libc, libSceNpCppWebApi). It reads the package
  mounted read-only with bc5-mount and executes nothing.
- `classify451.py` marks each import in the loader's order (`runtimeLinker.cpp` Resolve; the title's fakelib wins):
  - `fakelib`: exported by the title's own fakelib module;
  - `bc5`: registered in BC5 (LIB_FUNC/LIB_OBJECT) with a body that does work;
  - `bc5-stub`: registered, but the body only logs and returns a constant;
  - `title`: exported by another of the title's own modules;
  - `missing`: the loader patched it to its stub (run j's "stubbed import" lines).
- `anyps5map451.py` hashes every `APS5_VABI` function name of AnyPS5's `core/libs/prx` with AnyPS5's own NID rule
  and maps each missing or stubbed NID to its AnyPS5 function. A body is "stub" when it calls `NotImplemented*` or
  only returns a constant.
- `table451.py` writes the list below; `noop451.py` copies a file unchanged (control builds of RUNS.md). "ported" = a missing or stubbed NID that `mkr451p.py` now implements from
  AnyPS5.

**Counts** (import rows; one NID imported by two modules counts twice):

| class | imports | distinct NIDs |
|---|---|---|
| implemented (bc5 + fakelib + title) | 1,290 | 1,004 |
| ported from AnyPS5 (this experiment) | 22 | 19 |
| still stubbed in BC5 (bc5-stub) | 64 | 61 |
| still missing (the loader's stub) | 23 | 22 |
| all | 1,399 | 1,106 |

Of the 109 missing or stubbed rows, AnyPS5 has a real body for 30 distinct NIDs. Its other entries are
`NotImplemented` (15 missing, 36 stubbed rows) or absent (8 missing, 17 stubbed rows).

**Ported** (`mkr451p.py`, AnyPS5 at f145139, GPL-2.0-only like KytyPlus, `core/libs/prx/` paths in each code
comment; none of them is on AnyPS5's SDK-sourced debt list). Each word is read with `std::getenv` (lean too), on
unless "0"; off = today's path exactly.

| tag | word | NIDs | what changes |
|---|---|---|---|
| pd451 | `BC5_0451_AP_PAD` | `fCWdlnmB1Ks` `6ncge5+l5Qs` | scePadIsRemoteController (bad handle 0x80920003, null 0x80920001, else false); scePadClose checks the handle |
| sm451 | `BC5_0451_AP_SYSMOD` | `g8cM39EUZ6o` `eR2bZFAAU0Q` `fMP5NHUOaMk` | sceSysmoduleLoad/Unload/IsLoaded keep a load count per known module id (AnyPS5's id table, taken into the unit at build time, not into git): IsLoaded and Unload answer SCE_SYSMODULE_ERROR_UNLOADED 0x805A1001 when not loaded (AnyPS5 ce5a2136a8; f145139 had 0x80A90002/3, values in no source) |
| ao451 | `BC5_0451_AP_AUDIOOUT` | `wVwPU50pS1c` | sceAudioOutSetMixLevelPadSpk: port and port-type checks, level over 32768 refused, the level stored (not applied, as AnyPS5) |
| nt451 | `BC5_0451_AP_NET` | `beRjXBn-z+o` `9wO9XrMsNhc` `kJlYH5uMAWI` | sceNetSend / sceNetRecv with AnyPS5's argument checks over BC5's socket calls; sceNetResolverDestroy frees the resolver (EBADF for none) |
| ct451 | `BC5_0451_AP_CONTENT` | `+KDWny9Y-6k` `1xSZodB2geA` `5XLSih32qHA` | sceContentExportTerm / SearchTerm / DeleteTerminate end the library's initialised state |
| ne451 | `BC5_0451_AP_NPEA` | `IQtb-TaIjSM` | sceNpEntitlementAccessGenerateTransactionId: null 0x80558003, else signed out 0x80550006 |
| kn451 | `BC5_0451_AP_KERNEL` | `HoLVWNanBBc` `g0VTBxfJyu0` `6xVpy0Fdq+I` `OMDRKKAZ8I4` `zE-wXIZjLoM` `cfwBSQyr5Ys` | getpid is the host's pid; sceKernelGetCurrentCpu is sched_getcpu; _sigprocmask keeps the blocked mask; the debug-exception calls and the uncaught C++ exception report go to stderr |

Where a console result is unknown and AnyPS5 throws, BC5 keeps its own answer: Sysmodule id 0, a negative pad-speaker
level, a Content term without init, an unknown sigprocmask `how`.

**Not ported, with reasons** (AnyPS5 has a real body):
- `39iV5E1HoCk` sceSysmoduleLoadModuleInternal: BC5's body (LLE AGC) already does what AnyPS5's does for the
  title's module.
- `Tz4RNUCBbGI` `8OnWXlgQlvo` Rtld thread-atexit counts and `kbw4UHHSYy0` __pthread_cxa_finalize: AnyPS5's
  bodies act on its own host-loaded images and its own libc. BC5 has neither.
- `Cxwy7wHq4J0` `PR5k1penBLM` `OcAgPxcq5Vk` Json2 initialize/terminate/MemAllocator dtor: BC5 keeps no callback
  state or allocator to set up, so the bodies are the same in effect.
- `jqb7HntFQFc` `ocHtyBwHfys` WebBrowserDialog, `kvYEw2lBndk` GameLiveStreaming, `isruqthpYcw` SharePlay
  init/term: AnyPS5 differs only by throws where the console's result is unknown.
- All the rest of the missing and stubbed rows: AnyPS5 has no body either (NotImplemented or absent). Among them:
  - VideoOut `WkYtyOg30do` `pA8xxaySl7A` `T0ynQY3mH-0`;
  - TextToSpeech2, Coredump, AppContent, NpCommerce, NpManager;
  - libc.prx's `04AjkP0jO9U`;
  - libScePsml's `JQc0956gCf0` (into AgcDriver).

**Test (build t4p, run series in [RUNS.md](RUNS.md)).**
- t4p is `bash build451.sh t4p` with t4d's five scripts plus `mkr451p.py` on libPad, libSysmodule, audio, libAudio,
  network, libNet, libs and libKernel. `build451.sh` now takes a file the base does not carry from the tree and
  compiles it as a unit of its own. Hashes: normal `e6536b49`, lean `bfeb65dc`. t4q = the same with sm451's corrected "not loaded" (0x805A1001):
  normal `a0c4fdf0`, lean `ac7e4f03`, 3 of 3 stall.
- Every port's word prints once at start, and the ports are reached: 16 IsRemoteController calls, 33 Sysmodule
  calls with their answers.
- **The title does not reach its first screen with the ports.** In 28 of 35 runs of builds carrying pd451, it
  stops flipping before the CONTINUE ✕ screen (black window at 30 s) and its own watchdog ends it at 37-39 s.
  That includes t4p normal and lean, and t4q. t4d, without the ports, passed 10 of 10.
- The stall follows libPad's patch, not its word. With every word `=0` it still came. libPad alone: 3 of 3. The same
  patch with a catcher printing its first 16 calls: 2 of 2 pass.
- The answers are AnyPS5's: handle 1, a byte pointer, 0. What changed is speed: the loader's stub looked the NID up
  again under a lock on every call, and the port returns at once.
- So the ports expose a timing race in the title's start under BC5. It is hidden by any slowdown on that path.
  Pressing ✕ does not help (run Q): the stall comes before the screen that asks for it. The cause is found and fixed
  below; taking pd451 out would only have hidden it.

### F954: the cause (a host bug in the submission chain) and the fix ce451

**What the title waits for.** A per-thread register sampler (`ripsample451.py`: PTRACE_SEIZE on one thread,
interrupt, read the registers, continue, every 5 ms; the other threads run on) shows the render thread, the same
thread that calls scePadIsRemoteController, in a MONITORX/MWAITX loop in the title's own code. It waits for a 64-bit
counter at a GPU address to reach a target: in the stalled runs the target was 0xc7, 0xcd, 0xd1, and the counter
never got there. In passing runs the target keeps rising.

**Who writes the counter.** The catcher lw451 (`mkr451f.py`, normal build only, `BC5_0451_LW=<address>`) logs every
packet of a kernel submission that writes the address, with its piece and raw dwords, every CPU-replay write, and
the counter's value once a second.
- Each game dcb (a 1,546-dword top buffer) chains, by an INDIRECT_BUFFER with the chain bit at its top level, to
  its frame pieces. The last piece holds a RELEASE_MEM that writes the frame's odd count (1, 3, 5, ...).
- ADR 0010's chain (`BC5_DIRECT_CHAIN=2`) holds a game thread's buffers across its submit calls for up to 2 ms and
  lays them end to end in one IB. Two dcbs submitted within 2 ms go as one 3,092-dword IB.
- In every such merged pair, the second dcb's write never landed (66 ms later the counter still read the first
  one's value), and once the render thread waited for exactly that value, nothing more was submitted. Run c3: the
  counter stays at 0xd7 from 3.5 s on, the last submission (a merged pair) carried 0xd7 and 0xd9, no job in flight.
- The cause: a chain replaces the rest of the current buffer, and the CP does not come back to what follows it
  (F877's rule: AMD PAL c5e8000 gfx9_plus_merged_f32_pfp_pm4_packets.h:2580; Mesa 0866ae7085c1
  radv_amdgpu_cs.c:439/:589). So the second dcb in the IB never ran: its frame's work and its count were dropped
  without a line. On the console each submitted dcb is its own IB from the ring, so a chain ends only that dcb.
- Why the ports show it: with the fast IsRemoteController answer the render thread submits two dcbs within 2 ms;
  with the loader's slow stub it never did, so the chain never merged them.
- Check: `BC5_DIRECT_CHAIN=1` (no hold across calls) on the stalling build: 3 of 3 pass (runs d3-f3).

**The fix ce451** (`mkr451g.py`, word `BC5_0451_CHAIN_END`, on unless "0", lean too). A chain whose last buffer
chains at its top level takes no further buffer: the next append submits it first (as at a ring or class change)
and opens a new one. Alone, it goes at the 2-ms hold bound as before. Decided at run time from the buffer's
packets; nothing title-specific.
- A first form submitted the chain inside the append, right after the chained buffer. The title then stopped at its
  first flip, 4 of 4: its next buffers were only replayed on the CPU, never submitted. Not kept.
- Build t4s (t4q's scripts + lw451 + ce451): normal `982bdd63`, lean `0cef408b`.
  - Normal: 6 of 6 reach the CONTINUE ✕ screen and run to the limit (2,146-3,087 flips in 45 s).
  - Lean: 3 of 3 run to the limit.
  - `BC5_0451_CHAIN_END=0` on the same binary: 2 of 3 stall again (92 and 94 flips).
- **Build t4t** = t4s without the catcher, plus the survey ports below: normal 3 of 3 and lean 2 of 2 to the limit.

### The survey ports (`mkr451s.py`, build t4t)

Rows of the related-projects survey, ordered by the top session. Each has its own word, on unless "0", lean too.
Sources, line numbers and what was left out are in the script's header.

| tag | word | NIDs | from | what it does |
|---|---|---|---|---|
| um451 | `BC5_0451_SV_UMTX` | `04AjkP0jO9U` _umtx_op | KytyPlus a64c8d32; op numbers and the timeout from RPCSX e8ae148 | WAIT (64-bit), WAIT_UINT(_PRIVATE) (32-bit), WAKE(_PRIVATE), NWAKE_PRIVATE over SyncOnAddress, timed waits served; other ops answer 0 as the stub did |
| nt451b | `BC5_0451_SV_NPEA` | `y7JD1gfwyfA` `eOxGbG3sPb0` `69u+XqsoNd0` | KytyPlus 30a4673c | trials flag OFF; a consume request answers NO_ENTITLEMENT through BC5's own request table |
| nc451 | `BC5_0451_SV_NPCOMMERCE` | `DHmwsa6S8Tc` `dsqCVsNM0Zg` | KytyPlus eef66033 | Show/HidePsStoreIcon answer OK |
| gs451 | `BC5_0451_SV_SDKVER` | `GGeRJk1XdWc` | KytyPS5 221915b5 | writes the compiled SDK version, the value WB66evu8bsU already serves |
| tw451 | `BC5_0451_SV_WORKAROUND` | `1yca4VvfcNA` | signature only (AnyPS5, shadPS4) | writes *enabled = 0 |
| tm451 | `BC5_0451_SV_TOOLRANGE` | `dkBx0YqFQ+Y` | signature only (AnyPS5) | writes start 0, end 0 (BC5's own: no separate tool range); TODO(verify) the console's values |

Not ported: `WkYtyOg30do` sceVideoOutSetFlipMaster (KytyPlus bec67b78) needs a slave/master flip group in BC5's own
flip path, and the title does not call it before its first screen. Found while porting: BC5's NpEntitlementAccess
(`libNet.cpp`) answers add-on queries from a fixed table of three entitlement labels commented as another title's;
that is a title-specific table and is not touched here.

- **The other three titles on t4t** (the top session's acceptance u1, `RUNS.md`): 11 of 11 clean, no GPU line,
  every run presented to its end. ce451 printed no line in any of their normal runs, so it never fired there. The
  third title's frame is one dcb of 73 chained segments (F877), but none of its chaining dcbs was followed by a
  second submit within the hold.

### Kit u1: the shared swap (`kit-u1/`)

The kit for the top session's swap from kitS9 to t4t's twelve tree files, in exp 0448's format; on the box
`~/bc5-work/exp0451/bake0451u1-kit`, made by `kit-u1/mkkit451.py`. The pieces: `u451chain.sh` (B1, build only),
`pins0451u1.inc` (BASE_PINS = kitS9, EXTRA_GAINED = the 18 words), `swap0451u1.sh` and `undo0451u1.sh` (kitS9's
scripts, only names changed). No backend file changes. Details and the B1 result in `kit-u1/README.md`.

### The list

Per module: the library each NID is imported from, and its class.

#### eboot.bin (736 imports)

| library | class | NIDs |
|---|---|---|
| libSceAcm | bc5 | `8fe55ktlNVo` `KovqaFbmtsM` `RLN3gRlXJLE` `ZIXln2K3XMk` `jBgBjAj02R8` `u70oWo92SYQ` |
| libSceAjm | bc5 | `-qLsfDAywIY` `39WxhR-ePew` `5tOfnaClcqM` `AxoDrINp4J8` `MHur6qCsUus` `MmpF1XsQiHw` `Q3dyFuwGn64` `RbLbuKv8zho` `SJ3i0DXP8vg` `Wi7DtlLV+KI` `dl+4eHSzUu4` `ezM2OhNxzck` `uJ3m8INuikg` |
| libSceAmpr | bc5 | `8aI7R7WaOlc` `GnxKOHEawhk` `GuchCTefuZw` `M-VFI2DJWQA` `N-FSPA4S3nI` `Q07J7XpvhrU` `RPCAhx-aabE` `ZJCgt+aPHAU` `a8uLzYY--tM` `baQO9ez2gL4` `cQb8Zr8Q0Y0` `d3lKWPM6odc` `j0+3uJMxYJY` `jK+yuYCI7MA` `lwS-7y3jcBI` `mQ16-QdKv7k` `wkQR9+xTFKY` |
| libSceAppContent | bc5 | `3rHWaV-1KC4` `99b82IKXpH4` `Gl6w5i0JokY` `R9lA82OraNs` `SaKib2Ug0yI` `VANhIWcqYak` `buYbeLOGWmA` |
| libSceAudioOut | bc5 | `QOQtbeDqsT4` `b+uAV89IlxE` `ekNvsT22rsY` `s1--uE9mBFw` |
| libSceAudioOut2 | bc5 | `+k91hoTuoA8` `0x6o1VVAYSY` `4dq2rblWlg0` `8XTArSPyWHk` `DImz2Ft9E2g` `G1YOKDJYX2Y` `IaZXJ9M79uo` `JK2wamZPzwM` `PE2zHMqLSHs` `TViD1EZXkNI` `aII9h5nli9U` `cd+Rtw+D1x8` `erCWQR5eKiQ` `g2tViFIohHE` `gatEUKG+Ea4` `on6ZH7Abo10` `pDmme7Bgm6E` `t5YrizufpQc` `xywYcRB7nbQ` |
| libSceAvPlayer | bc5 | `9y5v+fGN4Wk` `ET4Gr-Uu07s` `HD1YKVU26-M` `JdksQu8pNdQ` `KMcEa+rHsIo` `NkJwDzKmIlw` `ODJK2sn9w4A` `UbQoYawOsfY` `Wnp1OVcrZgk` `XC9wM+xULz8` `ZC17w3vB5Lo` `d8FcbzfAdQw` `hdTyRzCXQeQ` `o9eWRkSL+M4` `w5moABNwnRY` |
| libSceCommonDialog | bc5 | `uoUpLGNkygk` |
| libSceContentDelete | bc5 | `zoxb0wEChEM` |
| libSceContentExport | bc5 | `0GnN4QCgIfs` |
| libSceContentSearch | bc5 | `dPj4ZtRcIWk` |
| libSceCoredump | bc5 | `8zLSfEfW5AU` `Dbbkj6YHWdo` `Uxqkdta7wEg` |
| libSceFont | bc5 | `6DFUkCwQLa8` `vzHs3C8lWJk` |
| libSceHttp | bc5 | `A9cVMUtEp4Y` `Ik-KpLTlf7Q` |
| libSceHttp2 | bc5 | `3JCe3lCbQ8A` |
| libSceIme | bc5 | `-4GCfYdNF1s` `PMVehSlfZ94` `eaFXjfJv3xs` |
| libSceImeDialog | bc5 | `CRD+jSErEJQ` `IADmD4tScBY` `NUeBrN7hzf0` `gyTyVn+bXMw` `x01jxu+vxlc` |
| libSceJson2 | bc5 | `-hJRce8wn1U` `cK6bYHf-Q5E` |
| libSceMsgDialog.native | bc5 | `6fIC3XKt2k0` `Lr8ovHH9l6A` `b06Hh0DPEaE` `ePw-kqZmelo` `lDqxaY1UbEo` |
| libSceNet | bc5 | `45ggEzakPJQ` `6Oc0bLsIYe0` `8Kcp5d-q1Uo` `C4UgDHHPvdw` `HQOwnfMGipQ` `K7RlrTkI-mw` `Nd91WaWmG2w` `dgJBaeJnGpo` `hLuXdjHnhiI` |
| libSceNetCtl | bc5 | `0cBgduPRR+M` `Rqm2OnZMCz0` `UJ+Z7Q+4ck0` `iQw3iQPhvUQ` `obuxdTiwkF8` `uBPlr0lbuiI` |
| libSceNpAuth | bc5 | `H8wG9Bk-nPc` `KI4dHLlTNl0` `N+mr7GjTvr8` `RdsFVsgSpZY` `cE7wIsqXdZ8` `gjSyfzSsDcE` |
| libSceNpCommerce | bc5 | `0aR2aWmQal4` `DfSCDRA3EjY` `LR5cwFMMCVE` `m-I92Ab50W8` `r42bWcQbtZY` |
| libSceNpCppWebApi | bc5 | `UYPxv8MIzGo` `Y295ygEccqk` `dVCh5JiPsSY` `oTirsxQpqj0` |
| libSceNpEntitlementAccess | bc5 | `HFcQl9TMcFQ` `TFyU+KFBv54` `Z0eQj8m7XA8` `jO8DM8oyego` `xddD23+8TfQ` |
| libSceNpGameIntent | bc5 | `jEIXUAr9XE8` `rPl0INNc-M8` |
| libSceNpManager | bc5 | `+4DegjBqV1g` `+yqjab2fUJA` `3Zl8BePTh9Y` `JT+t00a3TxA` `KfGZg2y73oM` `M3wFXbYQtAA` `OzKvTvg3ZYU` `S7QTn72PrDw` `XDncXQIJUSk` `eQH7nWPcAgc` `eiqMCt9UshI` `hw5KNqAAels` `qQJfO8HAiaY` `rbknaUjpqWo` `uqcPJLWL08M` |
| libSceNpTrophy2 | bc5 | `4IzqhhUQ3nk` `Bagshr7OQ6Q` `EwNylPdWUTM` `Gz1rmUZpROM` |
| libSceNpUniversalDataSystem | bc5 | `5zBnau1uIEo` `MfDb+4Nln64` `YE4dbtbz6OE` `hT0IAEvN+M0` `lbPlT4+QVcE` `p+GcLqwpL9M` `sjaobBgqeB4` `wG+84pnNIuo` |
| libSceNpWebApi2 | bc5 | `+o9816YQhqQ` `3EI-OSJ65Xc` `AAj9X+4aGYA` `NNVf18SlbT8` `OOY9+ObfKec` `lQOCF84lvzw` `sk54bi6FtYM` `vvzWO-DvG1s` |
| libScePad | bc5 | `2JgFB2n9oUM` `DscD1i9HX1w` `RR4novUEENY` `YndgXqQVV7c` `gjP9-KQzoUk` `hv1luiJrqQM` `xk0AcarP3V4` `yFVnOdGxvZY` `znaWI0gpuo8` |
| libScePlayGo | bc5 | `-RJWNMK3fC8` `4AAcTU9R3XM` `73fF1MFU8hA` `M1Gma1ocrGE` `MPe0EeBGM-E` `Nn7zKwnA5q0` `Uco1I0dlDi8` `gUPGiOQ1tmQ` `ts6GlZOKRrE` |
| libScePosix | bc5 | `2Z+PpY6CaJg` `6O8EwYOgH9Y` `7H0iTOciTLo` `E6ao34wPw+U` `EotR8a3ASf4` `Ez8xjo9UF4E` `FIs3-UQT9sg` `KuOmgKoqCdY` `RenI1lL1WFk` `T8fER+tIGgk` `TU-d9PfIHPM` `TUuiYS2kE8s` `XVL8So3QJUk` `Xs9hdiD7sAA` `fFxGkxF2bVo` `lUk6wrGXyMw` `ltCfaGr2JGE` `n88vx3C5nW8` `oBr313PppNE` `ttHNfU+qDBU` |
| libSceRandom | bc5 | `PI7jIZj4pcE` |
| libSceRtc | bc5 | `18B2NS1y9UU` `8lfvnRMqwEM` `BtqmpTRXHgk` `ZPD1YOKI+Kw` `bDEVVP4bTjQ` `zO9UL3qIINQ` |
| libSceSaveDataDialog.native | bc5 | `4tPhsP6FpDI` `KK3Bdg1RWK0` `YuH2FA7azqQ` `s9e3+YpRnzw` |
| libSceSaveData_native | bc5 | `2mfSRGdshtk` `85zul--eGXs` `8EA5OMIL1lQ` `QwOO7vegnV8` `S1GkePI17zQ` `TywrFKCoLGY` `ZP4e7rlzOUk` `cduy9v4YmT4` `dyIhnXq-0SM` `gjRZNnw0JPE` `ie7qhZ4X0Cc` `j8xKtiFj0SY` `oQySEUfgXRA` `sDCBrmc61XU` `uW4vfTwMQVo` `yKDy8S5yLA0` |
| libSceShare | bc5 | `5wjxESwX68I` `ErH6tKS7fzE` `YBiIdcDPrxs` |
| libSceSigninDialog | bc5 | `Bw31liTFT3A` `JlpJVoRWv7U` `LXlmS6PvJdU` `mlYGfmqE3fQ` |
| libSceSsl | bc5 | `0K1yQ6Lv-Yc` `hdpVEUDFW3s` |
| libSceSystemService | bc5 | `1n37q1Bvc5Y` `3RQ5aQfnstU` `656LMQSrg6U` `fZo48un7LK4` `mPpPxv5CZt4` `rPo6tV8D9bM` |
| libSceUserService | bc5 | `-3Y5GO+-i78` `-sD02mFDBh4` `1xxcMiGu2fo` `CdWp0oHWGr0` `O6IW1-Dwm-w` `ZKJtxdgvzwg` `fPhymKNvK-A` `hD-H81EN9Vg` `qWYHOFwqCxY` `rnEhHqG-4xo` `woNpu+45RLk` `yH17Q6NWtVg` |
| libSceVideoOut | bc5 | `-Ozn0F1AFRg` `CBiu4mCE1DA` `HXzjK9yI30k` `HuViW4HnrOw` `MCJ8SkzsQxY` `N5KDtkIjjJ4` `PjS5uASwcV8` `SbU3dwp80lQ` `U46NwOiJpys` `Up36PTk687E` `eb-gvTYQcoY` `rKBUtgRrtbk` `uquVH4-Du78` `utPrVdxio-8` |
| libSceVoice | bc5 | `54phPH2LZls` `b7kJI+nx2hg` `cJLufzou6bc` |
| libSceWebBrowserDialog | bc5 | `FraP7debcdg` `PSK+Eik919Q` `h1dR-t5ISgg` `vCaW0fgVQmc` |
| libc | bc5 | `+P6FRGH4LfA` `-P6FNMzk2Kc` `-VVn74ZyhEs` `1mecP7RgI2A` `2WE3BTYVwKM` `2sWzhYqFH4E` `6sJWiWSRuqk` `8G2LB+A3rzg` `8zTFvBIAIN8` `9yDWMxEFdJU` `Av3zjWi64Kw` `DfivPArhucg` `H8ya2H00jbI` `Ls4tzzhimqQ` `MUjC4lbHrK4` `Ovb2dSJOAuE` `P330P3dFF68` `Q3VBxCXhUHs` `Q4rRL34CEeE` `XKRegsFpEpk` `aesyjrHVWy4` `bzQExy189ZI` `eLdDw6l0-bU` `hcuQgD53UxM` `j4ViWNHEgww` `jMB7EFyu30Y` `kiZSXIWd9vg` `mXlxhmLNMPg` `n7AepwR0s34` `ob5xAW4ln-0` `pztV4AF18iI` `uMei1W9uyNo` `viiwFMaNamA` `wLlFkwG9UcQ` `zlfEH8FmyUA` |
| libkernel | bc5 | `+r3rMFwItV4` `-2IRUCO--PM` `-Wreprtu0Qs` `-fA+7ZlGDQs` `0Cq8ipKr9n0` `1-LFLmRFxxM` `12wOHk8ywb0` `188x57JYp0g` `1G3lF1Gg1k8` `1j3S3n-tTW4` `1jfXLRVzisc` `1tKyG7RlMJo` `2Of0f+3mhhE` `2Tb92quprl0` `3qxgM4ezETA` `4+h9EzwKF4I` `4czppHBiriw` `4wSze92BhLI` `52NcYU9+lEo` `62KCwEMmzcM` `6UgtwV+0zb4` `7oxv3PPCumo` `8mql9OcQnd4` `9BcDykPmo1I` `9UK1vLZQft4` `9bfdLIyuwCY` `9lvj5DjHZiA` `ASoW5WE-UPo` `AUXVxWeJU-A` `ApkYaHb8Sek` `B+vc2AO2Zrc` `BQQniolj9tQ` `BmMjYxmew1w` `BpFoboUJoZU` `C+Khtbbx2g8` `Cg4srZ6TKbU` `D0OdFMjp46I` `DzES9hQF4f4` `EI-5-jlq2dE` `El+cQ20DynU` `F8bUHwAG284` `FJmglmTMdr4` `IOnSvHzqu6A` `JGgj7Uvrl+A` `JTvBflhYazQ` `L-Q3LEjIbgA` `MBuItvba6z8` `Ou3iL1abvng` `R1Jvn8bSCW8` `Ru36fiTtJzA` `T72hz6ffq08` `UK2Tl2DWUns` `UTXzJbWhhTE` `W0Hpm2X0uPE` `WKAXJ4XBPQ4` `Zxa0VhQVTsk` `aI+OeCz8xrQ` `bt3CTBKmGyI` `cQke9UuBQOk` `cmo1RIYva9o` `eE4Szl8sil8` `eV9wAD2riIA` `eXbUSpEaTsA` `ejekcaNQNq0` `f7uOxY9mM1U` `fgxnMeTNUtY` `fzyMKs9kim0` `g+PZd2hiacg` `iKJMWrAumPE` `iMp8QpE+XO4` `j2AIqSqJP0w` `jpFjmgAC5AE` `kBwCPsYX-m4` `kDh-NfxgMtE` `nKWi-N2HBV4` `naInUjYt3so` `nsYoNRywwNg` `oib76F-12fk` `onNY9Byn-W8` `pO96TwzOm5E` `rTXw65xmLIA` `rVjRvHJ0X6c` `rcrVFJsQWRY` `rqwFKI4PAiM` `smWEktiyyG0` `tn3VlD0hG60` `upoVrzMHFeE` `vSMAm3cxYTY` `w5fcCG+t31g` `x1X76arYMxU` |
| libSceAgc | fakelib | `+u6dKSLWM2o` `-HOOCn0JY48` `-KRzWekV120` `-vnlTPPXPrw` `0ZOG0jc9nRg` `0fWWK5uG9rQ` `1q1titRBL6o` `23LRUSvYu1M` `2JtWUUiYBXs` `57labkp+rSQ` `6lNcCp+fxi4` `8N2tmT3jmC8` `BIPexNBSGog` `BfBDZGbti7A` `C4l9fB17t8w` `CtB+A9-VxO0` `D9sr1xGUriE` `Ikfdt-rIqCE` `K2mciNVxUCE` `KT-hTp-Ch14` `LHFXRrlTPD8` `LtTouSCZjHM` `MWiElSNE8j8` `MlEw1feXcjg` `ORWsxIbk4TE` `QIXCsbipds0` `RmaJwLtc8rY` `T6xuVw0KUJo` `UZbQjYAwwXM` `V++UgBtQhn0` `VEGu4dixjUg` `VmW0Tdpy420` `W0WEyog0f74` `WmAc2MEj6Io` `Y-5vneiBtzk` `YUeqkyT7mEQ` `Yw0jKSqop+E` `ZvwO9euwYzc` `aJf+j5yntiU` `b-oySn+G2tE` `cFazmnXpJOE` `d-6uF9sZDIU` `da1Sm8-QDoU` `dbOlWdppb4o` `dolOmWH+huQ` `e1DFTg+Sd8U` `eZ4+17OQz4Q` `ewobAQeMo5k` `f3dg2CSgRKY` `fd5Bp5tGTgo` `h9z6+0hEydk` `hL7C0IRpWZI` `htn36gPnBk4` `hvUfkUIQcOE` `i1jyy49AjXU` `j3EtxFkSIhQ` `k-JpyR2dYAM` `k3GhuSNmBLU` `l4fM9K-Lyks` `n2fD4A+pb+g` `ou16V5hh5sg` `oz6zQq1JwCE` `ozKzBP4aki4` `q88lQ+GP5Yk` `qj7QZpgr9Uw` `qyM2bxYFPAk` `t1vNu082-jM` `t7PlZ9nt5Lc` `tSBxhAPyytQ` `u2T2DiA5hRI` `vRoArM9zaIk` `vcmNN+AAXnY` `w4-d0n60hdo` `wRbq6ZjNop4` `wr23dPKyWc0` `xSAR0LTcRKM` `zfcxg-ewMK8` `ziVA3whp3p4` |
| libSceAgcDriver | fakelib | `MM4IZSEYytQ` `UglJIZjGssM` `W5z4eZrjEas` `X-Nm5KLREeg` `XlNp7jzGiPo` `gSRnr79F8tQ` |
| libScePsml_mfsr2 | fakelib | `0GAw7SmkwII` `1ic5q-kdOsc` `5z2gBlqxJ+0` `Kyy1baXgaVU` `ZLL31lzzxr4` `gMduXCLYrNg` `lrJwpLjKXRc` `m9JLPc3wOQw` `o+NM86gEwFE` |
| libkernel | fakelib | `yu17wG8L5FI` |
| libSceNpCppWebApi | title | `+0jo0J7h4CM` `+6Xo+7GdUGM` `0YED2+p7aiI` `13KoEaVmuJ8` `5HZxpDKT1Xs` `5f9xDKxYjbY` `76U8Y1XJ5CE` `8EuesH8mP8c` `9IygJEdu7Lg` `9OV-NYh2TAs` `ANB19+6-3fg` `BBoN-+1fjTA` `E0CTYxeKBnw` `JFt2-LCxt4Y` `KJTzMXmYY+U` `MRwiBFUbp1A` `RQfqM1BZuoc` `TIdDZeVUTJ4` `WU4eHoqbTKg` `XFQNeE+EwJU` `Z-IQIsCmGnQ` `b+v7BB12y5I` `d-chdeX3Qmc` `egm8uuznnW4` `enuMll33T24` `iLnckwH2WBQ` `jxC6X62V4Yw` `s+xL+l2aMsg` `tnym874g8jE` `veRySWMcttw` `wi2nosL6l1k` `yOUuI64kBuc` |
| libc | title | `-9SIhUr4Iuo` `0WMHDb5Dt94` `0hlfW1O4Aa4` `0nV21JjYCH8` `1D0H2KNjshE` `1Pk0qZQGeWo` `1t1-JoZ0sZQ` `1uJgoVq3bQU` `24m4Z4bUaoY` `2HnmKiLmV6s` `2vDqwBlpF-o` `3+UPM-9E6xY` `3GPpjQdAMTw` `3QIPIh-GDjw` `3m2ro+Di+Ck` `5OqszGpy7Mg` `5TjaJwkLWxE` `5Xa2ACNECdo` `5bBacGLyLOs` `7Ly52zaL44Q` `88Vv-AzHVj8` `8u8lPzUEq+U` `8zsu04XNsZ4` `9LCjpWyQ5Zc` `9nf8joUTSaQ` `9rAeANT2tyE` `AEJdIVZTEmo` `AV6ipCNa4Rw` `BKSCW2bCACA` `C6gWCWJKM+U` `Cj+Fw5q1tUo` `CjQROLB88a4` `EH-x713A99c` `EiMkgQsOfU0` `GZWjF-YIFFk` `GlelR9EEeck` `H+8UBOwfScI` `H4fcpQOpc08` `H8AprKeZtNg` `HNnWdT43ues` `HUbZmOnT-Dg` `JBcgYuW8lPU` `K+gcnFFJKVc` `MELi-cKqWq0` `MpxhMh8QFro` `NFLs+dRJGNg` `NU-T4QowTNA` `NVadfnzQhHQ` `NesIgTmfF0Q` `Nmtr628eA3A` `OXmauLdQ8kY` `Q2V+iqvjgC0` `Q8pvJimUWis` `QI-x0SL8jhw` `QW2jL1J5rwY` `QaTrhMKUT18` `Qazy8LmXTvw` `QxqK-IdpumU` `RQXLbdT2lc4` `RePA3bDBJqo` `SRI6S9B+-a4` `T7uyNqP7vQA` `Uq5K8tl8I9U` `VOBg+iNwB-4` `VPbJwTCgME0` `VmqsS6auJzo` `WDpobjImAb4` `WkkeywLJcgU` `Y5DhuDKGlnQ` `YNzNkJzYqEg` `ZE6RNL+eLbk` `cpCOXWMgha0` `dhK16CKwhQg` `dnaeGXbjP6E` `eS+MVq+Lltw` `eT2UsmTewbU` `enqPGLfmVNU` `fffwELXNVFA` `fiiNDnNBKVY` `gNQ1V2vfXDE` `gQX+4GDQjpM` `hEQ2Yi4PJXA` `hqi8yMOCmG0` `hsi9drzHR2k` `iPBqs+YUUFw` `kALvdgEv5ME` `kDZvoVssCgQ` `kHg45qPC6f0` `kn0yiYeExgA` `lA94ZgT+vMM` `lKEN2IebgJ0` `lbB+UlZqVG0` `lhpd6Wk6ccs` `oVkZ8W8-Q8A` `ozMAr28BwSY` `p6LrHjIQMdk` `pDBDcY6uLSA` `pKwslsMUmSk` `pNtJdE3x49E` `pXvbDfchu6k` `q+9E0X3aWpU` `q0F6yS-rCms` `rQFVBXp-Cxg` `rcQCUr0EaRU` `rtV7-jWC6Yg` `sUP1hBaouOw` `stv1S3BKfgw` `tIhsqj0qsFE` `tQIo+GIPklo` `tcVi5SivF7Q` `uodLYyUip20` `weDug8QD-lE` `wuAQt-j+p4o` `xENtRue8dpI` `xEszJVGpybs` `xeYO4u7uyJ0` `zS94yyJRSUs` |
| libSceAudioOut | ported | `wVwPU50pS1c` |
| libSceContentDelete | ported | `5XLSih32qHA` |
| libSceContentExport | ported | `+KDWny9Y-6k` |
| libSceContentSearch | ported | `1xSZodB2geA` |
| libSceNet | ported | `9wO9XrMsNhc` `beRjXBn-z+o` `kJlYH5uMAWI` |
| libSceNpEntitlementAccess | ported | `IQtb-TaIjSM` |
| libScePad | ported | `6ncge5+l5Qs` `fCWdlnmB1Ks` |
| libSceSysmodule | ported | `eR2bZFAAU0Q` `fMP5NHUOaMk` `g8cM39EUZ6o` |
| libSceAmpr | bc5-stub | `EDq5bqCqYpA` `Qs1xtplKo0U` `pvUFDOHilnE` |
| libSceGameLiveStreaming | bc5-stub | `9yK6Fk8mKOQ` `kvYEw2lBndk` |
| libSceJson2 | bc5-stub | `Cxwy7wHq4J0` `OcAgPxcq5Vk` `PR5k1penBLM` `RujUxbr3haM` |
| libSceNpCppWebApi | bc5-stub | `52AlYvq+dmk` `8x++mBOUeso` |
| libSceNpGameIntent | bc5-stub | `0HBYxYAjmf0` `m87BHxt-H60` |
| libSceNpTrophy2 | bc5-stub | `bIDov3wBu5Q` `d8P11CI40KE` `fYapWA9xVmA` `sysY2FHYff4` |
| libSceNpUniversalDataSystem | bc5-stub | `47UAEuQl+iI` `AUIHb7jUX3I` `CzkKf7ahIyU` `jZCqWFgMehE` `tpFJ8LIKvPw` `wB7IWzGp2v0` |
| libSceNpWebApi2 | bc5-stub | `9X9+cneTGUU` `QafxeZM3WK4` `bEvXpcEk200` |
| libSceSaveData_native | bc5-stub | `lJUQuaKqoKY` |
| libSceShare | bc5-stub | `0IL1keINExQ` `KnsfHKmZqFA` `Sygnk9dr5WQ` `nBDD66kiFW8` |
| libSceSharePlay | bc5-stub | `UaLjloJinow` `isruqthpYcw` |
| libSceSystemService | bc5-stub | `8Lo6Zv94aho` `Q3utJvma4Mo` `Vo5V8KAwCmk` `XbbJC3E+L5M` |
| libSceTextToSpeech2 | bc5-stub | `08JSg9p6bgQ` `2jiIxUmcsGo` |
| libSceUserService | bc5-stub | `j3YMu1MVNNo` |
| libSceWebBrowserDialog | bc5-stub | `jqb7HntFQFc` `ocHtyBwHfys` |
| libSceAppContent | missing | `5bvvbUSiFs4` `7gxh+5QubhY` `ZiATpP9gEkA` |
| libSceCoredump | missing | `32KQRUK13kI` `DoKHmUw1yiQ` `dei8oUx6DbU` |
| libSceNpCommerce | missing | `DHmwsa6S8Tc` `dsqCVsNM0Zg` |
| libSceNpEntitlementAccess | missing | `69u+XqsoNd0` `eOxGbG3sPb0` `y7JD1gfwyfA` |
| libSceNpManager | missing | `-Rjp3-YViXc` |
| libSceTextToSpeech2 | missing | `8ntsRd07EQA` `SoWHuVW0gpU` `UOjiprYwVNw` `X0HZNbSiqyg` `t4e879M-cSw` |
| libSceVideoOut | missing | `T0ynQY3mH-0` `WkYtyOg30do` `pA8xxaySl7A` |

#### libSceAgcDriver.sprx (52 imports)

| library | class | NIDs |
|---|---|---|
| libSceLibcInternal | bc5 | `2sWzhYqFH4E` `8zTFvBIAIN8` `H2e8t5ScQGc` `Q3VBxCXhUHs` `YQ0navp+YIc` `ZT4ODD2Ts9o` `hcuQgD53UxM` |
| libSceVideoOut | bc5 | `7VSZJxxcTL8` `OcQybQejHEY` `j8xl+92A0q4` |
| libkernel | bc5 | `2Of0f+3mhhE` `9BcDykPmo1I` `9UK1vLZQft4` `BPE9s9vQQXo` `D4yla3vx4tY` `DGMG3JshrZU` `G-MYv5erXaU` `NcaWUxfMNIQ` `Ou3iL1abvng` `PfccT7qURYE` `RW-GEfpnsqg` `WB66evu8bsU` `bY-PO6JhzhQ` `cmo1RIYva9o` `f7uOxY9mM1U` `fgxnMeTNUtY` `kc+LEEIYakc` `kwGyyjohI50` `pO96TwzOm5E` `rTXw65xmLIA` `tn3VlD0hG60` `vSMAm3cxYTY` `wuCroIGjt2g` |
| libSceLibcInternal | title | `3BytPOQgVKc` `H8AprKeZtNg` `MpxhMh8QFro` `NFLs+dRJGNg` `SfQIZcqvvms` `fJnpuVVBbKk` `fffwELXNVFA` `gQX+4GDQjpM` `ozMAr28BwSY` `tIhsqj0qsFE` `tQIo+GIPklo` `z+P+xCnWLBk` |
| libkernel | ported | `HoLVWNanBBc` `OMDRKKAZ8I4` |
| libkernel | bc5-stub | `-W4xI5aVI8w` `0vTn5IDMU9A` `LzoM-wVLJDE` `WslcK1FQcGI` `kg4x8Prhfxw` |

#### libSceAgc.sprx (88 imports)

| library | class | NIDs |
|---|---|---|
| libSceLibcInternal | bc5 | `+P6FRGH4LfA` `8zTFvBIAIN8` `H2e8t5ScQGc` `Q3VBxCXhUHs` `YQ0navp+YIc` `ZT4ODD2Ts9o` `eLdDw6l0-bU` `hcuQgD53UxM` `j4ViWNHEgww` `wLlFkwG9UcQ` |
| libSceRegMgr | bc5 | `dKeshzt29G4` |
| libkernel | bc5 | `-2IRUCO--PM` `1G3lF1Gg1k8` `1j3S3n-tTW4` `2Of0f+3mhhE` `3qxgM4ezETA` `45Yurf7lZmU` `4wSze92BhLI` `62KCwEMmzcM` `6UgtwV+0zb4` `6c3rCVE-fTU` `9BcDykPmo1I` `9UK1vLZQft4` `BpFoboUJoZU` `D4yla3vx4tY` `DzES9hQF4f4` `G-MYv5erXaU` `IOnSvHzqu6A` `JTvBflhYazQ` `L-Q3LEjIbgA` `MBuItvba6z8` `NNtFaKJbPt0` `Ou3iL1abvng` `UK2Tl2DWUns` `UTXzJbWhhTE` `cmo1RIYva9o` `d0vezuPZxtg` `f7uOxY9mM1U` `fTx66l5iWIA` `gO98NioN5FM` `nsYoNRywwNg` `pO96TwzOm5E` `rTXw65xmLIA` `rVjRvHJ0X6c` `tn3VlD0hG60` `vSMAm3cxYTY` `wW+k21cmbwQ` |
| libSceAgcDriver | fakelib | `+ADiO6FQvEA` `+b34-CLWc0s` `-vc-xL+G8u0` `0MtUJ3BpGhE` `2PrsbRYyZi4` `AU87qNukGi4` `HMnVBVUyajk` `KtIXf8La96k` `LEnn-4ARRJM` `SFB48L57OKQ` `UM8rn9hRWrY` `UM9b9NunSrE` `Um-jkyDy9rI` `VhLnEiTuuWo` `WNyjOWq8-Vk` `aCfbPzyjU90` `cwbxjPSJ7WQ` `gSRnr79F8tQ` `gyVTZWyySpM` `i6bfTi13ApA` `k8rLr8nq-hE` `kAPt2J4U3v8` `lYz7vbL4W4A` `nR6xhiFsOoc` `oFb2hMcoJa4` `u8BkdHb1+Po` `xDPdCurOujQ` `yuO+lNrj+Do` `zmw2uVSEj94` |
| libSceLibcInternal | title | `3GPpjQdAMTw` `5TjaJwkLWxE` `5bBacGLyLOs` `9rAeANT2tyE` |
| libkernel | ported | `HoLVWNanBBc` |
| libSceSysmodule | bc5-stub | `39iV5E1HoCk` `CU8m+Qs+HN4` |
| libkernel | bc5-stub | `+xy9ORMbd8U` `0vTn5IDMU9A` `1yca4VvfcNA` `GGeRJk1XdWc` `dkBx0YqFQ+Y` |

#### libScePsml.sprx (311 imports)

| library | class | NIDs |
|---|---|---|
| libSceLibcInternal | bc5 | `+P6FRGH4LfA` `2sWzhYqFH4E` `8zTFvBIAIN8` `H2e8t5ScQGc` `L1SBTkC+Cvw` `MUjC4lbHrK4` `Q3VBxCXhUHs` `YQ0navp+YIc` `ZT4ODD2Ts9o` `aesyjrHVWy4` `eLdDw6l0-bU` `hcuQgD53UxM` `j4ViWNHEgww` |
| libSceVideoOut | bc5 | `PjS5uASwcV8` |
| libkernel | bc5 | `1jfXLRVzisc` `23CPPI1tyBY` `45Yurf7lZmU` `4R6-OvI2cEA` `57ZK+ODEXWY` `6UgtwV+0zb4` `D0OdFMjp46I` `F6e0kwo4cnk` `JGfTMBOdUJo` `NcaWUxfMNIQ` `Ou3iL1abvng` `YkwlupG-S4E` `aML18Z0J0t0` `cQke9UuBQOk` `d0vezuPZxtg` `f7uOxY9mM1U` `fzyMKs9kim0` `gO98NioN5FM` `kBJzF8x4SyE` `mJ7aghmgvfc` `onNY9Byn-W8` `vSMAm3cxYTY` `vz+pg2zdopI` |
| libSceAgc | fakelib | `+kSrjIVxKFE` `+u6dKSLWM2o` `-HOOCn0JY48` `-KRzWekV120` `-RnpfpxIhec` `-vnlTPPXPrw` `03RZmELWWzw` `0ZOG0jc9nRg` `0fWWK5uG9rQ` `0o3VDdtA6nM` `1-gUn1PI4Sw` `1DeUNpRIDDA` `1q1titRBL6o` `1rZSWUv1IRc` `1tB0xkLNjcw` `23LRUSvYu1M` `2JtWUUiYBXs` `2ccJz9LQI+w` `3KDcnM3lrcU` `3ZWa3AoyWZQ` `43WJ08sSugE` `57labkp+rSQ` `6DFuRKT4C9w` `6ee9Hd3EWXQ` `6lNcCp+fxi4` `6mFxkVqdmbQ` `6nths4DHNrs` `7Wa3aeJgeVU` `7nOoijNPvEU` `7toV+elXqNM` `8Kly1JrJUlw` `8N2tmT3jmC8` `9S4noWrUI0s` `AFIh8SQkYlQ` `Abendgtz+3o` `B+aG9DUnTKA` `BIPexNBSGog` `BYcSvEsINWU` `BfBDZGbti7A` `C4l9fB17t8w` `CbQh3DKMSno` `CtB+A9-VxO0` `D9sr1xGUriE` `DwICrVxerkY` `EJBA4dbmvfg` `F8NLhWvFemI` `FcgdDM3MB+k` `FneFypEDRgY` `FuVbkyKlf+s` `G0jrLdvEqDw` `GBCh3zCihoU` `GPbUp9jXQa8` `GXBlM-ekzrI` `H6vHS5cidSA` `H7uZqCoNuWk` `ICkECTBxrMw` `Ikfdt-rIqCE` `IxYiarKlXxM` `J8YCgfKAMQs` `JOWmDrl+j20` `JrtiDtKeS38` `K2mciNVxUCE` `KT-hTp-Ch14` `KjPeVduz6jU` `LFSPFmGc9Hg` `LHFXRrlTPD8` `Lkf86B98qPc` `LtTouSCZjHM` `M0ttm8h7SKA` `MDLD5Ly94Xk` `MMlmJAL7N5w` `MWiElSNE8j8` `MlEw1feXcjg` `N7M3+N-sBCw` `NKIzURsgV7I` `ORWsxIbk4TE` `P1CugZ99Uzc` `PxKWV2fVAps` `QIXCsbipds0` `QhCbS4X9Rl8` `QhPDD513V0w` `Qrj4c+61z4A` `Rlx+bykm0r0` `RmaJwLtc8rY` `T6xuVw0KUJo` `T9fjQIINoeE` `TGEZzUWLbrc` `TRO721eVt4g` `UQGTw4xRlcM` `UZbQjYAwwXM` `V++UgBtQhn0` `VEGu4dixjUg` `VmW0Tdpy420` `W0WEyog0f74` `WmAc2MEj6Io` `WrdP9Zxx3lQ` `XKKuA6VkSRc` `XN+Iuu7XsM8` `Y-5vneiBtzk` `Y3ymLfZ1384` `YUeqkyT7mEQ` `YWTKOju587o` `Yw0jKSqop+E` `ZvwO9euwYzc` `aJf+j5yntiU` `aP1Ki9G3++4` `b-oySn+G2tE` `b5u0Jzm8TF8` `bbFueFP+J4k` `bxGoVxpdSPQ` `cFazmnXpJOE` `ca4KPvp0qLQ` `cdDRpqcFGbU` `cpCILPya5Zk` `cxPZ4Wgvdj8` `d-6uF9sZDIU` `d4NZIlguzv0` `da1Sm8-QDoU` `dbOlWdppb4o` `dolOmWH+huQ` `e1DFTg+Sd8U` `eAy8eGNsCuU` `eCjKaqeeQ5s` `eWaWyFegzgQ` `eZ4+17OQz4Q` `ebixW91gpPw` `ewobAQeMo5k` `f3dg2CSgRKY` `fPSCdQxgpSw` `fRG-JOH5+sI` `fd5Bp5tGTgo` `gQkqkLttcpw` `hEK26Wdny6s` `hFQ9pUxoLQ4` `hL7C0IRpWZI` `hcIxS8pmXF4` `htn36gPnBk4` `hvUfkUIQcOE` `i1jyy49AjXU` `idlaArvdXEs` `j3EtxFkSIhQ` `j4emHHndCPY` `jt3pl7EN17o` `k-JpyR2dYAM` `k3GhuSNmBLU` `kUlvghKs-mA` `l4fM9K-Lyks` `mR9j7+SfM34` `mStuvI0zOtc` `mljzuGDZRQ4` `ms1xVoZ-Vwc` `n2fD4A+pb+g` `n485EBnIWmk` `n8vgpaQg6dA` `nCUgItdN2ms` `nNlUtdDDvZ0` `opR1JeJZCBU` `ou16V5hh5sg` `oz6zQq1JwCE` `ozKzBP4aki4` `p9tI+yTvx68` `pFLArOT53+w` `pYoKs3lPy88` `pxx-GoOSdw4` `q4VuU-QsLOE` `q88lQ+GP5Yk` `qMlfB1ZhMDc` `qj7QZpgr9Uw` `qyM2bxYFPAk` `qzMN2XKGA4k` `r98I08t+LOg` `rP5xLdOf26k` `rUuVjyR+Rd4` `rVOmPz2RBlg` `s+VGAMDQ0AQ` `szG7hz2yEhA` `t1vNu082-jM` `t7PlZ9nt5Lc` `tSBxhAPyytQ` `tmy-+rBpspY` `u2T2DiA5hRI` `uZW-mqsxkrM` `vLrBL8DQiz8` `vRoArM9zaIk` `vcmNN+AAXnY` `vieBRwlh1Lw` `vuSXe69VILM` `w1KFAHVqpaU` `w4-d0n60hdo` `w6Dj1VJt5qY` `w8HVkEeXPv8` `wRbq6ZjNop4` `whb1RL7K4Ss` `wr23dPKyWc0` `xAeBOa0A3kk` `xSAR0LTcRKM` `y5K5tPktiL8` `yUBESvCCJ4I` `yheJGN-ay+A` `ypVBz4uPKcQ` `z2duB-hHQSM` `zARR5aCmkoY` `zfcxg-ewMK8` `zg6u-N6Otxs` `ziVA3whp3p4` |
| libSceAgcDriver | fakelib | `-vc-xL+G8u0` `5l3IfCFJxBs` `AOLcoIkQDgM` `F0Y42t-3e18` `F0ZXt5q0ZTA` `LepGrgk77sM` `M9yBzRKkjPc` `NghWEUXp1qM` `SCoAN5fYlUM` `U9ueyEhSkF4` `VOMSpd9+vxU` `VhLnEiTuuWo` `W5z4eZrjEas` `X-Nm5KLREeg` `ZLJk9r2+2Aw` `emP3ckeS2uo` `gtvWv7DEKD4` `ls4jfY576lw` `mQfUoU5-d1g` `mXn+K9E-wOA` `pWLG7WOpVcw` `rI9lNAXPMIw` `uJziRsODk1c` |
| libSceLibcInternal | title | `0hlfW1O4Aa4` `1D0H2KNjshE` `2X5agFjKxMc` `3-zCDXatSU4` `3GPpjQdAMTw` `5TjaJwkLWxE` `9nf8joUTSaQ` `9rAeANT2tyE` `H8AprKeZtNg` `MLWl90SFWNE` `MpxhMh8QFro` `NFLs+dRJGNg` `NL836gOLANs` `Q2V+iqvjgC0` `Q8pvJimUWis` `YNzNkJzYqEg` `YZk9sHO0yNg` `Z+vcX3rnECg` `ZE6RNL+eLbk` `dhK16CKwhQg` `fJnpuVVBbKk` `fffwELXNVFA` `gQX+4GDQjpM` `h8GwqPFbu6I` `hsi9drzHR2k` `kA-TdiOCsaY` `kALvdgEv5ME` `kn0yiYeExgA` `lA94ZgT+vMM` `lYDzBVE5mZs` `lbB+UlZqVG0` `q0F6yS-rCms` `rDMyAf1Jhug` `rQFVBXp-Cxg` `tIhsqj0qsFE` `tyHd3P7oDrU` `uodLYyUip20` `wuAQt-j+p4o` `xEszJVGpybs` |
| libkernel | ported | `HoLVWNanBBc` `g0VTBxfJyu0` |
| libSceVideoOut | bc5-stub | `Ygv0S+Hi+hA` `fYWVVDKZOCk` |
| libkernel | bc5-stub | `GGeRJk1XdWc` `dkBx0YqFQ+Y` |
| libSceAgcDriver | missing | `JQc0956gCf0` |

#### libc.prx (117 imports)

| library | class | NIDs |
|---|---|---|
| libSceLibcInternalExt | bc5 | `EHsF2i9FXPM` `NWtTN10cJzE` |
| libSceSysmodule | bc5 | `4fU5yvOkVG4` |
| libkernel | bc5 | `+BzXYkqYeLE` `+L98PIbGttk` `-YTW+qXc3CQ` `-o5uEDpN+oY` `0Cq8ipKr9n0` `0NTHN1NKONI` `1-LFLmRFxxM` `14bOACANTBo` `1G3lF1Gg1k8` `2Of0f+3mhhE` `2Tb92quprl0` `2Z+PpY6CaJg` `3PtV6p3QNX4` `3k6kx-zOOSQ` `3kg7rT0NQIs` `4J2sUJmuHZQ` `4qGrR6eoP9Y` `52NcYU9+lEo` `62KCwEMmzcM` `6ULAa0fq4jA` `6UgtwV+0zb4` `6Z83sYWFlA8` `6c3rCVE-fTU` `7H0iTOciTLo` `8+s5BzZjxSg` `959qrazPIrg` `9BcDykPmo1I` `9UK1vLZQft4` `AUXVxWeJU-A` `BB+kb08Tl9A` `BmMjYxmew1w` `DRuBt2pvICk` `DzES9hQF4f4` `EgmLo6EWgso` `F8bUHwAG284` `FXPWHNk8Of0` `Fjc4-n1+y2g` `FxVZqBAA7ks` `How7B8Oet6k` `IWIBBdTHit4` `IafI2PxcPnQ` `JGgj7Uvrl+A` `JaRMy+QcpeU` `NNtFaKJbPt0` `NhpspxdjEKU` `Op8TBGY5KHg` `Ou3iL1abvng` `Ox9i0c7L5w0` `Oy6IpwgtYOk` `PrdHuuDekhY` `QBi7HCK03hw` `QvsZxomvUHs` `RpQJJVKTiFM` `T72hz6ffq08` `UK2Tl2DWUns` `UTXzJbWhhTE` `VADc3MNQ3cM` `VAzswvTOCzI` `WKAXJ4XBPQ4` `WhCc1w3EhSI` `WlyEA-sLDf0` `XD3mDeybCnk` `aI+OeCz8xrQ` `adh--6nIqTk` `bIHoZCTomsI` `bnZxYgAFeA0` `c7ZnT7V1B98` `cQke9UuBQOk` `cmo1RIYva9o` `djxxOmW6-aw` `eV9wAD2riIA` `eXbUSpEaTsA` `ejekcaNQNq0` `eoht7mQOCmo` `f7KBOafysXo` `f7uOxY9mM1U` `fgIsQ10xYVA` `g+PZd2hiacg` `geDaqgH9lTg` `hHlZQUnlxSM` `iGjsr1WAtI0` `iMp8QpE+XO4` `iPtZRWICjrM` `j2AIqSqJP0w` `jh+8XiK4LeE` `kDh-NfxgMtE` `lLMT9vJAck0` `mkx2fVhNMsg` `mqdNorrB+gI` `n88vx3C5nW8` `nsYoNRywwNg` `onNY9Byn-W8` `p5EcQeEeJAE` `pB-yGZ2nQ9o` `py6L8jiVAN8` `rNhWz+lvOMU` `sIlRvQqsN2Y` `smWEktiyyG0` `tn3VlD0hG60` `upoVrzMHFeE` `vNe1w4diLCs` `x1X76arYMxU` `yS8U2TGCe1A` |
| libkernel | ported | `6xVpy0Fdq+I` `OMDRKKAZ8I4` `cfwBSQyr5Ys` `zE-wXIZjLoM` |
| libSceLibcInternalExt | bc5-stub | `al3JzFI9MQ0` |
| libkernel | bc5-stub | `8OnWXlgQlvo` `Tz4RNUCBbGI` `crb5j7mkk1c` `kbw4UHHSYy0` |
| libkernel | missing | `04AjkP0jO9U` `04AjkP0jO9U` |

#### libSceNpCppWebApi.prx (95 imports)

| library | class | NIDs |
|---|---|---|
| libSceHttp | bc5 | `YuOW3dDAKYc` |
| libSceJson2 | bc5 | `-NxEk7XLkDY` `0lLK8+kDqmE` `3qrge7L-AU4` `3xUXnmUkXfo` `4zrm6VrgIAw` `5JmzZt8twAo` `9KUZFjI1IxA` `DIxvoy7Ngvk` `ERuf9y0DY84` `EUH+EmT-v9E` `HwDt5lD9Bfo` `IKQimvG9Wqs` `IlsmvBtMkak` `L1KAkYWml-M` `OJPTonqdg0I` `ONT8As5R1ug` `R7FDWtcN6f8` `S5JxQnoGF3E` `SHtAad20YYM` `UeuWT+yNdCQ` `WTtYf+cNnXI` `XlWbvieLj2M` `a+W7HHlwpBs` `b9V6fmppLXY` `bAM9Qwofus0` `cG1VE2HMl6c` `cn9svYGWKDQ` `epJ6x2LV0kU` `nM5XqdeXFPw` `oH8aBmLU+fc` `qBMjqyBn3OM` `qSmqLXXCPas` `rQGJeNjOuUk` `sOmU4vnx3s0` `urOpESTBZmo` `zQtLRTqceMY` `zTwZdI8AZ5Y` |
| libSceLibcInternal | bc5 | `6sJWiWSRuqk` `8zTFvBIAIN8` `H2e8t5ScQGc` `L1SBTkC+Cvw` `Ovb2dSJOAuE` `Q3VBxCXhUHs` `ZT4ODD2Ts9o` `aesyjrHVWy4` `eLdDw6l0-bU` `hcuQgD53UxM` `j4ViWNHEgww` `tsvEmnenz48` `viiwFMaNamA` `zlfEH8FmyUA` |
| libSceNpWebApi2 | bc5 | `3EI-OSJ65Xc` `HwP3aM+c85c` `OOY9+ObfKec` `hksbskNToEA` `lQOCF84lvzw` `vvzWO-DvG1s` `zpiPsH7dbFQ` |
| libSceRtc | bc5 | `99bMGglFW3I` `WJ3rqFwymew` |
| libkernel | bc5 | `1jfXLRVzisc` `2Of0f+3mhhE` `2Tb92quprl0` `3qxgM4ezETA` `62KCwEMmzcM` `6UgtwV+0zb4` `9UK1vLZQft4` `DzES9hQF4f4` `F8bUHwAG284` `JGgj7Uvrl+A` `Ou3iL1abvng` `UTXzJbWhhTE` `WKAXJ4XBPQ4` `cQke9UuBQOk` `cmo1RIYva9o` `f7uOxY9mM1U` `g+PZd2hiacg` `iMp8QpE+XO4` `kDh-NfxgMtE` `mL8NDH86iQI` `nsYoNRywwNg` `onNY9Byn-W8` `smWEktiyyG0` `tn3VlD0hG60` |
| libSceLibcInternal | title | `-hn1tcVHq5Q` `OJjm-QOIHlI` `Vla-Z+eXlxo` `W6SiVSiCDtI` `gigoVHZvVPE` `kHg45qPC6f0` `mfHdJTIvhuo` `z+P+xCnWLBk` `zr094EQ39Ww` |
| libSceNpWebApi2 | bc5-stub | `egOOvrnF6mI` |

| class | imports | distinct NIDs |
|---|---|---|
| bc5 | 726 | 564 |
| fakelib | 351 | 269 |
| title | 213 | 171 |
| ported | 22 | 19 |
| bc5-stub | 64 | 61 |
| missing | 23 | 22 |
| all | 1399 | 1106 |
