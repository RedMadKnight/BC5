#!/usr/bin/env python3
# BC5 exp 0439 (tag fw439): the opening film's noise in a run's shots, the measure of vz439i's table: in the game window
# of the 1920x1080 desktop shot (x 320..1600, y 172..891), the mean |luma step| between neighbouring rows and between
# neighbouring columns, per shot. The film noise read 34-43 / 13-16, a clean film 0.3-1.1 / 0.3-1.1.
#   fw439film.py <shot dir> [t_from t_to]   (shots t<seconds>s.png, read from t_from to t_to seconds)
import os
import sys
import numpy as np
from PIL import Image

d = sys.argv[1]
import re
fs = sorted((int(m.group(1)), f) for f in os.listdir(d) for m in [re.match(r't(\d+)s\.png$', f)] if m)
lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0
hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
rows = []
for sec, f in fs:
    if not lo <= sec <= hi:
        continue
    im = np.asarray(Image.open(os.path.join(d, f)).convert('RGB')).astype(np.float32)
    g = im[172:892, 320:1600]
    y = 0.299 * g[..., 0] + 0.587 * g[..., 1] + 0.114 * g[..., 2]
    r = float(np.abs(np.diff(y, axis=0)).mean())
    c = float(np.abs(np.diff(y, axis=1)).mean())
    rows.append((f, float(y.mean()), r, c))
for f, m, r, c in rows:
    print('%-40s luma %6.1f  row step %6.2f  column step %6.2f' % (f, m, r, c))
if rows:
    print('max row step %.2f, max column step %.2f over %d shots' % (max(x[2] for x in rows), max(x[3] for x in rows), len(rows)))
