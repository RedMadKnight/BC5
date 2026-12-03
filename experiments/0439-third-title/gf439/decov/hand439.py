# SPDX-License-Identifier: GPL-2.0
# BC5 exp 0439 (tag decov439): six hand-assembled gfx10 programs for decov439's self-test, one store each, one per class.
#   python3 hand439.py <dir>   -> <dir>/hand-{user,table1,table2,other,flat,mov-user}.bin
# Encodings from the decoder's own field layout (ShaderDecoder.cpp, MemoryOps.cpp at f266548): SMEM s_load_dwordx2/x4
# (op 1/2, sdata<<6, sbase/2; word 2 offset, soffset null 0x7d<<25), MUBUF buffer_store_dword (op 0x1c; word 2 srsrc/4<<16,
# soffset 0x80 = inline 0), FLAT global_store_dword (seg 2, op 0x1c; saddr off 0x7d), SOP2 s_add_u32, SOP1 s_mov_b32,
# s_waitcnt lgkmcnt(0), s_endpgm.
import os
import struct
import sys

END, WAIT = 0xBF810000, 0xBF8CC07F
STORE_S4 = (0xE0700000, 0x80010000)  # buffer_store_dword v0, off, s[4:7], 0
PROGRAMS = {
    "user": (0xE0700000, 0x80000000, END),  # the store's s[0:3] are user data
    "table1": (0xF4080100, 0xFA000010, WAIT, *STORE_S4, END),  # s_load_dwordx4 s[4:7], s[0:1], 0x10
    "table2": (0xF4040080, 0xFA000008, WAIT, 0xF4080101, 0xFA000020, WAIT, *STORE_S4, END),  # via s[2:3] = [s[0:1]+8]
    "other": (0x80049004, *STORE_S4, END),  # s_add_u32 s4, s4, 16: computed
    "flat": (0xDC708000, 0x007D0100, END),  # global_store_dword v[0:1], v1, off
    "mov-user": (0xBE840300, 0xBE850301, *STORE_S4, END),  # s_mov_b32 s4, s0; s_mov_b32 s5, s1: copies of user data
}


def main() -> int:
    out = sys.argv[1]
    for name, words in PROGRAMS.items():
        with open(os.path.join(out, f"hand-{name}.bin"), "wb") as f:
            f.write(struct.pack(f"<{len(words) + 1}I", *words, 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
