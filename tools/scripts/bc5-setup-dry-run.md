# bc5-setup.sh: dry-run transcripts (laptop stand-in, 2026-12-04, on main 3b52d2e5)

Made on the maintainer's laptop (Windows, Git Bash), not on a BC-250, with `--dry-run` only.

**Stand-in.** `BC5_SETUP_ROOT` names a stand-in root for `/etc`, `/proc`, `/sys`, `/usr` and `/var`; the script honours it only with `--dry-run`. `BC5_SETUP_KV` names the kernel. The stand-in root has:
- an `os-release` of Bazzite 45;
- a BC-250 PCI id, 16 CPUs, and kernel-devel for `7.3.5-ogc3.1.fc45`;
- an fstab and plasma-setup's autologin file, as on a fresh image.

Stub commands stand in for `systemctl`, `rpm-ostree`, `gcc` and `sudo` (which refuses). Local paths are replaced by `~`, `~/src/bc5` and `<stand-in root>`.

**Laptop artefacts, which a box does not show:**
- `bc5-toolchain.sh check` cannot run here: there is no `rpm`.
- `bc5-driver.sh check` reports "no installed amdgpu module": the `modinfo` stub prints nothing.
- The stand-in `/var` is not btrfs, so run 1 shows the `fallocate` path for the swap file. On Bazzite it is `btrfs subvolume create /var/swap` plus `btrfs filesystem mkswapfile`.
- Run 2 still shows two changes:
  - the memlock file, because Git Bash has no `ulimit -l`;
  - `chmod 700` on `~/bc5-data`, because NTFS shows no 700 mode.

**Not run here:**
- every step outside `--dry-run`: the real kernel arguments, build, module, system files and reboot question;
- the path that starts outside a clone and clones first.

What did run for real: a separate laptop test sourced the script's functions in a stand-in home and checked the user-file path end to end. `put`, `drop`, the manifest, a second run with no change, and `--undo` restored the originals byte for byte.

A fourth run tested what the top session tried on the box: a copy holding only `tools/`, `backend/kernel-patches/`, `backend/kytyplus-patches/` and `README.md`, with no `experiments/` and no `.git`. It runs through with the same 55 changes, and `bc5-driver.sh check` finds its kit in `tools/scripts/bc5-driver/kit/`. The only BAD line is the `modinfo` stub above.

## 1. A fresh box (stand-in): kernel arguments missing, nothing installed

