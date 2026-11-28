# Stage-1 bake candidate: which kit step makes each item (read 2026-11-26, read-only)

K = `~/bc5-work/exp0439/k439`. Its scripts match the laptop copies (md5: prep439d.sh ac560fd7, slot439cs.sh 9d24574a, mkb2439.py ef805c53, mkb2439_add.py 4020334c, b2be439.py 614822bd, b2-ib-be.diff f235dd74). Today's shared inputs match what prep439d.sh:15-17 checks for: unit ea564dbd, swd 7af89ba1, direct.cpp 9956715f, policy.cpp 99303017. Neither tree contains any bake-2 code yet.

1. **Order of the steps (prep439d.sh, then slot439cs.sh)**
   - prep:21 `mkb2439.py` runs on the shared tree's bc5LleAgc.cpp, videoOut.cpp and switch_defaults.hpp. It writes:
     - the IB_CHAIN soft-CP code (mkb2439.py:64-101) and AGC_EOP_IDENT (105-158);
     - kSoft rows for IB_CHAIN, IB_CHAIN_FLAT, AGC_EOP_IDENT and FLAT_APERTURE (431-434);
     - through `mkb2439_add.py` (imported at mkb2439.py:394-395): PREFIX_CHAINS (add:15-39), CHAIN_WRITERS (add:41-58, cw0439.hpp), and rows for DMA_SYNC, DMA_SYNC_MEC, DMA_SYNC_LABEL, PREFIX_CHAINS, CHAIN_WRITERS and AT9_DMC (add:122-128);
     - (b): it removes the BC5_T2 FLAT_APERTURE row (mkb2439.py:438-441) and the BC5_T2 DMA_SYNC row (442-445, list at add:132);
     - fp439 (mkfp439.py as a subprocess, 466-472).
     - It also brings along items not on the list: dc439 code (65, 198-355, videoOut), mw439 code (165-192), lw439/fw439 (add:61-111), and exp 0438's r438h/kept438 (add:113-117).
     - **It also adds kSoft rows EAGER_GPU_WRITE=1 and DCC_PRESENT=2 (add:129-130). Stage 1 must drop both.**
   - prep:22 `mkbl439.py` is diagnosis (black catch, SOFT_LINES, SOFT_WAIT_MS): leave it out.
   - prep:22 `mkvl439.py`: the FLIP_LABEL_PIECES code (mkvl439.py:68-98), off by default.
     - It also compiles in FLIP_LABEL_GPU (a) (45-66) and journal lines.
     - It needs prep:24, which copies K/fp0439.hpp (flip_label_waits) over the copy mkb2439 wrote.
     - On by default only with `mkvlon439.py` (slot439cs.sh:58, CS_VLON=1).
   - prep:26 `mkdm439b.py` runs on the shared ajm.cpp and atrac9_decoder.h and writes the AT9_DMC code and dm0439.hpp.
   - prep:27-36: ap439, wt439, tc439, sr439b, pw439, ph439, sr439c, vf439 and vd439. None is on the stage-1 list. sr439b, pw439, ph439 and sr439c are diagnosis.
   - prep:37-39, the backend (a copy of d19/export/backend):
     - `b2-ib-be.diff` (git apply --reject): ib_chain.hpp, direct.cpp, full_state.cpp and policy.cpp, i.e. IB_CHAIN and IB_CHAIN_FLAT. 3 hunks are expected to be rejected;
     - `b2be439.py` (B2BE_DIRECT=9956715f, B2BE_POLICY=99303017) places those 3 hunks, adds ds439 DMA_SYNC_MEC/LABEL (b2be439.py:6-12, 64-65), and strips the fl439/ib439 count lines.
   - prep:40: pw439patch, mkdk439be, mksr439cbe, mkfn439be and mkvd439be are diagnosis or test arms: leave them out. prep:41-42 copies the be files, ib_chain.hpp and ds0439.hpp.
   - slot439cs.sh:55-56 copies the export's state_stack.cpp and cs0439.hpp; then `mkcs439be.py` edits direct.cpp and state_stack.cpp.
     - PASS_CONTEXT_CONTROL is at mkcs439be.py:49 and cs0439.hpp:65.
     - It comes as one bundle with CS_COUNT, PUSH_NO_CLEAR, PIECE_STATE_STACK, COND_POP_NOP, CC_CENSUS, CC_GUARDED, MLOCK_IMPORTS and REGTAB_DUMP. PASS alone needs a trimmed copy of the script and header.
   - slot439cs.sh:73-75: the build, `box439b3.sh`.

