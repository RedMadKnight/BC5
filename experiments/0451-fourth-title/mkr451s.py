# BC5 exp 0451: the related-projects survey's rows the top session ordered (2026-12-05), each behind its own word
# (on unless "0"; lean too). Patch dispatch by the file's basename; usage: python3 -I mkr451s.py <in> <out>
# (after mkr451p.py where both touch a file).
#
# um451 BC5_0451_SV_UMTX (libKernel.cpp): _umtx_op 04AjkP0jO9U, imported twice by the title's own libc.prx.
#   KytyPlus/KytyPS5 a64c8d32 (GPL-2.0, src/libs/libKernel.cpp: WAIT and WAKE over SyncOnAddress), widened with the op
#   numbers and the timeout argument of RPCSX e8ae148 (GPL-2.0, kernel/orbis/include/orbis/umtx.hpp:31-55,
#   kernel/orbis/src/sys/sys_umtx.cpp:32-160: the timeout is a relative timespec at the fifth argument; WAIT compares
#   64 bits, WAIT_UINT(_PRIVATE) 32). Ops served: WAIT 2, WAKE 3, WAIT_UINT 11, WAIT_UINT_PRIVATE 15, WAKE_PRIVATE 16,
#   NWAKE_PRIVATE 21. a64c8d32 ends the emulator on any other op and on a timed wait; here a timed wait is served, and
#   another op answers 0 as the loader's stub did (normal build: logged). A malformed timeout is EINVAL (a64c8d32).
# nt451b BC5_0451_SV_NPEA (libNet.cpp): NpEntitlementAccess y7JD1gfwyfA GetGameTrialsFlag (writes OFF, 0),
#   eOxGbG3sPb0 RequestConsumeUnifiedEntitlement (a request that answers NO_ENTITLEMENT 0x817D0007) and 69u+XqsoNd0
#   PollConsumeEntitlement (the request's result; use_limit 0 on success). KytyPlus 30a4673c (GPL-2.0,
#   src/libs/libNpEntitlementAccess.cpp:286-370), in BC5's own request table (the one the list requests use, so
#   Delete/Abort work on them too). BC5 keeps no "initialized" state there, so 30a4673c's NOT_INITIALIZED check is not
#   copied. Its title-specific add-on table is not copied either.
# nc451 BC5_0451_SV_NPCOMMERCE (libNpCommerceDialog.cpp): DHmwsa6S8Tc ShowPsStoreIcon, dsqCVsNM0Zg HidePsStoreIcon
#   answer OK. KytyPlus eef66033 (GPL-2.0, src/libs/libNpCommerce.cpp:117-125). A console without a store shows none.
# gs451 BC5_0451_SV_SDKVER (bc5LleAgc.cpp): GGeRJk1XdWc = sceKernelGetProsperoCompiledSdkVersion(uint32_t* out)
#   writes the program's compiled SDK version (KytyPS5 221915b5, GPL-2.0, src/libs/libKernel.cpp:1264: the u32 at
#   procparam+0x14). BC5 already derives that value for WB66evu8bsU (GetCompiledSdkVersion, exp 0336, the high half
#   of the u64 at +0x10 = the u32 at +0x14), so the same value is written. Was: 0 returned, nothing written.
# tw451 BC5_0451_SV_WORKAROUND (bc5LleAgc.cpp): 1yca4VvfcNA sceKernelTitleWorkaroundIsEnabled(block*, bit,
#   int32_t* enabled) writes *enabled = 0 (no workaround on). The signature only, from two projects (AnyPS5
#   core/libs/prx/libkernel/SysExports.cpp:60; shadPS4 src/core/libraries/kernel/kernel.cpp:303); both bodies are
#   from disassembly and are not used. Was: one argument read, nothing written.
# tm451 BC5_0451_SV_TOOLRANGE (bc5LleAgc.cpp): dkBx0YqFQ+Y sceKernelGetToolMemoryRange(partition, int64_t* start,
#   int64_t* end) writes 0 and 0. The name and signature only (AnyPS5 SysExports.cpp:76; its body is from firmware
#   and is not used). BC5 has no tool range of its own: its AllocateToolMemory takes a search end of 0 as "the main
#   direct memory", so 0/0 is BC5's own answer. TODO(verify): the console's values. Was: nothing written.
# Not ported: WkYtyOg30do sceVideoOutSetFlipMaster (KytyPlus bec67b78) needs a slave/master flip group inside BC5's
#   own flip path (266 lines of VideoOut there); the title does not call it before its first screen.
import sys

src, out = sys.argv[1], sys.argv[2]
name = src.replace("\\", "/").split("/")[-1]
name = name.split(".", 1)[1] if name[0].isdigit() and "." in name else name
t = open(src, "rb").read().decode("utf-8")
BS = chr(92)
NL = BS + "n"


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once in %s: %s" % (name, old[:90])
    t = t.replace(old, new.replace("@NL@", NL))


