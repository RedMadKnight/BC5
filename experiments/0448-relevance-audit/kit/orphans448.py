# names a patch stopped declaring but still uses: for review
# usage: orphans.py <before> <after>
import difflib
import re
import sys

a = open(sys.argv[1], encoding='utf-8', errors='replace').read().split('\n')
b = open(sys.argv[2], encoding='utf-8', errors='replace').read().split('\n')
decl = re.compile(r'^\s*(?:static\s+|const\s+|thread_local\s+)*(?:bool|int|char|double|float|auto|size_t|ssize_t|u?int\d+_t|std::[\w:<>, ]+|[A-Z]\w*)[&*\s]+(\w+)(?:\s*\[[^\]]*\])?\s*(?:=|;|\{|,)')
decl_multi = re.compile(r',\s*(\w+)\s*=')
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
found = 0
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag not in ('delete', 'replace'):
        continue
    removed = a[i1:i2]
    added = '\n'.join(b[j1:j2])
    names = set()
    for l in removed:
        code = l.split('//')[0]
        m = decl.match(code)
        if m:
            names.add(m.group(1))
            names.update(decl_multi.findall(code))
    for nm in sorted(names):
        if re.search(r'\b%s\b\s*(=|;|\[|\{|,)' % re.escape(nm), added.split('//')[0]) and re.search(r'(bool|int|char|double|auto|size_t|_t|\w>)[&*\s]+%s\b' % re.escape(nm), added):
            continue  # declared again by the patch
        # still used after the removal point, before the enclosing function ends (a line starting with '}' at column 0)
        end = j2
        while end < len(b) and not b[end].startswith('}'):
            end += 1
        uses = [(k + 1, b[k].strip()[:110]) for k in range(j2, end) if re.search(r'(?<![.\w>])%s\b' % re.escape(nm), b[k].split('//')[0])]
        if uses:
            found += 1
            print('ORPHAN %s: declared on a removed line near %d, still used %d times, first at %d: %s' % (nm, i1 + 1, len(uses), uses[0][0], uses[0][1]))
print('orphans: %d' % found)
