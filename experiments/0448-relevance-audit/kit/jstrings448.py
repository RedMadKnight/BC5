#!/usr/bin/env python3
# BC5 exp 0448: which of the journal's format strings are in a binary. Reads only.
#   python3 -I jstrings448.py <bc5LleAgc.cpp> <binary> [<binary> ...]
# From the unit it takes the format literal of every journal("...") call, in two sets: the calls the lean build
# compiles (outside every `#ifndef BC5_LEAN` block, inside the `#else` of one) and the rest. For each literal it takes
# a probe: its longest run of plain characters (no conversion, no escape), at least 10 long; literals without such a
# run are counted as "no probe". A probe that occurs in more than one literal is used once. Then, per binary, how many
# probes of each set occur in the file's bytes.
# What the result means: a lean binary that holds none of the lean-compiled probes has no journal format string left;
# one that holds most of them still carries the strings although the calls do nothing.
import re
import sys

unit = open(sys.argv[1], 'rb').read().decode('utf-8', 'replace').split('\n')
lean_on = []
stack = []  # per open #if: 'out' = not compiled in lean, 'in' = lean only, 'n' = neutral
for l in unit:
    s = l.strip()
    if s.startswith('#if'):
        if re.match(r'#\s*ifndef\s+BC5_LEAN', s) or '!defined(BC5_LEAN)' in s:
            stack.append('out')
        elif re.match(r'#\s*ifdef\s+BC5_LEAN', s) or re.match(r'#\s*if\s+defined\(BC5_LEAN\)', s):
            stack.append('in')
        else:
            stack.append('n')
    elif s.startswith('#else') and stack:
        stack[-1] = {'out': 'in', 'in': 'out'}.get(stack[-1], 'n')
    elif s.startswith('#endif') and stack:
        stack.pop()
    lean_on.append('out' not in stack)
call = re.compile(r'\bjournal\(\s*"((?:[^"\\]|\\.)*)"')
sets = {True: {}, False: {}}
no_probe = {True: 0, False: 0}
calls = {True: 0, False: 0}
for l, on in zip(unit, lean_on):
    for m in call.finditer(l):
        calls[on] += 1
        runs = re.split(r'%[-+ #0-9.*]*(?:hh|h|ll|l|z|j|t)?[a-zA-Z]|\\.|"\s*PRI[a-zA-Z0-9]+\s*"|"\s*"', m.group(1))
        best = max(runs, key=len) if runs else ''
        if len(best) < 10:
            no_probe[on] += 1
            continue
        sets[on].setdefault(best, 0)
        sets[on][best] += 1
# a probe both sets hold says nothing about lean alone: keep it in the lean set only
for p in list(sets[False]):
    if p in sets[True]:
        del sets[False][p]
print('unit: journal calls with a literal: %d compiled in lean, %d normal only; probes: %d and %d; without a probe: %d and %d'
      % (calls[True], calls[False], len(sets[True]), len(sets[False]), no_probe[True], no_probe[False]))
LIST = '--list' in sys.argv[2:] # also print the lean-compiled probes each binary holds (at most 40)
for b in sys.argv[2:]:
    if b == '--list':
        continue
    data = open(b, 'rb').read()
    hit = {on: sum(1 for p in sets[on] if p.encode('utf-8', 'replace') in data) for on in (True, False)}
    print('%s: %d of %d lean-compiled probes present, %d of %d normal-only probes present' % (b, hit[True], len(sets[True]), hit[False], len(sets[False])))
    if LIST:
        for p in [p for p in sets[True] if p.encode('utf-8', 'replace') in data][:40]:
            print('    %r' % p)
