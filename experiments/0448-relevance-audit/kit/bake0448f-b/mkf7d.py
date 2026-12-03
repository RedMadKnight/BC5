#!/usr/bin/env python3
# bake 0448f (b), slice d of part 7 (tag ln448b): lean without F's diagnostic code. Parts 1-6 put these into both builds
# (or lean only); each is a record, a line or a counter for us, not behaviour, so the lean build compiles it out:
#   gw448 (gw448, gw448b, gw448c): the named-wait slots, their guards at every wait, the event-queue slot, the fault lines
#   the start line of tr448f (the module and num_kcq) and ex113's line for BC5_0439_EXIT_GPU_LADDER=0
#   the exit's lines: ex448 (the teardown's summary), ex448b (a stuck submit: the thread's name and the line; the fault
#     record still ends the run), the stand-in ladder's line and its exit directory with heads.txt (ex113, pl439), pl439e's
#     line, ex448b's line for a job back with an error (the record still follows), dca439's line for a failed decompress
#   the counters only those lines read: g_ex448_tid, g_ex448c_released, g_ex113_jobs/writes, p109's g_wto_last_ns
#   the fault record's additions of parts 1-6: gw448's lines, rp107's quick dump (a sudo helper spawned at the fault),
#     heads.txt (pl439c: pl439_heads, pl439_writes), p109's line, k6439's journal line and the mapping flags (lean writes
#     the shared build's two columns), pw439's pieces in the timeout probe
#   fm448b's lean line before a compressed present (videoOut.cpp) and bc5_dc439_describe, which only fm448's lines call
# The A/B switches (BC5_0448_CQ_ONE, EXIT_LADDER, FLIP_LABEL_BOUND, PRESENT_POLL) and every behaviour stay. Normal
# compiles what it did (a few locals gain [[maybe_unused]]).
#   mkf7d.py <unit after mkf6l.py (5cd18639)> <videoOut.cpp (8397ec88)>
import hashlib, re, sys

p, v = sys.argv[1], sys.argv[2]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '5cd18639', 'not the unit after mkf6l.py'
s = raw.decode('utf-8', 'surrogateescape')
rv = open(v, 'rb').read()
assert hashlib.md5(rv).hexdigest()[:8] == '8397ec88', 'not the videoOut.cpp of F'
t = rv.decode('utf-8', 'surrogateescape')
F0 = '#ifndef BC5_LEAN // exp 0448 (tag ln448b): a diagnostic, not in lean\n'
F1 = '#endif\n'
NL = '\n'


def fence(a, n=1):
    global s
    assert s.count(a) == n, (a[:120], s.count(a))
    s = s.replace(a, F0 + a + F1)


def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:120], s.count(a))
    s = s.replace(a, b)


def block(start, end_after, more=''):
    # fence from the line holding `start` to the end of the line holding `end_after`, then the exact text `more`
    global s
    assert s.count(start) == 1, (start[:120], s.count(start))
    i = s.index(start)
    i = s.rindex(NL, 0, i) + 1
    j = s.index(end_after, i)
    j = s.index(NL, j) + 1
    if more:
        assert s[j:j + len(more)] == more, (end_after[:60], repr(s[j:j + 80]))
        j += len(more)
    s = s[:i] + F0 + s[i:j] + F1 + s[j:]


def line_of(needle):
    # fence the one line holding `needle`
    global s
    assert s.count(needle) == 1, (needle[:120], s.count(needle))
    i = s.index(needle)
    i = s.rindex(NL, 0, i) + 1
    j = s.index(NL, i) + 1
    s = s[:i] + F0 + s[i:j] + F1 + s[j:]


# gw448: the block and every guard
block('// exp 0448 (tags gw448, gw448b): where the game thread waits',
      'std::fprintf(stderr, "[bc5] exp 0448 (tag gw448): no title thread waits for its GPU event queue\\n");',
      '\tstd::fflush(stderr);\n}\n')
out, n_gw = [], 0
for L in s.split(NL):
    if re.search(r'\bconst (?:(?:Bc5Gc::)?Direct::)?Gw448(?:Eq)? gw448(?:eq)?[ ;(]', L):
        out += [F0.rstrip(NL), L, F1.rstrip(NL)]
        n_gw += 1
    else:
        out.append(L)
