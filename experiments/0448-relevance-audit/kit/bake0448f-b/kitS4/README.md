# kitS4: kitS3 with the ring order off, plus the FIFO mutex hand-off (tags rd450, mx450; exp 0450)

Made by `../mkfrs4.py` from kitS3 (chain `a3f1a605`, pins `1a107a3e`); the generator of the new file is `../mkpt450.py`.
The unit is kitS3's `d6b70e5b` with `BC5_0450_RING_DEPS` off unless set (`../mkr450d.py`: `d6b70e5b -> a732714d`).
Everything else is kitS3's (`../kitS3/README.md`): memory.cpp `fa5f2a1a` (`BC5_0450_FLEX_KEEP` on), the backend,
`BC5_0448_EVF_SETTIME` and `BC5_0448_SEMA_HEAD` on.

## The ring order off by default (rd450, ledger L06)

The fixed kitS3 (the guard with its second rule, the submit gate) still hung every title within seconds with the ring
order on: second title normal 14.3 s, first title lean 44.9 s, third title 3.3 s (12-04 12:37 to 12:41). The arm with
`BC5_0450_RING_DEPS=0` had no early hang. The top session's decision: not restored, because its guard is incomplete;
F3' and the submit gate cover the F946 class. The code stays behind its word (`dcb` or `all` turns it on).

What the second title's record (12:37:06) shows:
- The stuck GFX job is a dcb of 12313 dwords, at its wait on `0x12004b5838` (four waits at submit).
- The label's writer is the next acb on compute ring 0 (kernel seq 521, 1161 dwords). It is the head of its ring,
  has no wait in its packets, and never ran in 2 s. The dcb of 466 dwords after it on the GFX ring is not done
  either, also with no open wait.
- rd450 gave the big dcb no dependency on ring 0 (that ring's last job, 520, waited on `0x12004b53c8`, which the dcb
  writes). So the GFX job did not wait on the ring. The record does not show what held the acb: the kernel-submit
  record (fn439) was off, so the acb's kernel dependencies are unknown.
- The gate rule never fired in the run: there are 0 "not yet open" lines. So the hold is not a gated compute job the
  guard missed. It is something else the ring order adds, for example a dependency of a later compute job on a GFX
  job that itself waits on that compute ring.

## Why

kitS3's first-title normal run (za-NW1-122143, 12-04) ended at 194.8 s with the title's own assertion, with
`BC5_0448_EVF_SETTIME` and `BC5_0448_SEMA_HEAD` both on.
- The run was steady to the end: 60 fps, the audio at rate 1.000, no GPU line. The host stalled just before (125.5 ms
  at 190.8 s, 90.2 ms at 191.8 s, 103.9 ms at 193.8 s).
- Guest thread 3, a worker 12 frames deep in the title, reached the title's trap: a call, `test eax, eax`, `je`,
  `int 0x41`, then a write to address 0 (exit 65).
- rcx and the first word at r15 hold `0xdeadbeef00000007`: a handle the title had already marked, so the object behind
  it was released before this worker used it.
- This is an ordering race between two CPU threads, not a lost wake: the event-flag and semaphore ports were on.

On the console an unlock hands the mutex to its oldest waiter. On BC5 an unlock cleared the owner and woke one waiter,
and the unlocking thread could take the mutex again first (barging). A worker delayed by the host then lost its turn
while the releasing thread went on. Ledger row L21; L19 and L20 stay, marked as not this class alone.

## The change (`mkpt450.py`, pthread.cpp `0dd0a5c2 -> 6327b09f`)

A port of KytyPS5 `e87fb8c8` ("kernel: hand guest mutex ownership directly to FIFO waiters", GPL-2.0 like KytyPlus):
the waiter record, `NativeMutexRemoveWaiter`, the wait loop and the hand-off, into BC5's pthread.cpp (kitRz's).
- A contended lock queues the thread with its own condition variable. An unlock with waiters makes the oldest waiter
  the owner (count 1) and then wakes it. Trylock and the uncontended path see an owner, so nobody barges.
- A timed wait that runs out leaves the queue; a waiter handed the mutex meanwhile keeps it.
- The wait is not a cancellation point: the host's cancel state is disabled around it (`::pthread_setcancelstate`),
  as in e87fb8c8.
- BC5's own parts stay: the ls415 counts, kk06's notify under the lock, the guest's signal dispatch in the poll.

| Word | Default | What |
|---|---|---|
| `BC5_0450_MUTEX_FIFO=0` | on, lean too | the old unlock: free the mutex and wake one waiter |
| `BC5_0450_RING_DEPS=dcb` | off | kitS3's ring order with its guard (not restored, L06) |

Laptop check: the generated struct and functions were cut from the file and compiled with stub surroundings, clang++
`-std=c++20 -Wall -Wextra -Wshadow -Werror`. A threaded test, 5 runs: three waiters queued in order get the mutex in
that order; right after an unlock the owner is already the first waiter and the unlocker's trylock is EBUSY; a 2-ms
timed waiter returns ETIMEDOUT and leaves the queue; the queue ends empty. The off path is the old code, unchanged.

## Test

As kitS3's, each title to its first failure, the defaults: `RING_DEPS` off; `FLEX_KEEP`, `EVF_SETTIME`, `SEMA_HEAD` and `MUTEX_FIFO` on. The first title's normal runs
with `BC5_0448_TITLE_ASSERT=1`, so a new assertion names the slot's last release and its thread. A/B:
`BC5_0450_MUTEX_FIFO=0`.

## Step 0 on the box (in `~/bc5-work/exp0448/bake0448frs4-kit`)

kitS3's step 0 into this kit's `new/`, then:

```
python3 -I ../mkr450d.py new/bc5LleAgc.cpp /tmp/unit-s6.cpp && mv /tmp/unit-s6.cpp new/bc5LleAgc.cpp   # d6b70e5b -> a732714d
python3 -I ../mkpt450.py new/pthread.cpp /tmp/pt-s4.cpp && mv /tmp/pt-s4.cpp new/pthread.cpp   # 0dd0a5c2 -> 6327b09f
```

B1 with `--unit=x448frs4` and `F4448_BUILD_ONLY=1` into `d/priv448frs4`. The swap changes eight tree files (kitS3's
seven and pthread.cpp, which kitS3 already changed to `0dd0a5c2`: here `f1ff5b6e=6327b09f`). The unit's pin is `ef4ade1e=a732714d`.

| File | md5 |
|---|---|
| `frs4chain.sh` | `794c1884` (UX `a732714d`; pthread.cpp `6327b09f` in the kit-file loop; EXTRA_GAINED adds `BC5_0450_MUTEX_FIFO`) |
| `pins0448frs4.inc` | `73861640` (PARTS + mx450 + rd450off; TREE_PINS unit `ef4ade1e=a732714d`, pthread.cpp `f1ff5b6e=6327b09f`) |
| `swap0448frs4.sh` / `undo0448frs4.sh` | `1aceae79` / `c9a87b7f` (kitS3's, names frs4) |
| `be-changed/`, `be-new/` | kitS3's |
