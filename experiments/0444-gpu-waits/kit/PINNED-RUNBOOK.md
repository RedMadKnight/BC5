# Exp 0444: the wait-rings slot on the pinned boot (compute_pin=1)

Prepared 2026-11-22 for the top session's slot on the maintainer's compute-pin amdgpu build. The build is exp 0443's
patch with `compute_pin=1 lockup_timeout=10000`, everything else stock. Budget: about 30 minutes. Box access is on the
top's word only. The same cases run later on the stock boot for the comparison (`W444_EXPECT_PIN=0`).

## What goes to the box

- `backend/` of exp/0444-gpu-waits at the pushed commit (`git archive`), into `~/bc5-work/exp0444/src/`, with the
  commit in `src/COMMIT`.
- `experiments/0444-gpu-waits/kit/` into `~/bc5-work/exp0444/kit/`. That is `build444.sh`, `run444.sh` and this file.
- Nothing else. No title data, no shared build is touched, and nothing is written outside `~/bc5-work/exp0444/`
  except our own BOX-LOCK line while a case runs.

## Commands (laptop, Git Bash, from the worktree)

```bash
# 0. ship (no GPU)
C=$(git rev-parse --short HEAD)
ssh bc250 'mkdir -p ~/bc5-work/exp0444/src ~/bc5-work/exp0444/kit && rm -rf ~/bc5-work/exp0444/src/backend'
git archive "$C" backend | ssh bc250 'tar -x -C ~/bc5-work/exp0444/src'
echo "$C" | ssh bc250 'cat > ~/bc5-work/exp0444/src/COMMIT'
tar -c -C experiments/0444-gpu-waits kit | ssh bc250 'tar -x -C ~/bc5-work/exp0444'

# 1. the boot is the pinned one (read only)
ssh bc250 'cat /sys/module/amdgpu/parameters/{compute_pin,sched_hw_submission,lockup_timeout} /sys/module/amdgpu/srcversion; uname -r'

# 2. build, about 5 min, no GPU; then pin the binary
ssh bc250 'systemd-run --user --unit=bc5-b444 --collect --wait -p RuntimeMaxSec=1800 bash ~/bc5-work/exp0444/kit/build444.sh; tail -4 ~/bc5-work/exp0444/build444.log'
ssh bc250 'md5sum < ~/bc5-work/exp0444/build/wait-rings | cut -c1-8 > ~/bc5-work/exp0444/kit/PIN; cat ~/bc5-work/exp0444/kit/PIN'

# 3. P444=1 on the pinned boot (default), P444=0 on the stock boot
# 3. one case = one unit; the unit's exit is run444's (0 = case ended and the gate after was clean)
w444() { ssh bc250 "systemd-run --user --unit=bc5-w444-$1-${2:-one} --collect --wait -p RuntimeMaxSec=120 \
  -E W444_EXPECT_PIN=${P444:-1} bash ~/bc5-work/exp0444/kit/run444.sh $1 ${2:-one}; r=\$?; \
  f=\$(ls -t ~/bc5-work/exp0444/runs/*-$1-${2:-one}-*.txt | head -1); grep -a -E '^(amdgpu:|gate|verdict|STUCK|T5|SKIPPED|R60|== )' \$f; exit \$r"; }

# 4. T5 alone; nothing else unless its verdict line says AS EXPECTED and the unit exits 0
w444 T5

# 5. the rest, in order; stop at the first nonzero exit (STUCK, a refusal, or a kernel line: R55/R60)
for c in "T5u one" "T1 one" "T1 separate" "T2 one" "T2 separate" "T3 one" "T3 separate" "T4 one" "T4 separate" \
         "T6 one" "X2 one" "X1 one" "X4 one" "T7 one" "T7b one" "T8 one" "X3 one"; do
  w444 $c || { echo "STOP at $c"; break; }
done
```

- X1 holds the GFX ring that KWin uses, so the desktop can freeze for up to 3 s. Run it only while nobody uses the
  desktop; otherwise skip it and say so.
- If gate "before" refuses on the live-reload boot because of the reload's own init lines, stop and give those lines
  to the top session. Do not widen the gate.
- If the unit exits nonzero, nothing more runs on this boot. Every result log carries the line
  `amdgpu: compute_pin ...` and has `-pin1` in its name.

## What each case means for D27 (the GPU decides the wait)

The pinned kernel removes the re-pick: index i is the i-th normal ring for the context's life. The stock reading of
every case is in exp 0443.

| Case | Pass on the pinned boot (AS EXPECTED, no COLLISION, no RESCUED) | Fail means |
|------|------------------------------------------------------------------|------------|
| T5 | A CPU store releases a polling GPU wait: host-written labels in memory work | The rescue cannot be trusted. Stop the slot. |
| T5u | The same for a userptr page, the way guest memory and host labels reach the GPU | The switch cannot serve the titles' labels as they are. A blocker for step 4 (the first title). |
| T1 | A wait that is already met costs nothing and passes at once | The GPU path adds latency even with nothing to wait for |
| T2 | The core case: a waiter queued first on ring 0 is released by a writer on ring 1, with no host involvement | The waiter blocks its writer (a shared queue). The pin does not separate the rings. |
| T3 | A job behind a waiter on the same ring waits: queue order is kept | The order within a queue is broken |
| T4 | A job on another ring is not held up by the waiter | The rings are not independent |
| T6 | The writer arrives 2 s late while ring 0 is busy and still lands on its own queue. This is the case that decides the pin: stock gives a COLLISION here | Pinning does not stop a late writer from landing behind its waiter |
| X2 | A GFX writer releases a compute waiter | GFX-to-compute waits still need the host |
| X1 | A compute writer releases a GFX waiter | Compute-to-GFX waits still need the host (this case holds the desktop's ring) |
| X4 | The waiter passes after the value-2 writer; HW_ID2 shows the pipes of 3 rings | Data on the pipe layout. A RESCUED from the documented 1-versus-2 race is not a fail. |
| T7 | 0 shared rounds in 1000, two contexts at once. The pin should close the arm/push race | N > 0: the pin is incomplete under concurrent submits. A blocker for the unit's fixed binding. |
| T7b | 0 shared rounds (the control, submits serialised) | The pin is broken even without a race |
| T8 | 20 runs on one queue. A high-priority context is untouched by the pin (SKIPPED is fine) | The high-priority path changed |
| X3 | Blocked by design; the rescue ends it at 3 s, under the 10 s timeout | A STUCK here is the cost of a waiter and its writer bound to the same ring: what mk444 E4 must never do across guest queues |

The D27 verdict for the pinned kernel is **yes** when T5, T5u, T2, T6, X2 and T7 pass. **Yes with GFX limited** is the
same set plus X1 failing. Anything else is **no**, and the failing case names the mechanism.

## After the slot

- Copy `~/bc5-work/exp0444/runs/*-pin1.txt` and `build444.log` to the laptop as
  `experiments/0444-gpu-waits/raw/pin1/` (they hold no title data).
- Write the per-case table into the README's Result section, labelled "pinned boot".
- The stock boot runs the same list with `W444_EXPECT_PIN=0`, so the comparison is case by case.
