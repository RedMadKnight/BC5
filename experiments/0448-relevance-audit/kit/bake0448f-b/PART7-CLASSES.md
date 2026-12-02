# Part 7: the 57 lean-only tags, classified

Source read: the lean view `pp-fb448-lean.cpp` (every `#if` resolved for lean). Its line numbers are the same as the
unit `fb448/src/libs/bc5LleAgc.cpp` (both 24,417 lines; checked at several places), so every range below is a
**unit** line. A range names the lean-visible lines only; normal-only lines inside it are already fenced.

Facts that decide several rows:
- `BC5_DIAG_ENV(name)` is `nullptr` in lean (env_rule.hpp in `backend/kytyplus-patches/0001-bc5-lle-agc.patch:4597`).
  So `dt412::mode()` (7703-7710) is 0 in lean and `dt412_pass` (8743) returns at once: **the whole dt439 / pr439 /
  ac439 / v7 / tg439 / pm439 / di439 cluster is compiled but unreachable in lean**. The same holds for
  `umr_on_timeout` (15668, sh439/pq439) and `timeout_probe` (18470, pw439's piece lines).
- The ten-ring words (`g_tr448f_defaults`, 9184-9201): REPLAY_HOST_ONLY=1 and PIECE_WAITS=1 on every boot; on the
  pinned module XQ_GFX, XQ_ACB, XQ_RING, RR_RECORD, EOP_FLIP, FLIP_DEFER, VA_DEFER=3, **REL_MEM=0**. TS_KEEP is on
  by default (1838). Anything keyed on another word (PIECE_WAITS=3, XQ_HOST, XH_CALLS, PROMOTE, LABEL_UC, REL_POL,
  K1R_FORCED, NO_MERGE, REPLAY_OBSERVE, SOFT_HOLD, PL_FORCE, DT_*) is off on both paths.
- Classes: B behaviour; M behaviour with diagnostic statements; S stand-in the plan rewrites (keep, diagnostics
  listed); R off-by-default or refuted switch to remove; D diagnostic.

## Table

| # | tag | class | what it does (lean) | unit lines to fence (D) or remove (R); for B/M/S the diagnostic lines | references B code makes to it |
|---|---|---|---|---|---|
| 1 | pl439 | M | pinned layout: exit arm, gate, placement `pl439_ring_for`, F4 helper, `pl439_on` | D: 9742 (armed line), 9884 `g_pl_bounds`, 9998-9999 (bound counter + line). R: `pl439_force` 9706-9709 and `\|\| pl439_force()` in 9710 (PL_FORCE stock proof, "removed at a bake"). Keep 1 (eventfd include) | `pl439_force` is read by 9710 and 10257 (both go with it); `g_pl_bounds` only by its line |
| 2 | sr439b | D | frame-dump catcher: include, empty lean stubs and calls | 51 (include), 22679-22680 (stubs), 22751, 22883, 22920, 24378-24386 (`bc5_sr439b_pad` stub) | **`controller.cpp:275-284` calls `bc5_sr439b_pad` unfenced in lean**: fence that block too, or keep the stub |
| 3 | ph439 | R | dcb hold for open piece waits; on only with PIECE_WAITS=3 (the words set 1) | 52 (pw0439.hpp include, used only here), 13183-13302 (incl. `g_ph439[14]` counters, fprintf 13189), 13342 (call), 22754 (stub call) | none |
| 4 | dt439 | D (+R switches) | descriptor-table extras inside dt412: DT_LOG/SET/MAPS/GW logs and the GW thread (D), DT_DEPTH=3/IMAGES/STRICT (R); all unreachable in lean | 808 (`sys/uio.h`, also used by tg439 only), 809 (`sys/mman.h`, duplicate of 925), 7815-7887, 7953-8448 (GW thread, set/maps notes, strict), 8449-8482, 8786-8788, 8799, 8824-8839 (`t1`, log, T# images), 8840-8861: keep the plain `dt412::block(tab, ...) take(a2, bytes2, 2, k)` of the baseline, drop the strict wrapper and the level-3 lambda body 8842-8859, 8862-8873 | dt412_pass (shared, dead in lean) uses `t_dt439_reason`, `g_dt439_named/bytes`, `dt439_set_note`: all go together; restore 8840 to read `tab` |
| 5 | xw439 | M | F4 gate on pinned rings (B), watchdog marks and record (D) | D: 810 (`dlfcn.h`), 909 (`execinfo.h`), 911 (`dirent.h`), 10622-10657 (lean stubs `xw_mark` / `xw_drain_from`) and every call: 19817, 19819, 19837, 19839, 20519, 20521, 20531, 20533, 20535, 22852, 22854, 22895, 22897, 22901, 22903; 10660 counters, 10680 `xw_tid` field, 11014 its store, 12697-12699 (skip counter + journal), 12703 (`g_xw_f4_added`). Keep 910 `signal.h` (pl439's sigaction), 10659, 12695-12696, 12700-12702, 12704 | none (the stubs are empty; counters feed only lines) |
| 6 | qk439 | D | `spawn.h` and `extern environ` for rp107's quick dump | 811, 815 | `environ` at 15993 (shared environment.txt) compiled in the baseline without 815: safe |
| 7 | a109 | D | last 8 acbs per queue for the fault record: **a global mutex per acb submit, fence, doorbell move and replay (512-entry walk per replay)** | 816-877, 2570, 2639, 2656, 2761-2765, 16016, 18197 (job field), 19765, 21832 | none |
| 8 | va439s | D | extern decls of backend VA counters, unused in lean | 900-907 | none |
| 9 | va439l | D | extern decl of the backend VA-log marker, unused in lean | 908 | none |
| 10 | fl439 | S | chained-piece flip-label wait (served form): bound and pending switch; catcher ring | D: 997-1018 (`Fl439Ev`, ring, `g_fl439_mu`, `g_fl439_*` counters, `fl439_now`, `fl439_catch`), 1023 and 1032 (fprintf in the knobs), 1037-1056 (`fl439_note`, `fl439_dump`; the dump has no lean caller), 15425, 21024-21025 (`pend0`/`sat0`, used only by the counters), 21033-21036, 24069, 24115. Keep `fl439_bound_ns` / `fl439_fix` bodies and 21026-21032 | none after the cut |
| 11 | ew439 | S | flip-label wait served with EOP_FLIP; journal sync | D: 1283-1284 (decls of `ew_dump_once` / `rr439_dump`, no lean caller), 3192-3200 (fdatasync of the journal every second when ef_on), 3246-3248 (lean stub of `ew_dump_once`). Keep 1282 (`ef_on` decl), 13542-13544 | none |
| 12 | ew2439 | S | `g_ef_marked`: the served wait holds while a marked flip is open | D: 1286 (`g_ew2_held`, `g_ew2_req_only`: no lean use). Keep 1285, 13551-13563, 13576, 15437, 24114 | none |
| 13 | p109 | D (+R) | SOFT_HOLD switch (R); last-timeout time for the fault record (D) | R: 2196-2204. D: 1359 (`g_wto_last_ns`), 2206, 16042-16046 (fault-record line) | none |
| 14 | cw107 | D | ring of the soft CP's last 1,024 guest writes: **per CPU write an atomic, a clock read, `pthread_getname_np`** | 1657-1679; the `cw107(...)` calls only (keep the stores): 1697, 1880, 1883, 2037, 2066; 16017-16026 (cpuwrites.txt) | none |
| 15 | ro110 | R | REPLAY_OBSERVE (off unless "1"; KIT-AUDIT: do not port) | 1799, 2539-2548, the `t_ro110 \|\|` term of 2552, 2640-2641, 2649 | `execute()` 2552 reads `t_ro110`: drop the term |
| 16 | ts111 | M | TS_KEEP: a no-marks dcb replay keeps the GPU's DATA_SEL 3 timestamps | D: 1834 (`g_ts111_kept`), 1887. Keep 1800, 1835-1843, 1886/1888-1889, 2642, 2650 | none |
| 17 | ro112 | M | REPLAY_HOST_ONLY (set "1" by the words): no-marks replay waits nothing, writes no guest memory | D: 1804-1807 (`g_ro112_waits/writes/host`, `g_ro112_mu`, host-address list, `g_ro112_mwaits`), 1813, 1818 (fprintf), 1826, 1829-1831 (**mutex + vector search per host-address write**), 2127, 2139-2165 (**a mutex on every CPU wait of a marked replay**; in lean the block only counts). Keep 1801, 1803, 1814-1817/1819-1825/1827-1828/1832-1833, 1877, 1967, 2030, 2057, 2126/2128-2129, 2643, 2651 | `ro112_skip` must still `return true` below `kRo112GuestTop` and `false` above it |
| 18 | tr448f | B | the words chosen by the module; failed-submission rule | D: 9193-9198 (num_kcq read, only for the line) and 9199 (fprintf). Keep 1802, 2642-2643, 2652, 9155, 9176-9192, 9200-9201, 10876, 22986, 23040. Also drop `{"BC5_0439_REL_MEM", "0"}` from 9190 if rm439 goes | - |
| 19 | ts113 | D | thread-local kind, written only (reader is normal-only `g_mw113`) | 1808, 2644 | none |
| 20 | ts112 | M | TS_KEEP default on | D: 1839 (fprintf). Keep 1838 | - |
| 21 | bl439 | D | SOFT_LINES cap word; `ncomp` key count for fo439 | 2085-2089 (back to the constant 2000), 22773, 22778 | `ncomp` feeds only `fo439_keys` (stub) |
| 22 | k6439 | R (+D) | K1R_FORCED split (off unless "1"); fault-time GPU-mapping journal | R: 4969-4993 (incl. `k6_left` journal 4986; keep the plain `want.push_back` 4994-4996). D: 6287-6297. 15981 is only the header text of the fault record's mapping file (zero cost; may stay) | none |
| 23 | nm439 | R | NO_MERGE (off unless "1"); **its fprintf runs in lean at the first merge pass** | 5418-5423 and `!nm439 &&` in 5424 | 5424 reads `nm439`: drop the term |
| 24 | c105 | B | one `ib_chain::collect` per buffer per submit (cache) | none in lean (the proof is fenced) | - |
| 25 | c105b | B | cache key holds the mapping snapshot | none | - |
| 26 | pr439 | D | log-only "named set" (mutex + hash map per named range) and promotion journal; unreachable in lean | 7888-7898, 8159, 8237-8271, 8411-8431, 8500, 8789 | `pm439_pass` (8734-8735) reads `g_pr_named`: goes with pm439 |
| 27 | ac439 | D | rule accounting for wide spans, GW_SYNC | 7899-7952, 8028, 8043-8047, 8118, 8141, 8161, 8272-8288, 8311-8312, 8394-8407, 8442-8446, 8790 | none outside the cluster |
| 28 | v7 | D | GW thread epochs | 8137-8146, 8166-8204, 8221-8224, 8300-8345, 8391-8392 (all inside the GW thread) | none |
| 29 | tg439 | D | targets/operands per submit to a file (DT_TGT) | 8483, 8485-8503 (except the `pm439_force` call, which goes with pm439), 8504-8576, 8747-8750 | none |
| 30 | pm439 | R | run-time promotion (PROMOTE off unless "1") | 8484, 8486, 8616-8742, 8746, 8793-8794 and `&& !pm_wide` in 8795 | **8795 (dt412's `asked`) reads `pm_wide`**: edit the expression |
| 31 | uc439 | R | label-chunk UC marking (LABEL_UC, refuted) | 8577-8615, 20617 | none |
| 32 | di439 | D | DISPATCH_INDIRECT journal (DI_DUMP) | 8751-8778 | none |
| 33 | xq439 | M | cross-queue waits kept on the GPU (pinned) | D: 9094, 9102 (fprintf in `xq_gfx_on` / `xq_acb_on`), 9134 (`g_xq_kept_root/acb_let/unmapped`), 9143, 10441, 13513. Dead in lean (`[[maybe_unused]]`, no lean caller): 9107-9133 (`xq_ring_on`, `xq_census_on`, `xq_proof_s/on`, `t_xq_w`). Keep 9086-9106 minus prints, 9137-9147, 9216-9225, 10440/10442, 13512/13514-13518 | none |
| 34 | p443k | M | pin test, scrub of XQ words on stock, 7 rings | D: 9208 (fprintf). Keep 9148-9171, 9202-9207/9209-9211, 9219, 9606 | - |
| 35 | ex448 | B | faithful exit; EXIT_LADDER A/B switch | D (one line at exit): 10243-10245. Keep 9712-9718, 10219-10242, 10246 | - |
| 36 | pl439b | B | `g_pl_inflight` count used by both exits' wait | none (its count is behaviour) | - |
| 37 | pl439e | B | gate lets a placed-not-recorded submit pass; no reservation after the flag | S/D: 16094-16096 (ladder-only "no fault record" branch and its line). Keep 9746, 9752, 9910-9913, 10003 | - |
| 38 | ex113 | S | exit ladder's writes through a host GPU job | D: 9809 (fprintf), 9814 counters, 9865-9866, 10262-10275 (exit fault dir + line). Code: 9747, 9751, 9801-9813, 9831, 9846-9852, 9859-9864/9867, 9899-9909 | `pl439_gate` 9751 reads `t_ex113_bypass` |
| 39 | pl439d | S | exit ladder: CPU label writes | dead: 10119-10125 (`pl439_release`, `[[maybe_unused]]`). D: 10276-10278 (summary line, reads ex113 counters). Code: 9761-9800, 9815-9870, 10126-10144, 10247-10275 | `pl439_exit_drain` 10222-10225 calls the ladder |
| 40 | uf448 | B | job record, placement, F4 gate, exit drain in both builds | none | - |
| 41 | pl439c | B (+R) | job-record fields for the fault record's heads.txt | R: 10257-10260 (PL_FORCE stock proof of heads.txt). Fields 9873-9874/9892/10043-10045/10110 and `pl439_heads` 10145-10217 are fault-record content (kept as behaviour, see risks) | - |
| 42 | rp107 | R (+D) | REL_POL (off unless "1"); hang helper's quick dump at a fault | R: 20881-20889, 20905 (and `\|\| pol` in 20890). D: 15868-15899, 15937 (quick dump spawn and rename) | none |
| 43 | pw439 | R (+D) | mode-3 piece-wait hook (PIECE_WAITS=3 only); timeout-probe piece lines | R: 13085-13116 (`extern "C" bc5_pw439_piece_wait`). D: 13117 (weak decl of `bc5_pw439_counts`, no lean use), 13180 (`pw439_flip` stub), 22753, 18518-18634 (piece lines inside `timeout_probe`, dead in lean) | ph439 13227/13243 calls the hook (goes with ph439); **the backend's mode-3 filter may reference the hook** (not in this tree: unverified) |
| 44 | ef439 | M | EOP flip completes at its marker (plan part 6 rewrites it) | D: 15280 (fprintf). Keep 14852, 15274-15449 (minus 15280), 15599, 15611, 24046-24047, 24067 | - |
| 45 | xh439 | R | XQ_HOST host-side dcb order (off unless "1"; KIT-AUDIT: do not port) | 14853-15272, 15513-15596, 15607-15610, 22693-22699, 24044-24045 | **dc439_flip (22693) and SubmitEopFlip (24044) call it**: remove the calls with it |
| 46 | xi439 | R | xh439's per-item fields | 14874 (inside 14853-15272) | none outside xh439 |
| 47 | ew3439 | S | where a marked flip is counted in `g_ef_marked` | none D. Code: 15377, 15403 | - |
| 48 | xc439 | R | XH_CALLS inlining in xh439's copy | 15450-15512, 15524, 15541-15547 (inside xh_dcb) | none outside xh439 |
| 49 | sh439 | D | UMR_MAX word in `umr_on_timeout` (dead in lean) | 15674 | none |
| 50 | pq439 | D | helper command and its timing in `umr_on_timeout` (dead in lean) | 15681, 15684, 15690-15692 (`t_umr` in the line) | none |
| 51 | rm439 | R | REL_MEM rewrite of RELEASE_MEM DST_SEL; off on both paths (the words set "0" on pinned; unset elsewhere reads `p443_pinned()`, false on stock) | 20872-20929 (whole block, incl. rp107), and the REL_MEM pair in 9190 | none |
| 52 | dp113 | M | present waits for the decompress job (plan part 4) | D: 21973 (fprintf), 24353-24354 (`n_wait`), 24362 (FINDING line, inside pr448's poll branch). Keep 21956, 21968-21972/21974-21977, 22762, 22859-22863, 22878, 22882, 24350-24352, 24355-24365 | - |
| 53 | fm448 | B | how the flip's decompress left, for the presenter | none required; note: `bc5_dc439_describe` 24320-24338 and the `how` writes (21958, 22764, 22815, 22825, 22879, 22917) have only a normal-only reader (videoOut.cpp:1141-1152 is inside `#ifndef BC5_LEAN`): dead in lean | - |
| 54 | fo439 | D | flip-order record; lean has empty stubs and their calls | 21980-22316 (lean stubs 22304-22315), 22338, 22750, 22767, 22801, 22810, 22898, 22905-22911 (`fo439_noeffect` returns false: the retry is dead), 24072, 24111 | none |
| 55 | dca439 | M | async decompress on pinned rings, no drain on the title's thread | D: 22687 (fprintf), 22848 (`n_async/n_waited/n_fallback`), 22851, 22852/22854 (xw stubs), 22864-22866, 22885 (failure line), 22890-22892 (fallback count, journal, FINDING). Keep 22682-22686/22688-22691, 22844-22847, 22849-22850, 22853, 22855-22863, 22867-22884, 22886-22889, 22893 | - |
| 56 | sr439c | D | copy-census stubs and calls | 22675-22678 (incl. `rsv439_submit` stub, no lean use), 22752, 22884, 22921 | none (`bc5_sr439c_block` is already normal-only) |
| 57 | pr448 | B | PRESENT_POLL A/B switch; default waits on the cv | none (24361-24363 is the poll stand-in; its line is dp113's) | - |

Counts: B 10 (tr448f, c105, c105b, ex448, pl439b, pl439e, uf448, pl439c, fm448, pr448); M 10 (pl439, xw439, ts111,
ro112, ts112, xq439, p443k, ef439, dp113, dca439); S 6 (fl439, ew439, ew2439, ew3439, ex113, pl439d); R 12 (ph439,
ro110, k6439, nm439, pm439, uc439, rp107, pw439, xh439, xi439, xc439, rm439); D 19 (sr439b, dt439, qk439, a109,
va439s, va439l, p109, cw107, ts113, bl439, pr439, ac439, v7, tg439, di439, sh439, pq439, fo439, sr439c).

## Risky ones

1. **sr439b**: `controller.cpp:275-284` calls `bc5_sr439b_pad` in lean at every pad change; removing the stub breaks the
   link unless that block is fenced too.
2. **pw439 hook** `bc5_pw439_piece_wait` is `extern "C"` for the backend's mode-3 filter; the backend is not in this
   tree. Removing it is safe only if the backend declares it weak or reads it only under PIECE_WAITS=3 (unverified).
3. **xh439/xi439/xc439**: about 600 lines; the cut must also take the calls in `dc439_flip` (22693-22699) and
   `SubmitEopFlip` (24044-24045). `xh_submit_part` (15097) holds an `ef_scan` call that goes with it.
4. **ro112** and **cw107** sit in the soft CP's hot write and wait paths. Fence only the counting/recording
   statements; `ro112_skip`'s return values and every store must stay. 1697 is one line holding the store and the
   `cw107` call; 2139-2165 must be fenced as a whole block (its normal-only middle 2143-2164 is already fenced).
5. **pm439 / nm439 / ro110**: behaviour expressions read the switch (8795 `!pm_wide`, 5424 `!nm439`, 2552
   `t_ro110 ||`). Each removal edits a kept line.
6. **dt439 cluster** (dt439, pr439, ac439, v7, tg439, pm439, di439): dead in lean only because `BC5_DIAG_ENV` is
   `nullptr` there. The cut must restore 8840's baseline form (`dt412::block(tab, ...)` with a plain `take`).
7. **rm439**: the words set REL_MEM to "0" on pinned (9190), so the rewrite never runs on the ten-ring path. This reads
   against its comment "on in the pinned layout unless 0". If the word is meant to be on, it is B; as the code stands
   it is R. Check the intent before cutting.
8. **Fault-record content** (a109 acbs.txt, cw107 cpuwrites.txt, p109 line, rp107 quick dump, k6439 journal,
   pl439c heads.txt). Each runs only at a fault, but a109 and cw107 pay their cost on every submit or write to fill
   it. Classed D except pl439c, which the plan's uf448 keeps (it also needs the per-job `ibc` copy the F4 gate uses).
   Whether the lean fault record keeps any of the others is a decision.
9. **Kept behaviour that still prints** (one line each, at start or exit): tr448f 9199, ef439 15280, dca439 22687,
   p443k 9208, ex448 10243, xq439 9094/9102, ts112 1839, nm439 5421. A strict "no stderr lines" reading fences these
   too.
10. **fm448**: `bc5_dc439_describe` and the `how` field have no lean reader (the presenter's line is normal-only), so
    they are dead weight in lean, even though the tag is kept as behaviour.
