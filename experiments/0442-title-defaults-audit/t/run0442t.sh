#!/usr/bin/env bash
# BC5 exp 0442t: derived by mkrun0442t.py from run0438l.sh 7c6da668 (see that script for every change).
# BC5 exp 0438: derived by mkrun0438l.py from run0432f.sh 2d11fd6b with mkrun0430l.py's hunks (N_MH, P_HOST, N_LEANSESS).
# BC5 exp 0432: derived by mkrun0432.py from exp 0430's run0430f.sh (see mkrun0432.py for the changes).
# BC5 exp 0430: run0428f.sh with exp 0430's private directory (~/bc5-work/exp0430/n) and lock lines; nothing else changed.
# BC5 exp 0428: derived by mkrun0428.py from exp 0425's run0425f.sh (see mkrun0428.py for the changes).
# BC5 exp 0425 (derived by mk0425.py from exp 0413's run0413p.sh; see that script for every change): one fight run.
# Its origin, BC5 exp 0412: one unattended arm of the second title on the guardian's build, for the night of 2026-11-10/11 (the
# maintainer: order to work alone for three hours, testing and building until an improvement is found, relayed by the top session,
# which gave the box until about 02:00). After exp 0401's run0401t.sh (its route gate on the journal's frame profile
# lines, its private working directory, its derived launcher, its walk), with these differences:
#   - the save is the maintainer's current one: ONE named snapshot, $N/saves-named/TITLE2, a copy of the live
#     ~/bc5-work/_SaveData/TITLE2 made once by MODE=name (the live saves are read once there and never written;
#     the sum is the copy's own, under LC_ALL=C: no comparison with the live saves, no new snapshot per arm: lesson R45);
#     every arm resets its private copy from it. The save list has one slot, so the route is cross (start screen),
#     cross (slot 1), cross (Continue).
#   - the arm's words come from play-guard-0412.sh <arm> words (the "e11 unpacked" shortcut's 70 plus the arm's);
#     more KEY=VALUE words may follow on the command line.
#   - beside the emulator: sampler0412b.sh, the fuse (fuse0412.sh, default memory.max 12,400 MiB and swap 1,024 MiB:
#     tighter than the shortcuts' because nobody is at the box) and the watchdog wd0412.sh (SIGKILL under 300 MiB
#     available or over 60 % PSI full for 10 s). A run the watchdog or the fuse ends has hit the wall; that is a result.
#   - from gameplay (G) on: exp 0379's walk for the whole play time.
# RT on and JobArenaFix on in a private copy of input.cfg; a private copy of the learned file per arm.
# BOX-LOCK by an atomic hard-link claim per arm; only our exact line is removed. The kernel log is streamed by the laptop.
# exp 0413 (2026-11-12): derived by mkrun0413.py for the private build of the integration (int/0413-tested-into-shared):
# the binary is P_BIN (pinned P_WANT) through the launcher's BC5_EMU word, the words come from the file P_WORDS, and
# everything written lands in ~/bc5-work/exp0425/n; exp 0412's named snapshot, tools and launcher are only read.
# usage (on the box): run0412n.sh <tag> <arm> <play s after G> [KEY=VALUE ...]      (N_FUSE="<RAM MiB> <swap MiB>", N_CAP=<s>)
#                     MODE=name run0412n.sh
set -u
export LC_ALL=C
W=$HOME/bc5-work; X=$W/exp0412; N=$W/exp0442/t; R=$N/raw; LOCK=$W/BOX-LOCK; NS=$W/exp0425/saves-named; NSF=$W/exp0425/saves-named.sum  # exp 0425
sumof() { (cd "$1" && find TITLE2 -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16); }
m() { md5sum < "$1" 2> /dev/null | cut -d' ' -f1; }
mkdir -p "$R" || exit 1
pgrep '^kyty_emulator' > /dev/null && { echo "an emulator is running: not started"; exit 1; }
# exp 0442t, from run0430f.sh (the top session's rule of 2026-11-17 16:20, R55/R60): no run after a GPU reset or ring timeout.
if sudo -n dmesg 2> /dev/null | grep -E 'amdgpu [0-9a-f]{4}:[0-9a-f]{2}:' | grep -qiE 'ring .* timeout|reset (succeeded|failed)|GPU reset|device wedged'; then
  echo "a GPU reset or ring timeout since this boot (sudo dmesg): reboot the box first: not started"; exit 1
fi
if [ "${MODE:-}" = name ]; then  # exp 0425: the named snapshot of F464's route save, made once from exp 0358's copy
  RS0=$W/exp0425/inputs/saves-live-47aefd45  # exp 0358's copy, restored from the NAS archive of 2026-11-08
  [ ! -e "$NS" ] || { echo "$NS exists ($(cat "$NSF" 2> /dev/null)): not made again"; exit 0; }
  [ -d "$RS0" ] && [ ! -L "$RS0" ] || { echo "no $RS0"; exit 1; }
  r0=$(cd "$RS0" && find . -type f -exec md5sum {} + | sort -k2 | md5sum | cut -c1-16)
  [ "$r0" = 9347496fbaf30f25 ] || { echo "$RS0 reads $r0, not exp 0388's 9347496fbaf30f25: not made"; exit 1; }
  mkdir -p "$NS" && cp -a "$RS0" "$NS/TITLE2" && chmod -R a-w "$NS/TITLE2" || { rm -rf "$NS"; echo "the copy failed"; exit 1; }
  sumof "$NS" > "$NSF"
  echo "named snapshot $NS/TITLE2: $(cat "$N/saves-named.sum") ($(du -sh "$NS" | cut -f1), $(find "$NS" -type f | wc -l) files)"
  exit 0
