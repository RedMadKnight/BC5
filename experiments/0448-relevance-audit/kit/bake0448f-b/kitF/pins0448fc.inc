# bake 0448f (c), build F after the 0448f swap: patch 0008 (0008-bc5-bake0448f-c.patch) over the shared tree of the 15:24
# swap (build F at a741afe3: unit b2d352b5, export direct.cpp 2fb13fe4), with xq448 (off unless BC5_0448_XQ_WRITER=1)
# and pl448 (BC5_0448_PL_NOSHARE, on unless "0"); then (d): pl448f (an unplaceable acb held in its own queue, bc5-ring serves
# the others), cq448d (one completion queue by default, BC5_0448_CQ_ONE=0 splits), va448d (VA_DEFER=4 pinned default) and,
# in the backend, va448s (PRT ranges cleared when nothing is in flight, BC5_0448_PRT_SWEEP) and rd448. Source pins from the laptop (mkpatch.py, applied back to a741afe3's
# files); the OLD_* pins are the shared state after the 0448f swap as the top read it; NEW_T is filled in on the box from
# "swap0448fc.sh newt"; the binary pins come from the box's B1 build of this kit.
PARTS="tr448f + priv113 + faithful parts 1-8 (F) + ln448b + xq448 + pl448 + rd448 + pl448f + cq448d + va448d/va448s + pl448f2 + pl448r + pl448e + pl448g + qk448 + ex448d + cy448 + rm448"
OLD_T=1f21fe6a; NEW_T=TO-FILL
OLD_D=2fb13fe4; NEW_D=9feb714c
P4=368f4f44
TREE_PINS="src/libs/bc5LleAgc.cpp=b2d352b5=0af37a7e src/graphics/presentation/videoOut.cpp=8397ec88=64dbbe93"
TREE_NEW=""
BE_CHANGED="include/bc5/direct.hpp=5dcd5164=296772c3 src/policy.cpp=85aa4072=06922dd8"
BE_NEW=""
OLD_N=84f2be84; OLD_L=48312b22; OLD_A=d1fde6b6
NEW_N=TO-FILL; NEW_L=TO-FILL; NEW_A=TO-FILL
CAND_DIR=priv448fb  # the private build's directory name under ~/bc5-work/exp0448/d
