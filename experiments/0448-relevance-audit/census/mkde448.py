#!/usr/bin/env python3
# BC5 exp 0448 (tag de448, 2026-11-29): the start-declarations census (DECLARED-MEMORY.md, section 7). A private build
# of the shared tree that only writes: what a title tells the system about its memory, as it tells it. Normal build
# only: every edit is under `#ifndef BC5_LEAN`. Off unless BC5_0448_DECL=1; nothing changes behaviour either way.
# Lines go to stderr (the run's play log) and start with "[de448]".
#   memory.cpp      one line per kernel memory call for the first 120 s, from the 18 calls the tree already wraps
#                   (exp 0412's ff412 wrappers: allocate, allocate main, available size, release, checked release, map,
#                   typed map, named map, flexible map, reserve, unmap, protect, typed protect, batch map, the four pool
#                   calls): the call, its result and its arguments by position AS THEY ARE AFTER THE CALL (an in/out
#                   address shows the address returned, an out pointer its value); plus the named flexible map and
#                   the set-name call at their entry (result not known there: rc=-1). After 120 s only counts, printed
#                   once a minute.
#   bc5LleAgc.cpp   at the first direct-memory sync after 120 s, once: every mapped range grouped by kind, protection
#                   and name: MiB mapped; for direct memory also MiB that hold data (pages present in the pool's file),
#                   MiB imported, MiB in chunks a hint, a forced import or a packet operand has named, and MiB in
#                   chunks the colour/depth hint named (the GPU write targets the direct path knows about). And the
#                   process parameter block's size and words. The walk over the pool's file can hold the game thread
#                   for tens of seconds on a title with many views: this build is for counting.
#   runtimeLinker.cpp  one line per imported function of every module (the main executable included): the module's
#                   file name, the symbol and whether it was bound. Names of system functions only.
#   videoOut.cpp    the buffer attribute's fields and each registered buffer's addresses.
# Not here: AGC's resource registration (its functions take no argument in this tree; BC5_REIMPL_CALLTRACE=1 already
# shows whether a title calls them).
# Usage: python3 mkde448.py <dir>     <dir> holds memory.cpp, bc5LleAgc.cpp, runtimeLinker.cpp, videoOut.cpp by base
#   name (the live tree's, or the tree's after bake 0448a). Every anchor exactly once, or the count the script names.
import os
import re
import sys

assert len(sys.argv) == 2, 'usage: mkde448.py <dir>'
D = sys.argv[1]
ON = '''#define DE448_OUT de448::out()
namespace de448 { // exp 0448 (tag de448): the start-declarations census, off unless BC5_0448_DECL=1
inline bool on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_DECL");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
// Where the lines go: the file BC5_0448_OUT names (appended, one write per line), or stderr without it. The fourth
// form: the third's lines went to stderr and one title's play log stopped holding them 72 s into the run.
inline FILE* out() {
	static FILE* const f = [] {
		const char* e = std::getenv("BC5_0448_OUT");
		FILE*       g = e != nullptr && e[0] != 0 ? std::fopen(e, "a") : nullptr;
		if (g != nullptr) std::setvbuf(g, nullptr, _IOLBF, 4096);
		return g != nullptr ? g : stderr;
	}();
	return f;
}
inline double t() { // seconds of the monotonic clock: the same base in every unit (the summariser takes the first away)
	return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
'''


def load(name):
    raw = open(os.path.join(D, name), 'rb').read().decode('utf-8', 'surrogateescape')
    assert '(tag de448)' not in raw, name + ': already patched'
    return raw.replace('\r\n', '\n'), '\r\n' in raw


def save(name, s, crlf, n0):
    assert s.count('\n#if') - n0[0] == s.count('\n#endif') - n0[1], name + ': the #if / #endif balance changed'
    if crlf:
        s = s.replace('\n', '\r\n')
    open(os.path.join(D, name), 'wb').write(s.encode('utf-8', 'surrogateescape'))


def rep(s, a, b, name):
    assert s.count(a) == 1, '%s: anchor %r found %d times' % (name, a[:70], s.count(a))
    return s.replace(a, b)


def lean(body):
    return '#ifndef BC5_LEAN\n' + body + '#endif\n'