s = NL.join(out)
assert n_gw == 12, n_gw
fence('\tgw448_line();              // exp 0448 (tag gw448)\n')
# tr448f's start line
block('\tchar kcq[16] = {};', 'std::fprintf(stderr, "[bc5] exp 0448 (tag tr448f): %s (amdgpu num_kcq %s)\\n"')
# ex113's line for =0
line_of('if (!o) std::fprintf(stderr, "[bc5] exp 0439 (tag ex113): BC5_0439_EXIT_GPU_LADDER=0')
# the counters the lines read
fence('static std::atomic<long> g_ex448_tid {0}; // exp 0448 (tag ex448b): the thread that entered a submit last\n')
fence('\tg_ex448_tid.store(static_cast<long>(syscall(SYS_gettid))); // exp 0448 (tag ex448b)\n')
fence('static std::atomic<uint64_t> g_ex113_jobs {0}, g_ex113_writes {0};\n')
fence('\t\t\tg_ex113_jobs++;\n\t\t\tg_ex113_writes += w;\n')
fence('static std::atomic<uint64_t> g_ex448c_released {0};\n')
fence('\t\t\t\tg_ex448c_released++;\n')
line_of('static std::atomic<uint64_t>        g_wto_last_ns {0}; // exp 0439 (tag p109)')
line_of('g_wto_last_ns.store(now_ns()); // exp 0439 (tag p109)')
# heads.txt (pl439c): pl439_writes and pl439_heads
block("// tag pl439c: the fault record's heads.txt (lean): the jobs in flight",
      'if (writers == 0) std::fprintf(f, "   writer: no job in flight writes it', '\t}\n\tstd::fclose(f);\n}\n')
line_of('pl439_heads(dir + "/heads.txt"); // exp 0439 (tag pl439c)')
# the exit's lines
rep('\tconst int      sub0 = g_pl_inflight.load();\n\tconst uint64_t lockup = ex448_lockup_ns();',
    '\t[[maybe_unused]] const int sub0 = g_pl_inflight.load();\n\tconst uint64_t lockup = ex448_lockup_ns();')
block('\t\t\tconst long tid = g_ex448_tid.load();', 'g_pl_inflight.load(), static_cast<double>(lockup) / 1e9, tid, comm);')
rep('\tconst uint64_t t_sub = SoftCp::now_ns() - t0;\n\t// exp 0448 (tag ex448c): every job completes;',
    '\t[[maybe_unused]] const uint64_t t_sub = SoftCp::now_ns() - t0;\n\t// exp 0448 (tag ex448c): every job completes;')
block('\t{ // exp 0448 (tag ex448b): in lean too', 'g_ex448c_released.load());', '\tstd::fflush(stderr);\n}\n')
rep('\tconst int      sub0     = g_pl_inflight.load(); // tag pl439b: submits past the gate when the flag went up',
    '\t[[maybe_unused]] const int sub0 = g_pl_inflight.load(); // tag pl439b: submits past the gate when the flag went up')
rep('\tconst uint64_t t_sub    = SoftCp::now_ns() - t0;\n\tconst int      sub_left = g_pl_inflight.load();',
    '\t[[maybe_unused]] const uint64_t t_sub    = SoftCp::now_ns() - t0;\n\t[[maybe_unused]] const int      sub_left = g_pl_inflight.load();')
block('\tif (left != 0) { // exp 0439 (tag ex113): the jobs the drain could not release',
      'g_ex113_jobs.load(), g_ex113_writes.load()); // tag pl439b: the submits counted first')
fence('\t\t\tstatic std::atomic<uint64_t> n_pe {0};\n\t\t\tif (n_pe++ == 0) std::fprintf(stderr, "[bc5] exp 0439 (tag pl439e): a fence timeout during the exit drain: no fault record (the drain ends the run)\\n");\n')
line_of('std::fprintf(stderr, "[bc5] exp 0448 (tag ex448b): %s job #%" PRIu64 " came back from the kernel with error %d')
line_of('if (!ok) std::fprintf(stderr, "[bc5] exp 0439 (tag dca439): decompress of index %d')
# the fault record's additions
block("\t// exp 0439 (tag rp107): the hang helper's quick dump before anything is released or ended (both builds)",
      '\t\tposix_spawn_file_actions_destroy(&fa);', '\t}\n')
line_of('if (!qk107_tmp.empty()) std::rename(qk107_tmp.c_str(), (dir + "/quick.txt").c_str()); // exp 0439 (tag rp107)')
block("\t\t{ // exp 0439 (tag p109): the soft CP's waits that timed out (both builds)",
      'if (n != 0) std::fprintf(f, "%.3f s before this record\\n"', '\t\t}\n')
block("\tif (g_dev) { // exp 0439 (tag k6439): the GPU mapping at the fault and the host's map entry there",
      'cover < 0 ? "absent" : (cover ? "the K1r READ-ONLY ZERO COVER" : "the title\'s memory"));', '\t}\n')
