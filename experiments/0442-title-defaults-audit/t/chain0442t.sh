#!/usr/bin/env bash
# BC5 exp 0442t: the second title's check after everything since 2026-11-21 (bakes 1c+1d, bakeR, bakeS, image 45.20261123),
# on the shared builds, for the night of 2026-11-23/24 (the top session's order). One unit, one run at a time:
#   systemd-run --user --unit=t442c$(date +%H%M) --working-directory=$HOME/bc5-work/exp0442/tkit \
#     env T_PKG=<game.pkg> K_RUN=<run0442t.sh md5-8> [T_END=03:45] [T_FROM=<arm>] [T_ARMS="<arm> ..."] bash chain0442t.sh
# Step 0 (once): refuses on a BOX-LOCK line, a running emulator or a GPU reset/timeout line on this boot; pins the shared
#   state (tree 8a9ed0cf, normal fd8e44e1, lean 1e47486a, archive ba25f31c); copies his LIVE ~/bc5-work/play-pkg.sh
#   (read only, never run) to $N/play-pkg-live.sh with its md5 (a later chain finds a changed live file and stops), and
#   records its diff against the repository copy; checks the saves, the 14:50 record and the package path.
# The arms (run0442t.sh each; RT always on; his launcher's word set; saves are private copies of read-only snapshots):
#   f1n f1l      function: normal and lean, his 09:46 scene (TITLE2-20261117-0946-play, slot 4), 240 s after G
#   p0l          a lean warm-up before the perf arms when they run apart (discarded, R74)
#   p1l p2l p3l  lean perf of record: the same scene, 300 s (exp 0438 Result 13's form; f1l is the warm-up)
#   s1l          only if a run regrew a job slot after G (s432): the scene with BC5_DIRECT_SLOT_PREALLOC=1024:1024
#                (exp 0432's no-build cure; compare over-50-ms frames and p99 with p1l-p3l)
#   h1n h1l      the automated fight test: exp 0425's named snapshot of 47aefd45, slot 4, the 14:50 record + walk, 900 s
#   a1n          item 4: BC5_DIRECT_FLIP_DEFER=1 (the menus' glyphs: screenshots at each route step), scene 240 s
#   a2n a3n a4n  item 4: AMM_PRT off (title rows off + unset), SHADOW_LABELS=0, GPU_CHECK_PRODUCT=0; fight 600 s each
#   a5n a6n a7n  next-bake rows: RING_DEPS, CROSS_RING_WAITS, TWO_RING_WAIT_MS unset (the code's default); fight 600 s
# Stops: at the first GPU kernel line (a run's CLASS KERNEL or a new amdgpu timeout/reset/fault line): "STOP GPU", the
#   top session reboots; no arm starts that cannot end by T_END (default 03:45). Each run ends with count0442t.sh.
set -u
export LC_ALL=C
W=$HOME/bc5-work; N=$W/exp0442/t; R=$N/raw; HERE=$(cd "$(dirname "$0")" && pwd); RUN=$HERE/run0442t.sh
SN=$W/kytyplus-build/src/kyty_emulator; SL=$W/kytyplus-build-lean/src/kyty_emulator; TREE=$HOME/src/KytyPlus; SA=$W/backend-ubuntu/libbc5_backend.a
P_TREE=8a9ed0cf; P_NORMAL=fd8e44e1; P_LEAN=1e47486a; P_ARCH=ba25f31c
SNAP=$HOME/bc5-data/saves/TITLE2-20261117-0946-play
mkdir -p "$R" || exit 1
exec > >(tee -a "$N/chain.out") 2>&1
say() { echo "$(date +%T) $*"; }
stop() { say "chain0442t STOP: $*"; exit "${2:-1}"; }
m8() { md5sum < "$1" 2> /dev/null | cut -c1-8; }
kgpu() { grep -i 'amdgpu' | grep -iE 'timeout|timed out|reset|fault|fail|error|hang|wedged' | grep -vE '[A-Za-z_][A-Za-z0-9_.]*\+0x[0-9a-f]+/0x[0-9a-f]+' | grep -v 'Unsupported screen format RA24'; }  # R54 (run0415i.sh)
gpu_lines() { sudo -n dmesg 2> /dev/null | kgpu | wc -l; }
END=$(date -d "${T_END:-03:45}" +%s); [ "$END" -lt "$(date +%s)" ] && END=$((END + 86400))
PKG=${T_PKG:?T_PKG=<the package path>}