```
$ bash tools/scripts/bc5-setup.sh --dry-run --with-recovery

[bc5-setup] == 0. preflight (dry run: nothing is changed)
[bc5-setup] bc5-setup 20261204-073953, user user, kernel 7.3.5-ogc3.1.fc45.x86_64, log ~/.local/state/bc5-setup/logs/bc5-setup-20261204-073953-dry.log
[bc5-setup] system: Bazzite 45 (FROM Fedora Kinoite)
[bc5-setup] kernel: 7.3.5-ogc3.1.fc45.x86_64 (an OpenGamingCollective kernel: the ten-ring module is built from its tag)
[bc5-setup] GPU: AMD BC-250 (1002:13fe)

[bc5-setup] == 1. kernel arguments
[bc5-setup] WOULD run as root: rpm-ostree kargs --append-if-missing=ttm.pages_limit=3407872 --append-if-missing=udmabuf.size_limit_mb=1024 --append-if-missing=efi_pstore.pstore_disable=0

[bc5-setup] == 2. host tools
[bc5-setup] ok    gcc 16 (the kernel's major version)
[bc5-setup] ok    kernel-devel /usr/src/kernels/7.3.5-ogc3.1.fc45.x86_64
[bc5-setup] ok    git curl rpm2cpio cpio tar xz zstd gcc make perl modinfo flock gamescope diff udevadm

[bc5-setup] == 3. the private build toolchain (~/bc5-toolchain)
[bc5-setup] not there yet
[bc5-setup] what bc5-toolchain.sh would fetch (its own read-only check):
          bc5-toolchain: host: , kernel 7.3.5-ogc3.1.fc45.x86_64, image 
          bc5-toolchain: MISSING on the image: gcc
          bc5-toolchain: MISSING on the image: gcc-c++
          bc5-toolchain: MISSING on the image: glibc-devel
          bc5-toolchain: MISSING on the image: libstdc++-devel
          bc5-toolchain: MISSING on the image: kernel-headers
          bc5-toolchain: MISSING on the image: binutils
          bc5-toolchain: MISSING on the image: make
          bc5-toolchain: MISSING on the image: spirv-tools-libs
          bc5-toolchain: MISSING on the image: expat
          bc5-toolchain: MISSING on the image: libffi
          ~/src/bc5/tools/scripts/bc5-toolchain.sh: line 75: ld: command not found
          ~/src/bc5/tools/scripts/bc5-toolchain.sh: line 75: rpm: command not found
          bc5-toolchain: compiler base: ; ; glibc-devel 
          bc5-toolchain: the sysroot would hold:
          bc5-toolchain: glib2 is not installed on this host
[bc5-setup]   (its check did not run here)
[bc5-setup] WOULD run: env BC5_TOOLCHAIN=~/bc5-toolchain bash ~/src/bc5/tools/scripts/bc5-toolchain.sh

[bc5-setup] == 4. the emulator builds (normal + lean) and bc5-mount
[bc5-setup] source: ~/src/bc5 (bc5-build.sh fast-forwards it from origin main), KytyPlus ~/src/KytyPlus at its pinned commit + backend/kytyplus-patches
[bc5-setup] about an hour on the first run; its log: ~/bc5-work/bc5-build.log
[bc5-setup] WOULD run: env BC5_SRC=~/src/bc5 KYTY_SRC=~/src/KytyPlus WORK=~/bc5-work BC5_TOOLCHAIN=~/bc5-toolchain BC5_BUILD_MOUNT=1 BC5_BUILD_LEAN=1 BC5_BUILD_NORMAL=1 bash ~/src/bc5/tools/scripts/bc5-build.sh
[bc5-setup] WOULD run: bash ~/src/bc5/tools/scripts/host-deps-check.sh ~/bc5-work/kytyplus-build/src/kyty_emulator ~/bc5-work/kytyplus-build-lean/src/kyty_emulator ~/bc5-work/bc5-tools-ubuntu/release/bc5-mount

[bc5-setup] == 5. the ten-ring amdgpu module (compute_pin=1 num_kcq=11 bc5_vm_nohole=3)
[bc5-setup] uupd.timer installs image updates by itself; each brings a new kernel and the module falls back to stock until rebuilt.
[bc5-setup] WOULD run as root: systemctl disable --now uupd.timer
[bc5-setup] state: loaded ten-ring module no, this boot pinned no, built for 7.3.5-ogc3.1.fc45.x86_64 no, installed no/unknown, pinned mode off/unknown
[bc5-setup] bc5-driver.sh check (read-only):
          ok    kernel 7.3.5-ogc3.1.fc45.x86_64 (source tag v7.3.5-ogc3 of OpenGamingCollective/linux)
          info  this boot: stock entry
          info  loaded amdgpu: stock
          ok    gcc 16 = the kernel's
          ok    make
          ok    perl
          ok    git
          ok    xz
          ok    modinfo
          info  no bison (not checked by build-pin.sh)
          info  no flex (not checked by build-pin.sh)
          info  no bc (not checked by build-pin.sh)
          ok    kernel-devel <stand-in root>/usr/src/kernels/7.3.5-ogc3.1.fc45.x86_64
          info  pahole absent (not needed: no vmlinux in kernel-devel)
          BAD   no installed amdgpu module (modinfo -n amdgpu)
          ok    patch 0001-amdgpu-compute-pin.patch c4e7133cb38ce9a0ff3fb3aa0a6c7ef4
          ok    patch 0003-amdgpu-32-compute-rings.patch 4fa2fd99b85b5a883c165ad44205bb35
          ok    patch 0006-amdgpu-vm-nohole-replace.patch 7e8e304ebb5d0280f67cbf53a04baa08
          ok    patch 0007-amdgpu-vm-nohole-flush.patch e817d5b555be4baacf37696be6d33d7d
          ok    patch 0008-amdgpu-vm-nohole-defer.patch a88d73d56a418821ee384588d37a7410
          ok    kit build-pin.sh fd292dfc98454e4671f515bc2736ba6e
          ok    kit trim0443.sh 68cde33760f62277e1c5284221fefac9
          ok    kit pin-once.sh 635b6cd9058105963eba92c42756db41
          ok    kit pin-once-boot.sh f04610869e3d3750b6b0ae0363602eb9
          ok    kit trial-pin.sh e5d3704acacfff0fcd71754fed98c498
          ok    kit trial-pin-live.sh f2375a81e603e4d8bb438deaa69c8641
          info  built: nothing in ~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64 (next: bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh build)
          info  installed: no <stand-in root>/var/lib/bc5-pin (bc5-pin not installed here)
          info  bc5-pin status (repository copy; as a user it shows '?' for what root alone can read):
                DRY: bash ~/src/bc5/tools/scripts/bc5-driver/bc5-pin/bc5-pin status
          info  uupd.timer (automatic image updates): enabled, 
          == bc5-driver check: 1 BLOCKER(S), see BAD above
[bc5-setup] WOULD run: bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh build ~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64
[bc5-setup] WOULD run as root: bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh install ~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64
[bc5-setup] a new deployment is staged (kernel arguments): bc5-pin enables only without one. Reboot, then run this script again.

[bc5-setup] == 6. system settings
[bc5-setup] WOULD create /etc/modules-load.d/bc5-udmabuf.conf (mode 644):
          + # BC5 (ADR 0006): the game's memory is imported into the GPU as dma-bufs
          + udmabuf
[bc5-setup] WOULD create /etc/udev/rules.d/70-bc5-udmabuf.rules (mode 644):
          + # BC5 (ADR 0006): the logged-in seat user may open /dev/udmabuf
          + SUBSYSTEM=="misc", KERNEL=="udmabuf", TAG+="uaccess"
[bc5-setup] WOULD run as root: udevadm control --reload
[bc5-setup] WOULD run as root: udevadm trigger --name-match=udmabuf
[bc5-setup] WOULD create /etc/security/limits.d/90-bc5-memlock.conf (mode 644):
          + # BC5: the locked-memory limit for user (2 GiB; takes effect at the next login)
          + user soft memlock 2147484
          + user hard memlock 2147484
[bc5-setup] WOULD create /etc/systemd/system/rtkit-daemon.service.d/bc5-limits.conf (mode 644):
          + # BC5 (exp 0429, F856): rtkit's per-user limits raised for the game's real-time job workers
          + [Service]
          + ExecStart=
          + ExecStart=/usr/libexec/rtkit-daemon --threads-per-user-max=64 --actions-per-burst-max=100
[bc5-setup] WOULD run as root: systemctl daemon-reload
[bc5-setup] WOULD run as root: systemctl try-restart rtkit-daemon.service
[bc5-setup] WOULD run as root: install -d -m 700 /var/swap
[bc5-setup] WOULD run as root: bash -c fallocate -l 6g /var/swap/swapfile && chmod 600 /var/swap/swapfile && mkswap /var/swap/swapfile
[bc5-setup] WOULD change /etc/fstab (mode 644), the old one kept for --undo:
          --- /etc/fstab (now)
          +++ /etc/fstab (new)
          @@ -1,2 +1,3 @@
           UUID=x / btrfs subvol=root,compress=zstd:1 0 0
           UUID=y /boot ext4 defaults 1 2
          +/var/swap/swapfile none swap defaults,pri=150,nofail 0 0

[bc5-setup] == 7. autologin and the play session (gamescope, no desktop)
[bc5-setup] note: plasmalogin has no running process to read (dry run or no display): its session path is assumed
[bc5-setup] WOULD create /etc/plasmalogin.conf.d/90-bc5-autologin.conf (mode 644):
          + # BC5 (bc5-setup.sh): log user into Plasma (Wayland) at boot; bc5-session-select switches Session=. Undo: bc5-setup.sh --undo
          + [Autologin]
          + User=user
          + Session=plasma
[bc5-setup] WOULD remove /etc/plasmalogin.conf.d/99-plasma-setup.conf (kept for --undo)
[bc5-setup] WOULD create /usr/local/bin/bc5-session-select (mode 755):
          + #!/usr/bin/bash
          + # BC5 exp 0448 (tag play448): the autologin session of the next login, plasma or bc5play. Root, through one sudoers line.
          + #   bc5-session-select plasma|bc5play
          + set -eu
          + C=/etc/plasmalogin.conf.d/90-bc5-autologin.conf
          + case "${1:-}" in
          +   plasma) S=plasma ;;
          +   bc5play) S=bc5play ;;
          +   *) echo "usage: $0 plasma|bc5play" >&2; exit 2 ;;
          + esac
          + [ "$(id -u)" = 0 ] || { echo "$0: needs root" >&2; exit 1; }
          + [ -f "$C" ] || { echo "$0: no $C" >&2; exit 1; }
          + # never point the autologin at a session the login manager cannot find (it would show the greeter)
          + [ "$S" = plasma ] || [ -f /usr/local/share/wayland-sessions/bc5play.desktop ] ||
          +   { echo "$0: no /usr/local/share/wayland-sessions/bc5play.desktop: staying on plasma" >&2; exit 1; }
          + grep -q '^Session=' "$C" || { echo "$0: no Session= line in $C" >&2; exit 1; }
          + T=$(mktemp "$C.XXXXXX")
          + sed "s/^Session=.*/Session=$S/" "$C" > "$T"
          + chmod 644 "$T"
          + mv -f "$T" "$C"
          + sync "$C"
          + echo "autologin session: $S"
[bc5-setup] WOULD create /usr/local/bin/bc5-play-session (mode 755):
          + #!/usr/bin/bash
          + # BC5 exp 0448 (tag play448): the bc5play login session. The autologin goes back to Plasma FIRST, so every end of
          + # this session (the game's exit, a crash, gamescope failing to start) returns to the desktop at the next login.
          + # Then gamescope takes the display and runs the launcher as its only client.
          + # A test started over ssh (play448-ssh.sh) leaves a one-shot command in ~/.config/bc5/play-cmd.sh: when it is there,
          + # gamescope runs it instead of the launcher, and the file is removed before it runs (one session, one command).
          + sudo -n /usr/local/bin/bc5-session-select plasma > /dev/null 2>&1 || true
          + M="$HOME/.config/bc5/play-mode"
          + LEAN=0
          + [ "$(cat "$M" 2> /dev/null)" = lean ] && LEAN=1
          + rm -f "$M"
          + L="$HOME/.local/state/bc5/play-session.log"
          + mkdir -p "${L%/*}"
          + exec >> "$L" 2>&1
          + CMD="$HOME/.config/bc5/play-cmd.sh"
          + RUN="$HOME/bc5-work/play-any.sh"
          + if [ -f "$CMD" ]; then
          +   RUN="$HOME/.local/state/bc5/play-cmd-running.sh"
          +   mv -f "$CMD" "$RUN" || RUN="$HOME/bc5-work/play-any.sh"
          + fi
          + echo "== $(date '+%F %T') bc5-play-session: lean $LEAN, gamescope $(command -v gamescope || echo MISSING), runs $RUN"
          + command -v gamescope > /dev/null || { echo "== $(date '+%F %T') bc5-play-session: end (no gamescope)"; exit 1; }
          + # The emulator's window needs a Wayland display (window.cpp: "wayland not available" otherwise, exit 65, 12-03 08:16):
          + # gamescope exposes its own Wayland socket to its clients (--expose-wayland; its socket is named gamescope-N in
          + # XDG_RUNTIME_DIR, TODO(verify) the name on gamescope 3.17), when this gamescope knows the option.
          + GW=()
          + gamescope --help 2>&1 | grep -q -- '--expose-wayland' && GW=(--expose-wayland)
          + echo "== $(date '+%F %T') bc5-play-session: gamescope options ${GW[*]:-(no --expose-wayland)}"
          + gamescope -f "${GW[@]}" -- /usr/bin/env BC5_LEAN="$LEAN" /usr/bin/bash "$RUN"
          + rc=$?
          + echo "== $(date '+%F %T') bc5-play-session: end, gamescope exit $rc"
          + exit "$rc"
[bc5-setup] WOULD create /usr/local/share/wayland-sessions/bc5play.desktop (mode 644):
          + [Desktop Entry]
          + Name=BC5 play (no desktop)
          + Comment=BC5 exp 0448 (tag play448): gamescope with the BC5 launcher, back to Plasma when the game exits
          + Exec=/usr/local/bin/bc5-play-session
          + Type=Application
          + DesktopNames=gamescope
[bc5-setup] WOULD create /etc/sudoers.d/bc5-session-select (mode 440):
          + # BC5 exp 0448 (tag play448): the play session's switch, two exact commands
          + user ALL=(root) NOPASSWD: /usr/local/bin/bc5-session-select plasma, /usr/local/bin/bc5-session-select bc5play
[bc5-setup] WOULD create /etc/plasmalogin.conf.d/91-bc5-play.conf (mode 644):
          + # BC5 exp 0448 (tag play448): log in again after a logout (no greeter). The session file lives in
          + # /usr/local/share/wayland-sessions, which the login manager reads by default (its strings; preflight.sh).
          + [Autologin]
          + Relogin=true
[bc5-setup] WOULD create /etc/systemd/system/bc5-play-fallback.service (mode 644):
          + # BC5 exp 0448 (tag play448): every boot logs in to Plasma, whatever autologin session a play left
          + [Unit]
          + Description=BC5 play448: autologin session back to plasma before the login manager
          + Before=plasmalogin.service
          + 
          + [Service]
          + Type=oneshot
          + ExecStart=/usr/local/bin/bc5-session-select plasma
          + 
          + [Install]
          + WantedBy=multi-user.target
[bc5-setup] WOULD run as root: systemctl daemon-reload
[bc5-setup] WOULD run as root: systemctl enable bc5-play-fallback.service

[bc5-setup] == 8. launchers and settings (~/bc5-work)
[bc5-setup] WOULD run: mkdir -p ~/bc5-work
[bc5-setup] WOULD run: mkdir -p ~/bc5-work/menu
[bc5-setup] WOULD run: mkdir -p ~/bc5-data
[bc5-setup] WOULD run: mkdir -p ~/bc5-data/games
[bc5-setup] WOULD run: mkdir -p ~/bc5-data/mnt
[bc5-setup] WOULD run: mkdir -p ~/bc5-data/cache
[bc5-setup] WOULD run: mkdir -p ~/bc5-data/captures/faults
[bc5-setup] WOULD run: chmod 700 ~/bc5-data
[bc5-setup] WOULD create ~/bc5-work/play-any.sh (mode 755):
          + #!/usr/bin/env bash
          + # BC5 (ADR 0011): the emulator window with its menu bar. Runs on the host since 2026-11-24 (ADR 0015: the build stays
          + # in the ubuntu distrobox, the emulator does not); the desktop shortcuts run ~/bc5-work/play-any.sh [path] directly, and a
          + # start over ssh goes through the user manager (systemd-run --user) for rtkit's realtime (F860).
          + #
          + #   play-any.sh                 the empty window (kyty_emulator --menu): File > Open game... /
          + #                               Installed games / Install game... / Uninstall game / Recent
          + #   play-any.sh <game.pkg>      a package: mounted and started by play-title.sh or, when the title is
          + #                               installed, from its folder
          + #   play-any.sh <dump.ffpfsc>   a game image: mounted by play-title.sh under
          + #                               ~/bc5-data/mnt/<first word of the file name>, or from its folder
          + #                               when the title is installed
          + #   play-any.sh <directory>     an installed game or an unpacked app0 folder: started by play-title.sh
          + #                               from the folder
          + # One script starts every title (exp 0448, 2026-12-01): what it does is decided by what the argument is (a folder, a
          + # package, an image), never by a title id; no title has a word of its own.
          + #
          + # Experiment 0420: one launcher for opening, installing and uninstalling games (it replaces exp
          + # 0409's play-any-0409.sh). An installed game is ~/bc5-data/games/<TITLE_ID>/ with the record
          + # .bc5-install.json that bc5-mount writes. The host never mounts, installs or deletes anything.
          + # Its menu ends the process with an exit code and this script does the rest:
          + #   75 = restart the same game (the title scripts handle it themselves)
          + #   76 = open the path written to $KYTY_BC5_MENU_DIR/choice.txt
          + #   77 = close the session (back to the empty window)
          + #   78 = action.txt says what: "install" (choice.txt = the image: bc5-mount install --verify runs
          + #        in the background into ~/bc5-data/games/<TITLE_ID>, its progress goes to
          + #        install-progress.txt, the menu comes back at once) or "uninstall" (choice.txt = the
          + #        folder: bc5-mount uninstall, which refuses anything but an installed game's folder);
          + #        the outcome is one line in result.txt, which the menu shows. No action: as 77.
          + #   anything else = quit.
          + # BC5_MENU_FULLSCREEN=1 opens the empty window fullscreen too (a game's fullscreen is its script's
          + # business). Output of the empty window goes to ~/bc5-work/play-menu-last.log; the title scripts
          + # keep their own logs. BC5_DRY=1 (tests) prints what would run instead of running it.
          + set -u
          + EMU=${BC5_EMU:-$HOME/bc5-work/kytyplus-build/src/kyty_emulator}
          + ENVF=${BC5_RUN_ENV:-$HOME/bc5-work/bc5-run.env}
          + export KYTY_BC5_MENU_DIR=${KYTY_BC5_MENU_DIR:-$HOME/bc5-work/menu}
          + LOG=$HOME/bc5-work/play-menu-last.log
          + # Experiment 0177: BC5_LEAN=1 (the "BC5 emulator (lean)" shortcut) runs the emulator built with
          + # KYTY_BC5_LEAN in ~/bc5-work/kytyplus-build-lean: no tracing, journal, counters, recorder or
          + # samplers, inside or outside; its own log file. The title scripts take the same switch.
          + if [ "${BC5_LEAN:-0}" = 1 ]; then
          +   EMU=${BC5_EMU_LEAN:-$HOME/bc5-work/kytyplus-build-lean/src/kyty_emulator} LOG=$HOME/bc5-work/play-menu-lean-last.log
          + fi
          + # 2026-10-25 (exp 0324, the maintainer): with BC5_LEAN=1 this script writes no log at all; BC5_LOGS=1 keeps
          + # its logs. The normal shortcut logs as before.
          + if [ "${BC5_LEAN:-0}" = 1 ] && [ "${BC5_LOGS:-0}" != 1 ]; then LOG=/dev/null; fi
          + TITLE_SCRIPT=${BC5_TITLE_SCRIPT:-$HOME/bc5-work/play-title.sh}
          + PKG_SCRIPT=${BC5_PKG_SCRIPT:-$TITLE_SCRIPT}; IMAGE_SCRIPT=${BC5_IMAGE_SCRIPT:-$TITLE_SCRIPT}  # a test may name another
          + GAMES_DIR=${BC5_GAMES_DIR:-$HOME/bc5-data/games}
          + BM=${BC5_MOUNT_BIN:-$HOME/bc5-work/bc5-tools-ubuntu/release/bc5-mount}
          + 
          + say() { echo "$*"; command -v notify-send >/dev/null 2>&1 && notify-send "BC5" "$*" 2>/dev/null; }
          + result() { printf '%s\n' "$*" > "$KYTY_BC5_MENU_DIR/result.txt"; echo "$*"; }
          + 
          + if pgrep '^kyty_emulator' >/dev/null; then say "The emulator is already running."; exit 1; fi
          + [ -x "$EMU" ] || { say "No emulator build at $EMU"; exit 1; }
          + [ -r "$ENVF" ] || { say "No settings file at $ENVF"; exit 1; }
          + mkdir -p "$KYTY_BC5_MENU_DIR" "$GAMES_DIR"
          + # exp 0412 (2026-11-14, the maintainer: the lean shortcut stops the Plasma shell for the play): lean-session.sh stops
          + # plasma-plasmashell.service now and starts it again when this launcher is gone, whatever ended it. It comes after
          + # every check that can refuse the start (2026-11-15, Codex 10:07 UTC, LESSONS R56: a second click used to stop the
          + # shell and rewrite the state before pgrep refused it); a stop that finds a live lean session (exit 3) refuses too.
          + if [ "${BC5_LEAN:-0}" = 1 ] && [ -x "$HOME/bc5-work/lean-session.sh" ]; then
          +   /usr/bin/bash "$HOME/bc5-work/lean-session.sh" stop $$
          +   [ $? = 3 ] && { say "A lean session is already running."; exit 1; }
          + fi
          + 
          + # ---- titles and installed games ----
          + 
          + # The title id of an image or package (bc5-mount inspect), or empty.
          + image_title_id() { "$BM" inspect "$1" 2>/dev/null | awk '/^title id:/ {print $3; exit}'; }
          + 
          + # The title id of a folder (its sce_sys/param.json), or empty.
          + dir_title_id() { sed -n 's/.*"titleId" *: *"\([A-Za-z0-9]*\)".*/\1/p' "$1/sce_sys/param.json" 2>/dev/null | head -n1; }
          + 
          + # An installed game's folder for an image: one whose record names this image, else the title's
          + # folder when it holds a record. Empty when none.
          + installed_dir_for() {
          +   local img=$1 d rec id
          +   for d in "$GAMES_DIR"/*/; do
          +     d=${d%/}; rec=$d/.bc5-install.json
          +     [ -L "$d" ] || [ ! -f "$rec" ] && continue
          +     grep -qF "\"image\": \"$img\"" "$rec" 2>/dev/null && { echo "$d"; return 0; }
          +   done
          +   id=$(image_title_id "$img")
          +   [ -n "$id" ] && [ ! -L "$GAMES_DIR/$id" ] && [ -f "$GAMES_DIR/$id/.bc5-install.json" ] && echo "$GAMES_DIR/$id"
          +   return 0
          + }
          + 
          + # ---- the empty window and a game ----
          + 
          + # The empty window: the settings of bc5-run.env (the input file, Fullscreen=, the video driver),
          + # no game, no captures.
          + run_menu() {
          +   local args="" line key val
          +   if [ "${BC5_DRY:-0}" = 1 ]; then echo "[dry-run] menu"; "$EMU" --menu; return $?; fi
          +   (
          +     while IFS= read -r line; do
          +       case "$line" in ''|'#'*) continue ;; esac
          +       key=${line%%=*}; val=${line#*=}
          +       if [ "$key" = PLAY_ARGS ]; then args=$val; else export "$key=$val"; fi
          +     done < "$ENVF"
          +     unset BC5_GC_DUMP_DIR
          +     [ "${BC5_MENU_FULLSCREEN:-0}" = 1 ] && args="$args --fullscreen"
          +     export XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-0} DISPLAY=${DISPLAY:-:0}
          +     cd "$HOME/bc5-work"
          +     echo "== $(date '+%F %T') menu, emulator $(stat -c '%y' "$EMU" | cut -c1-19)" > "$LOG"
          +     # shellcheck disable=SC2086
          +     exec "$EMU" --menu --printf-direction Silent --shader-log-direction Silent --command-buffer-dump false $args >> "$LOG" 2>&1
          +   )
          + }
          + 
          + # A game folder: the one script with BC5_GAME_DIR; it runs the restart loop itself.
          + run_dir() {
          +   local dir=$1
          +   [ "${BC5_DRY:-0}" = 1 ] && { echo "[dry-run] $TITLE_SCRIPT BC5_GAME_DIR=$dir (title $(dir_title_id "$dir"))"; return 0; }
          +   BC5_GAME_DIR=$dir "$TITLE_SCRIPT"
          + }
          + 
          + # A game: an installed title runs from its folder; else the one script mounts the package or the image.
          + run_game() {
          +   local path=$1 lower inst name mnt
          +   lower=$(printf '%s' "$path" | tr '[:upper:]' '[:lower:]')
          +   if [ -d "$path" ]; then
          +     run_dir "$path"
          +   elif [ "${lower%.pkg}" != "$lower" ] || [ "${lower%.ffpfsc}" != "$lower" ]; then
          +     inst=$(installed_dir_for "$path")
          +     if [ -n "$inst" ]; then
          +       run_dir "$inst"
          +     elif [ "${lower%.pkg}" != "$lower" ]; then
          +       [ "${BC5_DRY:-0}" = 1 ] && { echo "[dry-run] $PKG_SCRIPT BC5_PKG=$path"; return 0; }
          +       BC5_PKG=$path "$PKG_SCRIPT"
          +     else
          +       name=$(basename "$path"); name=${name%% *}; name=${name%.ffpfsc}
          +       mnt=$HOME/bc5-data/mnt/$name
          +       [ "${BC5_DRY:-0}" = 1 ] && { echo "[dry-run] $IMAGE_SCRIPT BC5_FFPFSC=$path BC5_FFPFSC_MOUNT=$mnt"; return 0; }
          +       BC5_FFPFSC=$path BC5_FFPFSC_MOUNT=$mnt "$IMAGE_SCRIPT"
          +     fi
          +   else
          +     say "Not a game: $path (a .pkg, a .ffpfsc or a folder)"
          +     return 77
          +   fi
          + }
          + 
          + # ---- install and uninstall ----
          + 
          + # The install, in the background: the menu comes back at once and shows install-progress.txt.
          + # One install at a time (install.lock); the record is written by --verify only when every file
          + # matched the image.
          + start_install() {
          +   local img=$1 id dest lockd=$KYTY_BC5_MENU_DIR/install.lock prog=$KYTY_BC5_MENU_DIR/install-progress.txt
          +   [ -f "$img" ] || { result "Install: no such image: $img"; return; }
          +   [ -x "$BM" ] || { result "Install: no bc5-mount at $BM"; return; }
          +   id=$(image_title_id "$img")
          +   [ -n "$id" ] || { result "Install: $img has no title id (bc5-mount inspect found none)"; return; }
          +   dest=$GAMES_DIR/$id
          +   [ -e "$dest" ] && { result "Install: $id is already installed at $dest (uninstall it first)"; return; }
          +   mkdir "$lockd" 2>/dev/null || { result "Install: another install is running"; return; }
          +   if [ "${BC5_DRY:-0}" = 1 ]; then
          +     echo "[dry-run] $BM install --verify $img $dest"
          +     rmdir "$lockd"; result "Installed $id (dry run)"; return
          +   fi
          +   echo "Installing $id: starting" > "$prog"
          +   (
          +     ilog=$HOME/bc5-work/install-last.log
          +     "$BM" install --verify "$img" "$dest" 2> >(while IFS= read -r l; do
          +         printf '%s\n' "$l" >> "$ilog"
          +         case "$l" in "[bc5-install] "*) printf 'Installing %s: %s\n' "$id" "${l#\[bc5-install\] }" > "$prog" ;; esac
          +       done) > "$ilog.out"
          +     rc=$?
          +     cat "$ilog.out" >> "$ilog" 2>/dev/null; rm -f "$ilog.out"
          +     if [ "$rc" = 0 ] && [ -f "$dest/.bc5-install.json" ]; then
          +       result "Installed $id at $dest"
          +     else
          +       result "Install of $id failed (exit $rc): $(tail -n 1 "$ilog" | cut -c1-200); the partly written $dest is left for --resume (see $ilog)"
          +     fi
          +     rm -f "$prog"; rmdir "$lockd" 2>/dev/null
          +   ) < /dev/null > /dev/null 2>&1 &
          +   disown 2>/dev/null || true
          + }
          + 
          + run_uninstall() {
          +   local dir=$1 out
          +   [ -d "$KYTY_BC5_MENU_DIR/install.lock" ] && { result "Uninstall: an install is running; try again when it is done"; return; }
          +   [ -x "$BM" ] || { result "Uninstall: no bc5-mount at $BM"; return; }
          +   if out=$("$BM" uninstall "$dir" --games "$GAMES_DIR" 2>&1); then
          +     result "$(printf '%s' "$out" | tail -n 1 | cut -c1-300)"
          +   else
          +     result "Uninstall refused or failed: $(printf '%s' "$out" | tail -n 1 | cut -c1-300)"
          +   fi
          + }
          + 
          + # ---- the loop ----
          + 
          + PATH_TO_OPEN=${1:-}
          + while :; do
          +   if [ -z "$PATH_TO_OPEN" ]; then
          +     run_menu; RC=$?
          +   else
          +     [ -e "$PATH_TO_OPEN" ] || { say "No such file: $PATH_TO_OPEN"; PATH_TO_OPEN=""; continue; }
          +     run_game "$PATH_TO_OPEN"; RC=$?
          +   fi
          +   case $RC in
          +     76) PATH_TO_OPEN=$(head -n1 "$KYTY_BC5_MENU_DIR/choice.txt" 2>/dev/null) ;;
          +     77) PATH_TO_OPEN="" ;;
          +     78)
          +       ACTION=$(head -n1 "$KYTY_BC5_MENU_DIR/action.txt" 2>/dev/null || true)
          +       CHOICE=$(head -n1 "$KYTY_BC5_MENU_DIR/choice.txt" 2>/dev/null || true)
          +       rm -f "$KYTY_BC5_MENU_DIR/action.txt"
          +       case "$ACTION" in
          +         install) start_install "$CHOICE" ;;
          +         uninstall) run_uninstall "$CHOICE" ;;
          +       esac
          +       PATH_TO_OPEN="" ;;
          +     *) exit $RC ;;
          +   esac
          +   sleep 1 # let the previous window go before the next one opens
          + done
[bc5-setup] WOULD create ~/bc5-work/play-title.sh (mode 755):
          + #!/usr/bin/env bash
          + # BC5: start ONE game, any title, on the direct GPU path with the shared build and the settings of
          + # ~/bc5-work/bc5-run.env (exp 0448, 2026-12-01: the maintainer's order that no title needs a word of its own).
          + # What is started is decided only by what the argument IS, never by a title id or a name:
          + #   BC5_GAME_DIR=<folder>                          an installed or unpacked game: run from the folder, no mount
          + #   BC5_PKG=<file.pkg>                             a package: mounted with bc5-mount (its block cache, two malloc arenas)
          + #   BC5_FFPFSC=<image> BC5_FFPFSC_MOUNT=<dir>      a game image: mounted with bc5-mount at the given mountpoint
          + # play-any.sh (the two desktop shortcuts) calls it with one of the three. It replaces the two per-title scripts; it
          + # sets no behaviour word: what a title needs the build decides at run time (src/bc5/switch_defaults.hpp and the code).
          + # Runs on the host; started over ssh it must go through the user manager (systemd-run --user) for rtkit (F860).
          + # The emulator's output goes to ~/bc5-work/play-last.log (lean: play-lean-last.log), the mount's to play-mount.log.
          + set -u
          + ulimit -c 0  # exp 0409/0413: no core dump of the emulator (systemd-coredump froze the desktop for minutes)
          + EMU=~/bc5-work/kytyplus-build/src/kyty_emulator
          + ENVF=${BC5_RUN_ENV:-$HOME/bc5-work/bc5-run.env}
          + LOG=~/bc5-work/play-last.log
          + # BC5_LEAN=1 (the lean shortcut): the build without tracing, journal, counters, recorder or samplers; its own log.
          + if [ "${BC5_LEAN:-0}" = 1 ]; then
          +   EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=~/bc5-work/play-lean-last.log
          + fi
          + MLOG=~/bc5-work/play-mount.log
          + # With BC5_LEAN=1 this script writes no log at all; BC5_LOGS=1 keeps its logs.
          + # A test runner may name the two logs of its run (BC5_PLAY_LOG, BC5_MOUNT_LOG); the shortcuts never do.
          + [ -n "${BC5_PLAY_LOG:-}" ] && LOG=$BC5_PLAY_LOG
          + [ -n "${BC5_MOUNT_LOG:-}" ] && MLOG=$BC5_MOUNT_LOG
          + if [ "${BC5_LEAN:-0}" = 1 ] && [ "${BC5_LOGS:-0}" != 1 ]; then LOG=/dev/null MLOG=/dev/null; fi
          + [ -n "${BC5_EMU:-}" ] && EMU=$BC5_EMU  # another binary (an A/B against an older build)
          + BM=${BC5_MOUNT_BIN:-$HOME/bc5-work/bc5-tools-ubuntu/release/bc5-mount}
          + 
          + say() { echo "$*"; command -v notify-send >/dev/null 2>&1 && notify-send "BC5" "$*" 2>/dev/null; }
          + 
          + # What the argument is: a folder, a package or an image. Exactly one.
          + KIND="" SRC="" M=""
          + if [ -n "${BC5_GAME_DIR:-}" ]; then KIND=dir; M=$BC5_GAME_DIR
          + elif [ -n "${BC5_PKG:-}" ]; then KIND=pkg; SRC=$BC5_PKG; M=${BC5_PKG_MOUNT:-$HOME/bc5-data/mnt/pkg-play}
          + elif [ -n "${BC5_FFPFSC:-}" ]; then KIND=image; SRC=$BC5_FFPFSC; M=${BC5_FFPFSC_MOUNT:-}
          + else say "Nothing to start: give BC5_GAME_DIR, BC5_PKG or BC5_FFPFSC (play-any.sh does)."; exit 1; fi
          + 
          + if pgrep '^kyty_emulator' >/dev/null; then say "The emulator is already running."; exit 1; fi
          + [ -x "$EMU" ] || { say "No emulator build at $EMU"; exit 1; }
          + [ -r "$ENVF" ] || { say "No settings file at $ENVF"; exit 1; }
          + case $KIND in
          +   dir) [ -d "$M" ] || { say "No game folder at $M."; exit 1; } ;;
          +   pkg) [ -r "$SRC" ] || { say "No package at $SRC"; exit 1; } ;;
          +   image) [ -r "$SRC" ] || { say "No game image at $SRC"; exit 1; }
          +          [ -n "$M" ] || { say "No mountpoint for the image (BC5_FFPFSC_MOUNT)."; exit 1; } ;;
          + esac
          + 
          + PLAY_ARGS=""
          + while IFS= read -r line; do
          +   case "$line" in ''|'#'*) continue ;; esac
          +   key=${line%%=*}; val=${line#*=}
          +   if [ "$key" = PLAY_ARGS ]; then PLAY_ARGS=$val; else export "$key=$val"; fi
          + done < "$ENVF"
          + PLAY_ARGS="$PLAY_ARGS ${BC5_PLAY_ARGS:-}"  # extra emulator arguments for this start (a test runner: --fullscreen)
          + unset BC5_GC_DUMP_DIR
          + [ "${BC5_LEAN:-0}" = 1 ] && unset KYTY_BC5_INPUT_RECORD PLAY_CAPTURE  # lean: no input recorder, no journal
          + # A property of mounting a PACKAGE, not of a title: decoded blocks kept between starts (exp 0113, at most 8 GiB).
          + [ "$KIND" = pkg ] && export BC5_MOUNT_DISK_CACHE=${BC5_MOUNT_DISK_CACHE:-$HOME/bc5-data/cache/bc5-mount}
          + # The normal build's diagnostics, the same for every title (none with BC5_LEAN=1):
          + #   at a fence timeout, the buffer the GPU ran is dumped and its draws journalled (exp 0160; BC5_NO_TIMEOUT_PROBE=1: off)
          + #   PLAY_CAPTURE=1 in the settings file: the direct path's journal with the frame profile, under
          + #   ~/bc5-data/captures/play-<date>/gc; the capture's folder is written to ~/bc5-work/last-play-capture
          + #   one line a second each: the frame-time counter, the audio push rate, the measure line (exp 0174)
          + if [ "${BC5_LEAN:-0}" != 1 ]; then
          +   [ "${BC5_NO_TIMEOUT_PROBE:-0}" = 1 ] || export BC5_DIRECT_TIMEOUT_PROBE=1
          +   if [ "${PLAY_CAPTURE:-}" = 1 ]; then
          +     CAPD=$HOME/bc5-data/captures/play-$(date +%Y%m%d-%H%M)
          +     mkdir -p "$CAPD/gc" && export BC5_GC_DUMP_DIR="$CAPD/gc" BC5_DIRECT_FRAME_PROFILE=1 BC5_DIRECT_TIMING=1
          +     echo "$CAPD" > ~/bc5-work/last-play-capture
          +   fi
          +   export KYTY_BC5_FPS_COUNTER=1 KYTY_BC5_AUDIO_TRACE=1 KYTY_BC5_MEASURE=1
          +   [ "${BC5_CPU_SAMPLER:-0}" = 1 ] && ( ~/bc5-work/cpu-sampler.sh 0 7200 ~/bc5-work/cpu-last.txt < /dev/null > /dev/null 2>&1 & )
          + fi
          + ~/bc5-work/pad-volume.sh >> "$LOG" 2>&1 || true; ~/bc5-work/pad-volume.sh --watch $$ >> "$LOG" 2>&1 &  # F94: the pad ALSA volume resets on every replug
          + export XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-0} DISPLAY=${DISPLAY:-:0}
          + 
          + MP=""
          + # A mount counts only when the game's sce_sys/param.json reads non-empty (exp 0439: a dead FUSE endpoint still passes
          + # `mountpoint -q`); a dead one is unmounted, lazily if it must be, before a new mount.
          + mount_live() { mountpoint -q "$1" && [ -s "$1/sce_sys/param.json" ]; }
          + mount_clear_dead() { # $1 mountpoint, $2 log
          +   mountpoint -q "$1" || return 0
          +   mount_live "$1" && return 0
          +   echo "$(date '+%F %T') dead mount at $1 (param.json not readable): unmounted" >> "$2"
          +   fusermount3 -u "$1" 2>> "$2" || fusermount3 -u -z "$1" 2>> "$2"
          +   ! mountpoint -q "$1"
          + }
          + if [ "$KIND" != dir ]; then
          +   mkdir -p "$M"
          +   mount_clear_dead "$M" "$MLOG" || { say "A dead mount at $M could not be removed (fusermount3 -u -z failed)."; exit 1; }
          +   if ! mount_live "$M"; then
          +     # glibc's malloc arenas capped at 2 for the mount (exp 0288, F353): about 100 MiB less, loads not slower
          +     MALLOC_ARENA_MAX=2 "$BM" mount "$SRC" "$M" > "$MLOG" 2>&1 &
          +     MP=$!
          +     for _ in $(seq 1 300); do mount_live "$M" && break; sleep 0.2; done
          +   fi
          +   mount_live "$M" || { say "Mounting failed: $M/sce_sys/param.json is not readable (see $MLOG; with BC5_LEAN=1 run with BC5_LOGS=1 to keep it)."; exit 1; }
          + fi
          + # A failed unmount does not hang the launcher: retry, then a lazy unmount, and wait for bc5-mount at most 10 s.
          + cleanup() {
          +   [ -n "$MP" ] || return 0
          +   local i
          +   for i in 1 2 3 4 5; do fusermount3 -u "$M" 2>> "$MLOG" && break; sleep 1; done
          +   if mountpoint -q "$M"; then
          +     echo "$(date '+%F %T') unmount of $M failed 5 times; lazy unmount" >> "$MLOG"
          +     fusermount3 -u -z "$M" 2>> "$MLOG"
          +   fi
          +   for i in $(seq 1 20); do kill -0 "$MP" 2> /dev/null || break; sleep 0.5; done
          +   if kill -0 "$MP" 2> /dev/null; then
          +     echo "$(date '+%F %T') bc5-mount $MP still running 10 s after the unmount; not waited for" >> "$MLOG"
          +   else
          +     wait "$MP" 2> /dev/null
          +   fi
          + }
          + trap cleanup EXIT
          + 
          + # Where the saves are. The build keeps every title's saves under one root, in a folder named by the title's own id
          + # (~/bc5-work/_SaveData/<id>). A LEFTOVER, for the maintainer to decide: an older launcher kept saves under a root of
          + # its own, ~/bc5-work/_SaveData-pkg-play. If that root holds a folder for the game being started (the id is read from
          + # the game's own sce_sys/param.json, whatever game it is), the saves are there and that root is used, so that no save
          + # seems lost; otherwise nothing is set. The test is the folder's existence, never a title id written here.
          + # A save root already given in the environment (a test runner's own copy) is NEVER replaced: a test must not write
          + # into his saves.
          + OLDSAVES=$HOME/bc5-work/_SaveData-pkg-play
          + GID=$(sed -n 's/.*"titleId" *: *"\([A-Za-z0-9]*\)".*/\1/p' "$M/sce_sys/param.json" 2> /dev/null | head -n1)
          + [ -z "${KYTY_BC5_SAVEDATA_DIR:-}" ] && [ -n "$GID" ] && [ -d "$OLDSAVES/$GID" ] && export KYTY_BC5_SAVEDATA_DIR=$OLDSAVES
          + 
          + {
          +   echo "== $(date '+%F %T') emulator $(stat -c '%y' "$EMU" | cut -c1-19); a $KIND"
          +   grep -v '^#' "$ENVF" | grep -v '^$'
          + } > "$LOG"
          + cd ~/bc5-work
          + # Exit code 75 is the F2 menu's "Restart game": start the emulator again, with the mount and the settings kept.
          + while :; do
          +   # shellcheck disable=SC2086
          +   "$EMU" --game "$M" --printf-direction Silent --shader-log-direction Silent --command-buffer-dump false $PLAY_ARGS >> "$LOG" 2>&1
          +   RC=$?
          +   [ "$RC" = 75 ] || break
          +   echo "== $(date '+%F %T') restart requested from the F2 menu" >> "$LOG"
          + done
          + echo "== $(date '+%F %T') exit $RC" >> "$LOG"
          + exit $RC
[bc5-setup] WOULD create ~/bc5-work/lean-session.sh (mode 755):
          + #!/usr/bin/env bash
          + # BC5: the lean session for a play, shared (~/bc5-work/lean-session.sh; exp 0412 README section 96; from lean0412.sh of
          + # 2026-11-11, README section 30; the maintainer's yes of 2026-11-14 to "the lean shortcut stops the Plasma shell for
          + # the time of a play"). Called by play-any.sh when BC5_LEAN=1. No root.
          + # While the emulator runs, the parts of the desktop that hold memory and GPU buffers and are not needed in a game are
          + # stopped: plasma-plasmashell.service (the panel, the desktop and the notifications: about 170 MiB of memory and
          + # 174 MiB of GPU memory, README section 18). KWin, PipeWire, the pad's path, sshd and tailscale are not touched.
          + # Everything stopped is started again when the launcher's process is gone, whatever ended it: a watcher of its own
          + # (setsid, outside the launcher's process group) waits for that and runs the restore, so a normal exit, the hard
          + # stop, a crash and a kill of the launcher all end the same way. The state is in <state file>.
          + #   lean-session.sh dry                    what would be stopped, with its memory now; stops nothing
          + #   lean-session.sh stop <launcher pid>    claim the session, stop the units that are active, note them, start the
          + #                                          watcher; exit 3 and change nothing when another live process owns it
          + #   lean-session.sh restore [owner pid]    start the noted units again (the watcher runs this; safe to run by hand,
          + #                                          twice); exit 3 and change nothing while another live process owns the
          + #                                          session (a lean play runs); the claim goes when the restore succeeds
          + #   lean-session.sh watch <pid> <start>    (internal) wait until that launcher is gone, take the claim, restore
          + # One owner (2026-11-15, Codex's entry of 10:07 UTC in codex-to-claude.md; LESSONS R56): a second lean click while a
          + # session ran used to replace the state with the units active right then. The session has one owner, the token
          + # "pid starttime" (field 22 of /proc/<pid>/stat, so a reused pid is not taken for the owner) in <state>.owner/pid.
          + # One critical section (2026-11-15, Codex's entries of 10:37 and 15:40 UTC; LESSONS R56, second occurrence; R35/R36):
          + # every read of the owner, every write of the owner or the state and every start or stop of a unit runs under one
          + # lock (flock on <state>.lock), and the owner's token is checked again right before each of them. The watcher keeps
          + # the claim through its retries (it lives, so a stop meanwhile is refused) and releases it only after a successful
          + # restore or when it gives up. Without flock there is no lean session (stop exits 1, the play runs with the
          + # desktop); a restore still runs, unlocked, so the shell always comes back.
          + # Tests: LEAN_TEST_BARRIER=<dir> makes each named point wait for <dir>/<point>.go (it writes <point>.reached first);
          + # test-lean-session.sh (exp 0412) and test-lean-race.sh (exp 0420) force every interleaving with it, on stand-ins.
          + set -u
          + E=$HOME/bc5-work; STATE=$E/lean-session.state; LOG=$E/lean-session.log; OWN=$STATE.owner; LOCK=$STATE.lock
          + UNITS="plasma-plasmashell.service"
          + say() { printf '%s lean: %s\n' "$(date '+%F %T')" "$*" | tee -a "$LOG"; }
          + # The start time of a process (field 22 of /proc/<pid>/stat), empty when it is gone.
          + started() {
          +   local s
          +   s=$(cat "/proc/$1/stat" 2> /dev/null) || return 0
          +   s=${s##*) }
          +   # shellcheck disable=SC2086
          +   set -- $s
          +   echo "${20:-}"
          + }
          + token() { echo "$1 $(started "$1")"; }
          + # "pid starttime" of the owner, empty when there is none.
          + owner() { cat "$OWN/pid" 2> /dev/null; }
          + alive() { [ -n "${1:-}" ] && [ -n "${2:-}" ] && [ -d "/proc/$1" ] && [ "$(started "$1")" = "$2" ]; }
          + # A live owner other than the token $1 (may be empty): 0 when there is one.
          + other_owner() {
          +   local o
          +   o=$(owner)
          +   # shellcheck disable=SC2086
          +   [ -n "$o" ] && [ "$o" != "${1:-}" ] && alive $o
          + }
          + set_owner() { mkdir -p "$OWN" && printf '%s\n' "$1" > "$OWN/.pid.$$" && mv -f "$OWN/.pid.$$" "$OWN/pid"; }
          + barrier() {
          +   local d=${LEAN_TEST_BARRIER:-} i=0
          +   [ -n "$d" ] || return 0
          +   : > "$d/$1.reached"
          +   while [ ! -e "$d/$1.go" ] && [ "$i" -lt 300 ]; do sleep 0.1; i=$((i + 1)); done
          + }
          + # Run this script's own step "$@" holding the lock (-o: the step's children, the watcher among them, never hold it).
          + # 75: the lock was not had in time.
          + locked() { flock -o -w "${LEAN_LOCK_S:-60}" -E 75 "$LOCK" /usr/bin/bash "$0" _locked "$@"; }
          + have_flock() { command -v flock > /dev/null 2>&1; }
          + 
          + # The steps below run only inside locked() (or, for a restore without flock, alone).
          + step_stop() { # <launcher token>
          +   local me=$1 o
          +   o=$(owner)
          +   if other_owner "$me"; then say "the lean session of ${o%% *} is running: nothing changed for ${me%% *}"; return 3; fi
          +   # shellcheck disable=SC2086
          +   alive $me || { say "the launcher ${me%% *} is gone: no lean session"; return 1; }
          +   [ -n "$o" ] && [ "$o" != "$me" ] && say "the owner ${o%% *} is gone: ${me%% *} takes the session over (the units it noted are kept)"
          +   set_owner "$me" || return 1
          +   # The owner alone writes the state; what an earlier session noted and could not start again stays in it.
          +   [ "$(owner)" = "$me" ] || return 1
          +   { cat "$STATE" 2> /dev/null
          +     for u in $UNITS; do
          +       if [ "$(systemctl --user is-active "$u" 2> /dev/null)" = active ]; then echo "$u"; fi
          +     done; } | awk 'NF && !seen[$0]++' > "$STATE.new" || return 1
          +   [ "$(owner)" = "$me" ] || { rm -f "$STATE.new"; return 1; }
          +   mv -fT "$STATE.new" "$STATE" || return 1
          +   # The watcher first: if stopping fails half way, the restore still comes.
          +   # shellcheck disable=SC2086
          +   (setsid nohup /usr/bin/bash "$0" watch $me > /dev/null 2>&1 < /dev/null &)
          +   while read -r u; do
          +     [ -n "$u" ] || continue
          +     [ "$(owner)" = "$me" ] || { say "the claim of ${me%% *} is gone: no more stops"; return 1; }
          +     if [ "$(systemctl --user is-active "$u" 2> /dev/null)" = active ]; then
          +       if systemctl --user stop "$u"; then say "stopped $u"; else say "could not stop $u"; fi
          +     fi
          +   done < "$STATE"
          +   return 0
          + }
          + step_restore() { # [caller token]: 0 done, 1 a start failed (the state keeps it), 3 another live owner has the session
          +   local me=${1:-} o
          +   o=$(owner)
          +   if other_owner "$me"; then say "the lean session of ${o%% *} is running: no restore now"; return 3; fi
          +   if [ ! -s "$STATE" ]; then
          +     say "nothing to restore"
          +     # shellcheck disable=SC2086
          +     if [ -n "$o" ] && { [ "$o" = "$me" ] || ! alive $o; }; then rm -rf "$OWN"; fi
          +     return 0
          +   fi
          +   # A unit that could not be started stays in the state file, so that a later restore tries it again (2026-11-15,
          +   # Codex's review: the file used to go to .done whatever happened, and the next restore said "nothing to restore").
          +   : > "$STATE.left" || return 1
          +   while read -r u; do
          +     [ -n "$u" ] || continue
          +     if other_owner "$me"; then echo "$u" >> "$STATE.left"; continue; fi   # the token again, right before the start
          +     if [ "$(systemctl --user is-active "$u" 2> /dev/null)" = active ]; then say "$u is active already"; else
          +       if systemctl --user start "$u"; then say "started $u"; else say "COULD NOT START $u (kept for the next restore; by hand: systemctl --user start $u)"; echo "$u" >> "$STATE.left"; fi
          +     fi
          +   done < "$STATE"
          +   if other_owner "$me"; then rm -f "$STATE.left"; return 3; fi
          +   if [ -s "$STATE.left" ]; then mv -fT "$STATE.left" "$STATE"; return 1; fi   # the claim stays with its owner
          +   rm -f "$STATE.left"; mv -fT "$STATE" "$STATE.done"
          +   o=$(owner)
          +   # shellcheck disable=SC2086
          +   if [ -n "$o" ] && { [ "$o" = "$me" ] || ! alive $o; }; then rm -rf "$OWN"; fi
          +   return 0
          + }
          + step_handover() { # <launcher token> <watcher token>: 0 the watcher owns it now, 4 it was taken over
          +   barrier handover-locked
          +   [ "$(owner)" = "$1" ] || { say "the session of ${1%% *} was taken over (owner: $(owner || true)): this watcher ends"; return 4; }
          +   set_owner "$2" && [ "$(owner)" = "$2" ]
          + }
          + step_release() { # <token>
          +   [ "$(owner)" = "$1" ] && rm -rf "$OWN"
          +   return 0
          + }
          + 
          + case "${1:-}" in
          +   dry)
          +     for u in $UNITS; do
          +       echo "dry: would stop $u (now $(systemctl --user is-active "$u" 2>&1), memory $(( $(systemctl --user show -p MemoryCurrent --value "$u" 2> /dev/null | grep -E '^[0-9]+$' || echo 0) / 1048576 )) MiB) and start it again when the launcher is gone"
          +     done
          +     have_flock || echo "dry: flock is missing: stop would refuse (no lean session)"
          +     echo "dry: nothing stopped" ;;
          +   stop)
          +     PID=${2:?the launcher pid}
          +     mkdir -p "$E" || exit 1
          +     have_flock || { say "flock is missing: no lean session for $PID"; exit 1; }
          +     barrier stop-before-lock
          +     locked stop "$(token "$PID")"; rc=$?
          +     [ "$rc" = 75 ] && { say "the lock was busy: no lean session for $PID"; exit 1; }
          +     exit "$rc" ;;
          +   restore)
          +     me=""; [ -n "${2:-}" ] && me=$(token "$2")
          +     if have_flock; then locked restore "$me"; rc=$?; [ "$rc" = 75 ] && say "the lock was busy: no restore"; exit "$rc"; fi
          +     say "flock is missing: the restore runs unlocked"; step_restore "$me"; exit $? ;;
          +   watch)
          +     PID=${2:?the launcher pid}; START=${3:-}
          +     while alive "$PID" "$START"; do sleep 1; done
          +     barrier watch-gone
          +     have_flock || { say "flock is missing: the watcher restores unlocked"; step_restore ""; exit $?; }
          +     ME=$(token $$)
          +     locked handover "$PID $START" "$ME" || exit 0
          +     barrier watch-owned
          +     for _ in 1 2 3 4 5 6; do   # a failed start is tried again; the claim stays the watcher's meanwhile
          +       locked restore "$ME"; rc=$?
          +       [ "$rc" = 0 ] && exit 0
          +       [ "$rc" = 3 ] && { say "the session is not this watcher's any more: it ends"; exit 0; }
          +       barrier watch-retry
          +       sleep "${LEAN_RETRY_S:-5}"
          +     done
          +     say "the watcher gives up after six tries; the state file keeps what is left"
          +     locked release "$ME"; exit 1 ;;
          +   _locked)
          +     shift; step=$1; shift
          +     case "$step" in
          +       stop) step_stop "$@" ;;
          +       restore) step_restore "$@" ;;
          +       handover) step_handover "$@" ;;
          +       release) step_release "$@" ;;
          +       *) exit 2 ;;
          +     esac
          +     exit $? ;;
          +   *) echo "usage: lean-session.sh dry | stop <launcher pid> | restore [owner pid]"; exit 1 ;;
          + esac
[bc5-setup] WOULD create ~/bc5-work/pad-volume.sh (mode 755):
          + #!/usr/bin/env bash
          + # BC5 (F69/F79/F94): the DualSense is a 4-channel USB audio device; its haptics and speaker
          + # streams are unfelt and inaudible unless both its PipeWire sink and its ALSA PCM control are at
          + # full volume. The desktop had the sink at 40 %, and the ALSA control comes back at 76 % (-24 dB)
          + # every time the pad is plugged in. wpctl, amixer and aplay are the host's; the launchers run on the
          + # host since 2026-11-24 (before, in the distrobox, this script re-ran itself on the host, F94).
          + #   pad-volume.sh            set both once
          + #   pad-volume.sh --watch P  set both every 3 s while process P lives (a replugged pad included)
          + export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
          + 
          + set_once() {
          +   local quiet=${1:-}
          +   for id in $(wpctl status 2>/dev/null | grep -i "DualSense\|Wireless Controller" | grep -iv "source\|input" | sed -E "s/^[^0-9]*([0-9]+)\. .*/\1/"); do
          +     wpctl set-volume "$id" 1.0 2>/dev/null && [ -z "$quiet" ] && echo "pad sink $id volume 1.0"
          +   done
          +   local card
          +   card=$(aplay -l 2>/dev/null | grep -i "Wireless Controller\|DualSense" | head -1 | sed -E "s/^card ([0-9]+).*/\1/")
          +   if [ -n "$card" ]; then
          +     if ! amixer -c "$card" sget PCM 2>/dev/null | grep -q "\[100%\]"; then
          +       amixer -c "$card" sset PCM 100% >/dev/null 2>&1 && echo "pad card $card PCM 100% ($(date +%T))"
          +     elif [ -z "$quiet" ]; then
          +       echo "pad card $card PCM 100%"
          +     fi
          +   fi
          + }
          + 
          + if [ "${1:-}" = "--watch" ]; then
          +   PID=${2:?process id}
          +   while kill -0 "$PID" 2>/dev/null; do
          +     set_once quiet
          +     sleep 3
          +   done
          + else
          +   set_once
          + fi
[bc5-setup] WOULD create ~/bc5-work/play-switch.sh (mode 755):
          + #!/usr/bin/bash
          + # BC5 exp 0448 (tag play448): what the two desktop shortcuts run. Switches the next login to the bc5play session
          + # (gamescope, no desktop) and logs out of Plasma; the session returns to Plasma when the game exits.
          + # On any refusal it starts the game in the desktop, as before.
          + #   play-switch.sh lean|normal
          + MODE=${1:-normal}
          + case "$MODE" in lean) LEAN=1 ;; normal) LEAN=0 ;; *) echo "usage: $0 lean|normal" >&2; exit 2 ;; esac
          + say() { echo "$*"; command -v notify-send > /dev/null 2>&1 && notify-send "BC5" "$*" 2> /dev/null; }
          + in_desktop() { exec /usr/bin/env BC5_LEAN="$LEAN" /usr/bin/bash "$HOME/bc5-work/play-any.sh"; }
          + mkdir -p "$HOME/.config/bc5"
          + echo "$MODE" > "$HOME/.config/bc5/play-mode"
          + if ! sudo -n /usr/local/bin/bc5-session-select bc5play > /dev/null 2>&1; then
          +   rm -f "$HOME/.config/bc5/play-mode"
          +   say "the play session could not be selected: the game starts in the desktop"
          +   in_desktop
          + fi
          + do_logout() { # Plasma 6's logout without the dialog, through whichever D-Bus client is installed
          +   if command -v qdbus6 > /dev/null; then qdbus6 org.kde.Shutdown /Shutdown org.kde.Shutdown.logout
          +   elif command -v qdbus > /dev/null; then qdbus org.kde.Shutdown /Shutdown org.kde.Shutdown.logout
          +   elif command -v gdbus > /dev/null; then gdbus call --session --dest org.kde.Shutdown --object-path /Shutdown --method org.kde.Shutdown.logout
          +   elif command -v dbus-send > /dev/null; then dbus-send --session --print-reply --dest=org.kde.Shutdown /Shutdown org.kde.Shutdown.logout
          +   else return 1; fi
          + }
          + if do_logout > /dev/null 2>&1; then exit 0; fi
          + sudo -n /usr/local/bin/bc5-session-select plasma > /dev/null 2>&1
          + rm -f "$HOME/.config/bc5/play-mode"
          + say "the logout failed: the game starts in the desktop"
          + in_desktop
[bc5-setup] WOULD create ~/bc5-work/bc5-run.env (mode 644):
          + # BC5 track B: the settings the game is run with (one KEY=VALUE per line, no quotes).
          + # The launcher reads this file at every start; it is updated whenever a setting has been
          + # confirmed by a GPU run. The emulator binary is always the latest build
          + # (~/bc5-work/kytyplus-build/src/kyty_emulator).
          + #
          + # The submission mode (direct) and the submission chains are the emulator's own defaults (switch_defaults.hpp).
          + # Experiment 0448 (2026-12-01): nothing in this file names a title or a title's heap. The two heap-name lists, a
          + # library pack and the flip deferral were here until then; the build decides those for every title at run time.
          + # The installed file on the box since 2026-12-01 13:25 is 64263beb: the same settings with ~ expanded, and
          + # BC5_GC_MODE=direct, which the box's file has kept.
          + BC5_DIRECT_JOURNAL=min
          + KYTY_GUEST_MEMORY_MB=13824
          + SDL_JOYSTICK_DISABLE_UDEV=1
          + SDL_VIDEODRIVER=wayland
          + # Extra emulator arguments, e.g. --fullscreen
          + PLAY_ARGS=
          + # Input configuration (patch 0001, hostInput.cpp): bindings, disabled pad inputs, keyboard layout.
          + # See input.cfg next to this file and backend/kytyplus-patches/input.example.cfg in the repository.
          + KYTY_BC5_INPUT_CONFIG=~/bc5-work/input.cfg
          + # Confirmed by runs 120-131 (2026-10-06): the queue consumer does not finish jobs inline.
          + # 2026-10-13: the pad recorded as KYTY_BC5_INPUT_CMD lines, for replaying a route played by hand
          + KYTY_BC5_INPUT_RECORD=~/bc5-work/route-record.txt
          + # 2026-10-13: journal + frame profile of play sessions (the normal build), for measurements
          + PLAY_CAPTURE=1
[bc5-setup] WOULD create ~/bc5-work/input.cfg (mode 644):
          + # BC5 input configuration, written by the settings overlay (F2). Hand edits are fine;
          + # the grammar and the names are in backend/kytyplus-patches/input.example.cfg.

[bc5-setup] == 9. desktop shortcuts (exactly two: normal and lean)
[bc5-setup] WOULD create ~/Desktop/BC5 emulator.desktop (mode 755):
          + [Desktop Entry]
          + Type=Application
          + Version=1.0
          + Name=BC5 emulator
          + Comment=BC5: the emulator with its measurements and logs, with its menu (File > Open game / Install game)
          + Exec=/usr/bin/bash ~/bc5-work/play-switch.sh normal
          + Icon=applications-games
          + Terminal=false
          + Categories=Game;
          + StartupNotify=false
[bc5-setup] WOULD create ~/Desktop/BC5 emulator (lean).desktop (mode 755):
          + [Desktop Entry]
          + Type=Application
          + Version=1.0
          + Name=BC5 emulator (lean)
          + Comment=BC5: the lean emulator (no measurements), with its menu (File > Open game / Install game)
          + Exec=/usr/bin/bash ~/bc5-work/play-switch.sh lean
          + Icon=applications-games
          + Terminal=false
          + Categories=Game;
          + StartupNotify=false

[bc5-setup] == 10. recovery nets (watchdog, bc5-gpu-watch, efi-pstore)
[bc5-setup] WOULD create /etc/systemd/system.conf.d/90-bc5-watchdog.conf (mode 644):
          + # BC5: feed the hardware watchdog; a hung kernel resets the box (tools/scripts/watchdog-setup)
          + [Manager]
          + RuntimeWatchdogSec=30s
          + RebootWatchdogSec=2min
[bc5-setup] WOULD create /etc/sysctl.d/90-bc5-panic.conf (mode 644):
          + # BC5: reboot 10 s after a panic; panic on an oops and on soft/hard lockups (tools/scripts/watchdog-setup)
          + kernel.panic = 10
          + kernel.panic_on_oops = 1
          + kernel.softlockup_panic = 1
          + kernel.hardlockup_panic = 1
[bc5-setup] WOULD run as root: sysctl --load=/etc/sysctl.d/90-bc5-panic.conf
[bc5-setup] WOULD create /usr/local/sbin/bc5-gpu-watch.sh (mode 755):
          + #!/usr/bin/env bash
          + # BC5 (2026-10-27): reboot the BC-250 when an amdgpu reset does not finish. Installed as /usr/local/sbin/bc5-gpu-watch.sh
          + # by install.sh beside this file, run as root by bc5-gpu-watch.service.
          + #
          + # Why: at 13:29 that day a GPU hang's reset never finished and the box stood still for 26 minutes until the maintainer
          + # reset it by hand. The kernel did not lock up (no soft/hard-lockup panic), PID 1 kept feeding the hardware watchdog
          + # (tools/scripts/watchdog-setup), and this kernel has no hung-task detector (CONFIG_DETECT_HUNG_TASK is not set), so
          + # nothing turned the stall into a reboot. This watcher reads the kernel log itself (dmesg --follow-new, straight from
          + # /dev/kmsg: the journal stopped writing in that hang) and arms on a ring timeout or a GPU reset begin. A ring reset
          + # that succeeds, or a full reset that ends with "GPU reset(N) succeeded", disarms it. If neither comes within
          + # BC5_GPU_WATCH_GRACE seconds (60), it syncs the disks and crashes the kernel through SysRq (s, then c). With
          + # kernel.panic_on_oops=1 and kernel.panic=10 (watchdog-setup) the box reboots 10 s later, and with efi-pstore on
          + # (tools/scripts/pstore-setup) the panic writes the kernel log's tail, so the stall is on record.
          + # A recovered hang (exp 0342 R2: "Ring gfx_0.0.0 reset succeeded") never reaches the deadline.
          + # A ring reset that FAILS is acted on at once, with a 1-s sync instead of 5. On this APU the full reset that follows
          + # (MODE1, about 4 s later) took the box down at 12:52 and 14:25 that day. At 14:25 nothing brought it back: the
          + # watcher armed but the box was gone before its deadline, and the hardware watchdog did not reset it. The panic has
          + # to come before MODE1 starts. Every ring reset in the box's journals either succeeded (880) or was followed by a
          + # dead box (2).
          + # usage: bc5-gpu-watch.sh            (the service)
          + #        bc5-gpu-watch.sh --test     (reads kernel lines from stdin, prints what it would do, acts on nothing)
          + set -u
          + GRACE=${BC5_GPU_WATCH_GRACE:-60}
          + TEST=0; [ "${1:-}" = --test ] && TEST=1
          + say() { if [ "$TEST" = 1 ]; then echo "bc5-gpu-watch: $*"; else echo "<4>bc5-gpu-watch: $*" > /dev/kmsg; fi; }
          + deadline=0; armed_by=
          + act() {   # [sync seconds] [reason]
          +   say "${2:-no reset end $GRACE s after [$armed_by]}: syncing and crashing the kernel for a reboot (SysRq s, c)"
          +   [ "$TEST" = 1 ] && { echo "WOULD REBOOT"; exit 0; }
          +   echo s > /proc/sysrq-trigger; sleep "${1:-5}"
          +   echo c > /proc/sysrq-trigger
          +   sleep 30; echo b > /proc/sysrq-trigger   # if the crash did not reboot (panic settings undone): reboot outright
          + }
          + if [ "$TEST" = 1 ]; then exec 3<&0; else exec 3< <(dmesg --follow-new --notime 2> /dev/null); fi
          + say "watching the kernel log for amdgpu resets that do not finish (grace $GRACE s)"
          + while :; do
          +   if IFS= read -r -t 5 -u 3 line; then
          +     case "$line" in
          +       *bc5-gpu-watch:*) ;;   # its own kmsg lines quote the amdgpu line: matching them fed back (18:55, F420)
          +       *amdgpu*"GPU reset("*") succeeded"* | *amdgpu*"Ring "*" reset succeeded"*)
          +         [ "$deadline" != 0 ] && say "disarmed: $line"
          +         deadline=0; armed_by= ;;
          +       *amdgpu*"Ring "*" reset failed"*)
          +         act 1 "a ring reset failed [$line]: crashing before the full reset" ;;
          +       *amdgpu*"GPU reset begin"* | *amdgpu*"ring "*" timeout"*)
          +         if [ "$deadline" = 0 ]; then deadline=$(( $(date +%s) + GRACE )); armed_by=$line; say "armed: $line"; fi ;;
          +     esac
          +   else
          +     rc=$?
          +     if [ "$rc" -le 128 ]; then   # end of input (test) or dmesg gone (service: restart)
          +       [ "$TEST" = 1 ] && { [ "$deadline" != 0 ] && act; echo "END (no reboot)"; exit 0; }
          +       say "the kernel log stream ended (rc $rc): exiting for a restart"; exit 1
          +     fi
          +   fi
          +   if [ "$deadline" != 0 ] && [ "$(date +%s)" -ge "$deadline" ]; then act; fi
          + done
[bc5-setup] WOULD create /etc/systemd/system/bc5-gpu-watch.service (mode 644):
          + # BC5: reboot the box when an amdgpu reset does not finish (tools/scripts/gpu-watch-setup)
          + [Unit]
          + Description=BC5: reboot when an amdgpu reset does not finish
          + After=systemd-modules-load.service
          + 
          + [Service]
          + ExecStart=/usr/local/sbin/bc5-gpu-watch.sh
          + Restart=always
          + RestartSec=5
          + 
          + [Install]
          + WantedBy=multi-user.target
[bc5-setup] WOULD create /etc/systemd/system/bc5-pstore-copy.service (mode 644):
          + # BC5: copy the kernel's panic records to ~/bc5-data/captures/pstore (tools/scripts/pstore-setup)
          + [Unit]
          + Description=BC5: copy pstore panic records to ~/bc5-data/captures/pstore
          + After=systemd-pstore.service
          + ConditionDirectoryNotEmpty=/var/lib/systemd/pstore
          + 
          + [Service]
          + Type=oneshot
          + ExecStart=/bin/sh -c 'd=~/bc5-data/captures/pstore; mkdir -p "$$d"; cp -rn /var/lib/systemd/pstore/. "$$d/"; chown -R user: "$$d"; chmod -R go-rwx "$$d"'
          + 
          + [Install]
          + WantedBy=multi-user.target
[bc5-setup] WOULD run as root: systemctl daemon-reload
[bc5-setup] WOULD run as root: systemctl enable --now bc5-gpu-watch.service
[bc5-setup] WOULD run as root: systemctl enable bc5-pstore-copy.service
[bc5-setup] WOULD run as root: systemctl daemon-reexec

[bc5-setup] == done (dry run)
[bc5-setup] 55 change(s) would be made, 0 problem(s). Nothing was changed.
[bc5-setup] not done by this script (yours): your games (.ffpfsc or .pkg dumped on your own PS5) and saves; File > Open game or
[bc5-setup] File > Install game in the emulator puts them under ~/bc5-data. BC5 fetches no game, save, firmware or key.
[bc5-setup] a reboot is needed for: kernel-arguments. After it, run this script again: it finishes what waited for the reboot.
[bc5-setup] reboot later yourself: sudo systemctl reboot
[bc5-setup] log: ~/.local/state/bc5-setup/logs/bc5-setup-20261204-073953-dry.log
```

