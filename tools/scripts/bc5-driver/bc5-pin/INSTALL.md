<!-- Origin: BC5 exp 0448 notes, pinperm/INSTALL.md (md5 bb815c847b9fe50bdbfb341c1cc36adb), copied unchanged below this line on 2026-12-02. -->
# bc5-pin v1: the ten-ring amdgpu on every boot

Top session only, as root on the box (`ssh bc250`, then `sudo`). The maintainer's word was the decision; each
install/enable is still the top session's step.

Files (this folder, copy to the box as they are):
- `bc5-pin`: the one script (CLI and the units' modes `boot`, `health`, `stop`)
- `bc5-pin.service`: every boot, early (loads the pin build on a pinned boot; fall-back bookkeeping on a stock one); its ExecStop runs at every shutdown
- `bc5-pin-health.service`: pinned boots only, after the desktop: the health verdict, `bc5_vm_nohole=3`, `boot_counter=1`
- `standin-bc5-pin.sh`: the laptop stand-in test (not for the box)

## Design in short

A permanent BLS entry `zzz-bc5-pin.conf` (copy of the booted ostree entry + `rd.driver.blacklist=amdgpu
modprobe.blacklist=amdgpu bc5.pin=1`) is entry 0, the default; entry 1 is the booted ostree entry (stock). The safety
net is greenboot's GRUB counter as in pin-once: `boot_counter=0 boot_success=0` makes GRUB boot entry 1.
Each pinned boot sets `boot_counter=0` and writes `/var/lib/bc5-pin/attempt` before insmod. Only a boot that passes
the health check removes the marker and sets `boot_counter=1`, so the next boot is pinned again.
The marker is needed because greenboot's healthcheck clears the counter on its own success, about 15 s after insmod
and before our verdict. Without the marker, a hang after that point would boot the pinned entry again. With it, the
next boot finds the marker and turns pinned mode off. Any failure (module refused, self-test line missing, GPU kernel line,
no desktop within 180 s, an unfinished boot, a staged ostree deployment, rewritten entries, another kernel) removes the
entry. From then on every boot is stock, and the journal says why at every boot, until root runs `enable` again.

## Install (once; the module set from exp 0443)

```sh
# from the laptop
scp -r notes/e448/pinperm bc250:~/bc5-work/pinperm
# on the box, as the top session
sudo bash ~/bc5-work/exp0443/pin735-k11-0008/pin-once.sh disarm      # only if pin-once is still armed
sudo bash ~/bc5-work/pinperm/bc5-pin install ~/bc5-work/exp0443/pin735-k11-0008
sudo systemd-analyze verify /etc/systemd/system/bc5-pin.service /etc/systemd/system/bc5-pin-health.service
```

`install` copies `amdgpu-pin.ko` (md5 must equal `PIN`, 45644fd523cdc20214c3b7b37f2dd4ae), `PIN`, `pin-once.sh`,
`pin-once-boot.sh` and `bc5-pin` into `/var/lib/bc5-pin` (root, 700). It labels the module copy like the stock
module (`modules_object_t`), installs both units and enables them. Pinned mode stays OFF.
Defaults, which can be changed with environment variables on `install`:
- `PIN_PARAMS="compute_pin=1 num_kcq=11 bc5_vm_nohole=0"`: given to insmod, as in the trials
- `PIN_RUNTIME="bc5_vm_nohole=3"`: written to `/sys/module/amdgpu/parameters` after the desktop is up
- `PIN_SELFTEST="BC5 0003: doorbell self-test passed: 11 compute rings"`

## Enable (from a running 8-core stock boot, or a pinned boot after `disable`)

```sh
sudo bash /var/lib/bc5-pin/bc5-pin enable
sudo systemctl reboot          # optional: any later boot (warm, cold, power cut) is pinned
```

`enable` first runs pin-once v3.4's own `check` unchanged. It needs:
- no staged deployment and no greenboot state in grubenv
- the booted entry first in blscfg's order, and the module's vermagic equal to `uname -r`
- the SELinux label right, and at least 16 threads

Then it writes the entry and sets `boot_success=0 boot_counter=1`.

## Disable (for good; the next boot is stock; the running module is left alone)

```sh
sudo bash /var/lib/bc5-pin/bc5-pin disable "why, in a few words"
```

## Status (as a user it shows what it can read; with sudo, everything)

```sh
sudo bash /var/lib/bc5-pin/bc5-pin status
journalctl -b -u bc5-pin -u bc5-pin-health      # this boot's decisions; -b -1 for the boot before
```

## A new module build, or a new kernel after an update

```sh
sudo bash /var/lib/bc5-pin/bc5-pin disable "new module"      # (already off after an update)
sudo bash ~/bc5-work/pinperm/bc5-pin install NEW_BUILD_DIR
sudo bash /var/lib/bc5-pin/bc5-pin enable
```

## Uninstall

```sh
sudo bash /var/lib/bc5-pin/bc5-pin uninstall    # disable + both units + /var/lib/bc5-pin; /var/log/bc5-pin kept
```

## Logs

The units write to the journal (warnings at priority 4, failures at 3) and to `/var/log/bc5-pin/<mode>-<time>.log`,
synced line by line so that a hang still leaves the file.
