#!/usr/bin/env python3
"""Makes room for the bridges of bridge-shapes.js: takes the boxes that stood for the towers of the great ones out of the buildings, with the boxes on roofs that are really a deck above the house, and the roads that lay on the water below bridges out of the streets.

usage: python3 tools/bridges/clear.py site/data      (run it again after tools/shapes/pack.py, tools/tight.py or tools/streets/pack.py or tools/lawns/pack.py; what is cleared already is left alone)

A building stays in its list, so that nothing else has to be packed anew, but all its corners fall on one point.
wet.json holds the outlines of the roads on the water, in metres: what tools/streets/pack.py had outside the map's land, where the city's map has a bridge. below.json (below.py) has those over parks.
"""
import base64
import re
import json
import math
import os
import sys
import zlib

import numpy as np
import shapely

HIGH, NEAR = 60, 60   # metres: only what is as high as a tower, and starts this close to the middle of one
INSIDE = []   # the middles of the Hell Gate Bridge's two stone towers, set below: the city's plan has each tower as a house, 30 by 49 m, which stood inside the drawn one as a brick house
STONE = {('Brooklyn', -1): (-940, -547), ('Brooklyn', 1): (547, 830), ('Manhattan', -1): (-1040, -830), ('Queensboro', -1): (-790, -568)}   # the approaches that site/js/bridge-ends.js builds as stone walls with arches (its KIND)
APPROACH = []   # their ground, set below from site/js/bridge-ends-data.js: the city's plan has parts of these walls as houses, which stood across the road as brick houses with roofs
ALSO = [(-788, 3181, 92), (-2286, -1671, 41)]   # and by name: the tram's tower beside the Queensboro Bridge, an open lattice that stood there as a closed box, and the end of the Williamsburg Bridge, which was a glass house


def pack(b): z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); return base64.b64encode(z.compress(bytes(b)) + z.flush()).decode()
def unpack(s): return bytearray(zlib.decompress(base64.b64decode(s), -15))
def two(b, at, n): a = np.frombuffer(b, np.uint8, 2 * n, at).astype(np.int64); return a[:n] | a[n:] << 8
def signed(b, at, n): v = two(b, at, n); return np.where(v & 1, -(v + 1 >> 1), v >> 1)
def nought(b, at, n, i): b[at + i] = 0; b[at + n + i] = 0


def tower(x, y, h, cell, towers): x += cell[0] * 2000; y += cell[1] * 2000; return h > HIGH and any(math.hypot(x - a, y - c) < NEAR for a, c in towers) or any(abs(h - t) < 1 and math.hypot(x - a, y - c) < 45 for a, c, t in ALSO) or any(math.hypot(x - a, y - c) < 34 for a, c in INSIDE) or bool(APPROACH and APPROACH[0].contains(shapely.Point(x, y)))


def real(b, cell, towers):
    """A square of d/, see tools/shapes/pack.py."""
    B, R, C = np.frombuffer(b, '<u4', 3).tolist(); roofs = np.frombuffer(b, np.uint8, B, 28); at = 28 + 5 * B; n = two(b, at, R); top = two(b, at + 2 * R, R); X = at + 5 * R; Y = X + 2 * C; dx, dy = signed(b, X, C), signed(b, Y, C); r = c = x = y = done = 0
    for k in range(B):
        x += dx[c]; y += dy[c]; e = r + int(roofs[k]); end = c + int(n[r:e].sum())
        if tower(x / 10, y / 10, top[r:e].max() / 10, cell, towers) and (dx[c + 1:end].any() or dy[c + 1:end].any()):
            for i in range(c + 1, end): nought(b, X, C, i); nought(b, Y, C, i)
            done += 1
        r, c = e, end
    return done