## 2. The same box after both runs (stand-in of the installed state): a re-run

```
$ bash tools/scripts/bc5-setup.sh --dry-run --skip toolchain,build

[bc5-setup] == 0. preflight (dry run: nothing is changed)
[bc5-setup] bc5-setup 20261204-074006, user user, kernel 7.3.5-ogc3.1.fc45.x86_64, log ~/.local/state/bc5-setup/logs/bc5-setup-20261204-074006-dry.log
[bc5-setup] system: Bazzite 45 (FROM Fedora Kinoite)
[bc5-setup] kernel: 7.3.5-ogc3.1.fc45.x86_64 (an OpenGamingCollective kernel: the ten-ring module is built from its tag)
[bc5-setup] GPU: AMD BC-250 (1002:13fe)

[bc5-setup] == 1. kernel arguments
[bc5-setup] ok    ttm.pages_limit=3407872
[bc5-setup] ok    udmabuf.size_limit_mb=1024

[bc5-setup] == 2. host tools
[bc5-setup] ok    gcc 16 (the kernel's major version)
[bc5-setup] ok    kernel-devel /usr/src/kernels/7.3.5-ogc3.1.fc45.x86_64
[bc5-setup] ok    git curl rpm2cpio cpio tar xz zstd gcc make perl modinfo flock gamescope diff udevadm

[bc5-setup] == 5. the ten-ring amdgpu module (compute_pin=1 num_kcq=11 bc5_vm_nohole=3)
[bc5-setup] ok    uupd.timer is disabled (update the image by hand, then run this script again)
[bc5-setup] state: loaded ten-ring module yes, this boot pinned yes, built for 7.3.5-ogc3.1.fc45.x86_64 yes, installed yes, pinned mode on
[bc5-setup] bc5-driver.sh check (read-only):
          ok    kernel 7.3.5-ogc3.1.fc45.x86_64 (source tag v7.3.5-ogc3 of OpenGamingCollective/linux)
          info  this boot: the bc5-pin entry (bc5.pin=1)
          info  loaded amdgpu: the pin build (compute_pin=1, num_kcq=11, bc5_vm_nohole=3)
          ok    gcc 16 = the kernel's
          ok    make
          ok    perl
          ok    git
          ok    xz
          ok    modinfo
          info  no bison (not checked by build-pin.sh)
          info  no flex (not checked by build-pin.sh)
          info  no bc (not checked by build-pin.sh)
          ok    kernel-devel <stand-in root>/usr/src/kernels/7.3.5-ogc3.1.fc45.x86_64
          info  pahole absent (not needed: no vmlinux in kernel-devel)
          BAD   no installed amdgpu module (modinfo -n amdgpu)
          ok    patch 0001-amdgpu-compute-pin.patch c4e7133cb38ce9a0ff3fb3aa0a6c7ef4
          ok    patch 0003-amdgpu-32-compute-rings.patch 4fa2fd99b85b5a883c165ad44205bb35
          ok    patch 0006-amdgpu-vm-nohole-replace.patch 7e8e304ebb5d0280f67cbf53a04baa08
          ok    patch 0007-amdgpu-vm-nohole-flush.patch e817d5b555be4baacf37696be6d33d7d
          ok    patch 0008-amdgpu-vm-nohole-defer.patch a88d73d56a418821ee384588d37a7410
          ok    kit build-pin.sh fd292dfc98454e4671f515bc2736ba6e
          ok    kit trim0443.sh 68cde33760f62277e1c5284221fefac9
          ok    kit pin-once.sh 635b6cd9058105963eba92c42756db41
          ok    kit pin-once-boot.sh f04610869e3d3750b6b0ae0363602eb9
          ok    kit trial-pin.sh e5d3704acacfff0fcd71754fed98c498
          ok    kit trial-pin-live.sh f2375a81e603e4d8bb438deaa69c8641
          info  built: ~/bc5-work/driver/7.3.5-ogc3.1.fc45.x86_64, PIN acb22dcb3de5d16fcf4d66b2fd133721, for kernel ? (NOT this kernel)
          info  installed: <stand-in root>/var/lib/bc5-pin exists, readable by root only (sudo bash ~/src/bc5/tools/scripts/bc5-driver/bc5-driver.sh check shows the module)
          info  bc5-pin status (repository copy; as a user it shows '?' for what root alone can read):
                DRY: bash ~/src/bc5/tools/scripts/bc5-driver/bc5-pin/bc5-pin status
          info  uupd.timer (automatic image updates): disabled, 
          == bc5-driver check: 1 BLOCKER(S), see BAD above
[bc5-setup] ok    the ten-ring module is loaded and pinned for this kernel

[bc5-setup] == 6. system settings
[bc5-setup] ok    udmabuf is loaded at boot
[bc5-setup] ok    /dev/udmabuf goes to the seat's user (uaccess)
[bc5-setup] WOULD create /etc/security/limits.d/90-bc5-memlock.conf (mode 644):
          + # BC5: the locked-memory limit for user (2 GiB; takes effect at the next login)
          + user soft memlock 2147484
          + user hard memlock 2147484
[bc5-setup] ok    rtkit's per-user limits raised
[bc5-setup] ok    /var/swap/swapfile in /etc/fstab

[bc5-setup] == 7. autologin and the play session (gamescope, no desktop)
[bc5-setup] note: plasmalogin has no running process to read (dry run or no display): its session path is assumed
[bc5-setup] ok    /etc/plasmalogin.conf.d/90-bc5-autologin.conf logs user in
[bc5-setup] ok    /usr/local/bin/bc5-session-select
[bc5-setup] ok    /usr/local/bin/bc5-play-session
[bc5-setup] ok    /usr/local/share/wayland-sessions/bc5play.desktop
[bc5-setup] ok    /etc/sudoers.d/bc5-session-select
[bc5-setup] ok    /etc/plasmalogin.conf.d/91-bc5-play.conf
[bc5-setup] ok    /etc/systemd/system/bc5-play-fallback.service
[bc5-setup] ok    bc5-play-fallback.service enabled

[bc5-setup] == 8. launchers and settings (~/bc5-work)
[bc5-setup] WOULD run: chmod 700 ~/bc5-data
[bc5-setup] ok    ~/bc5-work/play-any.sh
[bc5-setup] ok    ~/bc5-work/play-title.sh
[bc5-setup] ok    ~/bc5-work/lean-session.sh
[bc5-setup] ok    ~/bc5-work/pad-volume.sh
[bc5-setup] ok    ~/bc5-work/play-switch.sh
[bc5-setup] ok    ~/bc5-work/bc5-run.env
[bc5-setup] ok    ~/bc5-work/input.cfg (yours, left as it is)

[bc5-setup] == 9. desktop shortcuts (exactly two: normal and lean)
[bc5-setup] ok    ~/Desktop/BC5 emulator.desktop
[bc5-setup] ok    ~/Desktop/BC5 emulator (lean).desktop

[bc5-setup] == done (dry run)
[bc5-setup] 2 change(s) would be made, 0 problem(s). Nothing was changed.
[bc5-setup] not done by this script (yours): your games (.ffpfsc or .pkg dumped on your own PS5) and saves; File > Open game or
[bc5-setup] File > Install game in the emulator puts them under ~/bc5-data. BC5 fetches no game, save, firmware or key.
[bc5-setup] log: ~/.local/state/bc5-setup/logs/bc5-setup-20261204-074006-dry.log
```

