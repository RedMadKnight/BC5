#!/usr/bin/env python3
# bake 0448f (b), part 7 slice b (tag ln448), after mkf5a.py (unit f91c2db4). Text-anchored (each anchor checked unique).
# 1. The descriptor-target pass (dt412 and its exp 0439 extras): R switches out of BOTH builds (PROMOTE pm439, LABEL_UC
#    uc439, DT_DEPTH=3, DT_IMAGES, DT_STRICT; dt412's level-2 walk back to its baseline form); then the whole host part
#    out of LEAN, where it was compiled and unreachable (its words are read through BC5_DIAG_ENV, null in lean), with
#    empty stubs for its two calls.
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'f91c2db4', 'not the unit after mkf5a.py'
L = raw.decode('utf-8', 'surrogateescape').split('\n')


def find(text, start=0):
    hits = [i for i in range(start, len(L)) if text in L[i]]
    assert hits, ('not found', text)
    return hits[0]


def one(text):
    hits = [i for i in range(len(L)) if text in L[i]]
    assert len(hits) == 1, (text, len(hits))
    return hits[0]


def drop(first, last_text, last_must_be_within=400):
    """delete from the line holding `first` (unique) to the first line from there holding `last_text`, inclusive"""
    a = one(first)
    b = find(last_text, a)
    assert b - a <= last_must_be_within, (first, b - a)
    del L[a:b + 1]
    return b - a + 1


def drop_until(first, before_text):
    """delete from the line holding `first` (unique) up to, not including, the next line holding `before_text`"""
    a = one(first)
    b = find(before_text, a + 1)
    del L[a:b]


def drop_fn(first):
    """delete a column-0 definition: from the line holding `first` (unique) to its closing line '}'"""
    a = one(first)
    b = a
    while L[b] != '}': b += 1
    del L[a:b + 1]


def sub(text, old, new):
    i = one(text)
    assert L[i].count(old) == 1, (text, old)
    L[i] = L[i].replace(old, new)


def dropline(text):
    del L[one(text)]


# --- pm439 (BC5_0439_PROMOTE, R) ---
dropline('static void pm439_force(uint64_t lo, uint64_t hi); // exp 0439 (tag pm439)')
dropline('	pm439_force(lo, hi); // exp 0439 (tag pm439): rule 1, a named target is imported')
dropline('static bool pm439_on();')
sub('if (((path == nullptr || path[0] == 0) && !pm439_on()) || ib == nullptr || n == 0) return;',
    '(((path == nullptr || path[0] == 0) && !pm439_on()) || ib == nullptr', '(path == nullptr || path[0] == 0 || ib == nullptr')
drop_until('// exp 0439 (tag pm439): the run-time promotion, live (see mkpm439.py)', 'static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {')
dropline('	pm439_pass(); // exp 0439 (tag pm439)')
dropline('const bool     pm_wide = pm439_on() && hi - lo >= (64ull << 20u); // exp 0439 (tag pm439)')
dropline('if (pm439_on() && !pm_wide && g_pm_state.load() == 2) pm439_promote_view(lo);')
sub('const uint64_t asked = (mode == 1 && !pm_wide) ? direct_force(lo, hi) : dt412_missing(lo, hi);',
    '(mode == 1 && !pm_wide) ?', 'mode == 1 ?')
# --- uc439 (BC5_0439_LABEL_UC, refuted) ---
drop_until('// exp 0439 (tag uc439): the label chunks a submit names', 'static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {')
dropline('	uc439_pass(ib, num_dwords); // exp 0439 (tag uc439): before the mappings are synced')
# --- DT_DEPTH=3, DT_IMAGES, DT_STRICT (R); the level-2 walk back to dt412's baseline ---
a = one('// exp 0439 (tag dt439): BC5_0439_DT_DEPTH=3 follows level-2 plain pointers one table deeper; BC5_0439_DT_LOG=1 logs tables')
L[a] = '// exp 0439 (tag dt439): BC5_0439_DT_LOG=1 logs the level-2 tables a user-data pointer leads to'
drop_fn('static int dt439_depth() {')
drop_until('// exp 0439 (tag dt439 images, 11-26 after ZT25)', 'static void dt439_log_table(const char* kind, uint32_t n, int level, uint64_t a, const std::vector<uint32_t>& tab);')
sub('static std::atomic<uint64_t>   g_dt439_bytes[5] = {}, g_dt439_named[5] = {}, g_dt439_rej {0};', ', g_dt439_rej {0}', '')
dropline('static thread_local int        t_dt439_reason = 0;')
drop_fn('static bool dt439_under_view(uint64_t a) {')
drop_until('// 11-26 (after ZL1, the top session\'s go): BC5_0439_DT_STRICT=1', '// 11-26 (the top session\'s method, v2 after ZL2): BC5_0439_DT_GW=<file>')
drop_until('// a table read through the guest views (the CPU\'s mapping of guest memory), for a chunk not yet GPU-mapped',
           'static void dt439_log_table(const char* kind, uint32_t n, int level, uint64_t a, const std::vector<uint32_t>& tab) {')
