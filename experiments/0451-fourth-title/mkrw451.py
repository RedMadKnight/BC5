# BC5 exp 0451 (tag rw451): watch guest VAs through every read and AMM command, and at the crash (normal only, off
# unless BC5_0451_READ_WATCH=1).
# usage: python3 -I mkrw451.py <src/libs/libAmpr.cpp after mkap/mkam/mkcw/mkp/mkex/mkq451.py> <out>
# The crash hook in loader/runtimeLinker.cpp is mkrw451l.py (the same build needs both).
# The top's order of 2026-12-05 (GO for build u11), after runs u8a and u10a. Two title threads read pointers at
# 0x860b85c0d8 and 0x860b720418 and found ASCII text and floats, the same bytes in both runs. Run u10c's trace put
# both addresses in one read (file id 3 +O2 (private), size 0x880000, to 0x860b000000), in a range the title had
# turned to PRT 45 s before. This catcher decides between:
#   (a) the right file read to the wrong place, or an AMM map aliasing two VAs onto one PA;
#   (b) the wrong file or offset read;
#   (c) correct data that the title expects already replaced (order).
# What it logs, each line tagged rw451:
#  - Every resolved guest path with its file id, once per path (ResolveOnePath's first resolve).
#  - Every read whose destination covers a watched VA: file id, file offset, size, destination, the file offset that
#    lands on the watched VA, thread, the 8 bytes at the VA after the read, and the VA's backing then.
#  - Every AMM command whose range covers a watched VA: kind, va, size, its dmem/source, result, thread, and the
#    backing of the watched VA after it.
#  - At a crash (access violation, or the AMM early-access exit): for each watched VA and for the crash's r8, the
#    backing, the 8 bytes there, and every other mapped VA page that the same dmem backs (aliases).
# "Backing" is BC5's AMM page table (bc5_exp0401_amm_page): the dmem offset, type and prot of the VA's 16 KiB page,
# or "no page", plus whether a PRT range covers it.
# Watched VAs: BC5_0451_WATCH_VA, hex, comma-separated; default 0x860b720418,0x860b85c0d8.
# Also fixes an ex451 gap: commands that run through Bc5ExecuteAmm0401 (the PRT kinds, Remap, MultiMap, protects, and
# the unmap while the page table runs) never reached ExecuteAmmMapCommand, so ex451's ring of commands that ran missed
# them (run u9b: "no map command over the address has run"). They are now recorded as they run.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new):
    global t
    assert t.count(old) == 1, "not exactly once: " + old[:90]
    t = t.replace(old, new)


def insert_before_line_of(marker, text):
    """Insert text (lines with the marker line's indentation) before the line holding the if-block that prints marker."""
    global t
    assert t.count(marker) == 1, "not exactly once: " + marker[:90]
    i = t.index(marker)
    j = t.rindex("if (AmmTrace()) {", 0, i)
    ls = t.rindex("\n", 0, j) + 1
    indent = t[ls:j]
    t = t[:ls] + "".join((indent + l if l and not l.startswith("#") else l) + "\n" for l in text.split("\n")) + t[ls:]


# 1. AprShared: the switch and the path log (before ResolveOnePath)
sub("""static int ResolveOnePath(const char* guest_path, uint32_t* id, uint64_t* size) {""", """#ifndef BC5_LEAN // exp 0451 (tag rw451): BC5_0451_READ_WATCH=1, see mkrw451.py
static bool Rw451On() {
	static const bool v = [] {
		const char* e = std::getenv("BC5_0451_READ_WATCH");
		const bool  b = e != nullptr && e[0] == '1' && e[1] == 0;
		if (b) std::fprintf(stderr, "[bc5] exp 0451 (tag rw451): BC5_0451_READ_WATCH=1 (resolved paths with their ids; reads and AMM commands over the watched VAs; their backing at a crash)\\n");
		return b;
	}();
	return v;
}
#endif
static int ResolveOnePath(const char* guest_path, uint32_t* id, uint64_t* size) {""")
sub("""				if (info.result == OK) {
					RegisterHostPathLocked(info.file_id, info.host_path, info.file_size, info.is_dir);
				}""", """				if (info.result == OK) {
					RegisterHostPathLocked(info.file_id, info.host_path, info.file_size, info.is_dir);
#ifndef BC5_LEAN
					if (Rw451On()) // exp 0451 (tag rw451): once per path (its first resolve)
						std::fprintf(stderr, "[bc5] exp 0451 (tag rw451): path id 0x%08x size 0x%" PRIx64 "%s: %s\\n", info.file_id, info.file_size, info.is_dir ? " (dir)" : "", guest_path);
#endif
				}""")

