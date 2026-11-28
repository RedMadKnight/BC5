// BC5 exp 0443, section 33.13: eopwait4's float-atomic shader (gfx1013). s[0:1] = F's VA (COMPUTE_USER_DATA_0/1).
// Every lane: F[0] = fmax(F[0], 1.0), no return. Assembled on the box:
//   clang --target=amdgcn-amd-amdhsa -mcpu=gfx1013 -x assembler -c fatom.s -o fatom.o
//   llvm-objcopy -O binary --only-section=.text fatom.o fatom.bin
.text
  v_mov_b32 v0, 0
  v_mov_b32 v1, 1.0
  global_atomic_fmax v0, v1, s[0:1]
  s_waitcnt_vscnt null, 0x0
  s_endpgm
