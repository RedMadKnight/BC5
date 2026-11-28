#!/usr/bin/env bash
# BC5 exp 0439 (tag sb439, 11-27 night): the stand-in dry run of t3fix0439.sh's endings. Every outside program is a stub
# that writes one line to one log, in call order: lean-session.sh (stop, restore), the black box, the game's unit
# (systemd-run), notify-send, kdialog, the raise. Nothing of the box is touched; runs anywhere bash runs.
#   bash sbtest439.sh [path of t3fix0439.sh]    the endings: exit 0, exit 65, a fault record (exit 86), the game killed
#                                               by SIGSEGV, the launcher killed by SIGTERM, the lock refused after the stop
# PASS per ending: "restore" comes before every bb-trim, notify, kdialog line, and there is exactly one restore.
set -u
L=$(cd "$(dirname "$0")" && pwd)/t3fix0439.sh; L=${1:-$L}
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/e/k439" "$T/bin" "$T/faults"; LOG=$T/log; export SBLOG=$LOG
w() { printf '%s\n' "#!/usr/bin/env bash" "$2" > "$T/bin/$1"; chmod +x "$T/bin/$1"; }
w lean-session.sh 'echo "lean $1 owner=$2" >> "$SBLOG"; exit 0'
w notify-send 'echo "notify: ${*: -1}" >> "$SBLOG"'
w kdialog 'echo "kdialog shown (waits for a click)" >> "$SBLOG"; sleep 0.3'
w raise 'echo "raise kdialog pid $1" >> "$SBLOG"'
w setsid 'exec "$@"'
w bb 'echo "bb start" >> "$SBLOG"; trap "echo \"bb stop (trim follows)\" >> \"\$SBLOG\"; exit 0" TERM; while :; do sleep 0.1; done'
w run 'echo "game unit starts (mode $SBMODE)" >> "$SBLOG"; case $SBMODE in
  rc0) exit 0 ;; rc65) exit 65 ;; fault) mkdir -p "$SBF/20261128-000000"; exit 86 ;;
  segv) bash -c "kill -SEGV \$\$"; exit $? ;; term) kill -TERM "$PPID"; sleep 3; exit 0 ;; esac'
printf '%s\n' '#!/usr/bin/env bash' 'case $1 in lock) [ "${SBLOCKFAIL:-0}" = 1 ] && { echo "other 11-28 00:00 until 01:00" > "$SBLOCK"; exit 0; }; echo "exp0439 lock" > "$SBLOCK"; echo "lock taken" >> "$SBLOG" ;; unlock) rm -f "$SBLOCK"; echo "unlock" >> "$SBLOG" ;; esac' > "$T/e/e0439.sh"
echo /standin/game > "$T/e/t3-game-dir.txt"
fails=0
for m in rc0 rc65 fault segv term lockfail; do
    : > "$LOG"; rm -rf "$T/faults"/* "$T/lock"
    SBMODE=$m; SBLOCKFAIL=0; [ "$m" = lockfail ] && { SBMODE=rc0; SBLOCKFAIL=1; }
    env PATH="$T/bin:$PATH" SBMODE="$SBMODE" SBLOCKFAIL="$SBLOCKFAIL" SBF="$T/faults" SBLOCK="$T/lock" T3_STANDIN=1 T3_E="$T/e" \
        T3_LOCK="$T/lock" T3_FAULTS="$T/faults" T3_LEAN_SESSION="$T/bin/lean-session.sh" T3_KDIALOG=kdialog T3_NOTIFY=notify-send \
        T3_RUN=run T3_BB="$T/bin/bb" T3_RAISE=raise bash "$L" > "$T/out" 2>&1
    rc=$?
    echo "== ending $m (launcher rc $rc)"; nl -ba "$LOG" | sed 's/^/   /'
    r=$(grep -n '^lean restore' "$LOG" | head -1 | cut -d: -f1); n=$(grep -c '^lean restore' "$LOG")
    late=$(grep -n '^bb stop\|^notify\|^kdialog\|^raise' "$LOG" | head -1 | cut -d: -f1)
    if [ "$n" = 1 ] && { [ -z "$late" ] || [ "$r" -lt "$late" ]; }; then echo "   PASS: one restore, before the trim and every dialog"; else echo "   FAIL: restores $n, first at ${r:-none}, first trim/dialog at ${late:-none}"; fails=$((fails + 1)); fi
done
echo "sbtest439: $fails failed"
[ "$fails" = 0 ]
