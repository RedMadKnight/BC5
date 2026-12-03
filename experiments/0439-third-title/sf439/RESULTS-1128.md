# sf439: the results of x439sf (11-28 05:28-07:32, boot 470a1351, stock)

- **Builds:** privsf lean `45987040`, normal `34427757` (live tree + `mksf439.py` second form), against the shared lean
  `17cfa2a2`.
- **Window:** lean figures are MangoHud's frames: 40-170 s for the first and third titles, 260-460 s for the second.
- **Health:** 0 GPU lines; every run ended with exit 0.

## The chain's own functions did not exist (LESSONS R84)

- **The bug:** `sfchain439.sh` and `nbchain439.sh` opened with
  `: "${BASE_PINS:?... box439b3.sh's shared() ...}"`. Inside a double-quoted `${X:?word}`, bash takes the `'` as the
  start of a single-quoted string.
  - Everything up to the next `'` in the file became the `:` builtin's argument, including the definitions of `say`,
    `gk`, `r55` and `census`.
  - The quotes still balanced, so `bash -n` passed. A `bash -x` of the first 26 lines on the box shows it: the
    argument ends with `| cut -c1-8)`, text from a later line.
- **The effect:** every call ended in "command not found". There was no R55 stop and no census line in the chain's
  output, in this chain or in x439nb. No GPU line occurred, and the runs themselves are complete.
- **Fixed:** the message has no apostrophe now, and a start check refuses when the functions are missing (commit
  971f23a5). That check only helps when the swallowed span ends before it; the real guard is the corrected message.

## The census, read from the privsf normal runs' journals (copies in `notes/sf439-census/`)

| Run (capture) | Title, mode, fix | s | dcb replays | marks not covering: behind a failed job / chain post / direct | of these, another buffer's entry only | early returns | main pass sizes seen (10-s lines) |
|---|---|---|---|---|---|---|---|
| 0542 PN5 | first, route, fix on | 190 | 66,184 | 0 / 0 / 0 | 0 | 0 | 1216x684 x9, 3840x2160 x7, 2432x1368 x2, 3328x1872 x1 |
| 0627 PN1 | second, slot 4, RT on, fix on | 470 | 877,033 | 0 / 1,748 (37.2 per 10 s) / 0 | 381 | 0 | 2560x1440 x32, 1664x936 x8, 3840x2160 x4, 832x468 x3 |
| 0635 PN1 | second, `BC5_0439_SF_GUARD=0` | 470 | 872,193 | 0 / 1,738 (37.0 per 10 s) / 0 | 550 | 0 | 2560x1440 x31, 1664x936 x6, 3840x2160 x5, 832x468 x5 |
| 0657 | third, Performance, fix on | 170 | 8,457 | 0 / 2 / 0 | 2 | 0 | not seen x17 |
| 0715 | third, Quality, fix on | 170 | 6,525 | 0 / 8 / 0 | 8 | 0 | not seen x17 |
| 0732 | third, Ray Tracing, fix on | 170 | 6,388 | 0 / 6 / 0 | 6 | 0 | not seen x17 |

- **The guard fix changes nothing measurable:** the second title has 37 per 10 s with it on and with it off.
  - So the second title's uncovered chain posts do not come from the clear the fix guards.
  - The census's label "GPU-run" is too strong. The category counts chain posts that are not behind a failed job and
    whose marks do not cover their buffer.
  - That also includes buffers the GPU never took, because the chain never got a segment of them: a dcb whose packets
    the filter keeps all on the CPU leaves no segment and no marks. For such a buffer the full CPU replay is correct.
  - The next census needs a field per held replay: did its own submit append a segment (ok or pending)? Only that
    population is "GPU-run, marks lost".
- **For exp 0448: which it is.** I think claim 4's path is not the source of these replays, not that the fix fails to act. The count is the same with the fix on and off (37.2 against 37.0), and 22-31 % of the counted posts had only another buffer's entry. So most of the category are buffers whose own submit appended no chain segment (filtered wholly to the CPU, so no marks of their own), whose full CPU replay is correct; the per-replay segment field decides it.
- **The first title's long frames are not sf439's:** they fall at its save load on both builds (the shared build once had 10.5 s there).
- **The third title has nearly none** (2-8 in 170 s, all with another buffer's entry only), which fits the equal fps.
- **Failed jobs and early returns:** none in any run.
- **Render size:** the shared layout's answer is still missing.
  - The census's main pass is exp 0047's F2-menu tracker (the last colour target and depth buffer of the same size).
  - It never sees the third title, which binds its targets through LOAD_CONTEXT_REG tables (as sc111 found).
  - It jumps between passes on the first and second titles, so it is not the main 3D view.
  - sc112/sc113's table scan has to be ported into the census to answer whether the shared layout sits at 1080p.
- **Timestamps:** the shared tree has no timestamp census (ts110 is kit code); not measured.

## Lean A/B (S = shared lean 17cfa2a2, C = privsf lean 45987040)

| Title, mode | S | C | C | S |
|---|---|---|---|---|
| first (route) | 58.60 | 56.00 | 56.60 | 57.89 |
| second (slot 4, RT on; warming run 32.29 before) | 29.65 | 31.89 | 30.90 | 28.93 |
| third, Performance | 25.61 | 25.73 | 24.18 | 24.14 |
| third, Quality | 17.97 | 17.97 | 17.48 | 18.09 |
| third, Ray Tracing | 18.42 | 18.31 | 18.41 | 16.74 |

- **The third title:** equal in all three modes.
- **The second title:** the candidate is higher on both runs, but the series runs S C C S and the S runs fall from 29.65
  to 28.93. Not a verdict.
- **The first title's lower average is the single frame at the save load.**
  - Both privsf runs have one long frame at 70-71 s into the log: 5,100 ms and 3,933 ms.
  - The shared runs have theirs at 67 s: 934 ms and 1,217 ms.
  - Measured from 85 to 170 s, after the load, the builds are equal: privsf 58.90 and 59.08, shared 59.62 and 59.17
    flips/s, a gap inside the shared runs' own spread.
  - The load frame also varies on the shared build: 10,500 ms at 79 s in x439nb's SL1 (00:22, 51.61 flips/s), and
    5,165 ms and 7,167 ms in 0439n's runs.
  - Two runs each cannot say whether privsf lengthens it.
  - Claim 2's fence end is not involved: no record was written, and the game continued.
  - The slot field's lock is taken only around existing slot operations. Its effect at the load is not measured.
  - **What decides it:** a run series that measures the load frame alone (6 S and 6 C, the route's load, the longest
    frame between 60 and 85 s).