2. **The items to look up**
   - **fakelib precedence and the pair rule:** in no k439 script and not on the box. They are in the repo: `experiments/0439-third-title/bake2-fakelib/` (commits 5d1efc82, 40f80f9d).
     - `select-fakelib.diff`: backend reimpl/select.cpp, select.hpp and select_test.cpp, against main 07928611 (the export's select.cpp df043c86 is main's). `choose_agc_pair` is at diff:18 and :32; the rule is in its README.md:11-18.
     - `host-fakelib.diff`: against the tree as patch 0002 leaves it, i.e. the shared tree. Hunks in bc5Reimpl.cpp (@277, @310) and runtimeLinker.cpp (@2686).
     - Stand-in test: `select_fakelib_standin.cpp`. No prep script applies any of this.
   - **The job-slot fix (g442):** not in the exp 0439 kit.
     - Source: commit 63ee9b53 on exp/0442-title-defaults-audit (backend slot_grow.hpp, direct.cpp +65/-15, tests/slot_grow_test.cpp, CMakeLists). Switch: `BC5_DIRECT_0442_SLOT_KEEP` (wt0442 bake2/BAKE2.md:19).
     - On the box it exists only as whole files in `exp0442/bake2kit/be/` (direct.cpp f335b7a3, slot_grow.hpp; MANIFEST.md5). They come from that branch's backend, not from 9956715f. Whether it ports cleanly is not determined.
   - **EXIT noreturn / F931:** not found. On main, F931 is bake H (HANDOFF.md:929).
     - The only records are the "10 invalid-noreturn" warnings: F928 (HANDOFF.md:926) and bakeH/raw/warnings.txt:5 and :18.
     - No diff, script or list of nine sites exists on the laptop or the box.
   - **`-include cstdint`:** no source step. It is a CMake flag:
     - bakeHkit/bakeH.sh:68, tools/scripts/bc5-build.sh:182-184 and exp0442/hbkit/hb.sh:33;
     - the shared build directories' CMakeCache holds `CMAKE_CXX_FLAGS=-include cstdint`;
     - box439b3.sh compiles through build0438.py from the shared builds' compile database (box439b3.sh:86-108), so the private build picks the flag up;
     - 0003 (point 4) also puts `#include <cstdint>` into its new headers (lines 18, 92, 414, 474).

3. **Steps that only apply after a diagnostic step**
   - **For the stage-1 items: none found.**
     - mkcs439be.py's direct.cpp anchors each occur once in the export's direct.cpp. The one exception is `#include "bc5/ib_chain.hpp" // exp 0439 (tag ib439)`, which b2-ib-be/b2be439 add (both fixes).
     - mkvl439's `bc5::fp439::Stats ss;` anchor comes from mkfp439. mkbl439 rewrites that line but keeps it once. This is checked by reading only, not by a run.
     - mkb2439_add.py:11 anchors on mkb2439's own dc439 include. mkvlon439.py:13-17 needs mkvl439's line.
   - **Steps that need a diagnostic step first (avoid them):**
     - mksr439b needs tc439 (:295);
     - mkpw439 needs sr439b (:131);
     - mkph439 needs sr439b and pw439 (:41-44);
     - mksr439c asserts sr439b (:24);
     - mksr439cbe needs pw439 (:29);
     - mkvd439be asserts fn439 (:18);
     - mkxh439 needs xq439 (:37);
     - mkwl439 needs xq439 and xh439 (:15);
     - mkxc439 needs xh439 (:23);
     - mkxi439 needs xh439, wl439 and xc439 (:29);
     - mkef439 needs xi439 and xc439 (:34);
     - mkew2439 needs ew439 (:18);
     - mkxw439 needs p443k and xq439 (:48, :76);
     - mkuc439 needs xw439 (:43);
     - mkdt439 needs dt412 (:23);
     - mktg439 needs dt439 (:25);
     - mkk6439 needs k1r412 (:17);
     - mkfo439 needs fl439 (:42);
     - mkgv439 needs mg439 (:17).

4. **A bake-only prep script without diagnosis**
   - **There is none in exp0439.** Its only prep is prep439d.sh, and that one carries the diagnosis layers.
   - The closest is exp 0442's bake-2 candidate:
     - `~/bc5-work/exp0442/bake2kit`: 0003-bc5-bake2-candidate.patch 6316b7ff over 8a9ed0cf; build2.sh ARM=null|cand, test2.sh, dry2.sh, swap2.sh, undo2.sh, MANIFEST.md5;
     - source in wt0442 `experiments/0442-title-defaults-audit/bake2/` (mkbake2.sh, BAKE2.md, kit/).
   - What it has:
     - (a) and (b), g442, GC_FAST and fp439;
     - tg442, which applies the second title's generic rows to every title (0003:601);
     - the EAGER_GPU_WRITE and DCC_PRESENT rows, which stage 1 leaves out.
   - What it lacks: vl439/vlon439, cs439 (PASS_CONTEXT_CONTROL) and fakelib. Its backend is the exp/0442 branch's, as of 11-24.
   - Older: exp0438/bake438bkit (exp 0438's own bake). Not checked whether it is relevant here.
