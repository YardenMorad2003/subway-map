"""Packs what find.py, panels.py and summer.py found on roofs for the map.      usage: python3 tools/roofs/pack.py FOUND site/data      (FOUND: the folder with their folders `out`, `sun` and `summer`)

Writes site/data/u/{i}_{j}.json, 3 x 3 squares of 2 km each: {"i_j": bytes, deflated, in base64}, and index.json, the list of these files. The bytes: uint32 P, S, R, C, and then, low bytes before high ones
  places:  [P] kind (KIND in site/js/roof-life.js)   [P] x, y, 2 bytes each, 0.1 m from the square's south-west corner   [P] height of the roof, 2 bytes, 0.1 m   [P] half width or radius, half depth, 0.1 m   [P] angle, 180/256 degrees   [P] height, 0.05 m   [P x 3] red, green, blue
  floors:  [S] kind: 0 lawn, 1 wood, 2 tiles   [S] height at its first corner, 2 bytes, 0.1 m   [S] angle of the boards   [S] number of rings: the outline, then its holes   [S x 3] colour   [S] how it rises to the east, [S] to the north, 1/200, + 128      [R] corners of each ring   [C] x, y, 2 bytes each, 0.1 m
Warm floors count as decks only where plants or parasols stand on or beside them. Made up here: tables and loungers on the larger decks. Everything else was seen in a photo.
"""
import collections
import glob
import json
import math
import os
import pickle
import sys

import numpy as np
from scipy.spatial import cKDTree
from shapely import STRtree
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from common import CELL, HERE, one, packed as pressed, two
from photos import CORE

SHRUB, TREE, PARASOL, PERGOLA, SKYLIGHT, HATCH, POOL, SOLAR, HELIPAD, TABLE, LOUNGER = range(11)


def luck(x, y, k=0): v = math.sin(x * 12.9898 + y * 78.233 + k * 37.719) * 43758.5453; return v - math.floor(v)
def kept(l, rg, bg): g = l / (.3 * rg + .59 + .11 * bg); return g * rg, g, g * bg
def plant(t): b, g, r = t; l = .3 * r + .59 * g + .11 * b; return kept(np.clip(l * .60 + 30, 52, 100), np.clip(r / g - .04, .66, .88), np.clip(b / g, .56, .76))
def wood(t, tiles): b, g, r = t; l = .3 * r + .59 * g + .11 * b; return kept(np.clip(l * .86, 62, 158), *((np.clip(r / g, 1.16, 1.5), np.clip(b / g, .62, .84)) if tiles else (np.clip(r / g, 1.08, 1.30), np.clip(b / g, .64, .88))))
def cloth(t): b, g, r = np.array(t) * .92; return np.clip((r, g, b), 40, 205)
def inside(p, x, y):
    q = np.roll(p, 1, 0); up = (p[:, 1] > y) != (q[:, 1] > y)
    with np.errstate(all='ignore'): return bool((up & (x < p[:, 0] + (q[:, 0] - p[:, 0]) * (y - p[:, 1]) / (q[:, 1] - p[:, 1]))).sum() % 2)
def covers(p, x, y): c, s, x, y = math.cos(p[4]), math.sin(p[4]), x - p[0], y - p[1]; return abs(x * c + y * s) < p[2] + .3 and abs(y * c - x * s) < p[3] + .3
def edge(p, x, y): d = np.roll(p, -1, 0) - p; t = np.clip(((x - p[:, 0]) * d[:, 0] + (y - p[:, 1]) * d[:, 1]) / np.maximum((d ** 2).sum(1), 1e-6), 0, 1); return np.hypot(p[:, 0] + d[:, 0] * t - x, p[:, 1] + d[:, 1] * t - y).min()


