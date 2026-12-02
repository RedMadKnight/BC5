# The third title: the private test shortcut against the shared build (bake 0448d)

Read-only, laptop only. Marks: **read** = seen in a file (path:line), **inferred** = reasoning, not seen.
Abbreviations: R = the copy of exp 0439's README (scratchpad `r439.md`, same text as `exp/0439-third-title:experiments/0439-third-title/README.md`);
K = `exp/0439-third-title:experiments/0439-third-title/k439/`; P = `notes/priv113-src/ on the laptop (outside git)` (priv113's finished sources, 11-28 copy);
S = the shared tree `scratchpad\ky0` (unit 9102ff4e) plus `wt0448\backend`.

## 1. The last live configuration of the test shortcut

The kit on the branch does NOT hold the last launcher. The 11-24/25 launchers (the older test-shortcut launchers and `t3-test-cc/ml/fl.sh`) are older.
README traces them up to `t3-test-fl.sh`: 78698196, priv35 normal 138e6779 (R:2616, R:3274, R:3885, R:4678-4679 on 11-26).

**The last live launcher is `t3fix0439.sh`.** read: `wt0448\experiments\0439-third-title\k439\t3fix0439.sh`, committed on main in 2145dd4c (11-28), md5 of that copy **99cf9c53**. Its header says "the maintainer's test shortcut for the third title with the stall and timestamp fix (priv113 lean; priv112 before 11-27 17:08)" (lines 2-3).
Confirmed by:
- `wt0448\experiments\0439-third-title\BAKE-PLAN.md:112` ("His test shortcut runs priv113 lean (1fcd9d27) with item 2's word on, on stock and on the ten-ring module");
- `bake\RECORD-0439t.md:144-145`;
- `notes\priv113-src\MANIFEST.txt:2`;
- `notes\e439\sl439\MD5S.txt:29`.

The box copy's md5 was not read; the box was not accessed.

- **Build:** priv113 **LEAN**, `kyty_emulator.1fcd9d27` (t3fix0439.sh:28). The normal build is b750fc6e and the archive c8df7bc6 (R:5498). read
- **Recipe:** `zb113.sh` (K):
  - `CS_PREP=f` (prep439f.sh) on the stage-1 shared tree: unit b479b513, patch 5440a94c, ajm 44e01c8b, base lean 17cfa2a2.
  - Then slot439cs.sh's build block with CS_VZ MG GV VT FL FO XQ XH WL EF VO EW EW2 EW3 P443 XW DT K6 TG UC PM LP PQ SH QK CL PL PL2-5 C105 RM RP CW MT C105B TL P109 A109 RO EO TS TS2 TS3 TS4 DP EX all =1.
  - read
- **Launcher words** (t3fix0439.sh:33-38, passed via `env` to `K/play439.sh` with `BC5_LEAN=1`; read):
  `BC5_0439_REPLAY_HOST_ONLY=1` (FIX_WORDS); `BC5_0443_PIN=1 BC5_0439_XQ_GFX=1 BC5_0439_XQ_ACB=1 BC5_0439_XQ_RING=1
  BC5_0439_RR_RECORD=1 BC5_0439_LABEL_UC=0 BC5_0439_EOP_FLIP=1 BC5_DIRECT_EAGER_GPU_WRITE=1 BC5_0439_VA_DEFER=3
  BC5_0439_REL_MEM=0 BC5_0439_PASS_CONTEXT_CONTROL=1 BC5_0439_SERIAL=c BC5_0439_PIECE_WAITS=1 BC5_DIRECT_DCC_PRESENT=2
  BC5_DIRECT_AGC_EOP_IDENT=1 BC5_DIRECT_IB_CHAIN=1 BC5_DIRECT_IB_CHAIN_FLAT=1 BC5_DIRECT_FLAT_APERTURE=1
  BC5_DIRECT_FLAT_APERTURE_PIECES=1 BC5_DIRECT_TIMEOUT_PROBE=1 BC5_DIRECT_UMR_ON_TIMEOUT=1 BC5_GUARD_LEDGER=1
  BC5_SYSMODULES_PACK_DIR=<game>/fakelib`.
- **What play439.sh adds** (K/play439.sh; read):
  - It reads `~/bc5-work/bc5-run.env`, because t3fix sets no BC5_RUN_ENV.
  - It exports `SHADPS4_SYSMODULES_PACK_DIR=$BC5_SYSMODULES_PACK_DIR`, `BC5_PARAM_JSON=<game>/sce_sys/param.json`, `BC5_DIRECT_CHAIN=2` and `KYTY_BC5_APR_READAHEAD=4`.
  - It sets no `KYTY_BC5_SYSTEM_SW_VERSION`. The lean build has no such switch anyway (R:564), so it answers 10.60 like the shared build (S `bc5LleAgc.cpp:16848`).
- **His `bc5-run.env` is a moving part.**
  - The box copy `notes\e448\box-files-1201\bc5-run.env` (md5 e5030475; read) has these settings, all absent from the shared `bc5-run.env.in`:
    - `BC5_DIRECT_FLIP_DEFER=1`;
    - `BC5_DIRECT_EAGER_NAMES=GpuGarlicMemory,GpuOnionMemory` and `BC5_DIRECT_LAZY_NAMES=orbis_user_malloc`;
    - `SHADPS4_SYSMODULES_PACK_DIR=<the first title's fakelib>`, which play439.sh overrides.
  - From 12-01 13:25 the box's file is 64263beb with no FLIP_DEFER (CLAUDE.md state line). This matters for EOP_FLIP: P `bc5LleAgc.cpp:15494-15497` turns it on only when `BC5_DIRECT_FLIP_DEFER` is on.
  - So a test-shortcut play **after 12-01 13:25 ran without the EOP flip**. inferred. The play's `exp0439/runs/fix-<time>/meta.txt` gives the start time.

## 2-3. Recipe, tags and words, and presence in the shared tree

**66 scripts plus pw439patch** (scratchpad `kitscan.txt`; tags and words per script read from the branch). In order:
1. prep439f: mkbl439, ap439, wt439, tc439, sr439b, pw439, ph439, sr439c, vf439, vd439; backend: pw439patch, dk439be, sr439cbe, fn439be, vd439be, rd439be.
2. slot block: cs439be, vz, mg, gv, vt, fl, fo, xq.
3. The WL chain: xh, wl, xc, xi, ef, vo, ew, ew2, ew3, p443, xw, dt, k6, tg, uc, pm, lp, pq, sh, qk, cl, pl, pl439b-e, c105, rm106, rp107, cw107, mt107, c105b, tl108, p109, a109, ro110, eo110, ts110-113, dp113, ex113.

Tag comparison of P against S (`scratchpad\tagdiff.txt`; read):
- **Only in priv113 (95):** among them ser439, pw439, ph439, ro110/ro112, ts110-113, ef439, ew*, xq439, xh/xc/xi/wl, p443, dca439, dp113, va439*, rd439, vd439, vf439, ap439, tc439, tp439, wt439, k6439, pm439, uc439, rm439, sr439b/c, fo439, rb439, mg/gv/vt/vz439, cs439.
- **In both:** ib439, fl439, fw439, vl439, vlon439, cw439, dc439, dm439, ds439, fp439, lw439, pc439, pcc439, ae439, plus the 0438/0442/0412 tags.
- **Switch defaults:** P and S `switch_defaults.hpp` are identical in kSoft, with two rows added in S: `BC5_DIRECT_EAGER_GPU_WRITE=1` and `BC5_0439_PASS_CONTEXT_CONTROL=1` (S switch_defaults.hpp:158-159; read). P keeps exp 0419's kTitleDefaults (second title only) and kIgnored.
- **Shared launcher:**
  - `play-title.sh` f0f70957 and `bc5-run.env.in` pass none of the 0439/0443 words.
  - They pass no pack word and no FLIP_DEFER. The 0448d row is gone, so the deferral is off.
  - They do pass `BC5_DIRECT_TIMEOUT_PROBE` (normal builds only) and the same `KYTY_GUEST_MEMORY_MB=13824`.
  - read: play-title.sh:65-72; bc5-run.env.in.

## 4. Table, ranked by how likely the row changes the picture

| # | Item | Test shortcut | Shared 0448d | What it changes | Picture? | Skipped videos? |
|---|---|---|---|---|---|---|
| 1 | Arm c `SERIAL=c` (ser439) with `PIECE_WAITS=1` (pw439) | c, 1 (t3fix:35-36) | absent (no ser439, no pw439 tag in S; read) | An acb that waits on a label an in-flight GFX job writes is submitted only after that GFX work (P:21245-21262). Piece waits mode 1 | **High**: F917's black and striped character is a GFX-against-acb ordering race; arm a/c took bad shots from 55 % to 0 % (R:1695-1707). On the ten-ring module the acb hold is skipped when XQ_ACB keeps the waits on the GPU (P:21254). read + inferred | no |
| 2 | `REPLAY_HOST_ONLY=1` (ro112) | 1 (t3fix:33) | absent (no ro110/ro112; read) | A dcb replay with no GPU marks waits on nothing and writes no guest memory (P:1812-1819) | **High**: such a replay rewrote frame D's data over D+1 and rolled back labels (R:5441-5445). He saw no picture faults on priv112 lean with it (R:5486-5489). With it, the Ray Tracing page fault is gone too (R:5518-5523). read | no |
| 3 | `TS_KEEP` on by default (ts111/ts112) | on (P:1835-1836, unless "0") | absent: the replay overwrites the GPU's timestamps with the host clock (R:5460-5463) | The title's dynamic resolution: 2432x1368 to 2560x1440 against a fixed 1920x1080 (R:5499-5501) | **Medium**: resolution and sharpness, not block glitches. read + inferred | no |
| 4 | `EOP_FLIP=1` (ef439, ew*) | 1, but only if bc5-run.env has FLIP_DEFER=1 (P:15494-15497) | absent | The flip and its decompress, post and copy complete at the frame's end-of-pipe marker, not at the call (mkef439 header) | **Medium**: present order against the decompress. Its effect follows the resolution (KIT-AUDIT:191). Inactive after 12-01 13:25 (section 1). inferred | no |
| 5 | Pinned-layout words: `0443_PIN`, `XQ_GFX`/`XQ_ACB`/`XQ_RING`, `RR_RECORD`, `LABEL_UC=0`, `REL_MEM=0`, `DC_ASYNC` and `DCA_WAIT` (default on), `VA_RESIDE` | set | absent | Waits kept on the GPU, an async decompress, a present that waits for the decompress (dp113) | **Medium on the ten-ring module, none on stock**: p443 scrubs XQ on stock (KIT-AUDIT:57-59), and DC_ASYNC needs pinned (P:23463-23466). Which module his play ran on is unknown. read + inferred | no |
| 6 | `VA_DEFER=3` (va439*) | 3 (unconditional, P direct.cpp:76-81) | absent | Deferred and replaced VA unmaps | Low-medium: a stale mapping is possible in theory; no gain or effect seen on stock (KIT-AUDIT:193, 211). inferred | no |
| 7 | `FLIP_DEFER` | 1 from the old bc5-run.env (until 12-01 13:25) | off (0448d removed the row) | The flip is queued behind the frame instead of draining at the call | Low-medium: timing only, besides gating row 4. inferred | no |
| 8 | Eager import: `EAGER_GPU_WRITE=1` plus bc5-run.env's EAGER/LAZY_NAMES | 1 plus name lists | 1 (tf448 rule: every GPU-writable view, no list; S:158) | Which views are imported at map | Low: both on. The rules differ (priv: the kit's form; shared: tf448). Stale data in an unimported view is possible. inferred | no |
| 9 | Library pack / fakelib | `BC5_SYSMODULES_PACK_DIR=<game>/fakelib` (Agc, AgcDriver and Psml only, R:60) | no word; S loads the game's fakelib by itself (S `runtimeLinker.cpp:2689-2706`; backend `select.cpp:36`) | Which libSceAgc/AgcDriver/Psml run | Low: priv113's base is stage 1, which carries the same fakelib rule (0810ff69, 11-26 17:35), so both should pick the game's own copies. Not checked in a log. inferred | no (no video or audio module in that fakelib) |
| 10 | Same in both: `PASS_CONTEXT_CONTROL`, `FLIP_LABEL_PIECES` (vlon439), `DCC_PRESENT=2`, `IB_CHAIN`/`FLAT`, `AGC_EOP_IDENT`, `FLAT_APERTURE` and `_PIECES`, DMA_SYNC*, CHAIN_WRITERS | set or default | default rows or code in S (switch_defaults.hpp:147-159; S bc5LleAgc 14766-14776, 15684) | - | Not a difference. read | no |
| 11 | System version | 10.60 (lean, no word) | 10.60 | - | None. read | no |
| 12 | **vd439 `KYTY_BC5_VD2_SIZES`** (on unless "0") | in priv113 (P `libVideoDec2.cpp:51`) | **absent**: S `libVideoDec2.cpp:313, 346` still answers and requires a flat 16 MiB | Videodec2 memory answers sized from the stream | Only the movies' own picture | **High**: K/mkvd439.py:2-6 says that without it the title's movie pool gets 2 slots where it needs 4, "the decoder is never created and the movie shows black with its sound". A title can also skip a movie it cannot open. read + inferred |
| 13 | vf439 `KYTY_BC5_VD2_FILL` (on unless "0") | in priv113 (P `videoDec2Decoder.cpp:454`) | absent (S videoDec2Decoder.cpp 15b3456b, no vf439) | The decode slot is written whole: padding, and a neutral chroma tail | The movies' colour noise (R:1307, 2329) | Medium: a supporting fix for movie output. read |
| 14 | ap439 (APR result order), tc439/tp439 (pad touch and time), wt439 (window title) | in | absent as tags (S controller.cpp 25410a82 has its own `KYTY_BC5_PAD_TOUCH`, not checked) | A CPU-crash fix, touch input, title text | No (tc439 relates to a black scene under touchpad strokes, R mktc439 header) | Low |
| 15 | AJM / ATRAC9 | ajm.cpp 44e01c8b | the same 44e01c8b (atrac9_decoder.h differs: 402d5d10 against 3a76afd1) | - | No | Low. read |
| 16 | Diagnostics and catchers (fo439, fl439 catch, rb439, mg/gv/vt/vz, census and exit-ladder words) | compiled in, mostly off; the lean build keeps some (KIT-AUDIT:132-135) | absent | Timing only | Very low | no |

