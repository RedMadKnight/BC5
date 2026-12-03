# BC5 exp 0442 (second-title check of 2026-11-23/24): derive run0442t.sh from exp 0438's run0438l.sh (7c6da668, main).
#   python3 -I mkrun0442t.py <run0438l.sh> <out run0442t.sh>
# The changes, each applied exactly once (the script stops otherwise):
#   - its own private directory ~/bc5-work/exp0442/t and lock/queue lines "exp 0442t";
#   - run0430f's guard back: no run on a boot with a GPU reset or ring timeout (R55/R60);
#   - the launcher is derived from $N/play-pkg-live.sh, the copy of the maintainer's LIVE ~/bc5-work/play-pkg.sh that
#     chain0442t.sh makes once (his file is only read; its md5 in $N/launcher.md5), not from exp 0412's frozen copy:
#     his word set as it is today; 5 lines changed (the two logs, the mount log, the working directory, the save directory)
#     and 2 added (the private input.cfg; the arm's overrides BC5_0442T_SET just before the emulator's loop, NAME=VAL
#     exported, NAME=- unset), checked by anchor and by diff size (14 +/- lines);
#   - no learned file in any form (nothing learned, 11-13/11-22): the LEARN lines and checks are gone;
#   - the input.cfg copy is the shared one as it is (RT always on since bake 1d: no RayTracing line);
#   - the emulator's environment is checked for every BC5_0442T_SET word (or its absence for NAME=-);
#   - screenshots (not with N_NOSHOT=1, the perf arms) with spectacle (t3s.sh's form) at each route key and at G+10, G+60, G+180, G+400 s into
#     ~/bc5-data/priv/second-title-screens/<tag>/ (mode 700, never in git);
#   - the summary names the journal so count0442t.sh can read it; the log's size at G is recorded (what came after it is mid-play).
import sys

src, out = sys.argv[1:3]
s = open(src, encoding="utf-8").read()


