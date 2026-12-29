#!/usr/bin/env python3
"""Paints the lanes of highways and ramps that lie on the ground or in a cutting: lines.py leaves out whatever the street plan puts below or above the streets, so the Major Deegan, the Cross Bronx and others were bare asphalt.

usage: python3 tools/streets/highways.py HIGHWAYS.geojson STREETS.geojson site/data      once after tools/streets/pack.py (a second run finds nothing left to paint)
Both files come from the city's centre lines (NYC Open Data, inkn-q76z), see fetch.sh: rw_type 2, 3 and 9, and rw_type 1 and 3.

Real: where the roads run, how many lanes they have, how wide they are. Ours: where a line lies within the asphalt (lanes side by side around the centre line), and all of its paint. Under a deck, across a street that goes over the highway, and where lines are already, nothing is painted.
Streets that cross a highway in a cutting get their lines there, too, because the map is flat and they are what one sees from above.
"""
import base64
import collections
import glob
import json
import os
import sys
import zlib

import cv2
import numpy as np
import shapely

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(__file__)) + '/../bridges']
from lines import DASH, DOUBLE, SOLID, pieces, sides, walk
import dips

CELL, EDGE, PX, FOOT = 2000, 80, .25, .3048; N = int((CELL + 2 * EDGE) / PX)


def open_(text): return zlib.decompress(base64.b64decode(text), -15)
def shut(b): z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return base64.b64encode(z.compress(b) + z.flush()).decode()