def decks(site, name='bridges.json'):
    """The outlines of all raised decks, and their heights: the great bridges and the rings in the tiles, see pack.py."""
    file = json.load(open(f'{site}/{name}')); shapes, high = [], []
    for b in file['great']:
        l = math.hypot(*b['way']); u, v = b['way'][0] / l, b['way'][1] / l; w = max(abs(d[k]) for d in b['decks'] for k in (0, 1)) + 1
        for i, (p, q) in enumerate(zip(b['high'], b['high'][1:])): s = b['s'][0] + 20 * i; shapes.append(shapely.Polygon([(b['at'][0] + u * a - v * o, b['at'][1] + v * a + u * o) for a, o in ((s, -w), (s + 20, -w), (s + 20, w), (s, w))])); high.append(min(p, q))
    for t, d in file['tiles'].items():
        i, j = map(int, t.split('_')); v = numbers(bytes(unpack(d)))[0]; at = 1
        for _ in range(v[0]):
            rings = []; at += 2
            for _ in range(v[at - 1]): n = v[at]; rings.append(np.cumsum(np.array(v[at + 1:at + 1 + 4 * n]).reshape(-1, 4) * (1, 1, 1, 0), 0) / 10 + (i * 1000, j * 1000, 0, 0)); at += 1 + 4 * n
            shapes.append(shapely.make_valid(shapely.Polygon(rings[0][:, :2], [r[:, :2] for r in rings[1:]]))); high.append(np.median(rings[0][:, 2]))
    return shapely.STRtree(shapes), np.array(high)


def pierced(b, cell, over):
    """A square of d/: houses under a deck that the scan made as high as the deck, and small ones it cuts through. Not the bus station that does stand on the road to the George Washington Bridge."""
    tree, high = over; B, R, C = np.frombuffer(b, '<u4', 3).tolist(); roofs = np.frombuffer(b, np.uint8, B, 28).copy(); at = 28 + 5 * B; n = two(b, at, R); top = two(b, at + 2 * R, R); b8 = np.frombuffer(b, np.uint8, R, at + 4 * R).copy(); X = at + 5 * R; Y = X + 2 * C; dx, dy = signed(b, X, C), signed(b, Y, C); r = c = x = y = done = 0   # b8: the kinds of roof; a sloping one can't be drawn on a single point
    for k in range(B):
        x += dx[c]; y += dy[c]; e = r + int(roofs[k]); end = c + int(n[r:e].sum()); m = int(n[r]); p = np.c_[np.r_[0, np.cumsum(dx[c + 1:c + m])] + x, np.r_[0, np.cumsum(dy[c + 1:c + m])] + y] / 10 + np.array(cell) * 2000
        if m > 2 and np.ptp(p[:, 0]) > 0 and not (b8[r:e] & 7).any() and len(hit := [q for q in tree.query(shapely.box(*p.min(0), *p.max(0)), predicate='intersects') if high[q] > 4]):
            p = shapely.make_valid(shapely.Polygon(p)); on = [p.intersection(tree.geometries[q]).area for q in hit]; d = high[hit[int(np.argmax(on))]]; much = sum(on) / max(p.area, 1); h = top[r:e].max() / 10
            stone = APPROACH and p.intersection(APPROACH[0]).area
            if (much > .85 and h > d - 1.5 and p.distance(shapely.Point(150, 11890)) > 60) or (much > .2 and h > d + 2 and p.area < 250 and h < d + 14) or (stone and (stone > .3 * p.area or stone > 200)):
                for i in range(c + 1, end): nought(b, X, C, i); nought(b, Y, C, i)
                done += 1
        r, c = e, end
    return done


def lofts(b, cell, over):
    """Things on roofs that reach up to a deck: the scan saw the bridge there, not the house."""
    tree, high = over; B, R, C, S, F, T = np.frombuffer(b, '<u4', 6).tolist(); at = 28 + 5 * B; n = two(b, at, R); top = two(b, at + 2 * R, R); X = at + 5 * R; Y = X + 2 * C; dx, dy = signed(b, X, C), signed(b, Y, C); roofs = np.frombuffer(b, np.uint8, B, 28).astype(int); on = np.frombuffer(b, np.uint8, B, 28 + 3 * B).astype(int); t = Y + 2 * C + (C + 3) // 4 + 2 * F + 3 * S   # each building's style may follow the things
    first = np.r_[0, np.cumsum(roofs)[:-1]]; corner = np.r_[0, np.cumsum(n)[:-1]][first]; x, y = np.cumsum(dx[corner]), np.cumsum(dy[corner]); k = np.repeat(np.arange(B), on); r = first[k] + np.frombuffer(b, np.uint8, T, t); px, py = (x[k] + signed(b, t + T, T)) / 10 + cell[0] * 2000, (y[k] + signed(b, t + 3 * T, T)) / 10 + cell[1] * 2000; W, D, H = t + 5 * T, t + 6 * T, t + 8 * T; done = 0
    a, q = tree.query(shapely.points(px, py), predicate='dwithin', distance=4)
    for i in sorted({i for i, q in zip(a.tolist(), q.tolist()) if b[H + i] > 30 and top[r[i]] / 10 < high[q] - 2 and -4 < top[r[i]] / 10 + b[H + i] / 10 - high[q] < 9}): b[W + i] = b[H + i] = 0; b[D + i] = 1; done += 1
    if APPROACH:   # and what stood on the roofs of the houses that were really a stone approach
        for i in np.flatnonzero(shapely.contains(APPROACH[0].buffer(2), shapely.points(px, py))).tolist():
            if b[W + i] or b[H + i]: b[W + i] = b[H + i] = 0; b[D + i] = 1; done += 1
    return done


