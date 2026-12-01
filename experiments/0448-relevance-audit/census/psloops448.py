#!/usr/bin/env python3
# BC5 exp 0448 (tag ps448): does a shader program loop, and on what does each loop depend. Runs ON THE BOX ONLY.
# Input: the code of one program as BC5_DIRECT_SHADER_DUMP writes it (<capture>/gc/shader-<address>.bin: up to 64 KiB
# from the program's first instruction). The file is a title's code: it is read here and nowhere else, and this
# script prints NO code byte and NO instruction text. Its own listing (instruction places and classes, for a reader
# at the box) goes to the file named with --listing, which stays on the box.
# Printed, numbers only: the size decoded and whether the decode is consistent; the loops (backward branches): their
# places as instruction indexes, sizes, the branch kind; per loop the memory reads inside it (scalar loads, buffer
# loads, image reads), for each the resource's register group and, traced one step back, the user-data register pair
# and offset its descriptor was loaded from; and whether a compare inside the loop reads a register that a load of
# the same loop wrote (a bound, an exit condition or a next index that comes from memory).
#   python3 -I psloops448.py <shader-....bin> [--listing <file on the box>] [--selftest-only]
# The decoder is this file's own (the host has no disassembler): instruction LENGTHS and a few classes for GFX10
# (gfx1013), from LLVM's AMDGPU target description (llvm/lib/Target/AMDGPU: SIInstrFormats.td, SOPInstructions.td,
# VOPInstructions.td, SMInstructions.td, BUFInstructions.td, MIMGInstructions.td; LLVM 21). TODO(verify): every
# encoding fact below is checked by the self-test only as far as the box's clang assembles the test program
# (clang --target=amdgcn, the private toolchain); where it cannot, the result line says "decoder not verified".
# Two checks are made on every input whatever the self-test says: the decode must reach an end-of-program instruction
# on an instruction boundary, and every branch target must be an instruction boundary. A failed check is printed and
# the loops are then not to be trusted.
import os
import struct
import subprocess
import sys
import tempfile

SOPP_BRANCH = {2: 'always', 4: 'scc0', 5: 'scc1', 6: 'vccz', 7: 'vccnz', 8: 'execz', 9: 'execnz'}
SOPP_ENDPGM = 1


def length_and_class(w, nxt):
    """(words, class, detail) of the instruction starting with word w (nxt: the following word or 0)."""
    if w >> 31 == 0:
        top7 = w >> 25
        lit = (w & 0x1ff) == 255
        if top7 == 0x3f:
            return 1 + lit, 'vop1', None
        if top7 == 0x3e:
            return 1 + lit, 'vopc', None
        op = (w >> 25) & 0x3f
        if op in (32, 33, 55, 56):          # v_madmk/v_madak_f32, v_fmamk/v_fmaak: a constant word always follows
            return 2, 'vop2', None
        return 1 + lit, 'vop2', None
    if w >> 30 == 2:
        if w >> 23 == 0x17f:                # SOPP
            op = (w >> 16) & 0x7f
            simm = w & 0xffff
            simm = simm - 0x10000 if simm & 0x8000 else simm
            if op == SOPP_ENDPGM:
                return 1, 'end', None
            if op in SOPP_BRANCH:
                return 1, 'branch', (SOPP_BRANCH[op], simm)
            return 1, 'sopp', None
        if w >> 23 == 0x17e:                # SOPC: a compare of scalars
            return 1 + ((w & 0xff) == 255 or ((w >> 8) & 0xff) == 255), 'sopc', (w & 0xff, (w >> 8) & 0xff)
        if w >> 23 == 0x17d:                # SOP1
            return 1 + ((w & 0xff) == 255), 'sop1', ((w >> 16) & 0x7f, w & 0xff)
        if w >> 28 == 0xb:                  # SOPK
            return 1 + (((w >> 23) & 0x1f) == 21), 'sopk', ((w >> 16) & 0x7f,)
        return 1 + ((w & 0xff) == 255 or ((w >> 8) & 0xff) == 255), 'sop2', ((w >> 16) & 0x7f, w & 0xff, (w >> 8) & 0xff)
    enc = w >> 26
    if enc == 0x32:                         # VINTRP
        return 1, 'vintrp', None
    if enc == 0x3d:                         # SMEM (GFX10)
        # second word: the offset in bits 20:0, an offset register in bits 31:25 (0x7d: none)
        return 2, 'smem', ((w & 0x3f) * 2, (w >> 6) & 0x7f, (w >> 18) & 0xff, nxt & 0x1fffff, 1 if (nxt >> 25) == 0x7d else 0)
    if enc == 0x38:                         # MUBUF
        return 2, 'mubuf', (((nxt >> 16) & 0x1f) * 4, (w >> 18) & 0xff, (nxt >> 8) & 0xff)
    if enc == 0x3a:                         # MTBUF
        return 2, 'mtbuf', (((nxt >> 16) & 0x1f) * 4, (w >> 15) & 0xf, (nxt >> 8) & 0xff)
    if enc == 0x3c:                         # MIMG, with its extra address words
        return 2 + ((w >> 1) & 3), 'mimg', (((nxt >> 16) & 0x1f) * 4, (w >> 18) & 0xff, (w >> 8) & 0xff)
    if enc in (0x35, 0x33, 0x34):           # VOP3 and its packed form: a constant word when an operand is 255
        lit = (nxt & 0x1ff) == 255 or ((nxt >> 9) & 0x1ff) == 255 or ((nxt >> 18) & 0x1ff) == 255
        return 2 + lit, 'vop3', ((w >> 16) & 0x3ff, w & 0xff)
    return 2, 'other64', None


