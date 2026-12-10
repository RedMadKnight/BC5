#!/bin/bash
# exp 0454: titles 1-3 through the lean shortcut's session on the c19 NORMAL build with the catcher words, stopped
# 120 s after the title presents (the first frame-log row), for the pc451 per-job post counts. Routes and paths as
# in the c14 four-title series (play-cmd-c14t1/2/3.sh); settings = the c14 session copy + the words file.
# usage: tnc19.sh <1|2|3> <words file>
S=$HOME/bc5-work/exp0454/sess; O=$HOME/bc5-data/priv/t$1/shots; L=$HOME/bc5-work/BOX-LOCK
N=$1; EXTRA=${2:?words file}; T=c19t$N; ST=$S/$T-status.txt; mkdir -p "$O"; : > "$ST"
EMU=$HOME/bc5-work/exp0451/d/priv451c19/normal/kyty_emulator
if pgrep -x gamescope-wl > /dev/null || pgrep "^kyty_emulator" > /dev/null; then echo "refused: a session or emulator runs" >> "$ST"; exit 1; fi
if [ -s "$L" ]; then echo "refused: lock $(cat "$L")" >> "$ST"; exit 1; fi
echo "exp0454 tnc19: title $N, c19 normal, session path, 120 s after the first frame | $(date '+%F %T')" > "$L"
{ cat "$S/bc5-run-c14.env"; echo "# exp 0454 tnc19: catcher words"; grep -v '^#' "$EXTRA" | grep -v '^$'; } > "$S/$T.env"
fusermount3 -uz "$HOME/bc5-data/mnt/pkg-play" 2> /dev/null
case $N in
1) X="SESS_PATH=\"\$(cat \$HOME/bc5-work/exp0454/t1-image.txt)\"" ;;
2) D=$S/t2run; X="SESS_PATH=/var/mnt/nas-bc5/game.pkg BC5_PKG_SCRIPT=$D/play-title-sess.sh KYTY_BC5_INPUT_CMD=$D/input.cmd KYTY_BC5_SAVEDATA_DIR=$D/wd/_SaveData-pkg-play" ;;
3) X="SESS_PATH=\"\$(cat \$HOME/bc5-work/exp0439/t3-game-dir.txt)\"" ;;
*) echo "title 1, 2 or 3" >> "$ST"; : > "$L"; exit 1 ;;
esac
cat > "$HOME/.config/bc5/play-cmd.sh" << EOF
#!/usr/bin/bash
export BC5_LEAN=0 SESS_TAG=$T SESS_SECS=600 SESS_EMU=$EMU SESS_ENV=$S/$T.env BC5_MOUNT_STATS=10 $X
exec /usr/bin/bash $S/sess-cmd.sh
EOF
rm -rf "$S/wl-$T"
gl() { journalctl -k -b | grep -cE "page fault|ring .* timeout|reset (failed|succeeded)|GPU reset"; }
g0=$(gl)
systemd-run --user --unit=e454-$T-switch --collect env DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$(id -u)/bus" bash "$HOME/bc5-work/play-switch.sh" lean > /dev/null 2>&1
n=0; until p=$(pgrep -o "^kyty_emulator"); do sleep 1; n=$((n+1)); [ $n -lt 240 ] || { echo "no emulator in 240 s" >> "$ST"; : > "$L"; exit 1; }; done
t0=$(( $(date +%s) - $(ps -o etimes= -p "$p") )); echo "start pid $p at $(date +%T)" >> "$ST"
shot() {
    local f=$O/$T-$1.png
    env XDG_RUNTIME_DIR="/run/user/$(id -u)" WAYLAND_DISPLAY=gamescope-0 GAMESCOPE_WAYLAND_DISPLAY=gamescope-0 timeout 10 gamescopectl screenshot "$f" > /dev/null 2>&1
    local k=0 z=-1; while [ $k -lt 20 ]; do sleep 1; k=$((k+1)); [ -s "$f" ] && [ "$(stat -c %s "$f")" = "$z" ] && break; [ -s "$f" ] && z=$(stat -c %s "$f"); done
    if [ -s "$f" ]; then echo "$(date +%T) shot $1: $(stat -c %s "$f") bytes, mean $(python3 -I -c "from PIL import Image, ImageStat; import sys; i=Image.open(sys.argv[1]).convert('L'); print('%.1f' % ImageStat.Stat(i).mean[0])" "$f" 2>&1)"
    else echo "$(date +%T) shot $1: nothing"; fi
}
rows() { local f; f=$(ls -t "$S/wl-$T"/*.csv 2> /dev/null | head -1); [ -n "$f" ] && echo $(( $(wc -l < "$f") - 3 )) || echo 0; }
first=""; shot60=""
while kill -0 "$p" 2> /dev/null; do
    now=$(date +%s); el=$((now - t0))
    if [ -z "$first" ] && [ "$(rows)" -gt 0 ]; then first=$now; echo "$(date +%T) first frame row at el $el s" >> "$ST"; fi
    if [ -n "$first" ]; then
        q=$((now - first))
        [ -z "$shot60" ] && [ "$q" -ge 60 ] && { shot60=1; shot "p60" >> "$ST"; }
        [ "$q" -ge 120 ] && { echo "$(date +%T) 120 s after the first frame (el $el, rows $(rows)): stopping" >> "$ST"; kill -TERM "$p"; break; }
    fi
    [ "$(gl)" = "$g0" ] || { echo "$(date +%T) GPU line at el $el s" >> "$ST"; shot "gpuline-t$el" >> "$ST"; break; }
    [ "$el" -ge 400 ] && { echo "$(date +%T) no first frame by 400 s" >> "$ST"; kill -TERM "$p"; break; }
    sleep 1
done
for _ in $(seq 1 30); do kill -0 "$p" 2> /dev/null || break; sleep 1; done
el=$(( $(date +%s) - t0 ))
kill -0 "$p" 2> /dev/null && echo "$(date +%T) emulator pid $p still there at el $el s" >> "$ST" || echo "$(date +%T) emulator pid $p gone at el $el s; frame rows $(rows)" >> "$ST"
sleep 20
echo "session: $(tail -1 "$HOME/.local/state/bc5/play-session.log" | grep -o 'gamescope exit [0-9]*'); mount left $(mount | grep -c pkg-play); GPU lines $(( $(gl) - g0 ))" >> "$ST"
fusermount3 -uz "$HOME/bc5-data/mnt/pkg-play" 2> /dev/null
grep -q "exp0454 tnc19" "$L" && : > "$L"; rm -f "$HOME/.local/state/bc5/play-cmd-running.sh"
echo "done $(date +%T)" >> "$ST"
