#!/bin/bash
# exp 0454 c8 (2026-12-09): pin the candidate's binaries for run454e.sh's kinds z (normal) and w (lean): exp 0451's
# priv451c12 build copied to ~/bc5-work/exp0454/c8 (so a later 0451 build cannot change them under a series), md5 kept.
set -eu
X=$HOME/bc5-work/exp0451; U=$X/d/priv451c12; C=$HOME/bc5-work/exp0454/c8
grep -q "^build451 done: $U" "$X/build-c12.out" || { echo "pin8: build-c12.out has no 'build451 done'"; exit 1; }
for v in normal lean; do [ -x "$U/$v/kyty_emulator" ] || { echo "pin8: no $U/$v/kyty_emulator"; exit 1; }; done
mkdir -p "$C"
for v in normal lean; do
    cp "$U/$v/kyty_emulator" "$C/kyty_emulator-$v.new" && mv "$C/kyty_emulator-$v.new" "$C/kyty_emulator-$v"
    md5sum < "$C/kyty_emulator-$v" | cut -c1-8 > "$C/$v.md5"
done
echo "pin8: unit $(md5sum < "$U/src/kyty/src/libs/bc5LleAgc.cpp" | cut -c1-8), archive $(md5sum < "$U/be/out/libbc5_backend.a" | cut -c1-8), normal $(cat "$C/normal.md5"), lean $(cat "$C/lean.md5")"
