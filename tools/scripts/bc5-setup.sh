#!/usr/bin/env bash
# bc5-setup.sh: BC5 on a fresh AMD BC-250 in one script. It downloads and installs everything BC5 needs:
#   - the build dependencies: the private toolchain ~/bc5-toolchain (tools/scripts/bc5-toolchain.sh; nothing is layered
#     into the system image, ADR 0015);
#   - the BC5 source (~/src/bc5) and KytyPlus (~/src/KytyPlus), and both emulator builds, normal and lean, plus bc5-mount
#     (tools/scripts/bc5-build.sh, checked with tools/scripts/host-deps-check.sh);
#   - the ten-ring amdgpu module for the running kernel, pinned on every boot by bc5-pin with
#     compute_pin=1 num_kcq=11 bc5_vm_nohole=3 (tools/scripts/bc5-driver/bc5-driver.sh build, install, enable);
#   - the system settings: the kernel arguments, udmabuf, the memlock limit, rtkit's limits, a 6 GiB swap file, the
#     autologin, the play session without the desktop and its session selector (exp 0448 play448), the launchers,
#     bc5-run.env, and exactly two desktop shortcuts (normal and lean).
# It never fetches, reads or changes game packages, saves or anything else under ~/bc5-data beyond creating its empty
# folders. It needs no Sony firmware, keys or SDK, and installs none.
#
# One command on a new box (as your own user, on the host, in the KDE desktop or over ssh):
#   curl -fsSLO https://raw.githubusercontent.com/RedMadKnight/BC5/main/tools/scripts/bc5-setup.sh
#   bash bc5-setup.sh --dry-run        # prints every change, changes nothing
#   bash bc5-setup.sh                  # does it (sudo asks for your password once)
# Run outside a clone, it clones BC5 into ~/src/bc5 and continues with the copy of itself from there.
#
# Options:
#   -n, --dry-run        print every change it would make (with a diff for each file), change nothing
#   --undo               restore every file it changed from its backups and undo its other steps (with --dry-run: print)
#   -y, --yes            answer yes to its questions (never to the reboot)
#   --no-reboot          do not ask about a reboot at the end; only say whether one is needed
#   --skip a,b           leave out components; --only a,b runs only these
#   --rebuild            replace emulator builds that this script did not make (see "build" below)
#   --with-recovery      also the box's recovery nets: hardware watchdog + panic reboot, bc5-gpu-watch, efi-pstore
#   -h, --help           this text
# Components, in order: kargs deps toolchain build driver system session launchers shortcuts [recovery]
#   kargs      ttm.pages_limit=3407872 (13 GiB GTT, D12) and udmabuf.size_limit_mb=1024 (F125) through rpm-ostree kargs;
#              with --with-recovery also efi_pstore.pstore_disable=0 (one staged deployment, one reboot)
#   deps       checks the host tools the image must carry (gcc of the kernel's major version, kernel-devel, make, perl, git,
#              curl, rpm2cpio, cpio, xz, gamescope, ...); on rpm-ostree it layers nothing and stops with the list
#   toolchain  tools/scripts/bc5-toolchain.sh (about 2.5 GB, each download verified); a re-run refreshes the sysroot
#   build      tools/scripts/bc5-build.sh: normal + lean + bc5-mount. It refuses to replace an emulator build that this
#              script did not make (a dev box's shared builds) unless --rebuild is given
#   driver     uupd.timer off (automatic image updates bring a new kernel), bc5-driver.sh build, install, enable
#   system     udmabuf loaded at boot + uaccess, memlock limit, rtkit's limits, /var/swap/swapfile (6 GiB, pri 150)
#   session    autologin into Plasma, the bc5play gamescope session, bc5-session-select + its sudoers line, the
#              Relogin drop-in, bc5-play-fallback.service
#   launchers  play-any.sh, play-title.sh, lean-session.sh, pad-volume.sh, play-switch.sh, bc5-run.env, input.cfg into
#              ~/bc5-work; the ~/bc5-data folders
#   shortcuts  "BC5 emulator" and "BC5 emulator (lean)" on the desktop (play-switch.sh normal|lean)
#   recovery   (only with --with-recovery) tools/scripts/watchdog-setup, gpu-watch-setup, pstore-setup, as files here
#
# Re-running is safe: every file is compared first and written only when it differs; a component already in place
# is reported as "ok". The first time a file is changed or removed, its original is kept (user files under
# ~/.local/state/bc5-setup/backup, system files under /var/lib/bc5-setup/backup) and listed in a manifest; --undo
# walks the manifests backwards. Builds, clones, the toolchain and the module build directory are not removed by
# --undo (they are listed for deleting by hand). Log: ~/.local/state/bc5-setup/logs/bc5-setup-<time>.log.
#
# Supported: Bazzite (Fedora atomic, rpm-ostree, KDE Plasma with plasma-login-manager) on an AMD BC-250 (1002:13fe)
# running an OpenGamingCollective kernel (*-ogc*.fc*), which is what the ten-ring module is built from. Anything else
# stops with a message. Laptop tests only: BC5_SETUP_ROOT (a stand-in root for /etc, /proc, /sys, /usr, /var, /boot) and
# BC5_SETUP_KV (a kernel name for uname -r) are read with --dry-run alone.
set -uo pipefail
export LC_ALL=C
umask 022

ME=$(readlink -f "$0" 2> /dev/null || echo "$0")
HERE=$(cd "$(dirname "$ME")" && pwd)
ARGS=("$@")
DRY=0 UNDO=0 YES=0 NOREBOOT=0 REBUILD=0 RECOVERY=0 SKIP=, ONLY=
while [ $# -gt 0 ]; do
  case "$1" in
    -n | --dry-run) DRY=1 ;;
    --undo) UNDO=1 ;;
    -y | --yes) YES=1 ;;
    --no-reboot) NOREBOOT=1 ;;
    --rebuild) REBUILD=1 ;;
    --with-recovery) RECOVERY=1 ;;
    --skip) shift; SKIP=",${1:-},"; ;;
    --skip=*) SKIP=",${1#*=}," ;;
    --only) shift; ONLY=",${1:-},"; ;;
    --only=*) ONLY=",${1#*=}," ;;
    -h | --help) sed -n '2,/^set -uo/p' "$ME" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
    *) echo "bc5-setup: unknown option $1 (--help lists them)" >&2; exit 2 ;;
  esac
  shift
