# BC5 exp 0451 (tags pd451, sm451, ao451, nt451, ct451, ne451, kn451): AnyPS5's implementations of the functions the
# fourth title imports that BC5 left to the loader's stub or answered with a placeholder.
# usage: python3 -I mkr451p.py <file in> <out>; the file's name says which part applies: libPad.cpp, libSysmodule.cpp,
#        audio.cpp, libAudio.cpp, network.cpp, libNet.cpp, libs.cpp, libKernel.cpp.
# Source: AnyPS5 (github.com/boykopovar/AnyPS5, GPL-2.0-only, as KytyPlus) at commit f145139 (2026-10-09, "Merge pull
# request #1878"), files under core/libs/prx/ named at each part. Adapted, not copied: BC5's types, handles and error
# paths; AnyPS5 throws where a console result is unknown, and those paths keep BC5's answer here (named per part).
# None of the ported functions is on AnyPS5's SDK-sourced debt list (docs/dev/TechnicalDebt.md, read at f145139).
# The list of the title's imports and how each was decided is in experiments/0451-fourth-title/README.md.
# Catchers, compiled out of lean (BC5_LEAN): the first calls of scePadIsRemoteController (16), sceSysmodule* (64)
# and sceAudioOutSetMixLevelPadSpk (16) with their arguments and answers, on stderr.
# Each part has its own word, read with std::getenv (lean too), on unless "0"; off = today's path exactly.
# sm451 reads AnyPS5's module-id table at build time from $ANYPS5_DIR (default ~/src/AnyPS5), which must be at f145139:
# the table is put into the built unit, not into this repository.
import os
import re
import subprocess
import sys

src, out = sys.argv[1], sys.argv[2]
name = re.sub(r"^\d+\.", "", os.path.basename(src))
t = open(src, "rb").read().decode("utf-8")
ANY = "AnyPS5 f145139"


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once in %s: %s" % (name, old[:90])
    t = t.replace(old, new)


def word(fn, w, tag, what):
    """A switch function: on unless the word is "0"; one stderr line at first use."""
    return """static bool %s() { // exp 0451 (tag %s): %s, on unless "0"
	static const bool on = [] {
		const char* e = std::getenv("%s");
		const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
		std::fprintf(stderr, "[bc5] exp 0451 (tag %s): %s=%%d (%s)\\n", b ? 1 : 0);
		return b;
	}();
	return on;
}
""" % (fn, tag, w, w, tag, w, what)


if name == "libPad.cpp":  # tag pd451: libScePad/Export.cpp (scePadIsRemoteController, scePadClose)
    sub("""static int KYTY_SYSV_ABI PadClose(int handle) {
	PRINT_NAME();

	LOGF("\\t handle = %d\\n", handle);

	return OK;
}""", word("Pd451On", "BC5_0451_AP_PAD", "pd451", "scePadIsRemoteController and scePadClose's handle check from AnyPS5") + """
static int KYTY_SYSV_ABI PadClose(int handle) {
	PRINT_NAME();

	LOGF("\\t handle = %d\\n", handle);

	// exp 0451 (tag pd451): """ + ANY + """ core/libs/prx/libScePad/Export.cpp scePadClose: a handle that was never
	// opened is PAD_ERROR_INVALID_HANDLE (0x80920003); BC5's handles are those Controller::PadOpen gives
	if (Pd451On() && Controller::ControllerIndexFromHandle(handle) < 0) {
		return -2137915389; /* 0x80920003 */
	}
	return OK;
}

// exp 0451 (tag pd451): """ + ANY + """ core/libs/prx/libScePad/Export.cpp scePadIsRemoteController (NID fCWdlnmB1Ks;
// its signature (int handle, bool* remote) is AnyPS5's reading of a title's call, debt note TechnicalDebt.md:155): a bad
// handle is PAD_ERROR_INVALID_HANDLE, a null result PAD_ERROR_INVALID_ARG; a local pad is not a remote controller.
static int Pd451IsRemote(int handle, bool* remote) {
	if (Controller::ControllerIndexFromHandle(handle) < 0) {
		return -2137915389; /* 0x80920003 */
	}
	if (remote == nullptr) {
		return -2137915391; /* 0x80920001 */
	}
	*remote = false;
	return OK;
}
static int KYTY_SYSV_ABI Pd451PadIsRemoteController(int handle, bool* remote) {
	const int r = Pd451IsRemote(handle, remote);
#ifndef BC5_LEAN
	// exp 0451 (tag pd451) catcher, normal only: the first 16 calls
	static std::atomic<int> n {0};
	if (n.fetch_add(1) < 16) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag pd451): scePadIsRemoteController handle %d arg2 %p -> 0x%x\\n", handle,
		             static_cast<void*>(remote), static_cast<unsigned>(r));
	}
#endif
	return r;
}""")
    sub("""	LIB_FUNC("6ncge5+l5Qs", PadClose);
""", """	LIB_FUNC("6ncge5+l5Qs", PadClose);
	if (Pd451On()) { // exp 0451 (tag pd451): scePadIsRemoteController
		LIB_FUNC("fCWdlnmB1Ks", Pd451PadIsRemoteController);
	}
""")

