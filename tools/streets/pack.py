"""Packs roads, sidewalks, painted lines and curbs for the close-up view.

usage: python3 tools/streets/pack.py WORK site/data EXTRA_JSON      (needs numpy and shapely; run read.py and lines.py first, and tools/shapes, because sidewalks are led up to the houses)

site/data/g/{i/3}_{j/3}.json holds, for every square of 2000 m, the base64 of deflated bytes: two lengths (4 bytes each), then
1. the ground, in 16 tiles of 500 m, row by row: number of surfaces, and for each its kind (0 road, 1 sidewalk, 2 plaza), the way it runs (180 degrees = 256),
   its number of rings and for each ring the number of corners and the corners, each as steps from the last one in units of 10 cm (all whole numbers take one byte for every 7 bits, sign last).
   Sidewalks reach a little under the road, which is drawn over them, so the curb itself is stored only once;
2. what lies along the streets, in bundles of parallel lines (see bundles()): marks of paint, and stretches of curb for parked cars and lamps.
EXTRA_JSON gets the signals and mailboxes for tools/things/pack.py.
"""
import base64
import collections
import functools
import json
import os
import pickle
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import shapely

CELL, TILE, UNIT = 2000, 500, 10   # metres; steps to a metre


def number(out, v):
    v = v * 2 if v >= 0 else -v * 2 - 1
    while v > 127: out.append(v & 127 | 128); v >>= 7
    out.append(v)


def turn(g):
    """Which way a surface runs, by its longest edges, as if only right angles existed."""
    c = [np.diff(shapely.get_coordinates(r), axis=0) for r in shapely.get_rings(g)]; d = np.concatenate(c); n = np.hypot(*d.T); a = np.arctan2(d[:, 1], d[:, 0]) * 4; return (np.arctan2((n * n * np.sin(a)).sum(), (n * n * np.cos(a)).sum()) / 4) % np.pi


def polygons(g):
    q = shapely.get_parts(shapely.get_parts(shapely.make_valid(g))); return q[shapely.get_type_id(q) == 3]


def whole(g): return shapely.union_all(np.concatenate([polygons(q) for q in g]) if isinstance(g, list) else polygons(g), grid_size=.01)
def less(a, b): return shapely.difference(whole(a), whole(b), grid_size=.01)
def plain(g, by): return whole(shapely.simplify(whole(g), by))
def filled(g):
    """Without tree pits, cellar doors and narrow notches along the houses."""
    g = whole(shapely.buffer(shapely.buffer(g, .8, join_style='mitre'), -.8, join_style='mitre')); return shapely.union_all([shapely.Polygon(p.exterior, [h for h in p.interiors if shapely.Polygon(h).area > 25]) for p in polygons(g)], grid_size=.01)
def clean(g, least): return [p for p in polygons(g) if p.area > least]


@functools.lru_cache(16)
def houses(i, j):
    """Outlines of a square's buildings in site/data/d/, in metres; see read() and city() in site/js/shapes.js."""
    f = f'{site}/d/{i // 3}_{j // 3}.json'; v = json.load(open(f)).get(f'{i}_{j}') if os.path.exists(f) else None
    if not v: return np.array([], object)
    b = np.frombuffer(zlib.decompress(base64.b64decode(v), -15), np.uint8); B, R, C = np.frombuffer(b[:12].tobytes(), '<u4').tolist(); roofs = b[28:28 + B].tolist(); at = 28 + 5 * B
    two = lambda a, n: b[a:a + n].astype(np.int64) | b[a + n:a + 2 * n].astype(np.int64) << 8; signed = lambda v: np.where(v & 1, -(v + 1 >> 1), v >> 1).tolist()
    n = two(at, R).tolist(); at += 5 * R; dx, dy = signed(two(at, C)), signed(two(at + 2 * C, C)); r = c = bx = by = 0; out = []
    for many in roofs:
        bx += dx[c]; by += dy[c]; first = r
        for r in range(first, first + many):
            x, y, ring = bx, by, []
            for q in range(n[r]):
                if q == 3 and n[r] == 4: x, y = ring[0][0] + ring[2][0] - ring[1][0] + dx[c], ring[0][1] + ring[2][1] - ring[1][1] + dy[c]
                elif q or r > first: x += dx[c]; y += dy[c]
                ring.append((x, y)); c += 1
            if len(ring) > 2: out.append(shapely.Polygon([(i * CELL + u / 10, j * CELL + v / 10) for u, v in ring]))
        r = first + many
    return shapely.make_valid(np.array(out, object))