done

if [ "$DRY" = 1 ]; then R=${BC5_SETUP_ROOT:-}; KV=${BC5_SETUP_KV:-$(uname -r)}; else R=; KV=$(uname -r); fi
U=$(id -un)
BC5_SRC=${BC5_SRC:-$HOME/src/bc5}
BC5_REPO=${BC5_REPO:-https://github.com/RedMadKnight/BC5.git}
KYTY_SRC=${KYTY_SRC:-$HOME/src/KytyPlus}
WORK=${WORK:-$HOME/bc5-work}
DATA=${DATA:-$HOME/bc5-data}
T=${BC5_TOOLCHAIN:-$HOME/bc5-toolchain}
STATE=${XDG_STATE_HOME:-$HOME/.local/state}/bc5-setup
RSTATE=/var/lib/bc5-setup
TS=$(date +%Y%m%d-%H%M%S)
PAGES_LIMIT=3407872 # 13 GiB of GTT on the 16 GB board (D12)
UDMABUF_MB=1024     # one dma-buf import up to 1 GiB (F125)
SWAPFILE=/var/swap/swapfile SWAP_SIZE=6g SWAP_PRI=150
CHANGES=0 PROBLEMS=0 NEED_REBOOT=0 REBOOT_WHY=
SESSION_OK=0
TMPD=$(mktemp -d "${TMPDIR:-/tmp}/bc5-setup.XXXXXX") || exit 1
trap 'rm -rf "$TMPD"' EXIT

# ---- output and log ----
mkdir -p "$STATE/logs" || { echo "bc5-setup: cannot create $STATE/logs" >&2; exit 1; }
LOG=$STATE/logs/bc5-setup-$TS$([ "$DRY" = 1 ] && echo -dry)$([ "$UNDO" = 1 ] && echo -undo).log
exec > >(tee -a "$LOG") 2>&1
say() { printf '[bc5-setup] %s\n' "$*"; }
head1() { printf '\n[bc5-setup] == %s\n' "$*"; }
would() { CHANGES=$((CHANGES + 1)); if [ "$DRY" = 1 ]; then printf '[bc5-setup] WOULD %s\n' "$*"; else printf '[bc5-setup] %s\n' "$*"; fi; }
bad() { printf '[bc5-setup] PROBLEM: %s\n' "$*"; PROBLEMS=$((PROBLEMS + 1)); }
die() { printf '[bc5-setup] STOPPED: %s\n' "$*"; printf '[bc5-setup] log: %s\n' "$LOG"; exit 1; }
p() { printf '%s%s' "$R" "$1"; } # a system path, under the stand-in root in a laptop dry run
want() {
  case "$SKIP" in *",$1,"*) return 1 ;; esac
  if [ -n "$ONLY" ]; then case "$ONLY" in *",$1,"*) return 0 ;; *) return 1 ;; esac; fi
  [ "$1" != recovery ] || [ "$RECOVERY" = 1 ]
}
ask() { # question; yes with --yes; no without a terminal
  local a=
  [ "$YES" = 1 ] && { say "$1 [y/N] yes (--yes)"; return 0; }
  [ -t 0 ] || { say "$1 [y/N] no (no terminal)"; return 1; }
  printf '[bc5-setup] %s [y/N] ' "$1"; read -r a || true
  case "$a" in y | Y | yes | tak | t) return 0 ;; *) return 1 ;; esac
}

# ---- running commands ----
as_user() { # a command that changes something, as the user
  if [ "$DRY" = 1 ]; then would "run: $*"; return 0; fi
  CHANGES=$((CHANGES + 1)); say "run: $*"; "$@"
}
as_root() { # the same as root
  if [ "$DRY" = 1 ]; then would "run as root: $*"; return 0; fi
  CHANGES=$((CHANGES + 1)); say "run as root: $*"; sudo "$@"
}
rd() { cat "$1" 2> /dev/null || { [ "$DRY" = 1 ] && sudo -n cat "$1" 2> /dev/null; } || { [ "$DRY" = 0 ] && sudo cat "$1" 2> /dev/null; }; }
rexists() { [ -e "$1" ] || sudo -n test -e "$1" 2> /dev/null; }

# ---- the manifests: one line per change, "file<TAB>path<TAB>backup|-" or "act<TAB>id<TAB>undo command" ----
man_of() { [ "$1" = root ] && echo "$RSTATE/manifest" || echo "$STATE/manifest"; }
bak_of() { [ "$1" = root ] && echo "$RSTATE/backup" || echo "$STATE/backup"; }
man_has() { # scope type key
  local m; m=$(man_of "$1")
  if [ "$1" = root ]; then sudo -n cat "$(p "$m")" 2> /dev/null || cat "$(p "$m")" 2> /dev/null; else cat "$m" 2> /dev/null; fi |
    awk -F'\t' -v t="$2" -v k="$3" '$1==t && $2==k {f=1} END {exit !f}'
}
man_add() { # scope type key data
  [ "$DRY" = 1 ] && return 0
  local m; m=$(man_of "$1")
  if [ "$1" = root ]; then
    sudo install -d -m 700 "$RSTATE" && printf '%s\t%s\t%s\n' "$2" "$3" "$4" | sudo tee -a "$m" > /dev/null
  else
    mkdir -p "$STATE" && printf '%s\t%s\t%s\n' "$2" "$3" "$4" >> "$m"
  fi
}
act_done() { man_has "$1" act "$2"; }
act_add() { man_add "$1" act "$2" "$3"; } # scope id undo-command

# Keep the original of a path once, before the first change (undo restores it, or removes a file that was not there).
keep_original() { # scope path
  local s=$1 f=$2 b
  man_has "$s" file "$f" && return 0
  [ "$DRY" = 1 ] && return 0
  b=$(bak_of "$s")$f
  if [ "$s" = root ]; then
    if sudo test -e "$f"; then sudo install -d -m 700 "$(dirname "$b")" && sudo cp -a "$f" "$b" || die "cannot back up $f"; man_add root file "$f" "$b"
    else man_add root file "$f" -; fi
  else
    if [ -e "$f" ]; then mkdir -p "$(dirname "$b")" && cp -a "$f" "$b" || die "cannot back up $f"; man_add user file "$f" "$b"
    else man_add user file "$f" -; fi
  fi
}

