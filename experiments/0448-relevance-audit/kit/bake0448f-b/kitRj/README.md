# Bake 0448f kitRj: kitRi plus a count of what lw448 (b) does (tag lw448b, normal only)

The unit becomes `e0e6879f` by `../mkr448j.py` (`78f6b437`) on kitRi's `8a7e394e`. There is no new word and no change
in behaviour. Lean compiles the count out, so a lean build is kitRi's. It is a test build. Its swap has the shared (k)
as its base.

lw448 (b) makes a no-marks dcb replay (ro112) write on the CPU a guest write whose address the GPU has not mapped.
kitRi gave it no line, so its clean first-title runs could not say whether it acted. Now the play.log gets one line for
each of the first 16 such writes (the address), then lines at powers of two. Each line carries the number of distinct
4-KiB pages seen so far (up to 64 kept).

- No lw448b line in a clean run: (b) did not act, and the clean runs came from elsewhere or by chance.
- Lines in a clean run: (b) acted, and the addresses say which labels the GPU could not write.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frj-kit`)

As kitRi's README, then:

```
python3 -I ../mkr448i.py /tmp/unit-rh.cpp /tmp/unit-ri.cpp                          # 8a7e394e
python3 -I ../mkr448j.py /tmp/unit-ri.cpp new/bc5LleAgc.cpp                         # e0e6879f
```

Then B1 with `--unit=x448frj` and `F4448_BUILD_ONLY=1`.

## The kit (made by `../mkfrj.py`, `783a0460`, from kitRi's files)

| File | md5 |
|---|---|
| `frjchain.sh` | `fe1546da` (UX `e0e6879f`; directories frj, raw-frj, priv448frj, unit x448frj) |
| `pins0448frj.inc` | `c8ef3863` (PARTS + lw448b) |
| `swap0448frj.sh` / `undo0448frj.sh` | `812111fe` / `9dfc4a77` |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

## Laptop check

The count's exact text, compiled against stubs with `-Wall -Wextra -Werror`, printed the first 16 lines and then the
32nd, with the distinct pages counted. Not compiled as a whole here: B1 builds it.
