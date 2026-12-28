#!/usr/bin/env python3
"""Joins raised roads that break off under a great bridge: the city's map, drawn from the air, does not show what the bridge hides.

usage: python3 tools/bridges/under.py site/data      (run it after pack.py and before tones.py; gaps closed already are left alone)

Two open ends that face each other below one of the great bridges, about as wide and as high as each other, get a straight deck between them. Without lanes or posts of its own.
"""
import json
import math
import sys

import numpy as np
import shapely

from clear import decks, numbers, pack, packed, unpack

site = sys.argv[1]; file = json.load(open(f'{site}/bridges.json')); shapes = decks(site)[0].geometries; many = sum(len(g['high']) - 1 for g in file['great']); great, roads = shapely.union_all(shapes[:many]), shapes[many:]; tree = shapely.STRtree(shapes); ends = []; m = many
for t, d in file['tiles'].items():
    i, j = map(int, t.split('_')); v = numbers(bytes(unpack(d)))[0]; at = 1
    for _ in range(v[0]):
        at += 2
        for ring in range(v[at - 1]):
            n = v[at]; q = np.array(v[at + 1:at + 1 + 4 * n]).reshape(-1, 4); at += 1 + 4 * n; p = np.cumsum(q[:, :3], 0) / 10 + (i * 1000, j * 1000, 0); area = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); side = 1 if (area > 0) == (ring == 0) else -1
            for a in range(n):
                b, c = p[a], p[(a + 1) % n]; l = math.hypot(*(c - b)[:2])
                if q[a, 3] or l < 4.5 or min(b[2], c[2]) < 4: continue
                out = np.array([c[1] - b[1], b[0] - c[0]]) / l * side; mid = (b + c)[:2] / 2
                if great.distance(shapely.Point(mid)) > 40 or any(k >= many and k != m for k in tree.query(shapely.Point(mid + out * 3), predicate='intersects')): continue
                ends.append((mid, out, l, (b[2] + c[2]) / 2, b, c))
        m += 1
best = {}
for i, a in enumerate(ends):
    for j, b in enumerate(ends):
        d = b[0] - a[0]; far = math.hypot(*d)
        if i != j and 5 < far < 90 and d @ a[1] / far > .8 and -(d @ b[1]) / far > .8 and abs(a[3] - b[3]) < 3 and .5 < a[2] / b[2] < 2 and great.intersects(shapely.LineString([a[0], b[0]])) and far < best.get(i, (1e9,))[0]: best[i] = (far, j)
for i, (far, j) in best.items():
    if j < i or best.get(j, (0, -1))[1] != i: continue
    a, b = ends[i], ends[j]; ring = [a[4], a[5], b[4], b[5]]; ring = ring if shapely.LineString([a[4][:2], b[5][:2]]).disjoint(shapely.LineString([a[5][:2], b[4][:2]])) else [a[4], a[5], b[5], b[4]]; ring = np.array(ring); flags = [0, 1, 0, 1]
    if np.sum(ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1]) < 0: ring = ring[::-1]; flags = [0, 1, 0, 1]
    x, y = (ring[:, :2].mean(0) // 1000).astype(int).tolist(); t = f'{x}_{y}'; v, end = numbers(bytes(unpack(file['tiles'][t]))) if t in file['tiles'] else ([0, 0, 0], [1, 2, 3]); text = bytes(unpack(file['tiles'][t])) if t in file['tiles'] else packed([0, 0, 0]); at = 1
    for _ in range(v[0]):
        at += 2
        for _ in range(v[at - 1]): at += 1 + 4 * v[at]
    q = np.round((ring - (x * 1000, y * 1000, 0)) * 10).astype(int); step = np.diff(q, axis=0, prepend=0); new = packed([0, 1, 4, *(w for s, f in zip(step.tolist(), flags) for w in (*s, f))])
    file['tiles'][t] = pack(packed([v[0] + 1]) + text[end[0]:end[at - 1]] + new + text[end[at - 1]:]); print('joined', a[0].round().tolist(), 'to', b[0].round().tolist(), round(far), 'm, height', round(a[3], 1), round(b[3], 1))
json.dump(file, open(f'{site}/bridges.json', 'w'), separators=(',', ':'))
