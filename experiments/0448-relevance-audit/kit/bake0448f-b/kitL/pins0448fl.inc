# bake 0448f (l) (tags fz448, mg448), an increment on the shared builds of the (k) swap (2026-12-03 00:50:44): only the
# KytyPlus unit changes (no forced pass for mapped chunks, no BO merge while GPU work is in flight). The export is not
# touched; OLD_D is checked before and after. NEW_T is printed by the swap (fill it in to have it checked); NEW_N,
# NEW_L, NEW_A come from the box's B1 build of this kit (flchain.sh, F4448_BUILD_ONLY=1, in d/priv448fl).
PARTS="(k) + fz448 + mg448"
OLD_T=6b8f5a1c; NEW_T=TO-FILL
OLD_D=9feb714c
TREE_PINS="src/libs/bc5LleAgc.cpp=0af37a7e=39fb0597"
BE_CHANGED=""
OLD_N=b6edb8c1; OLD_L=0546b34d; OLD_A=94c6b49c
NEW_N=TO-FILL; NEW_L=TO-FILL; NEW_A=TO-FILL
CAND_DIR=priv448fl  # the private build's directory name under ~/bc5-work/exp0448/d
