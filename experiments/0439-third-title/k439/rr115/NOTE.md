# priv115's replay rule with a positive flag (11-28, the top session's item 3)

- **The header and its test:** `include/bc5/replay_rule.hpp` and `replay_rule_test.cpp`. The rules act only when `gpu_ran` is set: the submit path
  ran the whole buffer on the GPU and recorded no per-packet marks. Empty marks alone no longer count.
- **The new case:** "empty marks, not GPU-run: the replay executes everything". With the test unchanged, the 0439t header fails 9
  of the 37 checks and this header passes all of them (laptop, VS clang++ -std=c++20, the bake's Catch2 shim).
- **Not done yet: the host side.** `gpu_ran` must be set at the one submit path that runs a dcb on the GPU without marks.
  - Which path that is in the kit is the record's open "not traced" item. On the shared tree no such path exists:
    there every dcb the GPU took gets marks, so the flag is never set and the rule never acts.
  - priv115 therefore needs a census first. At each dcb replay with empty marks, it would count where the replay came
    from: a failed submission, a post from the chain slot, or an early return in submit or submit_one / submit_now.
    The flag goes where that census shows a GPU-run buffer.
  - Until then, no build may carry the rule on the old inference. That includes the test shortcut's priv113
    (REPLAY_HOST_ONLY=1).
