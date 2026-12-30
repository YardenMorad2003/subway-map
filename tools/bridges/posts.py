#!/usr/bin/env python3
"""Puts posts under raised roads of site/data/bridges.json and raised.json that hang in the air: pack.py gave the ramps none, and some highways lost theirs over streets.

usage: python3 tools/bridges/posts.py site/data      (after pack.py, under.py, beyond.mjs, widen.py and rails.py; safe to run again)

Along every lane line more than 4.6 m up, a row of posts is added each 26 m where no other row of about that height stands within 30 m. None under a road on a bank (4 in its flags). Posts keep off the lanes of roads below and off the middle of the streets in streets.json.
Where a row finds no room it moves up to 9 m along the road, and is left out if that does not help. Nothing measured: that posts stand there is a guess, the heights are those of the deck."""
import base64
import json
import math
import os
import sys
import zlib

import numpy as np
import shapely

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clear import decks  # noqa: E402
from dips import read, write  # noqa: E402

site = sys.argv[1]; files = {f: json.load(open(f'{site}/{f}.json')) for f in ('bridges', 'raised')}; T = {f: {k: read(zlib.decompress(base64.b64decode(v), -15)) for k, v in d['tiles'].items()} for f, d in files.items()}
great, lanes, rows = [], [], []
for f, tiles in T.items():
    n = sum(len(t[0]) for t in tiles.values()); every = decks(site, f + '.json')[0].geometries; great += list(every[:len(every) - n])
    for k, (_, L, C) in tiles.items():
        i, j = map(int, k.split('_')); lanes += [(np.array(l, float)[:, :3] / 10 + (i * 1000, j * 1000, 0), h[1] / 10, f, k) for h, l in L if len(l) > 1 and not h[3] & 4]; rows += [(h[0] / 10 + i * 1000, h[1] / 10 + j * 1000, h[3] / 10) for h, _ in C]
for _, wide, *v in json.load(open(f'{site}/junctions.json'))['ways']: lanes.append((np.cumsum(np.array(v).reshape(-1, 3), 0) / 10, wide / 10, None, None))
big = shapely.STRtree(great); lines = [shapely.LineString(p[:, :2]) for p, *_ in lanes]; tree = shapely.STRtree(lines)
rings = lambda v: [np.cumsum(np.array(r, float).reshape(-1, 2), 0) / 10 for r in v]
streets, half = [], []
for v in json.load(open(f'{site}/streets.json')).values():
    for kind, _, *p in v: streets.append(shapely.LineString(np.cumsum(np.array(p, float).reshape(-1, 2), 0) / 10) if len(p) > 3 else shapely.Point()); half.append(7. if kind == 0 else 5.2)
road = shapely.STRtree(streets); land = json.load(open(f'{site}/base.json'))['land']; land = shapely.STRtree(shapely.make_valid(np.array([shapely.Polygon(r[0], [h for h in r[1:] if len(h) > 2]) for r in map(rings, land) if len(r[0]) > 2], object)))
grid = {}
for r in rows: grid.setdefault((int(r[0] // 50), int(r[1] // 50)), []).append(r)
near = lambda x, y, h, gap: any(math.hypot(x - a, y - b) < gap and abs(h - c) < 3.4 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b, c in grid.get((int(x // 50) + i, int(y // 50) + j), ()))
height = lambda k, d: float(np.interp(d, np.r_[0, np.cumsum(np.hypot(*np.diff(lanes[k][0][:, :2], axis=0).T))], lanes[k][0][:, 2]))


def itself(k, d, t):
    """Is this street the raised road in the street plan? Then it runs along with it."""
    return all(abs(np.dot(np.subtract(streets[k].interpolate(d + e + 2).coords[0], streets[k].interpolate(d + e - 2).coords[0]) / 4, t)) > .9 for e in (-12, 0, 12) if 2 < d + e < streets[k].length - 2)


def free(x, y, h, own, t):
    p = shapely.Point(x, y)
    if any(streets[k].distance(p) < half[k] and not itself(k, streets[k].project(p), t) for k in road.query(p, 'dwithin', distance=7.)): return False
    return not any(k != own and lines[k].distance(p) < lanes[k][1] / 2 + 1.2 and height(k, lines[k].project(p)) < h - 2.5 for k in tree.query(p, 'dwithin', distance=12.))


new = none = 0; where = []; touched = set()
for own, (p, wide, f, k) in enumerate(lanes):
    if f is None: continue
    l = lines[own]; many = 1 if wide < 6.2 else 2; x0, y0 = (int(v) * 1000 for v in k.split('_'))
    for s in np.arange(min(13., l.length / 2), l.length, 13.):
        x, y = l.interpolate(s).coords[0]; h = height(own, s); wet = not len(land.query(shapely.Point(x, y), 'intersects'))
        if h < 4.6 or near(x, y, h, 44 if wet else 25.9) or len(big.query(shapely.Point(x, y), 'dwithin', distance=8)): continue
        for shift in (0, 3, -3, 6, -6, 9, -9):
            d = s + shift
            if not 0 <= d <= l.length: continue
            a, b = (np.array(l.interpolate(min(max(d + e, 0), l.length)).coords[0]) for e in (-3, 3)); t = (b - a) / (np.hypot(*(b - a)) or 1); o = np.array([-t[1], t[0]]); c = np.array(l.interpolate(d).coords[0]); r = wide / 2 + .6
            for spots in ([[0.], [1.2], [-1.2]] if many == 1 else [[-r + 1.6, r - 1.6], [-r + 3, r - 1.6], [-r + 1.6, r - 3], [0.]]):
                if wet or all(free(*(c + o * q), h, own, t) for q in spots): break
            else: continue
            break
        else: none += 1; where.append((round(h), round(x), round(y))); continue
        h = height(own, d); T[f][k][2].append([[round((c[0] - x0) * 10), round((c[1] - y0) * 10), round(math.atan2(o[1], o[0]) / math.pi * 128), round(h * 10), round(r * 10), int(wet)], [round(q * 10) for q in spots]])
        grid.setdefault((int(c[0] // 50), int(c[1] // 50)), []).append((c[0], c[1], h)); new += 1; touched.add((f, k))
for f, k in touched: raw = write(*T[f][k]); c = zlib.compressobj(9, zlib.DEFLATED, -15); files[f]['tiles'][k] = base64.b64encode(c.compress(raw) + c.flush()).decode()
for f, d in files.items(): json.dump(d, open(f'{site}/{f}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(new, 'rows of posts added in', len(touched), 'squares; no room for', none, 'such as', sorted(where)[:-6:-1])