# 2. forward declarations (before ex451's submit record, which is before ExecuteAmmMapCommand)
sub("""#ifndef BC5_LEAN // exp 0451 (tag ex451)
static void Ex451Submit(""", """#ifndef BC5_LEAN // exp 0451 (tag rw451): defined after bc5_exp0401_amm_page
static void Rw451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination, const char* how);
static void Rw451Amm(const CommandBufferState::AmmMapCommand& c, int result);
extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault);
#endif
#ifndef BC5_LEAN // exp 0451 (tag ex451)
static void Ex451Submit(""")

# 3. the read hooks (before each "amm trace: read file" block, after the read)
insert_before_line_of('"amm trace: read file 0x%08" PRIx32 " +0x%" PRIx64 " size 0x%" PRIx64 " -> 0x%016" PRIx64 " = 0x%08x (parallel)\\n"',
                      "#ifndef BC5_LEAN\nRw451Read(command.file_id, command.file_offset, command.size, command.destination, \"parallel\"); // exp 0451 (tag rw451)\n#endif")
insert_before_line_of('"amm trace: read file 0x%08" PRIx32 " +0x%" PRIx64 " size 0x%" PRIx64 " -> 0x%016" PRIx64 " = 0x%08x\\n"',
                      "#ifndef BC5_LEAN\nRw451Read(command.file_id, command.file_offset, command.size, command.destination, \"\"); // exp 0451 (tag rw451)\n#endif")

# 4. the AMM hooks: the runner's AMM command, and the set-buffer map
sub("""				if (result != OK && AmmTrace()) {
					AmmTraceStamp(), std::fprintf(stderr, "amm trace: AMM command failed and the buffer stops here""", """#ifndef BC5_LEAN
				if (command.kind > AmmCommandKind::MapDirect) Ex451Ran(command); // exp 0451 (tag rw451): the ex451 gap (Bc5ExecuteAmm0401 and the unmap)
				Rw451Amm(command, result); // exp 0451 (tag rw451)
#endif
				if (result != OK && AmmTrace()) {
					AmmTraceStamp(), std::fprintf(stderr, "amm trace: AMM command failed and the buffer stops here""")
sub("""		const int result = ExecuteAmmMapCommand(command);
		if (AmmTrace()) {
			AmmTraceStamp(), std::fprintf(stderr, "amm trace: set-buffer map va""", """		const int result = ExecuteAmmMapCommand(command);
#ifndef BC5_LEAN
		Rw451Amm(command, result); // exp 0451 (tag rw451)
#endif
		if (AmmTrace()) {
			AmmTraceStamp(), std::fprintf(stderr, "amm trace: set-buffer map va""")

# 5. the AMM early-access exit reports the watch too
sub("""extern "C" void bc5_amm_exit0451(uint64_t vaddr) {
	if (!AprShared::Ex451On()) return;""", """extern "C" void bc5_amm_exit0451(uint64_t vaddr) {
	bc5_rw451_crash(0, vaddr); // exp 0451 (tag rw451): off unless BC5_0451_READ_WATCH=1
	if (!AprShared::Ex451On()) return;""")

