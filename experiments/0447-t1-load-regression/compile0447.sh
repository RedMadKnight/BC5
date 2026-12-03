#!/usr/bin/env bash
# BC5 exp 0447, LAPTOP side: send one commit's tools/ to the box and check and build bc5-mount from it
# (build0447.sh on the box: clippy -D warnings and the tests in the build container, the release binary with the host
# toolchain), then cargo fmt --check with the host toolchain's rustfmt. The binary is kept as
# ~/bc5-work/exp0447/bin/bc5-mount.<name>. Refuses when an emulator runs on the box (no compile beside a measured
# run); the whole box side runs under a hard time limit (lesson R79).
# usage: compile0447.sh <commit> <name>         (from the worktree's root)
set -u
C=$1; N=$2
case "$N" in *[!a-z0-9]* | "") echo "the name is lower-case letters and digits"; exit 1 ;; esac
timeout 25 ssh -o ConnectTimeout=12 bc250 "pgrep '^kyty_emulator' > /dev/null" && { echo "$N: an emulator runs on the box: not compiled"; exit 1; }
git archive "$C" tools | timeout 60 ssh -o ConnectTimeout=12 bc250 'rm -rf ~/bc5-work/exp0447/src && mkdir -p ~/bc5-work/exp0447/src && tar -xf - -C ~/bc5-work/exp0447/src && echo SENT' | grep -q SENT || { echo "$N: sending $C failed"; exit 1; }
# The box side goes to a file first: fed through stdin, the build's container hop swallowed the rest of it (11:00 run).
timeout 30 ssh -o ConnectTimeout=12 bc250 'cat > ~/bc5-work/exp0447/compile-box.sh' << 'EOF'
E=$HOME/bc5-work/exp0447
pgrep '^kyty_emulator' > /dev/null && { echo "$N: an emulator runs: not compiled"; exit 1; }
echo "== $N ($C) $(date +%T) boot $(cut -c1-8 /proc/sys/kernel/random/boot_id)"
timeout 800 bash "$E/build0447.sh" < /dev/null 2>&1 | grep -E 'binary|clippy-exit|test-exit|FAILED|panicked|^error|left:|right:' | head -40
. "$HOME/bc5-toolchain/env.sh"
cd "$E/src/tools" || exit 1
if cargo fmt --check -p bc5-mount > "$E/raw/fmt-$N.txt" 2>&1; then echo fmt-clean; else echo fmt-DIFFS; grep '^Diff in' "$E/raw/fmt-$N.txt" | sed 's/.*bc5-mount\///' | head; fi
cp -p "$E/bin/bc5-mount" "$E/bin/bc5-mount.$N"
echo "kept bin/bc5-mount.$N $(md5sum < "$E/bin/bc5-mount.$N" | cut -c1-8); words: AHEAD_PIECES $(strings -a "$E/bin/bc5-mount.$N" | grep -c BC5_MOUNT_AHEAD_PIECES), COLD_FETCH $(strings -a "$E/bin/bc5-mount.$N" | grep -c BC5_MOUNT_COLD_FETCH)"
pgrep -af "exp0447/target|build0447" | grep -v pgrep | head -3
EOF
timeout 900 ssh -o ConnectTimeout=20 -o ServerAliveInterval=30 bc250 "N=$N C=$C bash ~/bc5-work/exp0447/compile-box.sh < /dev/null"