## 3. Undo after a full install (stand-in manifests written by hand in the form the script records)

```
$ bash tools/scripts/bc5-setup.sh --dry-run --undo

[bc5-setup] == undo (dry run: nothing is changed)
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/Desktop
[bc5-setup] WOULD run: mv -f ~/Desktop/BC5 emulator (lean).desktop ~/.local/state/bc5-setup/undone-20261204-074013~/Desktop/BC5 emulator (lean).desktop
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/Desktop
[bc5-setup] WOULD run: mv -f ~/Desktop/BC5 emulator.desktop ~/.local/state/bc5-setup/undone-20261204-074013~/Desktop/BC5 emulator.desktop
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work
[bc5-setup] WOULD run: mv -f ~/bc5-work/input.cfg ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work/input.cfg
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work
[bc5-setup] WOULD run: mv -f ~/bc5-work/bc5-run.env ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work/bc5-run.env
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work
[bc5-setup] WOULD run: mv -f ~/bc5-work/play-switch.sh ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work/play-switch.sh
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work
[bc5-setup] WOULD run: mv -f ~/bc5-work/pad-volume.sh ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work/pad-volume.sh
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work
[bc5-setup] WOULD run: mv -f ~/bc5-work/lean-session.sh ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work/lean-session.sh
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work
[bc5-setup] WOULD run: mv -f ~/bc5-work/play-title.sh ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work/play-title.sh
[bc5-setup] WOULD run: mkdir -p ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work
[bc5-setup] WOULD run: mv -f ~/bc5-work/play-any.sh ~/.local/state/bc5-setup/undone-20261204-074013~/bc5-work/play-any.sh
[bc5-setup] WOULD run: mv -f ~/.local/state/bc5-setup/manifest ~/.local/state/bc5-setup/manifest.undone-20261204-074013
[bc5-setup] WOULD run as root: bash -c systemctl disable bc5-play-fallback.service
[bc5-setup] WOULD run as root: rm -f /etc/systemd/system/bc5-play-fallback.service
[bc5-setup] WOULD run as root: rm -f /etc/plasmalogin.conf.d/91-bc5-play.conf
[bc5-setup] WOULD run as root: rm -f /etc/sudoers.d/bc5-session-select
[bc5-setup] WOULD run as root: rm -f /usr/local/share/wayland-sessions/bc5play.desktop
[bc5-setup] WOULD run as root: rm -f /usr/local/bin/bc5-play-session
[bc5-setup] WOULD run as root: rm -f /usr/local/bin/bc5-session-select
[bc5-setup] WOULD run as root: cp -a /var/lib/bc5-setup/backup/etc/plasmalogin.conf.d/99-plasma-setup.conf /etc/plasmalogin.conf.d/99-plasma-setup.conf
[bc5-setup] WOULD run as root: rm -f /etc/plasmalogin.conf.d/90-bc5-autologin.conf
[bc5-setup] WOULD run as root: cp -a /var/lib/bc5-setup/backup/etc/fstab /etc/fstab
[bc5-setup] WOULD run as root: bash -c swapoff /var/swap/swapfile 2>/dev/null; rm -f /var/swap/swapfile; btrfs subvolume delete /var/swap 2>/dev/null || rmdir /var/swap 2>/dev/null; true
[bc5-setup] WOULD run as root: rm -f /etc/systemd/system/rtkit-daemon.service.d/bc5-limits.conf
[bc5-setup] WOULD run as root: rm -f /etc/udev/rules.d/70-bc5-udmabuf.rules
[bc5-setup] WOULD run as root: bash -c bash /var/lib/bc5-pin/bc5-pin uninstall
[bc5-setup] WOULD run as root: bash -c systemctl enable --now uupd.timer
[bc5-setup] WOULD run as root: bash -c rpm-ostree kargs --delete-if-present=udmabuf.size_limit_mb=1024
[bc5-setup] WOULD run as root: bash -c rpm-ostree kargs --delete-if-present=ttm.pages_limit=3407872
[bc5-setup] WOULD run as root: mv -f /var/lib/bc5-setup/manifest /var/lib/bc5-setup/manifest.undone-20261204-074013
[bc5-setup] WOULD run as root: systemctl daemon-reload
[bc5-setup] WOULD run as root: udevadm control --reload
[bc5-setup] undo: 26 step(s). Left in place (delete by hand if wanted): ~/src/bc5, ~/src/KytyPlus, ~/bc5-toolchain, ~/bc5-work (builds, logs,
[bc5-setup] the module build under ~/bc5-work/driver), ~/bc5-data (your games and saves: never touched), and the backups in ~/.local/state/bc5-setup and /var/lib/bc5-setup.
[bc5-setup] A reboot puts the kernel arguments and the stock amdgpu back in effect.
[bc5-setup] log: ~/.local/state/bc5-setup/logs/bc5-setup-20261204-074013-dry-undo.log
```
