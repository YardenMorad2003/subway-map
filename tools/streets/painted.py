"""Painted medians are road. Changes the packed squares in site/data/g/ in place, and nothing else in them.

usage: python3 tools/streets/painted.py MEDIANS.json.gz site/data [i_j ...]      (needs numpy and shapely; a few minutes; safe to run twice)

More than half of the shapes in the city's list of medians (10,901 of 19,346, sub_code 360010, "painted or striped") are paint on the roadway.
pack.py drew the narrow ones as raised sidewalk, which lay in the road like slabs, and left the wide ones as holes in the road. Here, for each of them:
- it is cut out of the sidewalk it was packed into, with the rim that was tucked under the road around it, and joined to the road surfaces around it, so that no curb stone is built along it;
- the curbs that lines.py found along its edge go, and with them the lamps and parked cars, unless real sidewalk or a raised median is beside them;
- it gets a line around it and stripes inside: marks of the kinds SOLID and HATCH whose dashes start at 255 (yellow, where a double yellow line runs beside it) or 254 (white). A second run takes these off first.
Squares that do not unpack and pack again to the very same bytes are left alone and named.
MEDIANS: the list made from NYC Open Data ees7-4ufv, see its `about`. The stripes are made up: where a painted median is, is known, how it is striped is not.
"""
import base64
import gzip
import json
import os
import sys
import zlib

import numpy as np
import shapely

CELL, TILE, UNIT = 2000, 500, 10
ROAD, WALK, SOLID, HATCH, DOUBLE, CURB, YELLOW, WHITE = 0, 1, 0, 9, 2, 64, 255, 254


def number(out, v):
    v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)


def ground(b):
    """The 16 tiles of a square: for each a list of [kind, way, rings], a ring being whole numbers of 10 cm from the tile's corner."""
    at = 0; tiles = []
    def read():
        nonlocal at; v, k = 0, 1
        while True:
            c = b[at]; at += 1; v += (c & 127) * k; k *= 128
            if c < 128: break
        return -(v + 1) // 2 if v & 1 else v // 2
    for _ in range(16):
        tile = []
        for _ in range(read()):
            kind, way, rings = read(), read(), []
            for _ in range(read()):
                n = read(); c = np.array([read() for _ in range(2 * n)], np.int64).reshape(n, 2); rings.append(np.cumsum(c, 0))
            tile.append([kind, way, rings])
        tiles.append(tile)
    assert at == len(b); return tiles


def packed(tiles):
    out = bytearray()
    for tile in tiles:
        number(out, len(tile))
        for kind, way, rings in tile:
            number(out, kind); number(out, way); number(out, len(rings))
            for c in rings:
                number(out, len(c)); u = v = 0
                for e, f in c.tolist(): number(out, e - u); number(out, f - v); u, v = e, f
    return bytes(out)


def along(b):
    """The bundles of pack.py, as columns: see bundles() there."""
    if len(b) < 12: return None
    n, all_, sorts = np.frombuffer(b[:12], '<u4').tolist(); at = 12
    def one(k):
        nonlocal at; at += k; return np.frombuffer(b[at - k:at], np.uint8)
    two = lambda k: one(k).astype(np.int64) | one(k).astype(np.int64) << 8
    v = dict(sort=one(sorts * 2).reshape(-1, 2).tolist(), dx=two(n), y=two(n), turn=two(n), long=two(n), phase=one(n).astype(np.int64), many=one(n).astype(np.int64), which=one(all_).astype(np.int64), off=two(all_)); assert at == len(b); return v


def bundled(v):
    two = lambda a: (np.asarray(a, np.int64) & 255).astype(np.uint8).tobytes() + (np.asarray(a, np.int64) >> 8 & 255).astype(np.uint8).tobytes(); one = lambda a: np.asarray(a, np.int64).astype(np.uint8).tobytes()
    return np.array([len(v['dx']), len(v['which']), len(v['sort'])], '<u4').tobytes() + bytes(q for s in v['sort'] for q in s) + two(v['dx']) + two(v['y']) + two(v['turn']) + two(v['long']) + one(v['phase']) + one(v['many']) + one(v['which']) + two(v['off'])


def shapes(rings):
    out = []
    for r in rings:
        p = []
        for q in r:
            c = np.cumsum(np.array(q, float).reshape(-1, 2), 0) / 100
            if len(c) >= 3: p.append(c)
        if p: out.append(shapely.Polygon(p[0], p[1:]))
    g = shapely.make_valid(np.array(out, object)); return g[~shapely.is_empty(g)]


