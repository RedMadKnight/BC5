# bake 0448a, parts: a t p. Source pins made by mkbake0448.sh; the binary pins (NEW_N, NEW_L, NEW_A) and the candidate
# directory come from the box's build of exactly these parts and are filled in before the swap.
PARTS="a t p"
OLD_T=5440a94c; NEW_T=424e40ba
OLD_D=d2c84495; NEW_D=c666fb63
P4=0b6a8b7b; PB=b43c9ded
TREE_PINS="src/libs/bc5LleAgc.cpp=b479b513=49237a33 src/libs/libAmpr.cpp=3deab521=07116e4d src/libs/audio.cpp=c589e48b=41ca502f src/libs/ajm/atrac9_decoder.h=402d5d10=3a76afd1 src/libs/libNpCppWebApi.cpp=4c85f07e=b61b1aeb src/bc5/switch_defaults.hpp=0a56895c=716a58d0 src/graphics/presentation/settingsOverlay.cpp=b7757f72=403f2915 "
BE_NEW="include/bc5/post_rule.hpp=49d9ca66"  # new files of the backend export, beside the swap script under be-new/
OLD_N=36e5233f; OLD_L=17cfa2a2; OLD_A=b5ae2c16
NEW_N=TO-FILL; NEW_L=TO-FILL; NEW_A=TO-FILL
CAND_DIR=TO-FILL  # the private build's directory name under ~/bc5-work/exp0448/d