# ---- memory.cpp ----
name = 'memory.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
s = rep(s, 'namespace Libs::LibKernel::Memory {\n', 'namespace Libs::LibKernel::Memory {\n' + lean(ON + '''inline void put(std::string& o, const char* v) { // a name
	o += " \\"";
	o += v != nullptr ? v : "(null)";
	o += "\\"";
}
inline void hex(std::string& o, uint64_t v) {
	char b[24];
	std::snprintf(b, sizeof(b), " 0x%" PRIx64, v);
	o += b;
}
inline void put(std::string& o, void** v) { hex(o, v != nullptr ? reinterpret_cast<uint64_t>(*v) : 0); } // an in/out address: its value now
inline void put(std::string& o, int64_t* v) { hex(o, v != nullptr ? static_cast<uint64_t>(*v) : 0); }   // an out value
inline void put(std::string& o, int* v) { hex(o, v != nullptr ? static_cast<uint64_t>(static_cast<int64_t>(*v)) : 0); }
inline void put(std::string& o, uint64_t* v) { hex(o, v != nullptr ? *v : 0); }
inline void put(std::string& o, const void* v) { hex(o, reinterpret_cast<uint64_t>(v)); }
template <class T, std::enable_if_t<std::is_integral_v<T>, int> = 0>
inline void put(std::string& o, T v) { hex(o, static_cast<uint64_t>(v)); }
// Whether this call gets a full line (not a template: one set of counters for every call, whatever its arguments).
inline bool full_line(const char* fn, double now) {
	static std::mutex                      mu;
	static std::map<std::string, uint64_t> late;
	static double                          last = 0;
	static const double                    t0   = now; // this unit's first call
	// The calls that allocate, map, release, unmap, commit or protect keep their full lines for the whole run, with
	// no cap (the summariser builds the map table from them); every other call is counted only after the first 120 s.
	const std::string_view f(fn);
	const bool             maps = (f.find("Map") != std::string_view::npos || f.find("DirectMemory") != std::string_view::npos || f.find("Pool") != std::string_view::npos ||
                           f.find("protect") != std::string_view::npos || f == "KernelMunmap") &&
	                              f.find("Available") == std::string_view::npos;
	const bool full = maps || now - t0 <= 120.0;
	if (!full) { // counts only, once a minute
		std::lock_guard lk(mu);
		late[fn]++;
		if (now - last < 60.0) return false;
		last = now;
		std::string o;
		for (const auto& [k, n]: late) o += " " + k + "=" + std::to_string(n);
		std::fprintf(DE448_OUT, "[de448] t=%.3f counts since 120 s:%s\\n", now, o.c_str());
		return false;
	}
	return true;
}
template <class... A>
inline void call(const char* fn, int rc, const A&... a) {
	if (!on()) return;
	const double now = t();
	if (!full_line(fn, now)) return;
	std::string o;
	(put(o, a), ...);
	std::fprintf(DE448_OUT, "[de448] t=%.3f %s rc=%d args:%s\\n", now, fn, rc, o.c_str());
}
} // namespace de448
'''), name)
pat = re.compile(r'^\tconst int bc5_ff_result = Bc5Ff_([A-Za-z0-9]+)\((.*)\);$', re.M)
hits = pat.findall(s)
assert len(hits) == 18, '%s: %d wrapped calls, not 18' % (name, len(hits))
s = pat.sub(lambda m: m.group(0) + '\n' + lean('\tde448::call("%s", bc5_ff_result, %s); // exp 0448 (tag de448)\n' % (m.group(1), m.group(2))).rstrip('\n'), s)
s = rep(s, 'int KYTY_SYSV_ABI KernelSetVirtualRangeName(const void* addr, uint64_t len, const char* name) {\n\tPRINT_NAME();\n',
        'int KYTY_SYSV_ABI KernelSetVirtualRangeName(const void* addr, uint64_t len, const char* name) {\n\tPRINT_NAME();\n' +
        lean('\tde448::call("KernelSetVirtualRangeName", -1, addr, len, name); // exp 0448 (tag de448): at entry\n'), name)
a = ('int32_t KYTY_SYSV_ABI KernelMapNamedFlexibleMemory(void** addr_in_out, size_t len, int prot,\n'
     '                                                   int flags, const char* name) {\n\tPRINT_NAME();\n')