def boxes(b, cell, towers):
    """A square of f/ or m/, see tools/tight.py."""
    n, m, c = np.frombuffer(b, '<u4', 3).tolist(); x, y = (np.cumsum(signed(b, 12 + 2 * n * k, n)) / 16384 * 2000 for k in (0, 1)); w = 12 + 4 * n; done = 0
    for k in range(n):
        if tower(x[k], y[k], b[w + 3 * n + k] / 4, cell, towers) and b[w + k] + b[w + n + k]: b[w + k] = b[w + n + k] = 0; done += 1
    s = w + 4 * n; many = np.frombuffer(b, np.uint8, m, s).copy(); high = two(b, s + m, m); x, y = (np.cumsum(signed(b, s + 3 * m + 2 * m * k, m)) * .25 + 1000 for k in (0, 1)); X = s + 7 * m; at = 0
    for k in range(m):
        e = at + int(many[k]) - 1
        if tower(x[k], y[k], high[k] / 10, cell, towers) and any(b[X + q * c + i] for q in range(4) for i in range(at, e)):
            for i in range(at, e): nought(b, X, c, i); nought(b, X + 2 * c, c, i)
            done += 1
        at = e
    return done


def numbers(b):
    """Whole numbers of one byte for every 7 bits, the sign last, and where each ends."""
    a = np.frombuffer(b, np.uint8); end = np.flatnonzero(a < 128); start = np.r_[0, end[:-1] + 1]; k = np.arange(len(a)) - np.repeat(start, end - start + 1)
    v = np.add.reduceat((a & 127).astype(np.int64) << 7 * k, start); return np.where(v & 1, -(v + 1 >> 1), v >> 1).tolist(), (end + 1).tolist()


def fenders(text, towers):
    """The piers of tools/lawns without what lies in the water round the feet of the towers: only a rim, on which the photo shows water."""
    v = numbers(bytes(unpack(text)))[0]; at = 1; x = y = 0; keep = []; gone = []; tx = ty = 0
    for _ in range(v[0]):
        rings = []; at += 1
        for _ in range(v[at - 1]): n = v[at]; q = np.cumsum(np.array(v[at + 1:at + 1 + 2 * n]).reshape(-1, 2), 0) + (x, y); x, y = q[-1].tolist(); rings.append(q); at += 1 + 2 * n
        s = shapely.make_valid(shapely.Polygon(rings[0] / 4)); near = min(math.hypot(s.centroid.x - a, s.centroid.y - c) for a, c in towers)
        if near < 55 and s.area < 4000: gone.append(s); print('fender', [round(s.centroid.x), round(s.centroid.y)], round(s.area), 'm2', round(near), 'm from a tower'); continue
        keep.append(rings)
    out = [len(keep)]
    for rings in keep:
        out.append(len(rings))
        for q in rings: out += [len(q), *np.diff(np.r_[[[tx, ty]], q], axis=0).ravel().tolist()]; tx, ty = q[-1].tolist()
    return gone, pack(packed(out))


