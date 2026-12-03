#!/usr/bin/env python3
# BC5 exp 0447: the emulator's per-second load counters (KYTY_BC5_LOAD_STAT, exp 0415) in buckets of N seconds:
# for each named counter the calls, the seconds spent and the items (bytes for the read counters) in the bucket.
# usage: ls0447.py <loadstat file> <bucket s> <counter> [<counter> ...]
import sys


def rows(path):
    out = []
    for line in open(path, errors='replace'):
        p = line.split()
        if not p or p[0] != 's':
            continue
        r = {}
        for x in p[1:]:
            k, _, v = x.partition('=')
            try:
                r[k] = [int(q) for q in v.split(',')] if ',' in v else int(v)
            except ValueError:
                pass
        if 'mono_ns' in r:
            out.append(r)
    return out


def main():
    r = rows(sys.argv[1])
    n = int(sys.argv[2])
    names = sys.argv[3:]
    t0 = r[0]['mono_ns']
    print('t s | flips | ' + ' | '.join('%s calls, s, MiB' % c for c in names))
    for i in range(0, len(r) - n, n):
        a, b = r[i], r[i + n]
        s = '%3d-%3d | %4d' % ((a['mono_ns'] - t0) / 1e9, (b['mono_ns'] - t0) / 1e9, b['flip'][0] - a['flip'][0])
        for c in names:
            if c in b and isinstance(b[c], list):
                s += ' | %6d %6.2f %7.0f' % (b[c][0] - a[c][0], (b[c][1] - a[c][1]) / 1e9, (b[c][3] - a[c][3]) / 2**20)
            else:
                s += ' | -'
        print(s)


if __name__ == '__main__':
    main()
