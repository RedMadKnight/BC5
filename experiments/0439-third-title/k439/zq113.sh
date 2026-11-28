#!/usr/bin/env bash
# BC5 exp 0439 (tag ts113, 11-27): priv113's whole stock proof in one unit: build + censuses (zp113), then the exit proof
# (zx113): window close x3 and SIGTERM x3 with the drain forced on (PL_FORCE), window close x2 in the shortcut's stock config.
# Run: systemd-run --user --unit=x439q113 --collect -p RuntimeMaxSec=14400 --working-directory=$HOME/bc5-work/exp0439/k439 bash zq113.sh
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
bash zp113.sh > raw/zp113.out 2>&1
grep -q "^zp113: GPU lines 0" raw/zp113.out || { echo "zq113: zp113 did not end clean: no exit proof"; exit 1; }
bash zx113.sh stock 113 "c c c t t t" > raw/zx113a.out 2>&1
grep -q "GPU lines 0$" raw/zx113a.out || { echo "zq113: zx113a not clean: stop"; exit 1; }
ZX_NOFORCE=1 bash zx113.sh stock 113 "c c" > raw/zx113b.out 2>&1
echo "zq113: done $(date +%T)"