elif name == "libSysmodule.cpp":  # tag sm451: libSceSysmodule/Export.cpp (Load/Unload/IsLoaded with a count per id)
    any_dir = os.environ.get("ANYPS5_DIR", os.path.expanduser("~/src/AnyPS5"))
    head = subprocess.run(["git", "-C", any_dir, "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()
    assert head == "f145139", "AnyPS5 is at %s, not f145139" % head
    tab = open(os.path.join(any_dir, "core/libs/prx/libSceSysmodule/ModuleTable.hpp"), encoding="utf-8").read()
    m = re.search(r"kModuleTable = \{(.*?)\n\};", tab, re.S)
    rows = re.findall(r"\{\s*(0x[0-9a-fA-F]+)\s*,\s*\"([^\"]+)\"\s*\}", m.group(1))
    assert len(rows) > 200, "the module table has %d rows" % len(rows)
    ids = ", ".join(r[0] for r in rows)
    sub("""namespace Sysmodule {
""", """namespace Sysmodule {

// exp 0451 (tag sm451): """ + ANY + """ core/libs/prx/libSceSysmodule/Export.cpp sceSysmoduleLoadModule,
// sceSysmoduleUnloadModule, sceSysmoduleIsLoaded: a load count per module id; IsLoaded answers "not loaded" for a known id
// with no load, and Unload for one never loaded. That answer is SCE_SYSMODULE_ERROR_UNLOADED 0x805A1001, from AnyPS5
// ce5a2136a8 (2026-10-08, "report a module that is not loaded as SCE_SYSMODULE_ERROR_UNLOADED"; also KytyPS5 and
// shadPS4; a title compares IsLoaded's answer with it to decide whether to load a module itself). f145139 is not
// based on that commit and still had 0x80A90002/0x80A90003, values that exist in no source; an id outside the table (ModuleTable.hpp at f145139, %d ids,
// taken into this unit when it is built) is answered 0, as AnyPS5 does. Id 0 (AnyPS5 throws) keeps today's 0.
""" % len(rows) + word("Sm451On", "BC5_0451_AP_SYSMOD", "sm451", "a load count per sysmodule id, from AnyPS5") + """static const std::uint32_t g_sm451_ids[] = {""" + ids + """};
static std::mutex                                  g_sm451_mutex;
static std::unordered_map<std::uint32_t, int32_t>  g_sm451_count;
static int Sm451Trace(const char* f, uint16_t id, int r) {
#ifndef BC5_LEAN
	// exp 0451 (tag sm451) catcher, normal only: the first 64 calls and their answers
	static std::atomic<int> n {0};
	if (n.fetch_add(1) < 64) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag sm451): %s id 0x%x -> 0x%x\\n", f, static_cast<unsigned>(id), static_cast<unsigned>(r));
	}
#endif
	return r;
}
static int Sm451Unloaded() {
	return static_cast<int>(0x805A1001u); // SCE_SYSMODULE_ERROR_UNLOADED
}
static bool Sm451Known(std::uint32_t id) {
	return id != 0 && std::find(std::begin(g_sm451_ids), std::end(g_sm451_ids), id) != std::end(g_sm451_ids);
}
""")
    sub("""#include "loader/symbolDatabase.h"
""", """#include "loader/symbolDatabase.h"

#include <algorithm>     // exp 0451 (tag sm451)
#include <atomic>        // exp 0451 (tag sm451)
#include <cstdint>       // exp 0451 (tag sm451)
#include <cstdio>        // exp 0451 (tag sm451)
#include <cstdlib>       // exp 0451 (tag sm451)
#include <iterator>      // exp 0451 (tag sm451)
#include <mutex>         // exp 0451 (tag sm451)
#include <unordered_map> // exp 0451 (tag sm451)
""")
    sub("""static KYTY_SYSV_ABI int SysmoduleLoadModule(uint16_t id) {
	PRINT_NAME();

	LOGF("\\t id = %d\\n", static_cast<int>(id));

	return 0;
}

static KYTY_SYSV_ABI int SysmoduleUnloadModule(uint16_t id) {
	PRINT_NAME();

	LOGF("\\t id = %d\\n", static_cast<int>(id));

	return 0;
}""", """static KYTY_SYSV_ABI int SysmoduleLoadModule(uint16_t id) {
	PRINT_NAME();

	LOGF("\\t id = %d\\n", static_cast<int>(id));

	if (Sm451On() && Sm451Known(id)) { // exp 0451 (tag sm451)
		std::lock_guard lock(g_sm451_mutex);
		g_sm451_count[id]++;
	}
	return Sm451Trace("Load", id, 0);
}

static KYTY_SYSV_ABI int SysmoduleUnloadModule(uint16_t id) {
	PRINT_NAME();

	LOGF("\\t id = %d\\n", static_cast<int>(id));

	if (Sm451On() && Sm451Known(id)) { // exp 0451 (tag sm451)
		std::lock_guard lock(g_sm451_mutex);
		auto            it = g_sm451_count.find(id);
		if (it == g_sm451_count.end() || it->second < 1) {
			return Sm451Trace("Unload", id, Sm451Unloaded());
		}
		it->second--;
	}
	return Sm451Trace("Unload", id, 0);
}""")
    sub("""static KYTY_SYSV_ABI int SysmoduleIsLoaded(uint16_t id) {
	PRINT_NAME();

	LOGF("\\t id = %d\\n", static_cast<int>(id));

	return 0;
}""", """static KYTY_SYSV_ABI int SysmoduleIsLoaded(uint16_t id) {
	PRINT_NAME();

	LOGF("\\t id = %d\\n", static_cast<int>(id));

	if (Sm451On() && Sm451Known(id)) { // exp 0451 (tag sm451)
		std::lock_guard lock(g_sm451_mutex);
		auto            it = g_sm451_count.find(id);
		if (it == g_sm451_count.end() || it->second < 1) {
			return Sm451Trace("IsLoaded", id, Sm451Unloaded());
		}
	}
	return Sm451Trace("IsLoaded", id, 0);
}""")

elif name == "audio.cpp":  # tag ao451: libSceAudioOut/src/AudioOut.cpp sceAudioOutSetMixLevelPadSpk
    sub("""int KYTY_SYSV_ABI AudioOutGetPortState(int handle, AudioOutPortState* state) {""",
        """// exp 0451 (tag ao451): """ + ANY + """ core/libs/prx/libSceAudioOut/src/AudioOut.cpp sceAudioOutSetMixLevelPadSpk
// (NID wVwPU50pS1c): an unknown port is INVALID_PORT, a port that is not a pad speaker INVALID_PORT_TYPE, a level over
// 32768 (0 dB) 0x80260014; the level is kept per port. No source applies it (AnyPS5's debt note TechnicalDebt.md:144:
// shadPS4 only stores it), so BC5 stores it too and its pad-speaker mix is unchanged. A negative level (AnyPS5 throws,
// its effect unknown) is not stored and answered 0.
static std::mutex          g_ao451_mutex;
static std::map<int, int>  g_ao451_level;
static int Ao451SetMixLevelPadSpk(int handle, int mix_level) {
	PRINT_NAME();

	LOGF("\\t handle = %d\\n"
	     "\\t level  = %d\\n",
	     handle, mix_level);

	int type = 0, channels_num = 0;
	if (g_audio == nullptr || !g_audio->AudioOutGetStatus(Audio::Id(handle), &type, &channels_num)) {
		return AUDIO_OUT_ERROR_INVALID_PORT;
	}
	if (type != AUDIO_OUT_PORT_TYPE_PADSPK) {
		return AUDIO_OUT_ERROR_INVALID_PORT_TYPE;
	}
	if (mix_level > 32768) {
		return -2144993260; /* 0x80260014 */
	}
	if (mix_level >= 0) {
		std::lock_guard lock(g_ao451_mutex);
		g_ao451_level[handle] = mix_level;
	}
	return OK;
}

int KYTY_SYSV_ABI AudioOutSetMixLevelPadSpk(int handle, int mix_level) {
	const int r = Ao451SetMixLevelPadSpk(handle, mix_level);
#ifndef BC5_LEAN
	// exp 0451 (tag ao451) catcher, normal only: the first 16 calls with the port's type and the answer
	static std::atomic<int> n {0};
	if (n.fetch_add(1) < 16) {
		int type = -1, ch = -1;
		if (g_audio != nullptr) g_audio->AudioOutGetStatus(Audio::Id(handle), &type, &ch);
		std::fprintf(stderr, "[bc5] exp 0451 (tag ao451): SetMixLevelPadSpk handle %d (type %d, %d ch) level %d -> %d\\n",
		             handle, type, ch, mix_level, r);
	}
#endif
	return r;
}

int KYTY_SYSV_ABI AudioOutGetPortState(int handle, AudioOutPortState* state) {""")
    if "#include <map>" not in t:
        sub("""namespace Libs::Audio {
""", """#include <map>   // exp 0451 (tag ao451)
#include <mutex> // exp 0451 (tag ao451)

namespace Libs::Audio {
""")

elif name == "libAudio.cpp":  # tag ao451: the registration
    sub("""namespace AudioOut = Audio::AudioOut;

LIB_DEFINE(InitAudio_1_AudioOut) {""", """namespace AudioOut = Audio::AudioOut;

""" + word("Ao451On", "BC5_0451_AP_AUDIOOUT", "ao451", "sceAudioOutSetMixLevelPadSpk from AnyPS5") + """
LIB_DEFINE(InitAudio_1_AudioOut) {""")
    sub("""	LIB_FUNC("GrQ9s4IrNaQ", AudioOut::AudioOutGetPortState);
}""", """	LIB_FUNC("GrQ9s4IrNaQ", AudioOut::AudioOutGetPortState);
	if (Ao451On()) { // exp 0451 (tag ao451): audio.cpp
		LIB_FUNC("wVwPU50pS1c", AudioOut::AudioOutSetMixLevelPadSpk);
	}
}""")
    sub("""namespace LibAudioOut {
""", """namespace Audio::AudioOut { // exp 0451 (tag ao451): defined in audio.cpp (declared here: no header change)
int KYTY_SYSV_ABI AudioOutSetMixLevelPadSpk(int handle, int mix_level);
} // namespace Audio::AudioOut

namespace LibAudioOut {
""")

elif name == "network.cpp":  # tag nt451: the resolver's destroy (Network keeps its resolvers private)
    sub("""	int  ResolverCreate(const char* name, int memid);
""", """	int  ResolverCreate(const char* name, int memid);
	bool ResolverDestroy(int rid); // exp 0451 (tag nt451)
""")
    sub("""int Network::ResolverCreate(const char* name, int memid) {""", """// exp 0451 (tag nt451): """ + ANY + """ core/libs/prx/libSceNet/Export.cpp sceNetResolverDestroy: the id's resolver is
// freed; an id with none is false (NET_EBADF at the caller)
bool Network::ResolverDestroy(int rid) {
	Common::LockGuard lock(m_mutex);

	if (rid < 0 || rid >= RESOLVERS_MAX || !m_resolvers[rid].used) {
		return false;
	}
	m_resolvers[rid] = Resolver {};
	return true;
}

int Network::ResolverCreate(const char* name, int memid) {""")
    sub("""int KYTY_SYSV_ABI NetResolverCreate(const char* name, int memid, int flags) {""", """// exp 0451 (tag nt451): libNet.cpp registers it
int KYTY_SYSV_ABI Nt451NetResolverDestroy(int rid) {
	PRINT_NAME();

	LOGF("\\t rid = %d\\n", rid);

	EXIT_IF(g_net == nullptr);
	return g_net->ResolverDestroy(rid) ? 0 : NET_ERROR_EBADF;
}

int KYTY_SYSV_ABI NetResolverCreate(const char* name, int memid, int flags) {""")

elif name == "libNet.cpp":  # tags nt451 (sceNetSend, sceNetRecv, sceNetResolverDestroy), ne451 (NpEntitlementAccess)
    sub("""int KYTY_SYSV_ABI NetSocketClose(int s) {""", word("Nt451On", "BC5_0451_AP_NET", "nt451", "sceNetSend, sceNetRecv and sceNetResolverDestroy from AnyPS5") + """
// exp 0451 (tag nt451): """ + ANY + """ core/libs/prx/libSceNet/Export.cpp sceNetSend and sceNetRecv: flags other than 0
// (send) or 0/2 (recv: 2 is MSG_PEEK) are NET_EOPNOTSUPP, a null buffer with a length NET_EINVAL, a length over INT_MAX
// NET_EMSGSIZE; the rest is the socket call BC5 already has (Net::Send / Net::Recv, as the libkernel forms use), with
// sce_net_errno set on a failure.
static int Nt451Fail(int code) {
	*GetNetErrorAddr() = code;
	return code;
}

int KYTY_SYSV_ABI Nt451NetSend(int s, const void* buf, size_t len, int flags) {
	if (flags != 0) return Nt451Fail(Network::NET_ERROR_EOPNOTSUPP);
	if (buf == nullptr && len != 0) return Nt451Fail(Network::NET_ERROR_EINVAL);
	if (len > 0x7fffffffu) return Nt451Fail(Network::NET_ERROR_EMSGSIZE);
	return FinishSocketCall(static_cast<int>(Net::Send(s, buf, len, flags)));
}

int KYTY_SYSV_ABI Nt451NetRecv(int s, void* buf, size_t len, int flags) {
	if (flags != 0 && flags != 2) return Nt451Fail(Network::NET_ERROR_EOPNOTSUPP);
	if (buf == nullptr && len != 0) return Nt451Fail(Network::NET_ERROR_EINVAL);
	if (len > 0x7fffffffu) return Nt451Fail(Network::NET_ERROR_EMSGSIZE);
	return FinishSocketCall(static_cast<int>(Net::Recv(s, buf, len, flags)));
}

int KYTY_SYSV_ABI Nt451NetResolverDestroyCall(int rid) {
	const int r = Net::Nt451NetResolverDestroy(rid);
	return r == 0 ? 0 : Nt451Fail(r);
}

int KYTY_SYSV_ABI NetSocketClose(int s) {""")
    sub("""namespace Network::Net {
""", """namespace Network::Net {
int KYTY_SYSV_ABI Nt451NetResolverDestroy(int rid); // exp 0451 (tag nt451): network.cpp
""")
    sub("""	LIB_FUNC("Rbvt+5Y2iEw", LibNet::NetNtohs);
}""", """	LIB_FUNC("Rbvt+5Y2iEw", LibNet::NetNtohs);
	if (LibNet::Nt451On()) { // exp 0451 (tag nt451)
		LIB_FUNC("beRjXBn-z+o", LibNet::Nt451NetSend);
		LIB_FUNC("9wO9XrMsNhc", LibNet::Nt451NetRecv);
		LIB_FUNC("kJlYH5uMAWI", LibNet::Nt451NetResolverDestroyCall);
	}
}""")
    sub("""LIB_DEFINE(InitNet_1_NpEntitlementAccess) {""", word("Ne451On", "BC5_0451_AP_NPEA", "ne451", "sceNpEntitlementAccessGenerateTransactionId from AnyPS5") + """
// exp 0451 (tag ne451): """ + ANY + """ core/libs/prx/libSceNpEntitlementAccess/Export.cpp
// sceNpEntitlementAccessGenerateTransactionId: a null result is NP_ENTITLEMENT_ACCESS_ERROR_PARAMETER (0x80558003);
// otherwise SCE_NP_ERROR_SIGNED_OUT (0x80550006), as BC5 has no signed-in user.
static int KYTY_SYSV_ABI Ne451GenerateTransactionId(void* transaction_id) {
	PRINT_NAME();
	if (transaction_id == nullptr) {
		return static_cast<int>(0x80558003u);
	}
	return static_cast<int>(0x80550006u);
}

LIB_DEFINE(InitNet_1_NpEntitlementAccess) {""")
    sub("""	LIB_FUNC("xddD23+8TfQ", LibNpEntitlementAccess::NpEntitlementAccessGetAddcontEntitlementInfo);
}""", """	LIB_FUNC("xddD23+8TfQ", LibNpEntitlementAccess::NpEntitlementAccessGetAddcontEntitlementInfo);
	if (Ne451On()) { // exp 0451 (tag ne451)
		LIB_FUNC("IQtb-TaIjSM", Ne451GenerateTransactionId);
	}
}""")

elif name == "libs.cpp":  # tag ct451: the Content* terminate functions
    w = word("Ct451On", "BC5_0451_AP_CONTENT", "ct451", "sceContentExportTerm, sceContentSearchTerm, sceContentDeleteTerminate from AnyPS5")
    note = """// exp 0451 (tag ct451): """ + ANY + """ core/libs/prx/libSceContent%s/Export.cpp %s: the library's initialised state
// ends; when it was not initialised AnyPS5 throws (the console's answer is unknown), BC5 answers 0 and says so.
"""
    for lib, fn, nid, func, init_fn in (
            ("Export", "sceContentExportTerm", "+KDWny9Y-6k", "ContentExportTerm", "ContentExport::ContentExportInit2"),
            ("Search", "sceContentSearchTerm", "1xSZodB2geA", "ContentSearchTerm", "ContentSearch::ContentSearchInit"),
            ("Delete", "sceContentDeleteTerminate", "5XLSih32qHA", "ContentDeleteTerminate",
             "ContentDelete::ContentDeleteInitialize")):
        ns = "Content" + lib
        sub("""} // namespace %s

LIB_DEFINE(InitContent%s_1) {""" % (ns, lib), (note % (lib, fn)) + w.replace("Ct451On", "Ct451On" + lib) + """static int KYTY_SYSV_ABI %s() {
	PRINT_NAME();
	if (!g_initialized) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag ct451): %s without an initialised library: answered 0\\n");
	}
	g_initialized = false;
	return OK;
}

} // namespace %s

LIB_DEFINE(InitContent%s_1) {""" % (func, fn, ns, lib))
        sub("""	LIB_FUNC("%s", %s);
}""" % ({"Export": "0GnN4QCgIfs", "Search": "dPj4ZtRcIWk", "Delete": "zoxb0wEChEM"}[lib], init_fn), """	LIB_FUNC("%s", %s);
	if (%s::Ct451On%s()) { // exp 0451 (tag ct451)
		LIB_FUNC("%s", %s::%s);
	}
}""" % ({"Export": "0GnN4QCgIfs", "Search": "dPj4ZtRcIWk", "Delete": "zoxb0wEChEM"}[lib], init_fn, ns, lib, nid, ns, func))
    if "#include <cstdio>" not in t:
        sub("""namespace Libs {""", """#include <cstdio>  // exp 0451 (tag ct451)
#include <cstdlib> // exp 0451 (tag ct451)

namespace Libs {""")

elif name == "libKernel.cpp":  # tag kn451: getpid, sceKernelGetCurrentCpu, sigprocmask, the debug reports
    sub("""static int KYTY_SYSV_ABI getpid() {
	PRINT_NAME();

	return 100;
}""", """// exp 0451 (tag kn451): """ + ANY + """ core/libs/prx/libkernel/System/src/Process.cpp getpid: the host process's id
// (off: 100, as before)
static int KYTY_SYSV_ABI getpid() {
	PRINT_NAME();

	if (Kn451On()) {
		return static_cast<int>(::getpid());
	}
	return 100;
}""")
    sub("""static KYTY_SYSV_ABI int KernelGetCurrentCpu() {
	PRINT_NAME();

	return 0;
}""", """// exp 0451 (tag kn451): """ + ANY + """ core/libs/prx/libkernel/System/src/Process.cpp sceKernelGetCurrentCpu: the
// processor the calling thread runs on (sched_getcpu; off or on its failure: 0, as before)
static KYTY_SYSV_ABI int KernelGetCurrentCpu() {
	PRINT_NAME();

	if (Kn451On()) {
		const int cpu = ::sched_getcpu();
		if (cpu >= 0) {
			return cpu;
		}
	}
	return 0;
}""")
    sub("""static KYTY_SYSV_ABI int sigprocmask(int /*how*/, const void* /*set*/, void* /*oset*/) {
	// PRINT_NAME();
""", """// exp 0451 (tag kn451): """ + ANY + """ core/libs/prx/libkernel/System/src/Signals.cpp _sigprocmask: the process's
// blocked mask is kept (the first 32 signals, as AnyPS5) and the previous one returned in oset (4 words, the rest 0);
// how 1 blocks, 2 unblocks, 3 sets. An unknown how (AnyPS5 throws) changes nothing and answers 0. BC5's signal delivery
// does not read the mask yet.
""" + word("Kn451On", "BC5_0451_AP_KERNEL", "kn451", "getpid, sceKernelGetCurrentCpu, sigprocmask and the debug reports from AnyPS5") + """static std::atomic<uint32_t> g_kn451_blocked {0};
static KYTY_SYSV_ABI int sigprocmask(int how, const void* set, void* oset) {
	// PRINT_NAME();
	if (Kn451On()) {
		if (oset != nullptr) {
			auto* o = static_cast<uint32_t*>(oset);
			o[0]    = g_kn451_blocked.load();
			o[1] = o[2] = o[3] = 0;
		}
		if (set != nullptr) {
			const uint32_t s0 = static_cast<const uint32_t*>(set)[0];
			switch (how) {
				case 1: g_kn451_blocked.fetch_or(s0); break;
				case 2: g_kn451_blocked.fetch_and(~s0); break;
				case 3: g_kn451_blocked.store(s0); break;
				default: break;
			}
		}
		return 0;
	}
""")
    sub("""static void KYTY_SYSV_ABI KernelDebugRaiseExceptionOnReleaseMode(int /*c1*/, int /*c2*/) {
	PRINT_NAME();
}

static void KYTY_SYSV_ABI KernelDebugRaiseException(int /*c1*/, int /*c2*/) {
	PRINT_NAME();
}""", """// exp 0451 (tag kn451): """ + ANY + """ core/libs/prx/libkernel/System/src/Exception.cpp: both report their two
// codes (AnyPS5 logs them; BC5 writes them to stderr, as they come before a title's own abort)
static void KYTY_SYSV_ABI KernelDebugRaiseExceptionOnReleaseMode(int c1, int c2) {
	PRINT_NAME();
	if (Kn451On()) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag kn451): sceKernelDebugRaiseExceptionOnReleaseMode c1=%d c2=%d\\n", c1, c2);
	}
}

static void KYTY_SYSV_ABI KernelDebugRaiseException(int c1, int c2) {
	PRINT_NAME();
	if (Kn451On()) {
		std::fprintf(stderr, "[bc5] exp 0451 (tag kn451): sceKernelDebugRaiseException c1=%d c2=%d\\n", c1, c2);
	}
}""")
    sub("""	     reinterpret_cast<uint64_t>(__builtin_return_address(0)), a1, a2, a3, a4, a5, a6);

	return 0;
}""", """	     reinterpret_cast<uint64_t>(__builtin_return_address(0)), a1, a2, a3, a4, a5, a6);

	// exp 0451 (tag kn451): """ + ANY + """ core/libs/prx/libkernel/System/src/Coredump.cpp: this NID is
	// sceKernelDebugWriteCppExceptionInfo(exception, unknown, type name, what()); the uncaught exception is reported
	if (LibKernel::Kn451On()) {
		const auto* type_name = reinterpret_cast<const char*>(a3);
		const auto* what      = reinterpret_cast<const char*>(a4);
		std::fprintf(stderr, "[bc5] exp 0451 (tag kn451): uncaught C++ exception 0x%016" PRIx64 " of type %s%s%s\\n", a1,
		             type_name != nullptr ? type_name : "(unknown)", what != nullptr ? ", what(): " : "", what != nullptr ? what : "");
	}
	return 0;
}""")
    sub("""#include <vector>
""", """#include <vector>

#include <sched.h>  // exp 0451 (tag kn451): sched_getcpu
#include <unistd.h> // exp 0451 (tag kn451): getpid
""")

else:
    raise SystemExit("mkr451p.py: no part for " + name)

open(out, "wb").write(t.encode("utf-8"))
print("exp 0451 AnyPS5 ports: " + name)
