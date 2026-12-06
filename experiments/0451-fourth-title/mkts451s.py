# BC5 exp 0451 (tag ts451s): which loaded modules hold fs:[0] loads that KL02 does not patch (u21, normal only).
# usage: python3 -I mkts451s.py <src/loader/runtimeLinker.cpp after mkts451l.py> <out>
#
# KL02 (and so ts451) patches the main program only: PatchProgram calls the TLS scan for a program that is not shared,
# and only the main program gets a TLS handler and the trampoline region (LoadProgramToMemory, `!is_shared`). A shared
# module (a title's sce_module or fakelib PRX) keeps its `mov reg,qword ptr fs:[0]` as it is, and on Linux fs is the host
# thread's, so such a load would read the host's TCB, not the guest's. With BC5_0451_TLS_NOPUSH=1 each executable
# segment of a shared module is scanned with KL02's own pattern (64 [66..] 48|4C 8B modrm 25 00 00 00 00, mod 00 rm 100)
# and one line gives its address, size and count. A raw byte scan can count data bytes in a code segment: a count
# above 0 is a lead to read, not a finding. Patches nothing.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""	if (!program->elf->IsShared() && program->tls.handler_vaddr != 0) {
		Bc5Tls0405PatchTlsLoads(address, size, program->tls.handler_vaddr);
	}
}
""", """	if (!program->elf->IsShared() && program->tls.handler_vaddr != 0) {
		Bc5Tls0405PatchTlsLoads(address, size, program->tls.handler_vaddr);
	}
#if !defined(BC5_LEAN) // exp 0451 (tag ts451s): see mkts451s.py
	else if (program->elf->IsShared() && Ts451On() && size >= 9) {
		const auto* p     = reinterpret_cast<const uint8_t*>(address);
		uint64_t    count = 0, first = 0;
		for (uint64_t i = 0; i + 9 <= size; i++) {
			if (p[i] != 0x64 || (p[i + 1] & 0xFBu) != 0x48 || p[i + 2] != 0x8B || (p[i + 3] & 0xC7u) != 0x04 || p[i + 4] != 0x25) continue;
			if (p[i + 5] != 0 || p[i + 6] != 0 || p[i + 7] != 0 || p[i + 8] != 0) continue;
			if (count++ == 0) first = address + i;
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag ts451s): a shared module's code at 0x%" PRIx64 " +0x%" PRIx64 ": %" PRIu64 " unpatched fs:[0] load patterns%s0x%" PRIx64 "\\n", address, size, count,
		             count != 0 ? ", the first at " : "", count != 0 ? first : 0);
	}
#endif
}
""")
open(out, "wb").write(t.encode("utf-8"))
print("ts451s: shared modules' unpatched fs:[0] loads counted")
