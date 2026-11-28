#!/usr/bin/env bash
# BC5 exp 0443, pin-once v3.4 (v3.3: SELinux label, README 14; v3.4: TRIAL_PARAMS checked against the module, README 21): way B made remote. ONE pinned boot without the GRUB keyboard step, every later boot
# stock. For the top session's root over ssh; never for sub-sessions. v3 (2026-11-24) is written against the box's
# own /boot/grub2/grub.cfg (bootupd's static config): no next_entry, a greenboot boot counter, default = entry 0.
#
#   bash pin-once.sh check  [DIR]   read-only (as the user too: what only root can read is UNREAD, exit 2)
#   sudo bash pin-once.sh arm    [DIR]   install the one-shot boot (does NOT reboot); then: sudo systemctl reboot
#   sudo bash pin-once.sh status         what is installed, grubenv, the boot logs
#   sudo bash pin-once.sh disarm         the undo: entry, our boot_counter, both units and /var/lib copy removed
#   bash pin-once.sh order [selftest]    the BLS entries in Fedora blscfg's order (entry 0 first)
#
# DIR (default: this script's directory) holds amdgpu-pin.ko, PIN and pin-once-boot.sh (build-pin.sh copies the
# scripts beside the module). TRIAL_PARAMS (default compute_pin=1) are added to the kernel line's amdgpu.* values.
#
# How the fall-back to stock is guaranteed: experiments/0443-gpu-decides-waits/README.md 8.10 and the header of
# pin-once-boot.sh. In short:
#   - arm writes a copy of the BOOTED BLS entry, /boot/loader/entries/zzz-bc5-pin-once.conf, with
#     "rd.driver.blacklist=amdgpu modprobe.blacklist=amdgpu bc5.pin_once=1" added. Fedora's blscfg orders entries by
#     FILE NAME (rpm-style name-version-release compare, newest first; the `version` key is not used: README 13), and
#     name "zzz-bc5" beats "ostree", so it is listed FIRST and is the default (entry 0); check and arm refuse unless
#     bls_order (a port of that compare) puts it first and the booted entry second. It sets boot_success=0
#     boot_counter=1 in grubenv. (v3.1 named it bc5-pin-once, which sorts LAST: the 2026-11-25 19:05 try booted stock.)
#   - the pin boot deletes the entry and unsets boot_counter before anything risky: later boots are stock;
#   - a pin boot that dies before that: the greenboot block makes the next boot default=1 = the booted ostree
#     entry, stock, and the cleanup unit (every boot) deletes the leftovers there;
#   - nothing touches the ostree deployments, rpm-ostree kargs or the ostree entries themselves.
set -u
export LC_ALL=C
R=${PIN_ONCE_ROOT:-} # a stand-in root for the laptop test; empty on the box
HERE=$(cd "$(dirname "$0")" && pwd)
CMD=${1:-check}
SRC=${2:-$HERE}
ENTRY=zzz-bc5-pin-once # v3.2: the file name decides blscfg's order (README 13)
OLDENTRY=bc5-pin-once # v3.1's name: disarm removes it too
EF=$R/boot/loader/entries/$ENTRY.conf
CFG=$R/boot/grub2/grub.cfg
GENV=$R/boot/grub2/grubenv
UNIT=$R/etc/systemd/system/bc5-pin-once.service
CUNIT=$R/etc/systemd/system/bc5-pin-once-cleanup.service
D=$R/var/lib/bc5-pin-once
DD=/var/lib/bc5-pin-once # the path the units name (on the box, R is empty)
L=$R/var/log/bc5-pin-once
CMDLINE=${PIN_ONCE_CMDLINE:-$R/proc/cmdline}
PARAMS=${TRIAL_PARAMS:-compute_pin=1}
ADD="rd.driver.blacklist=amdgpu modprobe.blacklist=amdgpu bc5.pin_once=1"
# the units that use the GPU (facts-pin.sh 2026-11-22) and the consoles: all start after the pin unit
AFTER_US="display-manager.service plasmalogin.service systemd-user-sessions.service kmsconvt@tty1.service autovt@tty1.service getty@tty1.service cyan-skillfish-governor-smu.service bc250-cu-live-manager.service bc5-gpu-watch.service bc5-gpu-stall-sampler.service bc5-display-redetect.service"
say() { echo "pin-once: $*"; }
NO=0
UR=0
no() { say "REFUSED: $*"; NO=$((NO + 1)); }
unread() { say "UNREAD without root: $*"; UR=$((UR + 1)); }
ROOT=1
[ "$(id -u)" = 0 ] || [ -n "$R" ] || ROOT=0
[ $ROOT = 1 ] || [ "$CMD" = check ] || [ "$CMD" = order ] || { say "run with sudo"; exit 1; }
[ $ROOT = 1 ] || say "not root: a read-only check; what only root can read is marked UNREAD, not passed"
ge() { grub2-editenv "$GENV" "$@"; }

