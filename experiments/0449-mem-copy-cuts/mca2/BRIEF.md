# Kit mca2: common brief for every part (read this first, then your own part's task)

BC5 is a PS5 emulator host for one fixed Linux machine ("the box"). Its main unit `bc5LleAgc.cpp` walks and copies
the title's GPU command buffers many times before the kernel submit. A read-only audit
(`<laptop-work>\notes\mem-copy-audit\PASSES.md`, `PLAN.md`, and the detailed
`parts\passes-unit-submit.md`, `parts\passes-memory-other.md`, `parts\passes-backend.md`) listed the passes.
Kit mca1 (`<laptop-work>\notes\mca1\`, read its `README.md` and every file in `kit\`) is the model for
style, structure and proof. You build ONE PART of the next kit, mca2, in your own folder.

## Hard limits

- Laptop only. NO ssh, no remote machine, no network. NO git command that changes anything. Do not edit any file
  outside your part's folder `<laptop-work>\notes\mca2\<part>\` (and scratch files under it in a
  `work\` subfolder that you delete at the end, keeping one dry-run output file). Never edit the sources you read.
- Nothing you write may name a game by title or id, a person, or a home directory path. Say "first title",
  "second title", "third title".

## Sources (read-only)

- The unit, LF line ends, md5 49237a33ba243ba855af4040a077eba8, 17,235 lines:
  `<laptop-scratch>\unit-lf\src\libs\bc5LleAgc.cpp`
  with its own headers beside it in `...\unit-lf\src\bc5\` (env_rule.hpp, fp0439.hpp, cw0439.hpp, ...). The unit
  also includes backend headers as `"bc5/<name>.hpp"`.
- The backend: `<laptop-work>\bc5\backend\src\*.cpp`, `include\bc5\*.hpp` (direct.hpp,
  mapping_index.hpp, policy.hpp, ib_chain.hpp, full_state.hpp, ...). The backend's policy table header is generated:
  see how `mca1\kit\dryrun.sh` makes `policy_tsv.hpp`.
- The whole unit builds only on the box (it needs the emulator tree). `direct.cpp` needs libdrm and does not compile
  on the laptop. Device-free backend files (policy.cpp, indirect_check.cpp, full_state.cpp, reg_catch.cpp,
  state_stack.cpp, ...) do compile here.

## The maintainer's rules that shape the work

- A change must leave what the GPU receives byte-identical and must not change WHEN or WHETHER anything is mapped,
  submitted, waited for or signalled. It only removes a repeated read, walk or copy.
- Universal, decided at run time from the buffer in hand: nothing keyed to a title, nothing learned or kept across
  runs, no file.
- New acceptance rule (2026-12-01): a cut that simplifies and reads or writes less is deployed even with no
  measurable gain, unless the pass prevents a real bug. So every cut ships in two forms:
  1. **the test form**: behind its own word, default OFF, ON only when the word is exactly "1", read once with plain
     `std::getenv` (so the lean and the normal build both read it; do NOT use `BC5_DIAG_ENV`, which is a null pointer
     in lean), plus the compare word below;
  2. **the "after acceptance" form**: a second patcher, applied to the ORIGINAL unit (not on top of the test form),
     that removes the old path, the word and the compare word entirely. It should be less code than today, and you
     say plainly where it is not.
- **Compare word `BC5_MCA_CHECK=1`** (exactly "1", plain getenv): with it, the cut that is on ALSO runs the old code,
  the two results are compared, the OLD result is the one used, differences are counted per kind and the first 16
  printed to stderr; a summary line `bc5-direct: mca2 <part> ...` with the counts (how often the cut took, how often
  it fell back, DIFFERENCES n) at most every few thousand uses and from a function the caller can invoke. In the
  normal build only is fine for printing, but the comparison itself must work in both builds.
- A pass that prevents a real bug stays: if you find that one of the "duplicates" you were given is in fact needed
  (it sees newer guest memory on purpose, or it runs under a different lock for a reason), do NOT remove it; name the
  reason with file:line and the experiment or finding the comment cites, and leave it out.

## What each part delivers, in its folder

1. `<part>.hpp`: the new logic that needs no device and no emulator (pure functions on spans, vectors, small
   structs), so that it compiles and is tested on the laptop. The patcher installs it as `src/bc5/<name>.hpp` in the
   emulator tree (copy beside the patcher, like `mca.hpp` in mca1).
2. `test_<part>.cpp`: holds the new logic against word-for-word copies of the old code over random and hostile
   inputs; prints `PASS` and exits 0 only with no difference. Check that the test can fail (mutate once by hand, say
   so in your report).
3. `mk<part>.py`: the test-form patcher for `bc5LleAgc.cpp` (argument: the directory holding it). Like
   `mca1\kit\mkmca_unit.py`: exact-text anchors each asserted to occur once, the facts the change rests on asserted
   in the file being patched, LF or CRLF kept as found, `#if`/`#endif` balance checked, refusal on a second run
   (the file already names `mca2 <part>`), md5 before and after printed. Every inserted line carries a comment
   `// kit mca2 (<part>)`. Use anchors that no other part is likely to touch: do not re-indent or rewrite whole
   functions; insert small call sites.
4. `mk<part>_final.py`: the after-acceptance patcher for the ORIGINAL unit, same safeguards.
5. `standin_<part>.py`: cuts the changed blocks out of the PATCHED unit, text unchanged, puts them between
   stand-ins and produces a program that runs old and new over generated inputs; compiled twice, with and without
   `-DBC5_LEAN`, both must compile with `-std=c++20 -Wall -Wextra -Werror` and print the same hash with the word off,
   on, and on with `BC5_MCA_CHECK=1`, DIFFERENCES 0. If a block cannot be cut out and compiled alone, compile what
   can be and say exactly which lines were never compiled.
6. `dryrun_<part>.sh <unit dir> <new work dir>`: runs 2, 3 (and its refusal on a second run), 4 on a second copy, and
   5; prints `dryrun <part>: PASS` only when everything holds. Keep its output as `dryrun-<part>-laptop.txt`.
7. `NOTES-<part>.md`: (a) closed-register check FIRST: grep `<laptop-work>\bc5\experiments\*\README.md`
   and `<laptop-work>\bc5\docs\HANDOFF.md` for earlier attempts at this cut; quote each Verdict; say
   whether it was rejected only for "no gain" (then it is a candidate again under the new rule) or because it changed
   behaviour or prevented a bug; (b) every line touched, with file:line of the original; (c) what is kept between
   walks and exactly what invalidates it; (d) which reads, walks or copies go, counted per buffer / per poll / per
   layout change, and which stay and why (name the bug and its record for each that stays); (e) what the compare
   word compares; (f) what you could NOT verify (lines you did not read, blocks that never compiled, assumptions).

## Tools on this laptop (Windows, Git Bash)

- C++ compiler: `"/c/Program Files/Microsoft Visual Studio/18/Community/VC/Tools/Llvm/x64/bin/clang++.exe"`
  (clang 22, msvc target). Add `-D_CRT_SECURE_NO_WARNINGS`. It builds and runs programs.
- Python: `"/c/Program Files/Python314/python"`, run scripts with `-I`. It cannot open `/c/...` paths: pass
  `"$(cygpath -w "$path")"`. Its `print` writes CRLF into pipes.
- Write every file that contains backslashes (Python patchers with C++ text, C++ sources, shell scripts) with the
  Write tool, never through a shell heredoc: heredocs mangle `\n` and `\\`. After writing a `.sh`, check it has no
  CR (`tr -cd '\r' < f | wc -c` must print 0) and passes `bash -n`.
- Do not run Python from the system temp directory; keep scripts in your part's folder.
- `rm -rf` only with a literal absolute path.

## Your final reply (to the session that started you)

The folder path; the dry run's last lines; the counts of (d); the list of (f); and any finding that a "duplicate" is
really needed. Be exact, and say plainly what is not done.
