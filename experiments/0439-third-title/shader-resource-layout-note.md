# 0439 — what a shader binary says about its resources (design note)

Status: facts only, nothing built. Question: can the shader binaries tell, per dispatch, which user-data SGPRs (and
table entries behind them) hold a V#, T# or pointer, replacing EAGER and the blind table scan?

Sources (local checkouts, public GPL/MIT code only, nothing downloaded):
KytyPS5 `refs/KytyPS5_KytyPS5` @ 4644c529; AnyPS5 `refs/boykopovar_AnyPS5` @ 27c88a8d; KytyPlus `refs/Coder787-source_KytyPlus`
@ 3eee96a6; shadPS4 `refs/shadps4-emu_shadPS4` @ 60c42b92; Kyty `refs/InoriRus_Kyty` @ 4733b7e1; BC5 @ 298fdccb.
Paths below are relative to those roots.

## 1. What PS5 / AGC shader binaries carry

**The AGC shader header.** The title passes a header and its code to `sceAgcCreateShader(dst, header, code)`. Both
re-implementations read it the same way: magic `0x34333231`, version `0x18`, self-relative pointers to `cx_registers`,
`sh_registers`, `user_data`, `specials`, input and output semantics (KytyPS5 `src/libs/agc.cpp:605-656`;
AnyPS5 `core/libs/prx/libSceAgc/Shader/src/CreateShader.cpp:44-54`, `Shader/include/ShaderConstants.hpp:34-35`).

**The user-data block** (`ShaderUserData`, KytyPS5 `src/graphics/shader/shader.h:247-259`):
- `direct_resource_offset[direct_resource_count]`: one user-SGPR index per *direct resource type*, `0xffff` = unused. The
  types (KytyPS5 `src/graphics/shader/shaderBindings.h:12-25`, the same in AnyPS5 `ShaderConstants.hpp:85-100`):
  0 GdsCounterRange, **1 ShaderResourceTable**, 2 SubPtrFetchShader, 3 PtrSoBufferTable, 4 PtrInternalGlobalTable,
  **5 PtrExtendedUserData**, 6 GsFlags, 7 GdsMemoryRange, **8 PtrVertexBufferTable**, 9 StereoXOffset,
  **10 PtrVertexAttribDescTable**.
- `sharp_resource_offset[4]` / `sharp_resource_count[4]`: four lists of `ShaderSharp {offset_dw:15, size:1}`.
- `eud_size_dw`, `srt_size_dw`: sizes of the extended user data and of the SRT.

What this gives: **which user SGPR holds the SRT pointer, the EUD pointer, and the vertex tables**, plus four
typed lists of sharp offsets. What the four lists mean (which index is V#, T#, S#, …; whether `offset_dw` counts in user
data, EUD or SRT; what `size` selects): **not determined**. Neither project interprets them. AnyPS5 only copies them when
it fuses shaders (`core/libs/prx/libSceAgc/Misc/src/ShaderFusion.cpp:180, 223-260`); its test puts one sharp in list 1 at
`offset_dw` 12 with `eud_size_dw` 4 (`libSceAgc/tests/ShaderFusion.cpp:84-86, 170`), a synthetic case, not evidence.
**The SRT's internal layout (which SRT dword is a V#, T# or nested pointer) is not described by any header field these
sources read**; only its size is.

**What the projects actually use:**
- KytyPS5 reads only the vertex-table SGPRs from the header (`src/graphics/shader/shaderVertexMetadata.cpp:8-50`). Every
  other resource comes from an instruction-level SRT walker: `src/graphics/shader/recompiler/ir/passes/SrtWalker.{h,cpp}`
  (1,260 lines), `ResourceTracking.cpp` (4,158 lines, `TrackResources` at 4152). The walker takes the dispatch's user
  data and a guest-memory reader (`SrtWalker.h:12-20` `SrtRuntime`): it needs runtime values.
- AnyPS5 is the same: the header is read for vertex fetch (`core/libs/prx/libSceAgcDriver/Graphics/src/ShaderInputState.cpp:200-230`),
  resources come from its own RDNA decoder (`core/shader/recompiler/RdnaDecoder/src/RdnaScalarOpDecoder.cpp`,
  `RdnaMemoryOpDecoder.cpp`, `RdnaImageOpDecoder.cpp`) and SRT walker (`core/shader/recompiler/Optimization/include/Optimization/SrtWalker.hpp`,
  `UserDataUse.hpp:10-15`: 64 tracked words, reads as (address, offset) pairs).
- KytyPlus (our host) only logs the block (`src/libs/agc.cpp:363-385`).

**The PS4 comparison.** PS4 binaries end in an `OrbShdr` footer with `num_input_usage_slots`, `is_srt`,
`is_srt_used_info_valid`, `is_extended_usage_info` (shadPS4 `src/video_core/amdgpu/regs_shader.h:16-36`). Kyty reads the
4-byte `ShaderUsageSlot {type, slot, start_register, flags}` list before the usage masks (`source/emulator/src/Graphics/Shader.cpp:37-73, 937`)
and maps types: 0x00 read-only resource, 0x01 sampler, 0x02 constant buffer, 0x04 read-write resource, 0x1b
extended-user-data pointer (`Shader.cpp:1405-1490`). shadPS4 today reads the footer only for length and hash
(`regs_shader.h:231-257`) and gets resources from instructions (`FlattenExtendedUserdataPass`, `src/shader_recompiler/recompiler.cpp:110`).
**The PS5 equivalent of the usage slots is the `ShaderUserData` block above**, as far as these sources show; a
per-slot read-only vs read-write flag like PS4 type 0x00/0x04 is **not determined** for PS5.