# The greenboot block and the default as read on the box (grub.cfg lines 73-92, 2026-11-24 03:45). arm needs
# every one of these lines, and no saved_entry/next_entry logic that could pick another default.
GB1='if [ -n "${boot_counter}" -a "${boot_success}" = "0" ]; then'
GB2='if [ "${boot_counter}" = "0" -o "${boot_counter}" = "-1" ]; then'
GB3='set default=1'
GB4='decrement boot_counter'
GB5='save_env boot_counter'
GB6='set boot_success=0'
cfg_ok() {
    local l n # whitespace runs compared as one space (upstream writes "if  [" with two)
    n=$(tr -s ' \t' '  ' < "$CFG")
    for l in "$GB1" "$GB2" "$GB3" "$GB4" "$GB5" "$GB6" blscfg; do grep -qF -- "$l" <<< "$n" || { echo "missing: $l"; return 1; }; done
    grep -q 'saved_entry\|next_entry' "$CFG" && { echo "it uses saved_entry or next_entry"; return 1; }
    [ "$(grep -c 'set default=' "$CFG")" = 1 ] || { echo "more than one 'set default='"; return 1; }
    return 0
}
booted_entry() { # the BLS entry whose options carry this boot's ostree= value
    local o f n=0 hit=
    o=$(tr ' ' '\n' < "$CMDLINE" | grep '^ostree=')
    [ -n "$o" ] || return 1
    for f in "$R"/boot/loader/entries/*.conf; do
        [ "$f" = "$EF" ] && continue
        grep -q "^options.* $o\( \|$\)" "$f" || grep -q "^options $o\( \|$\)" "$f" || continue
        hit=$f; n=$((n + 1))
    done
    [ $n = 1 ] && echo "$hit"
}
bls_order() { # v3.2: the entries in the order Fedora's blscfg lists them (entry 0 first), one path per line.
    # Fedora grub2 (src.fedoraproject.org/rpms/grub2 ea8e937, 2.12-88; no blscfg change in 83-88),
    # 0017-blscfg-add-blscfg-module-to-parse-Boot-Loader-Specif.patch: bls_add_entry keeps the list sorted newest
    # first by bls_cmp, which is split_cmp(filename without ".conf", has_name=1): split_package_string into
    # name-version-release at the last two '-', then rpm-style vercmp of name, version, release. The `version` key is
    # NOT used. An entry that compares equal to one already listed is dropped. Ported below; `order selftest` checks it.
    # Extra arguments are file names to add as if they existed (for "would the pin entry be first?").
    local dir=$R/boot/loader/entries # python prints names; bash adds the directory (the laptop's Python sees C:/ paths)
    python3 - "$dir" "$@" << 'PY' | tr -d '\r' | sed -e "/^DROPPED/s|^DROPPED-AS-DUPLICATE |DROPPED-AS-DUPLICATE $dir/|" -e "/^DROPPED/b" -e "/^selftest/b" -e "s|^|$dir/|"
import functools, os, sys
def alnum(c): return c.isascii() and c.isalnum()
def digit(c): return c.isascii() and c.isdigit()
def alpha(c): return c.isascii() and c.isalpha()
def vercmp(a, b):
    if a == b: return 0
    i = j = 0
    while i < len(a) or j < len(b):
        while i < len(a) and not alnum(a[i]) and a[i] not in '~+': i += 1
        while j < len(b) and not alnum(b[j]) and b[j] not in '~+': j += 1
        ca = a[i] if i < len(a) else ''
        cb = b[j] if j < len(b) else ''
        if ca == '~' or cb == '~':
            if ca != '~': return 1
            if cb != '~': return -1
            i += 1; j += 1; continue
        if ca == '+' or cb == '+':
            if not ca: return -1
            if not cb: return 1
            if ca != '+': return 1
            if cb != '+': return -1
            i += 1; j += 1; continue
        if not (ca and cb): break
        e1, e2 = i, j
        isnum = digit(ca)
        test = digit if isnum else alpha
        while e1 < len(a) and test(a[e1]): e1 += 1
        while e2 < len(b) and test(b[e2]): e2 += 1
        s1, s2 = a[i:e1], b[j:e2]
        if not s1: return -1
        if not s2: return 1 if isnum else -1
        if isnum:
            s1, s2 = s1.lstrip('0'), s2.lstrip('0')
            if len(s1) != len(s2): return 1 if len(s1) > len(s2) else -1
        if s1 != s2: return -1 if s1 < s2 else 1
        i, j = e1, e2
    if i >= len(a) and j >= len(b): return 0
    return -1 if i >= len(a) else 1
def split(s):
    rel = None
    if '-' in s: s, rel = s.rsplit('-', 1)
    ver = None
    if '-' in s: s, ver = s.rsplit('-', 1)
    if ver is None: ver, rel = rel, None
    return s, ver, rel
def split_cmp(x, y):
    for p, q in zip(split(x), split(y)):
        r = vercmp(p or '', q or '')
        if r: return r
    return 0
d, extra = sys.argv[1], sys.argv[2:]
if extra[:1] == ['selftest']:
    cases = [("1.0", "1.0", 0), ("1.0", "2.0", -1), ("2.0.1", "2.0", 1), ("1.0a", "1.0", 1), ("a", "1", -1),
             ("1.0~rc1", "1.0", -1), ("1.010", "1.9", 1), ("ostree", "bc5", 1), ("zzz", "ostree", 1)]
    bad = [c for c in cases if vercmp(c[0], c[1]) != c[2]]
    sp = [(split("ostree-3"), ("ostree", "3", None)), (split("bc5-pin-once"), ("bc5", "pin", "once")),
          (split("zzz-bc5-pin-once"), ("zzz-bc5", "pin", "once"))]
    bad += [s for s in sp if s[0] != s[1]]
    print("selftest", "FAILED %s" % bad if bad else "ok (%d cases)" % (len(cases) + len(sp))); sys.exit(1 if bad else 0)
names = sorted({f[:-5] for f in os.listdir(d) if f.endswith('.conf') and not f.startswith('.')} | {e[:-5] if e.endswith('.conf') else e for e in extra})
out = []
for n in sorted(names, key=functools.cmp_to_key(split_cmp), reverse=True):
    if out and split_cmp(n, out[-1]) == 0: print("DROPPED-AS-DUPLICATE " + n + ".conf"); continue
    out.append(n)
for n in out: print(n + ".conf")
PY
}
first_entry() { bls_order "$@" | head -1; }

# v3.3 (2026-11-25): SELinux. The box enforces the targeted policy, and its loaded policy (policy.35, read with
# python3 setools on the box) allows module_load from files only as `allow kmod_t modules_object_t:system module_load`
# (secure_mode_insmod off). A copy under /var/lib is var_lib_t and insmod is denied (attempt 2, 19:18:38, AVC). arm
# relabels the copy like the stock module (chcon --reference, the full context system_u:object_r:modules_object_t:s0);
# the sudo shell's unconfined domain may relabel to it (allow files_unconfined_type file_type:file relabelto).
selinux_on() { [ "$(cat "$R/sys/fs/selinux/enforce" 2> /dev/null)" = 1 ]; }
label_of() { if [ -n "$R" ]; then cat "$1.selabel" 2> /dev/null; else stat -c %C "$1" 2> /dev/null; fi; } # R: stand-in
LTYPE=modules_object_t
checks() {
    NO=0
    [ -e "$R/run/ostree-booted" ] || no "not an ostree boot"
    pgrep -x kyty_emulator > /dev/null 2>&1 && no "an emulator is running"
    if ostree admin status 2> /dev/null | grep -q staged; then no "a staged deployment exists (its finalize would rewrite the entries, and greenboot's rollback trigger would set its own boot_counter)"; fi
    grep -qw 'bc5.pin_once=1' "$CMDLINE" && no "this boot is already the pin boot"
    [ -e "$EF" ] && no "$EF exists already (disarm first)"
    FS=$(findmnt -no FSTYPE "$R/boot" 2> /dev/null)
    case "$FS" in ext2 | ext3 | ext4 | vfat) ;; *) no "/boot is '$FS': GRUB's save_env may not write there" ;; esac
    if [ -r "$CFG" ]; then
        WHY=$(cfg_ok) || no "$CFG does not have the greenboot block this design needs ($WHY)"
    elif [ $ROOT = 0 ]; then unread "$CFG"
    else no "no readable $CFG"; fi
    if [ -r "$GENV" ]; then
        [ "$(stat -c %s "$GENV")" = 1024 ] || no "grubenv $GENV is not 1024 bytes"
        GL=$(ge list 2> /dev/null)
        # greenboot-rs (src/lib/grub.rs) keeps its own state in these; any of them means an update or a rollback is
        # in flight, and the counter would not be ours alone
        echo "$GL" | grep -qE '^(boot_counter|fallback|greenboot_next_deployment_id|greenboot_rollback_trigger)=' && no "grubenv has greenboot state ($(echo "$GL" | tr '\n' ' ')): an update or rollback is in flight, not ours"
    elif [ $ROOT = 0 ]; then unread "$GENV"
    else no "no readable $GENV"; fi
    command -v grub2-editenv > /dev/null || no "no grub2-editenv"
    if BE=$(booted_entry); then
        [ "$(first_entry)" = "$BE" ] || no "the booted entry $BE is not the first by blscfg's order ($(first_entry)): default=1 would not be it"
        WOULD=$(bls_order "$ENTRY.conf" | head -2 | tr '
' ' ')
        [ "$WOULD" = "$EF $BE " ] || no "with the pin entry added, blscfg's order would start '$WOULD', not '$EF $BE' (pin entry 0, the booted entry 1)"
        bls_order | grep -q '^DROPPED' && no "two entries compare equal by blscfg's rule; one of them is dropped from the menu"
        [ "$(bls_order selftest)" = "selftest ok (12 cases)" ] || no "the blscfg-order port fails its selftest: $(bls_order selftest)"
    elif [ $ROOT = 0 ] && ! cat "$R"/boot/loader/entries/*.conf > /dev/null 2>&1; then unread "the BLS entries"
    else no "the booted BLS entry is not unique (ostree= of /proc/cmdline)"; fi
    [ -f "$SRC/amdgpu-pin.ko" ] || no "no $SRC/amdgpu-pin.ko"
    [ -f "$SRC/pin-once-boot.sh" ] || no "no $SRC/pin-once-boot.sh"
    WANT=$(cat "$SRC/PIN" 2> /dev/null)
    GOT=$(md5sum < "$SRC/amdgpu-pin.ko" 2> /dev/null | cut -c1-32)
    [ -n "$WANT" ] && [ "$GOT" = "$WANT" ] || no "amdgpu-pin.ko md5 $GOT is not PIN ($WANT)"
    VM=$(modinfo -F vermagic "$SRC/amdgpu-pin.ko" 2> /dev/null | cut -d' ' -f1)
    [ "$VM" = "$(uname -r)" ] || no "the module is for '$VM', this kernel is $(uname -r) (the pin boot boots the same entry's kernel)"
    # v3.4 (2026-11-26, README 21): every TRIAL_PARAMS word must be NAME=VALUE and NAME one of the module's own
    # parameters (patch 0004 adds bc5_gfx10_xnack); otherwise insmod would refuse it at boot, after the reboot.
    MP=" $(modinfo -F parm "$SRC/amdgpu-pin.ko" 2> /dev/null | cut -d: -f1 | tr '\n' ' ') "
    for a in $PARAMS; do
        case "$a" in *=*) ;; *) no "TRIAL_PARAMS word '$a' is not NAME=VALUE"; continue ;; esac
        case "$MP" in *" ${a%%=*} "*) ;; *) no "TRIAL_PARAMS '${a%%=*}' is not a parameter of $SRC/amdgpu-pin.ko" ;; esac
    done
    case "$(cat "$R/sys/kernel/security/lockdown" 2> /dev/null)" in *"[integrity]"* | *"[confidentiality]"*) no "lockdown is on" ;; esac
    if selinux_on; then
        [ -e "$R/.autorelabel" ] && no "/.autorelabel exists: the next boot relabels the file system, and the module copy would lose its label"
        command -v chcon > /dev/null || no "SELinux enforcing and no chcon: the module copy could not get $LTYPE"
        SL=$(label_of "$(modinfo -n amdgpu 2> /dev/null)")
        case "$SL" in *":$LTYPE:"*) ;; *) no "SELinux enforcing and the stock amdgpu's label is '$SL', not $LTYPE: the policy rule this relies on is not the one read on 2026-11-25" ;; esac
        say "SELinux enforcing: arm labels the module copy like the stock module ($SL)"
    fi
    TH=$(nproc --all)
    [ "$TH" -ge 16 ] || no "only $TH threads now: arm from a running 8-core system (bc250-8core-unlock status), so the warm reboot keeps them"
}

show() {
    say "booted entry: ${BE:-?} (first: $(first_entry))  /boot: ${FS:-?} ($(findmnt -no OPTIONS "$R/boot" 2> /dev/null | cut -d, -f1))  threads: ${TH:-?}"
    say "grubenv: $(ge list 2> /dev/null | tr '\n' ' ')"
    say "BLS entries in blscfg's order (entry 0 first): $(bls_order 2> /dev/null | xargs -n1 basename 2> /dev/null | tr '
' ' ')"
    say "with the pin entry: $(bls_order "$ENTRY.conf" 2> /dev/null | xargs -n1 basename 2> /dev/null | tr '
' ' ')"
    say "module: $SRC/amdgpu-pin.ko md5 ${GOT:-?} PIN ${WANT:-?} vermagic ${VM:-?}; params at boot: kernel line amdgpu.* + $PARAMS"
    for u in bc250-8core-autoreboot.service greenboot-healthcheck.service greenboot-set-rollback-trigger.service; do
        systemctl is-enabled "$u" > /dev/null 2>&1 && say "NOTE $u is enabled: $(systemctl cat "$u" 2> /dev/null | grep -E '^(ExecStart|ExecStop|After|Before|Requires|Condition[A-Za-z]*)=' | tr '\n' ' ')"
    done
}

write_entry() {
    sed -e "s/^title .*/title BC5 pin once (exp 0443; the next boot is stock)/" \
        -e "s/^version .*/version 999/" \
        -e "s|^options \(.*\)|options \1 $ADD|" "$BE" > "$EF.tmp" || return 1
    grep -q '^version ' "$EF.tmp" || sed -i '1a version 999' "$EF.tmp"
    mv "$EF.tmp" "$EF"; sync
}

