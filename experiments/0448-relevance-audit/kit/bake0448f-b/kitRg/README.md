# Bake 0448f kitRg: kitRf plus a catcher at the held flip-label wait (tag fc448, normal only)

The unit becomes `b16c8a5a` by `../mkr448g.py` (`99bc4fdb`) on kitRf's `d012eea8`. There is no new word and no change
in behaviour. Lean compiles the catcher out, so a lean build is kitRf's. It is a test build. Its swap has the shared
(k) as its base.

## Why

kitRf, first title, normal x3 (za-NW1-122644, -123024, -123419): fh448 sent the head (8472 dwords) and finished
"0 flips with them". So the pending flip's marker is not in the head. The wait then held for good: "reads 0x1, 1 flips
pending, 0 posts queued". The play.log cannot say which flip is pending, where its marker is, or who wrote the label
last. Two readings fit:
- (a) the pending request's marker is in this buffer's tail. It was matched at the submit's start and is due at its
  end. The label's 1 is then an older write.
- (b) the label was set again after VideoOut cleared it for the previous flip of that buffer (a late write). The
  pending request is the next one, and its marker is in the tail.

## What it prints (once per held wait, with fw448's 1-s line)

- every open flip request: buffer, matched or open, marker before the call, age;
- this thread's due list, and the early markers per buffer;
- buffers 0-3: label value, pending flips, queued posts, marked flips;
- this buffer's flip markers (RELEASE_MEM to a flip label) and flip-label waits, with their offsets and head/tail;
- the number of pieces the buffer reaches;
- the soft CP's last 12 writes into the flip labels: age, buffer, value, thread.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frg-kit`)

As kitRf's README, with one more line before ampr:

```
python3 -I ../mkr448f.py /tmp/unit-re.cpp /tmp/unit-rf.cpp                          # d012eea8
python3 -I ../mkr448g.py /tmp/unit-rf.cpp new/bc5LleAgc.cpp                         # b16c8a5a
```

Then B1 with `--unit=x448frg` and `F4448_BUILD_ONLY=1`. One first-title normal run is enough: the lines come at the
first held wait.

## The kit (made by `../mkfrg.py`, `5cc8e73f`, from kitRf's files)

| File | md5 |
|---|---|
| `frgchain.sh` | `37b82256` (UX `b16c8a5a`; directories frg, raw-frg, priv448frg, unit x448frg) |
| `pins0448frg.inc` | `ec184fad` (PARTS + fc448) |
| `swap0448frg.sh` / `undo0448frg.sh` | `d5c838f4` / `7d231da0` |
| `be-changed/`, `be-new/` | (k)'s, unchanged |

Not compiled as a whole here: B1 builds it.