sub('const int dt439_r = t_dt439_reason != 0 ? t_dt439_reason : (level >= 1 && level <= 3 ? level : 0); // exp 0439 (tag dt439)',
    't_dt439_reason != 0 ? t_dt439_reason : (level >= 1 && level <= 3 ? level : 0)', 'level == 1 || level == 2 ? level : 0')
a = one('const std::vector<uint32_t> t1 = tab; // exp 0439 (tag dt439): tab is reused below')
b = find('	    });', find('dt412::block(t1.data(), dt412::kTableDws, [&](uint32_t k, uint64_t a2, uint64_t bytes2, bool plain2) {', a))
assert b - a == 36, b - a
L[a:b + 1] = [
    '		    if (dt439_log()) dt439_log_table(kind, n, 2, a, tab); // exp 0439 (tag dt439), 11-26 (ZT24): the level-2 table too',
    '		    dt412::block(tab.data(), dt412::kTableDws, [&](uint32_t k, uint64_t a2, uint64_t bytes2, bool) { take(a2, bytes2, 2, k); });',
]
a = one('journal("dt439 reasons: t %.0f s: %s MiB (named ranges): user data %.1f')
assert 'g_dt439_rej.load());' in L[a + 2]
L[a:a + 3] = [
    '			journal("dt439 reasons: t %.0f s: %s MiB (named ranges): user data %.1f (%" PRIu64 "), level-2 V#/pointer %.1f (%" PRIu64 ")\\n", now,',
    '			        mode == 1 ? "imported" : "would import", g_dt439_bytes[1].load() / 1048576.0, g_dt439_named[1].load(), g_dt439_bytes[2].load() / 1048576.0, g_dt439_named[2].load());',
]
dropline('if (dt439_strict()) journal("dt439 strict: t %.0f s: rejected level-2')
# --- lean: the host part of dt412 (and everything of exp 0439 on it) out, empty stubs for its call ---
a = one('// Experiment 0412 (tag dt412): the host\'s part of dt0412.inc.')
b = one('static void dt412_pass(const uint32_t* ib, uint32_t n, const char* kind) {')
while L[b] != '}': b += 1
L[b + 1:b + 1] = ['#else', 'static inline void dt412_pass(const uint32_t*, uint32_t, const char*) {} // exp 0448 (tag ln448): unreachable in lean', '#endif']
L[a:a] = ['#ifndef BC5_LEAN // exp 0448 (tag ln448): the descriptor-target pass, a diagnostic (its words are BC5_DIAG_ENV: none in lean)']
for inc in ('#include <sys/uio.h>      // exp 0439 (tag dt439 gw): process_vm_readv', '#include <sys/mman.h>     // exp 0439 (tag dt439 gw): mincore'):
    i = one(inc)
    L[i:i + 1] = ['#ifndef BC5_LEAN // exp 0448 (tag ln448)', inc, '#endif']

# 2. rm439 (BC5_0439_REL_MEM, the top's yes of 12-02: off in what he saw, off everywhere) and rp107's REL_POL in the same
#    block: out of both builds, with the word in the pinned table
a = one('{ // exp 0439 (tag rm439): label RELEASE_MEMs to memory (see mkrm106.py)')
assert L[a - 1] == '#endif' and L[a].startswith('\t{')
b = a
while L[b] != '\t}': b += 1
assert b - a == 57, b - a
del L[a:b + 1]
sub('{"BC5_0439_VA_DEFER", "3"}, {"BC5_0439_REL_MEM", "0"}};', ', {"BC5_0439_REL_MEM", "0"}};', '};')
sub('// submit (VA_DEFER=3), release data through TC_L2 (REL_MEM=0). setenv(name, value, 0)', ', release data through TC_L2 (REL_MEM=0).', '.')
# 3. nm439 (BC5_0439_NO_MERGE, R; its line printed in lean at the first merge pass)
drop('	static const bool nm439 = [] { // exp 0439 (tag nm439)', '	}();', 6)
sub('	if (!nm439 && now - S.merge_ns > 250\'000\'000ull) {', '!nm439 && ', '')
# 4. ro110 (BC5_0439_REPLAY_OBSERVE, R; KIT-AUDIT: not ported)
dropline('static std::atomic<uint64_t> g_ro110_replays {0}; // exp 0439 (tag ro110)')
drop_fn('static bool ro110_on() {')
dropline('static thread_local bool     t_ro110 = false; // exp 0439 (tag ro110)')
sub('const bool done = t_ro110 || (!t_gpu_done.empty() && gpu_packet_done(buf + i));', 't_ro110 || (!t_gpu_done.empty() && gpu_packet_done(buf + i)); // this packet ran on the real GPU (ro110: an observing replay takes every packet as done)',
    '!t_gpu_done.empty() && gpu_packet_done(buf + i); // this packet ran on the real GPU')