def rep(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit(f"mkrun0442t: [{a[:90]}] occurs {c} times, not {n}")
    s = s.replace(a, b)


rep("# BC5 exp 0438: derived by mkrun0438l.py", "# BC5 exp 0442t: derived by mkrun0442t.py from run0438l.sh 7c6da668 (see that script for every change).\n# BC5 exp 0438: derived by mkrun0438l.py")
rep("N=$W/exp0432/n;", "N=$W/exp0442/t;")
rep('"exp 0432 | private run', '"exp 0442t | private run')
rep('"exp 0432 | claimed:', '"exp 0442t | claimed:')
rep('"exp 0432 | released:', '"exp 0442t | released:')
rep("""pgrep '^kyty_emulator' > /dev/null && { echo "an emulator is running: not started"; exit 1; }
""", """pgrep '^kyty_emulator' > /dev/null && { echo "an emulator is running: not started"; exit 1; }
# exp 0442t, from run0430f.sh (the top session's rule of 2026-11-17 16:20, R55/R60): no run after a GPU reset or ring timeout.
if sudo -n dmesg 2> /dev/null | grep -E 'amdgpu [0-9a-f]{4}:[0-9a-f]{2}:' | grep -qiE 'ring .* timeout|reset (succeeded|failed)|GPU reset|device wedged'; then
  echo "a GPU reset or ring timeout since this boot (sudo dmesg): reboot the box first: not started"; exit 1
fi
""")
rep("BIN=${P_BIN:?the private binary}; LAUNCH_SRC=$X/play-pkg-0412.sh; LAUNCH=$N/play-pkg-0425f.sh; LEARN_SRC=$W/direct-learned-pkg.txt; LEARN=$N/direct-learned-pkg.txt",
    "BIN=${P_BIN:?the binary}; LAUNCH_SRC=$N/play-pkg-live.sh; LAUNCH=$N/play-pkg-0442t.sh  # exp 0442t: his live launcher's copy")
rep('[ -f "$LEARN_SRC" ] || LEARN_SRC=$W/direct-learned-none.txt\n', "")
rep('grep -qxF "$(m "$LAUNCH_SRC")  play-pkg-0412.sh" "$X/built.md5"', '[ "$(m "$LAUNCH_SRC")" = "$(cat "$N/launcher.md5" 2> /dev/null)" ]')
rep('the launcher is not the one in built.md5', 'the launcher copy is not the one in launcher.md5')
rep('[ -x "$X/wd0412.sh" ] && [ -f "$LEARN_SRC" ] && [ -d "$W/exp0330/wd" ] || { echo "no wd0412.sh, learned file or exp0330/wd: not started"; exit 1; }',
    '[ -x "$X/wd0412.sh" ] && [ -d "$W/exp0330/wd" ] || { echo "no wd0412.sh or exp0330/wd: not started"; exit 1; }')

a = s.index("# 1. The private input configuration")
b = s.index("eval \"SDD=")
s = s[:a] + r'''# 1. exp 0442t: the private input configuration, the shared input.cfg as it is (RT always on since bake 1d).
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
''' + s[b:]

rep('''  for w in "${WORDS[@]}" "${EXTRA[@]}" "KYTY_BC5_SAVEDATA_DIR=$SDD" "BC5_DIRECT_LEARNED=$LEARN" "KYTY_BC5_INPUT_CONFIG=$CFG"; do''',
    '''  for w in ${BC5_0442T_SET:-}; do case "$w" in *=-) envof "$EP" | grep -q "^${w%=-}=" && { ENDED="SETUP: the emulator's environment still has ${w%=-}"; break; } ;; *) envof "$EP" | grep -qxF -- "$w" || { ENDED="SETUP: the emulator's environment lacks $w (BC5_0442T_SET)"; break; } ;; esac; done
  for w in "${WORDS[@]}" "${EXTRA[@]}" "KYTY_BC5_SAVEDATA_DIR=$SDD" "KYTY_BC5_INPUT_CONFIG=$CFG"; do''')
rep('ENVS=("${WORDS[@]}" "${EXTRA[@]}" BC5_0412N_INPUT_CONFIG="$CFG"', 'ENVS=("${WORDS[@]}" "${EXTRA[@]}" BC5_0442T_SET="${BC5_0442T_SET:-}" BC5_0412N_INPUT_CONFIG="$CFG"')
rep('pgrep -f "exp0432/n/play-pkg-0425f.sh"', 'pgrep -f "exp0442/t/play-pkg-0442t.sh"')

# screenshots (t3s.sh's spectacle form), private
rep('''T0=$(date +%s); ENDED=""; WALKED=0
''', '''T0=$(date +%s); ENDED=""; WALKED=0
SH=$HOME/bc5-data/priv/second-title-screens/$TAG; mkdir -p "$SH" && chmod 700 "$HOME/bc5-data/priv/second-title-screens" "$SH"  # exp 0442t: private, never in git
shot() { [ "${N_NOSHOT:-0}" = 1 ] && return 0; XDG_RUNTIME_DIR=/run/user/$(id -u) WAYLAND_DISPLAY=$(ls -1 /run/user/$(id -u)/ | grep -m1 -E '^wayland-[0-9]+$') DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus timeout 10 spectacle -b -n -f -o "$SH/$1.png" > /dev/null 2>&1 && echo "$1 $(($(date +%s) - T0)) s" >> "$SH/shots.txt"; }
SHOTS="10 60 180 400"; SRS=-1
''')
rep('''  [ -n "$G" ] && [ "$NOW" -ge $((G + PLAY)) ] && break
''', '''  if [ "$RS" != "$SRS" ]; then SRS=$RS; shot "stage$RS-$(printf %03d "$NOW")s"; fi  # exp 0442t: the screen at each route step
  if [ -n "$G" ] && [ -n "$SHOTS" ] && [ "$NOW" -ge $((G + ${SHOTS%% *})) ]; then shot "G+$(printf %03d "${SHOTS%% *}")s"; case "$SHOTS" in *" "*) SHOTS=${SHOTS#* } ;; *) SHOTS="" ;; esac; fi
  [ -n "$G" ] && [ "$NOW" -ge $((G + PLAY)) ] && break
''')
rep('''  echo "emulator pid $EP exe $(readlink "/proc/$EP/exe") cwd $(readlink "/proc/$EP/cwd")" >> "$R/$TAG-start.txt"
''', '''  echo "emulator pid $EP exe $(readlink "/proc/$EP/exe") cwd $(readlink "/proc/$EP/cwd")" >> "$R/$TAG-start.txt"
  echo "pack word [$(envof "$EP" | grep -E '^(SHADPS4_SYSMODULES_PACK_DIR|BC5_SYSMODULES_PACK_DIR|BC5_REIMPL_[A-Z]*)=' | tr '\\n' ' ')]" >> "$R/$TAG-start.txt"  # exp 0442t
  envof "$EP" | grep -E '^(BC5_|KYTY_BC5_|SHADPS4_|MALLOC_)' | sort > "$R/$TAG-env.txt"  # exp 0442t: the emulator's whole word set
''')
rep('''  [ -n "$G" ] && [ "$NOW" -ge $((G + PLAY)) ] && break
''', '''  if [ -n "$G" ] && [ -z "${GLOG:-}" ]; then GLOG=$(stat -c %s "$LOG" 2> /dev/null || echo 0); echo "log bytes at G $GLOG" >> "$R/$TAG-start.txt"; fi  # exp 0442t: what the log holds from G on (s432 resizes mid-play)
  [ -n "$G" ] && [ "$NOW" -ge $((G + PLAY)) ] && break
''')
rep('[ -x "$X/wd0412.sh" ] && [ -d "$W/exp0330/wd" ] || { echo "no wd0412.sh or exp0330/wd: not started"; exit 1; }',
    '[ -x "$X/wd0412.sh" ] || { echo "no wd0412.sh: not started"; exit 1; }  # exp 0442t: exp0330/wd is archived (its top level held no links); the wd starts empty')
rep('  find "$WD30" -mindepth 1', '  [ ! -d "$WD30" ] || find "$WD30" -mindepth 1')
open(out, "w", encoding="utf-8", newline="\n").write(s)
print("run0442t.sh written")
