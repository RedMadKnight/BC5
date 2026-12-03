# Exp 0448's kit audit, points 1 and 3, read against priv113's own code (11-28 night)

Read only. The sources are priv113's (`~/bc5-work/exp0439/d2/priv113/src`, unit `bc5LleAgc.cpp` md5 `9f7ec3c3`, copied to
the laptop's notes folder) and the live tree's (`b479b513`). Nothing was run.

1. **The kit reaches the slot's marks loss once per frame: confirmed by reading.**
   - `Direct::submit` declares `EfAtEnd` first (line 15816), so its `ef_run_due` runs after the `ChainInSubmit` guard.
   - With a due flip it calls `chain_flush(1)`, and `chain_submit` ends by moving the marks into the slot and, with the
     chain empty, posting the held replays and clearing the marks (11016-11018).
   - The caller pushes the marker buffer's own replay only after `submit` returns, so it is posted with empty marks.
   - One flip per frame fits "63 of 126 dcb replays per 10 s with no marks" (c109, priv111 normal, stock, Performance).
     That count is a fit, not a proof.
   - "No kit path submits without marks" was not checked across all 89 scripts; this path alone does not need such one.
   - `BC5_0439_EOP_FLIP=1` is in the test shortcut's layout words, so it applies on stock as well.
2. Not checked here. Arms (a) and (c) of `k439/wk439.sh` measure the EOP flip and VA_DEFER on stock. The lean
   build's diagnostic leftovers are for the shortcut's next build.
3. **Shared tree: a marks vector can be non-empty and cover nothing.** Accepted for the census: `mksf439.py`'s census
   now counts a replay whose marks do not cover its own buffer, not an empty vector. The flip's decompress job (submitted
   outside the chain) leaving its entry for the next buffer is not traced line by line here.
   - The claim that the EOP flip's stream-order rule covers only the top-level served wait was not checked.
