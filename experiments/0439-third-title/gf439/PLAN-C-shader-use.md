# Plan (c): import decided by each shader's declared use of its resources (11-28; a written plan, no code)

The rule: at a submit, before the job runs, every resource that a bound shader writes is imported:
- a buffer behind a `buffer_store*`, `buffer_atomic*` or `tbuffer_store*`;
- an image behind an `image_store*` or `image_atomic*`.

A resource the shaders only load is not imported by this rule; the by-data import covers it as today. There is no race by
construction: the decision is made from the program and the bound descriptors before the GPU runs the job. What a shader
writes through an address it computes (`global_store*`, `flat_store*`, `global_atomic*`) cannot be named this way; for
that memory the arming form (gf439) stays as the stop-gap.

## What the tree has today

- **A decoder for the title's shaders:** KytyPlus's shader recompiler, about 40,500 lines in `src/graphics/shader`.
  - `Decoder::DecodeProgram(code, decoded, error)` turns a program into `Instruction`s with typed operands
    (`ShaderDecoder.cpp`, 1,221 lines; called from `ShaderRecompiler.cpp:670`).
  - Its opcode table (`decompiler/gcn/shader_recompiler/frontend/opcodes.h`, 2,708 lines) has the `BUFFER_*`,
    `BUFFER_ATOMIC_*`, `IMAGE_*` and `GLOBAL_*` families.
  - It is used by KytyPlus's Vulkan path. BC5's direct path never calls it: it runs the native binaries.
  - TODO(verify): how many of the titles' programs it decodes without an unknown opcode. To be measured first (step 1).
- **The runtime side:**
  - dt412's walk reads a command buffer's user data (SET_SH_REG, SET_SH_REG_INDEX, loaded tables), follows pointers one
    or two tables deep, and imports by `direct_force`.
  - The program address of a dispatch is visible in the same stream: COMPUTE_PGM_LO/HI, SH register 0x20c (exp 0439's
    di439 reads it). For draws: SPI_SHADER_PGM_LO/HI_PS/VS/GS/HS/ES/LS. TODO(verify): the gfx10 offsets, against Mesa
    `gfx10.json`.
- **What the PS5 headers do not give:** `sceAgcCreateShader`'s `ShaderUserData` block names the user SGPRs of the SRT,
  EUD and vertex tables, plus four typed lists of sharp offsets whose meaning no source determines. There is no
  read-only / read-write flag per slot, unlike PS4's usage slots (`shader-resource-layout-note.md`, sections 1-2). So the
  use has to come from the instructions.
- **References (GPL, read, not ported yet):**
  - KytyPS5 `src/graphics/shader/recompiler/ir/passes/SrtWalker.{h,cpp}` (1,260 lines) and `ResourceTracking.cpp`
    (4,158 lines): instruction-level tracking from the user data through `s_load` to the descriptor.
  - AnyPS5 `core/shader/recompiler/Optimization/include/Optimization/SrtWalker.hpp`.

## What (c) needs on top

1. **Program capture per draw/dispatch:** the PGM_LO/HI values at each draw or dispatch packet, in dt412's walk. About
   60 lines.
2. **A decode cache:** one decode per program, keyed by address and a hash of its first 4 KiB, invalidated on a write to
   the code page. About 80 lines.
3. **A provenance pass over the scalar code:** for each store or atomic, where its resource quad or octet comes from.
   - The cases: user SGPRs directly; an `s_load_dwordx4/x8` from a user-data pointer plus a constant offset; a second
     `s_load` behind that, from a table pointer plus a constant offset.
   - A forward pass over SGPRs with constant propagation for `s_mov`, `s_add_u32` / `s_addc_u32` on pointer pairs, and
     `s_load` with an immediate or SGPR-constant offset. Anything else is recorded as "unknown".
   - About 500-700 lines, the core of the work. The references above show the patterns; they are not to be ported whole.
4. **Runtime resolution at the submit:** for each written resource, read its descriptor through the user data and the
   tables (dt412's `read`, and gf439's `view_read` for a table under a guest view), decode the V# or T# span (dt439's
   T# decoder exists), and import (`direct_force`). About 200 lines.
5. **Unit tests:** the provenance pass on hand-assembled programs (each pattern, and the unknown cases), the span
   decoders, the cache. About 300 lines.
6. **A census mode first** (normal build only): per program, the written resources found and the unknown ones. At each
   GPU-first chunk the arming form's detector finds, whether (c) would have named it in time. That count is the measure
   of (c) against the third title's 1,071-1,103 GPU-first chunks of 11-26. About 150 lines.

**Size:** about 1,300-1,500 lines with the tests. **Time:** about 4-6 days to a census build with its numbers, then about
2 days to a live build with its bake checks. The decoder's coverage of the titles' programs is the main unknown (step 1
measures it before anything else is built).

## What (c) cannot see

- **Stores through computed addresses** (`global_store*`, `flat_store*`, `global_atomic*`, scratch): the address is in
  VGPRs. (c) can only say that the program writes memory somewhere, and which pointers its user data holds. Here the
  arming form stays: the views behind such a program's user-data pointers are armed and scanned every 0.1 s.
- **Descriptors picked by an index computed at run time** (bindless tables indexed by `v_readfirstlane` or an SGPR
  computed from data): the table is known, not the entry. Fallback: import the table's referenced resources whose
  descriptors are store-capable, or arm their views.
- **Pointers the GPU itself writes into memory and a later job uses** (a compute pass building a list of addresses).
  Not visible before the GPU writes them: arming.
- **Writes by the command processor:** RELEASE_MEM / WRITE_DATA / DMA_DATA destinations are packet operands, already
  imported by the shared path. Not a shader matter.
- **Programs the decoder cannot decode:** counted in the census. Their resources fall back to the arming form.

## Where it stands against the arming form

(c) is the rule; the arming form is its stop-gap for the memory (c) cannot name. Run in that order:
1. the arming form's chain (gf2chain439.sh): the first title's memory, and the third title's starts;
2. the census of (c);
3. (c) live, with the arming form still on for unnamed memory.