## Bottom line (inferred)

- **Picture:** look first at rows 1 and 2.
  - Arm c with piece waits: the GFX and acb ordering race behind the black and striped character.
  - REPLAY_HOST_ONLY: no-marks replays rewriting a later frame's data.
  - Neither exists in the shared tree. Row 3 changes resolution only; row 4 is conditional on FLIP_DEFER.
- **Opening videos:** vd439 (and vf439) are missing from the shared build. That is the direct candidate.
- **Open checks:**
  - The time of his test-shortcut play (EOP_FLIP on or off).
  - Whether that boot had the ten-ring module (row 5).
  - The box's live `t3fix0439.sh` md5.
  - Whether the shared run logs "decoder is never created" or a VideoDec2 refusal at the movie.

## 5. Checked by this session (2026-12-01 21:50, on the laptop)

- `BC5_0439_SERIAL`, `BC5_0439_PIECE_WAITS`, `BC5_0439_REPLAY_HOST_ONLY`, `TS_KEEP`, `KYTY_BC5_VD2_SIZES` and
  `KYTY_BC5_VD2_FILL` occur nowhere in the shared tree (the KytyPlus clone with series 0001-0006 applied, unit
  `9102ff4e`) or in `backend/src`. The shared `switch_defaults.hpp` carries the bake-2 rows (`IB_CHAIN`, `IB_CHAIN_FLAT`,
  `AGC_EOP_IDENT`, `FLAT_APERTURE`, `DCC_PRESENT=2`, the DMA_SYNC rows, `CHAIN_WRITERS`, `PREFIX_CHAINS`) plus
  `EAGER_GPU_WRITE=1` and `PASS_CONTEXT_CONTROL=1`. `FLAT_APERTURE_PIECES` and `FLIP_LABEL_PIECES` are read in the shared
  unit as on unless "0".