fi
TAG=${1:?a tag}; ARM=${2:?an arm}; PLAY=${3:?the play seconds}; shift 3
EXTRA=("$@")
case "$TAG" in *[!A-Za-z0-9]* | "") echo "the tag is letters and digits"; exit 1 ;; esac
case "$PLAY" in *[!0-9]* | "") echo "the play time is seconds"; exit 1 ;; esac
SECS=${N_CAP:-$((PLAY + 260))}; FUSE=${N_FUSE:-12400 1024}
[ "$SECS" -ge 120 ] && [ "$SECS" -le 3000 ] || { echo "the cap is 120-3000 s"; exit 1; }
BIN=${P_BIN:?the binary}; LAUNCH_SRC=$N/play-pkg-live.sh; LAUNCH=$N/play-pkg-0442t.sh  # exp 0442t: his live launcher's copy
# exp 0417 (2026-11-13): the shared learned file was moved away with the learned windows; the derived launcher still
# names a private copy, which patch 0001 no longer reads. The copy is then made from the empty file the launcher names.
[ "$(m "$BIN")" = "${P_WANT:?the binary md5}" ] && [ "$(m "$LAUNCH_SRC")" = "$(cat "$N/launcher.md5" 2> /dev/null)" ] || { echo "the binary is not P_WANT or the launcher copy is not the one in launcher.md5: not started"; exit 1; }
WANT=$(m "$BIN")
for f in sampler0412b.sh fuse0412.sh; do grep -qxF "$(m "$X/$f")  $f" "$X/tools.md5" || { echo "$f is not the installed one: not started"; exit 1; }; done
[ -x "$X/wd0412.sh" ] || { echo "no wd0412.sh: not started"; exit 1; }  # exp 0442t: exp0330/wd is archived (its top level held no links); the wd starts empty
[ -d "$NS/TITLE2" ] && [ ! -L "$NS" ] && [ -s "$NSF" ] || { echo "no named snapshot of exp 0412: not started"; exit 1; }
# exp 0417, from exp 0412 section 64 (its run0412n.sh): N_SAVES=<dir holding TITLE2> takes another read-only snapshot
# (the cutscene arm: the maintainer's saves of 2026-11-13); only read, the private working copy is reset from it.
if [ -n "${N_SAVES:-}" ]; then
  NS=$N_SAVES; [ -d "$NS/TITLE2" ] && [ ! -L "$NS" ] || { echo "N_SAVES holds no TITLE2: not started"; exit 1; }
  NSUM=$(sumof "$NS")
else
NSUM=$(sumof "$NS"); [ "$NSUM" = "$(cat "$NSF")" ] || { echo "the named snapshot reads $NSUM, not $(cat "$NSF"): not started"; exit 1; }
fi
[ -e "$R/$TAG-start.txt" ] && { echo "tag $TAG already used: not started"; exit 1; }
mapfile -t WORDS < <(grep -v "^#" "${P_WORDS:?the words file}" | grep .) && [ "${#WORDS[@]}" -ge 3 ] || { echo "no words in $P_WORDS: not started"; exit 1; }
WORDS+=("BC5_EMU=$BIN")
T=$(date +%Y%m%d%H%M%S)$$
LINE="exp 0442t | private run $TAG ($ARM, cap $SECS s), the second title on ${WANT:0:8}, token $T"
INHERIT=0  # exp 0417: a chain that holds ONE lock line for all its steps passes it in CHAIN_LOCKLINE
if [ -n "${CHAIN_LOCKLINE:-}" ] && [ -f "$LOCK" ] && [ ! -L "$LOCK" ] && [ "$(cat "$LOCK")" = "$CHAIN_LOCKLINE" ]; then INHERIT=1; LINE=$CHAIN_LOCKLINE
else
[ -e "$LOCK" ] || touch "$LOCK"
[ -f "$LOCK" ] && [ ! -L "$LOCK" ] && [ ! -s "$LOCK" ] || { echo "the box is locked: $(cat "$LOCK")"; exit 1; }
tl=$LOCK.0412n-$$.new; al=$LOCK.0412n-$$.aside
printf '%s\n' "$LINE" > "$tl" && mv -T "$LOCK" "$al" && ln "$tl" "$LOCK" || { [ -e "$LOCK" ] || mv -T "$al" "$LOCK"; rm -f "$tl"; echo "the claim failed"; exit 1; }
if [ -s "$al" ]; then mv -fT "$al" "$LOCK"; rm -f "$tl"; echo "a foreign line arrived during the claim: not started"; exit 1; fi
rm -f "$al" "$tl"
fi
[ "$(cat "$LOCK")" = "$LINE" ] || { echo "the lock does not read back as ours: not started"; exit 1; }
PLAYCMD=$W/exp0425/inputs/fight1450-play.cmd  # exp 0425: F464's gameplay part of the 14:50 record (exp 0388's pin; exp 0360's copy, from the NAS archive of 2026-11-12)
[ "$(m "$PLAYCMD")" = b0f9ad5c017a8b43295b3d96a6e78c39 ] || { echo "$PLAYCMD is not exp 0388's b0f9ad5c: not started"; exit 1; }
printf '%s\n' "exp 0442t | claimed: private run $TAG, token $T | $(date '+%F %T')" >> "$W/BOX-QUEUE"
release() {
  [ "$INHERIT" = 1 ] && return 0  # exp 0417: the chain frees its own line
  if [ -f "$LOCK" ] && grep -qxF -- "$LINE" "$LOCK"; then local t=$LOCK.0412n-$$.rel; grep -vxF -- "$LINE" "$LOCK" > "$t"; mv -fT "$t" "$LOCK"; fi
  printf '%s\n' "exp 0442t | released: private run $TAG, token $T | $(date '+%F %T')" >> "$W/BOX-QUEUE"
}
EP=""; SP=""; SIDEP=""
cleanup() {
  if [ -n "$EP" ] && [ -d "/proc/$EP" ]; then kill "$EP"; sleep 4; [ -d "/proc/$EP" ] && kill -9 "$EP" 2> /dev/null; fi
  [ -n "$SP" ] && kill "$SP" 2> /dev/null
  [ -n "$SIDEP" ] && kill "$SIDEP" 2> /dev/null
  release
}
trap cleanup EXIT
trap 'echo "$(date "+%F %T") $TAG aborted" >> "$R/saves.txt"; exit 1' HUP INT TERM
# 1. exp 0442t: the private input configuration, the shared input.cfg as it is (RT always on since bake 1d).
CFG=$N/input-$TAG.cfg
cp "$W/input.cfg" "$CFG" || exit 1
# 2. exp 0442t: the derived launcher from the copy of his live play-pkg.sh: 5 lines changed, 2 added, checked by anchor
#    (each a whole-line regular expression that must match once) and by the diff's size.
rm -f "$LAUNCH" && cp "$LAUNCH_SRC" "$LAUNCH" && chmod u+w "$LAUNCH" || exit 1  # the source copy is read-only
chk() { local c; c=$(grep -cE -- "$1" "$LAUNCH"); [ "$c" = 1 ] || { echo "anchor [$1] matches $c lines in $LAUNCH_SRC: not started"; rm -f "$LAUNCH"; exit 1; }; }
chk '^done < "\$ENVF"$'
chk '^LOG=~/bc5-work/play-pkg-last\.log$'
chk '^  EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=~/bc5-work/play-pkg-lean-last\.log$'
chk '^MLOG=~/bc5-work/play-pkg-mount\.log$'
chk '^cd ~/bc5-work$'
chk '^export KYTY_BC5_SAVEDATA_DIR=\$HOME/bc5-work/_SaveData-pkg-play$'
chk '^while :; do$'
sed -i \
       -e 's#^LOG=~/bc5-work/play-pkg-last\.log$#LOG=~/bc5-work/exp0442/t/play-last.log  \# exp 0442t: own log#' \
       -e 's#^  EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=~/bc5-work/play-pkg-lean-last\.log$#  EMU=~/bc5-work/kytyplus-build-lean/src/kyty_emulator LOG=~/bc5-work/exp0442/t/play-last.log  \# exp 0442t: own log#' \
       -e 's#^MLOG=~/bc5-work/play-pkg-mount\.log$#MLOG=~/bc5-work/exp0442/t/mount.log  \# exp 0442t: own mount log#' \
       -e 's#^cd ~/bc5-work$#cd ~/bc5-work/exp0442/t/wd  \# exp 0442t: the private working directory (its own _SaveData)#' \
       -e 's#^export KYTY_BC5_SAVEDATA_DIR=\$HOME/bc5-work/_SaveData-pkg-play$#export KYTY_BC5_SAVEDATA_DIR=$HOME/bc5-work/exp0442/t/wd/_SaveData-pkg-play  \# exp 0442t: private#' "$LAUNCH" || exit 1
