#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Compares the two backend archives object by object (experiment 0448): the normal one and the lean one
# (-DBC5_LEAN=ON). Reads only; prints the objects that differ and, as its last line, the count.
#   backend-kinds-check.sh <normal build dir> <lean build dir>
# While nothing in the backend is under the lean guard, exactly one object may differ: backend_kind.cpp.o,
# the unit that names the archive's kind. That is the proof that the second archive is plumbing only. Once
# diagnostics are guarded, the list is the list of units the guard reaches.
# Exit 0 when the comparison could be made (also when objects differ), 2 when it could not.
set -u
A=${1:?the normal build directory}
B=${2:?the lean build directory}
for d in "$A" "$B"; do
  [ -f "$d/libbc5_backend.a" ] || { echo "backend-kinds-check: no libbc5_backend.a in $d" >&2; exit 2; }
done
la=$(ar t "$A/libbc5_backend.a" | sort)
lb=$(ar t "$B/libbc5_backend.a" | sort)
[ "$la" = "$lb" ] || { echo "backend-kinds-check: the two archives do not hold the same members" >&2; exit 2; }
ta=$(mktemp -d) && tb=$(mktemp -d) || exit 2
trap 'rm -rf "$ta" "$tb"' EXIT
(cd "$ta" && ar x "$A/libbc5_backend.a") && (cd "$tb" && ar x "$B/libbc5_backend.a") || exit 2
n=0; same=0; names=
for o in $la; do
  if cmp -s "$ta/$o" "$tb/$o"; then same=$((same + 1)); else n=$((n + 1)); names="$names $o"; echo "differs: $o"; fi
done
for k in normal lean; do
  if [ "$k" = normal ]; then d=$A; else d=$B; fi
  nm --defined-only "$d/libbc5_backend.a" 2>/dev/null | grep -q " bc5_backend_kind_$k\$" \
    || echo "backend-kinds-check: $d does not define bc5_backend_kind_$k" >&2
done
echo "$n of $((n + same)) objects differ:${names:- none}"