- The shared runtime linker loads a game's `fakelib/` by itself (the maintainer's decision of 2026-11-25), so the old
  shortcut's pack word and the shared build should load the same modules (not checked in a run log).
- The shortcut is `experiments/0439-third-title/k439/t3fix0439.sh` (md5 `99cf9c53`): priv113 LEAN `1fcd9d27`,
  `play439.sh`, his settings file, and **his live saves** (no save root of its own).

## 6. The one-run comparison kit: `kit/freeze/gl448.sh`

One arm per call, the same save copy, no pad input, a screenshot (spectacle, the session's Wayland and D-Bus, 10 s
bound, one at a time) at 20, 40, 60, 75, 90, 105, 120, 140, 160, 180, 200 and 220 s after the emulator is up, named by
the time each was taken. Everything of a run (the save copy, the shots, the logs, `meta.txt`) goes under
`~/bc5-data/priv/gl448/<arm>-<hhmmss>/` (mode 700).

- `GL448_ARM=old`: exactly what the shortcut ran. That is the pinned priv113 lean binary, `play439.sh`, the shortcut's
  words (copied verbatim from `t3fix0439.sh`), and his settings file **as it was before 2026-12-01 13:25**
  (`GL448_OLD_ENV`, md5 `e5030475`, with `FLIP_DEFER=1`, which the EOP flip needs). The lean session is taken as the
  shortcut did. Only safety measures differ: a COPY of his save (`play439.sh`'s `cd ~/bc5-work` replaced by the run's
  own directory, checked), its logs in the run's directory, and a 240 s bound.
