# BC5 exp 0442 bake 2 kit: the pins (sourced by every script of the kit). Laptop-read on 2026-11-24 from the repo and from
# the tree mkbake2.sh makes; the shared state is bakeS (F916 + bakeS, docs/HANDOFF.md of 2026-11-23 16:44).
# the shared state today
P_PATCH=8a9ed0cf; P_NORMAL=fd8e44e1; P_LEAN=1e47486a; P_ARCH=ba25f31c
# the candidate
P_0003=6316b7ff; P_TREE_NEW=748f15c2; K_PY=3fe0aaca
# TREE_FILES: <tree path>:<old md5>:<new md5> (0003 edits them); TREE_ADD: <tree path>:<new md5> (0003 adds them)
TREE_FILES="src/bc5/switch_defaults.hpp:7af89ba1:24f28ef3 src/graphics/presentation/videoOut.cpp:6785425e:11f5e977 src/graphics/presentation/window/window.cpp:ea5c54e1:ccacdd5f src/libs/ajm.cpp:971b3d66:44e01c8b src/libs/ajm/atrac9_decoder.h:c2f248cb:402d5d10 src/libs/bc5LleAgc.cpp:ea564dbd:f1fef0db"
TREE_ADD="src/bc5/cw0439.hpp:9f1436d3 src/bc5/dc0439.hpp:c05cca6d src/bc5/dm0439.hpp:f2bf23e1 src/bc5/fp0439.hpp:9594ccf0"
# the emulator units the private build recompiles: 0003's units, and the units that include a header 0003 edits
# (switch_defaults.hpp, atrac9_decoder.h) or a backend header the bake edits; build2.sh checks this list against
# `ninja -t deps` of both shared builds and stops on any difference
EMU_UNITS="src/libs/bc5LleAgc.cpp src/graphics/presentation/videoOut.cpp src/graphics/presentation/window/window.cpp src/libs/ajm.cpp src/main.cpp src/kernel/pthread.cpp src/libs/libAmpr.cpp"
EMU_UNCHANGED="src/main.cpp:6b8e4411 src/kernel/pthread.cpp:f1ff5b6e src/libs/libAmpr.cpp:3deab521"
EMU_HEADERS="src/bc5/switch_defaults.hpp src/libs/ajm/atrac9_decoder.h"
# BE_FILES: <backend path>:<main's md5 = the shared export's, checked>:<the candidate's>; BE_ADD: <path>:<md5>
BE_FILES="src/direct.cpp:9956715f:f335b7a3 src/full_state.cpp:29f7dd6d:c49ae21f src/indirect_check.cpp:f07ba4bf:2042ab0e src/policy.cpp:99303017:e8541e0a include/bc5/indirect_check.hpp:389f6add:3dd1f6a5"
# BE_UNCHANGED: units the build recompiles (they include a changed header) whose own source is main's, checked
BE_UNCHANGED="src/shadow_labels.cpp:1fd2ec16"
BE_ADD="include/bc5/ds0439.hpp:c2b318af include/bc5/ib_chain.hpp:11df8b8f include/bc5/slot_grow.hpp:7ca1e26d"
# the backend units: the four edited ones and every unit that includes include/bc5/indirect_check.hpp (checked as above)
BE_UNITS="src/direct.cpp src/full_state.cpp src/indirect_check.cpp src/policy.cpp src/shadow_labels.cpp"
BE_HEADERS="include/bc5/indirect_check.hpp"
# words the candidate may add to a binary's strings (new readers or table rows); nothing may be lost
GAINED_OK="BC5_DIRECT_0442_SLOT_KEEP BC5_DIRECT_0442_GC_FAST KYTY_BC5_0442_TITLE_FPS BC5_DIRECT_IB_CHAIN BC5_DIRECT_IB_CHAIN_FLAT BC5_DIRECT_AGC_EOP_IDENT BC5_DIRECT_DMA_SYNC_MEC BC5_DIRECT_DMA_SYNC_LABEL BC5_DIRECT_PREFIX_CHAINS BC5_DIRECT_CHAIN_WRITERS KYTY_BC5_AT9_DMC BC5_DIRECT_EAGER_GPU_WRITE BC5_DIRECT_DCC_PRESENT BC5_DIRECT_WAIT_MS BC5_DIRECT_FLAT_APERTURE_PIECES BC5_DIRECT_FLAT_APERTURE BC5_DIRECT_DMA_SYNC"
# exp 0439's det tests (branch exp/0439-third-title 093f16ce): each must PASS, each of its plants must FAIL
K439_FILES="test_dsp0439.cpp test_pc0439.cpp test_cw0439.cpp test_dm0439.cpp test_b2w0439.cpp test_fp0439.cpp test_fa0439.cpp fa0439.hpp"