def polygons(g): return [p for p in shapely.get_parts(g) if p.geom_type == 'Polygon' and not p.is_empty]


def flat(g): return g if g.geom_type in ('Polygon', 'MultiPolygon') else shapely.union_all(polygons(g)) if polygons(g) else shapely.Polygon()


def corners(ring, x, y):
    c = np.round((shapely.get_coordinates(ring)[:-1] - (x, y)) * UNIT).astype(np.int64); return c[np.any(c != np.roll(c, 1, 0), 1)]


def shape(rings, x, y):
    """A packed surface as a shape of the map."""
    if not len(rings) or len(rings[0]) < 3: return shapely.Polygon()
    q = shapely.make_valid(shapely.Polygon(rings[0] / UNIT + (x, y), [r / UNIT + (x, y) for r in rings[1:] if len(r) > 2])); return q if q.geom_type in ('Polygon', 'MultiPolygon') else shapely.union_all(polygons(q)) if polygons(q) else shapely.Polygon()


def stripes(p, X, Y):
    """Stretches of 4 m along a painted median, each as wide as it is there: x, y of the middle in the square, angle, length, width."""
    box = p.minimum_rotated_rectangle
    if box.geom_type != 'Polygon': return []
    c = shapely.get_coordinates(box)[:4]; e = [c[1] - c[0], c[2] - c[1]]; k = int(np.hypot(*e[1]) > np.hypot(*e[0])); long = float(np.hypot(*e[k])); wide = float(np.hypot(*e[1 - k]))
    if long < 4 or wide < .7: return []
    u = e[k] / long; n = np.array([-u[1], u[0]]); mid = c.mean(0); a = float(np.arctan2(u[1], u[0])); steps = max(1, round(long / 4)); step = long / steps; found = []
    for s in range(steps):
        m = mid + u * (-long / 2 + (s + .5) * step); cut = shapely.intersection(shapely.LineString([m - n * (wide / 2 + 1), m + n * (wide / 2 + 1)]), p)
        parts = [q for q in shapely.get_parts(cut) if q.geom_type == 'LineString']
        if len(parts) != 1: found.append(None); continue
        q = shapely.get_coordinates(parts[0]); w = float(np.hypot(*(q[1] - q[0]))) - .5; o = float((q.mean(0) - m) @ n)
        found.append((round(w * 4) / 4, o) if w >= .5 else None)
    out = []; s = 0
    while s < steps:   # stretches of the same width, side by side, become one mark
        if found[s] is None: s += 1; continue
        t = s
        while t + 1 < steps and found[t + 1] is not None and found[t + 1][0] == found[s][0] and abs(found[t + 1][1] - found[s][1]) < .15 and (t + 1 - s) * step < 40: t += 1
        o = float(np.mean([found[i][1] for i in range(s, t + 1)])); m = mid + u * (-long / 2 + (s + t + 1) / 2 * step) + n * o; out.append((float(m[0]) - X, float(m[1]) - Y, a, (t + 1 - s) * step, min(found[s][0], 12.5))); s = t + 1
    return out


def around(p, X, Y, real):
    """The line around a painted median, 10 cm inside its edge, in straight pieces; none where it lies against a real curb."""
    out = []
    for ring in shapely.get_rings(shapely.simplify(shapely.buffer(p, -.1, join_style='mitre'), .15)):
        c = shapely.get_coordinates(ring); d = c[1:] - c[:-1]; long = np.hypot(d[:, 0], d[:, 1]); m = (c[1:] + c[:-1]) / 2; ok = (long >= .8) & (long < 600)
        if ok.any() and not real.is_empty: ok &= shapely.distance(shapely.points(m), real) > .6
        out += [(float(m[k][0]) - X, float(m[k][1]) - Y, float(np.arctan2(d[k][1], d[k][0])), float(long[k]) + .1) for k in np.flatnonzero(ok)]
    return out


def row(x, y, a, long, tone, kind, wide): return [min(65535, round(x / CELL * 65536)), min(65535, round(y / CELL * 65536)), round(a % (2 * np.pi) / (2 * np.pi) * 65536) & 65535, min(65535, round(long * 100)), tone, [((kind, int(np.clip(round(wide * 20), 1, 255))), 32768)]]


