#!/usr/bin/env python3
# bake 0448f kitS3 (tag fk450; exp 0450, the early kernel-hold class L09), on the unit 8cad4968 (mkr450.py):
# ReleaseFlexibleMemory keeps the range mapped and gives back its budget (memory.cpp's Bc5FlexRelease0450, made by
# mkmem450.py) under BC5_0450_FLEX_KEEP (std::getenv: lean too; on unless "0"; "0" unmaps it as before). The fr448
# catcher's journal text says which of the two ran.
#   mkr450b.py <unit 8cad4968> <out>
import hashlib, re, sys

raw = open(sys.argv[1], 'rb').read()
assert hashlib.md5(raw).hexdigest()[:8] == '8cad4968', 'not the kitS3 unit 8cad4968 (mkr450.py)'
s = raw.decode('utf-8', 'surrogateescape')
assert 'fk450' not in s


def T(x):  # four leading spaces -> one tab, line by line (the unit is tab-indented)
    out = []
    for line in x.split('\n'):
        m = re.match(r'^((?:    )*)', line)
        out.append('\t' * (len(m.group(1)) // 4) + line[len(m.group(1)):])
    return '\n'.join(out)


def rep(a, b, count=1):
    global s
    assert s.count(a) == count, (a[:90], s.count(a))
    s = s.replace(a, b)


rep(r'''} // namespace LibKernel::EventQueue
''', r'''} // namespace LibKernel::EventQueue

namespace LibKernel::Memory {
// exp 0450 (tag fk450): defined in src/kernel/memory.cpp by mkmem450.py; no header declares it (no header may change),
// so a build that pairs this unit with an unedited memory.cpp.o fails at the link.
int Bc5FlexRelease0450(uint64_t vaddr, size_t len);
} // namespace LibKernel::Memory
''')

rep('call %" PRIu64 ", %.1f MiB in all; BC5 unmaps it (the console keeps it mapped)\\n",',
    'call %" PRIu64 ", %.1f MiB in all; the console keeps it mapped, BC5 keeps it mapped unless BC5_0450_FLEX_KEEP=0\\n",')

rep(T(r'''    return Mem::KernelMunmap(reinterpret_cast<uint64_t>(addr), len);
}

// Tool memory:'''), T(r'''    static const bool fk450 = [] { // exp 0450 (tag fk450): see mkr450b.py
        const char* e = std::getenv("BC5_0450_FLEX_KEEP");
        const bool  b = !(e != nullptr && e[0] == '0' && e[1] == 0);
        std::fprintf(stderr, "[bc5] exp 0450 (tag fk450): BC5_0450_FLEX_KEEP=%d (%s)\n", b ? 1 : 0,
                     b ? "a released flexible range stays mapped, its budget comes back, as on the console" : "off: a released flexible range is unmapped");
        return b;
    }();
    if (fk450) {
        return Mem::Bc5FlexRelease0450(reinterpret_cast<uint64_t>(addr), len);
    }
    return Mem::KernelMunmap(reinterpret_cast<uint64_t>(addr), len);
}

// Tool memory:'''))

out = s.encode('utf-8', 'surrogateescape')
open(sys.argv[2], 'wb').write(out)
print('mkr450b:', sys.argv[2], hashlib.md5(out).hexdigest()[:8])
