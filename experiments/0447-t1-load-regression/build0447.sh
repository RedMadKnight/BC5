#!/usr/bin/env bash
# BC5 exp 0447 (box side): check and build the private bc5-mount from ~/bc5-work/exp0447/src/tools (a copy of the
# branch's tools/): clippy and the tests in the ubuntu container (its cargo has the dev dependencies cached), the
# release binary with the host toolchain (it runs on the host), copied to ~/bc5-work/exp0447/bin/bc5-mount.
# rustfmt exists in neither place: `cargo fmt --check` is NOT run here.
set -u
E=$HOME/bc5-work/exp0447
distrobox enter ubuntu -- bash -lc "export PATH=\$HOME/.cargo/bin:\$PATH; export CARGO_TARGET_DIR=\$HOME/bc5-work/exp0447/target-box; cd \$HOME/bc5-work/exp0447/src/tools && (nice -n 19 cargo clippy --offline -p bc5-mount --all-targets -- -D warnings 2>&1 | tail -1; echo clippy-exit \${PIPESTATUS[0]}); (nice -n 19 cargo test --offline -p bc5-mount 2>&1 | grep -E '^test result|FAILED|panicked' | head -12; echo test-exit \${PIPESTATUS[0]})" 2>&1 | grep -v 'OK \]\|Container Setup\|^.\[0m$\|^$'
. "$HOME/bc5-toolchain/env.sh"
export CARGO_TARGET_DIR=$E/target
cd "$E/src/tools" && nice -n 19 cargo build --offline --release -p bc5-mount 2>&1 | tail -1
mkdir -p "$E/bin" && cp -p "$CARGO_TARGET_DIR/release/bc5-mount" "$E/bin/bc5-mount"
echo "binary $(md5sum < "$E/bin/bc5-mount" | cut -c1-8); source $(find bc5-mount/src bc5-mount/tests -name '*.rs' | sort | xargs cat | md5sum | cut -c1-8)"
