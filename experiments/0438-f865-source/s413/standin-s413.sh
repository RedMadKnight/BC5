#!/usr/bin/env bash
# BC5 exp 0438 s413: a laptop stand-in of the shared starter start0413g.sh, the box copy (2389300e) against the fixed one
# (mks413.py). Fake box tree under a temp HOME (BOX-LOCK, play-t1.sh, exp0330/wd), stub ls (the Wayland socket),
# pgrep (the fake emulator's pid file), distrobox (starts the fake emulator in the private working directory) and sudo
# (the kernel log, by mode); setsid (Git Bash has none) runs its command. The fake emulator is /usr/bin/sleep, so the
# "binary" (P_BIN, P_WANT) is sleep itself with its md5. No box, no GPU. Each case runs 20 s (the starter's minimum).
#   modes:  clean     every read works, no amdgpu line              -> PASS, kernel lines 0 (format checked below)
#           gpu       every read works, a ring timeout from read 3  -> "GPU: kernel amdgpu line at N s", kernel lines >= 1
#           failstart sudo fails from the first read                -> NOT STARTED, kernel lines UNREAD, nothing launched
#           failmid   reads 1-2 work, then fail                     -> "KERNEL LOG UNREAD at N s", kernel lines UNREAD
#           failend   reads work while the emulator lives, then fail-> "KERNEL LOG UNREAD at the end", kernel lines UNREAD
#           wrap      a full ring buffer (always the last 10 lines), a ring timeout from read 3 -> the GPU line is caught
#                     (the box copy counted lines and missed it: "PASS ... kernel lines 0")
#           notime    a kernel log without timestamps            -> NOT STARTED (no position), nothing launched
#   bash standin-s413.sh [old|new|both]
set -u
HERE=$(cd "$(dirname "$0")" && pwd); WHICH=${1:-both}; FAIL=0
EMU_MD5=$(md5sum < /usr/bin/sleep | cut -d' ' -f1)
one() { # one FILE MODE: prints the verdict line, the exit status, launched or not, the lock after
    local f=$1 mode=$2 D; D=$(mktemp -d)
    mkdir -p "$D/home/bc5-work/exp0413/n/raw" "$D/home/bc5-work/exp0330/wd" "$D/bin"
    printf '#!/usr/bin/env bash\nEMU=~/bc5-work/kytyplus-build/src/kyty_emulator\nLOG=~/bc5-work/play-last.log\ncd ~/bc5-work\n"$EMU"\n' > "$D/home/bc5-work/play-t1.sh"
    printf '#!/bin/sh\nexec "$@"\n' > "$D/bin/setsid"  # Git Bash has no setsid
    printf '#!/bin/sh\necho wayland-1\n' > "$D/bin/ls"
    cat > "$D/bin/pgrep" << EOF
#!/bin/sh
[ -s "$D/ep" ] && kill -0 "\$(cat "$D/ep")" 2> /dev/null && { cat "$D/ep"; exit 0; }
exit 1
EOF
    cat > "$D/bin/distrobox" << EOF
#!/bin/bash
echo launched >> "$D/launched"; cd "$D/home/bc5-work/exp0413/n/wda" || exit 1
/usr/bin/sleep 600 & echo \$! > "$D/ep"; wait
EOF
    cat > "$D/bin/sudo" << EOF
#!/bin/bash
n=\$(( \$(cat "$D/n" 2> /dev/null || echo 0) + 1 )); echo \$n > "$D/n"
case "$mode" in
  failstart) exit 1 ;;
  failmid) [ \$n -ge 3 ] && exit 1 ;;
  failend) [ -s "$D/ep" ] && ! kill -0 "\$(cat "$D/ep")" 2> /dev/null && exit 1 ;;
esac
[ "$mode" = notime ] && { echo "Linux version 7.3.4 (stand-in, printk.time=0)"; echo "amdgpu 0000:01:00.0: amdgpu: SMU is initialized"; exit 0; }
if [ "$mode" = wrap ]; then  # a full ring buffer: always the last 10 lines, so the line count never grows
  for i in \$(seq 1 10); do
    if [ \$n -ge 3 ] && [ \$i = 10 ]; then echo "[ \$((n + i)).000000] amdgpu 0000:01:00.0: amdgpu: ring gfx_0.0.0 timeout, signaled seq=1, emitted seq=2"
    else echo "[ \$((n + i)).000000] filler line \$i"; fi
  done; exit 0
