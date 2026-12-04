#!/usr/bin/env bash
# BC5: build and install the ten-ring amdgpu module (10 pinned compute rings, exp 0443) for the kernel this BC-250 runs.
# Use it after a system image update (each brings a new kernel, and the old module no longer loads) or on a new machine.
#
#   bash bc5-driver.sh check              read-only report: kernel, toolchain, kernel-devel, patch md5s, built and
#                                         installed modules, bc5-pin's state, uupd.timer. No root; writes nothing.
#   bash bc5-driver.sh build [WORKDIR]    as the user: build-pin.sh with backend/kernel-patches/series, then trim the
#                                         build tree, write SOURCE and MANIFEST. Loads nothing. Default WORKDIR:
#                                         ~/bc5-work/driver/<uname -r>
#   sudo bash bc5-driver.sh install [WORKDIR]   bc5-pin disable (if on), bc5-pin install WORKDIR; pinned mode stays off
#   sudo bash bc5-driver.sh enable        bc5-pin enable, from a STOCK boot; the next boot is pinned
#   bash bc5-driver.sh setup              a new machine: check, ask about uupd.timer, build, install, enable (sudo for
#                                         the root steps); stops at the first failure
#
# The work is done by scripts that already exist; this one only calls them in order:
#   tools/scripts/bc5-driver/kit/build-pin.sh   the build and its checks against the stock module
#     (exit 1 refused before building, 2 a build failed, 3 a check failed); it copies pin-once.sh and
#     pin-once-boot.sh (pin-once v3.4) beside the module, where bc5-pin install expects them
#   tools/scripts/bc5-driver/kit/trim0443.sh    removes the source clone and the two build trees
#   tools/scripts/bc5-driver/bc5-pin/bc5-pin              the loader on every boot, with its fall-back to stock
# Every step but check logs to WORKDIR/bc5-driver-<step>-<time>.log and ends with one verdict line "== bc5-driver ...".
#
# BC5_DRIVER_DRY=1 prints the commands that change anything (build-pin, trim, bc5-pin install/disable/enable,
# systemctl, sudo) instead of running them. Only with it: BC5_DRIVER_KV (a kernel name instead of uname -r) and
# BC5_DRIVER_ROOT (a stand-in root for /proc, /usr/src/kernels, /var/lib/bc5-pin, /boot, /sys), for the laptop test.
set -u
export LC_ALL=C
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
KIT=$HERE/kit # copies of experiments/0443-gpu-decides-waits/kit (kit/ORIGIN.md)
PDIR=$REPO/backend/kernel-patches
BC5PIN=$HERE/bc5-pin/bc5-pin
SELF=$HERE/bc5-driver.sh
DRY=${BC5_DRIVER_DRY:-0}
if [ "$DRY" = 1 ]; then
    KV=${BC5_DRIVER_KV:-$(uname -r)}
    R=${BC5_DRIVER_ROOT:-}
else
    KV=$(uname -r)
    R=
