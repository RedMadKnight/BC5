# bake 0448f (r) (tags fz448, mg448, pl448r1, sr448, th448, rs448) = (l) + r1 + r3 + the catcher, on the shared builds of
# the (k) swap (2026-12-03 00:50:44). Two tree files change: the unit (0af37a7e -> 14321fd4, made by mkl448.py then
# mkr448.py unit) and libAmpr.cpp (made by mkr448.py ampr from the tree's own: fill in the "in" and the output md5 it
# prints). The export is not touched. NEW_T is printed by the swap (fill it in to have it checked); NEW_N, NEW_L, NEW_A
# come from the box's B1 build of this kit (frchain.sh, F4448_BUILD_ONLY=1, in d/priv448fr).
PARTS="(k) + fz448 + mg448 + pl448r1 + sr448 + th448 + rs448 + ic448 + eo448 + fw448 + nb448 + fh448 + fc448 + fs448 + fm448 + lc448 + lw448 + zw448 + pf448 + ip448 + pm448 + rl448 + lf448 + ev448 + od448 + ki448 + rp448 + fo448 + vc448 + nr448"
OLD_T=6b8f5a1c; NEW_T=TO-FILL
OLD_D=9feb714c
TREE_PINS="src/libs/bc5LleAgc.cpp=0af37a7e=14321fd4 src/libs/libAmpr.cpp=81b28ae4=23d160b2"
BE_CHANGED="src/direct.cpp=9feb714c=449b8bc8 src/policy.cpp=06922dd8=47882e86 include/bc5/direct.hpp=296772c3=dcf5184f"
OLD_N=b6edb8c1; OLD_L=0546b34d; OLD_A=94c6b49c
NEW_N=TO-FILL; NEW_L=TO-FILL; NEW_A=TO-FILL
CAND_DIR=priv448frt  # the private build's directory name under ~/bc5-work/exp0448/d