# 0.
[ -s "$W/BOX-LOCK" ] && stop "BOX-LOCK holds a line: $(cat "$W/BOX-LOCK")"
pgrep '^kyty_emulator' > /dev/null && stop "an emulator runs"
G0=$(gpu_lines); sudo -n dmesg 2> /dev/null | kgpu | cut -c1-200 > "$R/boot-gpu-lines.txt"
sudo -n dmesg 2> /dev/null | grep -E 'amdgpu [0-9a-f]{4}:[0-9a-f]{2}:' | grep -qiE 'ring .* timeout|reset (succeeded|failed)|GPU reset|device wedged' && stop "a GPU reset or ring timeout on this boot: reboot first"
say "GPU kernel lines on this boot before the chain (R54 form): $G0$([ "$G0" = 0 ] || echo " (listed in raw/boot-gpu-lines.txt; only new ones stop the chain)")"
say "boot $(cut -c1-8 /proc/sys/kernel/random/boot_id) $(uptime -s), kernel $(uname -r), mesa $(rpm -q mesa-vulkan-drivers 2> /dev/null), end by $(date -d @"$END" +%T)"
sh="tree $(git -C "$TREE" diff --no-color f266548 | md5sum | cut -c1-8) normal $(m8 "$SN") lean $(m8 "$SL") archive $(m8 "$SA")"
say "shared: $sh"
[ "$sh" = "tree $P_TREE normal $P_NORMAL lean $P_LEAN archive $P_ARCH" ] || stop "the shared state is not the pinned one"
[ "$(m8 "$RUN")" = "${K_RUN:?K_RUN}" ] || stop "run0442t.sh is $(m8 "$RUN"), not $K_RUN"
[ -r "$PKG" ] && [ -s "$PKG" ] || stop "no package at $PKG"
say "package $PKG $(stat -c '%s bytes, %y' "$PKG" | cut -c1-40)${T_PKGMD5:+, md5 checked by the top session: $T_PKGMD5}"
[ -d "$SNAP/TITLE2" ] && [ ! -L "$SNAP" ] || stop "no $SNAP/TITLE2"
[ -d "$W/exp0425/saves-named/TITLE2" ] && [ -s "$W/exp0425/saves-named.sum" ] || stop "no exp 0425 named snapshot"
LIVE=$W/play-pkg.sh
if [ -e "$N/play-pkg-live.sh" ]; then
  [ "$(md5sum < "$LIVE" | cut -d' ' -f1)" = "$(cat "$N/launcher.md5")" ] || stop "his live play-pkg.sh changed since the copy ($(cat "$N/launcher.md5")): ask the top session"
else
  cp "$LIVE" "$N/play-pkg-live.sh" && chmod a-w "$N/play-pkg-live.sh" && md5sum < "$N/play-pkg-live.sh" | cut -d' ' -f1 > "$N/launcher.md5" || stop "the live launcher could not be copied"
fi
say "his live play-pkg.sh: $(cut -c1-8 "$N/launcher.md5") (copied; the repo copy is $(m8 "$HERE/play-pkg-repo.sh")); diff in raw/launcher-live-vs-repo.diff, $(diff "$HERE/play-pkg-repo.sh" "$N/play-pkg-live.sh" > "$R/launcher-live-vs-repo.diff"; grep -c '^[<>]' "$R/launcher-live-vs-repo.diff") lines"
grep -q 'BC5_PKG:-' "$N/play-pkg-live.sh" || stop "his live launcher does not take BC5_PKG: the package path cannot be given"
say "pack lines of his launcher: $(grep -n 'SYSMODULES_PACK_DIR' "$N/play-pkg-live.sh" | grep -v '^[0-9]*: *#' | cut -c1-110 | tr '\n' '|')"
[ -s "$W/bc5-pkg.env" ] && say "bc5-pkg.env (his, read by the launcher): $(grep -v '^#' "$W/bc5-pkg.env" | grep . | tr '\n' ' ')"
printf 'BC5_LEAN=0\nBC5_LOGS=1\nBC5_PKG=%s\n' "$PKG" > "$N/words-normal.txt"
printf 'BC5_LEAN=1\nBC5_LOGS=1\nBC5_PKG=%s\n' "$PKG" > "$N/words-lean.txt"
k=$(ls "$R"/t442*-start.txt 2> /dev/null | wc -l)