def loose(do):
    """An operation without a grid, and with one only where that fails."""
    def tried(*g):
        try: return do(*g)
        except shapely.errors.GEOSException: return do(*(whole(v) if isinstance(v, shapely.Geometry) else [whole(q) for q in v] for v in g), grid_size=.01)
    return tried


def paved(r, s, p, m, wide, i, j):
    """The sidewalk reaches the houses, and is also there where the city's drawing has none although houses stand close to the curb, as under elevated lines."""
    h = np.concatenate([houses(i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)]); h = h[shapely.intersects(h, wide)]
    if not len(h): return s
    s = whole(s); tree = shapely.STRtree(h); out = []; x, y, *_ = wide.bounds; side = 2060 / 6   # piece by piece, because the work grows faster than the area
    for a in range(6):
        for b in range(6):
            t = shapely.box(x + a * side, y + b * side, x + (a + 1) * side, y + (b + 1) * side); near = t.buffer(25, join_style='mitre'); own = lambda g: whole(shapely.intersection(g, near, grid_size=.01)); k = tree.query(near); out.append(shapely.intersection(led(own(s), own(r), own(p), own(m), h[k]) if len(k) else s, t, grid_size=.01))
    return whole(out)


def led(s, r, p, m, h):
    join, cut, both, grow = loose(shapely.union_all), loose(shapely.difference), loose(shapely.intersection), lambda g, by: shapely.buffer(g, by, quad_segs=2)   # without a grid, which makes these five times slower; whole() puts the result on one
    h = join(grow(h, .05)); each = polygons(h); large = shapely.area(each) > 220; rows, lots = join(each[large]), join(each[~large])   # rows of houses and large buildings; houses that stand alone keep their front yards
    bare = join([p, m, r]); curb = cut(both(grow(r, 5.5), grow(rows, 5.5)), join([bare, h])); lone = cut(curb, grow(s, 5)); s = join([s, both(curb, grow(lone, 6))])
    close = lambda g, by: both(shapely.buffer(shapely.buffer(join([s, g]), by, join_style='mitre', mitre_limit=2), -by, join_style='mitre', mitre_limit=2), grow(s, by * 2 + .2)); gap = cut(join([close(rows, 2.5), close(lots, .8)]), join([bare, shapely.buffer(h, -.3)]))
    return whole(shapely.set_precision(join([s, shapely.buffer(shapely.buffer(gap, -.25, join_style='mitre'), .3, join_style='mitre', mitre_limit=2)]), .01))