rep('''			std::fprintf(fm, "# gpu_va size readonly shared (exp 0439 tag k6439: the flags)\\n");
			for (const auto& m: maps) {
				std::fprintf(fm, "0x%" PRIx64 " 0x%" PRIx64 " %d %d\\n", static_cast<uint64_t>(m.va), static_cast<uint64_t>(m.size), m.readonly ? 1 : 0, m.shared ? 1 : 0);
''', '''#ifndef BC5_LEAN // exp 0448 (tag ln448b): k6439's flags, a diagnostic (lean writes the shared build's two columns)
			std::fprintf(fm, "# gpu_va size readonly shared (exp 0439 tag k6439: the flags)\\n");
#else
			std::fprintf(fm, "# gpu_va size\\n");
#endif
			for (const auto& m: maps) {
#ifndef BC5_LEAN // exp 0448 (tag ln448b)
				std::fprintf(fm, "0x%" PRIx64 " 0x%" PRIx64 " %d %d\\n", static_cast<uint64_t>(m.va), static_cast<uint64_t>(m.size), m.readonly ? 1 : 0, m.shared ? 1 : 0);
#else
				std::fprintf(fm, "0x%" PRIx64 " 0x%" PRIx64 "\\n", static_cast<uint64_t>(m.va), static_cast<uint64_t>(m.size));
#endif
''')
block('\t\t{ // exp 0439 (tag pw439): the IBs this buffer calls or chains to, written beside it',
      'if (!ibs.empty()) journal("timeout probe: %zu pieces of %s #%" PRIu64 " written as %s.piece-NN-<address>.bin\\n"', '\t\t}\n')
# bc5_dc439_describe (the DIRECT definition): only fm448's lines call it
block("// exp 0448 (tag fm448): what is known for a data address, for the presenter's line.",
      'kHow[last->how >= 0 && last->how <= 5 ? last->how : 0]); // exp 0448 (tag fm448b): pending', '\t}\n}\n')
# the journal's once-a-second fdatasync with EOP_FLIP (ew439): for our reading after a crash
block("\t\t\tif (ef_on()) { // exp 0439 (tag ew439): the journal's last seconds survive a crash", '\t\t\t\t\tfdatasync(fileno(f));', '\t\t\t\t}\n\t\t\t}\n')
# the job record's fields only heads.txt read (pl439c): the kind, the submit time, a wait's buffer and offset
rep('\tuint64_t              id = 0, kseq = 0, t_sub = 0; // tag pl439c: t_sub\n\tchar                  kind[12] = {};             // tag pl439c\n',
    '\tuint64_t              id = 0, kseq = 0;\n' + F0 + '\tuint64_t              t_sub = 0;    // tag pl439c\n\tchar                  kind[12] = {}; // tag pl439c\n' + F1)
rep('static uint64_t pl439_submit(const char* kind, int ring,', 'static uint64_t pl439_submit([[maybe_unused]] const char* kind, int ring,')
fence('\tj.t_sub = SoftCp::now_ns(); // tag pl439c\n\tstd::snprintf(j.kind, sizeof(j.kind), "%s", kind != nullptr ? kind : "?");\n')
fence('\tconst uint32_t* buf = nullptr;                            // tag pl439c\n\tuint32_t        off = 0;                                  // tag pl439c\n')
rep('\t\t\t\t\tout.label = label; out.buf = ib; out.off = i; // tag pl439c\n',
    '\t\t\t\t\tout.label = label; // tag pl439c\n' + F0 + '\t\t\t\t\tout.buf = ib; out.off = i;\n' + F1)
# umr_on_timeout: dead in lean (BC5_DIAG_ENV is nullptr there); its body, with parts 1-6's additions (sh439, pq439), goes
i = s.index('static void umr_on_timeout() {\n') + len('static void umr_on_timeout() {\n')
j = s.index('\n}\n', i) + 1
assert 'umr: waves dumped' in s[i:j] and s[i:j].count('#if') == s[i:j].count('#endif'), s[i:j][:200]
s = s[:i] + F0 + s[i:j] + F1 + s[j:]
# videoOut.cpp: fm448b's lean-only line goes
a = t.index('#ifdef BC5_LEAN\n\t\t\tif (!(fm448_on() && fm448_kept >= 0 ? fm448_kept == 1 : fm448_now == 1)) { // exp 0448 (tag fm448b)')
b = t.index('#endif\n', a) + len('#endif\n')
assert t[a:b].count('std::fprintf') == 1 and t[a:b].count('#if') == 1, t[a:b]
t = t[:a] + t[b:]
assert t.count('#ifdef BC5_LEAN') == 0
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
open(v, 'wb').write(t.encode('utf-8', 'surrogateescape'))
print('mkf7d: unit', hashlib.md5(s.encode('utf-8', 'surrogateescape')).hexdigest()[:8], 'videoOut.cpp', hashlib.md5(t.encode('utf-8', 'surrogateescape')).hexdigest()[:8])