def decode(code):
    n = len(code) // 4
    dw = struct.unpack('<%dI' % n, code[:n * 4])
    ins, i, end, far = [], 0, None, 0
    while i < n:
        ln, cls, det = length_and_class(dw[i], dw[i + 1] if i + 1 < n else 0)
        ins.append((i, ln, cls, det))
        if cls == 'branch':
            far = max(far, i + 1 + det[1])
        if cls == 'end':
            end = i
            if far <= i:        # no branch goes past this end: the program is over (a program may have several ends)
                break
        i += ln
    return dw, ins, end


def analyse(code):
    dw, ins, end = decode(code)
    at = {i: k for k, (i, ln, cls, det) in enumerate(ins)}
    out = {'words': (end + 1) if end is not None else len(dw), 'instructions': len(ins), 'reached_end': end is not None, 'bad_targets': 0, 'loops': []}
    for k, (i, ln, cls, det) in enumerate(ins):
        if cls != 'branch':
            continue
        tgt = i + 1 + det[1]
        if tgt not in at:
            out['bad_targets'] += 1
            continue
        if tgt > i:
            continue
        body = ins[at[tgt]:k + 1]
        loads, wrote_s, wrote_v, cmp_from_load = [], set(), set(), False
        for (j, ln2, c2, d2) in body:
            if c2 == 'smem' and d2[2] <= 12:           # the loads (0-4 s_load_dword, 8-12 s_buffer_load_dword)
                src = trace_desc(ins, at[j], d2[0], 2)
                loads.append(('scalar load' if d2[2] <= 4 else 'scalar buffer load', 's[%d:%d]' % (d2[0], d2[0] + 1), d2[3], src))
                wrote_s.add(d2[1])
            elif (c2 == 'mubuf' and (d2[1] < 4 or 8 <= d2[1] < 16)) or (c2 == 'mtbuf' and d2[1] < 4):   # the loads; 4-7 are the format stores
                loads.append(('buffer load', 's[%d:%d]' % (d2[0], d2[0] + 3), None, trace_desc(ins, at[j], d2[0], 4)))
                wrote_v.add(d2[2])
            elif c2 == 'mimg':
                loads.append(('image read', 's[%d:%d]' % (d2[0], d2[0] + 7), None, trace_desc(ins, at[j], d2[0], 8)))
                wrote_v.add(d2[2])
            elif c2 == 'sopc' and (d2[0] in wrote_s or d2[1] in wrote_s):
                cmp_from_load = True
            elif c2 == 'vopc':
                w = dw[j]
                if ((w & 0x1ff) >= 256 and (w & 0xff) in wrote_v) or ((w >> 9) & 0xff) in wrote_v:
                    cmp_from_load = True
        out['loops'].append({'from': at[tgt], 'to': k, 'instructions': k - at[tgt] + 1, 'branch': det[0], 'loads': loads, 'compare_reads_a_loaded_register': cmp_from_load})
    return out, ins


