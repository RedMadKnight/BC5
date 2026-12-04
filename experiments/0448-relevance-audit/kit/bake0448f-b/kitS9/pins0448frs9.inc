# kitS9 (tags gp450, cw450, ex448h): kitS8 with the unit 0f294bee -> fbed7a8f (mkr450i.py: pinned gate page,
# CS wchan catcher, exit drain after bc5-ring's passes). What follows is kitS8's header.
# kitS8 (tag wf450c): kitS7 with the unit 1541d432 -> 0f294bee (mkr450h.py: no hold that a job on the GPU waits on).
# What follows is kitS7's header.
# kitS7 (tag wf450b): kitS6 with the unit e254ab8a -> 1541d432 (mkr450g.py: the hold keeps the submit gate closed).
# What follows is kitS6's header.
# kitS6 (tag wf450): kitS5 with the unit 0980509b -> e254ab8a (mkr450f.py: BC5_0450_WRITER_FIRST). What follows is
# kitS5's header.
# kitS5 (tag pg450): kitS4 with the unit a732714d -> 0980509b (mkr450e.py: BC5_0450_PART_GUARD). What follows is
# kitS4's header.
# kitS4 (tag mx450): kitS3 with pthread.cpp f1ff5b6e -> 6327b09f (mkpt450.py on kitRz's 0dd0a5c2) and the unit
# d6b70e5b -> a732714d (mkr450d.py: BC5_0450_RING_DEPS off unless set). What follows is kitS3's header.
# kitS3, rd450's second rule: the unit dace7578 -> d6b70e5b (mkr450c.py). What follows is the earlier header.
# kitS3 with fk450 (exp 0450): the unit 8cad4968 -> dace7578 (mkr450b.py) and memory.cpp f1f0a72e -> fa5f2a1a
# (mkmem450.py). What follows is the earlier header.
# kitS3 with exp 0450's items (tags rd450, gu450, ac450): the unit de40ed83 -> 8cad4968 (mkr450.py) and the
# export's direct.cpp e8fd65d8 -> 8b628407, direct.hpp 296772c3 -> cac54b95 (mkbe450.py). What follows is the earlier header.
# kitS3 (tags sm448, fr448, ef448) on the kitRy swap: kitS2 with the unit b23fb4cc -> de40ed83 (mkr448s3.py),
# semaphore.cpp 2c116089 -> 032ead45 (mksm448.py) and eventFlag.cpp 422b0857 -> 3399e000 (mkef448.py). What follows
# is the earlier header.
# kitS2 (tag xp448) on the kitRy swap: kitS0 with the unit 15924f6a -> b23fb4cc (mkr448s2.py).
# What follows is the earlier header.
# kitS0 (tag ex448g) on the kitRy swap: the unit ef4ade1e -> 15924f6a (mkr448s0.py) and kitRz's four tree files.
# What follows is the earlier header.
# kitRz (tags ta448, wt448) on the kitRy swap (2026-12-04 02:28:33): four tree files change (the catchers); the unit,
# libAmpr.cpp and the export are the swap's own. What follows is the earlier header.
# kitRx (tag ex448f) on the kitRw swap (2026-12-04 00:07:24): the unit ddff9b6c -> 789b13db; libAmpr.cpp and the export
# unchanged (the swap's own). What follows is the earlier header.
# bake 0448f (r) (tags fz448, mg448, pl448r1, sr448, th448, rs448) = (l) + r1 + r3 + the catcher, on the shared builds of
# the (k) swap (2026-12-03 00:50:44). Two tree files change: the unit (0af37a7e -> ddff9b6c, made by mkl448.py then
# mkr448.py unit) and libAmpr.cpp (made by mkr448.py ampr from the tree's own: fill in the "in" and the output md5 it
# prints). The export is not touched. NEW_T is printed by the swap (fill it in to have it checked); NEW_N, NEW_L, NEW_A
# come from the box's B1 build of this kit (frchain.sh, F4448_BUILD_ONLY=1, in d/priv448fr).
PARTS="(k) + fz448 + mg448 + pl448r1 + sr448 + th448 + rs448 + ic448 + eo448 + fw448 + nb448 + fh448 + fc448 + fs448 + fm448 + lc448 + lw448 + zw448 + pf448 + ip448 + pm448 + rl448 + vc448 + nr448 + cg448 + nb448v + rl448w + ex448f + sg448 + st448 + ta448 + wt448 + ex448g + xp448 + sm448 + fr448 + ef448 + rd450 + gu450 + ac450 + fk450 + rd450b + mx450 + rd450off + pg450 + wf450 + wf450b + wf450c + gp450 + cw450 + ex448h"
OLD_T=a9a71ee4; NEW_T=56c441ae
OLD_D=e8fd65d8
TREE_PINS="src/libs/bc5LleAgc.cpp=ef4ade1e=fbed7a8f src/kernel/memory.cpp=f1f0a72e=fa5f2a1a src/kernel/pthread.cpp=f1ff5b6e=6327b09f src/kernel/semaphore.cpp=be766529=032ead45 src/kernel/eventFlag.cpp=422b0857=3399e000 src/kernel/eventQueue.cpp=3c0b776d=47645937 src/loader/runtimeLinker.cpp=d3541aed=764ffcd8"
BE_CHANGED="src/direct.cpp=e8fd65d8=8b628407 include/bc5/direct.hpp=296772c3=cac54b95"
OLD_N=ef4146f7; OLD_L=550a061e; OLD_A=4e8e671f
NEW_N=9b7135e1; NEW_L=5bf8959c; NEW_A=26d34fd0  # filled after the swap of 2026-12-04 19:19:25
CAND_DIR=priv448frs9  # the private build's directory name under ~/bc5-work/exp0448/d
