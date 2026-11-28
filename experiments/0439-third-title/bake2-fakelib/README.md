# fakelib/ counted as the game's own copy (for bake 2; not in any shared build)

The maintainer's decision of 2026-11-25: a game's `fakelib/` holds system modules modified for that game, and a
game that brings them must use them. New precedence: the game's copy (root, `sce_module/`, `sce_modules/`, then
`fakelib/`) > BC5's re-creation > a generic pack. No launcher word is needed. The pack variable stays for generic
packs only.

- `select-fakelib.diff` (against main 07928611, `patch -p1` from the repository root): `backend/src/reimpl/select.cpp`,
  `backend/include/bc5/reimpl/select.hpp`, `backend/tests/reimpl/select_test.cpp`.
  - `find_game_copy` also searches `fakelib/`, last.
  - New `choose_agc_pair`: libSceAgc and libSceAgcDriver get one choice, from one source.
    - A "0" on either switch opts both out; "force" on either forces both.
    - The game's pair is used only when the game ships both modules; otherwise BC5's pair.
  - The pair constraint, measured on the third title (exp 0439 fl439x):
    - the game's libSceAgcDriver with BC5's libSceAgc does not start (exit 65: "unable to get Dmem", then an access
      violation in the runtime linker);
    - the game's libSceAgc with BC5's driver hung once after the opening film (one of three runs).
  - libScePsml is chosen on its own.
- `host-fakelib.diff` (against the KytyPlus tree as patch 0002 makes it, `-p1` from the tree):
  - `src/libs/bc5Reimpl.cpp`: one `module_choice` per module (the pair rule for libSceAgc / libSceAgcDriver), used by
    both `DeniedSysmodules` and `ResolveImports`.
  - `src/loader/runtimeLinker.cpp`: the loader loads `<root>/fakelib/` itself, after root and `sce_module(s)/`, before
    any module pack. It applies the same denylist, so a module BC5 provides stays off the load while BC5's is chosen.
  - A pack copy of a module the game's `fakelib/` ships stays off the load. When the pack variable names the game's
    own `fakelib/` (today's third-title and the first title launchers), the pack scan is skipped, so nothing loads twice.
  - Patch 0002 is regenerated from it at the bake.
- Checked:
  - laptop: `select_fakelib_standin.cpp`, the new test's cases without Catch2 (fakelib/ found and chosen, sce_module/
    first, the nine pair cases), built with the Visual Studio clang++ against the new select.cpp, PASS;
  - box: both host files `-fsyntax-only` with priv47's compile flags, rc 0 (runtimeLinker.cpp: 3 warnings, not
    checked against the unchanged file);
  - the Catch2 test and a host build run at the bake.
- Effect per title with no launcher word:
  - The third title: its own three modules from `fakelib/`.
  - the first title: its `fakelib/` modules, among them libSceAgc and libSceAgcDriver as a pair (the copies BC5's
    re-creations were described from), libScePsml, libSceAmpr and libScePlayGo.
  - The second title (no `fakelib/`): BC5's re-creations as now.
- The bake needs one check run per title (the order of 11-25).