def rows(o):
    """Places and floors of one tile."""
    P, S, taken = [], [], []
    for x, y, z, r, h, t in o.get('shrub', []):
        if z > 160 or any(covers(p, x, y) for p in o.get('solar', [])): continue
        s = luck(x, y); r = min(r, 2.6); h = min(h, 2.6 * r + .7) if h > .45 else .5 + .45 * s; tree = h > 2.2 and r > .65
        P.append((TREE if tree else SHRUB, x, y, z, r * 1.12 + .08, 0, s * 180, min(h, 7 if tree else 1.7), plant(t))); taken.append((x, y, r))
    for x, y, z, r, h, t in o.get('sun', []): P.append((PARASOL, x, y, z, min(max(r, 1.1), 2.) * 1.08, 0, luck(x, y) * 180, min(h, 2.9), cloth(t))); taken.append((x, y, .4))
    for x, y, w, d, a, z, h, t in o.get('perg', []): P.append((PERGOLA, x, y, z, w, d, math.degrees(a), min(h, 3.), wood(t, False))); taken.append((x, y, max(w, d)))
    for x, y, w, d, a, z, way, v in o.get('sky', []):
        if any(covers(p, x, y) for p in o.get('solar', [])): continue
        if d > w: w, d, a = d, w, a + math.pi / 2
        glass = way < 0 and w * d * 4 > .9; P.append((SKYLIGHT if glass else HATCH, x, y, z, max(w, .3), max(d, .3), math.degrees(a), .62 if glass else .42, (np.clip(v, 60, 215),) * 3))
    for x, y, w, d, a, z, t in o.get('pool', []): P.append((POOL, x, y, z, w, d, math.degrees(a), .35, (60, 150, 160))); taken.append((x, y, max(w, d) + .5))
    for x, y, w, d, a, z, h in o.get('solar', []): P.append((SOLAR, x, y, z, w, d, math.degrees(a), h, (20, 24, 40)))
    for x, y, r, a, z in o.get('pad', []): P.append((HELIPAD, x, y, z, r, r, math.degrees(a), .5, (110, 112, 114)))
    for rings, z, t in o.get('lawn', []): S.append((0, z, 0, rings, plant(t)))
    live = [p[:3] for p in o.get('shrub', []) if p[2] <= 160] + [p[:3] for p in o.get('sun', [])] + [(p[0], p[1], p[5]) for p in o.get('perg', [])]
    for rings, z, t, red, a in o.get('deck', []):
        q = np.roll(rings[0], -1, 0); e = np.concatenate([rings[0] * (1 - k) + q * k for k in (0, .25, .5, .75)] + [rings[0].mean(0)[None]]); n = sum(np.hypot(e[:, 0] - x, e[:, 1] - y).min() < 2.5 for x, y, h in live if abs(h - z) < 1.5)
        if n < 1 or red < (.014 if n > 1 else .035): continue   # brown gravel, brick-coloured paint or bare earth: only half of the warm floors without plants or parasols are terraces
        kind = 2 if red > .06 else 1; S.append((kind, z, math.degrees(a) + (90 if luck(*rings[0][0]) < .5 else 0), rings, wood(t, kind == 2))); p = rings[0]; q = np.roll(p, -1, 0); size = abs((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum()) / 2; c, s = math.cos(a), math.sin(a); u, v = p[:, 0] * c + p[:, 1] * s, p[:, 1] * c - p[:, 0] * s; left = min(9, int(size / 13) + (luck(*p[0], 1) < .5))
        for i in range(int((u.max() - u.min()) / 2.6) + 1):
            for j in range(int((v.max() - v.min()) / 2.9) + 1):
                U, V = u.min() + 1.5 + i * 2.6, v.min() + 1.5 + j * 2.9; x, y = U * c - V * s, U * s + V * c
                if left < 1 or luck(x, y, 2) < .45 or not inside(p, x, y) or edge(p, x, y) < 1.1 or any(math.hypot(x - a_, y - b_) < r + 1. for a_, b_, r in taken): continue
                table = luck(x, y, 3) < .6; m = luck(x, y, 4); P.append((TABLE if table else LOUNGER, x, y, z + .16, 1, 1, math.degrees(a) + (0 if luck(x, y, 5) < .5 else 90), 1, ((92, 74, 56), (60, 60, 62), (176, 172, 162), (120, 96, 72))[int(m * 4)])); taken.append((x, y, .8)); left -= 1
    return P, S


def added(P, S, found, square, core):
    """Puts what the summer photo shows (summer.py) beside what the city's own photos show: those are sharper, so they win where both know something."""
    def sure(h, lawn): dx, dy, green, bright, infra, red, seen, size = h; return (core or infra < 3.1) and (size > 2500 or bright > 34 and seen > .5 and (green > .08 and red > 1.05 or green > (.068 if lawn else .072) and red > 1.055 and size > (25 if lawn else 60)))   # chosen by eye: grey roofs and shade have a breath of green too; outside the squares of photos.py, trees over ruins shine brightest in the infrared
    light = lambda t: tuple(np.array(t) * 1.3); found = dict(lawn=[(r, z, light(t)) for r, z, t, h in found['lawn'] if sure(h, True) and (h[7] > 2500 or not Polygon(r[0]).buffer(-.45).is_empty)], shrub=[(*p[:5], light(p[5])) for p in found['shrub'] if sure(p[6], False)])   # that photo is darker
    more, floors = rows(found); old = [(k, Polygon(s[3][0], s[3][1:]).buffer(0)) for k, s in enumerate(S)]; tree = STRtree([p for _, p in old]) if old else None; gone, new = set(), []
    for s in floors:
        p = Polygon(s[3][0], s[3][1:]).buffer(0).intersection(square); near = [] if tree is None else [old[k] for k in tree.query(p)]; both = [(k, q, q.intersection(p).area) for k, q in near]
        if p.area < 3 or sum(b[2] for b in both) > .4 * p.area: continue
        for k, q, a in both:
            if a > .6 * q.area and S[k][0] == 0: gone.add(k)
            elif a > .3: p = p.difference(q.buffer(.05))
        for g in getattr(p, 'geoms', [p]):
            if g.geom_type == 'Polygon' and g.area > 3: new.append((*s[:3], [np.array(r.coords)[:-1] for r in (g.exterior, *g.interiors)], s[4]))
    S = [s for k, s in enumerate(S) if k not in gone] + new
    if new and P:   # low plants that turn out to be one lawn; and whole green roofs have nothing else on them
        def among(q): return {int(k) for k in STRtree(q).query([Point(p[1], p[2]) for p in P], predicate='within')[0]} if q else set()
        whole = unary_union([Polygon(s[3][0]).buffer(.1) for s in new]); a, b = among([Polygon(s[3][0]) for s in new]), among([Polygon(g.exterior) for g in getattr(whole, 'geoms', [whole]) if g.area > 2500]); P = [p for k, p in enumerate(P) if not (p[0] == SHRUB and p[7] < .96 and k in a or p[0] in (SHRUB, TREE) and k in b)]
    if P and more: at = cKDTree([(p[1], p[2]) for p in P]); wide = [max(p[4], p[5]) for p in P]; more = [q for q in more if not any(math.hypot(P[k][1] - q[1], P[k][2] - q[2]) < (wide[k] + q[4]) * .8 for k in at.query_ball_point((q[1], q[2]), 9))]
    return P + more, S


def turn(v): return (np.round(np.array(v, float) / 180 * 256).astype(int) % 256).astype(np.uint8).tobytes()


def packed(P, S, i, j):
    P.sort(key=lambda p: (p[0], p[1] // 100, p[2])); x0, y0 = i * CELL, j * CELL; tone = lambda c: (np.round(np.array(c, float).reshape(-1, 3) / 6) * 6)
    col = lambda k: np.array([p[k] for p in P], float); ring = [r for s in S for r in s[3]]; xy = np.concatenate(ring) if ring else np.zeros((0, 2))
    b = np.array([len(P), len(S), len(ring), len(xy)], '<u4').tobytes() + (one(col(0)) + two((col(1) - x0) * 10) + two((col(2) - y0) * 10) + two(col(3) * 10) + one(col(4) * 10) + one(col(5) * 10) + turn(col(6)) + one(col(7) * 20) + one(tone([p[8] for p in P]).ravel()) if P else b'')
    if S: b += one([s[0] for s in S]) + two(np.array([s[1] for s in S]) * 10) + turn([s[2] for s in S]) + one([len(s[3]) for s in S]) + one(tone([s[4] for s in S]).ravel()) + one([128] * 2 * len(S)) + one([len(r) for r in ring]) + two((xy[:, 0] - x0) * 10) + two((xy[:, 1] - y0) * 10)
    return pressed(b)


if __name__ == '__main__':
    found, site = sys.argv[1:3]; cells = collections.defaultdict(lambda: ([], [])); gone = collections.defaultdict(list); count = collections.Counter()
    for f in sorted({os.path.basename(f) for f in glob.glob(f'{found}/*/*_*.pkl') if '/summer/' not in f}):
        tx, ty = map(int, f[:-4].split('_')); o = collections.defaultdict(list)
        for g in glob.glob(f'{found}/[!s]*/{f}') + glob.glob(f'{found}/sun/{f}'):
            for k, v in pickle.load(open(g, 'rb')).items(): o[k] += v
        P, S = rows(o); sq = lambda x, y: (int(x // CELL), int(y // CELL))
        for p in P: cells[sq(p[1], p[2])][0].append(p)
        for v in S:
            if all(len(r) < 256 for r in v[3]): cells[sq(*v[3][0].min(0))][1].append(v)
        for x, y in o.get('gone', []): i, j = sq(x, y); gone[f'{i}_{j}'].append((x - i * CELL, y - j * CELL))
        count.update(p[0] for p in P); count.update('floor %d' % s[0] for s in S)
    for f in sorted(glob.glob(f'{found}/summer/*.pkl')): i, j = (int(v) // 4 for v in os.path.basename(f)[:-4].split('_')); was = [len(v) for v in cells[i, j]]; cells[i, j] = added(*cells[i, j], pickle.load(open(f, 'rb')), box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL), (i, j) in CORE); count['plants from the summer photo'] += len(cells[i, j][0]) - was[0]; count['lawns from the summer photo'] += len(cells[i, j][1]) - was[1]
    files = collections.defaultdict(dict); os.makedirs(f'{site}/u', exist_ok=True)
    for (i, j), (P, S) in sorted(cells.items()):
        S = [s for s in S if len(s[3]) < 256 and all(len(r) < 256 for r in s[3])]
        if P or S: files[f'{i // 3}_{j // 3}'][f'{i}_{j}'] = packed(P, S, i, j)
    for f in glob.glob(f'{site}/u/*.json'): os.remove(f)
    for f, d in files.items(): json.dump(d, open(f'{site}/u/{f}.json', 'w'), separators=(',', ':'))
    json.dump({k: pressed(np.round(np.array(sorted(v)) * 10).astype('<u2').tobytes()) for k, v in sorted(gone.items()) if v}, open(HERE + '/gone.json', 'w'), indent=0)
    json.dump(sorted(files), open(f'{site}/u/index.json', 'w'), separators=(',', ':')); print(dict(count)); print(len(cells), 'squares,', sum(os.path.getsize(f) for f in glob.glob(f'{site}/u/*.json')) >> 10, 'KB')