s = rep(s, a, a + lean('\tde448::call("KernelMapNamedFlexibleMemory(entry)", -1, addr_in_out, len, prot, flags, name); // exp 0448 (tag de448): the address asked\n'), name)
for inc in ('#include <cstdio>', '#include <string_view>', '#include <chrono>', '#include <map>', '#include <mutex>', '#include <string>', '#include <type_traits>'):
    if ('\n' + inc) not in ('\n' + s):
        s = inc + ' // exp 0448 (tag de448)\n' + s
save(name, s, crlf, n0)
print('mkde448: memory.cpp: 18 wrapped calls, the named flexible map and the set-name call')

# ---- bc5LleAgc.cpp ----
name = 'bc5LleAgc.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
s = rep(s, 'static void ww412_name(uint64_t choff) {\n\tif (!ww412::on()) return;\n',
        lean('''// ---- exp 0448 (tag de448): the start-declarations census (normal build only; off unless BC5_0448_DECL=1) ----
static bool de448_on() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0448_DECL");
		return e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	return v;
}
#define DE448_OUT de448_out()
static FILE* de448_out() { // the file BC5_0448_OUT names (appended, line by line), or stderr without it
	static FILE* const f = [] {
		const char* e = std::getenv("BC5_0448_OUT");
		FILE*       g = e != nullptr && e[0] != 0 ? std::fopen(e, "a") : nullptr;
		if (g != nullptr) std::setvbuf(g, nullptr, _IOLBF, 4096);
		return g != nullptr ? g : stderr;
	}();
	return f;
}
static double de448_t() { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static std::mutex         g_de448_mu;
static std::set<uint64_t> g_de448_named, g_de448_rt; // file chunks a hint, a force or an operand named; ... the colour/depth hint named
static thread_local bool  t_de448_rt = false;        // the naming in progress is the colour/depth hint's
static void de448_name(uint64_t choff) {
	if (!de448_on()) return;
	std::lock_guard lk(g_de448_mu);
	g_de448_named.insert(choff);
	if (t_de448_rt) g_de448_rt.insert(choff);
}
// A guest address the direct path knows the GPU writes: one line per kind and 64-KiB page, for the summariser to join
// to the map calls (kinds: "label" a RELEASE_MEM / EVENT_WRITE_EOP / WRITE_DATA target of a submitted buffer,
// "label-m11" the same from the other registration, "target" the base page of a colour or depth target).
static void de448_gpuw(int kind, uint64_t va) {
	if (!de448_on() || va == 0) return;
	static std::set<uint64_t> seen;
	static const char* const  names[] = {"label", "label-m11", "target"};
	std::lock_guard           lk(g_de448_mu);
	if (seen.size() >= 400000) {
		static bool told = false;
		if (!told) std::fprintf(DE448_OUT, "[de448] THE CAP of 400000 GPU-write pages is reached: no further gpu-write line\\n");
		told = true;
		return;
	}
	if (!seen.insert((va >> 16u) << 2u | static_cast<uint64_t>(kind)).second) return;
	std::fprintf(DE448_OUT, "[de448] gpu-write %s 0x%" PRIx64 "\\n", names[kind], va & ~0xffffull);
}
// The fourth form (word BC5_0448_REFS=1 beside the census's own): the buffers a stage's user data names inline, by
// stage: one line per kind and 64-KiB page, "gpu-ref compute" or "gpu-ref gfx". It answers which GPU-writable maps a
// compute stage names and nothing else is known to write. The same packets and the same descriptor test as the
// built-in user-data pass (ud434::scan); buffers behind a pointer or a table are not seen, so it is a floor.
static void de448_refs(const uint32_t* p, uint32_t len) {
	static const bool refs_on = [] {
		const char* e = std::getenv("BC5_0448_REFS");
		return de448_on() && e != nullptr && e[0] == '1' && e[1] == 0;
	}();
	if (!refs_on || len < 3 || (p[0] >> 30u) != 3) return;
	const uint32_t op = (p[0] >> 8u) & 0xffu;
	if (op != 0x76u && op != 0x9bu) return;
	const uint32_t reg0 = p[1] & 0xffffu, count = len - 2;
	for (uint32_t k = 0; k + 4 <= count; k++) {
		const uint32_t r = reg0 + k;
		uint32_t       b = ~0u;
		for (uint32_t s0: {0x0cu, 0x4cu, 0x8cu, 0xccu, 0x10cu, 0x14cu}) {
			if (r >= s0 && r < s0 + 32u) b = s0;
		}
		if (r >= 0x240u && r < 0x250u) b = 0x240u;
		if (b == ~0u || ((r - b) & 3u) != 0) continue;
		const uint32_t w0 = p[2 + k], w1 = p[3 + k], w2 = p[4 + k], w3 = p[5 + k];
		if ((w3 >> 30u) != 0) continue;
		const uint64_t a = static_cast<uint64_t>(w0) | (static_cast<uint64_t>(w1 & 0xffffu) << 32u);
		if (a == 0 || (a >> 40u) != 0) continue;
		const uint64_t stride = (w1 >> 16u) & 0x3fffu;
		uint64_t       bytes  = stride != 0 ? stride * w2 : static_cast<uint64_t>(w2);
		if (bytes == 0) continue;
		if (bytes > (256ull << 20u)) bytes = 256ull << 20u;
		static std::set<uint64_t> seen;
		std::lock_guard           lk(g_de448_mu);
		for (uint64_t pg = a >> 16u; pg <= (a + bytes - 1) >> 16u; pg++) {
			if (seen.size() >= 2000000) {
				static bool told = false;
				if (!told) std::fprintf(DE448_OUT, "[de448] THE CAP of 2000000 gpu-ref pages is reached: no further gpu-ref line\\n");
				told = true;
				return;
			}
			if (!seen.insert(pg << 1u | (b == 0x240u ? 1u : 0u)).second) continue;
			std::fprintf(DE448_OUT, "[de448] gpu-ref %s 0x%" PRIx64 "\\n", b == 0x240u ? "compute" : "gfx", pg << 16u);
		}
	}
}
''') + 'static void ww412_name(uint64_t choff) {\n' + lean('\tde448_name(choff); // exp 0448 (tag de448)\n') + '\tif (!ww412::on()) return;\n', name)
a = '\t\t\t\tconst uint64_t asked = direct_force(dlo, lo + window);\n'
s = rep(s, a, lean('\t\t\t\tt_de448_rt = true; // exp 0448 (tag de448): what this force names is a colour or depth target\n') + a + lean('\t\t\t\tt_de448_rt = false;\n'), name)
a = '\tguard0412_synced(S); // exp 0412 (tag g412b): the ledger\'s view of what is imported\n'
s = rep(s, a, a + lean('\tde448_summary(S); // exp 0448 (tag de448): once, at the first direct sync after 120 s\n'), name)
a = '\tg_plw.insert(g_plw.end(), found.begin(), found.end());\n'
assert s.count(a) == 2, 'the label registration is found %d times, not 2' % s.count(a)
s = s.replace(a, a + lean('\tfor (const auto& de448_w: found) de448_gpuw(0, de448_w.label); // exp 0448 (tag de448)\n'))
a = '\tw.order = g_plw.size() + 1;\n\tg_plw.push_back(w);\n'
if s.count(a) == 0:  # cut 1 (mk0448a.py) removed this second registration with its caller
    assert 'bc5_m11_0401_plw_add' not in s, 'the second label registration is there in another form'
