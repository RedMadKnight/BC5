**11-28: bake 0439t withdrawn** (`../RECORD-0439t.md`, first section; `../SECOND-TITLE-RULE-NOTE.md`). Its main-side
files in this directory do not go to main: `kytyplus-patches/0004-bc5-replay-rule.patch`, the series line, `replay_rule.hpp`,
its test, the CMakeLists line and `undo0439t.sh`. They stay in the experiment directory as records. The rest of this list
(the experiment's records) is unchanged.

# Exp 0439: what is a record worth publishing, and what is kit

For the squash merge to main (the top session's route). Every file named here goes through the scrub (no title id, no
maintainer quote, no user name, no home path) before the merge.

## The bake's files for main (this directory, `experiments/0439-third-title/bake/main/`)

| File here | Goes to | What |
|---|---|---|
| `backend/include/bc5/replay_rule.hpp` | `backend/include/bc5/` | the replay rule's decisions |
| `backend/tests/replay_rule_test.cpp` | `backend/tests/` | its four Catch2 cases |
| `backend/CMakeLists.txt` | `backend/CMakeLists.txt` | main's file plus the test's one line |
| `backend/kytyplus-patches/0004-bc5-replay-rule.patch` | `backend/kytyplus-patches/` | the tree's change (md5 b4bba8df) |
| `backend/kytyplus-patches/series` | `backend/kytyplus-patches/series` | main's series plus the fourth line |
| `undo0439t.sh` | `experiments/0439-third-title/bake/` | the swap's undo |
| `RECORD-0439t.md` | `experiments/0439-third-title/bake/` | the bake's record with the check runs' table |

`TREE-DIFF`'s line and the README rows (HANDOFF, CLAUDE.md's shared-build line, the patches README) are written at the
swap, from the box's own state then.

## Records worth publishing (`experiments/0439-third-title/`)

- `README.md`: the experiment's record (question, the stalls' and faults' diagnoses, the refuted readings, the
  measurements). Long; scrub the title ids, the save-folder names, and the maintainer's quotes.
- `BAKE-PLAN.md`: the plan as decided.
- `dcc-present-design.md`, `promotion-design.md`: design notes that the README cites.
- `bake/mkbake439.py`, `bake/regen439.py`, `bake/prep0439t.sh`, `bake/betest0439t.sh`, `bake/ck0439t.sh`,
  `bake/shim/`: how the candidate was made and checked; small and generic.

## Kit (not worth publishing: diagnosis scaffolding, title-specific runners, superseded builds)

- `k439/` as a whole: the mk*.py patch chain of the private builds (every census, catcher and switch of the experiment),
  the z*.sh / slot439cs.sh / mw439.sh runners, the analysis tools (tl439.py, mhstat439.py, sr439.py, dec439.sh), the
  black box (bb439.sh) and the test launcher (t3fix0439.sh). Many of these hold the titles' paths.
- `e0439.sh`, `klog0439.sh`, `handoff-*.md`, `bake2-fakelib/`, `logs/`, `TITLE-ID-COMMITS.md`: working files.
- If any piece of `k439/` is wanted later (the black box, dec439.sh, the censuses), it should be published as its own
  cleaned tool under `tools/scripts/`, not as the kit.
