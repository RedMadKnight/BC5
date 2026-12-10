import sys
p = sys.argv[1]
s = open(p, 'rb').read()
old_decl = (b"          b'#ifndef BC5_LEAN\n'\n"
            b"          b'static std::atomic<uint64_t> g_ib454_refused {0}, g_ib454_guest {0}; // exp 0454 (tag ib454)\n'\n"
            b"          b'#endif\n'\n")
assert s.count(old_decl) == 1, s.count(old_decl)
s = s.replace(old_decl, b'', 1)
add = (b"r3_old = (b'#ifndef BC5_LEAN\n'\n"
       b"          b'static std::atomic<uint64_t> g_rs454_copies {0}, g_rs454_bytes {0}, g_rs454_ns {0};\n'\n"
       b"          b'#endif\n')\n"
       b"r3_new = (b'#ifndef BC5_LEAN\n'\n"
       b"          b'static std::atomic<uint64_t> g_rs454_copies {0}, g_rs454_bytes {0}, g_rs454_ns {0};\n'\n"
       b"          b'static std::atomic<uint64_t> g_ib454_refused {0}, g_ib454_guest {0}; // exp 0454 (tag ib454): counted in indirect_buffer\n'\n"
       b"          b'#endif\n')\n"
       b"reps.append((r3_old, r3_new))\n"
       b"r4_old = (b'\t\t             static_cast<unsigned long long>(by), static_cast<unsigned long long>(tn), by != 0 ? static_cast<double>(tn) * 1024.0 / static_cast<double>(by) : 0.0, Direct::timing_now());\n')\n"
       b"r4_new = (b'\t{\n'\n"
       b"          b'\t\tstd::fprintf(stderr, \"[bc5] exp 0454 (tag rs454): cost: %llu job copies, %llu bytes, %llu ns (%.1f ns per KiB) by t %.1f s\\n\", static_cast<unsigned long long>(k),\n'\n"
       b"          + r4_old +\n"
       b"          b'\t\tstd::fprintf(stderr, \"[bc5] exp 0454 (tag ib454): %llu IB targets below 0x10000 not followed, %llu taken from the guest, by t %.1f s\\n\", static_cast<unsigned long long>(g_ib454_refused.load()),\n'\n"
       b"          b'\t\t             static_cast<unsigned long long>(g_ib454_guest.load()), Direct::timing_now());\n'\n"
       b"          b'\t}\n')\n"
       b"r4_old = (b'\t\tstd::fprintf(stderr, \"[bc5] exp 0454 (tag rs454): cost: %llu job copies, %llu bytes, %llu ns (%.1f ns per KiB) by t %.1f s\\n\", static_cast<unsigned long long>(k),\n'\n"
       b"          + r4_old)\n"
       b"reps.append((r4_old, r4_new))\n")
anchor = b"for k, (o, n) in enumerate(reps, 1):\n"
assert s.count(anchor) == 1
s = s.replace(anchor, add + anchor, 1)
open(p, 'wb').write(s)
