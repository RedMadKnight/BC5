#!/bin/bash
# BC5 exp 0451 (tag rw451): builds rw451 on the box with the host toolchain (no distrobox).
set -euo pipefail
cd "$(dirname "$0")"
. "$HOME/bc5-toolchain/env.sh"
SR="$BC5_TOOLCHAIN/sysroot/usr"
"$CC" -O2 -Wall -Wextra -Werror -std=c11 -D_GNU_SOURCE -isystem "$SR/include" -isystem "$SR/include/libdrm" \
  -o rw451 rw451.c -L"$SR/lib64" -ldrm_amdgpu -ldrm -Wl,-rpath-link,"$SR/lib64"
md5sum rw451.c rw451