# put: write NEW (a file) to path DEST with MODE, owned by root or the user; unchanged files are left alone.
sp() { [ "$1" = root ] && p "$2" || printf '%s' "$2"; } # where a scope's path is read (user paths are never under the stand-in)
put() { # scope dest mode new
  local s=$1 f=$2 m=$3 n=$4 cur=$TMPD/cur
  if rd "$(sp "$s" "$f")" > "$cur" 2> /dev/null; then
    if cmp -s "$cur" "$n"; then say "ok    $f"; return 0; fi
    would "change $f (mode $m), the old one kept for --undo:"
    diff -u --label "$f (now)" --label "$f (new)" "$cur" "$n" | sed 's/^/          /'
  elif rexists "$(sp "$s" "$f")"; then
    would "change $f (mode $m; root-only now, not compared in the dry run):"; sed 's/^/          + /' "$n"
  else
    would "create $f (mode $m):"; sed 's/^/          + /' "$n"
  fi
  [ "$DRY" = 1 ] && return 0
  keep_original "$s" "$f"
  if [ "$s" = root ]; then sudo install -D -m "$m" -o root -g root "$n" "$f" || die "cannot write $f"
  else install -D -m "$m" "$n" "$f" || die "cannot write $f"; fi
}
drop() { # scope path: remove a file, its original kept for --undo
  local s=$1 f=$2
  rexists "$(sp "$s" "$f")" || return 0
  would "remove $f (kept for --undo)"
  [ "$DRY" = 1 ] && return 0
  keep_original "$s" "$f"
  if [ "$s" = root ]; then sudo rm -f "$f"; else rm -f "$f"; fi
}
gen() { cat > "$TMPD/$1"; echo "$TMPD/$1"; } # gen NAME < content: a generated file's path

# =====================================================================================================================
# --undo
# =====================================================================================================================
do_undo() {
  local s m line kind key data n=0 rel=0
  head1 "undo$([ "$DRY" = 1 ] && echo ' (dry run: nothing is changed)')"
  for s in user root; do
    m=$(man_of "$s")
    if [ "$s" = root ]; then
      if [ "$DRY" = 1 ]; then line=$(sudo -n cat "$(p "$m")" 2> /dev/null || cat "$(p "$m")" 2> /dev/null); else line=$(sudo cat "$m" 2> /dev/null); fi
    else line=$(cat "$m" 2> /dev/null); fi
    [ -n "$line" ] || { say "no $s manifest ($m): nothing of the $s's to undo"; continue; }
    while IFS=$'\t' read -r kind key data; do
      [ -n "$kind" ] || continue
      n=$((n + 1))
      case "$kind" in
        file)
          if [ "$data" = - ]; then
            if [ "$s" = root ]; then as_root rm -f "$key"
            elif [ -e "$key" ]; then # a user file it created may hold the user's edits since: moved, never deleted
              as_user mkdir -p "$STATE/undone-$TS$(dirname "$key")"; as_user mv -f "$key" "$STATE/undone-$TS$key"
            fi
          elif [ "$s" = root ]; then as_root cp -a "$data" "$key"
          else as_user cp -a "$data" "$key"; fi
          case "$key" in /etc/systemd/* | /etc/udev/* | /etc/sysctl.d/*) rel=1 ;; esac ;;
        act)
          if [ "$s" = root ]; then as_root bash -c "$data"; else as_user bash -c "$data"; fi ;;
      esac
    done < <(printf '%s\n' "$line" | tac)
    if [ "$s" = root ]; then as_root mv -f "$m" "$m.undone-$TS"; else as_user mv -f "$m" "$m.undone-$TS"; fi
  done
  if [ "$rel" = 1 ]; then as_root systemctl daemon-reload; as_root udevadm control --reload; fi
  say "undo: $n step(s). Left in place (delete by hand if wanted): $BC5_SRC, $KYTY_SRC, $T, $WORK (builds, logs,"
  say "the module build under $WORK/driver), $DATA (your games and saves: never touched), and the backups in $STATE and $RSTATE."
  say "A reboot puts the kernel arguments and the stock amdgpu back in effect."
}

# =====================================================================================================================
# 0. preflight: where we are
# =====================================================================================================================
preflight() {
  local id idl vid gpu="" d thr
  head1 "0. preflight$([ "$DRY" = 1 ] && echo ' (dry run: nothing is changed)')"
  say "bc5-setup $TS, user $U, kernel $KV, log $LOG"
  [ "$(id -u)" != 0 ] || die "run it as your own user, not as root (it asks sudo for the system steps)"
  if [ -z "$R" ] && { [ -e /run/.containerenv ] || [ -e /.dockerenv ]; }; then die "run it on the host, not inside a container"; fi
  # distro
  [ -r "$(p /etc/os-release)" ] || die "no /etc/os-release: unknown system"
  id=$(sed -n 's/^ID=//p' "$(p /etc/os-release)" | tr -d '"')
  idl=$(sed -n 's/^ID_LIKE=//p' "$(p /etc/os-release)" | tr -d '"')
  vid=$(sed -n 's/^VERSION_ID=//p' "$(p /etc/os-release)" | tr -d '"')
  say "system: $(sed -n 's/^PRETTY_NAME=//p' "$(p /etc/os-release)" | tr -d '"')"
  case "$id $idl" in
    bazzite* | *fedora*) ;;
    *) die "unsupported system ($id): BC5 is set up on Bazzite (Fedora atomic with KDE). Other systems: see the README, section Build, and do the steps by hand" ;;
  esac
  [ "$id" = bazzite ] || say "note: not Bazzite but Fedora-like ($id $vid); the steps assume Bazzite's image (gcc, kernel-devel, gamescope)"
  command -v rpm-ostree > /dev/null || [ -n "$R" ] || die "no rpm-ostree: this script supports the Fedora atomic images (Bazzite) only"
  case "$KV" in
    *-ogc[0-9]*.fc*) say "kernel: $KV (an OpenGamingCollective kernel: the ten-ring module is built from its tag)" ;;
    *) die "kernel $KV is not an OpenGamingCollective kernel (*-ogc*.fc*): the ten-ring module cannot be built for it. Bazzite ships that kernel" ;;
  esac
  # board
  for d in "$(p /sys/class/drm)"/card*/device; do
    [ -r "$d/vendor" ] || continue
    [ "$(cat "$d/vendor")" = 0x1002 ] && [ "$(cat "$d/device")" = 0x13fe ] && gpu=$d
  done
  [ -n "$gpu" ] || die "no AMD BC-250 GPU (PCI 1002:13fe): BC5 runs on that board only"
  say "GPU: AMD BC-250 (1002:13fe)"
  thr=$( (ls -d "$(p /sys/devices/system/cpu)"/cpu[0-9]* 2> /dev/null || true) | wc -l)
  [ "$thr" -ge 16 ] || bad "$thr CPU threads: the BC-250 needs the community CPU unlock (8 cores, 16 threads); bc5-pin refuses to enable below 16"
  systemctl is-enabled plasmalogin.service > /dev/null 2>&1 || say "note: plasmalogin.service is not enabled: the session component will be skipped"
  if [ "$DRY" = 0 ]; then
    say "sudo is needed for the system steps; it may ask for your password now"
    sudo -v || die "sudo did not work"
  fi
}

