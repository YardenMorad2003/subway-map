#!/usr/bin/env python3
"""Lane lines and cars for raised roads that have none: decks of bridges.json with a street on them that the city's street plan does not count as raised (Riverside Drive West, Cross Bay Boulevard's bridges).

usage: python3 tools/bridges/bare.py site/data      (after pack.py, join.py, dips.py and widen.py, before rails.py and posts.py; a second run finds nothing to do)

Where a street of streets.json runs along a deck for 40 m or more and no lane lies there, it gets lanes: as many as fit between the edges of the deck, its neighbours and the lanes that are there already, each about 3.4 m wide.
Measured before: the deck and how high it is. From OpenStreetMap: where the street runs. Made up: how many lanes, and that a street with one line has traffic both ways."""
import base64
import json
import os
import sys
import zlib

import numpy as np
import shapely
from scipy.ndimage import gaussian_filter1d, median_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dips import read, write  # noqa: E402

TILE, STEP, LONG = 1000, 6., 40
site = sys.argv[1]; data = json.load(open(f'{site}/bridges.json')); unit = lambda v: v / np.maximum(np.hypot(*v.T), 1e-9)[:, None]
tiles, decks, lanes = {}, [], []
for key, text in data['tiles'].items():
    i, j = map(int, key.split('_')); O = np.array([i * TILE, j * TILE]); tiles[key] = parts = read(zlib.decompress(base64.b64decode(text), -15))
    for d in parts[0]:
        q = [np.array(r, float)[:, :3] / 10 + (*O, 0) for r in d[1]]
        if d[0] == 0: decks.append((key, d, shapely.make_valid(shapely.Polygon(q[0][:, :2], [r[:, :2] for r in q[1:] if len(r) > 3])), np.concatenate(q)))
    for head, l in parts[1]:
        if len(l) > 1: p = np.array(l, float)[:, :3] / 10 + (*O, 0); lanes.append((shapely.LineString(p[:, :2]), head[1] / 20, p[:, 2].mean()))
roads = []
def frame(b):   # the ground a great bridge takes: its lanes are its own (great.py)
    u, v = np.array(b['way']) / np.hypot(*b['way']); (s0, s1), h, far = b['s'], b['half'] + 6, (b['out'][0] * b['out'][1] if b.get('out') else 0); s0, s1 = min(s0, s0 + far) - 12, max(s1, s1 + far) + 12
    return shapely.Polygon([(b['at'][0] + u * s - v * o, b['at'][1] + v * s + u * o) for s, o in ((s0, -h), (s1, -h), (s1, h), (s0, h))])
GREAT = shapely.unary_union([frame(b) for b in data['great']])
for square in json.load(open(f'{site}/streets.json')).values():
    for kind, _, *p in square:
        p = np.cumsum(np.array(p, float).reshape(-1, 2), 0) / 10
        if len(p) > 1: roads.append((kind, shapely.LineString(p)))
plan = shapely.STRtree([r[1] for r in roads]); added = {}; km = 0


def reach(p, n, free, stop):
    """How far it is from p in direction n to the edge of the free deck, or halfway to the next road on it."""
    ray = shapely.LineString([p, p + n * 26]); inside = [g for g in shapely.get_parts(ray.intersection(free)) if g.distance(shapely.Point(p)) < .3]; d = inside[0].length if inside else 0; beside = False
    for l in stop:
        x = ray.intersection(l)
        if not x.is_empty: e = shapely.Point(p).distance(x); beside |= 2 < e < d + 1; d = min(d, e / 2) if e > 2 else d
    return d, beside


