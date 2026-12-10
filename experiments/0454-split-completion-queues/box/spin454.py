# exp 0454 (tag sp454): gdb python, run inside `gdb -p PID -batch -nx -ex "python TID=<lwp>" -x spin454.py`.
# Selects the thread with LWP TID (the title's Render Thread), prints its registers, the code around its PC and,
# for every memory operand of the loop (from the backward branch target nearest below the PC to 64 bytes past it),
# the effective address and the 16 bytes there. Read-only: it only reads registers and memory.
import re
import gdb

gdb.execute("set pagination off")
gdb.execute("set disassembly-flavor intel")
th = [t for t in gdb.selected_inferior().threads() if t.ptid[1] == TID]  # noqa: F821 (TID set by -ex)
if not th:
    print("sp454: no thread with LWP %d" % TID)  # noqa: F821
else:
    th[0].switch()
    gdb.execute("info registers")
    pc = int(gdb.parse_and_eval("$pc")) & 0xFFFFFFFFFFFFFFFF
    arch = gdb.selected_frame().architecture()
    fwd = arch.disassemble(pc, count=32)
    start = pc
    for ins in fwd:  # a backward branch from the loop body gives the loop's start
        m = re.match(r"j\w+\s+(0x[0-9a-f]+)", ins["asm"])
        if m:
            t = int(m.group(1), 16)
            if pc - 512 <= t <= pc and t < start:
                start = t
    print("sp454: pc 0x%x, loop start 0x%x" % (pc, start))
    body = arch.disassemble(start, end_pc=pc + 64)
    seen = set()
    for ins in body:
        print("sp454: %s0x%x: %s" % ("=> " if ins["addr"] == pc else "   ", ins["addr"], ins["asm"]))
    for ins in body:
        for op in re.findall(r"\[([^\]]+)\]", ins["asm"]):
            if "rip" in op:
                expr = op.replace("rip", "%d" % (ins["addr"] + ins["length"]))
            else:
                expr = re.sub(r"\b(r[a-z0-9]+|e[a-z]{2}|[a-z]{2}[0-9]?d?)\b", lambda m: "$" + m.group(1), op)
            try:
                a = int(gdb.parse_and_eval("(unsigned long)(%s)" % expr)) & 0xFFFFFFFFFFFFFFFF
            except gdb.error as e:
                print("sp454: operand [%s] at 0x%x: %s" % (op, ins["addr"], e))
                continue
            if a in seen:
                continue
            seen.add(a)
            try:
                b = gdb.selected_inferior().read_memory(a, 16).tobytes()
                q = [int.from_bytes(b[i:i + 8], "little") for i in (0, 8)]
                print("sp454: operand [%s] at 0x%x -> 0x%x = 0x%016x 0x%016x" % (op, ins["addr"], a, q[0], q[1]))
            except gdb.MemoryError:
                print("sp454: operand [%s] at 0x%x -> 0x%x unreadable" % (op, ins["addr"], a))
    # 2026-12-08 (F1): the loop's callees, direct or through a pointer read now, 24 instructions each, so that a wait
    # hidden in a called method is seen (E1's was a virtual call); then the stack for context
    done = set()
    for ins in body:
        m = re.match(r"call\s+(0x[0-9a-f]+)", ins["asm"])
        tgt = int(m.group(1), 16) if m else None
        m2 = re.match(r"call\s+QWORD PTR \[([^\]]+)\]", ins["asm"])
        if m2:
            expr = re.sub(r"\b(r[a-z0-9]+)\b", lambda m: "$" + m.group(1), m2.group(1))
            try:
                tgt = int(gdb.parse_and_eval("*(unsigned long*)(%s)" % expr)) & 0xFFFFFFFFFFFFFFFF
            except gdb.error as e:
                print("sp454: call [%s] at 0x%x: %s" % (m2.group(1), ins["addr"], e))
        if tgt is None or tgt in done:
            continue
        done.add(tgt)
        try:
            for c in arch.disassemble(tgt, count=24):
                print("sp454: callee 0x%x: 0x%x: %s" % (tgt, c["addr"], c["asm"]))
        except gdb.MemoryError:
            print("sp454: callee 0x%x unreadable" % tgt)
    gdb.execute("bt 8")
