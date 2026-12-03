#!/usr/bin/env bash
# BC5 exp 0438: laptop test of the R60 guard's reset count (Codex's review, 2026-11-22: a failed `sudo -n dmesg` read
# printed nothing, `grep -c` counted 0, and the runner took a boot it never read as clean). For each of the five runners
# the `resets` function is cut out of the script itself and run against a stub sudo in three cases:
#   fail   sudo exits 1 with no output        -> "unread", rc 2 (the runner refuses: not "0")
#   empty  sudo exits 0 with no output        -> "unread", rc 2
#   clean  a dmesg without amdgpu reset lines -> "0", rc 0
#   reset  a dmesg with one ring timeout and one reset succeeded line -> "2", rc 0
# and r60gate (the start gate: rc 0 clean, rc 3 "unknown boot" on a failed or empty read, rc 4 on resets) and r60mid
# (the mid-chain compare: rc 3 when either read failed, also two failed reads; rc 4 when the count changed).
# No box, no GPU.   bash q438/test-r60guard.sh
set -u
HERE=$(cd "$(dirname "$0")/.." && pwd); D=$(mktemp -d); mkdir -p "$D/bin"; FAIL=0
printf '[    1.0] Linux version 7.3.4\n[    2.0] amdgpu 0000:01:00.0: amdgpu: SMU is initialized\n' > "$D/clean.txt"
{ cat "$D/clean.txt"; printf '[  600.0] amdgpu 0000:01:00.0: amdgpu: ring gfx_0.0.0 timeout, signaled seq=1, emitted seq=2\n'
  printf '[  601.0] amdgpu 0000:01:00.0: amdgpu: Ring gfx_0.0.0 reset succeeded\n'; } > "$D/reset.txt"
stub() { case "$1" in
    fail) printf '#!/bin/sh\nexit 1\n' ;;
    empty) printf '#!/bin/sh\nexit 0\n' ;;
    *) printf '#!/bin/sh\ncat "%s"\n' "$D/$1.txt" ;;
  esac > "$D/bin/sudo"; chmod +x "$D/bin/sudo"; }
for f in r438o/ab438o.sh q438/armq438.sh bake438b/smoke0438ks.sh bake438b/smoke0438bs.sh r438o/bake/smoke0438os.sh; do
    fn=$(grep -m1 '^resets() {' "$HERE/$f") && gt=$(grep -m1 '^r60gate() {' "$HERE/$f") && md=$(grep -m1 '^r60mid() {' "$HERE/$f")         || { echo "FAIL $f: no resets() / r60gate() / r60mid() line"; FAIL=1; continue; }
    for c in fail:unread:2 empty:unread:2 clean:0:0 reset:2:0; do   # the count itself
        IFS=: read -r k want wrc <<< "$c"; stub "$k"
        got=$(PATH="$D/bin:$PATH" bash -c "set -u; $fn; resets"); rc=$?
        if [ "$got" = "$want" ] && [ "$rc" = "$wrc" ]; then echo "PASS $f count $k: [$got] rc $rc"
        else echo "FAIL $f count $k: [$got] rc $rc, want [$want] rc $wrc"; FAIL=1; fi
    done
    for c in "fail:3:unknown boot" "empty:3:unknown boot" "clean:0:" "reset:4:2 GPU reset"; do   # the start gate
        IFS=: read -r k wrc wmsg <<< "$c"; stub "$k"
        got=$(PATH="$D/bin:$PATH" bash -c "set -u; $fn; $gt; r60gate test"); rc=$?
        if [ "$rc" = "$wrc" ] && { [ -z "$wmsg" ] && [ -z "$got" ] || [ -n "$wmsg" ] && [[ "$got" == *"$wmsg"* ]]; }; then echo "PASS $f gate $k: rc $rc [$got]"
        else echo "FAIL $f gate $k: rc $rc [$got], want rc $wrc with [$wmsg]"; FAIL=1; fi
    done
    for c in unread/unread:3 0/unread:3 unread/0:3 0/0:0 0/2:4; do   # the mid-chain compare (armq438's before/after)
        IFS=: read -r pr wrc <<< "$c"; got=$(bash -c "set -u; $md; r60mid ${pr%/*} ${pr#*/}"); rc=$?
        if [ "$rc" = "$wrc" ]; then echo "PASS $f mid $pr: rc $rc [$got]"; else echo "FAIL $f mid $pr: rc $rc [$got], want rc $wrc"; FAIL=1; fi
    done
done
rm -rf "$D"; [ "$FAIL" = 0 ] && echo "test-r60guard: ALL PASS" || { echo "test-r60guard: FAILED"; exit 1; }