for key, deck, shape, edge in decks:
    if shape.area < 700: continue
    there = [l for l in lanes if l[0].intersects(shape) and edge[:, 2].min() - 3 < l[2] < edge[:, 2].max() + 3]
    shape = shape.difference(GREAT); free = shape.difference(shapely.unary_union([l[0].buffer(max(l[1], 2.5) + .4, cap_style='flat') for l in there])) if there else shape
    if free.buffer(-3.5).buffer(3.5).area < 450: continue
    run = [(kind, g) for kind, g in ((roads[k][0], g) for k in plan.query(shape, 'intersects') for g in shapely.get_parts(roads[k][1].intersection(free.buffer(-1.8)))) if g.geom_type == 'LineString' and g.length >= LONG]
    for n0, (kind, g) in enumerate(run):
        s = np.linspace(0, g.length, max(3, int(g.length / STEP) + 1)); p = shapely.get_coordinates(shapely.line_interpolate_point(g, s)); t = unit(np.gradient(p, axis=0)); n = np.c_[-t[:, 1], t[:, 0]]; stop = [h for k, (_, h) in enumerate(run) if k != n0]
        a, b = zip(*(reach(q, m, free, stop) for q, m in zip(p, n))), zip(*(reach(q, -m, free, stop) for q, m in zip(p, n))); (l, by), (r, by2) = ((np.array(v) for v in w) for w in (a, b)); l, r = (gaussian_filter1d(median_filter(v, 5), 2) for v in (l, r)); pair = by.mean() > .4 or by2.mean() > .4
        room = float(np.median(l + r)) - (1 if kind == 0 else 3); many = int(np.clip(room // 3.4, 1, 5))
        way = 1 if pair or kind == 0 else 0; many = min(4, many - many % 2) if way == 0 else many
        if room < 4 or many == 0 or (many == 1 and kind != 0): continue
        wide = min(room, many * 3.6 + 1.4); mid = np.clip((l - r) / 2, -8, 8); q = p + n * mid[:, None]; q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        # the deck's height there: between its nearest corners on both sides
        d = np.hypot(*(edge[:, None, :2] - q[None]).transpose(2, 0, 1)); side = np.sign(((edge[:, None, :2] - q[None]) * n[None]).sum(2)); z = np.zeros(len(q)); w = np.zeros(len(q))
        for e in (-1, 1): c = np.where(side == e, d, 1e6); k = np.argsort(c, 0)[:4]; v = 1 / (np.take_along_axis(c, k, 0) + 2); z += (edge[k, 2] * v).sum(0) / v.sum(0); w += 1
        z = gaussian_filter1d(median_filter(z / w, 7), 2.5)
        if z.max() < 1: continue
        keep = [0]
        while keep[-1] < len(q) - 1:   # as few corners as keep the line within 15 cm
            k, f = keep[-1], np.c_[q, z]; j = len(q) - 1
            while j > k + 1 and (s[j] - s[k] > 90 or np.abs(f[k + 1:j] - f[k] - (f[j] - f[k]) * ((s[k + 1:j] - s[k]) / (s[j] - s[k]))[:, None]).max() > .15): j -= 1
            keep.append(j)
        m = q[len(q) // 2]; i, j = (int(np.floor(v / TILE)) for v in m); home = f'{i}_{j}' if f'{i}_{j}' in tiles else key; i, j = map(int, home.split('_'))
        tiles[home][1].append([[many, round(wide * 10), way, (0 if by.mean() > .4 else 1) | (0 if by2.mean() > .4 else 2), 0], [[round((q[k, 0] - i * TILE) * 10), round((q[k, 1] - j * TILE) * 10), round(float(z[k]) * 10)] for k in keep]]); km += g.length / 1000; lanes.append((shapely.LineString(q), wide / 2, float(z.mean()))); added.setdefault(key, []).append((round(g.length), many, round(wide, 1), round(float(z.max()), 1), *m.round().astype(int).tolist()))
        # corners of the deck beside the new lanes lie as high as they do
        x, y = map(int, key.split('_'))
        for ring in deck[1]:
            for c in ring:
                e = np.hypot(q[:, 0] - x * TILE - c[0] / 10, q[:, 1] - y * TILE - c[1] / 10); k = int(e.argmin())
                if e[k] < wide / 2 + 6 and 0 < k < len(q) - 1 and abs(z[k] - c[2] / 10) < 2.2: c[2] = round(float(z[k]) * 10)
for key, parts in tiles.items(): c = zlib.compressobj(9, zlib.DEFLATED, -15); data['tiles'][key] = base64.b64encode(c.compress(bytes(write(*parts))) + c.flush()).decode()
open(f'{site}/bridges.json', 'w').write(json.dumps(data, separators=(',', ':')))
print(f'{sum(map(len, added.values()))} roads, {km:.1f} km, on {len(added)} decks got lanes'); [print(' ', k, v) for k, v in sorted(added.items(), key=lambda v: -sum(q[0] for q in v[1]))[:int(os.environ.get('SAY', 8))]]
