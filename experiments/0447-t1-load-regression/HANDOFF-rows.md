# exp 0447: rows for docs/HANDOFF.md (a draft for the top session to number and merge; not on main)

All figures are in `experiments/0447-t1-load-regression/README.md` (sections named).

- **F (no regression in the first title's loading, 2026-11-25/26).** The maintainer's "long loading, a regression" of
  2026-11-25 is not confirmed by any record or measurement: the intro's pace is unchanged since 11-12 (flip 1,000
  comes 16.5-17.5 s after the first flip), and the level load is 29-36 s in seventeen runs of 11-26 in every state
  tried, against 26.1-28.6 s on the screen on 10-23 (exp 0230) by another method. That evening the drive was 98 %
  full with I/O pressure, which exp 0446 showed lengthens loads and makes textures late; that state was removed
  before it could be traced (sections 1, 5, Verdict).
- **F (what bounds the first title's level load).** One read stream: the emulator's APR worker is busy 70-100 % of the
  load and the mount serves it 150-165 MiB/s; the drive answers the load's 87,593 reads in 7-8 s, the mount gives
  620-675 MiB/s to eight readers and 249-250 MiB/s to one. Measured out: the host-built bc5-mount (equal to the
  container-built one), the image's fragmentation (535 extents), `KYTY_BC5_APR_POSIX` (direct or not),
  `KYTY_BC5_APR_PARALLEL` (0 or 8) (sections 3, 5, 6, 9).
- **F (read-ahead on the image stays off).** For the first title's local image and for the second title's package on NFS
  the kernel's read-ahead is slower or equal and a read-ahead of our own is slower, with up to 2.5 times the bytes
  read (replays of the titles' own traces). `fda1c01b`'s POSIX_FADV_RANDOM is right for both; the third title is
  not measured (sections 5, 9).
- **F (the package disk cache was full, so the second title re-read the NAS).** From its NAS package the title asked
  the share for 24.3 GiB in ten minutes and 82 % of the mount's decodes were repeats: the disk cache stood at its
  fixed 8 GiB since 2026-11-23 23:49 (it never evicts, it stops writing), and it never kept blocks the package
  stores without compression. With the limit taken from the drive and those blocks kept: 0.15-0.3 GiB asked, no
  repeats, lowest available memory 772-1,164 MiB against 716; both loads of the route end about 10 s earlier
  (sections 7, 8, 9). Private build only (branch exp/0447-t1-load-regression, commits e6b49118, 6f994a8f,
  ccc71560); not deployed.
- **Open / decisions.** The limit's numbers (50 % of the space above a 32 GiB floor, one total for the directory)
  are test values for the maintainer; least-recently-used eviction is not built (a title beside a full cache reads
  its source); `cargo fmt --check` was not run (rustfmt is missing on the box: `sudo apt install rustfmt` in the
  build container or `rustup component add rustfmt` in `~/bc5-toolchain`); bc5-mount decoding one in-order stream
  on its idle workers is the candidate for the first title's load, not built.
