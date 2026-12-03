#!/usr/bin/env bash
# BC5 exp 0442, bake 2 candidate: the tree. Applies main's 0001 (d45618c6) and 0002 (b54b7928), which give the shared tree
# 8a9ed0cf, then this directory's 0003 (the bake-2 candidate). The backend is this branch's backend/ as it is.
#   mkbake2.sh <empty dir> <KytyPlus checkout at f266548> <bc5 repo checkout on exp/0442-title-defaults-audit>
# Read-only on both checkouts; the tree is made by git archive into <empty dir>.
set -euo pipefail
OUT=${1:?out dir}; KP=${2:?KytyPlus checkout}; REPO=${3:?bc5 repo}
[ -d "$OUT" ] && [ -z "$(ls -A "$OUT")" ] || { echo "mkbake2: $OUT must be an empty directory" >&2; exit 2; }
P=$REPO/backend/kytyplus-patches; B=$REPO/experiments/0442-title-defaults-audit/bake2
m() { md5sum "$1" | cut -c1-8; }
[ "$(m "$P/0001-bc5-lle-agc.patch")" = d45618c6 ] || { echo "mkbake2: 0001 is not d45618c6" >&2; exit 2; }
[ "$(m "$P/0002-bc5-reimpl-agc-psml.patch")" = b54b7928 ] || { echo "mkbake2: 0002 is not b54b7928" >&2; exit 2; }
git -C "$KP" -c core.autocrlf=false archive f266548 | tar xf - -C "$OUT"
cd "$OUT"
git init -q && git config core.autocrlf false
git add -A && git -c user.name=bc5 -c user.email=bc5@localhost commit -qm f266548 && git tag base
git apply "$P/0001-bc5-lle-agc.patch" && git apply "$P/0002-bc5-reimpl-agc-psml.patch"
git add -A && git -c user.name=bc5 -c user.email=bc5@localhost commit -qm 8a9ed0cf
T=$(git diff base HEAD | md5sum | cut -c1-8)
[ "$T" = 8a9ed0cf ] || { echo "mkbake2: the shared tree diff is $T, not 8a9ed0cf" >&2; exit 2; }
git apply "$B/0003-bc5-bake2-candidate.patch"
git add -A && git -c user.name=bc5 -c user.email=bc5@localhost commit -qm bake2
echo "mkbake2: tree diff $(git diff base HEAD | md5sum | cut -c1-8) (0001+0002 = 8a9ed0cf, then 0003 $(m "$B/0003-bc5-bake2-candidate.patch"))"
