"""Some houses stand twice on the map, at the same spot and with the same height, because the city's list has them twice: their roofs and walls flicker. The one that lies inside the other loses its walls and sinks half a metre; what stands on its roof stays.

usage: python3 tools/shapes/doubles.py site/data      after missing.py; needs numpy and shapely; safe to run again
"""
import glob
import json
import sys

import numpy as np
import shapely

from missing import CELL, Square

if __name__ == '__main__':
    n = 0
    for f in glob.glob(f'{sys.argv[1]}/d/*.json'):
        d = json.load(open(f)); changed = False
        for k, v in d.items():
            q = Square(v); S, of = q.shapes(np.zeros(2)); ring = np.flatnonzero(q.n > 2); top = q.top[ring] / 10; area = shapely.area(S); B = len(q.roofs); walls = np.bincount(np.repeat(np.repeat(np.arange(B), q.roofs), q.n), q.edge != 1, B) > 0   # those without have sunk already
            a, b = shapely.STRtree(S).query(S, 'intersects'); w = (of[a] != of[b]) & walls[of[a]] & walls[of[b]] & (np.abs(top[a] - top[b]) < .4) & (area[b] > 1); a, b = a[w], b[w]
            if not len(a): continue
            pair, at = np.unique(a * B + of[b], return_inverse=True); share = np.bincount(at, shapely.area(shapely.intersection(S[a], S[b]))) / np.maximum(area[pair // B], .1); inside = pair[share > .95]; mine, theirs = of[inside // B], inside % B; both, many = np.unique(mine * B + theirs, return_counts=True); whole = both[many == np.bincount(of, minlength=B)[both // B]]
            size = np.bincount(of, area, B); sink = {int(p // B) for p in whole if (size[p // B], p // B) < (size[p % B], p % B)}   # of two that are the same the second stays
            if not sink: continue
            r = ring[np.isin(of, list(sink))]; c = np.isin(np.repeat(np.arange(len(q.n)), q.n), r); low = q.edge == 2; q.foot = q.foot[~c[low]]; q.edge[c] = 1; q.top[r] -= 5; d[k] = q.text(); changed = True; n += len(sink)
        if changed: json.dump(d, open(f, 'w'), separators=(',', ':'))
    print(n, 'houses stood twice')