# =====================================================================================================================
# 1. kernel arguments
# =====================================================================================================================
karg() { tr ' ' '\n' < "$(p /proc/cmdline)" | sed -n "s/^$1=//p" | tail -n1; }
staged() { [ -z "$R" ] && rpm-ostree status --pending-exit-77 > /dev/null 2>&1; [ $? = 77 ]; }
c_kargs() {
  local add=() k v want
  head1 "1. kernel arguments"
  local ks=("ttm.pages_limit=$PAGES_LIMIT" "udmabuf.size_limit_mb=$UDMABUF_MB")
  # the recovery nets' pstore argument goes in the same deployment: bc5-pin is enabled only with none staged after it
  want recovery && [ -d "$(p /sys/firmware/efi)" ] && ks+=("efi_pstore.pstore_disable=0")
  for k in "${ks[@]}"; do
    want=${k#*=}; v=$(karg "${k%%=*}")
    if [ "$v" = "$want" ]; then say "ok    $k"
    elif [ -n "$v" ]; then say "note: ${k%%=*}=$v is on the command line (BC5 uses $want); left as it is"
    else add+=("$k"); fi
  done
  [ "${#add[@]}" -gt 0 ] || return 0
  as_root rpm-ostree kargs "${add[@]/#/--append-if-missing=}" || die "rpm-ostree kargs failed"
  for k in "${add[@]}"; do act_done root "karg:$k" || act_add root "karg:$k" "rpm-ostree kargs --delete-if-present=$k"; done
  NEED_REBOOT=1 REBOOT_WHY="$REBOOT_WHY kernel-arguments"
}

# =====================================================================================================================
# 2. host tools the image must carry (nothing is layered)
# =====================================================================================================================
c_deps() {
  local miss=() t kgcc hgcc kd
  head1 "2. host tools"
  for t in git curl rpm2cpio cpio tar xz zstd gcc make perl modinfo flock gamescope diff udevadm; do
    command -v "$t" > /dev/null || miss+=("$t")
  done
  kgcc=$(grep -o 'gcc[^,]*' "$(p /proc/version)" 2> /dev/null | grep -o '[0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*' | head -1 | cut -d. -f1)
  if command -v gcc > /dev/null; then
    hgcc=$(gcc -dumpfullversion 2> /dev/null | cut -d. -f1)
    if [ -n "$kgcc" ] && [ "$kgcc" = "$hgcc" ]; then say "ok    gcc $hgcc (the kernel's major version)"
    else bad "gcc major ${hgcc:-?} here, ${kgcc:-?} in the kernel: the module build refuses (the image's own gcc must match)"; fi
  fi
  kd=$(p "/usr/src/kernels/$KV")
  if [ -f "$kd/Module.symvers" ] && [ -f "$kd/.config" ]; then say "ok    kernel-devel /usr/src/kernels/$KV"
  else bad "no kernel-devel tree at /usr/src/kernels/$KV (Bazzite's image carries it; after an image update, reboot into the new kernel first)"; fi
  if [ "${#miss[@]}" -gt 0 ]; then
    bad "missing on the host: ${miss[*]}"
    say "  Bazzite's image carries all of them. BC5 layers nothing into the image (ADR 0015); on another Fedora atomic image add"
    say "  them yourself (rpm-ostree install ...) and run this script again."
  else say "ok    git curl rpm2cpio cpio tar xz zstd gcc make perl modinfo flock gamescope diff udevadm"; fi
  [ "$PROBLEMS" = 0 ] || [ "$DRY" = 1 ] || die "the host lacks what the build needs (PROBLEM lines above)"
}

# =====================================================================================================================
# 3. the private toolchain, 4. the builds
# =====================================================================================================================
c_toolchain() {
  head1 "3. the private build toolchain ($T)"
  if [ "$DRY" = 1 ]; then
    [ -r "$T/env.sh" ] && say "exists: $T (a re-run refreshes the sysroot when an installed library changed)" || say "not there yet"
    say "what bc5-toolchain.sh would fetch (its own read-only check):"
    BC5_TOOLCHAIN=$T bash "$REPO/tools/scripts/bc5-toolchain.sh" check 2>&1 | sed 's/^/          /' || say "  (its check did not run here)"
  fi
  as_user env BC5_TOOLCHAIN="$T" bash "$REPO/tools/scripts/bc5-toolchain.sh" || die "bc5-toolchain.sh failed (its lines above)"
}
BUILT=$STATE/built-by-bc5-setup
c_build() {
  local b ours=0 bins
  head1 "4. the emulator builds (normal + lean) and bc5-mount"
  [ -f "$BUILT" ] && ours=1
  for b in "$WORK/kytyplus-build/src/kyty_emulator" "$WORK/kytyplus-build-lean/src/kyty_emulator"; do
    if [ -e "$b" ] && [ "$ours" = 0 ] && [ "$REBUILD" = 0 ]; then
      say "REFUSED: $b exists and was not built by this script (a dev box's shared build?); left as it is."
      say "  --rebuild replaces it (bc5-build.sh keeps the old one as kyty_emulator.prev); --skip build silences this."
      return 0
    fi
  done
  say "source: $REPO (bc5-build.sh fast-forwards it from origin main), KytyPlus $KYTY_SRC at its pinned commit + backend/kytyplus-patches"
  say "about an hour on the first run; its log: $WORK/bc5-build.log"
  as_user env BC5_SRC="$REPO" KYTY_SRC="$KYTY_SRC" WORK="$WORK" BC5_TOOLCHAIN="$T" BC5_BUILD_MOUNT=1 BC5_BUILD_LEAN=1 \
    BC5_BUILD_NORMAL=1 bash "$REPO/tools/scripts/bc5-build.sh" || die "bc5-build.sh failed (log $WORK/bc5-build.log)"
  bins="$WORK/kytyplus-build/src/kyty_emulator $WORK/kytyplus-build-lean/src/kyty_emulator $WORK/bc5-tools-ubuntu/release/bc5-mount"
  # shellcheck disable=SC2086
  as_user bash "$REPO/tools/scripts/host-deps-check.sh" $bins || die "a build needs something the host does not give (host-deps-check.sh)"
  [ "$DRY" = 1 ] || date '+%F %T' > "$BUILT"
}

# =====================================================================================================================
# 5. the ten-ring amdgpu module
# =====================================================================================================================
c_driver() {
  local DRV=$REPO/tools/scripts/bc5-driver/bc5-driver.sh W=$WORK/driver/$KV par=$(p /sys/module/amdgpu/parameters)
  local built=0 inst=0 enab=0 loaded=0 pinb=0 ipin
  head1 "5. the ten-ring amdgpu module (compute_pin=1 num_kcq=11 bc5_vm_nohole=3)"
  # automatic image updates bring a new kernel, for which the module must be rebuilt (README, The ten-ring kernel module)
  local ut; ut=$(systemctl is-enabled uupd.timer 2> /dev/null); ut=${ut:-absent}
  if [ "$ut" = enabled ]; then
    say "uupd.timer installs image updates by itself; each brings a new kernel and the module falls back to stock until rebuilt."
    as_root systemctl disable --now uupd.timer
    act_done root uupd || act_add root uupd "systemctl enable --now uupd.timer"
  else say "ok    uupd.timer is $ut (update the image by hand, then run this script again)"; fi
  grep -qw 'bc5.pin=1' "$(p /proc/cmdline)" && pinb=1
  [ "$(cat "$par/compute_pin" 2> /dev/null)" = 1 ] && [ "$(cat "$par/num_kcq" 2> /dev/null)" = 11 ] && loaded=1
  if [ -s "$W/PIN" ] && [ -f "$W/amdgpu-pin.ko" ] && [ "$(md5sum < "$W/amdgpu-pin.ko" | cut -c1-32)" = "$(cat "$W/PIN")" ]; then built=1; fi
  ipin=$(rd "$(p /var/lib/bc5-pin/PIN)" 2> /dev/null)
  [ "$built" = 1 ] && [ -n "$ipin" ] && [ "$ipin" = "$(cat "$W/PIN")" ] && inst=1
  rexists "$(p /var/lib/bc5-pin/enabled)" && enab=1
  say "state: loaded ten-ring module $([ $loaded = 1 ] && echo yes || echo no), this boot pinned $([ $pinb = 1 ] && echo yes || echo no), built for $KV $([ $built = 1 ] && echo yes || echo no), installed $([ $inst = 1 ] && echo yes || echo 'no/unknown'), pinned mode $([ $enab = 1 ] && echo on || echo 'off/unknown')"
  if [ "$DRY" = 1 ]; then
    say "bc5-driver.sh check (read-only):"
    BC5_DRIVER_DRY=1 BC5_DRIVER_KV=$KV BC5_DRIVER_ROOT=$R bash "$DRV" check "$W" 2>&1 | sed 's/^/          /'
  fi
  if [ "$loaded" = 1 ] && [ "$enab" = 1 ] && { [ "$inst" = 1 ] || [ "$built" = 0 ]; }; then
    say "ok    the ten-ring module is loaded and pinned for this kernel"; return 0
  fi
  if [ "$built" = 0 ]; then
    rexists "$W/PIN" && { as_user mv "$W" "$W.stale-$TS" || die "cannot move the stale build $W aside"; }
    as_user bash "$DRV" build "$W" || die "bc5-driver.sh build failed (log in $W)"
  else say "ok    built: $W (PIN $(cat "$W/PIN"))"; fi
  if [ "$inst" = 0 ]; then
    as_root bash "$DRV" install "$W" || die "bc5-driver.sh install failed (log in $W)"
    act_done root bc5-pin || act_add root bc5-pin "bash /var/lib/bc5-pin/bc5-pin uninstall"
    enab=0
  fi
  if [ "$enab" = 1 ]; then say "ok    pinned mode is on"
  elif [ "$pinb" = 1 ]; then
    say "this boot is still the old pinned entry: enable runs from a stock boot. Reboot, then run this script again."
    NEED_REBOOT=1 REBOOT_WHY="$REBOOT_WHY driver(stock-boot-first)"; return 0
  elif [ "$NEED_REBOOT" = 1 ] || staged; then
    say "a new deployment is staged (kernel arguments): bc5-pin enables only without one. Reboot, then run this script again."
    return 0
  else
    as_root bash "$DRV" enable || die "bc5-driver.sh enable refused (its lines above say why)"
  fi
  [ "$loaded" = 1 ] || { NEED_REBOOT=1 REBOOT_WHY="$REBOOT_WHY driver"; }
}

# =====================================================================================================================
# 6. system settings
# =====================================================================================================================
c_system() {
  local f n v rt ok
  head1 "6. system settings"
  # udmabuf: loaded at every boot, and the seat's user may open it (ADR 0006)
  if grep -qsx udmabuf "$(p /etc/modules-load.d)"/*.conf "$(p /usr/lib/modules-load.d)"/*.conf; then say "ok    udmabuf is loaded at boot"
  else
    put root /etc/modules-load.d/bc5-udmabuf.conf 644 "$(printf '%s\n' "# BC5 (ADR 0006): the game's memory is imported into the GPU as dma-bufs" udmabuf | gen udm)"
    [ -e "$(p /dev/udmabuf)" ] || as_root modprobe udmabuf
  fi
  if grep -qs 'udmabuf.*uaccess' "$(p /usr/lib/udev/rules.d)"/*.rules "$(p /etc/udev/rules.d)"/*.rules; then say "ok    /dev/udmabuf goes to the seat's user (uaccess)"
  else
    n=$(printf '%s\n' "# BC5 (ADR 0006): the logged-in seat user may open /dev/udmabuf" 'SUBSYSTEM=="misc", KERNEL=="udmabuf", TAG+="uaccess"' | gen udev)
    put root /etc/udev/rules.d/70-bc5-udmabuf.rules 644 "$n"
    as_root udevadm control --reload
    as_root udevadm trigger --name-match=udmabuf
  fi
  # memlock: games that lock memory get an error under the default 8 MiB
  v=$(ulimit -l 2> /dev/null || echo 0)
  if [ "$v" = unlimited ] || { [ "$v" -eq "$v" ] 2> /dev/null && [ "$v" -ge 2097152 ]; }; then say "ok    memlock limit $v"
  else
    put root /etc/security/limits.d/90-bc5-memlock.conf 644 "$(printf '%s\n' "# BC5: the locked-memory limit for $U (2 GiB; takes effect at the next login)" "$U soft memlock 2147484" "$U hard memlock 2147484" | gen mem)"
  fi
  # rtkit: real-time priority for the title's job workers (exp 0429's R, F856) needs the raised per-user limits
  if grep -qs -- '--threads-per-user-max=64' "$(p /etc/systemd/system/rtkit-daemon.service.d)"/*.conf; then say "ok    rtkit's per-user limits raised"
  else
    rt=$(systemctl show -p ExecStart --value rtkit-daemon.service 2> /dev/null | sed -n 's/.*path=\([^ ;]*\).*/\1/p')
    rt=${rt:-/usr/libexec/rtkit-daemon}
    n=$(printf '%s\n' "# BC5 (exp 0429, F856): rtkit's per-user limits raised for the game's real-time job workers" "[Service]" "ExecStart=" \
      "ExecStart=$rt --threads-per-user-max=64 --actions-per-burst-max=100" | gen rtkit)
    put root /etc/systemd/system/rtkit-daemon.service.d/bc5-limits.conf 644 "$n"
    as_root systemctl daemon-reload
    as_root systemctl try-restart rtkit-daemon.service
  fi
  # swap on the NVMe (pri 150, before zram's 100): pinned GPU memory cannot be swapped, everything else can (F921)
  ok=0
  grep -qs "^$SWAPFILE[[:space:]]" "$(p /etc/fstab)" && ok=1
  if [ "$ok" = 1 ]; then say "ok    $SWAPFILE in /etc/fstab"
  else
    if ! rexists "$(p "$SWAPFILE")"; then
      if [ -z "$R" ] && [ "$(stat -f -c %T /var 2> /dev/null)" = btrfs ]; then
        rexists "$(p /var/swap)" || as_root btrfs subvolume create /var/swap
        as_root btrfs filesystem mkswapfile --size "$SWAP_SIZE" "$SWAPFILE"
      else
        as_root install -d -m 700 /var/swap
        as_root bash -c "fallocate -l $SWAP_SIZE $SWAPFILE && chmod 600 $SWAPFILE && mkswap $SWAPFILE"
      fi
      command -v restorecon > /dev/null && as_root restorecon -R /var/swap
      act_done root swapfile || act_add root swapfile "swapoff $SWAPFILE 2>/dev/null; rm -f $SWAPFILE; btrfs subvolume delete /var/swap 2>/dev/null || rmdir /var/swap 2>/dev/null; true"
    fi
    f=$TMPD/fstab; rd "$(p /etc/fstab)" > "$f" || : > "$f"
    printf '%s\n' "$SWAPFILE none swap defaults,pri=$SWAP_PRI,nofail 0 0" >> "$f"
    put root /etc/fstab 644 "$f"
  fi
  if [ -z "$R" ] && ! swapon --show=NAME --noheadings 2> /dev/null | grep -qx "$SWAPFILE"; then as_root swapon "$SWAPFILE"; fi
}

# =====================================================================================================================
# 7. the play session without the desktop (exp 0448 play448; files in tools/scripts/play448)
# =====================================================================================================================
c_session() {
  local K=$REPO/tools/scripts/play448 C=/etc/plasmalogin.conf.d/90-bc5-autologin.conf pid x
  head1 "7. autologin and the play session (gamescope, no desktop)"
  if ! systemctl is-enabled plasmalogin.service > /dev/null 2>&1; then
    say "SKIPPED: plasma-login-manager (plasmalogin.service) is not the display manager here; the shortcuts start the game in the desktop"
    return 0
  fi
  [ -f "$(p /usr/share/wayland-sessions/plasma.desktop)" ] || { say "SKIPPED: no Plasma Wayland session file"; return 0; }
  # the login manager looks for sessions under each XDG_DATA_DIRS dir of its own process (DESIGN.md, preflight.sh)
  pid=$(systemctl show -p MainPID --value plasmalogin.service 2> /dev/null)
  x=
  if [ -n "$pid" ] && [ "$pid" != 0 ]; then
    x=$( { cat "$(p "/proc/$pid/environ")" 2> /dev/null || sudo -n cat "/proc/$pid/environ" 2> /dev/null || { [ "$DRY" = 0 ] && sudo cat "/proc/$pid/environ"; }; } | tr '\0' '\n' | sed -n 's/^XDG_DATA_DIRS=//p')
    [ -n "$x" ] || x=/usr/local/share:/usr/share
    case ":$x:" in
      *:/usr/local/share:* | *:/usr/local/share/:*) say "ok    plasmalogin reads sessions from /usr/local/share" ;;
      *) say "SKIPPED: plasmalogin's XDG_DATA_DIRS=$x lacks /usr/local/share: the play session would not be found"; return 0 ;;
    esac
  else say "note: plasmalogin has no running process to read (dry run or no display): its session path is assumed"; fi
  # autologin (tools/scripts/autologin-setup): the box is ready for the shortcuts after a power cut
  if rd "$(p "$C")" 2> /dev/null | grep -qx "User=$U"; then say "ok    $C logs $U in"
  else
    put root "$C" 644 "$(printf '%s\n' "# BC5 (bc5-setup.sh): log $U into Plasma (Wayland) at boot; bc5-session-select switches Session=. Undo: bc5-setup.sh --undo" \
      "[Autologin]" "User=$U" "Session=plasma" | gen al)"
  fi
  drop root /etc/plasmalogin.conf.d/99-plasma-setup.conf # the first-boot user's autologin, which fails at every boot
  # play448's files, as its install.sh writes them
  put root /usr/local/bin/bc5-session-select 755 "$K/bc5-session-select"
  put root /usr/local/bin/bc5-play-session 755 "$K/bc5-play-session"
  put root /usr/local/share/wayland-sessions/bc5play.desktop 644 "$K/bc5play.desktop"
  local S; S=$(printf '%s\n' "# BC5 exp 0448 (tag play448): the play session's switch, two exact commands" \
    "$U ALL=(root) NOPASSWD: /usr/local/bin/bc5-session-select plasma, /usr/local/bin/bc5-session-select bc5play" | gen sudoers)
  if [ "$DRY" = 0 ] && ! sudo visudo -cf "$S" > /dev/null; then die "the sudoers line does not check (visudo)"; fi
  put root /etc/sudoers.d/bc5-session-select 440 "$S"
  put root /etc/plasmalogin.conf.d/91-bc5-play.conf 644 "$(printf '%s\n' "# BC5 exp 0448 (tag play448): log in again after a logout (no greeter). The session file lives in" \
    "# /usr/local/share/wayland-sessions, which the login manager reads by default (its strings; preflight.sh)." "[Autologin]" "Relogin=true" | gen relogin)"
  put root /etc/systemd/system/bc5-play-fallback.service 644 "$(printf '%s\n' "# BC5 exp 0448 (tag play448): every boot logs in to Plasma, whatever autologin session a play left" \
    "[Unit]" "Description=BC5 play448: autologin session back to plasma before the login manager" "Before=plasmalogin.service" "" \
    "[Service]" "Type=oneshot" "ExecStart=/usr/local/bin/bc5-session-select plasma" "" "[Install]" "WantedBy=multi-user.target" | gen fallback)"
  if systemctl is-enabled bc5-play-fallback.service > /dev/null 2>&1; then say "ok    bc5-play-fallback.service enabled"
  else
    as_root systemctl daemon-reload
    as_root systemctl enable bc5-play-fallback.service
    act_done root fallback-unit || act_add root fallback-unit "systemctl disable bc5-play-fallback.service"
  fi
  SESSION_OK=1
}

