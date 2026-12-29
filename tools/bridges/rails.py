#!/usr/bin/env python3
"""Gives the raised roads of site/data/bridges.json and raised.json a wall along edges that lie open: pack.py and under.py left one out where a road beside it or ahead should go on, and at some places none does.

usage: python3 tools/bridges/rails.py site/data      (last of all, after dips.py, under.py, beyond.mjs and widen.py; safe to run again)

An edge gets its wall when it is more than 2.5 m up (in pieces of 3 m), no other deck of about its height lies within 1.2 m outside of it, and no lane runs straight out over it lower than 6 m. Nothing measured: that a wall stands there is a guess."""
import json
import math
import os
import sys

import numpy as np
import shapely

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import base64, zlib  # noqa: E402, E401
from clear import decks  # noqa: E402
from dips import read, write  # noqa: E402

site = sys.argv[1]; files = {f: json.load(open(f'{site}/{f}.json')) for f in ('bridges', 'raised')}; T = {f: {k: read(zlib.decompress(base64.b64decode(v), -15)) for k, v in d['tiles'].items()} for f, d in files.items()}
shapes, corners, runs, great = [], [], [], []
for f, tiles in T.items():
    n = sum(len(t[0]) for t in tiles.values()); every = decks(site, f + '.json')[0].geometries; great += list(every[:len(every) - n])
    for k, (D, L, _) in tiles.items():
        i, j = map(int, k.split('_'))
        for _, rings in D: R = [np.array(r, float)[:, :3] / 10 + (i * 1000, j * 1000, 0) for r in rings if len(r) > 2]; shapes.append(shapely.make_valid(shapely.Polygon(R[0][:, :2], [r[:, :2] for r in R[1:]])) if R else shapely.Point()); corners.append(np.concatenate(R) if R else np.zeros((1, 3)))
        runs += [np.array(l, float)[:, :3] / 10 + (i * 1000, j * 1000, 0) for _, l in L if len(l) > 1]
for _, wide, *v in json.load(open(f'{site}/junctions.json'))['ways']: p = np.cumsum(np.array(v).reshape(-1, 3), 0) / 10; shapes.append(shapely.LineString(p[:, :2]).buffer(wide / 20 + .6, cap_style='flat')); corners.append(p); runs.append(p)
near = shapely.STRtree(shapes); big = shapely.STRtree(great); lanes = np.array([shapely.LineString(r[:, :2]) for r in runs]); roads = shapely.STRtree(lanes)


def goes_on(x, y, h, own):
    p = shapely.Point(x, y)
    if len(big.query(p, 'dwithin', distance=6)): return True
    for k in near.query(p, 'dwithin', distance=.3):
        if k == own: return True
        c = corners[k]; w = 1 / (np.hypot(c[:, 0] - x, c[:, 1] - y) + .5) ** 3
        if abs((c[:, 2] * w).sum() / w.sum() - h) < 2.5: return True
    return False


def crossed(a, b, o, h):
    if h > 6: return False   # high up a wall is better than a road into the air
    s = shapely.LineString([a[:2], b[:2]])
    for k in roads.query(s, 'dwithin', distance=3):
        d = shapely.line_locate_point(lanes[k], s.centroid); p, q = (np.array(lanes[k].interpolate(max(0, d + e)).coords[0]) for e in (-3, 3)); t = q - p; l = np.hypot(*t)
        if l > .1 and abs(t @ o) / l > .8 and abs(np.interp(d, np.r_[0, np.cumsum(np.hypot(*np.diff(runs[k][:, :2], axis=0).T))], runs[k][:, 2]) - h) < 2.5: return True
    return False


own, new, long, where = -1, 0, 0., []
for f, tiles in T.items():
    for k, (D, _, _) in tiles.items():
        i, j = map(int, k.split('_')); touched = False
        for kind, rings in D:
            own += 1
            for nth, r in enumerate(rings):
                if len(r) < 3 or kind: continue
                p = np.array(r, float)[:, :3] / 10 + (i * 1000, j * 1000, 0); q = np.roll(p, -1, 0); turn = 1 if (np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]) > 0) == (nth == 0) else -1; out = []
                for at in range(len(r)):
                    out.append(r[at]); a, b = p[at], q[at]; l = math.hypot(*(b - a)[:2])
                    if r[at][3] or l < .5 or min(a[2], b[2]) < 2.5: continue
                    o = np.array([b[1] - a[1], a[0] - b[0]]) / l * turn; n = max(1, round(l / 3)); open_ = []   # in pieces of 3 m: a long edge can be half open
                    for e in range(n): c = a + (b - a) * (e + .5) / n; open_.append(not any(goes_on(*(c[:2] + o * d), c[2], own) for d in (.6, 1.2)))
                    if sum(open_) < 2 and n > 1 or not any(open_) or crossed(a, b, o, (a[2] + b[2]) / 2): continue
                    for e in range(n):
                        if e and open_[e] != open_[e - 1]: c = a + (b - a) * e / n - (i * 1000, j * 1000, 0); out.append([*np.round(c * 10).astype(int).tolist(), 0])
                        out[-1][3] = int(open_[e])
                    new += 1; long += l * sum(open_) / n; touched = True; where.append((round(l), *np.round((a + b) / 2).astype(int).tolist()))
                r[:] = out
        if touched: raw = write(*tiles[k]); c = zlib.compressobj(9, zlib.DEFLATED, -15); files[f]['tiles'][k] = base64.b64encode(c.compress(raw) + c.flush()).decode()
    json.dump(files[f], open(f'{site}/{f}.json', 'w'), separators=(',', ':'), ensure_ascii=False)
print(new, 'open edges of raised roads have a wall now,', round(long), 'm; the longest at', sorted(where)[:-9:-1])