fi
echo "[    1.0] Linux version 7.3.4 (stand-in)"
echo "[    2.0] amdgpu 0000:01:00.0: amdgpu: SMU is initialized"
[ "$mode" = gpu ] && [ \$n -ge 3 ] && echo "[  600.0] amdgpu 0000:01:00.0: amdgpu: ring gfx_0.0.0 timeout, signaled seq=1, emitted seq=2"
exit 0
EOF
    chmod +x "$D/bin/"*
    local out rc
    out=$(HOME="$D/home" PATH="$D/bin:$PATH" P_BIN=/usr/bin/sleep P_WANT=$EMU_MD5 bash "$f" t1 t1 20 2>&1); rc=$?
    [ -s "$D/ep" ] && kill "$(cat "$D/ep")" 2> /dev/null
    LAST=$(printf '%s\n' "$out" | tail -1); RC=$rc; LAUNCHED=$([ -s "$D/launched" ] && echo yes || echo no)
    LOCKAFTER=$(cat "$D/home/bc5-work/BOX-LOCK" 2> /dev/null); rm -rf "$D"
}
check() { # check LABEL PATTERN
    case "$LAST" in $2) echo "PASS $1: [$LAST] rc $RC launched $LAUNCHED lock after [$LOCKAFTER]" ;;
      *) echo "FAIL $1: [$LAST] rc $RC launched $LAUNCHED, want $2"; FAIL=1 ;; esac
    [ -z "$LOCKAFTER" ] || { echo "FAIL $1: the lock was not released"; FAIL=1; }
}
if [ "$WHICH" != new ]; then
    echo "== the box copy 2389300e (expected to show the bug: a failed read passes)"
    one "$HERE/start0413g.box.sh" failstart; echo "old failstart: [$LAST] rc $RC launched $LAUNCHED"
    one "$HERE/start0413g.box.sh" wrap; echo "old wrap (a ring timeout in a full ring buffer): [$LAST] rc $RC"
fi
if [ "$WHICH" != old ]; then
    echo "== the fixed copy"
    one "$HERE/start0413g.sh" clean
    check clean 't1 (t1) PASS: ran 20 s; RssAnon at the end * kB; kernel lines 0, crash lines 0'
    # the parsers' patterns (ab438o, armq438, the smokes, post0417b, chk0419*, smoke0425..0437, ab439ae)
    for p in '*PASS*"kernel lines 0"*' '*"PASS: ran 20 s"*"kernel lines 0, crash lines 0"*' '*"PASS: ran 20 s"*"crash lines 0"*'; do
        eval "case \"\$LAST\" in $p) echo \"PASS parser pattern $p matches the PASS line\" ;; *) echo \"FAIL parser pattern $p\"; FAIL=1 ;; esac"
    done
    one "$HERE/start0413g.sh" gpu;       check gpu 't1 (t1) GPU: kernel amdgpu line at * s; RssAnon at the end * kB; kernel lines [1-9]*, crash lines 0'
    one "$HERE/start0413g.sh" failstart; check failstart 't1 (t1) NOT STARTED: the kernel log could not be read*kernel lines UNREAD'
    [ "$LAUNCHED" = no ] || { echo "FAIL failstart: launched"; FAIL=1; }
    one "$HERE/start0413g.sh" failmid;   check failmid 't1 (t1) KERNEL LOG UNREAD at * s; RssAnon at the end * kB; kernel lines UNREAD, crash lines 0'
    one "$HERE/start0413g.sh" failend;   check failend 't1 (t1) KERNEL LOG UNREAD at the end; RssAnon at the end * kB; kernel lines UNREAD, crash lines 0'
    one "$HERE/start0413g.sh" wrap;      check wrap 't1 (t1) GPU: kernel amdgpu line at * s; RssAnon at the end * kB; kernel lines [1-9]*, crash lines 0'
    one "$HERE/start0413g.sh" notime;    check notime 't1 (t1) NOT STARTED: the kernel log has no timestamps*kernel lines UNREAD'
    [ "$LAUNCHED" = no ] || { echo "FAIL notime: launched"; FAIL=1; }
    [ "$FAIL" = 0 ] && echo "standin-s413: ALL PASS" || { echo "standin-s413: FAILED"; exit 1; }
fi
