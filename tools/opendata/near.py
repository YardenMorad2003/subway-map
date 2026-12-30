#!/usr/bin/env python3
"""Puts the pools behind the houses into site/data/l/, the ground that lawns.js draws near the camera, where the photo no longer shows.

usage: python3 tools/opendata/near.py WORK site/data      (after check.py and photo.py pools, and after tools/lawns/pack.py; safe to run again: a pool that lies there already is replaced by the one of the list)"""
import collections, json, os, sys

import numpy as np, shapely

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'lawns')]
from boards import Text, coarse, with_  # noqa: E402
from ground import pools  # noqa: E402

CELL, KIND = 2000, 15


def main(work, site):
    new = collections.defaultdict(list); lost = 0
    for _, _, g in pools(work): x, y = g.centroid.coords[0]; new[int(x // CELL), int(y // CELL)].append(g)
    for f in sorted(os.listdir(f'{site}/l')):
        v = json.load(open(f'{site}/l/{f}'))
        for k in v:
            i, j = map(int, k.split('_')); mine = new.pop((i, j), None)
            if not mine: continue
            o = np.array([i, j]) * CELL; t = Text(v[k]); tree = shapely.STRtree(mine); keep = []
            for _ in range(t.n()):
                kind = t.n(); r = [t.line(t.n(), coarse(kind)) for _ in range(t.n())]
                if kind == KIND and not len(tree.query(shapely.make_valid(shapely.Polygon(r[0] + o)), 'intersects')): keep.append(r)
            v[k] = with_(v[k], keep + [[shapely.get_coordinates(g.exterior)[:-1] - o] for g in mine], KIND)
        open(f'{site}/l/{f}', 'w').write(json.dumps(v, separators=(',', ':')))
    print(sum(map(len, new.values())), 'pools in squares without lawns:', sorted(new))


if __name__ == '__main__': main(*sys.argv[1:3])
