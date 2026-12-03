# Bake 0448f kitRp: kitRo plus rule 2, a writable map imported whole only on GPU-write evidence (tag pr448)

The unit becomes `e9817e4f` by `../mkr448p.py` (`01b5bc80`) on kitRo's `5879c9fe`. The backend is kitRo's. The new
word is `BC5_0448_WRITE_PROMOTE`, on unless "0". It is a test build. The swap has the shared (k) as its base, with
kitRo's three backend files.

The rule is `../../../DECL-RESULTS.md` section 6, rule 2. The memory finding it answers is in `DECLARED-MEMORY.md`
section 6. Today mw439 (`BC5_DIRECT_EAGER_GPU_WRITE=1`, a soft default) imports every GPU-writable direct map whole at
its map call. On the first title that is all 12,406 MiB, of which about 4.3 GiB are pages nobody wrote. The import makes
those pages real and pins them. Every failing first-title record today had MemAvailable 0.41-0.79 GB.

## What changes

With the word on:
- A GPU-writable direct map is imported whole only once the command stream shows the GPU writing into it. "GPU-writable"
  means the title's map call carries protection bit 0x20 and the map has no by-data name. The import happens before
  that submit.
- The evidence:
  - the address of a label write in the buffer or in a piece it calls or chains to: RELEASE_MEM or EVENT_WRITE_EOP
    with 32- or 64-bit data, or WRITE_DATA to memory (`pr448_scan`, before `hint_targets` in the prepare step);
  - the base of a colour or depth target (`hint_targets`). For a target in a GPU-writable map, the map itself is
    promoted instead of the 32-MiB window around the base.
- The map is the unit: the title's own map call gives the extent. A promoted map stays whole. The view list's
  signature now includes the eager flag, so the direct sync sees a promotion.
- Everything else stays with the by-data import and the zero cover, as without mw439.
- `=0` gives mw439's behaviour back, whatever `BC5_DIRECT_EAGER_GPU_WRITE` says.

No list, no size, no title id: the rule uses the title's map calls and the command stream before each submit.

## What it prints (stderr)

- **Normal and lean**: one line per map promoted (the first 64, then at powers of two): the map's address, size and
  name, what promoted it (a label write, a memory write, or the target's register name), and the MiB imported then.
- **Normal only, the census the rule cannot answer by itself**: a compute stage's buffer (a V# in COMPUTE_USER_DATA,
  ud434's rule) inside a GPU-writable map that was not promoted. One line per such map (the first 32, then at powers of
  two) with the MiB of all of them. If a compute shader writes there before any label or target names the map, the
  write lands where nothing is imported. These lines say how much memory is at risk.

## What to expect on the first title

From the census of 11-29:
- the two GPU heaps (2,172 and 184 MiB) are promoted at the first labels and targets;
- the texture (4,608), resource (3,232), general (2,015) and video (192) heaps stay by data, about 8.1 GiB imported
  instead of 12.4.

Compare the census line's MiB with those heaps: if the resource heap shows up there, rule 4 of the census (compute
buffers as write evidence) is the question.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frp-kit`)

As kitRo's, then:

```
python3 -I ../mkr448o.py /tmp/unit-rn.cpp /tmp/unit-ro.cpp                          # 5879c9fe
python3 -I ../mkr448p.py /tmp/unit-ro.cpp new/bc5LleAgc.cpp                         # e9817e4f
```

Then B1 with `--unit=x448frp` and `F4448_BUILD_ONLY=1`.

For the memory A/B, run with kitRo's five words `=0` (as in the bisect's base) and this word on; compare with the same
run and `BC5_0448_WRITE_PROMOTE=0` (mw439 as today) and with `BC5_DIRECT_EAGER_GPU_WRITE=unnamed`.

## The kit (made by `../mkfrp.py`, `8d79e783`, from kitRo's files; the tag is replaced only as a whole tag, so "from" and "free" stay as they are)

| File | md5 |
|---|---|
| `frpchain.sh` | `903655b2` (UX `e9817e4f`; BC as kitRo's; EXTRA_GAINED adds the word) |
| `pins0448frp.inc` | `7c00a899` (PARTS + pr448) |
| `swap0448frp.sh` / `undo0448frp.sh` | `78cb6ea6` / `4e68e6bb` |
| `be-changed/` | kitRo's: direct.cpp `73fa94dc`, direct.hpp `dcf5184f`, policy.cpp `47882e86`, state_stack.cpp `9a6010af` |

## Laptop check

The converter's anchors each match once, and the new functions come after what they use: `direct_force` <
`pr448_promote` < `hint_targets` < `ud434` < `pr448_scan` < its call. The unit was not compiled here: B1 builds it.