# 6. the watch itself (after bc5_exp0401_amm_page, which it uses)
sub("""	if (Bc5PrtCovers(va, va + AMM_PAGE_SIZE)) {
		flags |= 2;
	}
	return flags;
}
""", """	if (Bc5PrtCovers(va, va + AMM_PAGE_SIZE)) {
		flags |= 2;
	}
	return flags;
}
#ifndef BC5_LEAN // exp 0451 (tag rw451): see mkrw451.py
static const std::vector<uint64_t>& Rw451Watch() {
	static const std::vector<uint64_t> v = [] {
		std::vector<uint64_t> w;
		const char*           e = std::getenv("BC5_0451_WATCH_VA");
		for (const char* p = e; p != nullptr && *p != 0;) {
			char*          end = nullptr;
			const uint64_t a   = std::strtoull(p, &end, 16);
			if (end == p) break;
			w.push_back(a);
			p = *end == ',' ? end + 1 : end;
		}
		if (w.empty()) w = {0x860b720418ull, 0x860b85c0d8ull};
		if (AprShared::Rw451On()) {
			std::string s;
			for (const auto a: w) s += " 0x" + [a] { char b[24]; std::snprintf(b, sizeof b, "%" PRIx64, a); return std::string(b); }();
			std::fprintf(stderr, "[bc5] exp 0451 (tag rw451): watched VAs:%s\\n", s.c_str());
		}
		return w;
	}();
	return v;
}
static void Rw451Backing(uint64_t va, char* out, size_t n) {
	uint64_t      dmem = 0;
	int32_t       type = 0, prot = 0;
	const int     f    = bc5_exp0401_amm_page(va & ~(AMM_PAGE_SIZE - 1u), &dmem, &type, &prot);
	if (f & 1)
		std::snprintf(out, n, "page dmem 0x%" PRIx64 " (byte 0x%" PRIx64 ") type %d prot 0x%x%s%s", dmem, dmem + (va & (AMM_PAGE_SIZE - 1u)), type, static_cast<unsigned>(prot),
		              (f & 4) ? " counted" : "", (f & 2) ? ", in a PRT range" : "");
	else
		std::snprintf(out, n, "no page in the AMM table%s", (f & 2) ? ", in a PRT range" : "");
}
static std::string Rw451Thread() {
	char thr[16] = "?";
	pthread_getname_np(pthread_self(), thr, sizeof thr);
	return thr;
}
static uint64_t Rw451Peek(uint64_t va) { // only through a page the AMM table holds: run u11a's first build read an
	// unmapped watched VA here, faulted into the AMM exit, and faulted again in the crash report (exit 139)
	if ((bc5_exp0401_amm_page(va & ~(AMM_PAGE_SIZE - 1u), nullptr, nullptr, nullptr) & 1) == 0) return ~2ull; // ~2: not read, no page
	uint64_t v = ~0ull;
	if (!AprShared::ReadGuest(va, &v)) v = ~1ull;
	return v;
}
static void Rw451Read(uint32_t file_id, uint64_t file_offset, uint64_t size, uint64_t destination, const char* how) {
	if (!AprShared::Rw451On()) return;
	for (const auto w: Rw451Watch()) {
		if (w < destination || w - destination >= size) continue;
		char b[160];
		Rw451Backing(w, b, sizeof b);
		std::fprintf(stderr, "[bc5] exp 0451 (tag rw451): read file id 0x%08x +0x%" PRIx64 " size 0x%" PRIx64 " -> 0x%016" PRIx64 "%s%s on '%s' covers 0x%" PRIx64
		             " (file offset 0x%" PRIx64 "); it holds 0x%016" PRIx64 " now; %s\\n",
		             file_id, file_offset, size, destination, how[0] ? " " : "", how, Rw451Thread().c_str(), w, file_offset + (w - destination), Rw451Peek(w), b);
	}
}
static void Rw451Amm(const CommandBufferState::AmmMapCommand& c, int result) {
	if (!AprShared::Rw451On()) return;
	for (const auto w: Rw451Watch()) {
		if (w < c.va || w - c.va >= c.size) continue;
		char b[160];
		Rw451Backing(w, b, sizeof b);
		std::fprintf(stderr, "[bc5] exp 0451 (tag rw451): AMM kind %u va 0x%016" PRIx64 " size 0x%" PRIx64 " dmem 0x%" PRIx64 " source 0x%" PRIx64 " type %d prot 0x%x -> 0x%08x on '%s' covers 0x%" PRIx64
		             "; after it: %s; it holds 0x%016" PRIx64 "\\n",
		             static_cast<unsigned>(c.kind), c.va, c.size, c.dmem_offset, c.source, c.type, static_cast<unsigned>(c.prot), static_cast<unsigned>(result), Rw451Thread().c_str(), w, b,
		             Rw451Peek(w));
	}
}
extern "C" void bc5_rw451_crash(unsigned long r8, unsigned long fault) {
	if (!AprShared::Rw451On()) return;
	std::vector<uint64_t> vas = Rw451Watch();
	if (r8 != 0) vas.push_back(r8);
	if (fault != 0) vas.push_back(fault);
	std::fprintf(stderr, "[bc5] exp 0451 (tag rw451): crash on '%s' (fault 0x%lx, r8 0x%lx):\\n", Rw451Thread().c_str(), fault, r8);
	for (const auto w: vas) {
		char b[160];
		Rw451Backing(w, b, sizeof b);
		uint64_t   dmem = 0;
		const bool has  = (bc5_exp0401_amm_page(w & ~(AMM_PAGE_SIZE - 1u), &dmem, nullptr, nullptr) & 1) != 0;
		std::string aliases;
		size_t      n_alias = 0;
		if (has) {
			std::unique_lock lk(g_bc5_amm_mutex, std::defer_lock);
			bool             locked = false;
			for (int i = 0; i < 100 && !(locked = lk.try_lock()); i++) std::this_thread::sleep_for(std::chrono::milliseconds(5));
			if (locked) {
				for (const auto& [pva, pg]: g_bc5_amm_pages) {
					if (pg.dmem != dmem || pva == (w & ~(AMM_PAGE_SIZE - 1u))) continue;
					if (++n_alias <= 8) {
						char a[40];
						std::snprintf(a, sizeof a, " 0x%" PRIx64, pva);
						aliases += a;
					}
				}
			} else {
				aliases = " (the AMM table's lock stayed busy)";
			}
		}
		std::fprintf(stderr, "[bc5] exp 0451 (tag rw451):   0x%016" PRIx64 ": %s; holds 0x%016" PRIx64 "; other VA pages on the same dmem: %zu%s\\n", w, b, Rw451Peek(w), n_alias, aliases.c_str());
	}
	std::fflush(stderr);
}
#endif
""")
open(out, "wb").write(t.encode("utf-8"))
print("rw451: path ids, reads and AMM commands over the watched VAs, and their backing at a crash (off unless BC5_0451_READ_WATCH=1)")