def cell(job):
    i, j = job; box = shapely.box(i * CELL, j * CELL, (i + 1) * CELL, (j + 1) * CELL); wide = box.buffer(30, join_style='mitre')
    def near(t): k = t[1].query(wide); return shapely.union_all(shapely.intersection(shapely.buffer(t[0][k], .01), wide), grid_size=.01) if len(k) else shapely.Polygon()
    pm = near(painted); r, s, m, p = near(road), near(side), near(median), near(plaza); r = less(less(shapely.union_all([r, pm], grid_size=.01), m), p)
    r = plain(shapely.buffer(shapely.buffer(r, .15, join_style='mitre'), -.15, join_style='mitre'), .1); slim = less(m, shapely.buffer(shapely.buffer(m, -1.6), 1.7)); s = less(less(shapely.union_all([whole(s), whole(slim)], grid_size=.01), r), p)
    s = less(less(paved(r, s, p, m, wide, i, j), r), p)
    tuck = lambda g, by: plain(whole(shapely.intersection(shapely.buffer(g, 1.1, join_style='mitre'), whole(shapely.union_all([g, r], grid_size=.01)), grid_size=.01)), by); s, p = tuck(filled(s), .35), tuck(filled(p), .35); out = bytearray(); X, Y = i * CELL, j * CELL; blocks = []
    for kind, g in ((1, s), (2, p)):   # a whole block's sidewalk runs one way
        for q in clean(g, 1.5): blocks.append((kind, q, turn(q)))
    tree = shapely.STRtree([b[1] for b in blocks]) if blocks else None
    for b in range(4):
        for a in range(4):
            x, y = X + a * TILE, Y + b * TILE; t = shapely.box(x, y, x + TILE, y + TILE); parts = []
            for q in clean(shapely.intersection(r, t, grid_size=.01), .5): parts.append((0, q, turn(q)))
            if tree is not None:
                for k in tree.query(t):
                    for q in clean(shapely.intersection(blocks[k][1], t, grid_size=.01), .5): parts.append((blocks[k][0], q, blocks[k][2]))
            number(out, len(parts))
            for kind, q, way in parts:
                number(out, kind); number(out, int(way / np.pi * 256) & 255); rings = []
                for ring in shapely.get_rings(q):
                    c = np.round((shapely.get_coordinates(ring)[:-1] - (x, y)) * UNIT).astype(int); c = c[np.any(c != np.roll(c, 1, 0), 1)]
                    if len(c) > 2: rings.append(c)
                number(out, len(rings))
                for c in rings:
                    number(out, len(c)); u = v = 0
                    for e, f in c.tolist(): number(out, e - u); number(out, f - v); u, v = e, f
    marks, runs = lines.get((i, j), ([], [], []))[:2]
    if len(runs) and not pm.is_empty:   # lines.py took the edge of a painted median for a curb: no curb, lamp or parked car belongs there
        mid = shapely.points([(x + np.cos(a) * l / 2, y + np.sin(a) * l / 2) for x, y, a, l, f, e in runs]); real = shapely.union_all([whole(s), whole(m), whole(p)]); runs = [q for q, gone in zip(runs, (shapely.distance(mid, shapely.boundary(pm)) < .8) & (shapely.distance(mid, real) > 1.)) if not gone]
    along = bundles(marks, runs, X, Y); z = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    return i, j, base64.b64encode(z.compress(np.array([len(out), len(along)], '<u4').tobytes() + bytes(out) + along) + z.flush()).decode(), len(out), len(along)


def bundles(marks, runs, X, Y):
    """Lines of one stretch of street have their middle, direction and length in common, and differ in how far they lie to the left of the first.
    Number of bundles, of lines and of sorts of line (4 bytes each); the sorts: kind (a stretch of curb: 64) and width (in 5 cm; of a curb: see below); then in columns, numbers of two bytes with all low bytes first,
    per bundle: x (steps from the bundle before; 2000 m = 65536), y, angle (a full turn = 65536), length in cm, start of the dashes (12 m = 256), number of lines; per line: sort, distance to the left in cm (plus 32768).
    The "width" of a curb is flags (1 cars may park here, 2 lamps, 4 the left curb, 8 traffic runs along the line, 16 cars stand off the curb, beside a bike lane) + 32 if a crossing is at its start + 64 if at its end."""
    rows = [(k, x, y, a, l, int(np.clip(round(w * 20), 1, 255)), ph) for k, x, y, a, l, w, ph in marks] + [(64, x + np.cos(a) * l / 2, y + np.sin(a) * l / 2, a, l, f | e << 5, 0) for x, y, a, l, f, e in runs]; found, near = [], collections.defaultdict(list)
    for k, x, y, a, l, w, ph in rows:
        key = (round(a % (2 * np.pi) * 500), round(l * 20)); u, v = np.cos(a), np.sin(a)
        for g in near[key]:
            dx, dy = x - g[0], y - g[1]
            if abs(dx * u + dy * v) < .12 and abs(dy * u - dx * v) < 60 and (k not in (1,) or not g[4] or g[4] == ph): g[5].append((k, w, dy * u - dx * v)); g[4] = g[4] or ph; break
        else: g = [x, y, a, l, ph, [(k, w, 0.)]]; near[key].append(g); found.append(g)
    found.sort(key=lambda g: g[0]); sorts = [s for s, _ in collections.Counter((k, w) for g in found for k, w, _ in g[5]).most_common()]; place = {s: i for i, s in enumerate(sorts)}; assert len(sorts) < 256
    two = lambda v: (lambda t: (t & 255).astype(np.uint8).tobytes() + (t >> 8).astype(np.uint8).tobytes())(np.round(np.array(v, float)).astype(np.int64) & 65535)
    if not found: return np.zeros(3, '<u4').tobytes()
    x, y, a, l, ph, ls = zip(*found); x = np.clip(np.round((np.array(x) - X) / CELL * 65536), 0, 65535); y = np.clip(np.round((np.array(y) - Y) / CELL * 65536), 0, 65535); each = [q for g in ls for q in g]
    return np.array([len(found), len(each), len(sorts)], '<u4').tobytes() + bytes(v for s in sorts for v in s) + two(np.diff(x, prepend=0)) + two(y) + two(np.array(a) / (2 * np.pi) * 65536) + two(np.clip(np.array(l) * 100, 0, 65535)) + \
        bytes(int(p / 12 * 256) & 255 for p in ph) + bytes(min(len(g), 255) for g in ls) + bytes(place[k, w] for k, w, _ in each) + two([o * 100 + 32768 for *_, o in each])


