# Origin of these files

These files are copies of `experiments/0443-gpu-decides-waits/kit/` as on main at b0034fb5. Experiment records are not
edited and are no install source, so `bc5-driver.sh` (and through it `bc5-setup.sh`) uses these copies.

| File | md5 here | md5 in the experiment | Change |
| --- | --- | --- | --- |
| build-pin.sh | fd292dfc98454e4671f515bc2736ba6e | 4b7cdcc4f718a19ad2eb4386c7c201c6 | default `PATCH` path one level deeper (`../../../../backend/kernel-patches/`); `bc5-driver.sh` always passes `PATCH` itself |
| trim0443.sh | 68cde33760f62277e1c5284221fefac9 | same | none |
| pin-once.sh | 635b6cd9058105963eba92c42756db41 | same | none (pin-once v3.4; `bc5-pin` installs this copy) |
| pin-once-boot.sh | f04610869e3d3750b6b0ae0363602eb9 | same | none |
| trial-pin.sh | e5d3704acacfff0fcd71754fed98c498 | same | none |
| trial-pin-live.sh | f2375a81e603e4d8bb438deaa69c8641 | same | none |

The comments in the files still name their experiment paths and `~/bc5-work/exp0443` defaults. `bc5-driver.sh` gives
every path explicitly (`PATCH`, the work directory, `E` for trim0443.sh). Design and record: `experiments/0443-gpu-decides-waits/README.md`.