fi
KDIR=$R/usr/src/kernels/$KV
CMDLINE=$R/proc/cmdline
PD=$R/var/lib/bc5-pin
EF=$R/boot/loader/entries/zzz-bc5-pin.conf
PAR=$R/sys/module/amdgpu/parameters
CMD=${1:-check}
[ $# -gt 0 ] && shift
# the user's home also under sudo (the build directory is the user's)
UHOME=$HOME
if [ "$(id -u)" = 0 ] && [ -n "${SUDO_USER:-}" ]; then UHOME=$(getent passwd "$SUDO_USER" | cut -d: -f6); fi
W=${1:-$UHOME/bc5-work/driver/$KV}

run() { if [ "$DRY" = 1 ]; then echo "DRY: $*"; else "$@"; fi; }
verdict() { echo "== bc5-driver ${STEP:-$CMD}: $*"; }
md5() { md5sum < "$1" | cut -c1-32; }
pinboot() { grep -qw 'bc5.pin=1' "$CMDLINE" 2> /dev/null; }
emulator_runs() { command -v pgrep > /dev/null && pgrep '^kyty_emulator' > /dev/null 2>&1; }
needroot() {
    [ "$(id -u)" = 0 ] && return 0
    [ "$DRY" = 1 ] && { echo "DRY: (needs root; continuing as $(id -un) for the dry run)"; return 0; }
    echo "bc5-driver $CMD: run as root: sudo bash $SELF $CMD"; exit 1
}
notroot() {
    [ "$(id -u)" != 0 ] && return 0
    echo "bc5-driver $CMD: run as your user, not root (the build directory is yours; setup asks sudo for the root steps)"; exit 1
}
startlog() { # everything from here on also goes to WORKDIR
    mkdir -p "$W" || { echo "bc5-driver $CMD: cannot create $W"; exit 1; }
    LOG=$W/bc5-driver-$CMD-$(date +%Y%m%d-%H%M%S).log
    exec > >(tee -a "$LOG") 2>&1
    echo "bc5-driver $CMD $(date '+%F %T'), kernel $KV, workdir $W, log $LOG$([ "$DRY" = 1 ] && echo ', DRY RUN')"
}
patches() { sed -e 's/#.*//' -e '/^[[:space:]]*$/d' "$PDIR/series"; } # "file md5" per line

# --- check: read-only ---------------------------------------------------------------------------------------------
do_check() {
    local blockers=0 kgcc hgcc t f want got p vm
    ok() { echo "ok    $*"; }
    info() { echo "info  $*"; }
    bad() { echo "BAD   $*"; blockers=$((blockers + 1)); }
    case "$KV" in
    *-ogc[0-9]*.fc*) ok "kernel $KV (source tag v${KV%%-*}-ogc$(echo "$KV" | sed -n 's/.*-ogc\([0-9]*\)\..*/\1/p') of OpenGamingCollective/linux)" ;;
    *) bad "kernel $KV is not an OGC kernel (build-pin.sh refuses)" ;;
    esac
    if pinboot; then info "this boot: the bc5-pin entry (bc5.pin=1)"; else info "this boot: stock entry"; fi
    if [ -e "$PAR/compute_pin" ]; then
        info "loaded amdgpu: the pin build (compute_pin=$(cat "$PAR/compute_pin"), num_kcq=$(cat "$PAR/num_kcq" 2> /dev/null || echo ?), bc5_vm_nohole=$(cat "$PAR/bc5_vm_nohole" 2> /dev/null || echo ?))"
    elif [ -d "$PAR" ]; then info "loaded amdgpu: stock"; else info "loaded amdgpu: none"; fi
    # the toolchain (build-pin.sh step 2 refuses on the same points)
    kgcc=$(grep -o 'gcc[^,]*' "$R/proc/version" 2> /dev/null | grep -o '[0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*' | head -1 | cut -d. -f1)
    if command -v gcc > /dev/null; then
        hgcc=$(gcc -dumpfullversion 2> /dev/null | cut -d. -f1)
        if [ -n "$kgcc" ] && [ "$kgcc" = "$hgcc" ]; then ok "gcc $hgcc = the kernel's"; else bad "gcc major $hgcc here, ${kgcc:-?} in the kernel"; fi
    else bad "no gcc"; fi
    for t in make perl git xz modinfo; do command -v $t > /dev/null && ok "$t" || bad "no $t (build-pin.sh needs it)"; done
    for t in bison flex bc; do command -v $t > /dev/null && ok "$t" || info "no $t (not checked by build-pin.sh)"; done
    if [ -f "$KDIR/Module.symvers" ] && [ -f "$KDIR/.config" ]; then
        ok "kernel-devel $KDIR"
        if grep -q '^CONFIG_DEBUG_INFO_BTF_MODULES=y' "$KDIR/.config" && [ -f "$KDIR/vmlinux" ] && ! command -v pahole > /dev/null; then
            bad "$KDIR/vmlinux exists with BTF modules on, and no pahole"
        else info "pahole $(command -v pahole > /dev/null && echo present || echo 'absent (not needed: no vmlinux in kernel-devel)')"; fi
    else bad "no kernel-devel tree at $KDIR (Module.symvers, .config)"; fi
    p=$(modinfo -n amdgpu 2> /dev/null); [ -n "$p" ] && ok "stock module $p" || bad "no installed amdgpu module (modinfo -n amdgpu)"
    # the inputs in the repository
    [ -f "$PDIR/series" ] || bad "no $PDIR/series"
    while read -r f want; do
        if [ ! -f "$PDIR/$f" ]; then bad "patch $f missing"; continue; fi
        got=$(md5 "$PDIR/$f")
        [ "$got" = "$want" ] && ok "patch $f $got" || bad "patch $f md5 $got, series says $want"
    done < <(patches 2> /dev/null)
    for f in build-pin.sh trim0443.sh pin-once.sh pin-once-boot.sh trial-pin.sh trial-pin-live.sh; do
        [ -f "$KIT/$f" ] && ok "kit $f $(md5 "$KIT/$f")" || bad "no $KIT/$f"
    done
    for f in bc5-pin bc5-pin.service bc5-pin-health.service; do [ -f "$HERE/bc5-pin/$f" ] || bad "no $HERE/bc5-pin/$f"; done
    # built here?
    if [ -s "$W/PIN" ] && [ -f "$W/amdgpu-pin.ko" ]; then
        vm=$(modinfo -F vermagic "$W/amdgpu-pin.ko" 2> /dev/null | cut -d' ' -f1)
        if [ "$(md5 "$W/amdgpu-pin.ko")" = "$(cat "$W/PIN")" ]; then info "built: $W, PIN $(cat "$W/PIN"), for kernel ${vm:-?}$([ "$vm" = "$KV" ] || echo ' (NOT this kernel)')"
        else bad "$W/amdgpu-pin.ko is not its PIN"; fi
    else info "built: nothing in $W (next: bash $SELF build)"; fi
    # installed?
    if [ -r "$PD/amdgpu-pin.ko" ]; then
        vm=$(modinfo -F vermagic "$PD/amdgpu-pin.ko" 2> /dev/null | cut -d' ' -f1)
        info "installed: $PD/amdgpu-pin.ko $(md5 "$PD/amdgpu-pin.ko"), for kernel ${vm:-?}$([ "$vm" = "$KV" ] && echo ' (this kernel)' || echo ' (NOT this kernel: build and install)')"
        info "pinned mode: $([ -e "$PD/enabled" ] && echo "ENABLED ($(sed -n 's/^since=//p' "$PD/enabled"))" || echo "off$([ -e "$PD/disabled" ] && echo ": $(sed -n 's/^reason=//p' "$PD/disabled")")")"
    elif [ -d "$PD" ]; then info "installed: $PD exists, readable by root only (sudo bash $SELF check shows the module)"
    else info "installed: no $PD (bc5-pin not installed here)"; fi
    info "bc5-pin status (repository copy; as a user it shows '?' for what root alone can read):"
    run bash "$BC5PIN" status 2>&1 | sed 's/^/      /'
    if command -v systemctl > /dev/null; then
        info "uupd.timer (automatic image updates): $(systemctl is-enabled uupd.timer 2> /dev/null || true), $(systemctl is-active uupd.timer 2> /dev/null || true)"
    fi
    emulator_runs && info "an emulator runs now (build refuses while it runs)"
    if [ $blockers = 0 ]; then echo "== bc5-driver check: OK, nothing blocks a build for $KV"; return 0; fi
    echo "== bc5-driver check: $blockers BLOCKER(S), see BAD above"; return 1
}

