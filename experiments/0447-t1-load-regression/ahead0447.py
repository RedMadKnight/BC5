#!/usr/bin/env python3
# BC5 exp 0447: could ANY look-ahead at the image level have served a title's cold reads? A simulation over a
# bc5-mount read trace ("<ms> <offset> <length>" per image read, in the order the title caused them).
# Policy simulated: every read that is not already fetched fetches itself and the next W bytes of the image behind
# it (in the image's own order); a later read that lies wholly inside what was fetched is a "hit": it would have
# cost no round trip to the source.
# Printed per W: the share of reads and of bytes that are hits, how many source requests remain, and how many bytes
# the policy fetches in all against the bytes the title asked for (the waste).
# usage: ahead0447.py <trace> [<from ms> <to ms>]       (reads .zst through zstd -dc when the name ends in .zst)
import bisect
import subprocess
import sys


def load(path, lo, hi):
    if path.endswith('.zst'):
        data = subprocess.run(['zstd', '-dcq', path], capture_output=True, check=True).stdout.decode()
    else:
        data = open(path).read()
    out = []
    for line in data.splitlines():
        p = line.split()
        if len(p) == 3:
            ms, off, ln = int(p[0]), int(p[1]), int(p[2])
            if lo <= ms < hi and ln > 0:
                out.append((off, ln))
    return out


def simulate(reads, window):
    starts, ends = [], []  # disjoint fetched intervals, sorted
    hits = hit_bytes = requests = fetched = 0
    for off, ln in reads:
        end = off + ln
        i = bisect.bisect_right(starts, off) - 1
        if i >= 0 and ends[i] >= end:
            hits += 1
            hit_bytes += ln
            continue
        requests += 1
        a, b = off, end + window
        # merge [a, b) into the intervals, counting only the new bytes
        j = bisect.bisect_left(ends, a)
        k = j
        new = b - a
        while k < len(starts) and starts[k] <= b:
            lo2, hi2 = max(starts[k], a), min(ends[k], b)
            if hi2 > lo2:
                new -= hi2 - lo2
            a, b = min(a, starts[k]), max(b, ends[k])
            k += 1
        fetched += max(new, 0)
        starts[j:k] = [a]
        ends[j:k] = [b]
    return hits, hit_bytes, requests, fetched


def main():
    path = sys.argv[1]
    lo, hi = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, 1 << 62)
    reads = load(path, lo, hi)
    n = len(reads)
    asked = sum(l for _, l in reads)
    uniq = simulate(reads, 0)
    print('%d reads, %.0f MiB asked; with no look-ahead %d are repeats of earlier reads (%.0f MiB)' % (
        n, asked / 2**20, uniq[0], uniq[1] / 2**20))
    for w_mib in (0.25, 1, 2, 4, 16, 64, 256):
        h, hb, rq, f = simulate(reads, int(w_mib * 2**20))
        print('window %6.2f MiB: hits %5.1f %% of reads, %5.1f %% of bytes; source requests %6d (%.0f %% of the reads); '
              'fetched %7.0f MiB = %.2f x the bytes asked' % (
                  w_mib, 100 * h / n, 100 * hb / asked, rq, 100 * rq / n, f / 2**20, f / asked))


if __name__ == '__main__':
    main()
