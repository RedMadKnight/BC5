# Experiment 0447: the bake candidate with the source's pages given back

Status 2026-11-26 23:00: written, **not compiled** (no box slot yet). S stays, on by default when the source is
not local (the top session's decision); C is in it, on by default (the top session, 2026-11-27: its first decision
to remove C rested on a misread column, README section 17, and was withdrawn); F (direct_io) is not in it.

## What it is

Branch ref `exp/0447-bake-candidate`, commit `0fb16317`: the deployed shared mount's source (bake4, commit
6b1fd7cd, binary `31d9bbfa`) plus two changes in three files:

- `tools/bc5-mount/src/pkg/diskcache.rs`: after a block is read back from the disk cache's data file, its slot's
  pages are given back the same way (C). `BC5_MOUNT_DISK_CACHE_DROP=0` keeps them. From a filled cache nothing is
  written, so the write-back's drop never comes; without C the cache file held 71-814 MiB (mean 507) of clean
  pages through a run, with it 0-35 MiB.

- `tools/bc5-mount/src/io.rs`: after each read of the source file its pages are given back to the kernel
  (`POSIX_FADV_DONTNEED` on the whole pages of the range, the page a read ends in kept for the next block) when
  the source is not local, by the same run-time test as for the stored blocks (`pkg::source_is_remote`, the file
  system's type). `BC5_MOUNT_SOURCE_DROP=1|0` forces it on or off. Two unit tests (the page arithmetic, the word).
- `tools/bc5-mount/src/fuse.rs`: the start line says which is in force
  ("the source's pages given back | kept after a read").

Not in it: F (`BC5_MOUNT_DIRECT_IO`), the timing lines, the look-ahead experiments. The measured build of section
17 (binary `76a7d361`) had all of those; S's and C's code is the same.

At the merge: main's `tools/Cargo.lock` (the dependency updates of 2026-11-26: anyhow, clap, serde_json, proptest,
flate2) replaces this branch's. The check runs below then also cover the flate2 patch update.

## Before the swap

1. Compile on the box from the merged source: `cargo clippy -- -D warnings`, `cargo test`, `cargo fmt --check`;
   record the binary's checksum and check its texts (`BC5_MOUNT_SOURCE_DROP` and `BC5_MOUNT_DISK_CACHE_DROP` present, `BC5_MOUNT_DIRECT_IO` and
   `bc5-mount timing` absent), since a stale binary was once kept by cargo (section 14).
2. The old shared binary kept beside the new one as `bc5-mount.bake4`; undo is copying it back.

## One check run per title, lean, each on a stock boot with no GPU kernel line

| title | source | what S does there | the check | pass |
|---|---|---|---|---|
| first | its local image (`.ffpfsc` on the NVMe) | off by the run-time test: the start line must say "kept" | the scripted route to the level, 180 s (`run0447.sh` without `P_BM`) | start line "kept"; level load within the 29-36 s of the 17 earlier runs; 59-60 flips/s after it; mount stats: 0 errors |
| second | its package on the NAS | on: the start line must say "given back" | its launcher's route, 600 s, the shared cache as it is | start line "given back"; load to play ends by about 125 s as before; no GPU line; `fincore` of the package and of the title's cache data file each under 50 MiB at minute 5; the cache line shows the stored total unchanged in kind ("uncompressed blocks kept too") |
| third | its installed folder on the NVMe (not through the mount) | none | only if the bake changes what the folder path runs: it does not, so no run is owed; a run from its NAS package (private, as in section 12) is the optional check of S on a second NFS source | picture by 53-59 s from a filled cache |

For each run the record keeps: boot id, kernel, the emulator's and the mount's checksums, the mount's start and
cache lines, the stats line, the kernel-line count.

## What the bake does not claim

- A higher MemAvailable: the kernel counted the source's clean pages as available before, so that number does not
  move (section 17: 1,128 MiB with S against 918 without, in runs that did different work).
- That the kill of 17:04 cannot happen again: its state was not reproduced in eight second-title runs, each arm
  one run, so nothing was shown to be fixed; S removes one kind of page that was held then (260-525 MiB of the
  package in the one pair that read the source hard).
- Anything for a local source: there S is off, and with it forced on the first title showed no cost and no gain.
