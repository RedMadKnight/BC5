# BC5

**A PlayStation 5 emulator for the AMD BC-250, on Linux.**

The BC-250 is a small board AMD made for cryptocurrency mining. Its chip has the same building blocks as the PS5's: an 8-core Zen 2 CPU, a GPU that runs the same shader code as the console's (`gfx1013`, "Cyan Skillfish"), and 16 GB of fast GDDR6 memory that both share. BC5 uses that likeness to run PS5 games on it.

PC emulators have to translate a console's graphics for a different GPU. BC5 does not: the game's own graphics commands and shaders go straight to the BC-250's GPU. The rest of the console (system libraries, files, sound, controller) is rewritten inside the emulator. No PS5 firmware is needed. The flip side: BC5 runs on the BC-250 only. The games' shaders use instructions that no graphics card you can buy for a PC has in this combination.

<sub>Sources: [HANDOFF](docs/HANDOFF.md) F1, F13, F63, D13 and [ADR 0012](docs/decisions/0012-no-firmware-hle-host.md).</sub>

## How to start

From a BC-250 with nothing on it to the lean emulator, the build meant for playing, in one script.

**You need:**

- **The board:** an AMD BC-250 with the community CPU and GPU unlocks (16 threads, 40 CUs) and the BIOS's dynamic VRAM split at 512 MiB. The [Build](#build) section has the details.
- **The system:** [Bazzite](https://bazzite.gg/) with its KDE desktop, which is what BC5 is developed on. Another Fedora-based Linux should work if its Mesa knows `gfx1013`: the build toolchain takes its headers from the Fedora RPMs matching the installed libraries (`tools/scripts/bc5-toolchain.sh`).
- **Space and network:** about 15 GB free and a network connection for the first install. The lean install itself takes about 3 GB; your games come on top.
- **A controller:** a DualSense on USB, or a DualShock 4.
- **Your own games,** dumped on your own PS5: a `.ffpfsc` image or a `.pkg`. No module from another game's dump is needed: BC5 has its own clean-room re-creations of the firmware system modules `libSceAgc`, `libSceAgcDriver` and `libScePsml` (all exports of the originals: 258, 177 and 92, with their provenance record in [`backend/src/reimpl/PROVENANCE.md`](backend/src/reimpl/PROVENANCE.md)), and the dev box's shared builds load them by default (F916). A build made by the install script below has them too: `bc5-build.sh` applies both host patches (`backend/kytyplus-patches/series`) and refuses a KytyPlus tree whose diff is not the recorded one (`TREE-DIFF`, checked by `tools/scripts/kytyplus-tree.sh`). All 40 register-name tables are there: 16 ported from AnyPS5, the other 24 derived from them by rule (an earlier "gap" of 22 came from reading the old-API tables with the wrong entry size; [PROVENANCE](backend/src/reimpl/PROVENANCE.md)).

**Install:**

1. Get the repository:
   ```bash
   git clone https://github.com/RedMadKnight/BC5.git ~/src/bc5
   ```
2. Check the machine. This changes nothing:
   ```bash
   bash ~/src/bc5/tools/scripts/bc5-install.sh check
   ```
   BC5 needs two kernel arguments: `ttm.pages_limit=3407872`, so the GPU can hold 13 GiB of game memory, and `udmabuf.size_limit_mb=1024`. If the check reports them missing, add them, reboot, and run the check again:
   ```bash
   bash ~/src/bc5/tools/scripts/bc5-install.sh kargs
   ```
   On Bazzite this runs `rpm-ostree kargs` and asks for your password. On other systems it prints what to add.
3. Install:
   ```bash
   bash ~/src/bc5/tools/scripts/bc5-install.sh
   ```
   The script:
   - makes a private build toolchain in `~/bc5-toolchain` (`tools/scripts/bc5-toolchain.sh`: clang/lld 21.1.8, cmake, ninja, Rust, and the headers of your system's own libraries at their installed versions; about 2.5 GB downloaded once, every file checked against its publisher), so nothing is installed into the system;
   - builds the lean emulator and `bc5-mount` with it, on the system itself, from KytyPlus at its pinned commit plus this repository's two patches, and checks that both need only your system's own libraries (ADR 0015);
   - puts the launchers in `~/bc5-work`;
   - adds a **BC5 emulator (lean)** shortcut to the desktop and the application menu.

   On the BC-250 the first run took about 10 minutes on 2026-11-15, most of it the build; a slower connection adds to that. A later run updates the repository and rebuilds only what changed. A launcher you have edited is kept next to the new one as `*.bak-<time>`.
4. **Play.** Start *BC5 emulator (lean)*. Then either:
   - *File › Open game…* plays a `.ffpfsc` image or a `.pkg`, mounted read-only;
   - *File › Install game…* unpacks one into `~/bc5-data/games/` once, which makes later loads faster. Installed games are listed under *File › Installed games*. The install from this menu is new and has been tried less than *Open game*.

   On the dev box's shared builds no title needs a module pack for `libSceAgc`, `libSceAgcDriver` or `libScePsml` any more (F916); a build from this script needs none either: it applies every patch of the series.

While a game runs, the lean shortcut stops the Plasma panel and desktop to free memory, and starts them again when the game ends. *F1* or the pad's PS button opens the menu, and *F2* opens the settings (controls, resolution). Before you play, read [Run](#run): a bad command buffer can hang the GPU or restart the machine. `BC5_INSTALL_NORMAL=1` also builds the normal emulator, with its measurements and logs, and adds its shortcut. The header of [`bc5-install.sh`](tools/scripts/bc5-install.sh) lists every option.

### The whole box in one script: `bc5-setup.sh`

[`bc5-setup.sh`](tools/scripts/bc5-setup.sh) sets up a fresh BC-250 the way the dev box runs: both builds, the ten-ring kernel module, and every system setting. `bc5-install.sh` above covers only the user's side.

**Requirements:**
- an AMD BC-250 with the community CPU and GPU unlocks (16 threads);
- Bazzite with its KDE desktop and its OpenGamingCollective kernel (`*-ogc*.fc*`): the module is built from that kernel's source tag, with the image's own gcc and kernel-devel;
- about 20 GB free, a network connection and `sudo`.

The script stops with a message on another distribution, another kernel or another board. Nothing is layered into the system image.

**The one command** (as your own user, not root):

```bash
curl -fsSLO https://raw.githubusercontent.com/RedMadKnight/BC5/main/tools/scripts/bc5-setup.sh
bash bc5-setup.sh --dry-run    # prints every change with a diff; changes nothing
bash bc5-setup.sh              # does it; asks before the reboot
```

Run outside a clone, it clones this repository into `~/src/bc5` and continues from there. A new box needs two runs with a reboot after each:
1. The first run adds the kernel arguments, builds everything and installs the module. Pinned mode waits, because `bc5-pin` enables only when no new deployment is staged.
2. The second run enables pinned mode.

A run can be repeated at any time. Each file is compared first and written only when it differs, so an up-to-date box reports `ok` lines and changes nothing. After an image update, run it again: it rebuilds the module for the new kernel.

Options:
- `--skip` / `--only` take components (`kargs deps toolchain build driver system session launchers shortcuts recovery`).
- `--with-recovery` adds the dev box's recovery nets.
- `--rebuild` replaces emulator builds this script did not make. Without it, an existing shared build is left alone.
- `--help` lists everything.

**What it changes, and where each piece comes from:**

| Piece | Change | Source in the repository |
| --- | --- | --- |
| Kernel arguments | `ttm.pages_limit=3407872` (13 GiB GTT, D12), `udmabuf.size_limit_mb=1024` (F125); with recovery also `efi_pstore.pstore_disable=0` | `rpm-ostree kargs`, as `bc5-install.sh kargs` |
| Build toolchain | `~/bc5-toolchain`: clang, cmake, ninja, Rust, and -devel headers at the installed versions (about 2.5 GB, each file verified) | `tools/scripts/bc5-toolchain.sh` |
| Source and builds | `~/src/bc5`, `~/src/KytyPlus` at its pinned commit plus the patch series; normal and lean `kyty_emulator` and `bc5-mount` in `~/bc5-work`, checked against the host's libraries | `tools/scripts/bc5-build.sh`, `host-deps-check.sh` |
| Ten-ring module | `uupd.timer` off; module built for the running kernel, installed into `/var/lib/bc5-pin`, units `bc5-pin` and `bc5-pin-health`, pinned mode on (`compute_pin=1 num_kcq=11`, then `bc5_vm_nohole=3`) | `tools/scripts/bc5-driver/bc5-driver.sh`, its `kit/` (from exp 0443), `bc5-pin/` |
| udmabuf | `/etc/modules-load.d/bc5-udmabuf.conf`, and `/etc/udev/rules.d/70-bc5-udmabuf.rules` (uaccess). Each is skipped when the system already has one. | ADR 0006 |
| Locked memory | `/etc/security/limits.d/90-bc5-memlock.conf` (2 GiB), when the limit is lower | `bc5-install.sh`'s check |
| rtkit | `/etc/systemd/system/rtkit-daemon.service.d/bc5-limits.conf` (`--threads-per-user-max=64 --actions-per-burst-max=100`) | F856 |
| Swap | `/var/swap/swapfile`, 6 GiB on a btrfs subvolume, priority 150 (above zram), plus a line in `/etc/fstab` with `nofail` | the dev box, 2026-12-02 |
| Autologin | `/etc/plasmalogin.conf.d/90-bc5-autologin.conf` for your user; `99-plasma-setup.conf` moved aside | `tools/scripts/autologin-setup` |
| Play session | `/usr/local/bin/bc5-session-select` and `bc5-play-session`, `/usr/local/share/wayland-sessions/bc5play.desktop`, `/etc/sudoers.d/bc5-session-select`, `/etc/plasmalogin.conf.d/91-bc5-play.conf`, `bc5-play-fallback.service` | `tools/scripts/play448` (from exp 0448's kit) |
| Launchers | `~/bc5-work/`: `play-any.sh`, `play-title.sh`, `lean-session.sh`, `pad-volume.sh`, `play-switch.sh`; `bc5-run.env` and `input.cfg` only when missing (an existing `bc5-run.env` is kept, and the template goes beside it as `.new`); empty `~/bc5-data` folders (mode 700) | `tools/scripts/launchers`, `tools/scripts/play448` |
| Shortcuts | exactly two on the desktop, *BC5 emulator* and *BC5 emulator (lean)*, running `play-switch.sh normal` or `lean` | `tools/scripts/play448` |
| Recovery (`--with-recovery`) | hardware watchdog and panic reboot, `bc5-gpu-watch.service`, `bc5-pstore-copy.service` | `tools/scripts/{watchdog,gpu-watch,pstore}-setup` |

Autologin means anyone at the box's keyboard gets the desktop without a password.

The script never fetches, reads or changes games, packages or saves. It creates only empty folders under `~/bc5-data`.

**Undo:** `bash ~/src/bc5/tools/scripts/bc5-setup.sh --undo` (add `--dry-run` to see it first).
- The first time the script changes or removes a file, it keeps the original: user files under `~/.local/state/bc5-setup/backup`, system files under `/var/lib/bc5-setup/backup`.
- Undo restores those originals and deletes the system files the script created. User files it created (launchers, settings, shortcuts) are moved to `~/.local/state/bc5-setup/undone-<time>/`, never deleted. It also reverses its other steps: kernel arguments, `uupd.timer`, `bc5-pin uninstall`, the swap file, enabled units.
- It does not remove the clones, the toolchain or the builds; it lists them for deleting by hand.
- A reboot after the undo brings back the stock driver and the old kernel arguments.
- Log of every run: `~/.local/state/bc5-setup/logs/`.

**What it cannot do by itself:**
- the board's BIOS settings and the CPU and GPU unlocks;
- your games and saves: dump them on your own PS5, then use *File › Open game* or *Install game*;
- pairing the controller;
- the dev box's own extras, which are not in this repository:
  - the devcoredump copier;
  - the keep-awake unit;
  - the NAS mount;
  - the switched-off desktop autostarts and on-screen keyboard.

### What it can do today

- **The first title is fully playable**, at about 60 fps in its first level, with the DualSense's motion, haptics and adaptive triggers, and with saves. Since 2026-12-04 it plays again on the shared builds: the hang on the ten-ring path was the emulator's own memory-mapping updates holding the GPU (F948).
- **The second title plays** from its menus through the opening into gameplay, with sound, saves and pause, with its ray-traced reflections switched on and, since 2026-10-23, with the DualSense's haptics (rumble with a DualShock 4). Since 2026-12-04 its rare mid-game GPU hang (about one run in six on the builds of 12-03) is gone: the emulator now lets the GPU start a frame's work only once the game's submit call has returned, as on the console (F951). In October it ran at about 37 fps through an 18-minute session, with the maintainer's verdict "fully playable, minimal stutter" (F277); at his later save the scripted route runs at 25–26 fps with ray tracing on (2026-11-13, F832, F834). Until 2026-11-22 ray tracing could be switched off live in the emulator's menu (since 2026-10-24; about 48 fps in a 10-minute session in October, without reflections, F338); the switch was a per-title workaround with that title's program addresses and was removed, so ray tracing is always on, as on the console (F907). The title was off the dev box from 2026-11-21; in the night of 2026-11-23/24 it was brought back for a regression test and still runs on the current shared builds, on a scripted scene and a 900-second fight test, with BC5's own graphics modules (F919). Since 2026-11-24 it runs straight from its package on a network share, with no copy on the box's drive (a function run, no frame-rate claim; F920).
- **Loading is quick again:** the first title reaches its first logo about 12 s after a cold start (it was 33–50 s while the dev box's drive was nearly full). Since 2026-11-13 the second title's start screen answers about 7 s sooner and its save loads about 4 s sooner: the host had been letting the kernel read ahead of every file read, twice the data the game asked for (F817).
- **The third title runs on the shared builds since 2026-12-01**, started from the same shortcuts as the other two with no setting of its own. It installs, walks its start-up screens and its first interactive scene (the touchpad is used to write), at about 23 to 26 frames a second on the lean build. Open: small blocks at object borders and wrong water and wet-surface reflections (F923); in the maintainer's first play on the shared build it skipped its opening videos, and holding the touchpad button where the title reloads its scene froze the whole machine (F940).
- **Any other game is untested.** A game that needs a system library BC5 has not rewritten yet stops there.

### How you start it

A desktop shortcut opens the emulator window (see [How to start](#how-to-start)). *File › Open game…* picks a game dump or a game package; a launcher script mounts it read-only and starts the game. Since 2026-11-15 the same menu also installs a game into a folder, lists the installed games and uninstalls them (experiment 0420). The second title ran from such a folder until 2026-11-21 and runs from its package since 2026-11-24 (F920). Both shortcuts start the emulator on the system itself, not in the build container (since 2026-11-24, [ADR 0015](docs/decisions/0015-run-on-the-host.md)). *BC5 emulator (lean)* is the build with all measuring compiled out, for playing. It also stops the Plasma shell for the time of a play and starts it again after (D23). On 2026-11-15 the maintainer played the lean build of the current shared builds and called it very stable, with very little memory growth and brief frame-rate dips. *BC5 emulator* is the build with the measurements. Every build carries MangoHud's on-screen overlay for recordings, off until *Emulation › MangoHud* switches it on.

### What is still broken

Only what is confirmed to fail on the shared builds (bake 0448f kitS9 of 2026-12-04 19:19 on the ten-ring kernel module: normal `9b7135e1`, lean `5bf8959c`, tree diff `56c441ae`; before it kitRy of 02:28: normal `ef4146f7`, lean `550a061e`), or on the private builds named. As of 2026-12-04:

- **A fault when a run of the second title is ended** (2026-12-03 and 04): the emulator's shutdown can still leave graphics work waiting and end with a GPU fault record. A first fix is in (F950); the case left after it, graphics work sent just after the shutdown had checked for it, has its fix since the kitS9 build of 19:19, and 8 test runs of it ended clean. Not yet proven gone.
- **The first game listed above runs at the memory wall.** It maps 12.4 GiB of memory for the GPU and leaves little of the box's RAM free; one lean run of the kitRw acceptance ended with the box going down, not seen since on kitRy (F948). Two runs on later test builds ended with a compute timeout at the wall; the suspected cause, a page the kernel could reclaim under a submission, is removed in kitS9 (F952). Multi-second stalls at the wall remain (F941).

- **A whole-machine freeze on the third title** (2026-12-01): when the title reloads its scene (on the maintainer's save, holding the touchpad button), the box stops within about 2 seconds, with memory to spare and no kernel line. Reproduced with a scripted button hold on the normal build; once the board's own watchdog did not restart it. Cause unknown; the next run streams the kernel's messages, the submissions and the GPU queues off the box as they happen (F940).
- **The third title’s picture and stability** (private builds only, 2026-11-24). The lighting defect of 2026-11-22 and 23 (lit surfaces missing in blob-shaped regions, the character black or striped) is an ordering race between the frame's graphics job and its compute jobs: BC5 dropped most of the graphics job's waits for compute results. A host-side hold removes it but is one frame late against the console; the console's own order, with the waits left to the GPU, still fails on five obstacles, one of them in the kernel's choice of compute ring (F917, F918). Left in the picture: small rectangular blocks at object borders and wrong water and wet-surface reflections; the hold's lateness is ruled out as the blocks' cause, and three differences in how the host handles register state are suspects not yet tested (F923). Stability: the whole machine froze silently three times (2026-11-22, 11-23, 11-24) with memory low and no kernel line kept; BC5 pins nearly all of the title's memory, so the kernel can neither swap nor reclaim it, and one run was ended by the kernel's out-of-memory killer. The cause of the freezes is not known; a 75-minute run on a fresh boot did not freeze (F913, F921, F922). Found later on 2026-11-24: the blocks at object borders come from BC5 overwriting a control value of the command processor, which switched the chip's register shadowing off, so the state the game restores every frame came back empty; with the game's own value the maintainer saw clean borders in one play (F926). One freeze was measured to its end: the kernel thrashing over GPU-pinned memory it cannot free, not a GPU hang (F927). Both fixes are written for the private build and not in any shared build. Found in the night to 2026-11-25: the coloured line noise over the opening film came from a wait for the display buffer that BC5 dropped inside nested command pieces; with the wait served the film is clean in every graphics mode, at no measurable cost, and the test launcher carries it (F930). A single noise frame still appears in gameplay about once in half an hour in the Performance mode, and coloured patches appear briefly on the ground and the character; neither cause is known (F930, F933). The freezes are not a leak: the game uses 9.5 to 11.9 GB of memory that must stay pinned for the GPU, on a machine with 15.2 GB, and locking that memory made the freezes worse, so it was dropped (F929). In the first minutes after loading a save the game runs near 15 frames a second; that time is the game's own work (F932).
- **Passed on the third title on 2026-11-21 and 22, all on private builds:** a frame sent as a chain of buffers that the host cut short; the stall in its first 3D frames, which was the second title’s flat-aperture defect again because the host’s rewrite did not reach programs bound through tables in chained pieces (F908); a result written after its completion signal (F909); movies that never decoded because the host’s video decoder answered a fixed 16 MiB for every memory query (F911); no touchpad finger data (F912); a display buffer shown without decompressing it; a 12-channel audio config the parser refused. Known and not fixed: the host drops the flip label and its wait when they sit in a chained piece, so nothing waits for the flip (F913).
- **A CPU crash in the second title's job system, mostly in one fight scene.** The game's main thread, helping its job workers, runs a job that needs a worker's data, and the emulator ends with a read at address 0xc. On the night of 11-16/17 it ended a few of the long runs, at 3 to 20 minutes; with more job workers per core it came in most runs. The title-code workaround (JobArenaFix) is removed from the code, menu and switches since 2026-11-17 (experiment 0429): the fix is to come from console-like thread scheduling, derived at run time for any title. A 200 µs wake slice (experiment 0425) and a faster guest mutex did not remove it. Real-time priority for the title's high-priority job workers through rtkit (candidate R) removed it under a stressor (4 of 4 clean against 7 crashes in 9) and, since rtkit's per-user limits were raised on 2026-11-18, passes its checks with all 8 workers promoted and no refused audio thread; since 2026-11-18 12:08 it is on by default in the shared builds, and the 200 µs wake slice is removed (F444–F458, F851, F856, F857). On 2026-11-24 the 900-second automated fight test passed on the normal and the lean shared build, one run each (F919); whether the crash is gone in the maintainer's own fight scene is still to be seen in play. On the Bazzite host R works for a game started from his desktop. It does not work for one launched over ssh: rtkit's policy refuses those, and such a run crashed (F860).

- **A game-thread wait can still be given up when its writer sits in a compute buffer the host is holding back.** The give-up of F262 is fixed for writers inside a taken slice (r438), but not for the rest of a compute buffer held at one of its own waits: that wait finds no writer, gives up after 8 ms and runs ahead. Seen offline and in a test build's record (F887). Whether the give-up does harm on that path is not shown: a first fix that kept the wait instead turned a test build's GPU hang into a stall and was withdrawn.

The second title's GPU hangs of 11-17 and 11-18 are fixed in the shared builds since 2026-11-18 23:52. A compute buffer's wait on a graphics release was passed on a stale value (F848, F852); the fix is now built into the code with no switch (F859). It has 0 hangs in 6 scripted runs and in the maintainer's 57-minute play.

The second title's dropped draws after a given-up wait (the F262 family, 39 give-ups and 1 dropped draw in the maintainer's 57-minute play of 2026-11-18) are fixed at their source in the shared builds since 2026-11-21 00:52: a buffer's label writes are registered before the kernel call that submits it, so a wait no longer misses its writer (F865–F868; two holes in that fix closed the same day, F874–F876). One write-fault hang of that family is still open (F870).

The first title's first-save failure of 2026-11-15 (F833, F835) is fixed in the shared builds since 2026-11-15 16:26 (experiment 0422).

One lean run of the second title in 21 ended in a GPU hang on 2026-11-23 (no page fault; the box restarted by itself). A regression is not shown: the lean build of 2026-11-21 ran 4 of 4 clean on the same system. A fix for the one circumstance that stood out, a job buffer regrown while jobs were in flight, is in the next build candidate and not deployed (F919, F924).

Any game other than the two above is untested, apart from the third title's bring-up; one that calls a system library BC5 has not written yet stops there. Rare failures whose cause is not known, and which have not been seen again, are listed under [Known issues](#known-issues).

### Legal, in short

BC5 is a hobby research project and is against piracy. You play games you own, dumped on your own PS5. This repository contains no Sony material (no firmware, keys, system software or game files) and links to none. Full text: [Legal](#legal).

## Status in numbers

As of 2026-11-24; the table's figures are from 2026-11-02 or earlier unless a row names a later date. Measured on one BC-250 with the maintainer's own copies of the games. Since 2026-11-20 frame rates are taken from the lean build only (D24). Every number is a finding (F1 … F933) in [`docs/HANDOFF.md`](docs/HANDOFF.md) §2, backed by an experiment under [`experiments/`](experiments/). A "flip" is one frame the game presented.

Two notes on this published tree. Title ids in it are placeholders (`TITLE1`, `TITLE2`, `TITLE3`), so the per-title default rows in the host patch apply to no game as published; they are being replaced by detection at run time. Checksums quoted in the experiment records are those of the private originals of files and builds, and some no longer match the published files.

| | The first title | The second title |
| --- | --- | --- |
| State | Fully playable (F85) | Plays through menus, saves, New Game and Continue into gameplay (F207, F212); sound and game speed right, pause and resume (F240, F247); with reflections on, "fully playable, minimal stutter" in the maintainer's words (F277) |
| Frame rate | First level 59–60 fps at 3328×1872, 57 at native 4K (F100, F101); a later level 46.5 (F126); the water level 43.4 (F137) | 18-minute play with reflections on: 37.5 flips/s, against 39.4 with them off (F277); 300-s scripted route 37.9–38.6 (F280, F281); opening 44–52 (F247); the night jungle 28–29, GPU-bound (F244, F248); ray tracing off: median 47.9 flips/s in a 10-minute session (F338, another session, not an A/B). At the maintainer's later save, 2026-11-13, the scripted route runs 25–26 flips/s with ray tracing on (F832, F834). The game asks for 60 (F210) |
| Picture | 3D resolution chosen live in the F2 menu: 4K, ~1872p, ~1368p or 1080p (F101) | Paces itself by GPU time: keep the F2 resolution at 4K (scale 1.0); a higher scale halves its frame rate (F237) |
| Loading | Cold start to the first logo ~12 s (F287); startup reads are no longer bound by the disk (F289) | Logo load ends at 13–15 s, Continue into gameplay 37–41 s (F287). At the later save, 2026-11-13: the start screen takes its first key at about 50 s, 7 s sooner than before, and the save load reaches 20 flips/s about 4 s sooner (F817) |
| Controller | Motion, haptics, adaptive triggers (F52–F60, F78–F80); with a DualShock 4, rumble from the haptics (F214) | Haptics (its ATRAC9 vibration tracks, F300, F301), touchpad press (F252); with a DualShock 4, rumble from the same tracks, also after an unplug and replug (F329) |

The shared builds are patch `8a9ed0cf`: 0001 `d45618c6` (bake 1c+1d of 2026-11-22) plus 0002 `b54b7928` (bake bakeR of 2026-11-23 12:31: BC5's own libSceAgc, libSceAgcDriver and libScePsml loaded by default, F916; rebuilt at 16:38 as bake bakeS with all 40 register-name tables, normal `fd8e44e1`, lean `1e47486a`). Their source has not changed since; on 2026-11-24 the place they run changed, from the build container to the system itself, where lean first-title measured 1.3 % faster (F920), and at 17:23 they were rebuilt on the system itself with its private toolchain (bake H: normal `5727b07f`, lean `94a6513c`; no lean cost found, F931). From bake 1c+1d: everything in the table below, with the 28 settings that had been defaults for the second title only now on for every title, every artefact learned from one title’s run removed, and the Ray tracing switch removed (F896, F907, D26, D29). On the first title that costs about 4 % more instructions on the title’s render thread, about 1 % of flips at the 60 Hz edge; the cause is not found yet, and a cheaper form of the first suspect saved nothing (D28, F924). The second title's figures in the table are from earlier builds; on the current ones it passed a function test in the night of 2026-11-23/24, at 40.3 flips/s on lean in the automated fight test, one run (F919).

Their base, since 2026-11-15, is build W of experiment 0419 (patch `e3fd8b55`), which the maintainer played that day. W is candidate B (F834) plus:
- the rule that removes the cutscene GPU fault at its source (F836);
- the fix of F840;
- the cleanup of the emulator's switches (F843, F844);
- the games menu of experiment 0420;
- one more heap of the game imported at its start (experiment 0421).

Since 2026-11-13 the builds set their own defaults in code (F827), so that a launcher should add nothing a title needs to run; since 2026-11-22 a default for one title only counts as a defect (D26). That aim is not reached yet: the second title still needs three settings from its launcher, and five defaults in the code are still its alone (F920, the patch README). New among them: a bound on unread graphics events, which ended a host memory leak of 218 MiB a minute on the first title's start screen (F815); a guard against the host mapping zeroed memory over a game's heap from leftover register values, which had crashed the first title's start on test builds (F816); the file-read path of F817; and the compute-state restore of F685.

**On by default** (in both builds, normal and lean):

| What | Effect | Source |
| --- | --- | --- |
| Frame command buffers cut under the kernel's limit (since 2026-10-28) | A frame whose command buffer the host's checks have grown past the kernel's 0xfffff-dword limit for one buffer is cut into up to four pieces of one submission, instead of being refused and lost. With ray tracing on, the second title's big frames grow five- to sixfold and reached that limit, which caused every hang and machine-down of 2026-10-27 | F421, F427, F431–F433 |
| Compute rings with each queue's own state ("way 2": second title since 2026-11-16, every title since 2026-11-17) | The game's asynchronous compute runs on the kernel's compute rings beside the graphics work, and each compute buffer gets its own game queue's register state in front, as the console's separate queues keep it: 42 against 36 flips/s with ray tracing on (4 runs each). Graphics buffers that wait for compute work are no longer split for it (18,625 → 69 splits a run). A compute buffer that waits for a graphics job's release now waits for that job through a kernel fence (exp 0430). Since 2026-11-17 it is on for every title (experiment 0431: the first title 480 s at 59.5 flips/s with all its compute buffers on the compute rings; its water scenes not yet checked) | F845, F846, F847, F849, F850, exp 0428, exp 0430, exp 0431 |
| Two guards for ray tracing on (since 2026-10-27) | A check that refuses runaway indirect-dispatch grids before the GPU runs them, and private label slots, so that a stray store over one of the game's sync words no longer holds a wait. | F414, F415, F416 |
| Ray-traced reflections, second title (since 2026-10-22) | Six reflection-traversal variants run, their stack addresses fixed for Linux's memory apertures. The BVH compaction pass that feeds them was skipped until 2026-10-25: with it on the build hung within 2 minutes until its work was ordered with the graphics work (F384). It runs since then, at about 3 % of the frames (F325, F388, F389). Reflections reach the image; whether they are complete is not shown | F249, F250, F268, F275, F277, F304, F306, F325, F384, F388, F389 |
| Held tail (since 2026-10-24) | When a game-thread wait would time out, the host holds the rest of the submission instead of giving up on it (ADR 0013): given-up waits 14 → 0 a run, long frame gaps to about a quarter, +3 % frames | F284, F312 |
| Tiler scratch pool (since 2026-10-23) | The display buffer's per-flip detile reuses pooled scratch buffers instead of allocating a new one every frame, which stalled the host's GPU thread for 0.3–0.7 s under memory pressure | F308, F311 |
| Ray tracing switch (2026-10-24 to 2026-11-22, removed) | Emulation → Ray tracing dropped the BVH build programs a launcher listed for the second title and the reflection traversal. A per-title workaround with addresses from one title; removed whole in bake 1d, ray tracing is always on; an old `RayTracing.<id>` configuration line is accepted and ignored | F337, F338, F340, F343, F362, F907 |
| PlayGo, second title (since 2026-10-25) | The host reads the game's PS5 install-chunk table (100 chunks) and reports every chunk as installed, instead of the game's calls going to a PlayGo module borrowed from another game's dump. It had stopped with "more data must be installed" at one point of the story | F361 |
| Package mount with two malloc arenas, second title (since 2026-10-25) | `bc5-mount` runs with `MALLOC_ARENA_MAX=2`: about 100 MiB less memory, loads not slower. It applies only when the package is mounted; the second title runs from an unpacked copy, with no mount, since 2026-11-12 | F353, F827 |
| SaveData sidecars (since 2026-10-24) | A save's `.param` and `.blocks` files sit next to its directory, as on the console, instead of inside it; deleting a save removes them | F319, F324 |
| Pad rumble off the game's threads, DualShock 4 (since 2026-10-24) | The rumble write runs on its own thread, so the game's audio thread never waits on the pad; with a DualShock 4 (no audio device) the pad-speaker sound plays on the TV without holding that thread, which had held it 1.1 s in two seconds; a replugged pad opened as a raw joystick still rumbles | F326, F328, F329 |
| DualSense haptics, second title (since 2026-10-23) | Its ATRAC9 streams in channel configurations 6 and 7 are the pad's haptic tracks, decoded with vgmstream's decoder instead of played as silence; confirmed at the pad | F300, F301 |
| APR read-ahead (since 2026-10-22, fixed 2026-10-23) | Streamed reads come back sooner: the cutscene read queue's 95th percentile from 3.4 s to 0.42 s; its reader threads sleep when idle (7–11 ms of CPU per 10 s instead of 160–208); large buffers and parallel runs stay with the queue's workers | F273, F281, F287, F288 |
| Label writes registered before the submit (exp 0438's r438 and r438o, since 2026-11-21) | When a game thread's buffer is taken for submission, the labels it writes are registered before the kernel call, and a game-thread wait on such a label is kept in ring order instead of being given up. Removes the second title's given-up waits at their source (15 scripted runs, 0 lost writes). The two switches stay for a per-run opt-out. On the first title no cost showed in a lean comparison, which ran at a wrong display mode (F885) | F865–F868, F874–F876 |
| Game install fixes in `bc5-mount` (since 2026-11-21) | Installing a large package no longer runs out of memory, and a resumed install verifies the files it kept | F873 |
| Kernel submit outside the device mutex (exp 0436, built in since 2026-11-20 05:54) | The GPU submission ioctl runs without holding the host's device lock, so other guest threads keep working meanwhile; the order per ring is kept by a lock per ring. +9 % frame rate on the second title's scripted route, fewer stalls. No switch | F864 |
| Shader write targets made writable, the first title (exp 0434, built in since 2026-11-19 15:27) | A buffer that a shader writes, named in its user data, is mapped writable before the submit even when the game's CPU never touched it, as on the console. Fixes the GPU fault on entering a later level. No switch | F862 |
| Per-game Settings and window mode (exp 0435, since 2026-11-19 15:27) | Each game keeps its own Settings and remembers whether it last ran fullscreen or windowed, under `~/bc5-work/menu/titles/<TITLE_ID>/`; the first start copies the shared settings | F863 |
| Port pack 1 from related emulators (exp 0433, built in since 2026-11-19 12:26) | 14 fixes ported from KytyPS5 and AnyPS5: event queues wake every waiter, condvars and semaphores without a global registry or use-after-free, per-thread pthread keys, no per-page protection map, larger alternate signal stacks, APR/AMPR ids and results in the right order, unbuffered host files, the AJM gapless sideband, the AMPR event filter, and about 20 host exits turned into the error codes a console returns. No measurable cost in 12 fight runs. No switch | F861 |
| Compute buffers wait for a writer in flight or still open (exp 0438, since 2026-11-21 21:00) | A compute buffer that waits for a label is held while the buffer that writes the label is still being submitted or still open, instead of passing on last frame's value. Offline, on the old code, that stale pass ends in two GPU rings waiting on each other; on the first title the window opens about 6 times a second, each hold at most a few ms. A live count makes the check one atomic load when nothing is pending. No cost measured on the first title. Switches `BC5_0438_INFLIGHT_NG`, `BC5_0438_OPEN_NG`, on unless "0" | F878, F879, F886 |
| Memory bookkeeping without full copies (exp 0438, since 2026-11-21 21:00) | The host's lists of guest memory ranges are ordered maps, and the backend edits its mapping index in place instead of rebuilding it in full at each change. Aimed at the second title's long frames (its main thread waited while these were copied); no cost on the first title, and the gain on the second title is not measured yet because it is not installed. Switches `KYTY_BC5_0438_A1`, `KYTY_BC5_0438_A1P`, `BC5_DIRECT_0438_A2`, on unless "0" | F869, F872, F880, F886 |
| GPU hang fix for compute waits (exp 0430, built in since 2026-11-18 23:52) | A compute buffer that waits for a graphics job's label waits until the chain that writes it is submitted or fenced: F10, F4, F16 and F18. Before, it could pass on a stale value and hang the GPU every 8–30 minutes of play. 0 hangs in 6 scripted runs and in a 57-minute play, at under 0.1 s of total waiting an hour. No switch | F848, F852, F855, F858, F859 |
| Real-time priority for the game's high-priority job workers (exp 0429's R, since 2026-11-18) | The workers the game ranks highest run with SCHED_RR through rtkit, so background workers on the same CPU no longer delay them; against the job-arena crash. Needs rtkit's raised per-user limit on the box | F856, F857 |
| Less host stutter (exp 0432's build 5, since 2026-11-18) | Memory is unmapped without waiting for the GPU, submission slots are preallocated, the anonymous-memory check runs on its own thread and the mapping rebuild merges instead of rebuilding: on the route, seconds with a frame gap over 50 ms fell from 357–446 to 35–51; his scene 34.4 against 32.2 flips/s | F854 |
| Submission chains, second title | Fewer kernel submissions (4,463 → 1,658 a second) and the night scene from 33 to 45 flips/s when measured | F218, F240 |
| Audio grain model and display-event coalescing | The second title's sound and timeline at real speed (1.00× for 10 minutes), no 30-fps cap needed | F246, F247 |
| Tessellation-factor ring, second title | The night scene's tessellated draws are drawn; the geometry engine's reads at address 0 are gone | F248 |

**The research so far:** 839 finding rows (F1–F951; the numbering has gaps) in `docs/HANDOFF.md`, experiment directories 0001–0448 in `experiments/` (0439 the third title, 0442 the every-title defaults, 0443 and 0444 GPU-side waits and the driver, 0448 the relevance audit and the build without title-specific settings), 15 architecture decision records in `docs/decisions/`.

### Known issues

Open questions and limits, as of 2026-11-24. None of them is a confirmed failure of the shared builds. Fixed issues, among them the night water, the laboratory's white surfaces, the cutscene slow motion and the ray-tracing hangs of October, are in [`docs/HANDOFF.md`](docs/HANDOFF.md) with their findings.

| Issue | What is known | Findings |
| --- | --- | --- |
| One GPU fault in the first title with way 2 (2026-11-16) | A run with way 2 switched on by words (a431W1) ended on a graphics fault at 196 s, with pad presses in it. Later runs with way 2 on, including the 480 s smoke on the shared build, were clean. Cause not yet found | F850, exp 0431 |
| Silent box freezes (2026-11-16, 11-22, 11-23, 11-24) | During a 5-minute smoke of the second title on 2026-11-16 the box stopped answering with no kernel line and was restarted by hand 44 minutes later; the re-run passed. Three more followed with the third title on private builds, each with memory low and no kernel line kept. Cause unknown; both games run close to the memory wall. Since 2026-11-24 the memory sampler keeps kernel lines on disk for the next one | exp 0428, F913, F921 |
| One GPU hang in a lean run of the second title (2026-11-23 23:57) | 1 in 21 runs of one scripted scene on the shared lean build; no page fault. Not shown to be a regression | F919, F924 |
| Rare failures, cause unknown, not seen again | Two GPU hangs in plays of 2026-11-02, a compute dispatch with a garbage size and a draw that never ends. Each ended in a failed ring reset and the box restarting by itself. The first came only with a memory shortcut that is out of the builds since 2026-11-12. On one private build, twice each on 2026-11-13 and 11-14: a GPU hang with no page fault, and a CPU fault in the game's own code. None has been seen in the long walks since; whether they are gone is not shown either way. At a GPU fault the game ends with a diagnostic record (exit code 86); a failed reset restarts the box in about 40 s | F403, F813, F837, F838, F834, F417, F420 |
| Memory headroom, third title | On the shared builds since 2026-12-01 it pins about 10.3 GB; on the private builds of 2026-11-24 it pinned about 11.3 GB of shared memory; one scripted run was ended by the kernel's out-of-memory killer 72 seconds in, with 2.3 GB still counted as available a second before. The box's swap is compressed RAM, so it is no reserve for pinned memory | F921 |
| Memory headroom, second title | About 12 GiB of the box's 15.2 GB is pinned for the GPU, and 300–650 MiB stays available. About 1.9 GiB of the pin read as zeros in every scan of a ten-minute walk; the first test of leaving them out of one heap ended in a GPU write fault. On 2026-11-18 the kernel killed the desktop shell for memory once during a game start (d432T23); the game ran on | F817, F841, F854 |
| Diagnosis with the full journal changes the timing | With the journal not set to `min`, every submission waits for its own GPU job. The third title then took over a second a frame, and the builds printed lines about writes that "never reached the ring", which are an effect of that mode. Timing questions are studied with the short journal and targeted dumps | F884 |
| The dev box's monitor at boot (since 2026-11-21) | The box read no display data from its monitor at four boots in a row and came up at 640×480 until the cable was replugged. The lean comparisons of that afternoon and evening ran in that mode and are comparisons within their series only. Cause open; a check before every measured series and a re-detect tool are in place | F885 |
| A test build with a submit queue hangs the GPU | On a private build, a per-thread submit queue together with the new memory bookkeeping hangs the GPU at the same submission of the first title in 2 of 2 runs; each part alone is clean. It is not in the shared builds | F880 |
| Brief frame-rate dips | Seen in the maintainer's plays on 2026-11-15 and 11-18. In the 57-minute play of 11-18 on a normal build, 446 frames took over 100 ms. They come mostly from loading, the game thread itself (up to 2.4 s), memory pressure (about 700 MiB available, swap up to 1.2 GiB), host sync and given-up waits; none came from the hang fix. The lean builds, with the desktop shell stopped, showed 0–3 seconds with a gap over 100 ms in 15-minute runs. Single submissions still wait up to 0.85 s in the host's sync | F854, F859, exp 0432 |

## How it works

```mermaid
flowchart TD
    G["PS5 game<br/>eboot.bin, PRX modules (SELF/ELF)"]
    L["KytyPlus host (GPL-2.0)<br/>loader, libkernel, every system library written independently (ADR 0012);<br/>BC5's own libSceAgc / libSceAgcDriver (clean-room, F916) build the command stream on an emulated /dev/gc (D11)"]
    B["Direct GPU path: this repo<br/>the game's PM4 filtered for amdgpu, no translation to Vulkan;<br/>shaders: native RDNA ISA, no SPIR-V"]
    K["amdgpu + libdrm (Linux kernel)<br/>IB submit, dma-buf mapping, fences"]
    H["BC-250: 8× Zen 2, gfx1013 40 CU, 16 GB GDDR6"]
    IO["I/O layer<br/>bc5-mount: .ffpfsc and .pkg, software Kraken, block caches"]
    AU["Audio + input<br/>PipeWire, SDL; haptics as audio to the DualSense"]
    G --> L --> B --> K --> H
    L --> IO
    L --> AU
```

BC5 has three parts:

- **The host**, [KytyPlus](https://github.com/Coder787-source/KytyPlus) (GPL-2.0) with this repository's patch ([`backend/kytyplus-patches/`](backend/kytyplus-patches/)). It loads the game's own code and provides the loader, the kernel, audio, input and every system library the game calls, each written from public symbol names and the game's own calls (HLE). No firmware or system-software dump is used, ever (ADR 0012, D18). The graphics pair `libSceAgc` / `libSceAgcDriver` that builds the console-format command stream, and `libScePsml`, are BC5's own clean-room re-creations in the backend ([`backend/src/reimpl/`](backend/src/reimpl/), F916). These three are firmware system modules, which retail titles do not ship; a `fakelib/` folder beside a dumped game is the dump tooling's (a firmware's system modules placed there) and counts as a module pack, so its copies of these three are not loaded. A copy a title ships itself, in its root or `sce_module/`, would override BC5's; neither the first title nor the third title has one. Other modules in a `fakelib/` (the first title's `libSceAmpr`, `libScePlayGo`) still load from it as a pack.
- **The direct GPU path**, [`backend/`](backend/). The host hands the command stream over at the `/dev/gc` boundary (F12, F18, F19). The backend filters it for `amdgpu`, dropping or rewriting the packets the BC-250's command processor must not run (ADR 0005, F27). It supplies what the console's command processor does and `amdgpu`'s does not: the context-state stack, cross-queue label hand-overs, CP DMA waits (F34–F42). It maps the game's memory 1:1 into the GPU's address space as dma-bufs (ADR 0006, F40, F55). It submits with jobs in flight on the GFX ring; the game's asynchronous compute ran on the compute rings at first (ADR 0009, F178, F181), then on the GFX ring (the second title since 2026-10-27, F416, the default since 2026-11-02, F812), and again on the compute rings, each compute buffer with its own game queue's state in front, for the second title since 2026-11-16 and for every title since 2026-11-17 (experiments 0428 and 0431, F846, F850). Its jobs are chained into fewer kernel submissions (ADR 0010, F218). Shaders are the game's native RDNA binaries; nothing is translated.
- **The tools**, [`tools/`](tools/) (Rust): `bc5-mount` reads PS5 game dumps (`.ffpfsc`) and packages (`.pkg`) as a read-only directory over FUSE; `bc5-agc` decodes GPU command streams.

What BC5 is not: a firmware boot (the PS5 boot chain cannot run on a BC-250, and BC5 loads no system software either way); a new emulator (it extends KytyPlus); a PC emulator (F63); a piracy tool.

### Why one board, and not a Vulkan port

BC5 is built for the BC-250 alone, on purpose.

**What the closeness buys.** The board's chip is of the PS5's family. The games' shaders use instructions that, among GPUs you can buy, only the BC-250's `gfx1013` has (F63). So BC5 can hand the GPU the game's own command stream and its native shader binaries, with no shader translation:
- no stutter while shaders are recompiled;
- the shaders' exact behaviour, including their ray-tracing instructions;
- one layer fewer between the game and the GPU, and so fewer places for a translation bug.

Optimisations are made for this machine's CPU, CU layout, memory and storage.

**What it costs.** The silicon is close to the console's, but its firmware and driver are not: the BC-250 runs AMD's GPU firmware and Linux's `amdgpu`, and BC5 uses no Sony firmware or system software (ADR 0012, D18). Whatever the console's firmware and OS do for a game, the direct path has to supply itself:
- the context-state stack and the cross-queue label hand-overs (F34–F42);
- the queue placement of the game's compute work (ADR 0009, F178);
- the order of the second title's ray-tracing build, which the console gets from one in-order queue (F381).

There are two further costs. BC5 runs on this board only, and a GPU hang can take the whole machine down, because no translating driver sits in between to catch it.

**A Vulkan port would be a second backend, not a small step.** It would have to translate the console's command stream into Vulkan and recompile the RDNA shader binaries into SPIR-V, ray-tracing instructions included. That is the path PC emulators of the PS4 take. Two parts of BC5 would carry over:
- the CPU side: the loader, every system library written in the host, `bc5-mount` and `bc5-agc`;
- the findings about how the games use the GPU (`docs/HANDOFF.md`).

Portability is not a goal of this project; running PS5 games on this board as faithfully and as fast as it allows is.

## Build

Requirements:

- An AMD BC-250 with the community CPU and GPU unlocks (8 cores / 16 threads, 40 CUs; F14, D13) and the dynamic VRAM split in BIOS (D8).
- Linux with a Mesa/RADV that knows `gfx1013`; the dev box runs Bazzite with a KDE Wayland session (F13).
- `ttm.pages_limit` raised on the kernel command line so `amdgpu`'s GTT holds the game's memory (D12: 13 GiB on a 16 GB board), and the `udmabuf` device (ADR 0006).
- A DualSense on USB.

Everything builds and runs on the system itself, with no container (ADR 0015 and its amendment of 2026-11-24): a private toolchain in `~/bc5-toolchain` (the same clang 21.1.8, cmake, ninja and Rust the old container build used, and headers at the host's exact library versions; nothing installed into the system) builds the emulator, and `tools/scripts/host-deps-check.sh` checks that each build needs only the system's own libraries. Accepted on 2026-11-24 (F928): a host-built lean ran the first title at 58.14-58.74 flips/s against 58.05-58.80 for the container-built one, and passed the same tests. [`bc5-install.sh`](tools/scripts/bc5-install.sh) ([How to start](#how-to-start)) makes that toolchain, runs the build below and installs the launchers. One idempotent script clones or fast-forwards this repository into `~/src/bc5`, clones KytyPlus at `f266548` into `~/src/KytyPlus` and applies the patch, then builds the backend and `kyty_emulator`:

```bash
bash ~/src/bc5/tools/scripts/bc5-build.sh
```

It builds a normal emulator (`~/bc5-work/kytyplus-build/src/kyty_emulator`, the previous one kept as `.prev`) and a lean one (`~/bc5-work/kytyplus-build-lean`, `-DKYTY_BC5_LEAN=ON`: every trace, journal and profiler compiled out; F236). Local changes in either checkout are saved to a diff file, never dropped. `BC5_BUILD_MOUNT=1` also builds `bc5-mount`; `BC5_BUILD_KEEP_KYTY=1` builds the KytyPlus tree as it is. The script's header lists every knob.

### The ten-ring kernel module (BC-250)

BC5 runs best on a patched `amdgpu` module: the five patches in [`backend/kernel-patches/`](backend/kernel-patches/) (`series`) give the GPU 10 pinned compute rings (`compute_pin=1 num_kcq=11`) and keep the console's mapping behaviour (`bc5_vm_nohole=3`) (experiment 0443). The shared builds use the extra rings when the module is loaded, and the third title's picture needs it. It is built out of tree for the exact kernel the machine runs, from OpenGamingCollective's source at that kernel's tag.

`bc5-pin` ([`tools/scripts/bc5-driver/bc5-pin/`](tools/scripts/bc5-driver/bc5-pin/), its `INSTALL.md` has the design) loads it on every boot. A boot that fails in any way (module refused, a GPU kernel line, no desktop within 3 minutes, a new kernel) turns pinned mode off, and every later boot is stock until root enables it again. [`bc5-driver.sh`](tools/scripts/bc5-driver/bc5-driver.sh) builds and installs it; each step logs to `~/bc5-work/driver/<kernel>/` and ends with one verdict line.

**After a system image update** (a new kernel; bc5-pin has already fallen back to stock):

```bash
bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh check          # read-only: kernel, gcc, kernel-devel, patches, state
bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh build          # as the user, 10-30 minutes, loads nothing
sudo bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh install   # pinned mode stays off
sudo systemctl reboot                                                # only if this boot was still pinned
sudo bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh enable    # from a stock boot
sudo systemctl reboot
```

**A new machine:** `bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh setup` runs check, asks whether to turn off automatic image updates, then build, install and enable, and stops at the first failure; the last step, a reboot, is yours. It needs the host's gcc of the kernel's major version, make, perl, git, xz and the kernel-devel tree of the running kernel (`/usr/src/kernels/<kernel>`).

**Turning it off:** `sudo bash /var/lib/bc5-pin/bc5-pin disable "why"` (the next boot is stock); `uninstall` removes the units too.

Automatic image updates (`uupd.timer`) are off on the dev box on purpose since 2026-12-02: every update brings a new kernel, and the module must be rebuilt for it. Update by hand, then run the steps above.

## Run

> **Direct mode sends raw command buffers to the GPU. A bad one can hang the display or reset the machine (F25, F27, F28). Save your work before every run.**

Games start from launcher scripts, on the system itself and not in the build container (since 2026-11-24, ADR 0015). `play-any.sh` (the *BC5 emulator* shortcuts) runs the empty window and hands the chosen game to `play-title.sh`, one script for every title since 2026-12-01: it takes an installed game's folder (`BC5_GAME_DIR`), a package (`BC5_PKG`) or a dump (`BC5_FFPFSC` with its mountpoint), mounts a package or a dump with `bc5-mount`, exports the shared settings of `bc5-run.env`, and runs the emulator; it decides nothing by a title's identity (F939). `play-any.sh` also runs `bc5-mount install` and `uninstall` for the menu (experiment 0420). `BC5_LEAN=1` makes them start the lean build. The launchers that `bc5-install.sh` installs are in [`tools/scripts/launchers/`](tools/scripts/launchers/); the two older per-title scripts there are no longer called. An installed game's `fakelib/` serves as its module pack for modules BC5 does not provide; `libSceAgc`, `libSceAgcDriver` and `libScePsml` are always BC5's own unless a word below opts out.

- **The window** (ADR 0011, D17): `kyty_emulator --menu` opens it with no game. The menu bar has *File* (open image or package, recent, close session, quit), *Emulation* (pause/resume, restart, settings, fullscreen, logging on/off, MangoHud on/off) and *Help*. During play F1 or the pad's PS button shows and hides it. The host never mounts anything itself: it exits with code 76 (open), 77 (close) or 75 (restart) and the launcher acts on it.
- **F2** opens the settings menu: control bindings, the first title's 3D resolution, saved to the input file (D14, F101). `KYTY_BC5_INPUT_CONFIG=<file>` names that file; [`input.example.cfg`](backend/kytyplus-patches/input.example.cfg) lists the names.
- **Recording:** *Emulation › MangoHud* (off by default, saved per title) shows MangoHud's hardware figures and the emulator's own count of the game's frame rate. Every build loads MangoHud hidden, which costs no frame time (experiment 0301). MangoHud's own fps is meaningless here: the window presents at every vblank. An OBS profile for software encoding is in `tools/scripts/obs-bc5/`.
- **If it does not work:** out-of-memory submissions mean the GTT limit is not raised or another program holds GPU memory (F44); input dropping out for seconds is the controller's USB link (F61, F77); a game that ends by itself with exit code 86 met a GPU fault and left a record under `~/bc5-data/captures/faults/` (F834). After a GPU hang the dev box keeps the driver's coredump in `~/bc5-data/captures/devcoredump/` (a udev rule), and the journal's timeout probe names the stuck buffers.

### Key switches

Environment variables. Since the switch cleanup in the shared builds of 2026-11-15, fixes are defaults in code (F843, F844); since 2026-11-22 they apply to every title (F896, F907). The lean build reads no diagnostic switch at all. The table lists the switches a user sets. The full list, with the experiment behind each, is in [`backend/kytyplus-patches/README.md`](backend/kytyplus-patches/README.md).

| Variable | Default | What it does | Source |
| --- | --- | --- | --- |
| `BC5_GC_MODE` | `soft`; `direct` from the launchers | `direct` sends the game's command buffers to the GPU (hard rule 5); `soft` submits nothing | patch README, ADR 0005 |
| `BC5_DIRECT_CHAIN` | `2`, a build default | Submission chains across the game thread's ioctls | ADR 0010, F218 |
| `BC5_DIRECT_EAGER_GPU_WRITE` | `1`, a build default | A view of game memory mapped for the GPU to write is handed to the GPU when it is mapped. `unnamed` takes only views the game gave no name; `0` turns it off (games then fault at their start) | F939 |
| `BC5_DIRECT_FLIP_DEFER` | off | `1` queues a flip behind the frame's jobs. It was a build default for a few hours on 2026-12-01 and made the second title's picture shake; off for every title since bake 0448d | F940, F941 |
| `BC5_0448_FLIP_MARK` | on | The presenter takes a compressed display surface's state as it was judged for each flip; `0` for one run brings back the old rule (the third title then stops 3 s after its start) | F941 |
| `KYTY_BC5_RT` | gone | Removed on 2026-11-22 with the Ray tracing switch and `KYTY_BC5_RT_BUILD_PGM`; the normal build reports the word once if it is set, the lean build ignores it | F907 |
| `KYTY_BC5_MANGOHUD` | loaded, hidden | The Emulation → MangoHud switch (saved per title; off unless saved on): MangoHud's hardware figures top left and the title's frame rate top right. `0` keeps MangoHud out, `1` shows it from the start | experiment 0301 |
| `KYTY_BC5_PAD_SPEAKER` | unset | Where the pad-speaker sound goes when the pad has no audio device: unset or `main`, the TV without holding the game's audio thread; `off` silent; `main-blocking` the old blocking port | F326, F328 |
| `KYTY_BC5_INPUT_CONFIG` | built-in mapping; a file from `bc5-run.env` | The controller-mapping file that the F2 menu edits | D14 |
| `BC5_LOGGING` | on | `0` starts the session with every trace and journal off | F227, exp 0162 |
| `SHADPS4_SYSMODULES_PACK_DIR` | none | Directory of library modules loaded LLE (a dump's `fakelib/`). BC5's own `libSceAgc`, `libSceAgcDriver`, `libScePsml` are kept off it | F17, F916 |
| `BC5_REIMPL_AGC`, `BC5_REIMPL_AGCDRIVER`, `BC5_REIMPL_PSML` | BC5's own | `0` brings that module back from the pack dir (else the host's HLE); `force` takes BC5's own even over a copy the title ships in its root or `sce_module/` (for tests). Never set in a shortcut | F916 |

## Repository layout

```
README.md            this file
CONTRIBUTING.md      what is accepted here, and how the tested games are named
docs/
  HANDOFF.md         research state: findings F1–F933 with sources, open questions, decisions
  PHASES.md          the gated roadmap (G0a, G1b, G2, G3 passed; 0b and 4 retired by D18; phase 5, play, current)
  console-vs-host.md what the console does, what the host does instead
  decisions/         ADRs 0001–0015, one decision each
  formats/           derived format notes: ffpfsc, ps5pkg, agc, ajm-opus
  ports/             reviews of projects whose code can be ported (AnyPS5, others)
tools/
  bc5-mount/         Rust: .ffpfsc and .pkg as a read-only directory (FUSE)
  bc5-agc/           Rust: PM4/AGC command-stream decoder and report
  scripts/           bc5-install.sh, bc5-build.sh, host-deps-check.sh, bc5-driver/ (the kernel module), launchers/, t1-route.sh, the OBS setup, the box's autologin, bc5-power-cycle.py (a Tuya plug)
  third_party/       vendored oozextract (MIT)
backend/             C++20: the direct path (policy filter, state trackers, dma-buf mappings,
                     submission); src/reimpl/ BC5's own libSceAgc, libSceAgcDriver, libScePsml;
                     kytyplus-patches/ the two patches against KytyPlus
                     kernel-patches/ the amdgpu patches of the ten-ring module
experiments/         one directory per experiment, 0001–0445
```

## How the research is run

- **One question, one experiment.** Each `experiments/NNNN-name/` has a README with Question, Setup, Result and Verdict, plus its scripts and raw logs. Once the verdict is written the directory is never edited; a later experiment corrects it instead.
- **[`docs/HANDOFF.md`](docs/HANDOFF.md) is the working memory.** §2 lists every finding (F-number, claim, source, confidence); a finding that turns out wrong is marked corrected and points to the one that replaces it. §3 holds the open questions (Q-numbers) with their plans, §4 the architecture, §6 related projects, §7 the decisions (D-numbers).
- **A measurement is only as good as its run.** Rules that each cost a wrong conclusion once: a quiet kernel log is not a result, the run's own record is; a diagnostic switch can itself make the symptom it is meant to show, so a finding made with one on is repeated with it off; a launcher with settings removed is run before it is called equivalent; frame rates come from the lean build only (D24).
- **Decisions with lasting weight get an ADR** in [`docs/decisions/`](docs/decisions/); [0012](docs/decisions/0012-no-firmware-hle-host.md) is the no-firmware decision, [0015](docs/decisions/0015-run-on-the-host.md) says where things build and run.
- **Further reading:** [`docs/PHASES.md`](docs/PHASES.md) (the roadmap and its gates), [`docs/console-vs-host.md`](docs/console-vs-host.md) (what the host still does differently from the console), [`docs/formats/`](docs/formats/) (container and stream formats), [`docs/ports/`](docs/ports/) (what can be ported from related projects).

## Hard rules

They bind every contributor and every tool run against this repository.

1. **No Sony material in the repo, ever**: no firmware, system modules, keys, SDK headers, `.self`/`.prx` from a console, game dumps, containers of real games, decrypted binaries, or links to any of these. Test data is synthetic or open-source homebrew.
2. **Never download, search for or link to game dumps, torrents, warez or "backports".** Reference public research code only.
3. **The leaked PS5 boot ROM keys are off-limits.**
4. **Hardware facts cite a source**: a public repo file, a public AMD document, or an experiment under `experiments/`. Anything unsourced is a `TODO(verify)`, not a fact.
5. **Raw GPU submission can hang the machine.** Everything that submits is behind an explicit switch, default off, and never runs in CI or tests.

## Contributing

Talk before coding: open an issue describing the experiment you want to run and what result would settle it. Register names, packet layouts and findings must cite a public source or an experiment in this repository.

## Legal

This is an interoperability research project and takes an explicit stance against piracy.

- **No Sony material is hosted or accepted here**: no firmware, system modules, keys, SDK files, game dumps or decrypted binaries, and no links to them. Pull requests or issues containing such material will be removed.
- **Bring your own hardware and games.** Running a game requires a PS5 you own and game copies you own, dumped on your own console. How you obtain and handle that material is your responsibility and subject to the laws of your country.
- **No firmware, no keys.** BC5 needs no PS5 firmware or system software and loads none (ADR 0012); it does not decrypt retail packages. The leaked PS5 boot ROM keys are neither needed nor welcome here.
- **No warranty.** Raw GPU submission can hang or reset the machine and, in principle, damage hardware. You use this software at your own risk.

PlayStation, PS5 and DualSense are trademarks of Sony Interactive Entertainment. All game titles and other trademarks are the property of their respective owners. This repository names no game and contains no logos, cover art, screenshots or other content from any game. BC5 is not affiliated with, sponsored or endorsed by Sony Interactive Entertainment, by any game's developer or publisher, or by AMD.

## License and credits

GPL-2.0, matching KytyPlus, so that the patches and the backend can go upstream without relicensing. Files that originate elsewhere keep their own licence and say so in their header (the vendored `oozextract`, MIT; Mesa's register tables, MIT; the AnyPS5 ports, GPL-2.0; vgmstream's ATRAC9 decoder in patch 0001, ISC, with its `COPYING`).

BC5 stands on [KytyPlus](https://github.com/Coder787-source/KytyPlus) and the Kyty line it comes from, on [AnyPS5](https://github.com/boykopovar/AnyPS5)'s libraries, on Mesa's register tables and libdrm's tests, on `oozextract`, on [vgmstream](https://github.com/vgmstream/vgmstream)'s ATRAC9 decoder, and on the BC-250 community's documentation of the board's unlocks.
