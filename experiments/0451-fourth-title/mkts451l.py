# BC5 exp 0451 (tag ts451): a patched fs:[0] load must not write the guest's stack (u20, a fix; normal and lean).
# usage: python3 -I mkts451l.py <src/loader/runtimeLinker.cpp after mkob451l.py> <out>
#
# Found in run u20a (ob451). The main program's `mov <reg>,qword ptr fs:[0]` is patched at load time (KL02, from
# KytyPS5 dfec14a) into `48 E8 rel32; 48 89 C0`, a call of the TLS handler. The call itself pushes its return address
# at [rsp-8]: the first qword of the guest's red zone (the System V AMD64 ABI, section 3.2.2: the 128 bytes below rsp
# are not touched by signal or interrupt handlers and may hold a leaf's or a function's own temporaries). KL01 steps
# the stubs over the red zone, but only after the call has already written that qword. On the PS5 the load writes no
# memory. A title function that keeps a value at [rsp-8] across such a load (the fourth title's crash site C1 keeps
# its loop's end pointer there) finds the return address in its place, runs past its array and faults.
#
# BC5_0451_TLS_NOPUSH=1 (default off): each load becomes `48 E9 rel32` (a jump; REX.W as KL02's call, for a 0x66 byte
# in front of it) and a 3-byte nop. The jump goes to a per-load trampoline in a region after the TLS handler (the main
# program's mapping grows by kTs451Size when the switch is on): `lea rsp,[rsp-0x80]`, `call <the same handler or
# register stub>`, `lea rsp,[rsp+0x80]`, `jmp <the next instruction>`. lea writes no flag; the call's return address
# now lands below the red zone. Applies with KL02 on (the default, KYTY_BC5_TLS_FIXES); with KL02 off nothing changes.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


sub("""// KL02 on: KytyPS5 dfec14a src/loader/runtimeLinker.cpp:968-1016, the TLS scan of PatchProgram, with Bc5TlsCall9.
""", """// exp 0451 (tag ts451): BC5_0451_TLS_NOPUSH, see mkts451l.py. Read once.
static constexpr uint64_t kTs451Size = 4u * 1024u * 1024u; // the trampoline region after the TLS handler
static bool Ts451On() {
	static const bool on = [] {
		const char* e = std::getenv("BC5_0451_TLS_NOPUSH");
		const bool  b = e != nullptr && e[0] == '1';
		std::fprintf(stderr, "[bc5] exp 0451 (tag ts451): BC5_0451_TLS_NOPUSH=%d (%s)\\n", b ? 1 : 0,
		             b ? "patched fs:[0] loads jump to a trampoline that steps over the red zone before its call" : "off: a patched load is a call at the guest's rsp");
		return b;
	}();
	return on;
}
// Replaces the 9-byte load at `site` with a jump to a new trampoline that calls `fn`. False when off or out of room.
static bool Ts451Patch(uint8_t* site, uint64_t fn, uint64_t handler_vaddr) {
	if (!Ts451On()) return false;
	static uint64_t area = 0, used = 0, count = 0;
	if (area == 0) area = (handler_vaddr + Jit::SafeCall::GetSize() + 63u) & ~63ull;
	constexpr uint64_t kOne = 32;
	if (used + kOne > kTs451Size - 64u) {
		static bool said = false;
		if (!said) std::fprintf(stderr, "[bc5] exp 0451 (tag ts451): the trampoline region is full after %llu loads; the rest stay calls\\n", static_cast<unsigned long long>(count));
		said = true;
		return false;
	}
	const auto rel = [](uint64_t from_next, uint64_t to, int32_t* out) {
		const int64_t d = static_cast<int64_t>(to) - static_cast<int64_t>(from_next);
		if (d < INT32_MIN || d > INT32_MAX) return false;
		*out = static_cast<int32_t>(d);
		return true;
	};
	auto*          tr  = reinterpret_cast<uint8_t*>(area + used);
	const uint64_t trv = area + used;
	int32_t        r_call = 0, r_back = 0, r_site = 0;
	if (!rel(trv + 10, fn, &r_call) || !rel(trv + 23, reinterpret_cast<uint64_t>(site) + 9, &r_back) || !rel(reinterpret_cast<uint64_t>(site) + 6, trv, &r_site)) return false;
	uint32_t p = 0;
	const uint8_t lea_down[5] = {0x48, 0x8D, 0x64, 0x24, 0x80};                   // lea rsp,[rsp-0x80]
	const uint8_t lea_up[8]   = {0x48, 0x8D, 0xA4, 0x24, 0x80, 0x00, 0x00, 0x00}; // lea rsp,[rsp+0x80]
	std::memcpy(tr + p, lea_down, 5), p += 5;
	tr[p++] = 0xE8, std::memcpy(tr + p, &r_call, 4), p += 4; // call fn
	std::memcpy(tr + p, lea_up, 8), p += 8;
	tr[p++] = 0xE9, std::memcpy(tr + p, &r_back, 4), p += 4; // jmp back
	while (p < kOne) tr[p++] = 0xCC;
	site[0] = 0x48, site[1] = 0xE9, std::memcpy(site + 2, &r_site, 4); // rex.w jmp trampoline
	site[6] = 0x0F, site[7] = 0x1F, site[8] = 0x00;                    // 3-byte nop
	used += kOne;
	count++;
	if ((count & (count - 1)) == 0) std::fprintf(stderr, "[bc5] exp 0451 (tag ts451): %llu fs:[0] loads now jump to a trampoline\\n", static_cast<unsigned long long>(count));
	return true;
}

// KL02 on: KytyPS5 dfec14a src/loader/runtimeLinker.cpp:968-1016, the TLS scan of PatchProgram, with Bc5TlsCall9.
""")
sub("""			auto* code = new (inst_ptr) Bc5TlsCall9;
			code->SetFunc(reg == 0 ? handler_vaddr
			                       : handler_vaddr + Jit::TlsRegStub::GetOffset(static_cast<uint8_t>(reg)));
""", """			const uint64_t fn = reg == 0 ? handler_vaddr : handler_vaddr + Jit::TlsRegStub::GetOffset(static_cast<uint8_t>(reg));
			if (!Ts451Patch(inst_ptr, fn, handler_vaddr)) { // exp 0451 (tag ts451)
				auto* code = new (inst_ptr) Bc5TlsCall9;
				code->SetFunc(fn);
			}
""")
sub("""	program->mapped_size = program->base_size_aligned + tls_handler_size;
""", """	program->mapped_size = program->base_size_aligned + tls_handler_size;
	if (!is_shared && Ts451On()) program->mapped_size += kTs451Size; // exp 0451 (tag ts451): the trampolines
""")
open(out, "wb").write(t.encode("utf-8"))
print("ts451l: patched fs:[0] loads can jump to trampolines that step over the red zone")
