# bake 0448f, the ten-ring layout of exp 0439's priv113 for every title, chosen at start (kit/BAKE-0448F.md). Source pins
# from the laptop's merge; NEW_T and the binary pins are filled in on the box before the swap: NEW_T from "swap0448f.sh
# newt" (the laptop's own reading: e514cc1d), the binaries from the build line of f4chain448.sh.
PARTS="tr448f + priv113"
OLD_T=c1472b2d; NEW_T=TO-FILL
OLD_D=c666fb63; NEW_D=fee7e3b7
P4=7b5cf4df
TREE_PINS="src/libs/bc5LleAgc.cpp=9102ff4e=2d2e28cb src/graphics/presentation/videoOut.cpp=91519858=ba131858 src/libs/libAmpr.cpp=07116e4d=81b28ae4 src/kernel/memory.cpp=7cc0b399=f1f0a72e src/graphics/presentation/window/window.cpp=ea5c54e1=ee925d6c src/libs/controller.cpp=25410a82=f0408c33 src/libs/libVideoDec2.cpp=3f9df834=a315ac6d src/libs/videoDec2Decoder.cpp=15b3456b=7697e23e"
TREE_NEW="src/bc5/f4p0439.hpp=a3c8251d src/bc5/pw0439.hpp=3b482094 src/bc5/sr0439b.hpp=f294f3fd src/bc5/sr0439c.hpp=bae0ebee src/bc5/tc0439.hpp=82404073 src/bc5/vf0439.hpp=6f589325"
BE_CHANGED="src/policy.cpp=e8541e0a=85aa4072 src/state_stack.cpp=62973685=9a6010af include/bc5/direct.hpp=77523d93=5dcd5164"
BE_NEW="include/bc5/cs0439.hpp=8c77f916 include/bc5/dk0439.hpp=565f3d80 include/bc5/pw0439.hpp=3b482094 include/bc5/sr0439c.hpp=bae0ebee"
OLD_N=e3094084; OLD_L=f9e1986a; OLD_A=cac4969b
NEW_N=TO-FILL; NEW_L=TO-FILL; NEW_A=TO-FILL
CAND_DIR=priv448f  # the private build's directory name under ~/bc5-work/exp0448/d