# =====================================================================================================================
# 8. launchers and settings in ~/bc5-work, the data folders
# =====================================================================================================================
c_launchers() {
  local f n L=$REPO/tools/scripts/launchers
  head1 "8. launchers and settings ($WORK)"
  for f in "$WORK" "$WORK/menu" "$DATA" "$DATA/games" "$DATA/mnt" "$DATA/cache" "$DATA/captures/faults"; do
    [ -d "$f" ] || as_user mkdir -p "$f"
  done
  [ "$(stat -c %a "$DATA" 2> /dev/null)" = 700 ] || as_user chmod 700 "$DATA"
  for f in play-any.sh play-title.sh lean-session.sh pad-volume.sh; do put user "$WORK/$f" 755 "$L/$f"; done
  put user "$WORK/play-switch.sh" 755 "$REPO/tools/scripts/play448/play-switch.sh"
  # bc5-run.env and input.cfg are the user's own settings: written only when missing
  n=$(sed "s#@HOME@#$HOME#g" "$L/bc5-run.env.in" | gen runenv)
  if [ ! -e "$WORK/bc5-run.env" ]; then put user "$WORK/bc5-run.env" 644 "$n"
  elif cmp -s "$n" "$WORK/bc5-run.env"; then say "ok    $WORK/bc5-run.env"
  else say "kept  $WORK/bc5-run.env (yours; it differs from the template, which goes beside it as bc5-run.env.new)"; put user "$WORK/bc5-run.env.new" 644 "$n"; fi
  if [ -e "$WORK/input.cfg" ]; then say "ok    $WORK/input.cfg (yours, left as it is)"
  else
    put user "$WORK/input.cfg" 644 "$(printf '%s\n' "# BC5 input configuration, written by the settings overlay (F2). Hand edits are fine;" \
      "# the grammar and the names are in backend/kytyplus-patches/input.example.cfg." | gen input)"
  fi
}

