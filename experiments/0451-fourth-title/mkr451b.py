# BC5 exp 0451 (tag tr451): the patched TLS loads cover r8-r15 too.
# usage: python3 -I mkr451b.py <src/loader/runtimeLinker.cpp in> <out>
# The load scan (KL02, on by default) rewrites `mov <reg>,qword ptr fs:[0]` only when its REX byte is 0x48, so only
# rax..rdi. A load into r8-r15 (REX 0x4C, or 0x4D/0x49: REX.B does not change [disp32] with SIB base 101) stays as it
# was and reads the HOST's fs base (glibc's thread block at the top of the host thread's stack), while the patched
# loads of the same thread get the guest TLS block from TlsMainGetAddr. The fourth title's eboot holds 2,844 such
# loads (REX 0x4C) beside 108,734 with REX 0x48, and no other fs: form; one function pushed an allocator on a
# per-thread stack through r13 (host fs) and popped it through rax (guest TLS), read count 0, and faulted at 1.3 s
# (exp 0451, runs 00:27 and 00:28 of 2026-12-05). REX.X stays excluded (it would make SIB index 100 r12).
# BC5_0451_TLS_R8: on unless "0" (lean too, a fix): the scan also takes REX 0x49/0x4C/0x4D (W set, X clear) and the
# handler gets the stubs `mov r8..r15,rax` at TlsRegStub::GetOffset(8..15) (0x200..0x2e0 of the 0x1000-byte page).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:80]
    t = t.replace(old, new)


# 1. the switch, before the KL02 scan
sub("""// KL02 on: KytyPS5 dfec14a src/loader/runtimeLinker.cpp:968-1016, the TLS scan of PatchProgram, with Bc5TlsCall9.
static void Bc5TlsPatchTlsLoadsKl02(""", """// exp 0451 (tag tr451): see mkr451b.py. BC5_0451_TLS_R8, on unless "0" (lean too).
static bool Bc5Tls0451R8() {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_TLS_R8");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0451 (tag tr451): BC5_0451_TLS_R8=%d (%s)\\n", b ? 1 : 0,
		             b ? "fs:[0] loads into r8-r15 are patched too" : "off: only loads into rax..rdi are patched");
		return b;
	}();
	return on;
}

// KL02 on: KytyPS5 dfec14a src/loader/runtimeLinker.cpp:968-1016, the TLS scan of PatchProgram, with Bc5TlsCall9.
static void Bc5TlsPatchTlsLoadsKl02(""")

# 2. the scan: REX 0x48, or with the switch 0x49/0x4C/0x4D; the output register takes REX.R
sub("""		const uint8_t modrm = inst_ptr[3];
		if (std::memcmp(inst_ptr, tls_pattern, 3) == 0 && (modrm & 0xc7u) == 0x04u && inst_ptr[4] == tls_pattern[4] &&
		    std::memcmp(inst_ptr + 5, zero_displacement, sizeof(zero_displacement)) == 0) {
			LOGF("Patch tls at addr: [%016" PRIx64 "]\\n", reinterpret_cast<uint64_t>(inst_ptr));

			const auto reg = (modrm >> 3u) & 7u;
			EXIT_NOT_IMPLEMENTED(reg == 4u);
""", """		const uint8_t modrm = inst_ptr[3];
		const uint8_t rex   = inst_ptr[1];
		const bool    rex_ok = rex == tls_pattern[1] || (Bc5Tls0451R8() && (rex == 0x49u || rex == 0x4Cu || rex == 0x4Du));
		if (inst_ptr[0] == tls_pattern[0] && rex_ok && inst_ptr[2] == tls_pattern[2] && (modrm & 0xc7u) == 0x04u &&
		    inst_ptr[4] == tls_pattern[4] &&
		    std::memcmp(inst_ptr + 5, zero_displacement, sizeof(zero_displacement)) == 0) {
			LOGF("Patch tls at addr: [%016" PRIx64 "]\\n", reinterpret_cast<uint64_t>(inst_ptr));

			const auto reg = ((modrm >> 3u) & 7u) | ((rex & 0x04u) != 0 ? 8u : 0u); // exp 0451: REX.R gives r8-r15
			EXIT_NOT_IMPLEMENTED(reg == 4u);
""")

# 3. the handler: stubs for r8..r15 (mov r<n>,rax = 49 89 C0+n)
sub("""		for (uint8_t reg = 1; reg < 8; reg++) {
			if (reg == 4) {
				continue;
			}
			auto* stub = new (reinterpret_cast<void*>(handler_vaddr + Jit::TlsRegStub::GetOffset(reg))) Bc5TlsRegStub;
			stub->SetFunc(handler_vaddr);
			stub->SetOutputReg(reg);
		}
		return;""", """		for (uint8_t reg = 1; reg < 8; reg++) {
			if (reg == 4) {
				continue;
			}
			auto* stub = new (reinterpret_cast<void*>(handler_vaddr + Jit::TlsRegStub::GetOffset(reg))) Bc5TlsRegStub;
			stub->SetFunc(handler_vaddr);
			stub->SetOutputReg(reg);
		}
		if (Bc5Tls0451R8()) { // exp 0451 (tag tr451): r8..r15, at 0x200..0x2e0 of the handler page
			static_assert(0x100 + 15 * 32 + 32 <= 0x1000, "the r15 stub fits in the handler page");
			for (uint8_t reg = 8; reg < 16; reg++) {
				auto* stub = new (reinterpret_cast<void*>(handler_vaddr + Jit::TlsRegStub::GetOffset(reg))) Bc5TlsRegStub;
				stub->SetFunc(handler_vaddr);
				stub->SetOutputReg(reg);
				reinterpret_cast<uint8_t*>(stub)[13] = 0x49; // REX.W|REX.B: mov r<reg>,rax
			}
		}
		return;""")
open(out, "wb").write(t.encode("utf-8"))
print("tr451: TLS loads into r8-r15 patched")