# --- build: as the user -------------------------------------------------------------------------------------------
write_source() { # SOURCE from the LAST run in build-pin.log (trim0443.sh's tail -n 6 drops the first of five patches)
    {
        echo "built for kernel $KV"
        awk '/^== build-pin /{n=NR} {a[NR]=$0} END{for(i=n;i<=NR;i++) print a[i]}' "$W/build-pin.log" | grep -E '^(tag |source |patch |gcc: )'
        echo "repository $(git -C "$REPO" rev-parse HEAD 2> /dev/null || echo ?)$(git -C "$REPO" diff --quiet HEAD -- backend/kernel-patches tools/scripts/bc5-driver/kit 2> /dev/null || echo ' + local changes in the patches or the kit')"
        echo "loaded by bc5-pin: insmod with compute_pin=1 num_kcq=11 bc5_vm_nohole=0, then bc5_vm_nohole=3 once the desktop is up"
        echo "built $(date '+%F %T') by tools/scripts/bc5-driver/bc5-driver.sh build; trimmed by trim0443.sh"
    } > "$W/SOURCE.tmp" && mv -f "$W/SOURCE.tmp" "$W/SOURCE"
    (cd "$W" && find . -type f ! -name MANIFEST ! -name 'bc5-driver-*.log' -printf '%P\n' | sort | xargs -d '\n' md5sum > MANIFEST)
}
do_build() {
    local list="" f want rc mp
    if [ -s "$W/PIN" ]; then
        echo "REFUSED: $W already holds a build (PIN $(cat "$W/PIN")); install it, or move the directory away to rebuild"
        verdict "REFUSED (already built)"; return 1
    fi
    emulator_runs && { echo "REFUSED: an emulator runs (the build takes every core for 10-30 minutes)"; verdict "REFUSED"; return 1; }
    while read -r f want; do
        [ "$(md5 "$PDIR/$f" 2> /dev/null)" = "$want" ] || { echo "REFUSED: $PDIR/$f is not md5 $want"; verdict "REFUSED (patch md5)"; return 1; }
        list="$list $PDIR/$f"
    done < <(patches)
    list=${list# }
    echo "-- build-pin.sh with:"; for f in $list; do echo "     $f"; done
    run env PATCH="$list" bash "$KIT/build-pin.sh" "$W"; rc=$?
    case $rc in
    0) ;;
    1) verdict "FAILED: build-pin.sh refused before building (rc 1); see $W/build-pin.log"; return 1 ;;
    2) verdict "FAILED: a build failed (rc 2; a patch that no longer applies, or make); see $W/build-pin.log and $W/*.make.log"; return 2 ;;
    3) verdict "FAILED: a check against the stock module failed (rc 3); the module must not be loaded; see $W/build-pin.log"; return 3 ;;
    *) verdict "FAILED: build-pin.sh rc $rc"; return "$rc" ;;
    esac
    if [ "$DRY" != 1 ]; then # what bc5-pin install and enable will need, checked now
        [ "$(md5 "$W/amdgpu-pin.ko")" = "$(cat "$W/PIN")" ] || { verdict "FAILED: amdgpu-pin.ko is not PIN"; return 3; }
        for f in pin-once.sh pin-once-boot.sh; do
            [ "$(md5 "$W/$f" 2> /dev/null)" = "$(md5 "$KIT/$f")" ] || { verdict "FAILED: $W/$f is not the kit's"; return 3; }
        done
        [ "$(modinfo -F vermagic "$W/amdgpu-pin.ko" | cut -d' ' -f1)" = "$KV" ] || { verdict "FAILED: vermagic is not $KV"; return 3; }
        mp=" $(modinfo -F parm "$W/amdgpu-pin.ko" | cut -d: -f1 | tr '\n' ' ') "
        for f in compute_pin num_kcq bc5_vm_nohole; do case "$mp" in *" $f "*) ;; *) verdict "FAILED: no parameter $f in the module"; return 3 ;; esac; done
        grep -aqF "doorbell self-test passed" "$W/amdgpu-pin.ko" || { verdict "FAILED: no 0003 self-test string in the module"; return 3; }
        echo "ok    PIN $(cat "$W/PIN"), vermagic $KV, parameters compute_pin num_kcq bc5_vm_nohole, self-test string, pin-once v3.4 beside it"
    fi
    run env E="$(dirname "$W")" bash "$KIT/trim0443.sh" --do "$(basename "$W")" || { verdict "FAILED: trim0443.sh"; return 1; }
    if [ "$DRY" = 1 ]; then echo "DRY: write $W/SOURCE (last build-pin.log run) and $W/MANIFEST"; else write_source; sed 's/^/      /' "$W/SOURCE"; fi
    verdict "OK, PIN $(cat "$W/PIN" 2> /dev/null || echo '(dry)') in $W. Next: sudo bash $SELF install $W"
}