else:
    s = rep(s, a, a + lean('\tde448_gpuw(1, label); // exp 0448 (tag de448)\n'), name)
a = '\t\t\tconst uint64_t lo   = addr & ~0xffffull;\n\t\t\t{\n\t\t\t\tbool known = false;\n'
s = rep(s, a, lean('\t\t\tde448_gpuw(2, addr); // exp 0448 (tag de448): a colour or depth base the context holds\n') + a, name)
a = '\t\t\t{ // exp 0434 (tag ud434): the buffers a stage\'s user data names, before the submit\n'
s = rep(s, a, lean('\t\t\tde448_refs(ib + q, len); // exp 0448 (tag de448): the same buffers, by stage, for the census\n') + a, name)
# the summary stands right after the naming hook: before the sync that calls it, after everything it uses
s = rep(s, '\tg_ww_named.insert(choff);\n}\n', '\tg_ww_named.insert(choff);\n}\n' + lean('''// exp 0448 (tag de448): the summary of what is mapped, by kind, protection and name, against what holds data, what is
// imported and what the direct path has been told the GPU uses. Called inside a sync of the direct pool (its state is
// the caller's), once.
static void de448_summary(const DState& S) {
	// The fourth form: on the census's own clock (the third form waited for 120 s of the journal's clock, which starts
	// at that clock's first use, and wrote nothing on two titles), every 100 s from the first call, each one between a
	// "begins" and an "ends" line so that a walk that does not finish shows as one.
	static double first = 0, last = 0;
	static int    n_sum = 0;
	if (!de448_on() || S.kind != 0) return;
	const double now = de448_t();
	if (first == 0) first = last = now;
	if (now - last < 100.0) return;
	last = now;
	n_sum++;
	std::fprintf(DE448_OUT, "[de448] summary %d begins at t=%.3f (%.1f s after the first sync seen)\\n", n_sum, now, now - first);
	struct Row {
		uint64_t mapped = 0, data = 0, imported = 0, named = 0, rt = 0, ranges = 0;
	};
	struct Ctx {
		const DState*              S;
		int                        fd;
		std::map<std::string, Row> rows;
	} ctx {&S, dstate_fd(S), {}};
	Libs::LibKernel::Memory::Bc5ForEachMappedRange(nullptr, &ctx, [](uint64_t start, uint64_t size, uint64_t offset, int type, int prot, const char* name, void* p) {
		(void)start;
		auto* c = static_cast<Ctx*>(p);
		char  key[96];
		std::snprintf(key, sizeof(key), "kind %d | prot 0x%02x %s%s%s%s%s | \\"%.31s\\"", type, prot & 0xff, (prot & 1) != 0 ? "r" : "-", (prot & 2) != 0 ? "w" : "-", (prot & 4) != 0 ? "x" : "-",
		              (prot & 0x10) != 0 ? " GPUr" : "", (prot & 0x20) != 0 ? " GPUw" : "", name != nullptr ? name : "");
		Row& r = c->rows[key];
		r.mapped += size;
		r.ranges++;
		if (type != 0 || size == 0) return; // only direct memory lives in the pool's file
		const uint64_t end = offset + size;
		if (c->fd >= 0) {
			for (uint64_t pos = offset; pos < end;) {
				const off_t d = lseek(c->fd, static_cast<off_t>(pos), SEEK_DATA);
				if (d < 0 || static_cast<uint64_t>(d) >= end) break;
				off_t h = lseek(c->fd, d, SEEK_HOLE);
				if (h < 0 || static_cast<uint64_t>(h) > end) h = static_cast<off_t>(end);
				r.data += static_cast<uint64_t>(h - d);
				pos = static_cast<uint64_t>(h);
			}
		}
		std::lock_guard lk(g_de448_mu);
		for (uint64_t ch = offset & ~(kDChunk - 1); ch < end; ch += kDChunk) {
			const uint64_t lo = ch > offset ? ch : offset, hi = ch + kDChunk < end ? ch + kDChunk : end;
			if (direct_covered_end(*c->S, ch) != 0) r.imported += hi - lo;
			if (g_de448_named.count(ch) != 0) r.named += hi - lo;
			if (g_de448_rt.count(ch) != 0) r.rt += hi - lo;
		}
	});
	std::fprintf(DE448_OUT, "[de448] summary at t=%.1f s: %zu classes; the pool pins %.1f MiB in %zu buffers; the walk took %.2f s\\n", now - first, ctx.rows.size(), static_cast<double>(S.bytes) / 1048576.0, S.bos.size(), de448_t() - now);
	for (const auto& [k, r]: ctx.rows) {
		std::fprintf(DE448_OUT, "[de448] class %s: ranges %" PRIu64 ", mapped %.1f MiB, holds data %.1f, imported %.1f, named by a hint, force or operand %.1f, named by the colour/depth hint %.1f\\n", k.c_str(),
		             r.ranges, static_cast<double>(r.mapped) / 1048576.0, static_cast<double>(r.data) / 1048576.0, static_cast<double>(r.imported) / 1048576.0, static_cast<double>(r.named) / 1048576.0,
		             static_cast<double>(r.rt) / 1048576.0);
	}
	const uint64_t pp = Loader::Bc5ProcParam(); // the process parameter block: its size and its words (numbers the title's executable declares)
	uint64_t       sz = 0;
	if (pp != 0) std::memcpy(&sz, reinterpret_cast<const void*>(pp), 8);
	std::string w;
	for (uint64_t k = 0; pp != 0 && k < 16 && (k + 1) * 8 <= sz; k++) {
		uint64_t v = 0;
		std::memcpy(&v, reinterpret_cast<const void*>(pp + k * 8), 8);
		char b[24];
		std::snprintf(b, sizeof(b), " %016" PRIx64, v);
		w += b;
	}
	std::fprintf(DE448_OUT, "[de448] process parameter block: size 0x%" PRIx64 ", words:%s\\n", sz, w.empty() ? " none" : w.c_str());
	std::fprintf(DE448_OUT, "[de448] summary %d ends\\n", n_sum);
}
'''), name)
save(name, s, crlf, n0)
print('mkde448: bc5LleAgc.cpp: the naming hook, the hint flag and the summary')

