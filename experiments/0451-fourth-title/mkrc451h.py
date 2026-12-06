# BC5 exp 0451 (tag rc451): the submit's opt.mapped owns its mapping snapshot (host bc5LleAgc.cpp).
# usage: python -I mkrc451h.py <src/libs/bc5LleAgc.cpp> <out>
# The backend's REWIND continuation (mkrc451b.py) filters a tail after the submit has returned, with the piece's own
# filter options; their `mapped` captured maps_p (a local shared_ptr) by reference. Captured by value it keeps the
# same snapshot alive: the same answers, for as long as a continuation holds it. No switch: the predicate is unchanged.
import sys

src, out = sys.argv[1], sys.argv[2]
t = open(src, "rb").read().decode("utf-8")
old = "\topt.mapped = [&maps_p, fl_area](uint64_t a, uint64_t bytes) {"
assert t.count(old) == 1, "opt.mapped lambda not found once"
t = t.replace(old, "\topt.mapped = [maps_p, fl_area](uint64_t a, uint64_t bytes) { // exp 0451 (tag rc451): the snapshot by value")
open(out, "wb").write(t.encode("utf-8"))
print("rc451h: opt.mapped holds its mapping snapshot")