# =====================================================================================================================
# 9. exactly two desktop shortcuts
# =====================================================================================================================
c_shortcuts() {
  local desk mode name ex f n other
  head1 "9. desktop shortcuts (exactly two: normal and lean)"
  desk=$(xdg-user-dir DESKTOP 2> /dev/null || true)
  [ -n "$desk" ] && [ "$desk" != "$HOME" ] || desk=$HOME/Desktop
  for mode in normal lean; do
    if [ "$mode" = lean ]; then name="BC5 emulator (lean)"; else name="BC5 emulator"; fi
    f="$desk/$name.desktop"
    if [ "$SESSION_OK" = 1 ] || rexists "$(p /usr/local/bin/bc5-session-select)"; then ex="/usr/bin/bash $WORK/play-switch.sh $mode"
    else ex="/usr/bin/env BC5_LEAN=$([ $mode = lean ] && echo 1 || echo 0) $WORK/play-any.sh"; fi
    if [ -f "$f" ] && grep -qxF "Exec=$ex" "$f"; then say "ok    $f"; continue; fi
    n=$(printf '%s\n' "[Desktop Entry]" "Type=Application" "Version=1.0" "Name=$name" \
      "Comment=BC5: the $([ $mode = lean ] && echo 'lean emulator (no measurements)' || echo 'emulator with its measurements and logs'), with its menu (File > Open game / Install game)" \
      "Exec=$ex" "Icon=applications-games" "Terminal=false" "Categories=Game;" "StartupNotify=false" | gen "sc-$mode")
    put user "$f" 755 "$n"
  done
  other=$(grep -lE '^Exec=.*bc5-work/' "$desk"/*.desktop 2> /dev/null | grep -vxF -e "$desk/BC5 emulator.desktop" -e "$desk/BC5 emulator (lean).desktop" || true)
  [ -z "$other" ] || say "note: other BC5 shortcuts on the desktop (left alone; the agreed set is two): $(echo "$other" | tr '\n' ' ')"
}

# =====================================================================================================================
# 10. recovery nets (only with --with-recovery): the box's tools/scripts/{watchdog,gpu-watch,pstore}-setup as files here
# =====================================================================================================================
c_recovery() {
  head1 "10. recovery nets (watchdog, bc5-gpu-watch, efi-pstore)"
  if [ -e "$(p /dev/watchdog0)" ]; then
    put root /etc/systemd/system.conf.d/90-bc5-watchdog.conf 644 "$(printf '%s\n' "# BC5: feed the hardware watchdog; a hung kernel resets the box (tools/scripts/watchdog-setup)" \
      "[Manager]" "RuntimeWatchdogSec=30s" "RebootWatchdogSec=2min" | gen wd)"
  else say "SKIPPED the watchdog: no /dev/watchdog0 (sp5100_tco not loaded)"; fi
  put root /etc/sysctl.d/90-bc5-panic.conf 644 "$(printf '%s\n' "# BC5: reboot 10 s after a panic; panic on an oops and on soft/hard lockups (tools/scripts/watchdog-setup)" \
    "kernel.panic = 10" "kernel.panic_on_oops = 1" "kernel.softlockup_panic = 1" "kernel.hardlockup_panic = 1" | gen panic)"
  as_root sysctl --load=/etc/sysctl.d/90-bc5-panic.conf
  put root /usr/local/sbin/bc5-gpu-watch.sh 755 "$REPO/tools/scripts/gpu-watch-setup/bc5-gpu-watch.sh"
  put root /etc/systemd/system/bc5-gpu-watch.service 644 "$(printf '%s\n' "# BC5: reboot the box when an amdgpu reset does not finish (tools/scripts/gpu-watch-setup)" \
    "[Unit]" "Description=BC5: reboot when an amdgpu reset does not finish" "After=systemd-modules-load.service" "" \
    "[Service]" "ExecStart=/usr/local/sbin/bc5-gpu-watch.sh" "Restart=always" "RestartSec=5" "" "[Install]" "WantedBy=multi-user.target" | gen gw)"
  put root /etc/systemd/system/bc5-pstore-copy.service 644 "$(printf '%s\n' "# BC5: copy the kernel's panic records to $DATA/captures/pstore (tools/scripts/pstore-setup)" \
    "[Unit]" "Description=BC5: copy pstore panic records to $DATA/captures/pstore" "After=systemd-pstore.service" "ConditionDirectoryNotEmpty=/var/lib/systemd/pstore" "" \
    "[Service]" "Type=oneshot" "ExecStart=/bin/sh -c 'd=$DATA/captures/pstore; mkdir -p \"\$\$d\"; cp -rn /var/lib/systemd/pstore/. \"\$\$d/\"; chown -R $U: \"\$\$d\"; chmod -R go-rwx \"\$\$d\"'" \
    "" "[Install]" "WantedBy=multi-user.target" | gen ps)"
  as_root systemctl daemon-reload
  if ! systemctl is-enabled bc5-gpu-watch.service > /dev/null 2>&1; then
    as_root systemctl enable --now bc5-gpu-watch.service
    act_done root gpu-watch || act_add root gpu-watch "systemctl disable --now bc5-gpu-watch.service"
  else say "ok    bc5-gpu-watch.service enabled"; fi
  if ! systemctl is-enabled bc5-pstore-copy.service > /dev/null 2>&1; then
    as_root systemctl enable bc5-pstore-copy.service
    act_done root pstore-copy || act_add root pstore-copy "systemctl disable bc5-pstore-copy.service"
  else say "ok    bc5-pstore-copy.service enabled"; fi
  [ -d "$(p /sys/firmware/efi)" ] || say "note: not booted with UEFI: efi-pstore cannot keep a panic's log"
  # its kernel argument efi_pstore.pstore_disable=0 is added with the others in step 1
  as_root systemctl daemon-reexec
}

# =====================================================================================================================
# main
# =====================================================================================================================
# Outside a clone: clone BC5 (in a dry run, a temporary shallow clone to read the plan from) and run the copy from there.
REPO=
if [ -f "$HERE/../../backend/kernel-patches/series" ] && [ -f "$HERE/../../tools/scripts/bc5-build.sh" ]; then # a checkout (git or not)
  REPO=$(cd "$HERE/../.." && pwd)
elif [ -n "${BC5_SETUP_CHILD:-}" ]; then
  REPO=$(cd "$HERE/../.." && pwd)
else
  if [ -f "$BC5_SRC/tools/scripts/bc5-setup.sh" ]; then
    say "running the copy in the clone $BC5_SRC"; exec env BC5_SETUP_CHILD=1 bash "$BC5_SRC/tools/scripts/bc5-setup.sh" "${ARGS[@]}"
  elif [ "$DRY" = 1 ]; then
    would "clone $BC5_REPO into $BC5_SRC (reading the plan from a temporary shallow clone now)"
    git clone -q --depth 1 "$BC5_REPO" "$TMPD/bc5" || die "cannot clone $BC5_REPO"
    exec env BC5_SETUP_CHILD=1 bash "$TMPD/bc5/tools/scripts/bc5-setup.sh" "${ARGS[@]}"
  else
    say "cloning $BC5_REPO into $BC5_SRC"
    mkdir -p "$(dirname "$BC5_SRC")" && git clone "$BC5_REPO" "$BC5_SRC" || die "cannot clone $BC5_REPO"
    exec env BC5_SETUP_CHILD=1 bash "$BC5_SRC/tools/scripts/bc5-setup.sh" "${ARGS[@]}"
  fi
fi

if [ "$UNDO" = 1 ]; then do_undo; say "log: $LOG"; exit 0; fi
preflight
want kargs && c_kargs
want deps && c_deps
want toolchain && c_toolchain
want build && c_build
want driver && c_driver
want system && c_system
want session && c_session
want launchers && c_launchers
want shortcuts && c_shortcuts
want recovery && c_recovery

head1 "done$([ "$DRY" = 1 ] && echo ' (dry run)')"
if [ "$DRY" = 1 ]; then say "$CHANGES change(s) would be made, $PROBLEMS problem(s). Nothing was changed."
else say "$CHANGES change(s) made, $PROBLEMS problem(s). Undo: bash $REPO/tools/scripts/bc5-setup.sh --undo"; fi
say "not done by this script (yours): your games (.ffpfsc or .pkg dumped on your own PS5) and saves; File > Open game or"
say "File > Install game in the emulator puts them under $DATA. BC5 fetches no game, save, firmware or key."
if [ "$NEED_REBOOT" = 1 ]; then
  say "a reboot is needed for:$REBOOT_WHY. After it, run this script again: it finishes what waited for the reboot."
  if [ "$DRY" = 0 ] && [ "$NOREBOOT" = 0 ] && YES=0 ask "Reboot now?"; then sudo systemctl reboot
  else say "reboot later yourself: sudo systemctl reboot"; fi
fi
say "log: $LOG"