def square(i, j, raw, painted, raised):
    """The unpacked bytes of a square, changed; or None if nothing was to do; or a word why it is left alone."""
    X, Y = i * CELL, j * CELL; box = shapely.box(X, Y, X + CELL, Y + CELL); n0, n1 = np.frombuffer(raw[:8], '<u4').tolist(); g, l, rest = raw[8:8 + n0], raw[8 + n0:8 + n0 + n1], raw[8 + n0 + n1:]
    k = painted[1].query(box); k = k[shapely.intersects(painted[0][k], box)]
    if not len(k): return None, {}
    try:
        tiles = ground(g); v = along(l)
    except Exception: return 'does not unpack', {}
    if packed(tiles) != g or (v is not None and bundled(v) != l): return 'does not pack again to the same bytes', {}
    paint = painted[0][k]; all_paint = shapely.union_all(paint); near = shapely.buffer(all_paint, .15, join_style='mitre'); core = shapely.buffer(all_paint, -.15); did = dict(walk=0, road=0, curbs=0, marks=0)
    # 1. the ground. The app builds curb stones along every edge of a road surface and asks these edges what is road, so the paint has to become part of the road itself.
    solid = []; wide = shapely.buffer(all_paint, .25, join_style='mitre'); far = shapely.buffer(all_paint, 1.35)
    for t, tile in enumerate(tiles):
        x, y = X + t % 4 * TILE, Y + t // 4 * TILE; frame = shapely.box(x, y, x + TILE, y + TILE); keep = []; roads = []
        for kind, way, rings in tile:
            q = shape(rings, x, y)
            if kind == ROAD: roads.append([way, rings, q]); continue
            if kind == WALK and q.area > 0 and shapely.intersection(q, core).area > .2:
                # sidewalk and painted median were packed as one surface, with 1.1 m more around the median tucked under the road. What is left of it near the paint and thinner than 2.6 m is that rim
                did['walk'] += 1; left = flat(shapely.difference(q, near, grid_size=.01)); whole = flat(shapely.intersection(flat(shapely.buffer(shapely.buffer(left, -1.3, join_style='mitre'), 1.3, join_style='mitre')), left, grid_size=.01)); q = shapely.union_all([whole, flat(shapely.difference(left, far, grid_size=.01))], grid_size=.01)
                for piece in polygons(q):
                    cut = [c for c in (corners(ring, x, y) for ring in shapely.get_rings(piece)) if len(c) > 2]
                    if piece.area > .5 and cut and shapely.Polygon(cut[0]).area > 20: keep.append([kind, way, cut]); solid.append(shape(cut, x, y))   # as a second run will read it
                continue
            keep.append([kind, way, rings])
            if q.area > 0: solid.append(q)
        mine = flat(shapely.intersection(wide, frame, grid_size=.01)); have = shapely.union_all([q for _, _, q in roads]) if roads else shapely.Polygon()
        if shapely.difference(shapely.intersection(core, frame), have).area > .2:
            touched = [r for r in roads if shapely.intersects(r[2], mine)]; others = [r for r in roads if not shapely.intersects(r[2], mine)]; way = max(touched, key=lambda r: r[2].area)[0] if touched else 0
            roads = others
            for piece in polygons(shapely.union_all([r[2] for r in touched] + [mine], grid_size=.01)):
                cut = [c for c in (corners(ring, x, y) for ring in [piece.exterior] + [h for h in piece.interiors if shapely.Polygon(h).area > .5]) if len(c) > 2]
                if piece.area > .5 and cut: roads.append([way, cut, None]); did['road'] += 1
        new = [[ROAD, way, rings] for way, rings, _ in roads] + keep   # roads first, as pack.py has them
        if len(new) != len(tile) or any(n[2] is not o[2] for n, o in zip(new, tile)): tiles[t] = new
    # 2. curbs and stripes
    if v is not None:
        n = len(v['dx']); xs = np.cumsum(v['dx']) / 65536 * CELL; ys = v['y'] / 65536 * CELL; a = v['turn'] / 65536 * 2 * np.pi; of = np.repeat(np.arange(n), v['many']); o = (v['off'] - 32768) / 100
        px, py = xs[of] - np.sin(a[of]) * o + X, ys[of] + np.cos(a[of]) * o + Y; kind = np.array([v['sort'][w][0] for w in v['which']], np.int64); old = v['phase'][of] >= WHITE   # no line of lines.py starts its dashes there: they start at whole metres, twelfths of 256
        k2 = raised[1].query(shapely.buffer(box, 5)); real = shapely.union_all(solid + list(raised[0][k2])) if solid or len(k2) else shapely.Polygon()
        pts = shapely.points(np.c_[px, py]); edge = shapely.boundary(all_paint); half = v['long'][of] / 200; ux, uy = np.cos(a[of]) * half, np.sin(a[of]) * half
        false_ = (kind == CURB) & (shapely.distance(pts, edge) < .8) & (shapely.distance(pts, real) > 1.) if len(pts) else np.zeros(0, bool); did['curbs'] = int(false_.sum())
        two = kind == DOUBLE; yellow = shapely.union_all(shapely.buffer(shapely.linestrings(np.stack([np.c_[px - ux, py - uy], np.c_[px + ux, py + uy]], 1)[two]), 2.5)) if two.any() else shapely.Polygon()
        stay = ~(old | false_); xi = np.cumsum(v['dx']).tolist(); rows = [[int(xi[b]), int(v['y'][b]), int(v['turn'][b]), int(v['long'][b]), int(v['phase'][b]), []] for b in range(n)]
        for q in np.flatnonzero(stay): rows[of[q]][5].append((tuple(v['sort'][v['which'][q]]), int(v['off'][q])))
        rows = [r for r in rows if r[5]]
        for p in paint:
            tone = YELLOW if shapely.intersects(shapely.buffer(p, 1.5), yellow) else WHITE
            for x, y, a_, long, wide in stripes(p, X, Y):
                if not (0 <= x < CELL and 0 <= y < CELL): continue
                rows.append(row(x, y, a_, long, tone, HATCH, wide)); did['marks'] += 1
            for x, y, a_, long in around(p, X, Y, real):
                if 0 <= x < CELL and 0 <= y < CELL: rows.append(row(x, y, a_, long, tone, SOLID, .1)); did['marks'] += 1
        rows.sort(key=lambda r: (r[0], r[1], r[2], r[3], r[4], r[5])); sorts = [list(s) for s in sorted({s for r in rows for s, _ in r[5]})]; place = {tuple(s): k_ for k_, s in enumerate(sorts)}
        if len(sorts) > 255: return 'too many kinds of line', {}
        x = np.array([r[0] for r in rows], np.int64); v = dict(sort=sorts, dx=np.diff(x, prepend=0), y=[r[1] for r in rows], turn=[r[2] for r in rows], long=[r[3] for r in rows], phase=[r[4] for r in rows], many=[len(r[5]) for r in rows], which=[place[s] for r in rows for s, _ in r[5]], off=[o_ for r in rows for _, o_ in r[5]])
        l = bundled(v) if rows else np.zeros(3, '<u4').tobytes()
    g = packed(tiles); return np.array([len(g), len(l)], '<u4').tobytes() + g + l + rest, did


