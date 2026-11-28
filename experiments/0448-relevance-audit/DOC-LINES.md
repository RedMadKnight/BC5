# 0448: document lines corrected on 2026-11-28, and the ones left for the maintainer

## Corrected in this change (documents only)

| File | What |
|---|---|
| `docs/HANDOFF.md` | A new state paragraph of 2026-11-28 (the paragraph of 11-26 is marked as history); findings F937 (the audit, the stock census, the on/off run, the private kit) and F938 (the soft CP's marks and the failed fence); status lines on F932, Q41, Q42, Q43, Q44, Q46 and Q49; decision D32 (the lines closed) |
| `docs/PHASES.md` | The table's check date; the third title's open list (the kernel-side stall as a candidate, the ten-ring test module, the marks first) |
| `README.md` | The build script applies every patch of the series, so a build from it needs no module pack either |
| `experiments/0439-third-title/README.md` | A pointer at the sentence that calls the kernel's fault service the universal answer: overturned by exp 0443's section 28.2 |

Rows of `docs/HANDOFF.md` that the new state overturns but that were **not edited in place**, because the rows
themselves carry names this repository's new text avoids, are named in F937 instead: F850, F916, Q14, Q18, Q40, D15.

## Left as they are, with the reason

| File and place | What is stale | Why not changed here |
|---|---|---|
| `README.md`, the paragraph on launcher scripts ("one per kind of image", "the title's own switches (D15)") and the sentence that a `fakelib/` folder counts as a module pack | Per-title launcher switches are a defect since D26; a game's own `fakelib/` is loaded before BC5's re-creations | They describe the launchers as they are today. They change with the launcher proposal (`PROPOSALS.md`), not before |
| `docs/PHASES.md`, the rule that a speed-up with no regression goes into use even when its root cause is not found | It sits beside the newer rules (a faithful change's cost is explained; console behaviour before frame rate) | A rule of the project: the maintainer's to keep or change |
| `docs/HANDOFF.md`, the older state paragraphs and history rows about launcher words (a soft-CP time bound, a learned value) | History | History rows stay; the state paragraph of 11-28 is the current one |
| `backend/kytyplus-patches/README.md` (the patch table stops at 0002; the container build; the learned regions file; "five rows" for one title; `fakelib/` as a pack) | Stale in about fifteen places | It is rewritten with the next bake that changes a patch, in the same commit as `TREE-DIFF`, by whoever bakes |
| `PROMPT.md` (the container build commands, "two patches", the phase prompts for the reference emulator) | Stale | Prompts for people driving a session: the maintainer's file |
| ADRs 0005, 0008, 0009, 0010, 0011, 0013, 0015 | Bodies describe one ring, launcher-set defaults or the container | Decision records keep their text; a superseded one gets a status line from whoever supersedes it. Proposed status lines: 0008 and 0013 "its switch has no reader any more"; 0009 "its body is way 1; way 2 is in use (F846, F850)"; 0015 "superseded by its own amendment" |

## `CLAUDE.md` of the repository: proposed corrections (not applied)

This session does not edit that file on another session's word: it is the standing instruction file every session
loads. The lines below are for the maintainer, or for the top session on his word.

| Where (by content) | Stale | Proposed |
|---|---|---|
| "Repository layout": `backend/ ... kytyplus-patches/ the patch against KytyPlus` | One patch | "the patch series against KytyPlus (`series`, `TREE-DIFF`)"; add `tools/scripts/` (build, install, launchers) |
| "Current state, 2026-11-24" | The whole bullet: bake H, "series (0001, 0002)", tree diff `8a9ed0cf`, "builds are made in the ubuntu distrobox; decided and not done", "bake 2 is a candidate", the three kept launcher words, the pin modules "built and not loaded" | A bullet dated 2026-11-28: the shared builds are stage 1 of bake 2 since 11-26 17:11 (F934), tree diff `5440a94c` = 0001 + 0002 + 0003; built on the host with the private toolchain; the ten-ring module is a test module, stock is the normal boot; the replay rule's bake was withdrawn (F938) |
| "builds happened inside the distrobox ... until its acceptance list has passed, every build is made in the ubuntu container" | The host build is accepted (F928) | One sentence: built on the host with `tools/scripts/bc5-build.sh`; the containers are not used |
| The long KytyPlus bullet: "`kDefaults` unless `KYTY_BC5_SWITCH_DEFAULTS=0`"; "`BC5_GUARD_MAP_RULE` and `BC5_GUARD_PRT_BG` are compiled in, off"; "the title's 20 switch words" with a learn-log word; the removed cross-queue, wake-slice and arena switches described with their undo lines | The tables are forced; the two guard words are gone; the launcher words were removed on 11-24; the switches no longer exist | Cut the bullet to the facts a session needs today (the tree is base + series; where the shared builds are; the launchers' names) and move the bake history to `docs/HANDOFF.md`, where each bake already has its finding |
| "`fakelib/` counts as a pack" (the bakeR bullet) | Reversed on 11-25 | "a game's own `fakelib/` modules are loaded before BC5's re-creations and before any pack" |
| "Known BC-250 hazards": "a libdrm compute ring index is not a fixed hardware queue, the scheduler re-picks among 7 when idle" | True on stock only | Add: "on stock; the test module of exp 0443 pins ten compute rings, one per guest queue" |
| The recorded kernel and Mesa versions | Five generations of history in one bullet | Keep the current pair and the rule to re-record them; the history is in the findings |
| The bullets that name games, a title id and quoted phrases | The repository's rule for new text since 11-26 | Reword when the bullets above are rewritten |
