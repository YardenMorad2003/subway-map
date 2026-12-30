#!/usr/bin/env python3
"""Gives the Mall in Central Park its elms and Bryant Park its planes: python3 tools/grounds/mall_trees.py site/data

Takes away the trees that stand on the Mall's walk and beside it (the city lists no single trees inside the park, so ours are spread as in a wood there) and plants four rows of large elms, two on each side of the walk, as in reality.
That there are four rows is real; where each elm stands is made up (one every 9.5 m, the rows offset against each other). Run it after a new set of trees and before tools/trees/ashore.py; safe to run again. Needs numpy and shapely.
"""
import json, os, sys
import numpy as np, shapely, shapely.affinity

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from tight import felled, other, trees
from central import MALL

CELL, ELM, PLANE = 2000, 4, 1   # VASE and PLANE in site/js/tree-shapes.js
BRYANT = (np.array([-2838., 2640.]), -29., np.array([92., 62.]))   # the park behind the library: middle, turn of its long side in degrees, half length and half width (by the map)
if __name__ == '__main__':
    site = sys.argv[1]; line = shapely.LineString(MALL); walk = shapely.LineString([line.interpolate(s).coords[0] for s in np.arange(60, line.length - 4, 4)]); G = np.random.default_rng(3); new = []
    for off, shift in ((9., 0.), (-9., 0.), (13.6, 4.75), (-13.6, 4.75)):
        for s in np.arange(64 + shift, line.length - 10, 9.5): p = np.array(line.interpolate(s).coords[0]); d = np.array(line.interpolate(s + 1).coords[0]) - p; d /= np.hypot(*d); new.append((*(p + np.array([-d[1], d[0]]) * off + G.uniform(-.4, .4, 2)), ELM << 4 | int(G.integers(12, 16))))
    new = np.array(new); done = 0
    for name in sorted(os.listdir(f'{site}/t')):
        all_ = json.load(open(f'{site}/t/{name}')); changed = False
        for k in all_:
            i, j = map(int, k.split('_')); box = shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL)
            if not box.intersects(walk.buffer(20)): continue
            a, b, kind = felled(all_[k]); X, Y = i * CELL + a * CELL / 4096, j * CELL + b * CELL / 4096; stay = shapely.distance(walk, shapely.points(np.c_[X, Y])) > 15.6; mine = new[(new[:, 0] >= i * CELL) & (new[:, 0] < (i + 1) * CELL) & (new[:, 1] >= j * CELL) & (new[:, 1] < (j + 1) * CELL)]
            x = np.r_[a[stay], np.round((mine[:, 0] - i * CELL) * 4096 / CELL).astype(np.int64)]; y = np.r_[b[stay], np.round((mine[:, 1] - j * CELL) * 4096 / CELL).astype(np.int64)]; all_[k] = trees(x, y, np.r_[kind[stay], mine[:, 2].astype(np.int64)]); changed = True; done += len(mine); print(k, int((~stay).sum()), 'trees taken away,', len(mine), 'elms planted')
        if changed: json.dump(all_, open(f'{site}/t/{name}', 'w'), separators=(',', ':'))
    assert done == len(new), 'some elms found no square'
    # Bryant Park: every tree there is a London plane (real); the tree list had firs and oaks among them, because trees inside parks have their kind by guess
    park = shapely.affinity.rotate(shapely.box(*(BRYANT[0] - BRYANT[2]), *(BRYANT[0] + BRYANT[2])), BRYANT[1], origin=tuple(BRYANT[0])); turned = 0
    for name in sorted(os.listdir(f'{site}/t')):
        all_ = json.load(open(f'{site}/t/{name}')); changed = False
        for k in all_:
            i, j = map(int, k.split('_'))
            if not shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL).intersects(park): continue
            a, b, kind = felled(all_[k]); inside = shapely.contains_xy(park, i * CELL + a * CELL / 4096, j * CELL + b * CELL / 4096) & ((kind >> 4 & 15) != PLANE)
            if inside.any(): kind = np.where(inside, np.where(kind >> 8, other(kind, PLANE), PLANE << 4 | np.maximum(kind & 15, 9)), kind); all_[k] = trees(a, b, kind); changed = True; turned += int(inside.sum())
        if changed: json.dump(all_, open(f'{site}/t/{name}', 'w'), separators=(',', ':'))
    print(turned, 'trees in Bryant Park are planes now')
