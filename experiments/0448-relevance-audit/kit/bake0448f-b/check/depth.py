import re, sys
# depth.py <preprocessed file>: brace depth per line (strings, chars and comments skipped); reports
# - a line starting at column 0 with extern "C" / static / struct inside a function body (depth beyond the namespaces),
# - the depth at the end (must be 0).
p = sys.argv[1]
src = open(p, encoding='utf-8', errors='replace').read()
depth = 0
ns_depths = []  # depths at which a namespace block opened
line = 1
i = 0
n = len(src)
bol = True
issues = 0
ns_rx = re.compile(r'namespace\s+[\w:]*\s*\{')
while i < n:
    c = src[i]
    if bol:
        rest = src[i:i + 200]
        if re.match(r'(extern "C" |static |struct |namespace )', rest):
            inner = depth - len(ns_depths)
            if inner > 0 and not rest.startswith('namespace'):
                issues += 1
                if issues <= 20:
                    print('line %d: a definition at column 0 inside a body (depth %d, namespaces %d): %s' % (line, depth, len(ns_depths), rest.split('\n')[0][:100]))
        if ns_rx.match(rest):
            ns_depths.append(depth)
        bol = False
    if c == '\n':
        line += 1; bol = True; i += 1; continue
    if src.startswith('//', i):
        j = src.find('\n', i); i = n if j < 0 else j; continue
    if src.startswith('/*', i):
        j = src.find('*/', i + 2)
        if j < 0: break
        line += src.count('\n', i, j); i = j + 2; continue
    if src.startswith('R"', i) and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == '_')):
        m = re.match(r'R"([^(\s]{0,16})\(', src[i:i + 40])
        if m:
            end = ')' + m.group(1) + '"'
            j = src.find(end, i)
            if j < 0: break
            line += src.count('\n', i, j); i = j + len(end); continue
    if c == "'" and i > 0 and src[i - 1].isalnum():  # a digit separator (8'000'000)
        i += 1; continue
    if c == '"' or c == "'":
        j = i + 1
        while j < n and src[j] != c and src[j] != '\n':
            j += 2 if src[j] == '\\' else 1
        i = j + 1; continue
    if c == '{':
        depth += 1
    elif c == '}':
        depth -= 1
        if ns_depths and depth == ns_depths[-1]:
            ns_depths.pop()
    i += 1
print('end depth %d, issues %d' % (depth, issues))
