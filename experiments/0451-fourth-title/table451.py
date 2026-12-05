# BC5 exp 0451: the README's import list from classify451.py's table, with the NIDs this experiment ported from
# AnyPS5 (mkr451p.py) marked "ported". usage: python3 -I table451.py <classify451.py output> > markdown
# Output: per module, one row per (library, class) with its NIDs; then the counts by class (rows and distinct NIDs).
import collections
import sys

PORTED = set("""1xSZodB2geA 5XLSih32qHA 6ncge5+l5Qs 6xVpy0Fdq+I 9wO9XrMsNhc beRjXBn-z+o cfwBSQyr5Ys eR2bZFAAU0Q fCWdlnmB1Ks
fMP5NHUOaMk g0VTBxfJyu0 g8cM39EUZ6o HoLVWNanBBc IQtb-TaIjSM +KDWny9Y-6k kJlYH5uMAWI wVwPU50pS1c OMDRKKAZ8I4
zE-wXIZjLoM""".split())
ORDER = ["bc5", "fakelib", "title", "ported", "bc5-stub", "missing"]

rows = [l.split() for l in open(sys.argv[1]) if not l.startswith("#")]
by_mod = collections.OrderedDict()
count, nids = collections.Counter(), collections.defaultdict(set)
for mod, lib, nid, typ, kind, _ in rows:
    k = "ported" if nid in PORTED and kind in ("missing", "bc5-stub") else kind
    by_mod.setdefault(mod, collections.defaultdict(list))[(lib, k)].append(nid)
    count[k] += 1
    nids[k].add(nid)
for mod, groups in by_mod.items():
    n = sum(len(v) for v in groups.values())
    print("\n#### %s (%d imports)\n\n| library | class | NIDs |\n|---|---|---|" % (mod, n))
    for (lib, k) in sorted(groups, key=lambda g: (ORDER.index(g[1]), g[0])):
        print("| %s | %s | %s |" % (lib, k, " ".join("`%s`" % x for x in sorted(groups[(lib, k)]))))
print("\n| class | imports | distinct NIDs |\n|---|---|---|")
for k in ORDER:
    print("| %s | %d | %d |" % (k, count[k], len(nids[k])))
print("| all | %d | %d |" % (sum(count.values()), len(set().union(*nids.values()))))
