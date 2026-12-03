#!/usr/bin/env bash
# BC5 exp 0442 bake 2 kit, laptop side: makes the kit directory from ONE commit of the repo (nothing from the work tree).
#   mkkit2.sh <commit> <empty out dir>
# The kit:
#   pins2.inc build2.sh test2.sh swap2.sh undo2.sh dry2.sh units2.py PLAN.md   this directory at <commit>
#   build0438.py                     experiments/0438-f865-source/build0438.py (3fe0aaca)
#   0003-bc5-bake2-candidate.patch   ../0003 (6316b7ff)
#   be/                              the backend files the bake changes or adds (BE_FILES, BE_ADD in pins2.inc)
#   backend.tar                      the commit's whole backend/ (test2.sh's real Catch2 run builds it as it is)
#   k439/                            exp 0439's det tests (branch exp/0439-third-title at K439_COMMIT)
#   MANIFEST.md5                     md5 of every file above
# Then, on the top session's GO only: scp the directory to ~/bc5-work/exp0442/bake2kit on the box.
set -euo pipefail
C=${1:?commit}; OUT=${2:?out dir}
REPO=$(git rev-parse --show-toplevel); K439_COMMIT=093f16ce
[ -d "$OUT" ] && [ -z "$(ls -A "$OUT")" ] || { echo "mkkit2: $OUT must be an empty directory" >&2; exit 2; }
g() { git -C "$REPO" -c core.autocrlf=false show "$C:$1"; }
D=experiments/0442-title-defaults-audit/bake2
for f in pins2.inc build2.sh test2.sh swap2.sh undo2.sh dry2.sh units2.py PLAN.md; do g "$D/kit/$f" > "$OUT/$f"; done
g experiments/0438-f865-source/build0438.py > "$OUT/build0438.py"
g "$D/0003-bc5-bake2-candidate.patch" > "$OUT/0003-bc5-bake2-candidate.patch"
. "$OUT/pins2.inc"
for e in $BE_FILES $BE_ADD; do p=${e%%:*}; mkdir -p "$OUT/be/$(dirname "$p")"; g "backend/$p" > "$OUT/be/$p"; done
git -C "$REPO" -c core.autocrlf=false archive --format=tar "$C" backend > "$OUT/backend.tar"
mkdir -p "$OUT/k439"
for f in $K439_FILES; do
  git -C "$REPO" -c core.autocrlf=false show "$K439_COMMIT:experiments/0439-third-title/k439/$f" > "$OUT/k439/$f"
done
m8() { md5sum < "$1" | cut -c1-8; }
[ "$(m8 "$OUT/build0438.py")" = "$K_PY" ] || { echo "mkkit2: build0438.py is not $K_PY" >&2; exit 2; }
[ "$(m8 "$OUT/0003-bc5-bake2-candidate.patch")" = "$P_0003" ] || { echo "mkkit2: 0003 is not $P_0003" >&2; exit 2; }
for e in $BE_FILES; do IFS=: read -r p o n <<< "$e"; [ "$(m8 "$OUT/be/$p")" = "$n" ] || { echo "mkkit2: be/$p is $(m8 "$OUT/be/$p"), not $n" >&2; exit 2; }; done
for e in $BE_ADD; do IFS=: read -r p n <<< "$e"; [ "$(m8 "$OUT/be/$p")" = "$n" ] || { echo "mkkit2: be/$p is $(m8 "$OUT/be/$p"), not $n" >&2; exit 2; }; done
grep -q $'\r' "$OUT/build2.sh" "$OUT/test2.sh" "$OUT/swap2.sh" "$OUT/undo2.sh" "$OUT/dry2.sh" "$OUT/pins2.inc" && { echo "mkkit2: a script has CR" >&2; exit 2; }
(cd "$OUT" && find . -type f ! -name MANIFEST.md5 | sort | xargs md5sum) > "$OUT/MANIFEST.md5"
echo "mkkit2: kit from $(git -C "$REPO" rev-parse "$C") in $OUT, manifest $(m8 "$OUT/MANIFEST.md5"), $(wc -l < "$OUT/MANIFEST.md5") files"
