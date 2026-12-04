# cs448w: kernel stacks while a submit ioctl is stuck (exp 0448, record 20261204-094316)

## Why

Records -091321 (kitS0) and -094316 (kitS1) have the same form: a CS ioctl stays in the kernel for about 10 s, until the
kernel's job timeout ends the dcb on the GPU. Several candidates fit (exp 0443 §33.53.3):
- K4c, eviction in the CS's validate;
- K4b, mmap_lock behind a userptr notifier;
- K4a, the root PD's reservation;
- K2, the DELAYED pool.

The kernel stack of the blocked thread, taken while it is blocked, tells them apart. The fault record only has user
stacks, taken after the event. The stall sampler (`bc5-gpu-stall-sampler`, `72209328`) reads registers, IBs and guest
memory, not thread stacks, so this is a separate script.

## What it does (`cs448w.py`, md5 `1a51d7cb`)

A root script beside the emulator. It needs no emulator change, sends the emulator nothing and writes only its own files.
- Every 0.2 s it reads `/proc/<pid>/task/*/syscall` of each process whose exe starts with `kyty_emulator`.
- A thread is stuck when the same DRM ioctl (the same fd, request and stack pointer) is seen for more than 2 s. WAIT_CS
  and WAIT_FENCES are not counted, because BC5 waits in them on purpose.
- For a stuck thread it writes, for every thread of the process: its name, its state, `wchan`, the syscall line and
  `/proc/.../stack`. It repeats this every 2 s while the episode lasts, with at most 5 dumps, into
  `cs448w-<pid>-<time>.txt`.
- With `--sysrq-w` it also writes `w` to `/proc/sysrq-trigger` once per episode. The kernel then logs every blocked task
  of the box (kworkers, the GPU scheduler threads, KWin), which shows who holds what the emulator waits for.

Cost: about 100 small `/proc` reads every 0.2 s, plus the dumps in an episode only.

## Command (the top session, root)

Copy the script to `~/bc5-work/exp0448/cs448w/`. Start it before the run, in its own terminal or unit, and stop it
after:

```
sudo nice -n 10 python3 -I ~/bc5-work/exp0448/cs448w/cs448w.py --sysrq-w --out ~/bc5-data/captures/cs448w
```

After the run:

```
sudo chown -R "$USER": ~/bc5-data/captures/cs448w
sudo dmesg | grep -A400 'sysrq: Show Blocked State' > ~/bc5-data/captures/cs448w/sysrq-w-$(date +%H%M%S).txt
```

Then the second title normal, as for w2n, stopping at the first failure. With the 091321/094316 form the file shows
`wchan` and the stack of the thread in `DRM_IOCTL_AMDGPU_CS` (and of the one waiting on it):
- `dma_resv_wait_timeout` or `ttm_bo_wait` under `ttm_bo_evict` / `amdgpu_cs_validate` means K4c;
- `rwsem_down_read_slowpath` / `mmap_lock` (with `amdgpu_hmm_invalidate` in another thread) means K4b;
- `ww_mutex_lock` / `drm_exec_lock_obj` means a reservation (K4a: then look for the holder in sysrq-w);
- `drm_suballoc_new` means K2.

## Laptop check

A fake `/proc` tree with three threads of `kyty_emulator.8a01780d`, run twice with no sleep (`--once`):

| Thread | Result |
|---|---|
| bc5-ring in `0xc0186444` (DRM_IOCTL_AMDGPU_CS), state D | the episode starts; every thread's line, wchan and stack written |
| game in `0xc0206449` (WAIT_CS) | not counted |
| main in `poll` | not counted |

`/proc/sysrq-trigger` and the real `exe` links were not exercised here.
