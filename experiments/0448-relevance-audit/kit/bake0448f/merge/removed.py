import re, sys
base, shared, merged = (open(p, encoding='utf-8', errors='replace').read() for p in sys.argv[1:4])
rx = re.compile(r'^(?:static |inline |extern "C" |\[\[maybe_unused\]\] )+(?:thread_local |const |constexpr )*[\w:<>,\*& ]+?\b([A-Za-z_]\w*)\s*[\(\[{=;]', re.M)
rxd = re.compile(r'^#define\s+(\w+)', re.M)
def names(t):
    return set(rx.findall(t)) | set(rxd.findall(t))
gone = sorted(names(base) - names(shared))
for n in gone:
    if len(n) < 4:
        continue
    refs = len(re.findall(r'\b%s\b' % re.escape(n), merged))
    defs = len(re.findall(r'\b%s\b' % re.escape(n), shared))
    if refs:
        print('%-40s referenced in the merge %d times (in shared %d)' % (n, refs, defs))