dropline('	t_ro110 = ro110_on() && t_gpu_done.empty() && kind != nullptr && std::strcmp(kind, "dcb") == 0; // exp 0439 (tag ro110)')
dropline('	if (t_ro110) g_ro110_replays++;')
dropline('	t_ro110 = false;')
sub('Direct::journal("c109 (exp 0439): host replays in the last 10 s by kind:', ' ro110: %" PRIu64 " replays observed only (all so far);', '')
sub('Direct::journal("c109 (exp 0439): host replays in the last 10 s by kind:', ' g_ro110_replays.load(),', '')
# 5. bl439's SOFT_LINES word: lean keeps the constant
a = one('	static const uint64_t bl439_cap = [] { // exp 0439 (tag bl439): BC5_0439_SOFT_LINES, default 2000 as before')
assert L[a + 3] == '	}();'
L[a + 4:a + 4] = ['#else', '	static constexpr uint64_t bl439_cap = 2000; // exp 0448 (tag ln448): the word is a diagnostic', '#endif']
L[a:a] = ['#ifndef BC5_LEAN // exp 0448 (tag ln448)']
# 6. fo439 (the flip-order record) and sr439b/c (frame dump, pass census): out of lean with their calls; no empty stubs
#    left in lean except bc5_sr439b_pad (src/libs/controller.cpp calls it in every build; an empty function there)
FEN = '#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean'


def fence(first, n=1):
    a = one(first)
    L[a + n:a + n] = ['#endif']
    L[a:a] = [FEN]


def drop_else(first_stub):
    """remove a lean #else branch of stubs: from the '#else' before `first_stub` to before its '#endif'"""
    a = one(first_stub)
    assert L[a - 1] == '#else' or (L[a - 1].startswith('template') and L[a - 2] == '#else'), L[a - 1]
    a = a - 1 if L[a - 1] == '#else' else a - 2
    b = a
    while L[b] != '#endif': b += 1
    del L[a:b]


drop_else('static uint64_t fo439_begin(int) { return 0; }')
drop_else('static void sr439c_flip() {}')
fence('			fo439_hit(s.index); // exp 0439 (tag fo439)')
fence('	const uint64_t fo_seq = fo439_begin(index); // exp 0439 (tag fo439)', 3)
fence('	fo439_surface(fo_seq, s.data, s.meta,')
fence('		uint64_t ncomp = 0; // exp 0439 (tag bl439): keys that are picture data, not a clear code')
fence('			ncomp += !(v == 0x00 || v == 0xFF || v == 0x40 || v == 0x80 || v == 0xC0 || v == 0x20 || v == 0x10);')
fence('		fo439_keys(fo_seq, n00, nff, ncomp); // exp 0439 (tag fo439)')
fence('			fo439_dc(fo_seq, 1); // exp 0439 (tag fo439)')
fence('				if (ok) sr439b_dark(sd, sw, sh);', 2)
fence('	fo439_drained(fo_seq); // exp 0439 (tag fo439)')
a = one('	fo439_dc(fo_seq, ok ? 2 : 3); // exp 0439 (tag fo439)')
assert L[a + 6] == '	}' and 'fo439_retried' in L[a + 5]
fence('	fo439_dc(fo_seq, ok ? 2 : 3); // exp 0439 (tag fo439)', 7)
fence('	if (ok) sr439b_dark(s.data, s.w, s.h); // exp 0439 (tag sr439b): the decompressed display surface', 2)
fence('			Bc5Gc::Direct::fo439_post(index); // exp 0439 (tag fo439)')
fence('							Bc5Gc::Direct::fo439_copied(it.second); // exp 0439 (tag fo439)')
fence('#include "bc5/sr0439b.hpp" // exp 0439 (tag sr439b): the frame-dump catcher')

open(p, 'wb').write('\n'.join(L).encode('utf-8', 'surrogateescape'))
print('mkf7b: slice b (tag ln448)')