## 2. What BC5 already parses

- The "name tables" (AnyPS5's (hash, code, 0) triples) are **register-name tables** of libSceAgc's register defaults
  (`Documents/bc5-private/reimpl-agc-psml/crosscheck/anyps5/RegisterDefaultsData.hpp`, private tree). They say nothing
  about shader resources.
- `backend/kytyplus-patches/0001-bc5-lle-agc.patch` has no `sceAgcCreateShader` hook and no use of `direct_resource_offset`
  or `sharp_resource_offset` (grep, 298fdccb). It patches title shader code at the instruction level (the loop-bound
  trampoline, around line 50835) but does not decode resources.
- Offline only: `experiments/0297-sync-label-watch/gcnstores.pl` (99 lines, Perl) walks gfx10 encodings and prints stores
  and the SMEM loads that fill their descriptor SGPRs. It gave F363 (`docs/HANDOFF.md:446`): the 0x11d03a… family
  stores only through V#/T# from the table at user SGPRs 12-13, one V# chained via slot +0x80 to +0x680. Its opcode
  tables are TODO(verify). Earlier work used `llvm-mc -mcpu=gfx1013` on the box (exp 0013 README line 15).

## 3. The instruction-decode route

What it takes:
- A gfx10 length decoder for every encoding (SMEM 64-bit, VOP3/VOP3P, MUBUF/MTBUF/MIMG incl. NSA, FLAT, DS, EXP,
  literals); full semantics only for SMEM, scalar moves/adds/and/or, and memory ops with SRSRC/SSAMP/SADDR.
- A forward scalar dataflow over the CFG tagging each SGPR "user SGPR n", "load (base, offset, width)", "constant" or
  "unknown". `s_load_dwordx4/x8` from a user pair → V#/T# candidates at fixed offsets; `s_load_dwordx2` → nested
  pointer, followed; `s_buffer_load` through a V# → constant data that can be a pointer (F363's +0x680 case).
- Classification by use: SRSRC of `buffer_store*`/`buffer_atomic*` → written V#; of `image_store*`/`image_atomic*` →
  written T#; `global_store` SADDR → written pointer; VGPR-only flat addresses → unresolved.
- Output per program: (user SGPR, offset chain, kind, read/write). At submit only those dwords are read and decoded,
  replacing the blind scan.

Cost: one walk per program, cached by address plus a code hash (KytyPS5 hashes the code with XXH3,
`src/graphics/shader/shader.cpp:59-68`); per dispatch a few reads per chain.

Exactness:
- Exact for fixed-offset loads and fixed chains (the F363 shape).
- SGPR-computed indices need value tracking; affine forms can be bounded (KytyPS5 `SrtWalker.h:55-80` `AffineIndex`),
  others become "whole table from here".
- Descriptors built in code, `s_getpc`-relative tables, `v_readfirstlane` of VGPR-loaded descriptors, table choice by
  branch: union or fall back to the existing path. VGPR-addressed stores: not resolvable statically.
- Tables are read at submit; a CPU write between submit and execution is missed (as today; F368: the tables sit in
  shared memfd mappings).

## 4. Comparison

| | Header metadata (`ShaderUserData`) | Instruction decode |
| --- | --- | --- |
| Availability | Only if BC5 captures the header at `sceAgcCreateShader` (not hooked today) or finds it in memory; code alone does not lead to it | Code address is in `COMPUTE_PGM_LO/HI` of every dispatch; always available |
| What it names | SRT / EUD / vertex-table SGPRs (certain); four sharp lists (meaning not determined); no SRT interior, no read/write | Every descriptor that reaches a memory op, with read/write, inside the SRT and nested chains |
| Exactness | Exact for what it covers, if the field meanings are right | Exact for static chains; over-approximates dynamic indexing; misses VGPR-addressed stores |
| Cost | Near zero per dispatch | One walk per program (cached); small reads per dispatch |
| Risk | Field meanings from two re-implementations, not from a console; misses everything inside the SRT | Decoder bugs (gcnstores' opcodes unverified); a missed form under-maps a write target |

They combine: the header names the SRT/EUD SGPRs, the walker what lies behind them.

## Open questions

1. Meaning of `sharp_resource_offset[0..3]`, of `offset_dw` (relative to user data, EUD or SRT?) and of `size`.
2. Does the header carry read/write usage anywhere (the PS4 0x00 vs 0x04 distinction)?
3. Does the third title's code keep the header beside the code at a fixed relation, or only pass it through
   `sceAgcCreateShader`? Is that export reached in BC5's LLE path (original module or the re-creation)?
4. How often do the third title's programs use SGPR-computed indices or VGPR-addressed stores (the walker's fallback rate)?
5. Can the walker run purely statically, or does it need table contents (KytyPS5 and AnyPS5 both read guest memory)?
6. Check gcnstores' opcode tables against LLVM's gfx10 tables before any reuse.