# The arms: name | build | kind | play s | overrides
ARMS="f1n|n|scene|240|
f1l|l|scene|240|
r1l|l|scene|240|BC5_REIMPL_AGC=0 BC5_REIMPL_AGCDRIVER=0 BC5_REIMPL_PSML=0
g1l|l|scene|240|BC5_DIRECT_SLOT_PREALLOC=8192:256
p0l|l|scene|300|
p1l|l|scene|300|
p2l|l|scene|300|
p3l|l|scene|300|
s1l|l|scene|300|BC5_DIRECT_SLOT_PREALLOC=1024:1024|ifresize
h1n|n|fight|900|
h1l|l|fight|900|
a1n|n|scene|240|BC5_DIRECT_FLIP_DEFER=1
a2n|n|fight|600|KYTY_BC5_TITLE_DEFAULTS=0 BC5_DIRECT_AMM_PRT=-
a3n|n|fight|600|BC5_DIRECT_SHADOW_LABELS=0
a4n|n|fight|600|BC5_DIRECT_GPU_CHECK_PRODUCT=0
a5n|n|fight|600|BC5_DIRECT_RING_DEPS=-
a6n|n|fight|600|BC5_DIRECT_CROSS_RING_WAITS=-
a7n|n|fight|600|BC5_DIRECT_TWO_RING_WAIT_MS=-"
started=${T_FROM:+0}; started=${started:-1}
if [ -n "${T_ARMS:-}" ]; then  # T_ARMS="<arm> ...": these arms in this order (the top session's order of the night)
  A2=""; for a in $T_ARMS; do l=$(grep "^$a|" <<< "$ARMS") || stop "no arm $a"; A2="$A2$l"$'
'; done; ARMS=${A2%$'
'}
fi
say "arms: $(cut -d'|' -f1 <<< "$ARMS" | tr '
' ' ')"
while IFS='|' read -r arm b kind play set cond; do
  if [ "${cond:-}" = ifresize ] && [ ! -s "$R/resize-seen.txt" ]; then say "arm $arm not run: no run regrew a job slot after G (s432)"; continue; fi
  [ "$started" = 1 ] || { [ "$arm" = "$T_FROM" ] && started=1 || continue; }
  est=$((play + 230))
  [ $(($(date +%s) + est)) -le "$END" ] || { say "arm $arm not started: it would end after $(date -d @"$END" +%T) (about $est s)"; continue; }
  [ -s "$W/BOX-LOCK" ] && stop "BOX-LOCK holds a foreign line before $arm: $(cat "$W/BOX-LOCK")"
  k=$((k + 1)); tag=t442$(printf %02d $k)$arm
  if [ "$b" = l ]; then bin=$SL; want=$(md5sum < "$SL" | cut -d' ' -f1); wf=$N/words-lean.txt
    if [ -n "${T_LEANBIN:-}" ]; then  # the bisect (top session, 11-24 00:00): another lean binary, through a link named kyty_emulator
      lw=$(md5sum < "$T_LEANBIN" | cut -d' ' -f1); lb=$N/bins/${lw:0:8}; mkdir -p "$lb" && ln -sfn "$T_LEANBIN" "$lb/kyty_emulator" || stop "no link for $T_LEANBIN"
      bin=$lb/kyty_emulator; want=$lw; say "lean binary for $arm: $T_LEANBIN (${lw:0:8})"
    fi
    T3=20; [ "$kind" = fight ] && T3=40
    LEANW="N_TIMED=1 N_T0=90 N_T1=8 N_T2=8 N_T3=$T3 N_MH=1 N_MHD=$((90 + 8 + 8 + T3 + play - 15)) N_LEANSESS=1"
  else bin=$SN; want=$(md5sum < "$SN" | cut -d' ' -f1); wf=$N/words-normal.txt; LEANW=""; fi
  if [ "$kind" = scene ]; then KW="N_SAVES=$SNAP N_SLOT=4 N_NOWALK=1"; else KW="N_SLOT=4 N_WALK_AFTER=1"; fi
  say "arm $arm: $tag, $b, $kind, play $play s, overrides [${set:-none}]"
  # shellcheck disable=SC2086
  NS1=0; case "$arm" in p*) NS1=1 ;; esac  # the perf arms take no screenshots
  env $KW $LEANW N_NOSHOT=$NS1 N_FUSE=0 N_NOWD=1 BC5_0442T_SET="$set" P_BIN="$bin" P_WANT="$want" P_WORDS="$wf" bash "$RUN" "$tag" "$arm" "$play" < /dev/null > "$R/$tag-run.out" 2>&1
  say "$(tail -1 "$R/$tag-run.out" | cut -c1-400)"
  bash "$HERE/count0442t.sh" "$tag" > /dev/null 2>&1; head -4 "$R/$tag-counts.txt" | sed 1d | cut -c1-200
  if grep -q 'CLASS KERNEL' "$R/$tag-summary.txt" 2> /dev/null || [ "$(gpu_lines)" -gt "$G0" ]; then
    stop "GPU: a kernel line after $tag ($(gpu_lines) lines): no more runs on this boot; the top session reboots" 2
  fi
  pgrep '^kyty_emulator' > /dev/null && stop "an emulator still runs after $tag"
  sleep 20
done <<< "$ARMS"
say "chain0442t done"