- `GL448_ARM=shared`: bake 0448d through `play-any.sh` and `play-title.sh`, his current settings file, the same save
  copy (as `fr448.sh` does it), no word.
- Both lean (`GL448_LEAN=1`). Refusals: a running emulator, the box lock, a GPU kernel line on this boot, a binary that
  is not the pinned one, an old settings file that is not the pinned one or names a save root. `DRY=1` makes every
  check and the derived launcher and starts nothing.
- Checked on the laptop: `bash -n`; `DRY=1` of the shared arm on a stand-in home (the derived title script differs in
  its one `cd` line; the save copy reads as the original); the old arm's `play439.sh` derivation on the branch's copy
  (its `cd` and its four log paths replaced, nothing left pointing at `~/bc5-work`'s logs or working directory); the
  old arm refuses without the pinned binary. **Not checked:** a run; that the box's live `play439.sh` is the branch's
  copy (the derivation's checks stop the run if it is not).

**The pair to look at:** run `old` then `shared` on one boot (no reload, no hold, so no freeze is expected), then
compare the shots at equal times. If the old arm shows the scene clean and the shared one shows the old defect (the
character black or striped, lighting missing in blobs), row 1 (`SERIAL=c`) and row 2 (`REPLAY_HOST_ONLY`) are the
candidates. The first one-variable test is then the old arm with `BC5_0439_SERIAL=0`, or a port of arm c to the shared
tree behind a switch. Arm c is not the console's order (F917), so it is a stand-in until the GPU-kept waits are ported.
**The opening videos:** in the shared build's log, at the movie, look for a VideoDec2 refusal or a decoder that is
never created (row 12, `KYTY_BC5_VD2_SIZES`: the title then gets 2 movie slots where it needs 4). This is a different
cause from the picture defect.