# ---- runtimeLinker.cpp ----
name = 'runtimeLinker.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
a = ('\t\t\tLOGF("Relocate: %s\\n", dbg_str.c_str());\n\t\t}\n\t}\n')
s = rep(s, a, a + lean('''	if (de448::on() && !ri.bind_self && (ri.type == SymbolType::Func || ri.type == SymbolType::NoType)) { // exp 0448 (tag de448): the import's name
		const std::string file = Common::PathToString(program->file_name);
		const size_t      cut  = file.find_last_of("/\\\\");
		std::fprintf(DE448_OUT, "[de448] import %s: %s (%s) %s\\n", cut == std::string::npos ? file.c_str() : file.c_str() + cut + 1, ri.name.c_str(), ri.dbg_name.c_str(), patched ? "bound" : "not bound");
	}
'''), name)
s = rep(s, '#include "loader/runtimeLinker.h"\n', '#include "loader/runtimeLinker.h"\n' + lean('#include <chrono> // exp 0448 (tag de448)\n#include <cstdio>\n#include <cstdlib>\n' + ON + '} // namespace de448\n'), name)
save(name, s, crlf, n0)
print('mkde448: runtimeLinker.cpp: the import names')

# ---- videoOut.cpp ----
name = 'videoOut.cpp'
s, crlf = load(name)
n0 = (s.count('\n#if'), s.count('\n#endif'))
a = ('KYTY_SYSV_ABI void VideoOutSetBufferAttribute2(VideoOutBufferAttribute2* attribute,\n'
     '                                               uint64_t pixel_format, uint32_t tiling_mode,\n'
     '                                               uint32_t width, uint32_t height, uint64_t option,\n'
     '                                               uint32_t dcc_control,\n'
     '                                               uint64_t dcc_cb_register_clear_color) {\n')
