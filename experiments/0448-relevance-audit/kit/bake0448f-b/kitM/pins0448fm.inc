# bake 0448f (m) (tags fz448, mg448, dm448) = (l) + dm448, on the shared builds of the (k) swap (2026-12-03 00:50:44):
# the KytyPlus unit (no forced pass for mapped chunks, no BO merge while busy) and the backend's direct.cpp (in mode 4 the
# kept unmaps wait for an idle moment, within 64 MiB and 2 s). OLD_D is the export's direct.cpp before the swap; the swap
# checks BE_CHANGED after the copy. NEW_T is printed by the swap (fill it in to have it checked); NEW_N, NEW_L, NEW_A come
# from the box's B1 build of this kit (fmchain.sh, F4448_BUILD_ONLY=1, in d/priv448fm).
PARTS="(k) + fz448 + mg448 + dm448"
OLD_T=6b8f5a1c; NEW_T=TO-FILL
OLD_D=9feb714c
TREE_PINS="src/libs/bc5LleAgc.cpp=0af37a7e=39fb0597"
BE_CHANGED="src/direct.cpp=9feb714c=22ad1138"
OLD_N=b6edb8c1; OLD_L=0546b34d; OLD_A=94c6b49c
NEW_N=TO-FILL; NEW_L=TO-FILL; NEW_A=TO-FILL
CAND_DIR=priv448fm  # the private build's directory name under ~/bc5-work/exp0448/d