def trace_desc(ins, k, reg, width):
    """One step back: the scalar load before instruction k that wrote the register group starting at reg."""
    for (j, ln, cls, det) in reversed(ins[:k]):
        if cls == 'smem' and det[2] <= 12 and (det[2] & 7) <= 4:
            if det[1] <= reg < det[1] + (1 << (det[2] & 7)):
                return 'loaded from s[%d:%d] + 0x%x%s' % (det[0], det[0] + 1, det[3], ' + a register' if det[4] == 0 else '')
    return 'a register group set before the program or not by a scalar load (user data registers s[%d..])' % reg


def report(path, listing):
    code = open(path, 'rb').read()
    res, ins = analyse(code)
    print('ps448: %s: %d bytes read, %d words decoded as %d instructions; reached an end-of-program instruction: %s; branch targets off an instruction boundary: %d'
          % (os.path.basename(path), len(code), res['words'], res['instructions'], 'yes' if res['reached_end'] else 'NO', res['bad_targets']))
    ok = res['reached_end'] and res['bad_targets'] == 0
    print('ps448: decode consistent: %s' % ('yes' if ok else 'NO (the loops below are not to be trusted)'))
    print('ps448: loops (backward branches): %d' % len(res['loops']))
    kinds = {}
    for (i, ln, cls, det) in ins:
        kinds[cls] = kinds.get(cls, 0) + 1
    print('ps448: branches %d (forward %d), scalar loads %d, buffer reads or writes %d, image reads %d, end-of-program instructions %d'
          % (kinds.get('branch', 0), kinds.get('branch', 0) - len(res['loops']), kinds.get('smem', 0), kinds.get('mubuf', 0) + kinds.get('mtbuf', 0), kinds.get('mimg', 0), kinds.get('end', 0)))
    for n, lp in enumerate(res['loops']):
        print('ps448: loop %d: instructions %d..%d (%d), branch on %s; memory reads inside: %d; a compare inside reads a register a load of this loop wrote: %s'
              % (n + 1, lp['from'], lp['to'], lp['instructions'], lp['branch'], len(lp['loads']), 'yes' if lp['compare_reads_a_loaded_register'] else 'no'))
        seen = {}
        for kind, grp, off, src in lp['loads']:
            key = (kind, grp, src)
            seen[key] = seen.get(key, 0) + 1
        for (kind, grp, src), c in seen.items():
            print('ps448:    %d x %s through %s; that group: %s' % (c, kind, grp, src))
    if listing:
        with open(listing, 'w') as fh:
            os.chmod(listing, 0o600)
            for k, (i, ln, cls, det) in enumerate(ins):
                fh.write('%5d word %5d len %d %s %s\n' % (k, i, ln, cls, '' if det is None else det))
        print('ps448: listing (classes and places, no code) written to %s' % listing)
    return ok


SELFTEST_ASM = '''
    s_load_dwordx4 s[8:11], s[2:3], 0x10
    s_mov_b32 s0, 0x12345678
loop:
    buffer_load_dword v1, v0, s[8:11], 0 idxen
    v_madak_f32 v2, v0, v1, 0x3f800000
    v_cmp_ne_u32 VCC, 0, v1
    s_cbranch_vccnz loop
    v_mov_b32 v3, 0x40000000
    image_sample v[4:7], [v0, v1], s[16:23], s[24:27] dmask:0xf dim:SQ_RSRC_IMG_2D
    v_fma_f32 v2, v0, v1, v3
    s_buffer_load_dword s4, s[8:11], 0x20
    s_cmp_lt_u32 s4, 0x100
    s_endpgm
'''
# what LLVM 21's assembler made of that program on the box (2026-11-30, clang --target=amdgcn-amd-amdpal
# -mcpu=gfx1013 -mwavefrontsize64): the words of a test program of this file's own, kept as the off-box check
SELFTEST_WORDS = (0xf4080201, 0xfa000010, 0xbe8003ff, 0x12345678, 0xe0302000, 0x80020100, 0x42040300, 0x3f800000,
                  0x7d8a0280, 0xbf87fffa, 0x7e0602f4, 0xf0800f0a, 0x00c40400, 0x00000001, 0xd54b0002, 0x040e0300,
                  0xf4200104, 0xfa000020, 0xbf0aff04, 0x00000100, 0xbf810000)
