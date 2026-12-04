#!/usr/bin/env python3
# kitwords.py <chain.sh> <converter.py> [...]: every switch word a kit's converters make the unit read (a call with the
# word as its only string argument, std::getenv("W") or a helper such as ex448f_word("W")) must be in the chain's
# EXTRA_GAINED, or boxf4448.sh's word check stops B1 ("normal gained W, which is not bake 2's"; kitS9, 12-04).
# Exit 1 and the missing words when any is absent. Run on the laptop before a kit is committed.
import re, sys

chain, convs = sys.argv[1], sys.argv[2:]
if not convs:
    print(__doc__ or 'usage: kitwords.py <chain.sh> <converter.py> [...]')
    sys.exit(2)
s = open(chain, encoding='utf-8').read()
g = re.findall(r'EXTRA_GAINED="([^"]*)"', s)
if not g:
    print('kitwords: no EXTRA_GAINED in ' + chain)
    sys.exit(1)
gained = set(' '.join(g).split())
rx = re.compile(r'\w\(\\?"((?:KYTY_)?BC5_[0-9A-Z_]+)\\?"\)')
missing = []
for c in convs:
    words = sorted(set(rx.findall(open(c, encoding='utf-8').read())))
    for w in words:
        if w not in gained:
            missing.append((c, w))
    print('kitwords: %s reads %d word(s): %s' % (c, len(words), ' '.join(words) or '-'))
for c, w in missing:
    print('kitwords: MISSING %s (from %s) in EXTRA_GAINED of %s' % (w, c, chain))
print('kitwords: %d missing' % len(missing))
sys.exit(1 if missing else 0)