sed -i '/^done < "\$ENVF"$/a [ -n "${BC5_0412N_INPUT_CONFIG:-}" ] \&\& export KYTY_BC5_INPUT_CONFIG=$BC5_0412N_INPUT_CONFIG  # exp 0442t: private input.cfg' "$LAUNCH" || exit 1
sed -i '/^while :; do$/i for w in ${BC5_0442T_SET:-}; do case "$w" in *=-) unset "${w%=-}" ;; *=*) export "$w" ;; esac; done  # exp 0442t: the arm'"'"'s overrides, after every launcher word' "$LAUNCH" || exit 1
diff -u "$LAUNCH_SRC" "$LAUNCH" > "$R/$TAG-launcher.diff"
[ "$(grep -c '^[-+][^-+]' "$R/$TAG-launcher.diff")" = 12 ] || { echo "the derived launcher's diff is not 5 lines changed + 2 added: not started"; exit 1; }
bash -n "$LAUNCH" || { echo "the derived launcher does not parse: not started"; exit 1; }
grep -q '^ulimit -c 0' "$LAUNCH" || { echo "the derived launcher does not set ulimit -c 0: not started"; exit 1; }
grep -q 'bc5-work/play-pkg\|_SaveData-pkg-play\b' <(grep -v '^ *#' "$LAUNCH" | grep -v 'exp0442/t') && { echo "the derived launcher still names a shared log or save path: $(grep -v '^ *#' "$LAUNCH" | grep -v 'exp0442/t' | grep 'bc5-work/play-pkg\|_SaveData-pkg-play' | head -2): not started"; exit 1; }
chmod +x "$LAUNCH"
LOG=$N/play-last.log
eval "SDD=$(sed -n 's/^.*KYTY_BC5_SAVEDATA_DIR=\([^ ;]*\).*$/\1/p' "$LAUNCH" | head -1)"
case "$SDD" in "$N"/*) ;; *) echo "the save directory $SDD is not under $N: not started"; exit 1 ;; esac
# 3. The private working directory: exp 0330's layout, its symlinks into ~/bc5-work copied as they are.
WD=$N/wd; WD30=$W/exp0330/wd
if [ ! -e "$WD" ]; then
  mkdir -p "$WD" "$WD/_SaveData" "$SDD" || exit 1
  [ ! -d "$WD30" ] || find "$WD30" -mindepth 1 -maxdepth 1 -type l ! -name _SaveData ! -name _SaveData-pkg-play -exec cp -P -t "$WD" {} + || { echo "the wd links could not be copied"; exit 1; }
fi
[ -d "$WD/_SaveData" ] && [ ! -L "$WD/_SaveData" ] && [ -d "$SDD" ] && [ ! -L "$SDD" ] || { echo "$WD/_SaveData or $SDD is not a private directory"; exit 1; }
# 4. The save: the private copy reset from the named snapshot.
{ [ ! -e "$WD/_SaveData/TITLE2" ] || chmod -R u+w "$WD/_SaveData/TITLE2"; } && rm -rf "$WD/_SaveData/TITLE2" && cp -a "$NS/TITLE2" "$WD/_SaveData/TITLE2" && chmod -R u+w "$WD/_SaveData/TITLE2" || { echo "the saves could not be put in place"; exit 1; }
[ "$(sumof "$WD/_SaveData")" = "$NSUM" ] || { echo "the private copy does not read as the named snapshot: not started"; exit 1; }
echo "$(date '+%F %T') $TAG the private copy reset from the named snapshot $NSUM" >> "$R/saves.txt"
CMD=$N/in-$TAG.cmd
printf 'wait 1000\n' > "$CMD"; rm -f "$CMD.done"
# The desktop's Wayland socket: wayland-0 after most boots, wayland-1 after the reset of 21:56 (the launcher's default is
# wayland-0, and a run over ssh has no WAYLAND_DISPLAY of its own: the pilot p1ledger ended with "wayland not available").
RUND=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}  # exp 0425: the session's directory (CLAUDE.md)
WL=$(ls "$RUND/" 2> /dev/null | grep -m1 '^wayland-[0-9]*$')
[ -n "$WL" ] || { echo "no Wayland socket in $RUND: not started"; exit 1; }
ENVS=("${WORDS[@]}" "${EXTRA[@]}" BC5_0442T_SET="${BC5_0442T_SET:-}" BC5_0412N_INPUT_CONFIG="$CFG" KYTY_BC5_INPUT_CMD="$CMD" WAYLAND_DISPLAY="$WL")
if [ "${N_MH:-0}" = 1 ]; then  # exp 0430: MangoHud's frame log, the counter for a lean build
  mkdir -p "$R/$TAG-mh" || exit 1
  ENVS+=(MANGOHUD=1 MANGOHUD_CONFIG="fps_only=1,alpha=0,background_alpha=0,autostart_log=1,log_interval=0,output_folder=$R/$TAG-mh${N_MHD:+,log_duration=$N_MHD}")  # N_MHD: seconds; MangoHud writes its log when it ends
fi
ND=$(sudo -n dmesg 2> /dev/null | wc -l)
LSS=""
if [ "${N_LEANSESS:-0}" = 1 ]; then  # exp 0430: the lean session, as his lean shortcuts have it
  /usr/bin/bash "$W/lean-session.sh" stop $$ > /dev/null 2>&1; LSS=$?
  [ "$LSS" = 0 ] || { echo "lean-session.sh stop: exit $LSS: not started"; exit 1; }
fi
{ date '+%F %T'; echo "arm $TAG ($ARM), cap $SECS s, play $PLAY s, binary $BIN md5 $WANT, launcher $(m "$LAUNCH" | cut -c1-8), fuse $FUSE"
  echo "the arm's words: $(printf '%s\n' "${ENVS[@]}" | grep -E '^(BC5_GUARD_|BC5_DIRECT_LAZY_RELEASE|BC5_DIRECT_ZERO|BC5_0412)' | tr '\n' ' ')"; echo "extra: ${EXTRA[*]:-none}"
  echo "boot $(cut -c1-8 /proc/sys/kernel/random/boot_id), up since $(uptime -s)"; grep -E '^(MemAvailable|SwapFree|SwapTotal):' /proc/meminfo | tr '\n' ' '; echo; } > "$R/$TAG-start.txt"
bash "$X/fuse0412.sh" restore "$R/$TAG-fuse.txt"
nohup bash "$X/sampler0412b.sh" "$R/$TAG-sampler.txt" 120 $((SECS + 60)) > /dev/null 2>&1 < /dev/null & SP=$!
# shellcheck disable=SC2086
[ "$FUSE" = 0 ] || setsid nohup bash "$X/fuse0412.sh" set $FUSE "$R/$TAG-fuse.txt" > /dev/null 2>&1 < /dev/null &
if [ "${P_HOST:-0}" = 1 ]; then  # exp 0430: on the Bazzite host (exp 0423)
  echo "place: the Bazzite host (P_HOST=1), no distrobox, under the user manager (systemd-run --user --scope: rtkit's polkit refuses a process of the ssh session, hn430H1; the desktop session and the user manager are allowed)" >> "$R/$TAG-start.txt"
  setsid nohup bash -c 'systemd-run --user --scope --quiet --collect /usr/bin/bash -c '\''ulimit -l unlimited 2> /dev/null; exec /usr/bin/env "$@"'\'' guard0412n "$@"; echo "launcher exit $?"' _ "${ENVS[@]}" "$LAUNCH" < /dev/null > "$R/$TAG-launch.out" 2>&1 &
else
  echo "place: the ubuntu distrobox" >> "$R/$TAG-start.txt"
  setsid nohup bash -c 'distrobox enter ubuntu -- /usr/bin/bash -c '\''ulimit -l unlimited 2> /dev/null; exec /usr/bin/env "$@"'\'' guard0412n "$@"; echo "launcher exit $?"' _ "${ENVS[@]}" "$LAUNCH" < /dev/null > "$R/$TAG-launch.out" 2>&1 &
fi
for _ in $(seq 1 120); do EP=$(pgrep -o '^kyty_emulator') && break; sleep 0.5; done
T0=$(date +%s); ENDED=""; WALKED=0
SH=$HOME/bc5-data/priv/second-title-screens/$TAG; mkdir -p "$SH" && chmod 700 "$HOME/bc5-data/priv/second-title-screens" "$SH"  # exp 0442t: private, never in git
shot() { [ "${N_NOSHOT:-0}" = 1 ] && return 0; XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=$(ls -1 /run/user/$(id -u)/ | grep -m1 -E '^wayland-[0-9]+$') DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus timeout 10 spectacle -b -n -f -o "$SH/$1.png" > /dev/null 2>&1 && echo "$1 $(($(date +%s) - T0)) s" >> "$SH/shots.txt"; }
SHOTS="10 60 180 400"; SRS=-1
envof() { tr '\0' '\n' < "/proc/$1/environ" 2> /dev/null; }
wk() {   # exp 0379's walk for PLAY seconds: the left stick forward 15 s, a right-stick turn of 1.2 s that changes side every fourth cycle
  local c=0 t=0 side
  while [ $((t + 16500)) -le $((PLAY * 1000)) ]; do
    side=255; [ $(((c / 4) % 2)) = 1 ] && side=0
    printf 'stick l 128 0 15000\nstick r %d 128 1200\nwait 300\n' "$side" >> "$CMD"
    c=$((c + 1)); t=$((t + 16500))
  done
  printf 'stick l 128 128\nstick r 128 128\n' >> "$CMD"
  echo "$c"
}
if [ -z "$EP" ]; then ENDED="SETUP: no emulator started"
else
  echo "emulator pid $EP exe $(readlink "/proc/$EP/exe") cwd $(readlink "/proc/$EP/cwd")" >> "$R/$TAG-start.txt"
  echo "pack word [$(envof "$EP" | grep -E '^(SHADPS4_SYSMODULES_PACK_DIR|BC5_SYSMODULES_PACK_DIR|BC5_REIMPL_[A-Z]*)=' | tr '\n' ' ')]" >> "$R/$TAG-start.txt"  # exp 0442t
  envof "$EP" | grep -E '^(BC5_|KYTY_BC5_|SHADPS4_|MALLOC_)' | sort > "$R/$TAG-env.txt"  # exp 0442t: the emulator's whole word set
  [ "$(md5sum < "/proc/$EP/exe" | cut -d' ' -f1)" = "$WANT" ] || ENDED="SETUP: the emulator is not md5 $WANT"
  for w in ${BC5_0442T_SET:-}; do case "$w" in *=-) envof "$EP" | grep -q "^${w%=-}=" && { ENDED="SETUP: the emulator's environment still has ${w%=-}"; break; } ;; *) envof "$EP" | grep -qxF -- "$w" || { ENDED="SETUP: the emulator's environment lacks $w (BC5_0442T_SET)"; break; } ;; esac; done
  for w in "${WORDS[@]}" "${EXTRA[@]}" "KYTY_BC5_SAVEDATA_DIR=$SDD" "KYTY_BC5_INPUT_CONFIG=$CFG"; do envof "$EP" | grep -qxF -- "$w" || { ENDED="SETUP: the emulator's environment lacks $w"; break; }; done
  [ "$(readlink -f "/proc/$EP/cwd")" = "$(readlink -f "$WD")" ] || ENDED="SETUP: the emulator's working directory is not $WD"
  if [ "${N_NOWD:-0}" = 1 ]; then echo "exp 0428: no memory watchdog (N_NOWD=1, diagnostics only)" > "$R/$TAG-watchdog.txt"
  else setsid nohup bash "$X/wd0412.sh" "$EP" "$R/$TAG-watchdog.txt" "${N_WD_MIB:-300}" 60 > /dev/null 2>&1 < /dev/null &
  fi
  CGC=/sys/fs/cgroup$(cut -d: -f3 "/proc/$EP/cgroup" 2> /dev/null | head -1); OK0=$(awk '$1 == "oom_kill" { print $2 }' "$CGC/memory.events" 2> /dev/null); OK0=${OK0:-0}
fi
gate() {
  tail -c 3000000 "$1" | grep -a "^frame profile: t" | tail -400 | sed -n 's/^frame profile: t \([0-9.]*\) s, \([0-9.]*\) ms since.*/\1 \2/p' |
    awk 'NF == 2 {n++; t[n] = $1; m[n] = $2} END {if (n < 5) {print 0, 0, 0; exit} c = 0; for (i = n; i >= 1 && t[i] >= t[n] - 3; i--) c++; s = 1; for (i = n - 4; i <= n; i++) if (m[i] <= 55) s = 0; printf "%s %.1f %d\n", t[n], c / 3, s}'
}
J=""; RS=0; K=0; FASTN=0; PREV=0; LOADT=""; G=""; LISTED=""
while [ -z "$ENDED" ] && [ $(($(date +%s) - T0)) -lt "$SECS" ]; do
  NOW=$(($(date +%s) - T0))
  [ -d "/proc/$EP" ] || { ENDED="ended by itself at $NOW s"; break; }
  if [ "${N_TIMED:-0}" != 1 ] && [ -z "$J" ] && [ "$NOW" -ge 60 ]; then
    J=$(ls -td ~/bc5-data/captures/play-*/gc 2> /dev/null | head -1)/direct.log
    if [ ! -f "$J" ] || [ "$(stat -c %Y "$J")" -lt "$T0" ]; then ENDED="SETUP: no journal of this run by $NOW s"; break; fi
  fi
  if [ "${N_TIMED:-0}" = 1 ] && [ "$RS" -lt 4 ]; then  # exp 0432: the route by time (lean: no journal)
    case "$RS" in
      0) if [ "$NOW" -ge "${N_T0:?N_T0}" ]; then printf 'press cross\n' >> "$CMD"; RS=1; K=$NOW; echo "route (timed): cross (start screen) at $NOW s" >> "$R/$TAG-start.txt"; fi ;;
      1) if [ "$NOW" -ge $((K + ${N_T1:?N_T1})) ]; then LISTED=$NOW; for _ in $(seq 2 "${N_SLOT:-1}"); do printf 'press down\nwait 500\n' >> "$CMD"; done
           printf 'press cross\n' >> "$CMD"; RS=2; K=$NOW; echo "route (timed): down x $((${N_SLOT:-1} - 1)), cross (slot ${N_SLOT:-1}) at $NOW s" >> "$R/$TAG-start.txt"; fi ;;
      2) if [ "$NOW" -ge $((K + ${N_T2:?N_T2})) ]; then printf 'press cross\n' >> "$CMD"; RS=3; K=$NOW; LOADT=$NOW; echo "route (timed): cross (Continue) at $NOW s" >> "$R/$TAG-start.txt"; fi ;;
      3) if [ "$NOW" -ge $((K + ${N_T3:?N_T3})) ]; then G=$NOW; RS=4; echo "route (timed): G = $G s BY TIME" >> "$R/$TAG-start.txt"; fi ;;
    esac
  fi
  if [ "${N_TIMED:-0}" != 1 ] && [ -n "$J" ] && [ "$RS" -lt 4 ] && [ "$NOW" -ge 85 ]; then
    read -r NT FPS3 SLOW5 <<< "$(gate "$J")"
    FRESH=$(awk -v a="${NT:-0}" -v b="$PREV" 'BEGIN {print (a > b) ? 1 : 0}'); PREV=${NT:-0}
    RUNS=15; [ "$RS" = 3 ] && RUNS=20
    if [ "$FRESH" = 1 ] && awk -v f="${FPS3:-0}" -v r="$RUNS" 'BEGIN {exit !(f >= r)}'; then FASTN=$((FASTN + 1)); else FASTN=0; fi
    LOADING=0; { [ "${SLOW5:-0}" = 1 ] || [ "$FRESH" = 0 ]; } && LOADING=1
    echo "$NOW s: stage $RS, newest flip t ${NT:-?}, fresh $FRESH, flips/s ${FPS3:-?}, slow5 ${SLOW5:-?}, runs $FASTN, loading $LOADING, keys done $(cat "$CMD.done" 2> /dev/null || echo 0)" >> "$R/$TAG-route.txt"
    case "$RS" in
      0) if [ "$FASTN" -ge 2 ]; then printf 'press cross\n' >> "$CMD"; RS=1; K=$NOW; echo "route: cross (start screen) at $NOW s" >> "$R/$TAG-start.txt"
         elif [ "$NOW" -ge 160 ]; then ENDED="ROUTE: the start screen did not run by 160 s"; fi ;;
      1) if [ "$NOW" -ge $((K + 6)) ] && [ "$FASTN" -ge 3 ]; then
           LISTED=$NOW; for _ in $(seq 2 "${N_SLOT:-1}"); do printf 'press down\nwait 500\n' >> "$CMD"; done   # exp 0412 section 64: N_SLOT=<n>
           printf 'press cross\n' >> "$CMD"; RS=2; K=$NOW; echo "route: the save-slot list runs; down x $((${N_SLOT:-1} - 1)), cross (slot ${N_SLOT:-1}) at $NOW s" >> "$R/$TAG-start.txt"
         elif [ "$NOW" -ge $((K + 90)) ]; then ENDED="ROUTE: the save list did not run within 90 s of its cross"; fi ;;
      2) if [ "$NOW" -ge $((K + 6)) ] && [ "$FASTN" -ge 2 ]; then printf 'press cross\n' >> "$CMD"; RS=3; K=$NOW; echo "route: cross (Continue) at $NOW s" >> "$R/$TAG-start.txt"
         elif [ "$NOW" -ge $((K + 60)) ]; then ENDED="ROUTE: the Continue menu did not run within 60 s"; fi ;;
      3) [ -z "$LOADT" ] && [ "$LOADING" = 1 ] && { LOADT=$NOW; echo "route: the load seen at $NOW s" >> "$R/$TAG-start.txt"; }
         if [ -n "$LOADT" ] && [ "$NOW" -ge $((LOADT + 3)) ] && [ "$FASTN" -ge 3 ]; then G=$NOW; RS=4; echo "route: gameplay G = $G s (the load at $LOADT s)" >> "$R/$TAG-start.txt"
         elif [ -n "$LOADT" ] && [ "$NOW" -ge $((LOADT + 45)) ]; then G=$NOW; RS=4; echo "route: G = $G s BY TIME (45 s after the load at $LOADT s; the title does not reach 20 flips/s: the pilot q1ledger ran at 1-10)" >> "$R/$TAG-start.txt"
         elif [ -z "$LOADT" ] && [ "$NOW" -ge $((K + 40)) ]; then ENDED="ROUTE: no load within 40 s of Continue"
         elif [ -n "$LOADT" ] && [ "$NOW" -ge $((LOADT + 150)) ]; then ENDED="ROUTE: no gameplay within 150 s of the load"; fi ;;
    esac
    [ -n "$ENDED" ] && break
  fi
  if [ -n "$G" ] && [ "$WALKED" = 0 ] && [ "${N_NOWALK:-0}" = 1 ]; then WALKED=1; echo "route: no input after the load (N_NOWALK=1), $PLAY s from $NOW s" >> "$R/$TAG-start.txt"; fi   # exp 0412 section 64
  if [ -n "$G" ] && [ "$WALKED" = 0 ]; then WALKED=1; cat "$PLAYCMD" >> "$CMD"; echo "route: the 14:50 record's gameplay ($(grep -c . "$PLAYCMD") lines) queued at $NOW s" >> "$R/$TAG-start.txt"; [ "${N_WALK_AFTER:-0}" = 1 ] && echo "route: exp 0379's walk queued after it ($(wk) cycles; exp 0428 long set)" >> "$R/$TAG-start.txt"; fi  # exp 0425
  if [ -n "$G" ] && [ -z "$SIDEP" ] && [ -n "${N_SIDE:-}" ]; then  # exp 0432: the profiler, from G
    nohup bash "$N_SIDE" "$EP" "$R/$TAG-prof" "$((PLAY > 60 ? PLAY - 20 : PLAY))" > "$R/$TAG-prof.out" 2>&1 < /dev/null & SIDEP=$!
    echo "side: $N_SIDE started at $NOW s as pid $SIDEP" >> "$R/$TAG-start.txt"
  fi
  if [ -n "$J" ] && tail -c 4000000 "$J" 2> /dev/null | grep -aq "FAILED rc -16"; then ENDED="REFUSED: the journal has a submission FAILED rc -16 at $NOW s"; break; fi  # exp 0432
  if [ "$NOW" -ge 30 ] && [ -z "${MAPS_DONE:-}" ]; then MAPS_DONE=1; grep -o '/[^ ]*\(libvulkan_radeon\|MangoHud\|libpipewire\|libpulse\|libSDL\)[^ ]*\.so[^ ]*' "/proc/$EP/maps" 2> /dev/null | sort -u | sed "s/^/maps at 30 s: /" >> "$R/$TAG-start.txt"; fi  # exp 0430
  if [ -n "$G" ] && [ "$NOW" -ge $((G + 60)) ] && [ -z "${HOSTCHK:-}" ]; then HOSTCHK=1  # exp 0430
    SHELL_RUN=$(systemctl --user is-active plasma-plasmashell.service 2> /dev/null)
    { echo "at G+60 ($NOW s): plasmashell $SHELL_RUN"
      for t in /proc/$EP/task/*; do n=$(cat "$t/comm" 2> /dev/null); case "$n" in *Job*|*job*) echo "[$n] $(chrt -p "${t##*/}" 2> /dev/null | sed 's/.*: //' | tr '\n' ' ')";; esac; done | sort | uniq -c | head -40
      echo "pad files: $(ls -l /proc/$EP/fd 2> /dev/null | grep -o '/dev/\(hidraw\|input/event\|input/js\)[0-9]*' | sort -u | tr '\n' ' ')"
      echo "sound: sink inputs of SDL $(pactl list sink-inputs 2> /dev/null | grep -c "application.name = \"SDL Application\""), PipeWire objects of kyty_emulator $(pw-dump 2> /dev/null | grep -c "\"application.process.binary\": \"kyty_emulator\"")"
      echo "gpu driver: $(grep -o '/[^ ]*libvulkan_radeon\.so[^ ]*' /proc/$EP/maps 2> /dev/null | sort -u | tr '\n' ' ')"; } >> "$R/$TAG-start.txt"
  fi
  if [ "$RS" != "$SRS" ]; then SRS=$RS; shot "stage$RS-$(printf %03d "$NOW")s"; fi  # exp 0442t: the screen at each route step
  if [ -n "$G" ] && [ -n "$SHOTS" ] && [ "$NOW" -ge $((G + ${SHOTS%% *})) ]; then shot "G+$(printf %03d "${SHOTS%% *}")s"; case "$SHOTS" in *" "*) SHOTS=${SHOTS#* } ;; *) SHOTS="" ;; esac; fi
  if [ -n "$G" ] && [ -z "${GLOG:-}" ]; then GLOG=$(stat -c %s "$LOG" 2> /dev/null || echo 0); echo "log bytes at G $GLOG" >> "$R/$TAG-start.txt"; fi  # exp 0442t: what the log holds from G on (s432 resizes mid-play)
  [ -n "$G" ] && [ "$NOW" -ge $((G + PLAY)) ] && break
  if sudo -n dmesg 2> /dev/null | tail -n +"$((ND + 1))" | grep -i amdgpu | grep -v -E '[A-Za-z_][A-Za-z0-9_.]*\+0x[0-9a-f]+/0x[0-9a-f]+' | grep -qi "timeout\|reset\|fault"; then
    sleep 25
    if sudo -n dmesg 2> /dev/null | tail -n +"$((ND + 1))" | grep -qiE "reset failed|MODE1|mode1"; then ENDED="GPU HANG: reset failed or MODE1"
    elif sudo -n dmesg 2> /dev/null | tail -n +"$((ND + 1))" | grep -q "reset succeeded"; then ENDED="GPU HANG: ring reset succeeded at $(($(date +%s) - T0 - 25)) s"
    else ENDED="GPU HANG: kernel amdgpu line at $(($(date +%s) - T0 - 25)) s, no reset line"; fi
    break
  fi
  if [ "$RS" -lt 4 ] && [ "$NOW" -ge 84 ]; then sleep 1; else sleep 5; fi
done
[ -z "$ENDED" ] && [ -z "$G" ] && ENDED="ROUTE: no gameplay by the cap of $SECS s"
[ -z "$ENDED" ] && [ $(($(date +%s) - T0)) -lt $((G + PLAY)) ] && ENDED="CAP: stopped at $SECS s, before G+$PLAY"
DUR=$(($(date +%s) - T0))
if [ -n "$EP" ] && [ -d "/proc/$EP" ]; then kill "$EP"; sleep 4; [ -d "/proc/$EP" ] && kill -9 "$EP" 2> /dev/null; fi
sleep 3; [ -n "$SP" ] && kill "$SP" 2> /dev/null; SP=""
if [ -n "$SIDEP" ]; then for _ in $(seq 1 90); do [ -d "/proc/$SIDEP" ] || break; sleep 1; done; [ -d "/proc/$SIDEP" ] && kill "$SIDEP" 2> /dev/null; SIDEP=""; fi  # exp 0432: the profiler writes its report first
LGONE=no; for _ in $(seq 1 60); do pgrep -f "exp0442/t/play-pkg-0442t.sh" > /dev/null || { LGONE=yes; break; }; sleep 1; done
if [ "${N_LEANSESS:-0}" = 1 ]; then  # exp 0430: the shell back before the next run
  /usr/bin/bash "$W/lean-session.sh" restore $$ > /dev/null 2>&1; LSR=$?
  echo "lean session: stop exit $LSS; shell during the run: ${SHELL_RUN:-not read}; restore exit $LSR; shell after: $(systemctl --user is-active plasma-plasmashell.service 2> /dev/null)" >> "$R/$TAG-start.txt"
fi
sleep 3
WHY=""; grep -q "KILLED" "$R/$TAG-watchdog.txt" 2> /dev/null && WHY="; THE WATCHDOG KILLED IT"
OK1=$(awk '$1 == "oom_kill" { print $2 }' "${CGC:-/nonexistent}/memory.events" 2> /dev/null); OK1=${OK1:-0}
[ "$OK1" -gt "${OK0:-0}" ] && WHY="$WHY; THE FUSE KILLED IT (oom_kill ${OK0:-0} -> $OK1)"
echo "launcher gone: $LGONE; $(tail -1 "$R/$TAG-launch.out" 2> /dev/null)" >> "$R/$TAG-start.txt"
echo "$TAG ($ARM) ${ENDED:-ended at G+$PLAY}$WHY (after $DUR s; G ${G:-none}, load ${LOADT:-none}, list ${LISTED:-none})" > "$R/$TAG-end.txt"
if [ -f "$LOG" ] && [ "$(stat -c %Y "$LOG")" -ge "$T0" ]; then cp -p "$LOG" "$R/$TAG-play.log"; else echo "no log of this run at $LOG" > "$R/$TAG-play.log"; fi
grep -a "fps counter" "$R/$TAG-play.log" | sed -E 's/.*t ([0-9.]+) s: ([0-9]+) flips in ([0-9.]+) s, longest gap ([0-9.]+) ms.*/\1 \2 \3 \4/' > "$R/$TAG-fps.txt"
if [ "${N_MH:-0}" = 1 ]; then  # exp 0430: lean: the frames of MangoHud's log from G on, per second
  MHF=$(ls -t "$R/$TAG-mh"/*.csv 2> /dev/null | grep -v summary | head -1)
  if [ -n "$MHF" ]; then
    awk -F, -v g="${G:-0}" 'f == 0 && /^fps,/ {for (i = 1; i <= NF; i++) {if ($i == "frametime") ft = i; if ($i == "elapsed") el = i}; f = 1; next}
      f == 1 && ft > 0 && el > 0 {t = $el / 1e9; if (t < g) next; s = int(t); n[s]++; if ($ft > m[s]) m[s] = $ft; if (s > hi) hi = s; if (lo == "" || s < lo) lo = s}
      END {for (s = lo + 1; s < hi; s++) printf "%d %d 1 %.1f\n", s, n[s], m[s]}' "$MHF" > "$R/$TAG-fps.txt"
    echo "MangoHud log $MHF: $(wc -l < "$R/$TAG-fps.txt") seconds from G" >> "$R/$TAG-start.txt"
  else echo "N_MH=1: no MangoHud log in $R/$TAG-mh" >> "$R/$TAG-start.txt"; fi
fi
grep -a -B2 -A12 "Access violation\|Segmentation\|Aborted\|terminate called\|exception_address\|--- Error ---" "$R/$TAG-play.log" | head -80 > "$R/$TAG-crash.txt" 2> /dev/null
J=$(ls -td ~/bc5-data/captures/play-*/gc 2> /dev/null | head -1)/direct.log
if [ -f "$J" ] && [ "$(stat -c %Y "$J")" -ge "$T0" ]; then
  echo "journal $J $(stat -c '%y %s' "$J")" > "$R/$TAG-journal.txt"
  nice -n 19 grep -a "^guard\|^lazy release\|^memory (exp 0401)\|FAILED\|^learned: fault\|^reopen" "$J" | cut -c1-1200 > "$R/$TAG-guard.txt"
  nice -n 19 grep -a "^frame profile: t" "$J" | sed -n 's/^frame profile: t \([0-9.]*\) s, \([0-9.]*\) ms since the last flip; game thread inside the host \([0-9.]*\) ms.*outside \([0-9.]*\); GPU busy \([0-9.]*\) ms.*/\1 \2 \3 \4 \5/p' > "$R/$TAG-frames.txt"
else echo "no journal of this run ($J)" > "$R/$TAG-journal.txt"; : > "$R/$TAG-guard.txt"; : > "$R/$TAG-frames.txt"; fi
sudo -n dmesg 2> /dev/null | tail -n +"$((ND + 1))" | grep -i "amdgpu\|gpu\|oom\|hung\|SQC\|Killed" > "$R/$TAG-dmesg-after.txt"
S1=$(sumof "$WD/_SaveData"); echo "$(date '+%F %T') $TAG the private copy after the arm: $S1 ($([ "$S1" = "$NSUM" ] && echo unchanged || echo "the title wrote it"))" >> "$R/saves.txt"
FPSL=$(awk 'NF == 4 {n++; f += $2; s += $3; if ($4 > 100) b++; if ($4 > mx) mx = $4} END {if (s > 0) printf "%.1f flips/s over %d s, %d s with a gap over 100 ms, longest %.0f ms", f / s, s, b, mx; else printf "no fps lines"}' "$R/$TAG-fps.txt")
PL=$R/$TAG-play.log  # exp 0425: the class, by the rule fixed before the runs
SITE=0; grep -aqF 'Access violation: Read [000000000000000c]' "$PL" && grep -aqE 'off=0000000003d7eca0, module=eboot\.bin|kyty_exception_handler: 0000000903d7eca0' "$PL" && SITE=1
if [ "${ENDED#GPU HANG}" != "$ENDED" ] || { grep -i amdgpu "$R/$TAG-dmesg-after.txt" 2> /dev/null | grep -v -E '[A-Za-z_][A-Za-z0-9_.]*\+0x[0-9a-f]+/0x[0-9a-f]+' | grep -qi "timeout\|reset\|fault"; }; then CLASS=KERNEL
elif [ "${ENDED#SETUP}" != "$ENDED" ]; then CLASS=SETUP
elif [ "$SITE" = 1 ]; then CLASS=TARGET
elif [ -s "$R/$TAG-crash.txt" ]; then CLASS=CRASH_OTHER
elif [ -n "$WHY" ]; then CLASS=WALL
elif [ -z "$G" ]; then CLASS=NOT_ROUTED
elif [ -z "$ENDED" ]; then CLASS=NO_CRASH
else CLASS=OTHER; fi
X5() { grep -ac -- "$1" "$PL" 2> /dev/null; }
EXPO="w428-switch [$(grep -a -m1 'tag w428)' "$PL" | cut -c1-140)] aq424-switch [$(grep -a -m1 'tag aq424)' "$PL" | cut -c1-120)] w428c-last [$(grep -a 'tag w428c' "$PL" | tail -1 | cut -c1-700)]"
echo "$(cat "$R/$TAG-end.txt"); $FPSL; kernel lines $(grep -c . "$R/$TAG-dmesg-after.txt"), crash lines $(grep -c . "$R/$TAG-crash.txt"), ledger lines $(grep -c '^guard: t' "$R/$TAG-guard.txt"); CLASS $CLASS; exposure $EXPO" > "$R/$TAG-summary.txt"
sync
cat "$R/$TAG-summary.txt"
