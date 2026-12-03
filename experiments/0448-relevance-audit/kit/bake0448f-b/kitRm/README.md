# Bake 0448f kitRm: kitRl plus three backend candidate fixes (tags ip448, pm448, rl448)

The unit is kitRl's `b75b6256`, unchanged: it carries pf448, the post-filter catcher (normal only, `BC5_0448_PF=1`).
The backend export's `src/direct.cpp` (9feb714c -> `344d2b50`) and `src/policy.cpp` (06922dd8 -> `47882e86`) change,
made by `../mkbe448m.py` (`64ac0d7b`). Each change has its own word, on unless "0" (the new behaviour); `=0` gives
today's. It is a test build. The swap replaces the two backend files (`BE_CHANGED`), and its undo puts them back.

## The changes

**ip448, `BC5_0448_IB_INPLACE`** (direct.cpp): an IB that the submitted buffer calls or chains to (a "piece") runs
from the guest's own memory, as the console's CP reads it, instead of from BC5's scratch copy taken at submit. This
happens when all of these hold:
- the filter left it exactly as it is: no packet dropped or rewritten, no block or restore added;
- the GPU has its whole range mapped;
- every IB it calls in turn runs in place too, because its packets are the guest's and are never re-pointed.

Otherwise the copy runs, as today. One line at powers of two counts the pieces run in place and the pieces copied,
with the reason: changed by the filter, not GPU-mapped, a block or restore, or calling a copied piece.

Limit: the submitted root itself is not in place. The unit hands the backend a host buffer: an acb with its CS prefix
(`submit #… acb 523 dwords at 0x7f…`), or a dcb chain or piece (`dcb … at 0x55…`). The unit builds those copies, and
running the root in place is the next kit's step (B below). The line will also show how many pieces the filter changes:
every RELEASE_MEM or EVENT_WRITE_EOP that raises an interrupt is changed (INT_SEL cleared), so such a piece is always
copied.

**pm448, `BC5_0448_PM4_PASS`** (policy.cpp): CONTEXT_REG_RMW (0x51), PREAMBLE_CNTL (0x4a) and a SET_SH_REG of the
single register 0x2e80 pass instead of being NOP-ed. pm4-policy.tsv is unchanged; the code overrides its verdict for
these three. On a compute ring, 0x51 is still dropped as graphics-only.

**rl448, `BC5_0448_REL_L2`** (policy.cpp): RELEASE_MEM's data write keeps the guest's DST_SEL (TC_L2) instead of the
rewrite to MEM (uc439/rm448). With `=0` the rewrite comes back. `BC5_0439_REL_DST_MEM=0` still turns it off.

What the CPU side then needs: with TC_L2 the data sits in the GPU's L2 until it is written back.
- Other GPU queues read through the same L2, so they see it at once.
- The CPU sees it once the line is written back: at the latest when the job's own fence RELEASE_MEM flushes and writes
  back L2 at its end, or earlier on eviction.
- Readers that may see a value late:
  - the soft CP's CPU-served waits on a label that a running job writes (mostly flip labels and the waits not kept for
    the GPU);
  - the title's CPU polling a label while the writer job still runs.

  Both now see the value late, not never. The MTYPE of the guest's GTT mappings decides how late, and that is not
  checked here (TODO(verify)). If the first title's slot labels or counters then read stale on the CPU side, the
  fix is a GL2 writeback where the PS5's onion coherency does it, not the DST_SEL rewrite.

## Not changed, from the request

Item 1, the post-filter catcher, is in the unit (pf448, from kitRl). Items 3 to 6 of the removal order (flip labels in
GPU memory and the host flag handling removed, every guest page GPU-mapped, the offset drops) are the next kit.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frm-kit`)

The unit as for kitRl (`mkr448l.py`, b75b6256). The backend files are in the kit's `be-changed/`; the chain checks the
export's old md5s and copies them in. Then B1 with `--unit=x448frm` and `F4448_BUILD_ONLY=1`. The backend tests run
with the build.

## The kit (made by `../mkfrm.py`, `30b09265`, from kitRl's files and mkbe448m.py's output)

| File | md5 |
|---|---|
| `frmchain.sh` | `92166fbb` (UX `b75b6256`; BC: direct.cpp -> 344d2b50, policy.cpp -> 47882e86; EXTRA_GAINED adds the three words) |
| `pins0448frm.inc` | `f9dfcf95` (PARTS + ip448 + pm448 + rl448; BE_CHANGED the two files) |
| `swap0448frm.sh` / `undo0448frm.sh` | `f0b840a6` / `2af529b7` |
| `be-changed/src/direct.cpp`, `be-changed/src/policy.cpp` | `344d2b50`, `47882e86` |

## Laptop check

- policy.cpp was built with the backend's `reg_catch.cpp` and a generated policy table, and run on test packets:
  - word on: 0x51, 0x4a and SH 0x2e80 pass, and RELEASE_MEM keeps DST_SEL TC_L2 (`0x40010000`);
  - `BC5_0448_PM4_PASS=0 BC5_0448_REL_L2=0`: the three are NOP-ed and the rewrite gives `0x40000000`, as today.
- direct.cpp was not compiled here (it needs libdrm). B1 builds it, and the backend tests run with it.