def rims(b, cell, gone):
    """A square of l/, see tools/lawns/pack.py: its fences and sea walls without those round the fenders that are gone."""
    v = numbers(bytes(b))[0]; at = 1; x = y = 0; tx = ty = 0; out = [v[0]]; new = []; done = 0

    def go(c, by=1):
        nonlocal at, x, y, tx, ty
        if by > 1: x, y, tx, ty = ((q + 4) // 8 * 8 for q in (x, y, tx, ty))
        q = np.cumsum(np.array(v[at:at + 2 * c]).reshape(-1, 2) * by, 0) + (x, y); at += 2 * c; x, y = q[-1].tolist(); return q

    def put(q, by=1):
        nonlocal tx, ty
        s = np.diff(np.r_[[[tx, ty]], q], axis=0) // by; tx, ty = q[-1].tolist(); return s.ravel().tolist()
    for _ in range(v[0]):
        kind, n = v[at:at + 2]; at += 2; out += [kind, n]; by = 8 if kind < 3 or kind == 18 else 1
        for _ in range(n): c = v[at]; at += 1; q = go(c, by); out += [c, *put(q, by)]
    n = v[at]; at += 1
    for _ in range(n):
        kind, wide, c = v[at:at + 3]; at += 3; q = go(c)
        if kind < 20 and c > 1 and shapely.distance(gone, shapely.LineString(q / 4 + np.array(cell) * 2000)) < 1.5 and shapely.boundary(gone).buffer(2).covers(shapely.LineString(q / 4 + np.array(cell) * 2000)): done += 1; continue
        new += [kind, wide, c, *put(q)]
    out += [n - done, *new]; n = v[at]; out += v[at:at + 1 + 3 * n]; at += 1 + 3 * n
    if n: out += put(go(n))
    m = v[at]; out.append(m); at += 1
    for _ in range(m): kind = v[at]; at += 1; q = go(1); out += [kind, *put(q), *v[at:at + 3]]; at += 3
    assert at == len(v)
    if done: b[:] = packed(out)
    return done


def packed(v):
    out = bytearray()
    for n in v:
        n = n * 2 if n >= 0 else -n * 2 - 1
        while n > 127: out.append(n & 127 | 128); n >>= 7
        out.append(n)
    return out


def roads(b, cell, wet):
    """A square of g/, see tools/streets/pack.py: its surfaces without what lies on the water."""
    n = int.from_bytes(b[:4], 'little'); ground = bytes(b[8:8 + n]); v, end = numbers(ground); at = done = 0; new = bytearray(); here = lambda i: end[i - 1] if i else 0
    for t in range(16):
        ox, oy = cell[0] * 2000 + t % 4 * 500, cell[1] * 2000 + t // 4 * 500; count = v[at]; at += 1; parts = []; near = shapely.intersection(wet, shapely.box(ox - 50, oy - 50, ox + 550, oy + 550))
        for _ in range(count):
            first = at; kind, way, many = v[at:at + 3]; at += 3; rings = []
            for _ in range(many): c = v[at]; rings.append(np.cumsum(np.array(v[at + 1:at + 1 + 2 * c]).reshape(-1, 2), 0) / 10 + (ox, oy)); at += 1 + 2 * c
            whole = shapely.make_valid(shapely.Polygon(rings[0], [r for r in rings[1:] if len(r) > 2])) if many and len(rings[0]) > 2 else None
            if whole is None or near.is_empty or shapely.intersection(whole, near).area < min(25, whole.area / 2 + .01): parts.append(ground[here(first):here(at)]); continue
            done += 1
            for p in shapely.get_parts(shapely.get_parts(shapely.difference(whole, near))):
                if p.geom_type != 'Polygon' or p.area < 4: continue
                s = [kind, way, 1 + len(p.interiors)]
                for r in [p.exterior, *p.interiors]: q = np.round((shapely.get_coordinates(r)[:-1] - (ox, oy)) * 10).astype(int); s += [len(q), *np.diff(q, axis=0, prepend=0).ravel().tolist()]
                parts.append(packed(s))
        new += packed([len(parts)]) + b''.join(parts)
    if done: b[:8 + n] = len(new).to_bytes(4, 'little') + b[4:8] + new
    return done


def surfaces(b, cell):
    """All outlines of a square of g/, in metres."""
    v = numbers(bytes(b[8:8 + int.from_bytes(b[:4], 'little')]))[0]; at = 0; out = []
    for t in range(16):
        ox, oy = cell[0] * 2000 + t % 4 * 500, cell[1] * 2000 + t // 4 * 500; count = v[at]; at += 1
        for _ in range(count):
            many = v[at + 2]; at += 3; rings = []
            for _ in range(many): c = v[at]; rings.append(np.cumsum(np.array(v[at + 1:at + 1 + 2 * c]).reshape(-1, 2), 0) / 10 + (ox, oy)); at += 1 + 2 * c
            if many and len(rings[0]) > 2: out.append(shapely.make_valid(shapely.Polygon(rings[0], [r for r in rings[1:] if len(r) > 2])))
    return out


if __name__ == '__main__':
    site = sys.argv[1]; towers = [(b['at'][0] + b['way'][0] * t[0], b['at'][1] + b['way'][1] * t[0]) for b in json.load(open(f'{site}/bridges.json'))['great'] for t in b.get('towers') or []]
    INSIDE[:] = [(b['at'][0] + b['way'][0] * s, b['at'][1] + b['way'][1] * s) for b in json.load(open(f'{site}/bridges.json'))['great'] if b.get('tower') == 'hell' for s in (b['feet'][0] - 14, b['feet'][1] + 14)]
    ends = os.path.join(site, '..', 'js', 'bridge-ends-data.js')
    if os.path.exists(ends):
        strips = []
        for m in json.loads(re.sub(r',\s*\]', ']', open(ends).read().split('export const MEASURED = ')[1].rstrip().rstrip(';'))):
            if (m['name'], m['side']) in STONE:
                a, c = STONE[m['name'], m['side']]; rows = [r for r in m['rows'] if a <= r[0] <= c]; spot = lambda s, o: (m['at'][0] + m['way'][0] * s - m['way'][1] * o, m['at'][1] + m['way'][1] * s + m['way'][0] * o)
                strips.append(shapely.make_valid(shapely.Polygon([spot(r[0], max(r[1], (r[1] + r[2]) / 2 - 16)) for r in rows] + [spot(r[0], min(r[2], (r[1] + r[2]) / 2 + 16)) for r in reversed(rows)])))
        APPROACH[:] = [shapely.union_all(strips)]
    wet = shapely.union_all([shapely.make_valid(shapely.Polygon(np.reshape(r, (-1, 2)))) for f in ('wet.json', 'below.json') for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f)))]); shapely.prepare(wet)
    beside = {(math.floor((x + a) / 2000), math.floor((y + b) / 2000)) for x, y in towers + INSIDE + [q[:2] for q in ALSO] for a in (-NEAR, NEAR) for b in (-NEAR, NEAR)}
    if APPROACH: beside |= {(math.floor(x / 2000), math.floor(y / 2000)) for g in shapely.get_parts(APPROACH[0]) for x, y in [g.bounds[:2], g.bounds[2:]]}
    f = f'{site}/piers.json'; piers = json.load(open(f)); gone, text = fenders(piers[0], towers)
    if gone: json.dump([text, *piers[1:]], open(f, 'w'), separators=(',', ':'))
    ring = shapely.union_all(gone); round_ = {(math.floor(x / 2000), math.floor(y / 2000)) for g in gone for x, y in [g.bounds[:2], g.bounds[2:]]}
    if gone:   # and the bits of road among them
        near = shapely.union_all([shapely.convex_hull(shapely.union_all([g for g in gone if g.distance(shapely.Point(t)) < 60])).buffer(20) for t in towers]); land = json.load(open(f'{site}/base.json')); land = [shapely.make_valid(shapely.Polygon(np.cumsum(np.array(q[0], float).reshape(-1, 2), 0) / 10)) for q in land['land'] + land['parks'] if len(q[0]) > 5]
        wet = shapely.union(wet, shapely.difference(near, shapely.union_all([q for q in land if q.intersects(near)])))
    over = decks(site); long = {(math.floor(x / 2000), math.floor(y / 2000)) for g in over[0].geometries for x, y in [g.bounds[:2], g.bounds[2:]]}
    x0, y0, x1, y1 = (math.floor(v / 2000) for v in wet.bounds); under = {(i, j) for i in range(x0, x1 + 1) for j in range(y0, y1 + 1) if wet.intersects(shapely.box(i * 2000, j * 2000, i * 2000 + 2000, j * 2000 + 2000))}
    for kind, side, work, cells, what in (('d', 3, real, beside, towers), ('d', 3, lofts, long, over), ('d', 3, pierced, long, over), ('f', 12, boxes, beside, towers), ('m', 6, boxes, beside, towers), ('g', 3, roads, under, wet), ('l', 3, rims, round_, ring)):
        files = {}
        for i, j in sorted(cells): files.setdefault(f'{site}/{kind}/{i // side}_{j // side}.json', []).append((i, j))
        for f, cells in files.items():
            if not os.path.exists(f): continue
            data = json.load(open(f)); done = 0
            for cell in cells:
                k = f'{cell[0]}_{cell[1]}'
                if k in data: b = unpack(data[k]); n = work(b, cell, what); done += n; data[k] = pack(b) if n else data[k]
            if done: json.dump(data, open(f, 'w'), separators=(',', ':')); print(f, done)
