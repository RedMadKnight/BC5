#!/usr/bin/bash
# BC5 exp 0448 (tag play448): one test run inside the play session (gamescope, no Plasma), started over ssh with no
# click at the box. Run as the maintainer's user from an ssh shell (the top session only; the box's rules apply:
# BOX-LOCK, a clean boot, no run beside another). Needs install.sh's files and the bc5-play-session of this kit.
#   play448-ssh.sh lean|normal [--max SECONDS] -- <command and its arguments>
# What it does:
#  1. refuses while an emulator runs, while the session file or the switch is missing, or while ~/.config/bc5/play-cmd.sh
#     is already there;
#  2. writes the command as a one-shot script ~/.config/bc5/play-cmd.sh (each argument quoted with printf %q) and the
#     mode to ~/.config/bc5/play-mode; bc5-play-session runs that script inside gamescope instead of play-any.sh;
#  3. starts the host sampler as a user unit (outside the play session, so it survives the logout): every 1 s one line
#     of MemAvailable, SwapFree, Shmem, gtt_used, vram_used, the memory PSI "full" total (us), pgscan_direct, pswpin
#     and pswpout, into <out>/host.txt;
#  4. selects the bc5play autologin (sudo -n bc5-session-select bc5play) and logs Plasma out through the session's
#     D-Bus (gdbus, org.kde.Shutdown.logout);
#  5. waits for the session's start line in ~/.local/state/bc5/play-session.log (120 s), then for its end line (--max,
#     default 900 s), then for Plasma to be back (120 s); stops the sampler; prints the session's lines and the
#     sampler's lowest MemAvailable and highest gtt_used.
# On any failure before the logout it puts the autologin back to plasma and removes the one-shot files. After the
# logout, bc5-play-session itself puts the autologin back first, so the next login is Plasma whatever happens.
# Output: ~/bc5-work/exp0448/play448-runs/<date-time>/ (host.txt, session.txt, cmd.sh, summary.txt).
set -u
MODE=${1:-}
case "$MODE" in lean | normal) shift ;; *) echo "usage: $0 lean|normal [--max SECONDS] -- command ..." >&2; exit 2 ;; esac
MAX=900
if [ "${1:-}" = --max ]; then MAX=${2:?--max needs seconds}; shift 2; fi
[ "${1:-}" = -- ] && shift
[ $# -ge 1 ] || { echo "$0: no command after --" >&2; exit 2; }
say() { echo "play448-ssh: $(date '+%T') $*"; }
die() { say "STOP: $*"; exit 1; }
CFG=$HOME/.config/bc5
CMD=$CFG/play-cmd.sh
SL=$HOME/.local/state/bc5/play-session.log
O=$HOME/bc5-work/exp0448/play448-runs/$(date +%Y%m%d-%H%M%S)
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
BUS="unix:path=$XDG_RUNTIME_DIR/bus"
# 1. refusals
pgrep '^kyty_emulator' > /dev/null && die "an emulator runs"
[ -f /usr/local/share/wayland-sessions/bc5play.desktop ] || die "the bc5play session is not installed (install.sh)"
[ -x /usr/local/bin/bc5-play-session ] || die "no /usr/local/bin/bc5-play-session"
grep -q 'play-cmd.sh' /usr/local/bin/bc5-play-session || die "the installed bc5-play-session has no one-shot command (copy this kit's)"
[ -e "$CMD" ] && die "$CMD is there already (a run that did not start?): look, then remove it"
command -v gdbus > /dev/null || die "no gdbus"
[ -S "$XDG_RUNTIME_DIR/bus" ] || die "no session bus at $XDG_RUNTIME_DIR/bus (is the Plasma session up?)"
pgrep -u "$(id -u)" -x plasmashell > /dev/null || pgrep -u "$(id -u)" -x kwin_wayland > /dev/null || die "no Plasma session runs: nothing to log out of"
mkdir -p "$O" "$CFG" || die mkdir
# 2. the one-shot command and the mode
{
  echo '#!/usr/bin/bash'
  echo "# play448-ssh.sh $(date '+%F %T'): one-shot, run once by bc5-play-session inside gamescope"
  # gamescope's own Wayland socket (it exposes one with --expose-wayland): the emulator needs a Wayland display. The za
  # runner starts the emulator through systemd-run with only its own words, the first wayland-N socket first and
  # ZA_EXTRA last (env: the last one wins), so the socket goes into ZA_EXTRA as well as WAYLAND_DISPLAY.
  cat << 'EOF'
R=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
wl=${GAMESCOPE_WAYLAND_DISPLAY:-}
for i in $(seq 1 50); do
  [ -n "$wl" ] && [ -S "$R/$wl" ] && break
  wl=$(ls -1 "$R" 2> /dev/null | grep -m1 -E '^gamescope-[0-9]+$')
  sleep 0.1
done
if [ -n "$wl" ] && [ -S "$R/$wl" ]; then
  export WAYLAND_DISPLAY=$wl ZA_EXTRA="${ZA_EXTRA:-} WAYLAND_DISPLAY=$wl"
  echo "play448 one-shot: WAYLAND_DISPLAY=$wl (gamescope's socket), DISPLAY=${DISPLAY:-unset}"
else
  echo "play448 one-shot: NO gamescope Wayland socket in $R ($(ls -1 "$R" | tr '\n' ' ')); the emulator will not find a display"
fi
EOF
  printf '%q ' "$@"
  echo
} > "$O/cmd.sh"
install -m 700 "$O/cmd.sh" "$CMD" || die "write $CMD"
echo "$MODE" > "$CFG/play-mode"
undo_pre() { sudo -n /usr/local/bin/bc5-session-select plasma > /dev/null 2>&1; rm -f "$CMD" "$CFG/play-mode"; systemctl --user stop "$U" 2> /dev/null; }
# 3. the host sampler (a user unit: it is not part of the Plasma session and lives through the logout)
U=bc5-play448-host-$(basename "$O")
cat > "$O/sampler.sh" << 'EOF'
#!/usr/bin/bash
# one line per second: time MemAvailable SwapFree Shmem (kB) gtt_used vram_used (bytes) psi_full_us pgscan_direct pswpin pswpout
out=$1
while :; do
  m=$(awk '/^MemAvailable:/{a=$2} /^SwapFree:/{f=$2} /^Shmem:/{s=$2} END{print a, f, s}' /proc/meminfo)
  g=$(cat /sys/class/drm/card*/device/mem_info_gtt_used 2> /dev/null | head -1)
  v=$(cat /sys/class/drm/card*/device/mem_info_vram_used 2> /dev/null | head -1)
  p=$(awk '/^full/{sub("total=", "", $5); print $5}' /proc/pressure/memory 2> /dev/null)
  k=$(awk '/^pgscan_direct /{d=$2} /^pswpin /{i=$2} /^pswpout /{o=$2} END{print d, i, o}' /proc/vmstat)
  echo "$(date +%T.%N | cut -c1-12) $m $g $v $p $k" >> "$out"
  sleep 1
done
EOF
chmod 700 "$O/sampler.sh"
systemd-run --user --unit="$U" --collect /usr/bin/bash "$O/sampler.sh" "$O/host.txt" > /dev/null 2>&1 || { undo_pre; die "the sampler unit did not start"; }
say "sampler $U -> $O/host.txt"
# 4. the switch and the logout
sudo -n /usr/local/bin/bc5-session-select bc5play > /dev/null 2>&1 || { undo_pre; die "bc5-session-select bc5play was refused"; }
N0=$(wc -l < "$SL" 2> /dev/null || echo 0)
DBUS_SESSION_BUS_ADDRESS=$BUS gdbus call --session --dest org.kde.Shutdown --object-path /Shutdown --method org.kde.Shutdown.logout > /dev/null 2>&1 \
  || { undo_pre; die "the logout call failed"; }
say "logged out; waiting for the play session (mode $MODE, max $MAX s)"
# 5. wait: the start line, the end line, Plasma back
newlines() { tail -n +"$((N0 + 1))" "$SL" 2> /dev/null; }
t=0
until newlines | grep -q 'bc5-play-session: lean'; do
  sleep 1; t=$((t + 1))
  [ $t -ge 120 ] && { rm -f "$CMD" "$CFG/play-mode"; say "no play session start line after 120 s (the one-shot files removed): the greeter may be up; recover: sudo /usr/local/bin/bc5-session-select plasma; sudo systemctl restart plasmalogin"; systemctl --user stop "$U"; exit 1; }
done
say "the play session started: $(newlines | grep 'bc5-play-session: lean' | tail -1)"
t=0
until newlines | grep -q 'bc5-play-session: end'; do
  sleep 2; t=$((t + 2))
  [ $t -ge "$MAX" ] && { say "no end line after $MAX s: the run is still going or hung; the sampler keeps running ($U)"; exit 1; }
done
say "the play session ended: $(newlines | grep 'bc5-play-session: end' | tail -1)"
t=0
until pgrep -u "$(id -u)" -x plasmashell > /dev/null; do
  sleep 2; t=$((t + 2))
  [ $t -ge 120 ] && { say "Plasma is not back after 120 s: recover: sudo /usr/local/bin/bc5-session-select plasma; sudo systemctl restart plasmalogin"; break; }
done
systemctl --user stop "$U" 2> /dev/null
newlines > "$O/session.txt"
{
  echo "mode $MODE, command: $(tail -1 "$O/cmd.sh")"
  if [ -s "$O/host.txt" ]; then
    awk 'NR==1 || $2 < m {m=$2} $5 > g {g=$5} END{printf "host: lowest MemAvailable %.0f MiB, highest gtt_used %.0f MiB, %d samples\n", m/1024, g/1048576, NR}' "$O/host.txt"
  else
    echo "host: no samples ($O/host.txt is missing or empty)"
  fi
  cat "$O/session.txt"
} > "$O/summary.txt"
cat "$O/summary.txt"
say "done: $O"
