#!/usr/bin/env python3
"""What the city's photo and its street map show on the ground below the great hanging bridges is their own deck, 30 to 60 metres too low. Writes below.json: those strips, where parks lie below, without the streets that cross.

usage: python3 tools/bridges/below.py site/data      (then clear.py, which takes the flat road out of the streets, and tools/photo/pools.mjs, which paints grass over the deck in the photo)

The strips come from bridges.json (the city's outlines). That there is grass is made up, close to what stands beside them.
"""
import json, math, os, sys

import numpy as np
import shapely

import clear

SPANS = {'Verrazzano': [0], 'Robert F. Kennedy': [0, 1], 'Whitestone': [0, 1], 'George Washington': [1]}   # 0: before the water, 1: after it
WIDE = 3.5   # metres more than half the deck: the photo leans a little

if __name__ == '__main__':
    site = sys.argv[1]; out = []
    for b in json.load(open(f'{site}/bridges.json'))['great']:
        for end in SPANS.get(b['name'], []):
            a, c = (b['s'][0], b['wet'][0] - 2) if not end else (b['wet'][1] + 2, b['s'][1]); w = max(abs(d[k]) for d in b['decks'] for k in (0, 1)) + WIDE; (x, y), (u, v) = b['at'], b['way']; at = lambda s, o: (x + u * s - v * o, y + v * s + u * o)
            strip = shapely.Polygon([at(a, -w), at(c, -w), at(c, w), at(a, w)]); roads = []
            for i in range(math.floor(strip.bounds[0] / 2000), math.floor(strip.bounds[2] / 2000) + 1):
                for j in range(math.floor(strip.bounds[1] / 2000), math.floor(strip.bounds[3] / 2000) + 1):
                    f = f'{site}/g/{i // 3}_{j // 3}.json'; packed = json.load(open(f)).get(f'{i}_{j}') if os.path.exists(f) else None
                    if packed: roads += [g for g in clear.surfaces(clear.unpack(packed), (i, j)) if g.intersects(strip)]
            roads = shapely.union_all(roads); sides = []
            for o in (-w - .5, w + .5):   # where a street comes in on both sides, it runs through below
                cut = shapely.intersection(roads, shapely.LineString([at(a + 6, o), at(c - 6, o)])); sides.append([[(p[0] - x) * u + (p[1] - y) * v for p in shapely.get_coordinates(g)[[0, -1]]] for g in shapely.get_parts(cut) if g.geom_type == 'LineString' and 2.5 < g.length < 60])
            through = [shapely.Polygon([at(l[0], -w - 1), at(l[1], -w - 1), at(r[1], w + 1), at(r[0], w + 1)]) for l in sides[0] for r in sides[1] if abs(sum(l) - sum(r)) < 90]
            for g in shapely.get_parts(shapely.difference(strip, shapely.union_all(through) if through else shapely.Polygon())):
                if g.geom_type == 'Polygon' and g.area > 60: out.append(np.round(shapely.get_coordinates(g.exterior)[:-1]).astype(int).ravel().tolist())
            print(b['name'], end, round(strip.area), 'm2,', len(through), 'streets below')
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'below.json'), 'w'), separators=(',', ':')); print(len(out), 'strips')
