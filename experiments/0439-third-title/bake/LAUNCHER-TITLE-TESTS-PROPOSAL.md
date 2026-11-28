# Proposal for the maintainer: the title tests left in the launchers (no edit made)

Written 11-27 night for bake 0439n. The launchers are his files, so nothing in them was changed. This file lists what each
title test does today and what would replace it, and the replacements are his to decide.

I compared the box copies with main's templates (`tools/scripts/launchers/`): `play-any.sh` and `play-pkg.sh` are the
same on both (md5 `29c616f9`, `ec601634`). the first title's script differs (box `e943bd8f`, main `7e36fda7`); its lines 9-12 and
41 quoted below are from main and were not compared with the box copy.

The rule comes from the maintainer on 11-27, relayed by the top session: a switch may be dynamic at most, never "if this
title, do that". The 0439n build removes the last keyed table from the emulator (`kTitleDefaults`); see `mknb439.py`
item 4.

## 1. `play-any.sh` picks the second title's script by its id (lines 51, 116-126)

- **Today:** `SECOND_TITLE=<the second title's id>`. `run_dir` reads the folder's `sce_sys/param.json` titleId. If it
  equals that id, the game runs through `play-pkg.sh`; any other game goes through the first title's script.
- **What it decides:** which script's settings a game gets. `play-pkg.sh` carries these:
  - the heap-name lists `BC5_DIRECT_EAGER_NAMES` (`RenderGpuWc*`, `RenderGpuRw*`, `CommitIABufferAllocator`, ...) and
    `BC5_DIRECT_LAZY_NAMES` (`Wwise`, `SoundAlloc`, `FileSystem`, `UIStringAlloc`). The script's own note at lines 43-50
    already says "TO BE REPLACED BY A UNIVERSAL DEFAULT (ADR 0015)";
  - `--fullscreen`;
  - `unset BC5_DIRECT_FLIP_DEFER` (exps 0080-0081, 0171: deferred flips lose this title's menu glyphs);
  - its own save folder `_SaveData-pkg-play`;
  - the package mount with its disk cache.
- **Proposed replacement:** one game script for every folder and image, and no id test. Each setting moves to a place that
  is not keyed on a title:
  - **Heap names:** the rule the build already applies at run time (exp 0421: the "FileSystem" heap always eager), widened
    from the names to what the title's own map call says, the way mw439_eager reads PROT_GPU_WRITE. TODO(verify): which
    property of each listed heap (its protection, its size, whether the GPU writes it) separates the eager names from the
    lazy ones.
  - **Fullscreen:** the per-title Settings he already has (exp 0435, `~/bc5-work/menu/titles/<TITLE_ID>/`). That is his own
    choice saved by the menu, not a switch in code, and the menu reads the id at run time.
  - **FLIP_DEFER:** one behaviour for every title. Either the glyph loss of exps 0080-0081 is fixed so that deferring
    suits every title, or no title defers. That is a build decision with its own check (the second title's menu glyphs,
    the first title's frame pacing).
  - **Save folder:** one root with a folder per title id, chosen at run time (`KYTY_BC5_SAVEDATA_DIR/<TITLE_ID>`). This is
    data naming, not behaviour. A one-time move of `_SaveData-pkg-play` would need his word, because those are his saves.
  - **The mount:** chosen by what the path is (a `.pkg` file goes through the package mount), as `run_game` already does
    for paths. It is not chosen by the id.

## 2. `play-any.sh` compares an image's file name with the first title's (line 145)

- **Today:** when an image's name begins with the first title's id, the first title's script runs with no pack directory.
  Any other image gets `BC5_SYSMODULES_PACK_DIR=<its mount>/fakelib`.
- **What it decides:** whose `fakelib/` the emulator uses. The test is needed only because `bc5-run.env` (item 3) points
  every title at the first title's `fakelib/`.
- **Proposed replacement:** drop the test and the pack line, so both branches become the same call. The emulator's own
  lookup already loads `<game>/fakelib` first and keeps the pack's modules of the same name out (`runtimeLinker.cpp`;
  exp 0439 bake2-fakelib, log line "LLE: the game's fakelib: ..."). TODO(verify) for a mounted image: that the emulator's
  game directory is the mount root, so that `<mount>/fakelib` is found. cknb439.sh accept prints that log line for each
  title.

## 3. `bc5-run.env.in` points the pack at the first title's folder (line 14)

- **Today:** `SHADPS4_SYSMODULES_PACK_DIR=@HOME@/bc5-data/mnt/<the first title's id>/fakelib`, for every title.
  - A title without a `fakelib/` of its own therefore loads the first title's modified system libraries.
  - A title with one loads its own first, and then the first title's for any module it lacks. Those libraries were
    modified for another game.
- **Proposed replacement:** delete the line. Each game uses only its own `fakelib/` (the lookup in item 2) and BC5's own
  re-created modules. The test launcher `t3fix0439.sh` already runs the third title this way: its pack word points at the
  third title's own folder.

## 4. The first title's script: its default image (lines 9-10)

- **Today:** with no `BC5_FFPFSC` and no `BC5_GAME_DIR`, it mounts the first title's image by its file name.
- **Proposed replacement:** make the path required (`play-any.sh` always passes one) and say so if it is missing. That makes
  this the generic game script that item 1 needs, with no title's name in it. Its line 41 (the pack word passed through)
  stays for a pack he chooses himself.

## What changes for him

- **The shortcuts:** they would run every game the same way.
- **The second title:** it would lose `--fullscreen` until he saves it once in its Settings, unless the move writes his
  current choice there for him (that needs his word).
- **The heap names and FLIP_DEFER:** these need their own build checks before the second title's script can go. Until
  those checks pass, item 1 cannot be done; items 2, 3 and 4 can be done without them.