disarm() {
    if [ -e "$EF" ]; then rm -f "$EF" "$EF.tmp"; sync; [ -e "$EF" ] && say "entry $EF NOT removed" || say "entry removed"; fi
    OEF=$R/boot/loader/entries/$OLDENTRY.conf
    if [ -e "$OEF" ]; then rm -f "$OEF"; sync; say "v3.1's entry $OEF removed"; fi
    if [ -e "$D/armed" ] && ge list 2> /dev/null | grep -q '^boot_counter='; then ge unset boot_counter && say "our boot_counter unset"; fi
    for u in "$UNIT" "$CUNIT"; do
        [ -e "$u" ] || continue
        systemctl disable "$(basename "$u")" 2> /dev/null; rm -f "$u"; say "unit $(basename "$u") removed"
    done
    systemctl daemon-reload 2> /dev/null
    [ -d "$D" ] && { rm -rf "$D"; say "$D removed"; }
    say "grubenv now: $(ge list 2> /dev/null | tr '\n' ' '); logs kept in $L"
}

case "$CMD" in
check)
    checks; show
    [ $NO = 0 ] || { say "$NO refusal(s)"; exit 1; }
    [ $UR = 0 ] || { say "no refusal, but $UR item(s) unread without root: run the check again with sudo before arm"; exit 2; }
    say "all checks passed; 'arm' would install the one-shot boot"
    ;;
