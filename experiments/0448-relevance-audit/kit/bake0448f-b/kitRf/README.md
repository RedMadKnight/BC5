# Bake 0448f (r)+eo448 v2+fw448+nb448+fh448: at a flip-label wait, the head first and its flips with it (tag fh448)

This step comes after kitRe (unit `390eed7c`). The unit becomes `d012eea8` by `../mkr448f.py` (`3cc7aee7`). It carries
everything in kitRe plus fh448 (`BC5_0448_FLIP_HEAD`, on unless "0"). `BC5_0448_FLIP_HEAD=0` gives kitRe's behaviour.
It is a test build. Its swap has the shared (k) as its base.

## Why

The kitRd and kitRe records (20261203-110509, -115318, -115521, -115734) show the same state in all four:
- the GFX ring is idle;
- the acb of guest queue 32 has stood for 9-16 s at its wait (root+1347) on a slot label (0x400202380 or 0x400202f80)
  == 1, and no job in flight writes it;
- the game's thread stands in fw448's wait on a flip label (WAIT_REG_MEM64 at dword 8472) that reads 1, with "1 flips
  pending, 0 posts queued";
- ef439 counts every flip request as matched by its marker, while VideoOut got one flip fewer.

The cycle behind it:
1. The soft CP walks the dcb on the submitting thread. The head's RELEASE_MEM (the flip marker) sets the label, and the
   request is matched.
2. ef439 finishes a matched flip (its post to VideoOut) only when the submit returns (`ef_run_due` in `~EfAtEnd`).
3. The same submit stands at the wait for that flip's label to clear, and the whole buffer is held on the CPU.
4. So the part that writes the slot label never reaches the GPU. The acb's GPU-side wait never ends, and the kernel's
   10-s timeout ends the run.

The old 100-ms bound and forced clear broke the cycle by going on without the flip. The PS5 has no such cycle: its CP
queues the flip when it reaches the marker, and the GPU runs the head before it stands at the wait.

## What changes (fh448)

This applies at a top-level flip-label wait that does not hold already, in a dcb on the game's thread:
1. The register state up to the wait is tracked, as the other CPU-served waits do.
2. The head is submitted and its chain flushed.
3. The matched flips at the front of this thread's due list whose markers are in the head (its IB targets included)
   are finished in call order. They post behind the head on the graphics pipe.
4. fw448 then waits for the label, with no bound.

Flips whose markers come after the wait still finish at the submit's end, as before. Where the buffer cannot be split
(no tracked state, or not the game's thread), fw448 waits as in kitRe.

Normal only:
- a count, at powers of two, of the heads sent and the flips finished with them;
- one line per wait that could not be split (the first 16).

Not changed: ef439's own 1-s fallback for a request whose marker never comes ("no marker ... within 1 s"). That fallback
counted 0 in every record read.

## Step 0 on the box (in the kit directory `~/bc5-work/exp0448/bake0448frf-kit`)

```
mkdir -p new
python3 -I ../mkl448.py ~/src/KytyPlus/src/libs/bc5LleAgc.cpp /tmp/unit-l.cpp       # 39fb0597
python3 -I ../mkr448.py unit /tmp/unit-l.cpp /tmp/unit-r.cpp                        # 3b22e643
python3 -I ../mkr448b.py /tmp/unit-r.cpp /tmp/unit-rb.cpp                           # 530aaee6
python3 -I ../mkr448c.py /tmp/unit-rb.cpp /tmp/unit-rc.cpp                          # c3aca222
python3 -I ../mkr448d.py /tmp/unit-rc.cpp /tmp/unit-rd.cpp                          # 9ba10f63
python3 -I ../mkr448e.py /tmp/unit-rd.cpp /tmp/unit-re.cpp                          # 390eed7c
python3 -I ../mkr448f.py /tmp/unit-re.cpp new/bc5LleAgc.cpp                         # d012eea8
python3 -I ../mkr448.py ampr ~/src/KytyPlus/src/libs/libAmpr.cpp new/libAmpr.cpp   # 81b28ae4 -> 23d160b2
```

Then B1 with `--unit=x448frf` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrf.py`, `4e5aa512`, from kitRe's files)

| File | md5 |
|---|---|
| `frfchain.sh` | `0f1cbb9d` (UX `d012eea8`; EXTRA_GAINED adds `BC5_0448_FLIP_HEAD`; directories frf, raw-frf, priv448frf, unit x448frf) |
| `pins0448frf.inc` | `4081a1ab` (PARTS + fh448) |
| `swap0448frf.sh` / `undo0448frf.sh` | `fcaf98ff` / `f109d916` (keep directory `~/bc5-work/bake0448frf`; undo goes to (k)) |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop check

The edits apply by exact anchors. The split at the wait copies the existing split of the CPU-served wait path (the same
locals of `submit_split`). `fh448_flips` copies ef_scan's marker test and ef_run_due's completion. Not compiled as a
whole here: B1 builds it.