def word(fn, env, tag, what):
    return """static bool %s() { // exp 0451 (tag %s): %s, on unless "0"
	static const bool on = [] {
		const char* e = std::getenv("%s");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0451 (tag %s): %s=%%d (%s)@NL@", b ? 1 : 0);
		return b;
	}();
	return on;
}
""" % (fn, tag, env, env, tag, env, what)


if name == "libKernel.cpp":
    sub("""int KYTY_SYSV_ABI KernelSyncOnAddressWake(volatile void* address, int32_t count) {
	return LibKernel::SyncOnAddress::Wake(address, count);
}
""", """int KYTY_SYSV_ABI KernelSyncOnAddressWake(volatile void* address, int32_t count) {
	return LibKernel::SyncOnAddress::Wake(address, count);
}

""" + word("Um451On", "BC5_0451_SV_UMTX", "um451", "_umtx_op WAIT/WAKE over SyncOnAddress, KytyPlus a64c8d32 + RPCSX's op list") + """// exp 0451 (tag um451): _umtx_op(obj, op, val, uaddr1, uaddr2); see mkr451s.py for the sources.
int KYTY_SYSV_ABI Um451UmtxOp(void* obj, int op, uint64_t val, void* uaddr1, const void* uaddr2) {
	(void)uaddr1;
#ifndef BC5_LEAN
	static std::atomic<uint32_t> n {0};
	if (n.fetch_add(1) < 32) std::fprintf(stderr, "[bc5] exp 0451 (tag um451): _umtx_op(%p, %d, 0x%" PRIx64 ", %p, %p)@NL@", obj, op, val, uaddr1, uaddr2);
#endif
	uint32_t        micros = 0;
	const uint32_t* tmo    = nullptr;
	if (op == 2 || op == 11 || op == 15) {
		if (uaddr2 != nullptr) {
			int64_t ts[2] = {};
			std::memcpy(ts, uaddr2, sizeof ts);
			if (ts[0] < 0 || ts[1] < 0 || ts[1] >= 1000000000) {
				*GetErrorAddr() = POSIX_EINVAL;
				return -1;
			}
			const unsigned __int128 us = static_cast<unsigned __int128>(ts[0]) * 1000000u + static_cast<uint64_t>((ts[1] + 999) / 1000);
			micros = us >= 0xfffffffeu ? 0xfffffffeu : static_cast<uint32_t>(us);
			tmo    = &micros;
		}
	}
	switch (op) {
		case 2: // UMTX_OP_WAIT: a 64-bit compare
			return POSIX_CALL(LibKernel::SyncOnAddress::Wait64(static_cast<volatile uint64_t*>(obj), val, tmo,
			                                                   LibKernel::KernelDispatchPendingSignalForCurrentThread));
		case 11: // UMTX_OP_WAIT_UINT
		case 15: // UMTX_OP_WAIT_UINT_PRIVATE
			return POSIX_CALL(LibKernel::SyncOnAddress::Wait32(static_cast<volatile uint32_t*>(obj), static_cast<uint32_t>(val), tmo,
			                                                   LibKernel::KernelDispatchPendingSignalForCurrentThread));
		case 3:  // UMTX_OP_WAKE
		case 16: // UMTX_OP_WAKE_PRIVATE
			return POSIX_CALL(LibKernel::SyncOnAddress::Wake(obj, val > 0x7fffffffu ? 0x7fffffff : static_cast<int32_t>(val)));
		case 21: { // UMTX_OP_NWAKE_PRIVATE: obj is an array of val addresses, each woken whole
			void* const* a = static_cast<void* const*>(obj);
			for (uint64_t i = 0; a != nullptr && i < val; i++) LibKernel::SyncOnAddress::Wake(a[i], 0x7fffffff);
			return 0;
		}
		default:
#ifndef BC5_LEAN
			std::fprintf(stderr, "[bc5] exp 0451 (tag um451): _umtx_op op %d not served, 0 as the loader's stub answered@NL@", op);
#endif
			return 0;
	}
}
""")
    sub("""LIB_DEFINE(InitLibKernel_1) {
""", """LIB_DEFINE(InitLibKernel_1) {
	if (Posix::Um451On()) { // exp 0451 (tag um451)
		LIB_FUNC("04AjkP0jO9U", Posix::Um451UmtxOp);
	}
""")
    if "#include <cinttypes>" not in t:
        sub("#include <algorithm>\n", "#include <algorithm>\n#include <cinttypes> // exp 0451 (tag um451)\n")
