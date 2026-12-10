# rw451: does the BC-250's CP run PACKET3_REWIND natively?

A standalone libdrm_amdgpu tool (exp 0451, tag rw451). It answers one question for the in-place plan: does the
gfx1013 command processor wait at a REWIND (0x59) until VALID (dword 1, bit 31) is set, and then fetch the words
after it fresh? It can be rerun after an image or module update.

- `rw451.c`: the tool. Without `--submit` it only prints its IBs (CLAUDE.md rule 5). The cases (each in a fresh
  context and buffer) are explained in its header: `base` (VALID set at the submit), `hold` (VALID clear, the tail's
  value changed by the CPU before VALID is set), `late` (VALID clear, the tail a NOP placeholder replaced by a
  WRITE_DATA after the submit), and `never` (VALID never set).
  - `--mtype nc|uc|cc|wc`: the buffer's GPU mapping. The default mapping is MTYPE_NC, as `gmc_v10_0_get_vm_pte`
    gives it.
- `build.sh`: builds on the box with the host toolchain.
- `run.sh <outdir> [nc] [never]`: the standard pass, gfx ring 0 and compute ring 0 with MTYPE_UC and MTYPE_CC.
  `nc` adds the default mapping on the compute ring only. `never` adds VALID-never-set on the compute ring. Take
  BOX-LOCK first.
- `raw/`: the tool's output of 2026-12-07 (kernel 7.3.5-ogc3.1.fc45 with the ten-ring module at nohole 4,
  libdrm 2.4.134-2, Mesa 26.3.1-2). Kernel lines are quoted below.

## Result (2026-12-07)

| Run (`raw/`) | Ring | Mapping | base | hold: before VALID | hold: after VALID | late: after VALID |
|---|---|---|---|---|---|---|
| a | gfx | default (NC) | A B C = 1 | A=0 B=0, fence open | **never moved** (4 s) | queued behind hold |
| b | compute | default (NC) | A B C = 1 | A=0 B=0 | **never moved** | queued behind hold |
| c, d | compute | UC | A B C = 1 | A=1 B=0 C=0, fence open | B=2 after 0.16 ms, C=1, fence | B=3 after 0.16 ms |
| e | gfx | UC | A B C = 1 | A=1 B=0 C=0 | B=2 at once | B=3 at once |
| f, g | compute, gfx | CC | A B C = 1 | A=1 B=0 C=0 | B=2 | B=3 (gfx) |
| h | both | UC, CC | `run.sh`'s full pass: all as in c to g | | | |
| d | compute | UC, `never` | | fence -62 (ETIME) at 10.26 s, A=1 B=0 C=0; context RESET and GUILTY | | |

Times "after VALID" are the CPU's poll step (0.1 ms sleep), not a CP measurement.

The kernel's lines:
- a: `ring gfx_0.0.0 timeout, signaled seq=1178, emitted seq=1179`, `Process rw451`, `Ring gfx_0.0.0 reset failed`.
  gpu-watch then crashed the kernel for a reboot (06:16:27).
- b: `ring comp_1.1.0 timeout, signaled seq=4, emitted seq=5`, `reset succeeded`.
- d (never): `ring comp_1.1.0 timeout, signaled seq=14, emitted seq=15`, `reset succeeded`.
- No VM fault in any run.

**Reading:**
- **The CP implements REWIND natively on both the gfx ring (PFP) and a compute ring (MEC).** It stops at a REWIND
  whose VALID is clear and polls memory: no interrupt, and no kernel action until the kernel's own lockup_timeout.
  When the CPU sets VALID, it goes on within the poll step.
  - The words after the REWIND are fetched fresh. A value changed after the submit ran with its new value (B=2). A
    packet written after the submit over a NOP placeholder ran (B=3).
  - This is the console's semantics.
- **It needs the command memory mapped MTYPE_UC or MTYPE_CC.** With the default MTYPE_NC the CP re-reads the REWIND
  dword from a stale GL2 line and never sees VALID. The WRITE_DATA before it was also not visible to the CPU before
  the hang (A=0), being still in GL2.
  - On the gfx ring this ended in a failed ring reset and a reboot. Run the default mapping only on a compute ring.
  - Exp 0016 met the same GL2 staleness for IB fetches, which is why BC5's scratch is mapped UC (`direct.cpp`, the
    scratch's flags comment).
- **VALID never set:** the job holds until the kernel's ring timeout (lockup_timeout 10 s on this box). The compute
  ring's reset succeeds. On the gfx ring the reset failed in run a.
- **REWIND in an IB2 (2026-12-08, `--ib2 call|chain`, gfx ring 0, MTYPE_CC, kernel 7.3.5-ogc3.1):** holds as at IB1
  level. `call`: the IB1 calls the case's IB with INDIRECT_BUFFER. `chain`: the IB1 calls an 8-dword IB2 that CHAINs
  to the case's IB (rn451's shape). base, hold and late all pass in both: B=0, C=0, E=0 while VALID is clear; B, C
  and then E=1 (written by the IB1 after the return) right after VALID is set; fence signalled; no kernel line.
  Records `raw/ib2-20261208/`.
- **Not tested:** MEC's `offload_enable` bit (24); an IB2 REWIND on a compute ring; and long holds (seconds) beyond
  the 200 ms used here, other than the never case.
