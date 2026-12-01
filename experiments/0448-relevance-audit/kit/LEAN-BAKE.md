# 0448: the lean bake, cut 1 (inputs; nothing built yet)

`mk0448l.py` edits the unit on top of the dead-code cut; `prep0448a.sh` applies it when `L448` is set; the chain
(`chain0448a.sh`, `L448=jg`) then builds into its own private directory and prints, for the shared and the private
binaries, the file size, the text size, the count of strings and the count of BC5's own texts. The normal build is
not changed by this cut: every edit is an `#ifdef BC5_LEAN` branch beside the code as it is.

## What the reading changed in the plan

`PHASE2-PLAN.md` listed ten tags by source lines, taken from "what is not inside the lean guard". Reading the gates
themselves shows that most of that source is probably **not in the lean binary already**:

- A diagnostic word is read through a macro that is a null pointer in lean. A gate of the usual form (a `static const`
  set by a small lambda that only reads the word) is then a compile-time constant, and the code behind it is the
  optimiser's to drop. Of the unit's 28 gates of that form with a diagnostic word, **24 are pure** and fold; 4 have a
  side effect in their initialiser (a journal or stderr line) and do not.
- So the size of the leak is a question for a measurement, not for a line count. The chain now makes it: BC5's own
  texts in the shared lean binary against the shared normal one.

What certainly does not fold is what no gate guards:

