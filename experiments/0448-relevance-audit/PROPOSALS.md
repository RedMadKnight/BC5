# 0448: what is left for the maintainer to decide (2026-11-28)

The repository's launcher templates are under `tools/scripts/launchers/`. The live copies on the box are his files and
were not read or changed. Row numbers in brackets are those of the first version of this file.

## 1. Launchers: his decisions, shortest first

**Already done in the repository's templates (no behaviour change; nothing on the box changed):**

- the first title's launcher no longer exports the read-ahead word the emulator throws away, nor the chain word the
  emulator sets itself [6, 7];
- the run-environment template no longer sets the submission mode the emulator sets itself, and its comments for
  settings that are gone are deleted [7, 8];
- the comment about the frame counter no longer names two words nothing reads [8];
- the first title's launcher no longer holds a path that names a game: the default image and mountpoint are read from
  a box-only file, `~/bc5-work/default-image.txt` (line 1 the image, line 2 the mountpoint) [12];
- the second copy of `pad-volume.sh` under the patches directory is deleted (the installer uses the launchers' copy) [14].

**What he decides:**

| # | Decision | In plain words | What it takes |
|---|---|---|---|
| 1 | Install the changed templates on the box? | Until he does, the box runs his current files and nothing above has any effect there. If he installs the first title's launcher, the box needs the file `~/bc5-work/default-image.txt` with two lines, or the launcher stops with a message that says so | One file with two lines, then the installer |
| 2 | Should a normal run record the pad and write the journal by default? [10] | The installed environment file turns both on for every normal run. That is useful for measurements and costs disk and a little time in play | Yes or no |
| 3 | The CPU sampler line in the package launcher [9] | The launcher can start a sampler script that no installer installs. Either the script is added to the installer or the line goes | Keep or delete |
| 4 | Where the second title's saves live, and its forced full screen [5] | One title has a save directory of its own and is always started full screen, set in its launcher. The menu already keeps window mode per title. One rule for every title would let that launcher go | His word on the save directory |
| 5 | The lines about a module pack [4] | Four places still hand the emulator a "module pack" path, one of them the first title's `fakelib` for every title. The emulator now takes a game's own `fakelib` by itself, so the lines do nothing useful and one is wrong for other titles. Removing them needs one start of each title to confirm | One smoke per title, then delete |
| 6 | The container's name in file and directory names [13] | Nine lines and two directories on the box still carry the old container's name. Renaming is cosmetic and touches the installer, the launchers and the box's directories at once | A quiet day, or never |
| 7 | One launcher for every title [1, 11] | Today one title goes through its own script and every other title through the first title's script; the two scripts share about 60 lines. One script is possible once rows 4 and 5 are settled and the two items below are in the emulator | After the two bakes below |

**Waiting for the emulator, not for him** (they become launcher deletions once the builds carry the behaviour):

- the lists of heap names per title [2]: they go when the emulator decides at run time what the GPU writes (the next
  bake's import rule);
- the deferred flip turned on for every title except one [3]: it goes when the flip completes at the title's own
  marker for every title.

## 2. Lines of work: decided

The top session decided these on 2026-11-28, on the audit's reasons; they are recorded as D32 in `docs/HANDOFF.md`.

- **Closed:** the reading that the title's main thread spins on a word the CPU cannot see; the cache-policy and
  mapping-type words; the whole-line write-back test arm; the host-side order of queues; serving GPU write faults in
  the kernel; more than eleven kernel compute rings; the three start-up-stall questions; presentation without a copy
  and the upscaler note; the boot-time pin trial as a question (its port stays open).
- **Closed on the private kit, to be confirmed when the replay rule returns:** the hunt for the Ray Tracing page
  fault; the mid-run stall of the pinned layout; the timestamp-keep and observe-only words; the normal build's low
  frame rate as a line of its own.
- **Not closed, a run decides first:** the exit drain; the present's bounded wait; the one-frame-late host hold; the
  plain unmaps on pinned rings; the silent freezes; the second title's launcher-only words; its rare hangs; the long
  submission syncs.

## 3. The repository's `CLAUDE.md`

Its stale lines and proposed replacements are in `DOC-LINES.md`. They are not applied: that file is the standing
instruction file of every session, and it changes on his word.