def ground(b, X, Y):
    """The outlines of the roadways in a square, see pack.py."""
    at = 0; out = []
    def n():
        nonlocal at
        v = k = 0
        while True:
            c = b[at]; at += 1; v |= (c & 127) << k; k += 7
            if c < 128: return -(v + 1) // 2 if v & 1 else v // 2
    for t in range(16):
        for _ in range(n()):
            kind = n(); n(); rings = [np.cumsum([(n(), n()) for _ in range(n())], 0) for _ in range(n())]
            if kind == 0: out.append([r / 10 + (X + t % 4 * 500, Y + t // 4 * 500) for r in rings if len(r) > 2])
    return out


def unbundle(b):
    """The bundles of lines in a square as they are stored, in whole numbers: x, y, way, length, start of the dashes, [(kind, width, distance)]."""
    B, L, S = np.frombuffer(b[:12], '<u4').tolist(); v = np.frombuffer(b, np.uint8)[12:].astype(np.int64); at = 2 * S; sorts = v[:at].reshape(-1, 2).tolist(); two = lambda n: v[at:at + n] | v[at + n:at + 2 * n] << 8; col = []
    for _ in range(4): col.append(two(B)); at += 2 * B
    ph, many = v[at:at + B], v[at + B:at + 2 * B]; at += 2 * B; sort = v[at:at + L]; at += L; off = two(L); assert at + 2 * L == len(v) and many.sum() == L
    x = np.cumsum(col[0]) & 65535; e = np.r_[0, np.cumsum(many)]
    return [[int(x[k]), *(int(c[k]) for c in col[1:]), int(ph[k]), [(*sorts[sort[q]], int(off[q])) for q in range(e[k], e[k + 1])]] for k in range(B)]


def bundle(rows):
    rows = sorted(rows, key=lambda r: r[0]); sorts = [s for s, _ in collections.Counter((k, w) for r in rows for k, w, _ in r[5]).most_common()]; place = {s: i for i, s in enumerate(sorts)}; assert len(sorts) < 256
    two = lambda v: (lambda t: (t & 255).astype(np.uint8).tobytes() + (t >> 8).astype(np.uint8).tobytes())(np.array(v, np.int64) & 65535); each = [q for r in rows for q in r[5]]
    return np.array([len(rows), len(each), len(sorts)], '<u4').tobytes() + bytes(v for s in sorts for v in s) + two(np.diff([r[0] for r in rows], prepend=0)) + two([r[1] for r in rows]) + two([r[2] for r in rows]) + two([r[3] for r in rows]) + \
        bytes(r[4] for r in rows) + bytes(len(r[5]) for r in rows) + bytes(place[k, w] for k, w, _ in each) + two([o for *_, o in each])


def roads(file):
    M = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]; number = lambda v: float(v) if v not in (None, '') else 0.
    for f in json.load(open(file))['features']:
        p = f['properties']
        if p.get('status') != '2' or p.get('trafdir') not in ('TW', 'FT', 'TF') or not f['geometry']: continue
        for g in shapely.get_parts(shapely.line_merge(shapely.transform(shapely.from_geojson(json.dumps(f['geometry'])), M))):
            wide = number(p.get('streetwidth')) * FOOT; lanes = int(number(p.get('number_travel_lanes'))) or max(1, round(wide / 3.6)); ends = [int(number(p.get('from_level_code'))), int(number(p.get('to_level_code')))]
            yield dict(g=g, kind=p['rw_type'], way=p['trafdir'], lanes=lanes, wide=wide, ends=ends, low=min(ends), high=max(ends))


if __name__ == '__main__':
    fast, street, site = sys.argv[1:4]; only = set(sys.argv[4:]); H = [r for r in roads(fast) if r['high'] <= 17 and r['low'] > 0]; S = [r for r in roads(street) if r['kind'] == '1' and r['low'] >= 13]
    H.sort(key=lambda r: (r['kind'] == '9', -r['lanes'])); hg, sg = (np.array([r['g'] for r in v], object) for v in (H, S)); ht, st = shapely.STRtree(hg), shapely.STRtree(sg); tiles = json.load(open(f'{site}/bridges.json'))['tiles']
    decks = [];
    for key, v in tiles.items():
        i, j = map(int, key.split('_'))
        for d in dips.read(open_(v))[0]:
            rings = [np.array(r, float)[:, :2] / 10 + (i * 1000, j * 1000) for r in d[1] if len(r) > 2]
            if rings: decks.append(shapely.make_valid(shapely.Polygon(rings[0], rings[1:])))
    dt = shapely.STRtree(decks); total = collections.Counter()
    for f in sorted(glob.glob(f'{site}/g/*.json')):
        file = json.load(open(f)); new = 0
        for key, text in file.items():
            if not isinstance(text, str) or only and key not in only: continue
            i, j = map(int, key.split('_')); X, Y = i * CELL - EDGE, j * CELL - EDGE; box = shapely.box(X, Y, X + N * PX, Y + N * PX); mine = sorted(ht.query(box))
            if not len(mine): continue
            raw = open_(text); size, more = np.frombuffer(raw[:8], '<u4').tolist(); rows = unbundle(raw[8 + size:8 + size + more]); road, taken = np.zeros((N, N), np.uint8), np.zeros((N, N), np.uint8)
            fill = lambda pic, rings, v: cv2.fillPoly(pic, [np.round((r - (X, Y)) / PX * 16 - 8).astype(np.int32) for r in rings], v, shift=4)
            for rings in ground(raw[8:8 + size], i * CELL, j * CELL): fill(road, rings, 1)
            road = cv2.morphologyEx(road, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))   # the seams between tiles
            for k in dt.query(box): [fill(taken, [shapely.get_coordinates(q.exterior)], 1) for q in shapely.get_parts(decks[k]) if q.geom_type == 'Polygon']
            line = lambda pic, x, y, a, l, w: cv2.line(pic, *(tuple(int(round(v)) for v in ((x + s * np.cos(a) * l / 2 - X) / PX, (y + s * np.sin(a) * l / 2 - Y) / PX)) for s in (-1, 1)), 1, max(1, int(round(w / PX))))
            for x, y, a, l, ph, ls in rows:
                a = a / 65536 * 2 * np.pi; l /= 100; x, y = i * CELL + x / 65536 * CELL, j * CELL + y / 65536 * CELL
                for k, w, o in ls:
                    if k <= DOUBLE and l > 2: o = (o - 32768) / 100; line(taken, x - np.sin(a) * o, y + np.cos(a) * o, a, l, 5)
            across = [k for k in st.query(box)]; over = np.zeros((N, N), np.uint8); had = len(rows); near = {}
            for k in across:   # the plan cuts both roads where they cross; the level at that end says which is the lower one
                hit = [h for h in ht.query(sg[k], predicate='intersects') if any(v < 13 and sg[k].distance(shapely.Point(hg[h].coords[-e])) < .5 for e, v in enumerate(H[h]['ends']))]
                if hit: near[k] = shapely.unary_union([hg[h].buffer(max(H[h]['wide'], 8) / 2 + 16) for h in hit]); fill(over, [shapely.get_coordinates(sg[k].buffer(max(S[k]['wide'], 8) / 2 + 1, cap_style='flat').exterior)], 1)
            def paint(r, where, lined):
                w = walk(r['g']); m = shapely.line_interpolate_point(r['g'], .5, normalized=True)
                if w is None or not (i * CELL <= m.x < (i + 1) * CELL and j * CELL <= m.y < (j + 1) * CELL): return
                at, p, d, long = w; nx, ny = -d[:, 1], d[:, 0]; q = (p - (X, Y)) / PX; I = np.clip(q.astype(int), 0, N - 1); inside = ((q >= 0) & (q < N)).all(1); ok = inside & (road[I[:, 1], I[:, 0]] > 0) & (taken[I[:, 1], I[:, 0]] == 0) & where(I, p); lr = sides(road, q[:, 0], q[:, 1], nx, ny, 26 / PX) * PX; ok &= (lr > 1).all(1)
                e = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])).reshape(-1, 2)
                for a, b in e:
                    b -= 1
                    if b - a < 12: continue
                    L, R = np.percentile(lr[a:b + 1], 30, axis=0); each = float(np.clip(r['wide'] / r['lanes'], 3.2, 3.7)) if r['wide'] else 3.6; n = r['lanes']; room = L + R - .8
                    while n > 1 and n * each > room: each = max(3.1, room / n) if room / n >= 3.1 else each; n -= n * each > room + .01
                    if room < 3: continue
                    each = min(each, room); half = n * each / 2; mid = float(np.clip(0, half + .4 - R, L - .4 - half)); two = r['way'] == 'TW'; cut = pieces(p, a, b); off = [(SOLID, mid - half, .15), (SOLID, mid + half, .15)] if lined else []; off += [(DOUBLE if two and n % 2 == 0 and t == n // 2 else DASH, mid - half + each * t, .5 if two and n % 2 == 0 and t == n // 2 else .15) for t in range(1, n)]
                    for s, t in cut:
                        u, v = p[s] + mid * np.array([nx[s], ny[s]]), p[t] + mid * np.array([nx[t], ny[t]]); a_ = float(np.arctan2(*(v - u)[::-1])); l = float(np.hypot(*(v - u))); c = (u + v) / 2
                        if not off or l < 3: continue
                        if not (i * CELL <= c[0] < (i + 1) * CELL and j * CELL <= c[1] < (j + 1) * CELL): total['off'] += 1; continue
                        rows.append([int((c[0] / CELL - i) * 65536), int((c[1] / CELL - j) * 65536), int(round(a_ / 2 / np.pi * 65536)) & 65535, int(round(l * 100)), int(at[s] % 12 / 12 * 256) & 255, [(k, int(round(w * 20)), int(round((o - mid) * 100)) + 32768) for k, o, w in off]]); line(taken, *c, a_, l, n * each); total[r['kind']] += l
            for k in across:
                if k in near: g = near[k]; paint(S[k], lambda I, p: shapely.contains_xy(g, p[:, 0], p[:, 1]), True)
            for k in mine: paint(H[k], lambda I, p: over[I[:, 1], I[:, 0]] == 0, True)
            if len(rows) > had: along = bundle(rows); file[key] = shut(np.array([size, len(along)], '<u4').tobytes() + raw[8:8 + size] + along + raw[8 + size + more:]); new += len(rows) - had; total['new'] += len(rows) - had
        if new: json.dump(file, open(f, 'w'), separators=(',', ':')); print(f, new, 'pieces', flush=True)
    print({k: round(v) for k, v in total.items()}, 'metres painted by type of road (1 street over a highway, 2 highway, 3 bridge, 9 ramp)')
