#!/usr/bin/env bash
# BC5 exp 0439 (tag e439, 11-26 evening): the priv93 kit dry run on the stage-1 tree (prep439e + the CS chain + qk439),
# no compile (CS_KIT_ONLY=1). File work only, in exp0439/d2; nice 19.
set -u
cd "$HOME/bc5-work/exp0439/k439" || exit 1
nice -n 19 env CS_PREP=e CS_KIT_ONLY=1 B3_BESIDE=1 CS_HOST=1 CS_BUILD_BESIDE=1 CS_ARMS=XX CS_PRIV=93 CS_CLEAN=0 CS_DEADLINE=$(( $(date +%s) + 3600 )) \
    CS_VZ=1 CS_MG=1 CS_GV=1 CS_VT=1 CS_FL=1 CS_FO=1 CS_XQ=1 CS_XH=1 CS_WL=1 CS_EF=1 CS_VO=1 CS_EW=1 CS_EW2=1 \
    CS_EW3=1 CS_P443=1 CS_XW=1 CS_DT=1 CS_K6=1 CS_TG=1 CS_UC=1 CS_PM=1 CS_LP=1 CS_PQ=1 CS_SH=1 CS_QK=1 bash slot439cs.sh > raw/slot439k93.txt 2>&1
echo "zk93: rc $?"; tail -6 raw/slot439k93.txt | cut -c1-250; cat cs-prep.txt | grep -v "^new:\|^be:" | tail -8