arm)
    checks; show
    [ $NO = 0 ] && [ $UR = 0 ] || { say "$NO refusal(s), $UR unread; nothing written"; exit 1; }
    trap 'say "arm failed half-way: undoing"; disarm; exit 1' ERR
    set -E
    install -d -m 700 "$D"; install -d -m 755 "$L"
    install -m 600 "$SRC/amdgpu-pin.ko" "$SRC/PIN" "$D/"
    install -m 700 "$SRC/pin-once-boot.sh" "$D/"
    echo "$PARAMS" > "$D/params"
    [ "$(md5sum < "$D/amdgpu-pin.ko" | cut -c1-32)" = "$WANT" ]
    if selinux_on; then
        chcon --reference="$(modinfo -n amdgpu)" "$D/amdgpu-pin.ko"
        case "$(label_of "$D/amdgpu-pin.ko")" in *":$LTYPE:"*) ;; *) say "the module copy did not take $LTYPE: $(label_of "$D/amdgpu-pin.ko")"; false ;; esac
        say "module copy labelled $(label_of "$D/amdgpu-pin.ko")"
    fi
    mkdir -p "$(dirname "$UNIT")"
    cat > "$UNIT" << EOF
[Unit]
Description=BC5 exp 0443: one pinned boot (amdgpu-pin.ko instead of the stock amdgpu)
ConditionKernelCommandLine=bc5.pin_once=1
After=systemd-modules-load.service systemd-udev-trigger.service local-fs.target bc5-pin-once-cleanup.service
RequiresMountsFor=/boot /var/lib /var/log
Before=$AFTER_US