if __name__ == '__main__':
    lists, data = sys.argv[1:3]; only = set(sys.argv[3:]); m = json.load(gzip.open(lists)); tree = lambda g: (g, shapely.STRtree(g)); painted, raised = tree(shapes(m['painted'])), tree(shapes(m['raised'])); total = dict(walk=0, road=0, curbs=0, marks=0, squares=0); left = []
    for f in sorted(os.listdir(f'{data}/g')):
        file = f'{data}/g/{f}'; d = json.load(open(file)); changed = False
        for key, text in d.items():
            if only and key not in only: continue
            i, j = map(int, key.split('_')); raw = zlib.decompress(base64.b64decode(text), -15)
            try: new, did = square(i, j, raw, painted, raised)
            except Exception as e: new, did = 'failed, ' + repr(e)[:80], {}
            if isinstance(new, str): left.append(f'{key}: {new}'); continue
            if new is None or new == raw: continue
            z = zlib.compressobj(9, zlib.DEFLATED, -15, 9); d[key] = base64.b64encode(z.compress(new) + z.flush()).decode(); changed = True; total['squares'] += 1
            for k, n in did.items(): total[k] += n
        if changed:
            json.dump(d, open(file + '.tmp', 'w'), separators=(',', ':')); os.replace(file + '.tmp', file)
    print(total, '; left alone:', left or 'none')
