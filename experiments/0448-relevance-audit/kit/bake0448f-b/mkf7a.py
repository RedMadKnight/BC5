#!/usr/bin/env python3
# bake 0448f (b), part 7 slice a (tag ln448): diagnostics out of the LEAN build, with their code (kit/bake0448f-b/
# PART7-CLASSES.md): the acb record a109 (a global mutex per acb submit, fence, doorbell move and replay), the soft CP's
# CPU-write ring cw107 (an atomic, a clock read and a thread name per guest write; the call stays, empty in lean), the
# replay census of ro112 (a mutex per host-address write and per CPU wait of a marked replay), ts113's kind, the backend
# counter declarations va439s/va439l, and the refuted SOFT_HOLD arm (p109). The normal build is unchanged.
# Works on the unit after mkf34.py (md5 fbdfc215), by line number, checking each line's text first; bottom-up.
import hashlib, sys

p = sys.argv[1]
raw = open(p, 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == 'fbdfc215', 'not the unit after mkf34.py'
L = raw.decode('utf-8', 'surrogateescape').split('\n')


def at(n, text):  # line n (1-based) holds text
    assert text in L[n - 1], (n, text, L[n - 1][:120])


ops = []  # (first, last, before_lines, after_lines): insert before line `first` and after line `last`


def fence(a, b, check_a, check_b=None, stub=None):
    at(a, check_a)
    if check_b: at(b, check_b)
    after = ['#else'] + stub + ['#endif'] if stub else ['#endif']
    ops.append((a, b, ['#ifndef BC5_LEAN // exp 0448 (tag ln448): a diagnostic, not in lean'], after))


# a109
fence(21832, 21832, 'it.job.a109 = a109_submit(')
fence(19765, 19765, 'a109_fence(j.a109);')
fence(18197, 18197, 'uint64_t                 a109 = 0;')
fence(16016, 16026, 'a109_write(dir + "/acbs.txt");', '	}')
fence(2761, 2765, 'tag a109): the title', '			}')
fence(2656, 2656, 'a109_replayed(buf, t_a109_cpu);')
fence(2639, 2639, 't_a109_cpu = 0;')
fence(2570, 2570, 't_a109_cpu++;')
fence(816, 877, '// exp 0439 (tag a109): the last 8 acbs per guest compute queue', '}')
# p109's refuted arm (the count of timed-out waits stays: the fault record reads it in both builds)
fence(2196, 2204, 'tag p109): BC5_0439_SOFT_HOLD=1', '			}')
# ts113
fence(2644, 2644, 't_kind113 = kind;')
fence(1808, 1808, 'static thread_local const char* t_kind113')
# ro112's census: its counters stay (cheap atomics, the c109 line of the normal build); the mutexes and lists go
fence(2141, 2142, 'std::lock_guard lk(g_ro112_mu);', 'g_ro112_mwait_addrs')
fence(1830, 1831, 'std::lock_guard lk(g_ro112_mu);', 'g_ro112_host_addrs')
# cw107: the ring out of lean, the call empty
fence(1657, 1679, '// exp 0439 (tag cw107): the soft CP', '}', stub=['static inline void cw107(uint64_t, uint64_t, uint32_t) {} // exp 0448 (tag ln448): empty in lean'])
# va439s / va439l: declarations of backend counters, read by normal-only lines
fence(900, 908, 'bc5_va439_plain_busy', 'bc5_va439_mark')
ops.sort(key=lambda o: -o[0])
for a, b, before, after in ops:
    L[b:b] = after
    L[a - 1:a - 1] = before
open(p, 'wb').write('\n'.join(L).encode('utf-8', 'surrogateescape'))
print('mkf7a: %d fences (tag ln448)' % len(ops))
