# Bake 0448f (k): data-writing releases go to memory by default (tag rm448)

An increment on the shared builds of the (j) swap (2026-12-02 23:23:08: tree `6b8f5a1c`, unit `0af37a7e`, export
`direct.cpp` `9feb714c`, `policy.cpp` `85aa4072`, normal `c1cb982d`, lean `576e37d9`, archive `df0b64c5`). Only the
backend's `policy.cpp` changes. (j)'s kit (`../kitF/`), its keep directory `~/bc5-work/bake0448fc` and
`undo0448fc.sh` stay as they are.

Made by `../mkk448.py` in the backend: `src/policy.cpp` `85aa4072` -> `06922dd8`. The unit is unchanged (`0af37a7e`), and
so is `direct.cpp` (`9feb714c`).

### The situation (t1bcn, the first title, 12-02 23:49)

- The GFX dcb writes a cross-queue label with RELEASE_MEM, dw2 DST_SEL 1 (TC_L2): +3881 writes 0x400202d80 = 1.
- The ring 1 head, an acb, stands at its WAIT_REG_MEM64 on that label (+147, dw1 cache-policy bits 25-26 = 2). It never
  sees the value.
- The acb writes 0x400202dc0 later in its stream (+478), and the dcb waits on that write (+12964). Both heads stand.
- A gfx queue reset succeeds and the same job times out again with the same sequence numbers, so the wait is on memory
  state, not on a CP event.
- The labels lie in the GpuOnionMemory view, mapped with the default MTYPE: the guest memory type never reaches the GPU
  mapping (F579).
- TODO(verify): what cache policy 2 means for gfx10 WAIT_REG_MEM64, and how GL2 serves it per MTYPE (AMD PM4 header).

### The run that decided it

za-NW1-000527, the first title on normal `c1cb982d` with `BC5_0439_REL_DST_MEM=1`, on a clean boot:
- ran to 200 s with exit 0 and no GPU line; the last fps line was at 199.6 s with 59 flips/s;
- it was the first clean first-title run on the ten-ring path;
- the rewrite count passed 4,194,305 releases.

On 11-26 the same word had been tried only against the third title's soft-CP timeouts (exp 0439), a different symptom,
with no effect.

### What changes

- `BC5_0439_REL_DST_MEM` is on unless "0" (std::getenv: lean too). Every RELEASE_MEM with DATA_SEL ≠ 0 and DST_SEL 1
  (TC_L2) gets DST_SEL 0 (memory). A release with no data is left as it is.
- `BC5_0439_REL_DST_MEM=0` gives the console's TC_L2 back: the A/B word.
- The rewritten total is printed once at exit (`exp 0448 (tag rm448): N ... in all`). The power-of-two lines stay, for
  a run that ends without exit handlers.
- This is a host difference the BC-250 needs, beside the CS_DONE rewrite in the same loop. The faithful follow-up is
  F579: the guest memory type carried to the GPU mapping.

The lean run also passed with the word: za-SW1-000939, lean `576e37d9`, 200 s, exit 0, no GPU line, 59.05 flips/s,
1 % low 39.9, 30 frames over 50 ms, MemAvailable at least 254 MB (with the NVMe swap).

## The kit (copy to `~/bc5-work/exp0448/bake0448fk-kit`)

| File | md5 | What |
|---|---|---|
| `be-changed/src/policy.cpp` | `06922dd8` | made by `../mkk448.py` from `85aa4072` |
| `be-changed/src/direct.cpp`, `src/state_stack.cpp`, `include/bc5/direct.hpp` | `9feb714c`, `9a6010af`, `296772c3` | (j)'s, unchanged |
| `be-new/include/bc5/` `cs0439.hpp`, `dk0439.hpp`, `sr0439c.hpp` | `8c77f916`, `565f3d80`, `bae0ebee` | (j)'s, unchanged |
| `fkchain.sh` | `202d4556` | the build and the smokes, made by `../mkfk.py` from (j)'s `f4chainF.sh` `aedc03fa` |
| `pins0448fk.inc` | `f743d07b` | OLD_* = the (j) pins; NEW_N, NEW_L, NEW_A from B1 |
| `swap0448fk.sh` | `72e95917` | (j) -> (k): policy.cpp and the three binaries; keep directory `~/bc5-work/bake0448fk`, `*.before-0448fk` |
| `undo0448fk.sh` | `458648da` | (k) -> (j); run it before `undo0448fc.sh` to go back further |

### fkchain.sh, what differs from (j)'s chain

- Its base is the shared state after the (j) swap: the tree's own unit `0af37a7e` and videoOut `64dbbe93`, with no tree
  patch.
- The backend's files are the export's, with `policy.cpp` `85aa4072` -> `06922dd8` from `be-changed/`. Every other
  pinned backend file is checked to be (j)'s.
- Own directories: `fk`, `raw-fk`, `d/priv448fk`, lock `unit-fk.lock`, unit name `x448fk`. The kit is refused unless its
  `policy.cpp` is `06922dd8`.
- Everything else is (j)'s chain: the private build through `box439b3.sh` (a private archive, normal and lean linked on
  it), the backend's unit tests, the three titles with no word on the ten-ring module.

### Box steps (the top's)

1. B1: `systemd-run --user --unit=x448fk --collect ... --setenv=BASE_PINS="<shared() now>" --setenv=F4448_BUILD_ONLY=1
   bash ~/bc5-work/exp0448/bake0448fk-kit/fkchain.sh`, as for (j). Fill NEW_N, NEW_L and NEW_A in `pins0448fk.inc`.
2. The smokes: the same chain without `F4448_BUILD_ONLY` and with `F4448_REUSE=1`.
3. `bash swap0448fk.sh check`, then `DRY_PATHS=... bash swap0448fk.sh swap`.

### Checks on the laptop

- `mkk448.py`'s changed lines compiled alone against a stub with `-Wall -Wextra -Werror` and ran on the t1bcn release
  (`c0064900 00200504 40010000 00202d80 4 1`):
  - default: dw2 `40010000` -> `40000000`, and the exit total printed;
  - `=0`: dw2 unchanged and no line;
  - a release with no data (dw2 `00010000`): unchanged in both.
- `fkchain.sh` on a stand-in home (the real unit, videoOut, `switch_defaults.hpp` and tree headers, (j)'s backend files,
  stub box commands), with `F4448_BUILD_ONLY=1`:
  - it passed the refusals and the prep: unit `0af37a7e` -> `0af37a7e`, 27 tree files, `be/src/policy.cpp` `06922dd8`;
  - it stopped where expected, at `box439b3.sh`'s shared-state check (the stand-in's BASE_PINS).
- `swap0448fk.sh` and `undo0448fk.sh` on a stand-in with dummy binaries:
  - swap: check, lock, keep, copy in, read back, the shortcut check, lock released;
  - `check` after the swap refuses (the export is no longer `85aa4072`);
  - undo: (j) restored and read back;
  - a failed swap undid itself (a first stand-in's binaries were not executable).
- Not compiled here as a whole: B1 builds it. The start line and the count lines print in lean too, because the
  archive is shared by normal and lean; that class is listed for the backend's lean form (`BC5_0448_BE_PROBES`).
