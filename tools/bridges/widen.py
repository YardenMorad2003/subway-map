#!/usr/bin/env python3
"""Gives the raised pieces of site/data/junctions.json the width and the middle of the real road, so that the old flat road doesn't show beside them.

usage: python3 tools/bridges/widen.py site/data      (after junctions.py and the streets of the city, site/data/g/; needs numpy and shapely; safe to run again: the file remembers it)

Measured: how far the pavement of the city's plan reaches to the left and right of the road's line, one number for a whole piece (what 40 % of its places stay below, since other roads join here and there).
Outside the city nothing is known and nothing changes. Two pieces side by side share the space between them, and the lanes of its cars always fit on a piece."""
import json
import math
import os
import sys

import numpy as np
import shapely

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from clear import numbers, unpack  # noqa: E402

FAR = 20; kept = {}


def paved(i, j):
    """The pavement of a square of g/, see tools/streets/pack.py."""
    if (i, j) in kept: return kept[i, j]
    file = f'{site}/g/{i // 3}_{j // 3}.json'; text = json.load(open(file)).get(f'{i}_{j}') if os.path.exists(file) else None; out = []
    if text:
        b = unpack(text); v, _ = numbers(bytes(b[8:8 + int.from_bytes(b[:4], 'little')])); at = 0
        for t in range(16):
            ox, oy = i * 2000 + t % 4 * 500, j * 2000 + t // 4 * 500; count = v[at]; at += 1
            for _ in range(count):
                kind, _, many = v[at:at + 3]; at += 3; rings = []
                for _ in range(many): c = v[at]; rings.append(np.cumsum(np.array(v[at + 1:at + 1 + 2 * c]).reshape(-1, 2), 0) / 10 + (ox, oy)); at += 1 + 2 * c
                if kind == 0 and rings and len(rings[0]) > 2: out.append(shapely.make_valid(shapely.Polygon(rings[0], [r for r in rings[1:] if len(r) > 2])))
    kept[i, j] = (shapely.STRtree(out), out) if out else None; return kept[i, j]


site = sys.argv[1]; data = json.load(open(f'{site}/junctions.json'))
if data.get('fitted'): sys.exit('junctions.json has the real widths already')
ways = [(l, w / 10, np.cumsum(np.array(v).reshape(-1, 3), 0) / 10) for l, w, *v in data['ways']]; tangents = []
for _, _, p in ways: t = np.gradient(p[:, :2], axis=0); tangents.append(t / np.maximum(np.hypot(*t.T), 1e-9)[:, None])
fit = []
for (lanes, wide, p), t in zip(ways, tangents):
    reach = [[], []]
    for (x, y, _), (u, v) in zip(p, t):
        near = paved(math.floor(x / 2000), math.floor(y / 2000))
        if not near: continue
        for side, q in enumerate((1, -1)):
            line = shapely.LineString([(x, y), (x - v * q * FAR, y + u * q * FAR)]); hit = near[0].query(line, predicate='intersects'); z = line.intersection(shapely.union_all([near[1][k] for k in hit])) if len(hit) else None
            parts = [a for a in getattr(z, 'geoms', [z]) if a.geom_type == 'LineString' and a.distance(shapely.Point(x, y)) < 1] if z is not None else []; reach[side].append(max((math.dist((x, y), c) for a in parts for c in a.coords), default=0))
    fit.append([min(max(float(np.percentile(r, 40)), lanes * 1.8 + .4), wide / 2 + 4.5) if len(r) > 4 and len(r) > len(p) / 2 else None for r in reach])
for a, (_, _, p) in enumerate(ways):   # side by side
    for b, (_, _, q) in enumerate(ways):
        if a == b or abs(p[0, 0] - q[0, 0]) > 1500 or abs(p[0, 1] - q[0, 1]) > 1500: continue
        d = q[None, :, :2] - p[:, None, :2]; along = d[..., 0] * tangents[a][:, None, 0] + d[..., 1] * tangents[a][:, None, 1]; off = d[..., 1] * tangents[a][:, None, 0] - d[..., 0] * tangents[a][:, None, 1]; same = (abs(along) < 3) & (abs(tangents[a] @ tangents[b].T) > .96) & (abs(p[:, None, 2] - q[None, :, 2]) < 2.5)
        for side, sign in enumerate((1, -1)):
            gap = (off * sign)[same & (off * sign > 0)]
            if len(gap) and fit[a][side] is not None: fit[a][side] = min(fit[a][side], max(ways[a][0] * 1.8 + .2, float(np.percentile(gap, 20)) / 2 - .7))
out = []; more = 0
for (lanes, wide, p), t, (left, right) in zip(ways, tangents, fit):
    if left is not None and right is not None: move = (left - right) / 2; p = p.copy(); p[:, 0] -= t[:, 1] * move; p[:, 1] += t[:, 0] * move; more += 1; wide = left + right
    v = np.round(p * 10).astype(int); out.append([lanes, round(wide * 10), *np.diff(v, axis=0, prepend=0).ravel().tolist()])
data['ways'] = out; data['fitted'] = 1; json.dump(data, open(f'{site}/junctions.json', 'w'), separators=(',', ':'))
print(f'{more} of {len(ways)} raised pieces have the width of the real road')
