# BC5 exp 0451 (tags ns451, mg451): u71's host part, src/libs/bc5LleAgc.cpp (after mkrn451h.py).
# usage: python3 -I mkns451h.py <bc5LleAgc.cpp> <out>
#
# ns451 (BC5_0451_REPLAY_INPLACE_ANY=1, read by the backend, mkns451b.py): the fix. execute() treats a packet as done
# when the backend says that it lies in a guest piece the GPU runs in place (bc5_ns451_inplace), whichever job ran it.
# On the PS5 only the CP writes these labels. This does not apply after a failed submission (t_replay_failed),
# because then the CPU replay is the only execution.
# mg451 (BC5_0451_LABEL_MONO, normal build only): a catcher-guard, not faithful by itself. It records each label
# that a guest WAIT_REG_MEM compares to memory with == or >= (functions 3 and 5). A host write of a lower value to
# such a label (32-bit wrap-aware compare) is counted and named. With 1 it is also skipped; with 2 it is only counted
# (the u71a setting, so that a remaining stale write shows without being hidden).
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")


def sub(old, new, n=1):
    global t
    assert t.count(old) == n, "not exactly %d (%d): %s" % (n, t.count(old), old[:90])
    t = t.replace(old, new)


sub("extern \"C\" __attribute__((weak)) int bc5_nr451_inplace(const unsigned int* p); // exp 0451 (tag nr451): the backend's, see mknr451b.py\n",
    "extern \"C\" __attribute__((weak)) int bc5_nr451_inplace(const unsigned int* p); // exp 0451 (tag nr451): the backend's, see mknr451b.py\n"
    "extern \"C\" __attribute__((weak)) int bc5_ns451_inplace(const unsigned int* p); // exp 0451 (tag ns451): the backend's, see mkns451b.py\n")

sub("		if (!done && !t_replay_failed && bc5_nr451_inplace != nullptr && bc5_nr451_inplace(buf + i) != 0) done = true; // exp 0451 (tag nr451): it ran in place on the GPU\n",
    "		if (!done && !t_replay_failed && bc5_nr451_inplace != nullptr && bc5_nr451_inplace(buf + i) != 0) done = true; // exp 0451 (tag nr451): it ran in place on the GPU\n"
    "		if (!done && !t_replay_failed && bc5_ns451_inplace != nullptr && bc5_ns451_inplace(buf + i) != 0) done = true; // exp 0451 (tag ns451): any job ran its piece in place\n")

sub("static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {\n"
    "	if (address == 0) {\n"
    "		return;\n"
    "	}\n",
    "#ifndef BC5_LEAN // exp 0451 (tag mg451): see mkns451h.py; a catcher-guard\n"
    "static int mg451_mode() {\n"
    "	static const int m = [] {\n"
    "		const char* e = std::getenv(\"BC5_0451_LABEL_MONO\");\n"
    "		const int   v = (e != nullptr && (e[0] == '1' || e[0] == '2') && e[1] == 0) ? e[0] - '0' : 0;\n"
    "		std::fprintf(stderr, \"[bc5] exp 0451 (tag mg451): BC5_0451_LABEL_MONO=%d (a catcher-guard: a host write of a lower value to a label the guest waits on with == or >=; 1 skipped, 2 counted only)\\n\", v);\n"
    "		return v;\n"
    "	}();\n"
    "	return m;\n"
    "}\n"
    "static std::mutex                             g_mg451_mu;\n"
    "static std::unordered_map<uint64_t, uint32_t> g_mg451_waited; // under g_mg451_mu: label -> the function seen\n"
    "static std::atomic<uint64_t>                  g_mg451_low {0};\n"
    "static void mg451_wait(const uint32_t* p, uint32_t len) { // a WAIT_REG_MEM, performed or not\n"
    "	if (mg451_mode() == 0 || len < 7) return;\n"
    "	const uint32_t fn = p[1] & 7u;\n"
    "	if (((p[1] >> 4u) & 1u) == 0 || (fn != 3 && fn != 5)) return;\n"
    "	const uint64_t a = (p[2] & ~3u) | (static_cast<uint64_t>(p[3] & 0xffffu) << 32u);\n"
    "	if (a == 0) return;\n"
    "	std::lock_guard lk(g_mg451_mu);\n"
    "	if (g_mg451_waited.size() < 4096) g_mg451_waited.emplace(a, fn);\n"
    "}\n"
    "static bool mg451_skip(uint32_t data_sel, uint64_t a, uint32_t lo, uint32_t hi) { // true: a lower value, and mode 1\n"
    "	if (mg451_mode() == 0 || (data_sel != 1 && data_sel != 2)) return false;\n"
    "	{\n"
    "		std::lock_guard lk(g_mg451_mu);\n"
    "		if (g_mg451_waited.find(a) == g_mg451_waited.end()) return false;\n"
    "	}\n"
    "	bool low = false;\n"
    "	uint64_t cur = 0, want = 0;\n"
    "	if (data_sel == 1) {\n"
    "		cur = *reinterpret_cast<const volatile uint32_t*>(a), want = lo;\n"
    "		low = static_cast<int32_t>(lo - static_cast<uint32_t>(cur)) < 0;\n"
    "	} else {\n"
    "		cur = *reinterpret_cast<const volatile uint64_t*>(a), want = lo | (static_cast<uint64_t>(hi) << 32u);\n"
    "		low = static_cast<int64_t>(want - cur) < 0;\n"
    "	}\n"
    "	if (!low) return false;\n"
    "	const uint64_t k = ++g_mg451_low;\n"
    "	if (k <= 32 || (k & (k - 1)) == 0) {\n"
    "		char thr[16] = {};\n"
    "		pthread_getname_np(pthread_self(), thr, sizeof(thr));\n"
    "		std::fprintf(stderr, \"[bc5] exp 0451 (tag mg451): #%\" PRIu64 \": a host write of 0x%\" PRIx64 \" to 0x%\" PRIx64 \", which holds 0x%\" PRIx64 \" (lower; DATA_SEL %u) by a %s of %u dwords at %p, thread %s: %s\\n\", k, want, a, cur, data_sel,\n"
    "		             t_cur_kind != nullptr ? t_cur_kind : \"?\", t_cur_n, static_cast<const void*>(t_cur_buf), thr, mg451_mode() == 1 ? \"skipped\" : \"written (counted only)\");\n"
    "	}\n"
    "	return mg451_mode() == 1;\n"
    "}\n"
    "#endif\n"
    "static void write_timestamp_or_data(uint32_t data_sel, uint64_t address, uint32_t lo, uint32_t hi) {\n"
    "	if (address == 0) {\n"
    "		return;\n"
    "	}\n"
    "#ifndef BC5_LEAN\n"
    "	if (mg451_skip(data_sel, address, lo, hi)) return; // exp 0451 (tag mg451)\n"
    "#endif\n")

sub("			if (!done) lb451_note(buf, i, op, p, len); // exp 0451 (tag lb451)\n",
    "			if (!done) lb451_note(buf, i, op, p, len); // exp 0451 (tag lb451)\n"
    "			if (op == IT_WAIT_REG_MEM) mg451_wait(p, len); // exp 0451 (tag mg451): the GPU's waits too\n")

open(out, "wb").write(t.encode("utf-8"))
print("ns451h: the replay skips pieces any job ran in place; mg451 catcher-guard")