elif name == "libNet.cpp":
    sub("""LIB_DEFINE(InitNet_1_NpEntitlementAccess) {
""", word("Nt451bOn", "BC5_0451_SV_NPEA", "nt451b", "NpEntitlementAccess GetGameTrialsFlag and the consume pair, KytyPlus 30a4673c") + """
// exp 0451 (tag nt451b): KytyPlus 30a4673c src/libs/libNpEntitlementAccess.cpp:286-370, in BC5's request table.
static std::map<int64_t, bool> g_nt451b_consume; // the consume requests among g_bc5_ent_requests (under its mutex)
static int KYTY_SYSV_ABI Nt451bGetGameTrialsFlag(uint32_t* flag) {
	PRINT_NAME();
	if (flag == nullptr) {
		return NP_ENTITLEMENT_ACCESS_ERROR_PARAMETER;
	}
	*flag = 0; // NP_ENTITLEMENT_ACCESS_GAME_TRIALS_FLAG_OFF
	return 0;
}
static int KYTY_SYSV_ABI Nt451bRequestConsumeUnifiedEntitlement(int32_t user_id, uint32_t service_label, const NpUnifiedEntitlementLabel* label,
                                                                const void* transaction_id, int32_t use_count, int64_t* request_id) {
	PRINT_NAME();
	LOGF("\\t user_id = %" PRId32 ", service_label = %" PRIu32 ", use_count = %" PRId32 "\\n", user_id, service_label, use_count);
	if (label == nullptr || transaction_id == nullptr || use_count <= 0 || request_id == nullptr) {
		return NP_ENTITLEMENT_ACCESS_ERROR_PARAMETER;
	}
	std::lock_guard lock(g_bc5_ent_mutex);
	*request_id                         = g_bc5_ent_next++;
	g_bc5_ent_requests[*request_id]     = NP_ENTITLEMENT_ACCESS_ERROR_NO_ENTITLEMENT;
	g_nt451b_consume[*request_id]       = true;
	return 0;
}
static int KYTY_SYSV_ABI Nt451bPollConsumeEntitlement(int64_t request_id, int32_t* result, int32_t* use_limit) {
	PRINT_NAME();
	if (result == nullptr || use_limit == nullptr) {
		return NP_ENTITLEMENT_ACCESS_ERROR_PARAMETER;
	}
	std::lock_guard lock(g_bc5_ent_mutex);
	const auto it = g_bc5_ent_requests.find(request_id);
	if (it == g_bc5_ent_requests.end()) {
		return -2122514411; // NP_ENTITLEMENT_ACCESS_ERROR_REQUEST_NOT_FOUND, 0x817D0015
	}
	if (g_nt451b_consume.find(request_id) == g_nt451b_consume.end()) {
		return NP_ENTITLEMENT_ACCESS_ERROR_PARAMETER; // not a consume request (30a4673c: a kind mismatch)
	}
	*result = it->second;
	if (*result == 0) *use_limit = 0;
	return 0;
}

LIB_DEFINE(InitNet_1_NpEntitlementAccess) {
	if (Nt451bOn()) { // exp 0451 (tag nt451b)
		LIB_FUNC("y7JD1gfwyfA", Nt451bGetGameTrialsFlag);
		LIB_FUNC("eOxGbG3sPb0", Nt451bRequestConsumeUnifiedEntitlement);
		LIB_FUNC("69u+XqsoNd0", Nt451bPollConsumeEntitlement);
	}
""")
elif name == "libNpCommerceDialog.cpp":
    sub("""#include <cinttypes>
""", """#include <cinttypes>
#include <cstdio>  // exp 0451 (tag nc451)
#include <cstdlib> // exp 0451 (tag nc451)
""")
    sub("""LIB_DEFINE(InitNpCommerceDialog_1) {
""", word("Nc451On", "BC5_0451_SV_NPCOMMERCE", "nc451", "NpCommerce Show/HidePsStoreIcon answer OK, KytyPlus eef66033") + """// exp 0451 (tag nc451): KytyPlus eef66033 src/libs/libNpCommerce.cpp:117-125: no store, no icon; OK.
static int KYTY_SYSV_ABI Nc451ShowPsStoreIcon(int32_t pos) {
	PRINT_NAME();
	LOGF("\\t pos = %" PRId32 "\\n", pos);
	return OK;
}
static int KYTY_SYSV_ABI Nc451HidePsStoreIcon() {
	PRINT_NAME();
	return OK;
}

LIB_DEFINE(InitNpCommerceDialog_1) {
	if (Nc451On()) { // exp 0451 (tag nc451)
		LIB_FUNC("DHmwsa6S8Tc", Nc451ShowPsStoreIcon);
		LIB_FUNC("dsqCVsNM0Zg", Nc451HidePsStoreIcon);
	}
""")
elif name == "bc5LleAgc.cpp":
    sub("""static KYTY_SYSV_ABI int TitleWorkaroundIsEnabled(int id) {
	PRINT_NAME();
	LOGF("[bc5-gc] TitleWorkaroundIsEnabled %d -> 0\\n", id);
	return 0;
}
""", """static KYTY_SYSV_ABI int TitleWorkaroundIsEnabled(int id) {
	PRINT_NAME();
	LOGF("[bc5-gc] TitleWorkaroundIsEnabled %d -> 0\\n", id);
	return 0;
}
""" + word("Tw451On", "BC5_0451_SV_WORKAROUND", "tw451", "sceKernelTitleWorkaroundIsEnabled writes *enabled = 0") + """// exp 0451 (tag tw451): (block*, bit, int32_t* enabled), the signature of AnyPS5 and shadPS4; no workaround is on.
static KYTY_SYSV_ABI int Tw451TitleWorkaroundIsEnabled(const void* block, int bit, int32_t* enabled) {
	PRINT_NAME();
	LOGF("[bc5-gc] TitleWorkaroundIsEnabled %p bit %d -> 0\\n", block, bit);
	if (enabled != nullptr) *enabled = 0;
	return 0;
}
""")
    sub("""static KYTY_SYSV_ABI int Unknown_GGeR(uint64_t a, uint64_t b) {
	PRINT_NAME();
	LOGF("[bc5-gc] libkernel GGeRJk1XdWc(0x%" PRIx64 ", 0x%" PRIx64 ") -> 0\\n", a, b);
	return 0;
}
""", """static KYTY_SYSV_ABI int Unknown_GGeR(uint64_t a, uint64_t b) {
	PRINT_NAME();
	LOGF("[bc5-gc] libkernel GGeRJk1XdWc(0x%" PRIx64 ", 0x%" PRIx64 ") -> 0\\n", a, b);
	return 0;
}
""" + word("Gs451On", "BC5_0451_SV_SDKVER", "gs451", "sceKernelGetProsperoCompiledSdkVersion writes the program's SDK version") + word("Tm451On", "BC5_0451_SV_TOOLRANGE", "tm451", "sceKernelGetToolMemoryRange writes 0 and 0") + """// exp 0451 (tag gs451): KytyPS5 221915b5: the u32 at procparam+0x14, which is what WB66evu8bsU already serves.
static KYTY_SYSV_ABI int Gs451GetProsperoCompiledSdkVersion(uint32_t* version) {
	PRINT_NAME();
	if (version == nullptr) {
		return LibKernel::KERNEL_ERROR_EINVAL;
	}
	int v = 0;
	GetCompiledSdkVersion(&v);
	*version = static_cast<uint32_t>(v);
	LOGF("[bc5-gc] GetProsperoCompiledSdkVersion -> 0x%08x\\n", *version);
	return 0;
}
// exp 0451 (tag tm451): (partition, int64_t* start, int64_t* end): BC5 has no separate tool range (see mkr451s.py).
static KYTY_SYSV_ABI int Tm451GetToolMemoryRange(int partition, int64_t* start, int64_t* end) {
	PRINT_NAME();
	LOGF("[bc5-gc] GetToolMemoryRange partition %d -> 0, 0\\n", partition);
	if (start != nullptr) *start = 0;
	if (end != nullptr) *end = 0;
	return 0;
}
""")
    sub("""	LIB_FUNC("1yca4VvfcNA", TitleWorkaroundIsEnabled);
""", """	if (Tw451On()) { // exp 0451 (tag tw451)
		LIB_FUNC("1yca4VvfcNA", Tw451TitleWorkaroundIsEnabled);
	} else {
		LIB_FUNC("1yca4VvfcNA", TitleWorkaroundIsEnabled);
	}
""")
    sub("""	LIB_FUNC("dkBx0YqFQ+Y", Unknown_dkBx);
	LIB_FUNC("GGeRJk1XdWc", Unknown_GGeR);
""", """	if (Tm451On()) { // exp 0451 (tag tm451)
		LIB_FUNC("dkBx0YqFQ+Y", Tm451GetToolMemoryRange);
	} else {
		LIB_FUNC("dkBx0YqFQ+Y", Unknown_dkBx);
	}
	if (Gs451On()) { // exp 0451 (tag gs451)
		LIB_FUNC("GGeRJk1XdWc", Gs451GetProsperoCompiledSdkVersion);
	} else {
		LIB_FUNC("GGeRJk1XdWc", Unknown_GGeR);
	}
""")
else:
    raise SystemExit("mkr451s.py: no part for " + name)
open(out, "wb").write(t.encode("utf-8"))
print("exp 0451 survey ports: " + name)