# --- install / enable: root ---------------------------------------------------------------------------------------
do_install() {
    local f vm
    for f in amdgpu-pin.ko PIN pin-once.sh pin-once-boot.sh; do [ -f "$W/$f" ] || { echo "REFUSED: no $W/$f (bash $SELF build first)"; verdict "REFUSED"; return 1; }; done
    [ "$(md5 "$W/amdgpu-pin.ko")" = "$(cat "$W/PIN")" ] || { echo "REFUSED: $W/amdgpu-pin.ko is not its PIN"; verdict "REFUSED"; return 1; }
    vm=$(modinfo -F vermagic "$W/amdgpu-pin.ko" 2> /dev/null | cut -d' ' -f1)
    [ "$vm" = "$KV" ] || { echo "REFUSED: the module is for ${vm:-?}, this kernel is $KV (build for this kernel, or boot the kernel it is for)"; verdict "REFUSED"; return 1; }
    if [ -e "$PD/enabled" ] || [ -e "$EF" ]; then
        run bash "$BC5PIN" disable "new module $KV" || { verdict "FAILED: bc5-pin disable"; return 1; }
    else echo "-- pinned mode is off; nothing to disable"; fi
    run bash "$BC5PIN" install "$W" || { verdict "FAILED: bc5-pin install"; return 1; }
    if pinboot; then
        verdict "OK, PIN $(cat "$W/PIN") installed, pinned mode OFF. This boot still runs the old pinned module (left alone). Next: sudo systemctl reboot (it boots stock), then: sudo bash $SELF enable, then: sudo systemctl reboot"
    else
        verdict "OK, PIN $(cat "$W/PIN") installed, pinned mode OFF. Next: sudo bash $SELF enable, then: sudo systemctl reboot"
    fi
}
do_enable() {
    if pinboot; then
        echo "REFUSED: this boot is the pinned entry; bc5-pin enable runs from a stock boot. sudo systemctl reboot (with pinned mode off it boots stock), then run enable again"
        verdict "REFUSED (pinned boot)"; return 1
    fi
    run bash "$BC5PIN" enable || { verdict "FAILED: bc5-pin enable refused (its lines above say why)"; return 1; }
    verdict "OK, the next boot is pinned. Next: sudo systemctl reboot; afterwards bash $SELF check shows the pin build loaded, and journalctl -b -u bc5-pin -u bc5-pin-health its decisions"
}