SELFTEST_CLASSES = ['smem', 'sop1', 'mubuf', 'vop2', 'vopc', 'branch', 'vop1', 'mimg', 'vop3', 'smem', 'sopc', 'end']
SELFTEST_LENGTHS = [2, 2, 2, 2, 1, 1, 1, 3, 2, 2, 2, 1]


def check_test_program(text):
    res, ins = analyse(text)
    cls = [c for _, _, c, _ in ins]
    lens = [l for _, l, _, _ in ins]
    lp = res['loops'][0] if len(res['loops']) == 1 else None
    ok = cls == SELFTEST_CLASSES and lens == SELFTEST_LENGTHS and res['reached_end'] and res['bad_targets'] == 0 and lp is not None \
        and (lp['from'], lp['to']) == (2, 5) and lp['compare_reads_a_loaded_register'] and len(lp['loads']) == 1 \
        and lp['loads'][0][:2] == ('buffer load', 's[8:11]') and lp['loads'][0][3] == 'loaded from s[2:3] + 0x10'
    return ok, 'classes %s lengths %s loops %d' % (' '.join(cls), lens, len(res['loops']))


def selftest():
    ok0, why0 = check_test_program(struct.pack('<%dI' % len(SELFTEST_WORDS), *SELFTEST_WORDS))
    if not ok0:
        return False, 'the kept words of the test program do not decode as expected: ' + why0
    cc = None
    for c in (os.path.expanduser('~/bc5-toolchain/llvm-21.1.8/bin/clang'), 'clang'):
        try:
            subprocess.run([c, '--version'], capture_output=True, timeout=20)
            cc = c
            break
        except (OSError, subprocess.SubprocessError):
            continue
    if cc is None:
        return None, 'the kept words decode as expected; no clang here to assemble the program again'
    err = '?'
    with tempfile.TemporaryDirectory() as d:
        s, o = os.path.join(d, 't.s'), os.path.join(d, 't.o')
        text = None
        for flags, vcc in ((['-mwavefrontsize64'], 'vcc'), ([], 'vcc_lo')):
            with open(s, 'w') as fh:
                fh.write(SELFTEST_ASM.replace('VCC', vcc))
            r = subprocess.run([cc, '--target=amdgcn-amd-amdpal', '-mcpu=gfx1013'] + flags + ['-c', '-x', 'assembler', s, '-o', o], capture_output=True, text=True, timeout=60)
            if r.returncode == 0:
                with open(o, 'rb') as fh:
                    text = elf_text(fh.read())
                break
            err = (r.stderr.strip().splitlines() or ['?'])[0][-110:]
    if text is None:
        return None, 'the kept words decode as expected; the assembler refused the test program (%s)' % err
    ok, why = check_test_program(text)
    same = text[:len(SELFTEST_WORDS) * 4] == struct.pack('<%dI' % len(SELFTEST_WORDS), *SELFTEST_WORDS)
    return ok, why + '; the assembler gave %s words as the kept ones' % ('the same' if same else 'OTHER')


def elf_text(b):
    if b[:4] != b'\x7fELF' or b[4] != 2:
        return None
    shoff, = struct.unpack_from('<Q', b, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from('<HHH', b, 0x3a)
    def sh(i):
        return struct.unpack_from('<IIQQQQIIQQ', b, shoff + i * shentsize)
    stro = sh(shstrndx)[4]
    for i in range(shnum):
        name, typ, flags, addr, off, size = sh(i)[:6]
        if b[stro + name:stro + name + 6] == b'.text\0':
            return b[off:off + size]
    return None


def main():
    a = sys.argv[1:]
    ok, why = selftest()
    print('ps448: self-test of the decoder against the box\'s assembler: %s (%s)' % ('passed' if ok else 'FAILED' if ok is False else 'could not run: decoder not verified', why))
    if '--selftest-only' in a:
        return 0 if ok else 1
    if not a:
        print('usage: psloops448.py <shader-....bin> [--listing <file>] [--selftest-only]')
        return 2
    listing = a[a.index('--listing') + 1] if '--listing' in a else None
    return 0 if report(a[0], listing) else 1


if __name__ == '__main__':
    sys.exit(main())