[Service]
Type=oneshot
RemainAfterExit=yes
TimeoutStartSec=300
ExecStart=/bin/bash $DD/pin-once-boot.sh boot

[Install]
WantedBy=multi-user.target
EOF
    cat > "$CUNIT" << EOF
[Unit]
Description=BC5 exp 0443: remove a leftover one-shot pin entry; re-arm its boot counter at shutdown while it exists
ConditionPathExists=$DD/pin-once-boot.sh
After=local-fs.target
RequiresMountsFor=/boot /var/lib /var/log
Before=bc5-pin-once.service $AFTER_US

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/bash $DD/pin-once-boot.sh cleanup
ExecStop=/bin/bash $DD/pin-once-boot.sh stop

[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload
    systemctl enable bc5-pin-once.service bc5-pin-once-cleanup.service
    write_entry
    grep -q "bc5.pin_once=1" "$EF"
    [ "$(grep -c '^options' "$EF")" = 1 ]
    [ "$(first_entry)" = "$EF" ]
    [ "$(bls_order | sed -n 2p)" = "$BE" ]
    ge set boot_success=0 boot_counter=1
    : > "$D/armed"
    trap - ERR
    say "armed. Entry $EF (first in the menu, the default):"; sed 's/^/    /' "$EF"
    say "grubenv: $(ge list | tr '\n' ' ')"
    say "next: sudo systemctl reboot   (warm, from this 8-core boot). Undo before the reboot: sudo bash $0 disarm"
    ;;
status)
    say "units: $(systemctl is-enabled bc5-pin-once.service 2> /dev/null || echo none) / cleanup $(systemctl is-enabled bc5-pin-once-cleanup.service 2> /dev/null || echo none); entry: $([ -e "$EF" ] && echo present || echo none); $D: $([ -d "$D" ] && ls "$D" | tr '\n' ' ' || echo none)"
    say "grubenv: $(ge list 2> /dev/null | tr '\n' ' ')"
    say "this boot: $(grep -qw 'bc5.pin_once=1' "$CMDLINE" && echo 'the PIN boot' || echo stock); compute_pin=$(cat "$R/sys/module/amdgpu/parameters/compute_pin" 2> /dev/null || echo absent) console_apertures=$(cat "$R/sys/module/amdgpu/parameters/console_apertures" 2> /dev/null || echo absent)"
    ls -t "$L"/*.log 2> /dev/null | head -3 | while read -r f; do say "log $f:"; sed 's/^/    /' "$f"; done
    ;;
disarm) disarm ;;
order) shift; bls_order "$@" ;; # blscfg's order of the entries (entry 0 first); "order selftest" checks the port
*) say "usage: $0 check|arm|status|disarm [DIR]"; exit 1 ;;
esac