def setup(work, data):
    global road, side, median, painted, plaza, lines, site
    site = data
    tree = lambda n: (lambda g: (g, shapely.STRtree(g)))(shapely.from_wkb(pickle.load(open(f'{work}/{n}.pkl', 'rb'))[0])); road, side, median, plaza = map(tree, ('road', 'side', 'median', 'plaza')); lines = pickle.load(open(f'{work}/lines.pkl', 'rb'))
    # More than half of the city's "medians" (sub_code 360010, painted or striped) are only paint on the roadway. They are road, not an island of sidewalk.
    paint = np.array([q.get('sub_code') == '360010' for q in pickle.load(open(f'{work}/median.pkl', 'rb'))[1]], bool); g = median[0]; median, painted = (g[~paint], shapely.STRtree(g[~paint])), (g[paint], shapely.STRtree(g[paint]))


if __name__ == '__main__':
    work, site, extra = sys.argv[1:4]; only = [tuple(map(int, a.split('_'))) for a in sys.argv[4:]]; lines = pickle.load(open(f'{work}/lines.pkl', 'rb')); files = collections.defaultdict(dict); size = np.zeros(2, int)
    with ProcessPoolExecutor(4, initializer=setup, initargs=(work, site)) as pool:
        for i, j, text, *n in pool.map(cell, only or sorted(lines)): files[f'{i // 3}_{j // 3}'][f'{i}_{j}'] = text; size += n
    os.makedirs(f'{site}/g', exist_ok=True); total = 0
    for k, v in files.items(): t = json.dumps(v, separators=(',', ':')); total += len(t); open(f'{site}/g/{k}.json', 'w').write(t)
    index = json.load(open(f'{site}/index.json')); index['g'] = sorted(set(index.get('g', []) if only else []) | {k for v in files.values() for k in v}); json.dump(index, open(f'{site}/index.json', 'w'), separators=(',', ':'))
    if not only:
        M = lambda a: np.c_[(a[:, 0] + 73.95) * 84478, (a[:, 1] - 40.73) * 111049]; box = shapely.get_coordinates(shapely.transform(shapely.from_wkb([r['geometry'] for r in pickle.load(open(f'{work}/infra2.pkl', 'rb')) if r['class'] == 'post_box']), M))
        json.dump([[k, round(x, 2), round(y, 2), round(a, 3), 0] for v in lines.values() for k, x, y, a in v[2]] + [[8, round(x, 2), round(y, 2), 0, 0] for x, y in box.tolist()], open(extra, 'w'))
    print(len(files), 'files,', total // 1024, 'KB;', dict(zip(('ground', 'lines'), (size // 1024).tolist())), 'KB before packing')