| Tag | What | Why it stays in the lean binary today | Cut 1 |
|---|---|---|---|
| j | The journal: about 300 call sites in the unit | `journal()` is an ordinary variadic function that returns at once in lean (its directory is never set there); each call still evaluates and passes its arguments and keeps its format string | In lean it is an empty inline function. Arguments are evaluated exactly as before, so nothing changes even where an argument has a side effect; the call and the string go |
| g | Gates with a side effect in their initialiser | The side effect keeps the gate from being a constant | One of four: `fl_crumbs_on()`, the gate of the fast-launch crumbs block (the unit's largest diagnostic block). The other three (`BC5_GUARD_LAZY_BY_DATA`, `BC5_GUARD_BYDATA_NAMES`, the meshlet switches) need their bodies read first |

## Left for later cuts

- The per-submit clock reads whose only readers are the stat, profile and journal lines: about 10 in the host's
  submit, 2 to 3 at the flip. They are plain statements, not behind a gate: each needs its consumer checked.
- The start-up stderr lines outside any guard (about 160 statements over five files).
- The 73 test seams (`extern "C"`, so the linker keeps them).
- The backend: one archive for both builds, no lean form; about 20 clock reads per submit. It needs the decision the
  plan names (a lean archive beside the normal one).

## Checked, and not

- Dry-applied on the live unit and on the unit after the dead-code cut: 2 edits, 12 lines added; a second
  application is refused; the unit's `#if` / `#endif` count grows by exactly the two edits.
- The prep's stand-in run with `L448=jg`: the unit goes `b479b513` to `1d6fb1b1` (dead-code cut plus this one).
- **Not compiled.** Two things the first build will show: (1) helper functions used only by the journal become unused
  in lean, which is a warning, and the tree already compiles with unreferenced static functions in it; (2) whether the
  compiler drops the calls to the empty function. If the lean text size does not fall, the next form is a lean macro
  for the call sites, which needs every call's arguments checked for side effects first.
- **What success looks like:** the private normal binary's text equal to the dead-code build's; the private lean
  binary's text and its count of BC5 texts lower; the smokes and a lean A/B unchanged.

## Measured on the box (2026-11-28, the top session's run of the chain's size table; stock, the shared builds)

| Build | File bytes | Text bytes | Strings of 8+ | BC5 texts | Switch words |
|---|---|---|---|---|---|
| shared lean `17cfa2a2` | 173,816,656 | 18,919,714 | 365,539 | 808 | 523 |
| shared normal `36e5233f` | 175,934,000 | 19,271,783 | 371,365 | 1,141 | 661 |
| private lean, dead-code cut 1 | 173,805,088 | 18,916,826 | 365,421 | 807 | 522 |
| private normal, dead-code cut 1 | 175,908,096 | 19,264,479 | 371,156 | 1,124 | 647 |

**What it says about the reading above.** The lean binary's text is only 352 KB (1.8 %) smaller than the normal one's,
and it carries 808 of the normal build's 1,141 BC5 texts. Of those 808, 523 are switch words; the rest, at least 285,
are other BC5 texts (the normal build has 480 such). So "most diagnostic source is probably not in the lean binary
already" is **not supported by the measurement**: gates that fold remove their branches, but well over half of the
normal build's BC5 texts and four fifths of its switch words are still in lean. The section C rows on the lean build
stand as first written, with this table as their size. The journal (tag j) is the first cut because its about 300
call sites are the largest single group of those texts; the count after it says how much is left for the other tags.

**The switch words in lean (523)** are a finding of their own: the rule of 11-15 was that the lean build compiles
every diagnostic switch out, and the lean word count is reported separately at each bake. Which of the 523 are
behaviour words that must stay (the defaults tables, configuration) and which are diagnostic words read through a
plain `getenv` is the next list to make; it needs no build.

**Corrected after the binary's own word list was sorted (`LEAN-WORDS.md`).** The "switch words" column above counts
every word-shaped string. In the lean binary 417 of them are names of C++ constants kept by the debug information, and
105 are switch words; the normal binary has the same 417 and 230 switch words. So "523 switch words in lean" was wrong
as a count of switches. What stands: the lean binary holds 105 switch words, 8 of them diagnostic, and at least 285
other BC5 texts against the normal build's 494, with a text section 1.8 % smaller.

## The lean cut 1 as built (x448ln, 2026-11-28): what the size table says, and what it cannot say

| Build | Text bytes | Strings of 8+ | "BC5 texts" | md5 |
|---|---|---|---|---|
| Dead-code cut, lean | 18,916,826 | 365,421 | 807 | `664a7930` |
| Dead-code cut + lean cut `jg`, lean | 18,909,034 (-7,792) | 365,404 (-17) | 807 | `0f8806e0` |
| Dead-code cut + lean cut `jg`, normal | 19,264,479 (equal, as required) | 371,155 | 1,124 | `58be37ec` |

Smokes clean on all three titles (58.25, 32.80, 25.83 flips/s), backend tests passed.

- **The "BC5 texts" column cannot show the journal's strings.** Its filter matches experiment numbers, tags,
  `[bc5`, `bc5-direct:` and switch words; most of the journal's format strings carry none of these. 807 against 807
  says nothing either way.
- **The column that can is "strings of 8+", and it fell by 17, not by hundreds.** The lean view of the unit has 284
  journal calls with a format literal (223 distinct probes of 10 or more plain characters). So one of two things holds,
  and the counts alone do not tell which:
  1. the calls went and most of their strings were not in the lean binary before either (their call sites sit behind
     gates that already folded), so 17 strings were all there was to drop; or
  2. the strings are still there although the function is empty.
- **One read-only command decides it:** `kit/jstrings448.py` takes the format literal of every journal call from the
  unit, in the lean-compiled set and the normal-only set, and counts per binary how many of their probes occur in the
  file. On the box:
  `python3 -I jstrings448.py <the private build's bc5LleAgc.cpp> <shared lean> <priv448a lean> <priv448al lean> <priv448al normal>`.
  Reading: the normal binary should hold nearly all 223 (the tool's own check); if the lean binaries hold few and the
  cut one fewer, case 1; if the cut lean one still holds most, case 2.
- **Is the macro form needed?** Only in case 2. An empty inline function that takes the literal and does nothing
  leaves the literal unreferenced after inlining, and an unreferenced literal is not emitted; if the strings are
  still there, the calls were not inlined (a variadic function is a known case where an optimiser may decline), and
  then a macro that expands to nothing is the form that cannot fail. Its one difference: arguments are no longer
  evaluated. A scan of all 307 journal calls finds 2 whose arguments have a side effect, both resets of diagnostic
  counters in the two "pieces" summary lines; nothing else changes.
- **What the 7.8 KB is, either way:** the calls' argument passing and the crumbs block behind tag g.

## The probe's answer (run on the box by the top session, 2026-11-28): case 1; the macro form is dropped

| Binary | Lean-compiled probes present (of 222) | Normal-only probes present (of 15) |
|---|---|---|
| Shared lean `17cfa2a2` | 11 | 0 |
| Dead-code cut, lean `664a7930` | 11 | 0 |
| Dead-code cut + lean cut `jg`, lean `0f8806e0` | 11 | 0 |
| Dead-code cut + lean cut `jg`, normal `58be37ec` | 211 | 15 |

- **The journal's format strings were already absent from lean before the cut.** The function returned at once and
  the optimiser had already dropped the literals; what the cut took is the calls themselves (7.8 KB of text).
- **The macro form is not needed** and leaves the plan.
- **What keeps the 11:** not the journal. A probe is a run of plain characters, and the same run also stands in
  another literal that lean does compile: a line printed to stderr beside the journal line, a text built with
  snprintf, or a literal of another file. A scan of the source finds 16 lean-compiled probes whose text also occurs
  in the unit outside a journal call or in another file of the tree or the backend (for example the fault line of a
  timeout, the two "timeout probe" prefixes, the acb-inherit and acb-restore lines, the flip-time line, " import 0x"
  in the backend). Some of the 16 are matches in comments, which is why the binary shows 11. They are stderr and
  message texts of their own, to be judged with the start-up and fault lines, not with the journal.
  `jstrings448.py --list` prints which probes a binary holds.
- **The normal binary's 211 of 222** is the tool's self-check: 11 lean-compiled journal calls sit behind something
  the normal build also folds, or their probe is split by the compiler's string merging; not followed.

## The lean cut 2 (2026-11-28): the CPU tests' seams and the journal's word, as inputs; not built

`mk0448s.py --tags sq`, applied by `prep0448a.sh` when `S448=sq` (after the lean cut 1, `L448=jg`; the private
directory gets an "s").

| Tag | What goes from lean | How it is found, and why nothing changes | Size |
|---|---|---|---|
| s | The CPU tests' seams: `extern "C"` functions that exist so a test program, which compiles the unit itself, can reach an internal | Found, not listed: every `extern "C"` definition of the unit whose name occurs nowhere else in the tree and nowhere else in the unit's code. The emulator calls none; external linkage alone kept them and what they reach in every build | 60 seams in 6 blocks, 417 lines under the lean guard |
| q | The reader of `BC5_DIRECT_JOURNAL_QUIET` and the word's row of the defaults table | Its two callers were the journal (gone from lean with cut 1's tag j) and one seam (gone with s); the script checks that no lean-compiled caller is left | 1 function, 1 row |

- **Kept:** the four `extern "C"` functions other units call (the surface watch and the two draw-context functions,
  the latter in both branches of their conditional) and one declaration.
- **The normal build is unchanged:** the patched unit minus the added guard lines is the unit before, line for line
  (checked off the box); the lean view loses 427 lines.
- **Expected word change:** lean loses `BC5_DIRECT_JOURNAL_QUIET` and nothing else; normal keeps every word. One of
  the eight diagnostic words of `LEAN-WORDS.md` is then gone from lean.
- **Result on cut 1 + lean cut 1's files:** the unit -> `2fac4094`, `switch_defaults.hpp` `20a9663f` -> `930325ba`.
- **Not compiled.** The risk is a lean-compiled line that uses something a wrapped block defines. The script wraps
  only the seams' own lines (no file-scope state between them fell inside a block), and a seam's name has no other
  user by construction, so the risk is a type or helper declared inside a seam's block: none seen.
- **New lean warnings to expect:** helpers and state that only seams used are now unused in lean (the build is not
  warnings-as-errors). They are the next thing to wrap, from the warning list of this build.
- **The CPU tests** compile the unit without the lean definition, so they keep their seams. Not rerun here.
- Run line: the chain's, with `--setenv=L448=jg --setenv=S448=sq` (and `BASE_PINS`); it builds into
  `priv448als`. The normal binary's text must equal the lean-cut-1 build's (19,264,479 on today's base).