# --- setup: a new machine -----------------------------------------------------------------------------------------
do_setup() {
    local a
    echo "-- 1/5 check"
    do_check || { verdict "STOPPED at check (fix the BAD lines, then run setup again)"; return 1; }
    echo "-- 2/5 automatic image updates"
    if [ "$(systemctl is-enabled uupd.timer 2> /dev/null)" = enabled ]; then
        echo "uupd.timer installs system image updates by itself. Each update brings a new kernel, and the module must then be"
        echo "rebuilt (bc5-pin falls back to stock until it is). Turn automatic updates off? [y/N]"
        a=; read -r a || true
        case "$a" in
        y | Y | yes) run sudo systemctl disable --now uupd.timer || { verdict "STOPPED: could not disable uupd.timer"; return 1; } ;;
        *) echo "uupd.timer left on: after each image update run build, install and enable again" ;;
        esac
    else echo "uupd.timer is $(systemctl is-enabled uupd.timer 2> /dev/null || echo absent); nothing to do"; fi
    echo "-- 3/5 build"
    STEP=build do_build; a=$?
    [ $a = 0 ] || { verdict "STOPPED at build"; return 1; }
    echo "-- 4/5 install (sudo; installs the bc5-pin units and the module)"
    run sudo bash "$SELF" install "$W" || { verdict "STOPPED at install"; return 1; }
    echo "-- 5/5 enable (sudo)"
    run sudo bash "$SELF" enable || { verdict "STOPPED at enable"; return 1; }
    verdict "OK. Last step, yours: sudo systemctl reboot (the next boot loads the ten-ring module; on any failure it falls back to stock)"
}

case "$CMD" in
check) do_check; exit $? ;;
build) notroot; startlog; do_build; exit $? ;;
install) needroot; startlog; do_install; exit $? ;;
enable) needroot; startlog; do_enable; exit $? ;;
setup) notroot; startlog; do_setup; exit $? ;;
*) echo "usage: bash bc5-driver.sh check | build [WORKDIR] | install [WORKDIR] (root) | enable (root) | setup"; exit 1 ;;
esac
