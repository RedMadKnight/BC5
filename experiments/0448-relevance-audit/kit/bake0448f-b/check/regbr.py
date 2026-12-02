import sys
# regbr.py <file> <start text> <end text>: the brace balance of the region (strings and comments roughly skipped)
p, a, b = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(p, encoding='utf-8', errors='replace').read()
i = s.index(a)
j = s.index(b, i) + len(b)
r = s[i:j]
bal = 0
k = 0
while k < len(r):
    if r.startswith('//', k):
        k = r.find('\n', k)
        if k < 0: break
        continue
    c = r[k]
    if c == '"':
        e = k + 1
        while e < len(r) and r[e] != '"':
            e += 2 if r[e] == chr(92) else 1
        k = e + 1
        continue
    if c == "'" and k > 0 and r[k - 1].isalnum():
        k += 1
        continue
    if c == "'":
        e = k + 1
        while e < len(r) and r[e] != "'":
            e += 2 if r[e] == chr(92) else 1
        k = e + 1
        continue
    if c == '{': bal += 1
    if c == '}': bal -= 1
    k += 1
print('region lines', r.count('\n'), 'brace balance', bal, '#if', r.count('\n#if'), '#endif', r.count('\n#endif'))