s = rep(s, a, a + lean('''	if (de448::on()) { // exp 0448 (tag de448)
		std::fprintf(DE448_OUT, "[de448] t=%.3f VideoOutSetBufferAttribute2: pixel format 0x%llx, tiling %u, %ux%u, option 0x%llx, dcc control 0x%x\\n", de448::t(), static_cast<unsigned long long>(pixel_format), tiling_mode, width,
		             height, static_cast<unsigned long long>(option), dcc_control);
	}
'''), name)
a = ('KYTY_SYSV_ABI int VideoOutRegisterBuffers2(int handle, int set_index, int buffer_index_start,\n'
     '                                           const VideoOutBuffers* buffers, int buffer_num,\n'
     '                                           const VideoOutBufferAttribute2* attribute, int category,\n'
     '                                           void* option) {\n\tPRINT_NAME();\n')
s = rep(s, a, a + lean('''	if (de448::on()) { // exp 0448 (tag de448): the buffers' addresses are read by the function below; here the call
		std::fprintf(DE448_OUT, "[de448] t=%.3f VideoOutRegisterBuffers2: handle %d, set %d, first index %d, %d buffers at %p, attribute %p (%ux%u, format 0x%llx), category %d\\n", de448::t(), handle, set_index,
		             buffer_index_start, buffer_num, static_cast<const void*>(buffers), static_cast<const void*>(attribute), attribute != nullptr ? attribute->width : 0u, attribute != nullptr ? attribute->height : 0u,
		             attribute != nullptr ? static_cast<unsigned long long>(attribute->pixel_format) : 0ull, category);
	}
'''), name)
i = s.index('struct VideoOutBufferAttribute2 {')
s = s[:i] + lean(ON + '} // namespace de448\n') + s[i:]  # inside the unit's namespace, before its first user
s = '#include <chrono> // exp 0448 (tag de448)\n#include <cstdio>\n#include <cstdlib>\n' + s  # at the top of the file, outside every namespace
save(name, s, crlf, n0)
print('mkde448: videoOut.cpp: the attribute and the registration')
